"""VODKA 一键部署助手自身云端更新 + 功能申请入口。

更新源：GitHub 仓库 LingQiSui0793/vodka-deployer 的 Releases。
Release 需包含便携版 ZIP 与 SHA256SUMS.txt（校验通过才安装）。
功能申请：打开仓库 Issue 新建页（预填模板字段），作者在 Issues 页查看。
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Callable
from urllib.parse import quote

import backend
import official

Log = Callable[[str], object]
Progress = Callable[[int, str], object]

REPO_OWNER = "LingQiSui0793"
REPO_NAME = "vodka-deployer"
REPO_URL = f"https://github.com/{REPO_OWNER}/{REPO_NAME}"
API_LATEST = f"https://api.github.com/repos/{REPO_OWNER}/{REPO_NAME}/releases/latest"
EXE_NAME = "Vodka一键部署助手.exe"
# 功能申请接收邮箱（FormSubmit 表单服务转发，首次提交需在邮箱点激活确认）
FEATURE_REQUEST_EMAIL = "a17a68c98028e6fbfde9fab408570f82"  # FormSubmit 随机别名，不暴露真实邮箱


def feature_request_url(title: str, feature: str, scenario: str, contact: str, version: str) -> str:
    body_parts = [f"**想要的功能**\n{feature.strip()}"]
    if scenario.strip():
        body_parts.append(f"**使用场景**\n{scenario.strip()}")
    if contact.strip():
        body_parts.append(f"**联系方式**\n{contact.strip()}")
    body_parts.append(f"**软件版本**\nv{version}")
    title = title.strip() or "功能申请"
    if not title.startswith("[功能申请]"):
        title = f"[功能申请] {title}"
    return (f"{REPO_URL}/issues/new?template=feature_request.yml"
            f"&title={quote(title)}&feature={quote(feature.strip())}"
            f"&scenario={quote(scenario.strip())}&contact={quote(contact.strip())}"
            f"&version={quote('v' + version)}")


def submit_feature_request(title: str, feature: str, scenario: str,
                           contact: str, version: str) -> None:
    """通过 FormSubmit 把功能申请直接发到作者邮箱；失败抛 RuntimeError。"""
    if not FEATURE_REQUEST_EMAIL:
        raise RuntimeError("功能申请邮箱未配置。")
    import requests
    payload = {
        "_subject": f"[功能申请] {title.strip() or '新功能申请'}（VODKA 一键部署助手 v{version}）",
        "_template": "table",
        "想要的功能": feature.strip(),
        "使用场景": scenario.strip() or "（未填）",
        "联系方式": contact.strip() or "（未填）",
        "软件版本": f"v{version}",
    }
    try:
        response = requests.post(
            f"https://formsubmit.co/ajax/{FEATURE_REQUEST_EMAIL}",
            json=payload, timeout=30,
            headers={"Accept": "application/json", "User-Agent": "VodkaDeployer",
                     "Referer": REPO_URL, "Origin": "https://github.com"})
    except Exception as exc:
        raise RuntimeError(f"提交失败：无法连接表单服务（{exc}）。") from exc
    if response.status_code != 200:
        raise RuntimeError(f"提交失败：表单服务返回 HTTP {response.status_code}。")
    try:
        data = response.json()
    except ValueError:
        data = {}
    if str(data.get("success", "")).lower() not in ("true", "1"):
        message = str(data.get("message") or "")
        if "activation" in message.lower() or "activate" in message.lower():
            raise RuntimeError("表单服务尚未激活：请作者先到邮箱点击 FormSubmit 的激活确认邮件。")
        raise RuntimeError(f"提交失败：{message or '表单服务未确认接收。'}")


def normalize_release(raw: dict) -> dict:
    assets = raw.get("assets") or []
    zip_asset = None
    sums_asset = None
    for asset in assets:
        name = asset.get("name") or ""
        if name.lower().endswith(".zip") and "便携版" in name:
            zip_asset = asset
        elif name.lower() == "sha256sums.txt":
            sums_asset = asset
    if zip_asset is None:
        for asset in assets:
            if (asset.get("name") or "").lower().endswith(".zip"):
                zip_asset = asset
                break
    tag = raw.get("tag_name") or ""
    return {
        "name": "VODKA 一键部署助手",
        "author": REPO_OWNER,
        "repo_url": REPO_URL,
        "tag": tag,
        "version": tag.lstrip("vV"),
        "title": raw.get("name") or tag,
        "published_at": raw.get("published_at") or "",
        "html_url": raw.get("html_url") or f"{REPO_URL}/releases",
        "notes": raw.get("body") or "",
        "asset": zip_asset,
        "sums": sums_asset,
    }


def fetch_latest() -> dict:
    import requests
    try:
        response = requests.get(API_LATEST, timeout=30,
                                headers={"Accept": "application/vnd.github+json",
                                         "User-Agent": "VodkaDeployer"})
    except Exception as exc:
        raise RuntimeError(f"无法连接 GitHub 检查软件更新：{exc}") from exc
    if response.status_code == 404:
        raise RuntimeError("GitHub 仓库还没有发布任何版本，暂时无法云端更新。")
    if response.status_code != 200:
        return _fallback_latest(response.status_code)
    release = normalize_release(response.json())
    if not release["asset"]:
        raise RuntimeError("最新 Release 里没有便携版 ZIP，无法云端更新，请到 GitHub 手动下载。")
    return release


def _fallback_latest(api_status: int) -> dict:
    """API 限流（403 等）时走 github.com 跳转拿 tag，按固定文件名拼下载地址。"""
    import modifier_updates
    import requests
    try:
        tag = modifier_updates.latest_tag_via_redirect(REPO_URL)
    except Exception as exc:
        raise RuntimeError(
            f"检查软件更新失败：GitHub 接口返回 HTTP {api_status}（多为限流），"
            "备用通道也失败，请稍后再试。") from exc
    base = f"{REPO_URL}/releases/download/{tag}"
    asset_name = f"VodkaDeployer-portable-{tag}.zip"
    raw = {"tag_name": tag, "name": tag,
           "html_url": f"{REPO_URL}/releases/tag/{tag}",
           "body": "（GitHub 接口限流，更新说明请到发布页查看。）",
           "assets": [{"name": asset_name, "browser_download_url": f"{base}/{asset_name}", "size": 0},
                      {"name": "SHA256SUMS.txt",
                       "browser_download_url": f"{base}/SHA256SUMS.txt", "size": 0}]}
    return normalize_release(raw)


def is_newer(release_version: str, current_version: str) -> bool:
    return backend.parse_version(release_version) > backend.parse_version(current_version)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_and_stage(release: dict, updates_root: Path, log: Log = print,
                       progress: Progress | None = None) -> Path:
    """下载便携版 ZIP、校验 SHA256、解压，返回含 EXE 的新版文件夹。"""
    import requests
    asset = release["asset"]
    sums = release.get("sums")
    if not sums:
        raise RuntimeError("最新 Release 缺少 SHA256SUMS.txt，为安全起见拒绝自动更新，请到 GitHub 手动下载。")
    folder = updates_root / re.sub(r"[^0-9A-Za-z._-]+", "_", release["tag"] or "latest")
    folder.mkdir(parents=True, exist_ok=True)
    sums_path = folder / "SHA256SUMS.txt"
    response = requests.get(sums["browser_download_url"], timeout=60,
                            headers={"User-Agent": "VodkaDeployer"})
    response.raise_for_status()
    sums_path.write_bytes(response.content)
    expected = official.parse_sums(sums_path.read_text(encoding="utf-8", errors="replace")).get(asset["name"].lower())
    if not expected:
        raise RuntimeError(f"SHA256SUMS.txt 里没有 {asset['name']} 的校验值，拒绝自动更新。")
    zip_path = folder / asset["name"]
    if not (zip_path.exists() and _sha256(zip_path) == expected):
        log(f"正在下载新版 {release['tag']}（{asset['size'] / 1024 / 1024:.0f} MB）…")
        downloaded = 0
        part = zip_path.with_suffix(zip_path.suffix + ".part")
        with requests.get(asset["browser_download_url"], timeout=120, stream=True,
                          headers={"User-Agent": "VodkaDeployer"}) as stream:
            stream.raise_for_status()
            with part.open("wb") as handle:
                for chunk in stream.iter_content(1024 * 256):
                    handle.write(chunk)
                    downloaded += len(chunk)
                    if progress and asset["size"]:
                        progress(min(90, int(downloaded * 90 / asset["size"])), "正在下载新版")
        if _sha256(part) != expected:
            part.unlink(missing_ok=True)
            raise RuntimeError("下载文件 SHA256 校验不通过，已删除，请重试或到 GitHub 手动下载。")
        part.replace(zip_path)
    log("SHA256 校验通过，正在解压新版…")
    staging = folder / "staging"
    if staging.exists():
        import shutil
        shutil.rmtree(staging)
    staging.mkdir()
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            relative = backend._safe_archive_name(info.filename.rstrip("/"))
            if not relative:
                continue
            destination = backend._assert_safe_destination(staging, relative)
            if info.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, destination.open("wb") as output:
                import shutil
                shutil.copyfileobj(source, output, 1024 * 1024)
    for exe in staging.rglob(EXE_NAME):
        if progress:
            progress(100, "新版已准备好")
        return exe.parent
    raise RuntimeError("下载包里没有找到主程序，无法自动更新。")


def install_dir() -> Path | None:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return None


def apply_update(staged_app_dir: Path, target_dir: Path, log: Log = print) -> Path:
    """写一个等待本进程退出后替换文件并重启的脚本，启动后由调用方退出软件。"""
    script = staged_app_dir.parent / "apply-update.bat"
    pid = os.getpid()
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        f"echo 正在更新 VODKA 一键部署助手，请稍候…",
        f":wait",
        f'tasklist /FI "PID eq {pid}" 2>nul | find "{pid}" >nul',
        "if not errorlevel 1 (timeout /t 1 /nobreak >nul & goto wait)",
        f'rmdir /s /q "{target_dir}\\_internal" 2>nul',
        f'robocopy "{staged_app_dir}" "{target_dir}" /E /NFL /NDL /NJH /NJS >nul',
        f'start "" "{target_dir}\\{EXE_NAME}"',
        f'rmdir /s /q "{staged_app_dir.parent}" 2>nul',
    ]
    script.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    log("更新脚本已准备，软件将自动重启完成更新。")
    subprocess.Popen(["cmd", "/c", str(script)],
                     creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
    return script
