"""DLSS5 + MFG 4x 兼容补丁一键安装/卸载。

补丁作者：华 / 凌柒穗。基于 VODKA v0.9.2 源码的兼容构建，让 RTX 40 系
在 MFG Unlocker 3x/4x 插帧时也能同时开启 DLSS 5 神经渲染（官方/Continued
在 4x 时会暂停神经渲染）。安装即用 compat exe 替代原主程序（Continued
独有功能没有），卸载切回原 exe，不动游戏本体与运行库。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

import psutil

import backend
import vodka_layout

AUTHOR = "华 / 凌柒穗"
PATCH_VERSION = "v20"
EXE_NAME = "vodka-compat-v20.exe"
BAT_NAME = "launch-vodka-dlss5-mfg-compat.bat"
SHORTCUT_NAME = "VODKA DLSS5+MFG兼容.lnk"
STATE_NAME = ".dlss5-mfg-compat-state.json"
_ASSET_NAME = "dlss5-mfg-compat-v20.zip"
_EXE_SHA256 = "5d4a5fd88a885e3933f4dc14c6476e582444b1b9dab953549a00decf8b6a3cf7"

_BAT_TEXT = """@echo off
setlocal
rem DLSS5 (openNR) + MFG Unlocker 3x/4x compat launcher. Author: Hua / LingQiSui
rem Close the launcher fully before running this script.
set "LARP_NR_MFG_COMPAT=1"
set "LARP_SL_REFLEX_SLEEP=1"
set "LARP_NR_TEMPORAL_BLEND=0.8"
set "LARP_NR_RATIO_CLAMP=0.01"
set "LARP_NR_DETAIL_STABILIZE=0.02"
set "LARP_NR_FREEZE=0"
set "LARP_NR_MOTION_RELEASE=0.5"
echo Starting VODKA DLSS5+MFG compat from: %~dp0
if exist "%~dp0vodka-continued-launcher.exe" (
  start "" "%~dp0vodka-continued-launcher.exe"
  exit /b 0
)
if exist "%~dp0vodka-launcher.exe" (
  start "" "%~dp0vodka-launcher.exe"
  exit /b 0
)
echo Could not find a VODKA launcher next to this .bat file.
pause
"""


def embedded_package() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / _ASSET_NAME


def gpu_series() -> tuple[int | None, str]:
    """返回 (RTX 代数, 显卡名)。40=适用，20/30=不适用，50=不需要，None=未识别。"""
    gpu = str(backend.get_system_info().get("gpu") or "")
    match = re.search(r"RTX\s*([2-5])0\d{2}", gpu, re.I)
    if match:
        return int(match.group(1)) * 10, gpu
    return None, gpu


def _config_path() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "app.skuza.vodka" / "launcher-config.json"


def _read_config() -> tuple[Path, dict]:
    config = _config_path()
    if not config.is_file():
        raise RuntimeError(f"找不到启动器配置：{config}（请先打开一次 VODKA 启动器生成配置）")
    data = json.loads(config.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise RuntimeError("启动器配置格式异常，已停止操作。")
    return config, data


def _current_larp_exe(data: dict) -> str:
    paths = data.get("paths")
    value = (paths.get("larpExe") if isinstance(paths, dict) else None) or data.get("larpExe")
    return str(value or "")


def _set_larp_exe(data: dict, exe_path: str) -> None:
    paths = data.get("paths")
    if isinstance(paths, dict) and "larpExe" in paths:
        paths["larpExe"] = exe_path
    if "larpExe" in data or not isinstance(paths, dict):
        data["larpExe"] = exe_path


def _write_config(config: Path, data: dict) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = config.with_name(f"launcher-config.backup-before-compat-{stamp}.json")
    shutil.copy2(config, backup)
    config.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return backup


def _running() -> list[str]:
    names = set(backend.vodka_running_processes())
    for process in psutil.process_iter(["name"]):
        try:
            name = (process.info.get("name") or "").lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if name == EXE_NAME or name.startswith("vodka-compat"):
            names.add(name)
    return sorted(names)


def _assert_stopped() -> None:
    running = _running()
    if running:
        raise RuntimeError(
            "检测到 VODKA 游戏/启动器正在运行（" + "、".join(running) + "）。"
            "请先完全关闭游戏和启动器再操作，否则配置会被启动器退出时覆盖回去。"
        )


def status(root: str | os.PathLike) -> dict:
    root_path = Path(root).expanduser() if str(root or "").strip() else None
    series, gpu = gpu_series()
    installed = False
    current = ""
    try:
        _config, data = _read_config()
        current = _current_larp_exe(data)
        installed = Path(current).name.lower() == EXE_NAME if current else False
    except Exception:
        pass
    is_lmb = bool(root_path and vodka_layout.is_lmb_dir(root_path))
    return {
        "applicable": not is_lmb,
        "target_kind": "lmb" if is_lmb else ("vodka" if root_path and vodka_layout.is_vodka_dir(root_path) else None),
        "not_applicable_reason": ("不适用：DLSS5+MFG 兼容补丁是 VODKA 专属，LMB 不能安装，也不需要。"
                                  if is_lmb else ""),
        "gpu": gpu,
        "series": series,
        "installed": installed,
        "current_exe": current,
        "exe_present": bool(root_path and (root_path / EXE_NAME).is_file()),
        "package_available": embedded_package().is_file(),
    }


def install(root: str | os.PathLike, log=print) -> dict:
    root_path = Path(root).expanduser().resolve()
    if vodka_layout.is_lmb_dir(root_path):
        raise RuntimeError("不适用：DLSS5+MFG 兼容补丁是 VODKA 专属，LMB 不能安装，已拦截。")
    if not root_path.is_dir() or not vodka_layout.is_vodka_dir(root_path):
        raise RuntimeError(f"不是有效的 VODKA 目录：{root_path}")
    series, gpu = gpu_series()
    if series in (20, 30):
        raise RuntimeError(f"当前显卡 {gpu} 为 RTX {series} 系，本补丁不适用（20/30 系开启后会 GPU 挂死，已拦截）。")
    if series == 50:
        raise RuntimeError(f"当前显卡 {gpu} 为 RTX 50 系，原生支持 DLSS5 + MFG，不需要本补丁。")
    if series is None:
        log(f"警告：未识别显卡型号（{gpu or '未知'}），补丁仅适用于 RTX 40 系，请自行确认。")
    _assert_stopped()
    package = embedded_package()
    if not package.is_file():
        raise RuntimeError(f"内置补丁包缺失：{package}（离线包不完整，请重新下载部署助手）")

    config, data = _read_config()
    previous = _current_larp_exe(data)
    if Path(previous).name.lower() == EXE_NAME:
        previous = ""
        state_file = root_path / STATE_NAME
        if state_file.is_file():
            try:
                previous = str(json.loads(state_file.read_text(encoding="utf-8")).get("previous_larp_exe") or "")
            except Exception:
                previous = ""

    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        if EXE_NAME not in names:
            raise RuntimeError("内置补丁包内容异常：缺少 compat exe。")
        payload = archive.read(EXE_NAME)
    digest = hashlib.sha256(payload).hexdigest()
    if digest != _EXE_SHA256:
        raise RuntimeError("内置补丁 exe SHA256 校验不符，已停止安装。")
    exe_path = root_path / EXE_NAME
    exe_path.write_bytes(payload)
    bat_path = root_path / BAT_NAME
    bat_path.write_text(_BAT_TEXT, encoding="ascii", newline="\r\n")
    log(f"已写入 {exe_path}（SHA256 校验通过）与启动脚本 {bat_path}")

    state = {
        "patch_version": PATCH_VERSION,
        "author": AUTHOR,
        "previous_larp_exe": previous,
        "installed_at": datetime.now().isoformat(timespec="seconds"),
    }
    (root_path / STATE_NAME).write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    _set_larp_exe(data, str(exe_path))
    backup = _write_config(config, data)
    log(f"启动器配置已切换到 compat exe，原配置备份：{backup}")

    shortcut = backend._save_shortcut(
        backend.desktop_directory() / SHORTCUT_NAME,
        bat_path, root_path,
        f"VODKA DLSS5+MFG 兼容补丁 {PATCH_VERSION}（作者：{AUTHOR}）",
        f"{exe_path},0",
    )
    backend._notify_shell_icons_changed()
    log(f"桌面快捷方式已创建：{shortcut}")
    return {"exe": str(exe_path), "bat": str(bat_path), "shortcut": shortcut,
            "config_backup": str(backup), "previous_larp_exe": previous}


def uninstall(root: str | os.PathLike, log=print) -> dict:
    root_path = Path(root).expanduser().resolve()
    if vodka_layout.is_lmb_dir(root_path):
        raise RuntimeError("不适用：当前是 LMB 目录，DLSS5+MFG 兼容补丁从未安装到 LMB，无需卸载。")
    _assert_stopped()
    config, data = _read_config()
    previous = ""
    state_file = root_path / STATE_NAME
    if state_file.is_file():
        try:
            previous = str(json.loads(state_file.read_text(encoding="utf-8")).get("previous_larp_exe") or "")
        except Exception:
            previous = ""
    if not previous or Path(previous).name.lower() == EXE_NAME:
        pair = vodka_layout.launcher_pair(root_path)
        if not pair:
            raise RuntimeError("找不到可切回的原主程序，请手动在启动器配置里改回原 exe。")
        previous = str(root_path / pair[0])
    _set_larp_exe(data, previous)
    backup = _write_config(config, data)
    log(f"启动器配置已切回：{previous}（备份：{backup}）")
    removed = []
    for path in (root_path / EXE_NAME, root_path / BAT_NAME, state_file,
                 backend.desktop_directory() / SHORTCUT_NAME):
        try:
            if path.exists():
                path.unlink()
                removed.append(str(path))
        except OSError as exc:
            log(f"删除失败（可手动删）：{path}：{exc}")
    backend._notify_shell_icons_changed()
    return {"restored_exe": previous, "config_backup": str(backup), "removed": removed}
