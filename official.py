"""从 VODKA 官网 / 官方镜像读取版本列表并下载全量包（含 SHA256 校验）。"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

import backend

Log = Callable[[str], object]
Progress = Callable[[int, str], object]

OFFICIAL_SITE_URL = "https://vodka.build/"
# 与 VODKA 启动器内置更新器一致：官方域名代码托管 + 官方镜像 + GitHub 备用
OFFICIAL_RELEASE_ENDPOINTS = (
    "https://git.vodka.build/api/v1/repos/skuza/vodka/releases?limit=50",
    "https://git.gtahub.st/api/v1/repos/skuza/vodka/releases?limit=50",
    "https://api.github.com/repos/skuza-oss/vodka/releases?per_page=50",
)
# 官网/官方镜像都不可用时的兜底：官方镜像站上的社区备份（仍按同版本 SHA256SUMS.txt 校验）
BACKUP_RELEASE_ENDPOINTS = (
    "https://git.gtahub.st/api/v1/repos/AlphaJack/vodka_backup/releases",
)
BACKUP_LABEL = "社区备份镜像 AlphaJack/vodka_backup（git.gtahub.st）"
WINDOWS_ASSET_NAME = "vodka-win64.zip"
SUMS_ASSET_NAME = "SHA256SUMS.txt"
DOWNLOAD_FOLDER = "VODKA全量包"
_USER_AGENT = "VodkaDeployer/1.5.4 (official VODKA release fetcher)"


def _host(url: str) -> str:
    try:
        return urllib.parse.urlsplit(url).netloc or url
    except ValueError:
        return url


def _short_error(exc: Exception) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        return f"HTTP {exc.code}"
    if isinstance(exc, urllib.error.URLError):
        reason = getattr(exc, "reason", None)
        return str(reason or exc)[:120]
    text = str(exc).strip().replace("\n", " ")
    return (text or exc.__class__.__name__)[:120]


def _request(url: str, timeout: float = 15.0):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": _USER_AGENT,
            "Accept": "application/json, application/octet-stream, text/plain, */*",
        },
    )
    return urllib.request.urlopen(request, timeout=timeout)


def _normalize_release(raw: dict, source: str) -> dict | None:
    if not isinstance(raw, dict) or raw.get("draft"):
        return None
    tag = str(raw.get("tag_name") or raw.get("name") or "").strip()
    if not tag:
        return None
    assets = raw.get("assets") or []
    zip_asset = None
    sums_asset = None
    fallback_zip = None
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = str(asset.get("name") or "").strip()
        url = str(asset.get("browser_download_url") or asset.get("download_url") or "").strip()
        if not name or not url:
            continue
        item = {"name": name, "url": url, "size": int(asset.get("size") or 0)}
        low = name.lower()
        if low == WINDOWS_ASSET_NAME.lower():
            zip_asset = item
        elif low == SUMS_ASSET_NAME.lower():
            sums_asset = item
        elif low.endswith(WINDOWS_ASSET_NAME.lower()) and fallback_zip is None:
            fallback_zip = item
    if zip_asset is None:
        zip_asset = fallback_zip
    if zip_asset is None:
        return None
    version = backend.parse_version(tag)
    version_text = tag if tag.lower().startswith("v") else f"v{tag}"
    return {
        "tag": tag,
        "version": version,
        "version_text": version_text,
        "name": str(raw.get("name") or tag),
        "prerelease": bool(raw.get("prerelease")),
        "published_at": str(raw.get("published_at") or raw.get("created_at") or ""),
        "html_url": str(raw.get("html_url") or ""),
        "notes": str(raw.get("body") or ""),
        "zip": zip_asset,
        "sums": sums_asset,
        "source": source,
        "source_host": _host(source),
    }


def _collect_releases(endpoint: str, timeout: float) -> list[dict]:
    with _request(endpoint, timeout=timeout) as response:
        payload = response.read()
    data = json.loads(payload.decode("utf-8", "replace"))
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        data = data["data"]
    if not isinstance(data, list):
        raise RuntimeError("返回格式不是版本列表")
    releases: list[dict] = []
    seen: set[str] = set()
    for raw in data:
        item = _normalize_release(raw, endpoint)
        if not item:
            continue
        key = item["tag"].lower()
        if key in seen:
            continue
        seen.add(key)
        releases.append(item)
    if not releases:
        raise RuntimeError("没有找到带 vodka-win64.zip 的 Windows 版本")
    releases.sort(key=lambda rel: rel["version"], reverse=True)
    return releases


def fetch_official_releases(timeout: float = 8.0) -> dict:
    """依次查询官方发布接口；全部不可用时退回官方镜像站上的社区备份。"""
    errors: list[str] = []
    for endpoint in OFFICIAL_RELEASE_ENDPOINTS:
        try:
            releases = _collect_releases(endpoint, timeout)
            return {
                "releases": releases,
                "source": endpoint,
                "source_host": _host(endpoint),
                "source_label": _host(endpoint),
                "fallback": False,
                "errors": errors,
            }
        except Exception as exc:  # 网络/格式错误都换下一个官方来源
            errors.append(f"{_host(endpoint)}：{_short_error(exc)}")
    for endpoint in BACKUP_RELEASE_ENDPOINTS:
        try:
            releases = _collect_releases(endpoint, timeout)
            return {
                "releases": releases,
                "source": endpoint,
                "source_host": _host(endpoint),
                "source_label": BACKUP_LABEL,
                "fallback": True,
                "errors": errors,
            }
        except Exception as exc:
            errors.append(f"{_host(endpoint)} 备份：{_short_error(exc)}")
    detail = "；".join(errors) if errors else "官方来源均无响应"
    raise RuntimeError(f"无法从官网获取版本列表（{detail}）。可点“打开官网”手动下载，或把已有全量包拖到上方。")


def parse_sums(text: str) -> dict[str, str]:
    """解析 SHA256SUMS.txt，返回 {小写文件名: sha256}。"""
    mapping: dict[str, str] = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        match = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
        if match:
            mapping[Path(match.group(2)).name.lower()] = match.group(1).lower()
            continue
        match = re.match(r"^SHA256\s*\((.+?)\)\s*=\s*([0-9a-fA-F]{64})\s*$", line, re.I)
        if match:
            mapping[Path(match.group(1)).name.lower()] = match.group(2).lower()
    return mapping


def sha256_file(path: str | os.PathLike) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _response_total(response, fallback: int) -> int:
    headers = getattr(response, "headers", None)
    if headers is None:
        return fallback
    try:
        value = headers.get("Content-Length") or headers.get("content-length")
        return int(value) if value else fallback
    except (TypeError, ValueError):
        return fallback


def download_official_package(release: dict, dest_root: str | os.PathLike | None = None,
                              log: Log = print, progress: Progress | None = None) -> dict:
    """下载所选版本全量包到 下载\\VODKA全量包\\<版本>\\，并按同一版本的 SHA256SUMS.txt 校验。"""
    if not isinstance(release, dict):
        raise RuntimeError("请先选择要下载的版本。")
    zip_info = release.get("zip") or {}
    zip_url = str(zip_info.get("url") or "").strip()
    if not zip_url:
        raise RuntimeError("该版本没有 Windows 全量包 vodka-win64.zip。")
    sums_info = release.get("sums") or {}
    sums_url = str(sums_info.get("url") or "").strip()
    if not sums_url:
        raise RuntimeError("该版本没有提供 SHA256SUMS.txt，无法校验文件，已取消下载。")
    tag = str(release.get("tag") or "unknown")
    safe_tag = re.sub(r"[^0-9A-Za-z._-]+", "_", tag).strip("._") or "release"
    folder = Path(dest_root) if dest_root else (Path.home() / "Downloads" / DOWNLOAD_FOLDER / safe_tag)
    folder.mkdir(parents=True, exist_ok=True)
    zip_name = Path(str(zip_info.get("name") or WINDOWS_ASSET_NAME)).name
    final_path = folder / zip_name
    sums_path = folder / SUMS_ASSET_NAME

    if progress:
        progress(1, "正在读取 SHA256SUMS.txt")
    log(f"读取 {tag} 的校验文件：{sums_url}")
    with _request(sums_url, timeout=30) as response:
        sums_bytes = response.read()
    sums_text = sums_bytes.decode("utf-8-sig", "replace")
    sums_path.write_text(sums_text, encoding="utf-8")
    expected = parse_sums(sums_text).get(zip_name.lower())
    if not expected:
        raise RuntimeError(f"SHA256SUMS.txt 中没有 {zip_name} 的校验值，已取消下载。")

    if final_path.is_file():
        existing_sha = sha256_file(final_path)
        if existing_sha == expected:
            log(f"本地已有 {zip_name} 且 SHA256 一致，跳过下载：{final_path}")
            if progress:
                progress(100, "本地文件已存在并通过校验")
            return {
                "path": str(final_path), "tag": tag, "name": zip_name,
                "sha256": existing_sha, "expected_sha256": expected,
                "size": final_path.stat().st_size, "sums_path": str(sums_path),
                "source": release.get("source_host") or release.get("source") or "",
                "reused": True,
            }
        log("本地已有同名文件但 SHA256 不一致，将重新下载。")

    part_path = folder / (zip_name + ".part")
    if part_path.exists():
        part_path.unlink()
    total = int(zip_info.get("size") or 0)
    log(f"开始下载 {tag} 全量包：{zip_url}")
    read_bytes = 0
    last_emit = 0.0
    with _request(zip_url, timeout=60) as response, part_path.open("wb") as output:
        total = _response_total(response, total)
        while True:
            chunk = response.read(1024 * 1024)
            if not chunk:
                break
            output.write(chunk)
            read_bytes += len(chunk)
            now = time.time()
            if progress and (now - last_emit >= 0.2 or (total and read_bytes >= total)):
                if total:
                    percent = min(99, max(2, int(2 + 96 * read_bytes / total)))
                    text = f"正在下载 {tag}：{read_bytes / 1048576:.1f} / {total / 1048576:.1f} MB"
                else:
                    percent = 50
                    text = f"正在下载 {tag}：{read_bytes / 1048576:.1f} MB"
                progress(percent, text)
                last_emit = now
    if progress:
        progress(99, "正在校验 SHA256")
    actual = sha256_file(part_path)
    if actual.lower() != expected:
        try:
            part_path.unlink()
        except OSError:
            pass
        raise RuntimeError(
            f"SHA256 校验失败：期望 {expected[:16]}…，实际 {actual[:16]}…。已删除下载文件，请重试或到官网手动下载。"
        )
    os.replace(part_path, final_path)
    if progress:
        progress(100, "下载完成并校验通过")
    log(f"下载完成并通过 SHA256 校验：{final_path}（{final_path.stat().st_size} 字节）")
    return {
        "path": str(final_path), "tag": tag, "name": zip_name,
        "sha256": actual, "expected_sha256": expected,
        "size": final_path.stat().st_size, "sums_path": str(sums_path),
        "source": release.get("source_host") or release.get("source") or "",
        "reused": False,
    }
