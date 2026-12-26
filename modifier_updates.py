"""从 GitHub 原仓库获取 Menyoo DX12 / Kerosene 最新发布包，并部署到 VODKA。

原作者与原仓库：
- Menyoo DX12：原作者 joeplenty，https://github.com/joeplenty/menyoo-dx12
- Kerosene：原作者 ACDevkit，https://github.com/ACDevkit/Kerosene

流程：GitHub Releases API 取最新版 -> 按发布包自带 SHA256SUMS 校验下载 ->
把上游压缩包布局转换成内置载荷布局 -> 复用 menyoo.deploy / kerosene.deploy
（旧文件备份、逐文件 SHA256 校验都在那两个后端里完成）。

另外提供拖入任意 Mod 压缩包的自动识别：识别为 Menyoo / Kerosene 上游包时
走各自的专用部署，其余走 custom_mod 的通用自动放置。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

import backend
import custom_mod
import kerosene
import menyoo
import official

Log = Callable[[str], object]
Progress = Callable[[int, str], object]

SOURCES = {
    "menyoo": {
        "name": "Menyoo DX12",
        "author": "joeplenty",
        "repo": "joeplenty/menyoo-dx12",
        "repo_url": "https://github.com/joeplenty/menyoo-dx12",
        "asset_pattern": re.compile(r"^Menyoo-DX12-v.+-Windows-x64\.zip$", re.I),
        "sums_pattern": re.compile(r"^SHA256SUMS\.txt$", re.I),
    },
    "kerosene": {
        "name": "Kerosene",
        "author": "ACDevkit",
        "repo": "ACDevkit/Kerosene",
        "repo_url": "https://github.com/ACDevkit/Kerosene",
        "asset_pattern": re.compile(r"^Kerosene-.+-larp\.zip$", re.I),
        "sums_pattern": re.compile(r"^Kerosene-.+-SHA256SUMS\.txt$", re.I),
    },
}

_USER_AGENT = "VodkaDeployer (modifier GitHub update fetcher)"


def source_info(kind: str) -> dict:
    if kind not in SOURCES:
        raise ValueError(f"不支持的修改器：{kind}")
    return SOURCES[kind]


def _request(url: str, timeout: float = 30.0):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": "application/vnd.github+json, application/octet-stream, text/plain, */*",
        },
    )
    return urllib.request.urlopen(request, timeout=timeout)


def _short_error(exc: Exception) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        if exc.code == 403:
            return "HTTP 403（GitHub 接口限流，请稍后再试）"
        if exc.code == 404:
            return "HTTP 404（原仓库暂无发布包）"
        return f"HTTP {exc.code}"
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", None)
        return str(reason or exc)[:160]
    text = str(exc).strip().replace("\n", " ")
    return (text or exc.__class__.__name__)[:160]


def normalize_release(kind: str, raw: dict) -> dict:
    """把 GitHub Releases API 的一条发布记录整理成内部结构（供界面与下载使用）。"""
    source = source_info(kind)
    if not isinstance(raw, dict) or raw.get("draft"):
        raise RuntimeError(f"{source['name']} 原仓库返回的发布信息无效。")
    tag = str(raw.get("tag_name") or raw.get("name") or "").strip()
    if not tag:
        raise RuntimeError(f"{source['name']} 原仓库最新发布缺少版本号。")
    asset = None
    sums = None
    for item in raw.get("assets") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        url = str(item.get("browser_download_url") or "").strip()
        if not name or not url:
            continue
        entry = {"name": name, "url": url, "size": int(item.get("size") or 0)}
        if source["asset_pattern"].match(name):
            asset = entry
        elif source["sums_pattern"].match(name):
            sums = entry
    if asset is None:
        raise RuntimeError(
            f"{source['name']} 最新发布 {tag} 里没有找到适合 VODKA 的 Windows 更新包，"
            f"请到原仓库手动查看：{source['repo_url']}/releases"
        )
    version = tag[1:] if tag.lower().startswith("v") else tag
    return {
        "kind": kind,
        "name": source["name"],
        "author": source["author"],
        "repo": source["repo"],
        "repo_url": source["repo_url"],
        "tag": tag,
        "version": version,
        "title": str(raw.get("name") or tag),
        "published_at": str(raw.get("published_at") or raw.get("created_at") or ""),
        "html_url": str(raw.get("html_url") or f"{source['repo_url']}/releases"),
        "notes": str(raw.get("body") or ""),
        "asset": asset,
        "sums": sums,
    }


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def latest_tag_via_redirect(repo_url: str, timeout: float = 20.0) -> str:
    """API 限流时的兜底：github.com/releases/latest 会 302 到最新 tag 页面。"""
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(f"{repo_url}/releases/latest",
                                     headers={"User-Agent": _USER_AGENT})
    try:
        opener.open(request, timeout=timeout)
    except urllib.error.HTTPError as exc:
        location = exc.headers.get("Location", "") if exc.headers else ""
        match = re.search(r"/releases/tag/([^/?#]+)", location)
        if match:
            from urllib.parse import unquote
            return unquote(match.group(1))
        raise
    raise RuntimeError("无法从 GitHub 跳转地址解析最新版本号。")


def _fallback_release(kind: str, timeout: float) -> dict:
    source = source_info(kind)
    tag = latest_tag_via_redirect(source["repo_url"], timeout)
    version = tag[1:] if tag.lower().startswith("v") else tag
    base = f"{source['repo_url']}/releases/download/{tag}"
    if kind == "menyoo":
        asset_name, sums_name = f"Menyoo-DX12-{tag}-Windows-x64.zip", "SHA256SUMS.txt"
    else:
        asset_name = f"Kerosene-{version}-larp.zip"
        sums_name = f"Kerosene-{version}-SHA256SUMS.txt"
    raw = {"tag_name": tag, "name": tag,
           "html_url": f"{source['repo_url']}/releases/tag/{tag}",
           "body": "（GitHub 接口限流，更新说明请到原仓库发布页查看。）",
           "assets": [{"name": asset_name, "browser_download_url": f"{base}/{asset_name}", "size": 0},
                      {"name": sums_name, "browser_download_url": f"{base}/{sums_name}", "size": 0}]}
    return normalize_release(kind, raw)


def fetch_latest(kind: str, timeout: float = 20.0) -> dict:
    """查询 GitHub 原仓库的最新正式发布（releases/latest）。"""
    source = source_info(kind)
    url = f"https://api.github.com/repos/{source['repo']}/releases/latest"
    try:
        with _request(url, timeout=timeout) as response:
            payload = response.read()
    except Exception as exc:
        try:
            return _fallback_release(kind, timeout)
        except Exception:
            pass
        raise RuntimeError(
            f"无法从 GitHub 原仓库获取 {source['name']} 最新版（{_short_error(exc)}）。\n"
            f"原作者：{source['author']}\n原仓库：{source['repo_url']}"
        ) from exc
    try:
        raw = json.loads(payload.decode("utf-8", "replace"))
    except ValueError as exc:
        raise RuntimeError(f"{source['name']} 原仓库返回的数据无法解析。") from exc
    return normalize_release(kind, raw)


def download_release(release: dict, dest_root: str | os.PathLike,
                       log: Log = print, progress: Progress | None = None) -> dict:
    """下载最新发布包到缓存目录，并按原仓库 SHA256SUMS 校验（已缓存且一致则跳过）。"""
    asset = release.get("asset") or {}
    sums_info = release.get("sums") or {}
    asset_name = Path(str(asset.get("name") or "")).name
    asset_url = str(asset.get("url") or "").strip()
    sums_url = str(sums_info.get("url") or "").strip()
    if not asset_name or not asset_url:
        raise RuntimeError("最新发布缺少可下载的更新包。")
    if not sums_url:
        raise RuntimeError("最新发布没有提供 SHA256 校验文件，无法校验，已取消下载。")
    folder = Path(dest_root)
    folder.mkdir(parents=True, exist_ok=True)
    final_path = folder / asset_name

    def report(value: int, text: str) -> None:
        if progress:
            progress(max(0, min(100, int(value))), text)

    report(2, "正在读取 GitHub 校验文件")
    log(f"读取原仓库校验文件：{sums_url}")
    try:
        with _request(sums_url, timeout=30) as response:
            sums_text = response.read().decode("utf-8-sig", "replace")
    except Exception as exc:
        raise RuntimeError(f"读取 SHA256 校验文件失败（{_short_error(exc)}）。") from exc
    expected = official.parse_sums(sums_text).get(asset_name.lower())
    if not expected:
        raise RuntimeError(f"校验文件中没有 {asset_name} 的 SHA256，已取消下载。")

    if final_path.is_file() and official.sha256_file(final_path).lower() == expected:
        log(f"本地缓存已有 {asset_name} 且 SHA256 一致，跳过下载：{final_path}")
        report(100, "更新包已缓存并通过校验")
        return {"path": str(final_path), "sha256": expected, "reused": True,
                "size": final_path.stat().st_size}

    part_path = folder / (asset_name + ".part")
    if part_path.exists():
        part_path.unlink()
    total = int(asset.get("size") or 0)
    log(f"开始从 GitHub 原仓库下载 {release.get('name')} {release.get('tag')}：{asset_url}")
    read_bytes = 0
    try:
        with _request(asset_url, timeout=60) as response, part_path.open("wb") as output:
            headers = getattr(response, "headers", None)
            if headers is not None:
                try:
                    total = int(headers.get("Content-Length") or total)
                except (TypeError, ValueError):
                    pass
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                read_bytes += len(chunk)
                if total:
                    report(2 + int(93 * min(read_bytes, total) / total),
                           f"正在下载更新包：{read_bytes / 1048576:.1f} / {total / 1048576:.1f} MB")
                else:
                    report(50, f"正在下载更新包：{read_bytes / 1048576:.1f} MB")
    except Exception as exc:
        try:
            part_path.unlink()
        except OSError:
            pass
        raise RuntimeError(f"下载更新包失败（{_short_error(exc)}）。") from exc
    report(97, "正在校验 SHA256")
    actual = official.sha256_file(part_path).lower()
    if actual != expected:
        try:
            part_path.unlink()
        except OSError:
            pass
        raise RuntimeError(
            f"SHA256 校验失败：期望 {expected[:16]}…，实际 {actual[:16]}…。已删除下载文件，请重试。"
        )
    os.replace(part_path, final_path)
    report(100, "下载完成并校验通过")
    log(f"下载完成并通过 SHA256 校验：{final_path}（{final_path.stat().st_size} 字节）")
    return {"path": str(final_path), "sha256": actual, "reused": False,
            "size": final_path.stat().st_size}


# --------------------------------------------------------------------------- 上游包布局转换

def _zip_names(archive: zipfile.ZipFile) -> list[str]:
    return [name.replace("\\", "/") for name in archive.namelist()]


def _find_prefix(names: list[str], marker: str) -> str | None:
    """找到 marker（如 menyooStuff/）所在的顶层前缀；根目录即 marker 时返回空串。"""
    for name in names:
        index = name.find(marker)
        if index == 0:
            return ""
        if index > 0 and name[index - 1] == "/":
            return name[:index]
    return None


def _copy_entry(source: zipfile.ZipFile, entry: str, dest: zipfile.ZipFile, arcname: str) -> None:
    backend._safe_archive_name(arcname)
    with source.open(entry, "r") as handle, dest.open(arcname, "w") as output:
        shutil.copyfileobj(handle, output, 1024 * 1024)


def _version_from_name(name: str) -> str:
    match = re.search(r"v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?)", str(name or ""))
    return match.group(1) if match else ""


def convert_menyoo_package(package: str | os.PathLike, dest: str | os.PathLike) -> dict:
    """把 Menyoo DX12 上游发布包（或内置载荷包）转换成内部载荷布局。

    上游布局：<根>/bins/<mode>/<dll> + <根>/menyooStuff/ + <根>/addons/menyoo_chaos_pack.dll
    内部布局：bins/<mode>/dxgi.dll + menyooStuff/ + optional/menyoo_chaos_pack.dll
    """
    package_path = Path(package)
    dest_path = Path(dest)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package_path) as source:
        names = _zip_names(source)
        name_set = set(names)
        prefix = _find_prefix(names, "menyooStuff/")
        if prefix is None:
            raise RuntimeError("这个压缩包里没有 menyooStuff 文件夹，不是 Menyoo DX12 更新包。")
        version = ""
        version_entry = f"{prefix}menyooStuff/version.txt"
        if version_entry in name_set:
            try:
                version = source.read(version_entry).decode("utf-8-sig", "replace").strip().lstrip("vV")
            except (KeyError, OSError):
                version = ""
        if not version:
            version = _version_from_name(package_path.name)
        dll_candidates = {
            "both": [f"{prefix}bins/both/MenyooDX12.dll", f"{prefix}bins/both/dxgi.dll",
                     f"{prefix}bins/both/version.dll", f"{prefix}dxgi.dll"],
            "trainer": [f"{prefix}bins/trainer/dxgi.dll", f"{prefix}bins/trainer/MenyooDX12.dll"],
            "online": [f"{prefix}bins/online/dxgi.dll", f"{prefix}bins/online/MenyooDX12.dll"],
        }
        chosen: dict[str, str] = {}
        for mode, candidates in dll_candidates.items():
            for candidate in candidates:
                if candidate in name_set:
                    chosen[mode] = candidate
                    break
        if "both" not in chosen:
            raise RuntimeError("Menyoo 更新包缺少完整版 DLL（bins/both），已停止部署。")
        for mode in ("trainer", "online"):
            chosen.setdefault(mode, chosen["both"])
        chaos_entry = next(
            (name for name in (f"{prefix}addons/{menyoo.CHAOS_NAME}",
                               f"{prefix}optional/{menyoo.CHAOS_NAME}",
                               f"optional/{menyoo.CHAOS_NAME}") if name in name_set),
            "",
        )
        files = 0
        with zipfile.ZipFile(dest_path, "w", zipfile.ZIP_DEFLATED) as output:
            for mode, entry in chosen.items():
                _copy_entry(source, entry, output, f"bins/{mode}/dxgi.dll")
                files += 1
            stuff_prefix = f"{prefix}menyooStuff/"
            for name in names:
                if name.startswith(stuff_prefix) and not name.endswith("/"):
                    _copy_entry(source, name, output, name[len(prefix):])
                    files += 1
            if chaos_entry:
                _copy_entry(source, chaos_entry, output, f"optional/{menyoo.CHAOS_NAME}")
                files += 1
            for extra in (f"{prefix}LICENSE", f"{prefix}LICENSE.txt"):
                if extra in name_set:
                    _copy_entry(source, extra, output, "licenses/MenyooDX12-LICENSE.txt")
                    files += 1
                    break
    return {"version": version, "files": files, "chaos_available": bool(chaos_entry)}


def convert_kerosene_package(package: str | os.PathLike, dest: str | os.PathLike) -> dict:
    """把 Kerosene 上游发布包（larp 版）转换成内部载荷布局。

    上游布局：bin/xinput1_4.dll + mods/ViceHook.dll + mods/Kerosene.asi + mods/Kerosene/
    内部布局：xinput1_4.dll + mods/ViceHook.dll + mods/Kerosene.asi + mods/Kerosene/
    sdl3/SDL3.dll 不部署：官方说明它只在特定手柄需要时才放，且会关掉
    DualSense/DualShock 4 的自适应扳机等效果，VODKA 默认不需要。
    """
    package_path = Path(package)
    dest_path = Path(dest)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package_path) as source:
        names = _zip_names(source)
        name_set = set(names)
        prefix = _find_prefix(names, "mods/Kerosene.asi")
        if prefix is None:
            prefix = _find_prefix(names, "mods/Kerosene/")
        if prefix is None:
            raise RuntimeError("这个压缩包里没有 mods/Kerosene.asi，不是 Kerosene 更新包。")
        loader_entry = next(
            (name for name in (f"{prefix}bin/{kerosene.LOADER_NAME}",
                               f"{prefix}{kerosene.LOADER_NAME}",
                               kerosene.LOADER_NAME) if name in name_set),
            "",
        )
        required = {
            kerosene.LOADER_NAME: loader_entry,
            f"mods/{kerosene.VICEHOOK_NAME}": f"{prefix}mods/{kerosene.VICEHOOK_NAME}",
            f"mods/{kerosene.ASI_NAME}": f"{prefix}mods/{kerosene.ASI_NAME}",
        }
        for arcname, entry in required.items():
            if not entry or entry not in name_set:
                raise RuntimeError(f"Kerosene 更新包不完整：缺少 {arcname}，已停止部署。")
        version = ""
        match = re.search(r"Kerosene-(.+?)-(?:larp|victory-darner)\.zip$", package_path.name, re.I)
        if match:
            version = match.group(1)
        if not version:
            version = _version_from_name(package_path.name)
        files = 0
        with zipfile.ZipFile(dest_path, "w", zipfile.ZIP_DEFLATED) as output:
            for arcname, entry in required.items():
                _copy_entry(source, entry, output, arcname)
                files += 1
            data_prefix = f"{prefix}mods/{kerosene.DATA_NAME}/"
            for name in names:
                if name.startswith(data_prefix) and not name.endswith("/"):
                    _copy_entry(source, name, output, name[len(prefix):])
                    files += 1
            for name in names:
                if name.startswith(f"{prefix}licenses/") and not name.endswith("/"):
                    _copy_entry(source, name, output, name[len(prefix):])
                    files += 1
    return {"version": version, "files": files}


# --------------------------------------------------------------------------- 拖入 Mod 包自动识别

def _archive_names(package_path: Path) -> list[str]:
    """列出压缩包内文件名（ZIP/7Z/RAR），失败返回空列表。"""
    suffix = package_path.suffix.lower()
    try:
        if suffix == ".zip":
            with zipfile.ZipFile(package_path) as archive:
                return _zip_names(archive)
        if suffix == ".7z":
            import py7zr
            with py7zr.SevenZipFile(package_path, "r") as archive:
                return [info.filename for info in archive.list()]
        if suffix == ".rar":
            import subprocess
            import backend
            executable = backend._find_7z()
            completed = subprocess.run([executable, "l", "-slt", str(package_path)],
                                       capture_output=True, text=True, errors="replace", shell=False)
            if completed.returncode != 0:
                return []
            names = []
            for line in completed.stdout.splitlines():
                if line.startswith("Path = "):
                    names.append(line[7:].strip().replace("\\", "/"))
            return names[1:] if names else []
    except Exception:
        return []
    return []


def detect_archive_kind(package: str | os.PathLike) -> dict:
    """识别拖入的 Mod 压缩包类型：menyoo / kerosene / custom（通用 Mod）。"""
    package_path = Path(package)
    result = {"kind": "custom", "label": "通用 Mod 压缩包", "version": _version_from_name(package_path.name)}
    if not package_path.is_file():
        return result
    suffix = package_path.suffix.lower()
    if suffix == ".oiv":
        return {**result, "label": "OpenIV Mod 包 (.oiv)"}
    names = _archive_names(package_path)
    if not names:
        return result
    lowered = [name.lower() for name in names]
    has_menyoo_stuff = any("menyooStuff/".lower() in name for name in lowered)
    has_menyoo_dll = any(
        name.endswith(("menyoodx12.dll", "bins/both/dxgi.dll", "bins/both/version.dll",
                       "bins/trainer/dxgi.dll", "bins/online/dxgi.dll"))
        for name in lowered
    )
    if has_menyoo_stuff and has_menyoo_dll:
        return {"kind": "menyoo", "label": "Menyoo DX12 修改器", "version": result["version"]}
    has_kerosene = any(name.endswith("mods/kerosene.asi") for name in lowered)
    has_vicehook = any(name.endswith("mods/vicehook.dll") for name in lowered)
    if has_kerosene and has_vicehook:
        match = re.search(r"Kerosene-(.+?)-(?:larp|victory-darner)\.zip$", package_path.name, re.I)
        return {"kind": "kerosene", "label": "Kerosene 修改器",
                "version": match.group(1) if match else result["version"]}
    return result


def _is_duplicate_mod_menu(kind: str, target: str | os.PathLike, archive_version: str) -> str:
    """已装同版本或更新的同名修改器时返回已装版本（重复包直接跳过，不重复部署）。"""
    if not archive_version:
        return ""
    installed = ""
    if kind == "menyoo" and menyoo.is_installed(target):
        installed = menyoo.installed_version(target)
    elif kind == "kerosene" and kerosene.is_installed(target):
        installed = kerosene.installed_version(target)
    if installed and backend.parse_version(installed) >= backend.parse_version(archive_version):
        return installed
    return ""


def deploy_archive(package: str | os.PathLike, target: str | os.PathLike,
                   mode: str = menyoo.DEFAULT_MODE, with_chaos: bool = False,
                   custom_mode: str = "auto",
                   log: Log = print, progress: Progress | None = None) -> dict:
    """自动识别并部署一个拖入的 Mod 压缩包（Menyoo / Kerosene / 通用 Mod）。

    与已部署修改器重复的包（同版本或更旧）直接跳过，不重复部署；
    通用 Mod 的相同文件由 custom_mod 按 SHA256 跳过。
    """
    package_path = Path(package).expanduser().resolve()
    detected = detect_archive_kind(package_path)
    kind = detected["kind"]
    log(f"自动识别：{package_path.name} 是{detected['label']}，开始自动部署。")
    if kind == "custom":
        return custom_mod.deploy(package_path, target, mode=custom_mode, log=log, progress=progress)
    duplicate = _is_duplicate_mod_menu(kind, target, detected["version"])
    if duplicate:
        source = SOURCES[kind]
        log(f"已部署 {source['name']} v{duplicate}，与拖入的修改器包重复，跳过部署。"
            f"需要更新请用“从 GitHub 获取最新版并部署”（原作者 {source['author']}，{source['repo_url']}）。")
        if progress:
            progress(100, "重复的修改器已跳过")
        return {
            "status": "latest", "modifier": kind, "version": duplicate,
            "root": str(Path(target).expanduser().resolve()),
            "branch": "", "branch_tag": "VODKA", "mods": str(Path(target) / "mods"),
            "total": 0, "new": 0, "overwritten": 0, "skipped": 0, "moved": 0,
            "backed_up": 0, "backup": "", "duplicate_skipped": True,
            "open_key": "F4", "menu_key": kerosene.MENU_KEY, "note": kerosene.NOTE,
            "mode": mode, "mode_label": menyoo.mode_label(mode), "with_chaos": bool(with_chaos),
        }
    with tempfile.TemporaryDirectory(prefix="vodka-mod-update-") as temporary:
        payload = Path(temporary) / f"{kind}-payload.zip"
        source_package = package_path
        if package_path.suffix.lower() != ".zip":
            staging = Path(temporary) / "extract"
            staging.mkdir()
            log(f"正在解压 {package_path.suffix} 修改器包以识别结构…")
            custom_mod._extract_archive(package_path, staging, log)
            source_package = Path(temporary) / "source.zip"
            with zipfile.ZipFile(source_package, "w", zipfile.ZIP_DEFLATED) as archive:
                for path in sorted(staging.rglob("*")):
                    if path.is_file():
                        archive.write(path, path.relative_to(staging).as_posix())
        if kind == "menyoo":
            converted = convert_menyoo_package(source_package, payload)
            version = converted["version"] or detected["version"] or menyoo.MENYOO_VERSION
            log(f"Menyoo DX12 版本：v{version}（原作者 joeplenty，原仓库 {SOURCES['menyoo']['repo_url']}）")
            result = menyoo.deploy(target, mode=mode, with_chaos=with_chaos,
                                   log=log, progress=progress, package=payload, version=version)
            result["modifier"] = "menyoo"
            return result
        converted = convert_kerosene_package(source_package, payload)
        version = converted["version"] or detected["version"] or kerosene.KEROSENE_VERSION
        log(f"Kerosene 版本：{version}（原作者 ACDevkit，原仓库 {SOURCES['kerosene']['repo_url']}）")
        return kerosene.deploy(target, log=log, progress=progress, package=payload, version=version)


def update_and_deploy(kind: str, target: str | os.PathLike, cache_root: str | os.PathLike,
                      mode: str = menyoo.DEFAULT_MODE, with_chaos: bool = False,
                      log: Log = print, progress: Progress | None = None) -> dict:
    """从 GitHub 原仓库获取最新版、校验下载、部署到 VODKA 目录，返回结果与发布说明。"""
    source = source_info(kind)
    log(f"正在查询 GitHub 原仓库最新版：{source['repo_url']}（原作者 {source['author']}）")
    if progress:
        progress(2, "正在查询 GitHub 原仓库最新版")
    release = fetch_latest(kind)
    log(f"原仓库最新版：{release['name']} {release['tag']}（{release['published_at'][:10]}）")
    cache_folder = Path(cache_root) / kind / re.sub(r"[^0-9A-Za-z._-]+", "_", release["tag"])
    downloaded = download_release(
        release, cache_folder, log=log,
        progress=(lambda value, text: progress(3 + int(value * 0.37), text)) if progress else None,
    )
    deploy_progress = (lambda value, text: progress(40 + int(value * 0.6), text)) if progress else None
    result = deploy_archive(downloaded["path"], target, mode=mode, with_chaos=with_chaos,
                            log=log, progress=deploy_progress)
    result["release"] = release
    result["downloaded"] = downloaded
    return result
