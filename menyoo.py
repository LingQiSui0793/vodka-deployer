"""Menyoo DX12 修改器部署后端（VODKA mods 文件夹模式）。

只写入 <VODKA目录>\\mods\\：
- mods\\MenyooDX12.dll              （按模式取自内置载荷 bins\\<mode>\\dxgi.dll）
- mods\\menyooStuff\\                （配置、语言、预览图卡、脚本等全量）
- mods\\menyooStuff\\plugins\\menyoo_chaos_pack.dll（可选 Chaos 插件）

不改 dxgi.dll / version.dll / 游戏本体；被覆盖的旧文件先移到
<VODKA目录>\\mods.bak-menyoo-<时间>\\，内容一致的文件自动跳过。
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
import zipfile
from collections import deque
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Callable

import backend
import vodka_layout

Log = Callable[[str], object]
Progress = Callable[[int, str], object]

MENYOO_VERSION = "4.1.0"
DLL_NAME = "MenyooDX12.dll"
STUFF_NAME = "menyooStuff"
CHAOS_NAME = "menyoo_chaos_pack.dll"
PAYLOAD_NAME = f"menyoo-dx12-v{MENYOO_VERSION}-payload.zip"
PAYLOAD_SHA256 = "a3584531c06a821284dc7c293f977601f92497fdbf0965cb64bc17d960e78732"
PAYLOAD_FILES = 871
PAYLOAD_BYTES = 76832625

MODES = {
    "both": "完整版：Trainer + Online Co-Op",
    "trainer": "单人修改器：Trainer",
    "online": "联机合作：Online Co-Op",
}
DEFAULT_MODE = "both"

_SKIP_DIR_NAMES = {"$Recycle.Bin", "System Volume Information", "Config.Msi", "Recovery", "$WinREAgent"}
_OPEN_KEY_RE = re.compile(r"(?im)^\s*open_key\s*=\s*(\S+)")
_VK_NAMES = {
    9: "Tab", 13: "Enter", 19: "Pause", 27: "Esc", 32: "Space", 33: "PageUp", 34: "PageDown",
    35: "End", 36: "Home", 44: "PrintScreen", 45: "Insert", 145: "ScrollLock",
    **{code: f"F{index}" for index, code in enumerate(range(112, 124), start=1)},
}


# --------------------------------------------------------------------------- 内置载荷

def payload_package() -> Path:
    """返回开发目录或 PyInstaller 临时资源目录中的 Menyoo 内置载荷。"""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / PAYLOAD_NAME


def payload_available() -> bool:
    return payload_package().is_file()


def payload_info() -> dict:
    """返回内置载荷的存在状态、大小与 SHA256（供自检与界面显示）。"""
    path = payload_package()
    exists = path.is_file()
    return {
        "path": str(path),
        "available": exists,
        "bytes": path.stat().st_size if exists else 0,
        "sha256": sha256_file(path) if exists else "",
    }


def mode_label(mode: str) -> str:
    return MODES.get(mode, str(mode))


# --------------------------------------------------------------------------- 查找 VODKA 目录

def is_vodka_dir(path: str | os.PathLike | None) -> bool:
    if not path:
        return False
    candidate = Path(path).expanduser()
    try:
        return vodka_layout.is_vodka_dir(candidate)
    except OSError:
        return False


def _shortcut_vodka_dirs() -> list[str]:
    """读取桌面与开始菜单里名字带 vodka 的快捷方式，返回有效的 VODKA 目录。"""
    found: list[str] = []
    try:
        import win32com.client  # type: ignore
    except Exception:
        return found
    home = Path.home()
    appdata = os.environ.get("APPDATA", "")
    program_data = os.environ.get("ProgramData", "")
    roots = [
        home / "Desktop",
        Path(os.environ.get("PUBLIC", r"C:\Users\Public")) / "Desktop",
        Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" if appdata else None,
        Path(program_data) / "Microsoft" / "Windows" / "Start Menu" / "Programs" if program_data else None,
    ]
    try:
        shell = win32com.client.Dispatch("WScript.Shell")
    except Exception:
        return found
    seen = set()
    for root in roots:
        if root is None or not root.is_dir():
            continue
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if not name.startswith(".")]
            for filename in files:
                if not filename.lower().endswith(".lnk") or "vodka" not in filename.lower():
                    continue
                link = Path(current) / filename
                key = str(link).lower()
                if key in seen:
                    continue
                seen.add(key)
                try:
                    target = str(shell.CreateShortcut(str(link)).TargetPath or "")
                except Exception:
                    continue
                if not target or not vodka_layout.is_vodka_program_name(Path(target).name):
                    continue
                folder = Path(target).parent
                if is_vodka_dir(folder):
                    resolved = str(folder.resolve())
                    if resolved not in found:
                        found.append(resolved)
    return found


def _find_vodka_on_other_drives() -> str | None:
    """在系统盘以外的固定磁盘上按 3 层广度优先查找 VODKA 目录。"""
    system_drive = os.environ.get("SystemDrive", "C:").strip().rstrip("\\").upper()
    for letter_drive in backend.available_fixed_drives():
        if letter_drive.strip().rstrip("\\").upper() == system_drive:
            continue
        root = Path(letter_drive + "\\")
        if not root.is_dir():
            continue
        queue: deque[tuple[Path, int]] = deque([(root, 0)])
        while queue:
            current, depth = queue.popleft()
            try:
                with os.scandir(current) as entries:
                    children = list(entries)
            except OSError:
                continue
            for entry in children:
                name = entry.name
                if vodka_layout.is_vodka_program_name(name):
                    try:
                        if entry.is_file() and is_vodka_dir(current):
                            return str(current.resolve())
                    except OSError:
                        continue
            if depth >= 3:
                continue
            for entry in children:
                if entry.name in _SKIP_DIR_NAMES:
                    continue
                try:
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                    if backend._is_link_or_junction(Path(entry.path)):
                        continue
                except OSError:
                    continue
                queue.append((Path(entry.path), depth + 1))
    return None


def detect_vodka_dir() -> str | None:
    """按 启动器配置 -> 桌面/开始菜单快捷方式 -> 其他固定盘 3 层 的顺序定位 VODKA 目录。"""
    existing = backend.detect_existing_install()
    if existing and is_vodka_dir(existing):
        return existing
    for folder in _shortcut_vodka_dirs():
        if is_vodka_dir(folder):
            return folder
    return _find_vodka_on_other_drives()


# --------------------------------------------------------------------------- 部署

def sha256_file(path: str | os.PathLike, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sha256_entry(archive: zipfile.ZipFile, name: str, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with archive.open(name, "r") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _rel_parts(rel: str) -> tuple[str, ...]:
    """校验相对路径并返回路径片段，拒绝绝对路径、盘符与 .. 穿越。"""
    backend._safe_archive_name(rel)
    return PurePosixPath(rel).parts


def _build_plan(archive: zipfile.ZipFile, mode: str, with_chaos: bool) -> tuple[list[tuple[str, str]], list[str]]:
    """返回 (文件清单[(相对 mods 的路径, 载荷内条目名)], 目录清单)。"""
    if mode not in MODES:
        raise ValueError(f"不支持的 Menyoo 安装模式：{mode}")
    names = set(archive.namelist())
    dll_entry = f"bins/{mode}/dxgi.dll"
    if dll_entry not in names:
        raise RuntimeError(f"内置 Menyoo 载荷不完整：缺少 {dll_entry}。")
    files: list[tuple[str, str]] = [(DLL_NAME, dll_entry)]
    dirs: list[str] = []
    prefix = STUFF_NAME + "/"
    stuff_entries = [name for name in names if name.startswith(prefix)]
    if not stuff_entries:
        raise RuntimeError("内置 Menyoo 载荷不完整：缺少 menyooStuff。")
    for name in stuff_entries:
        if name.endswith("/"):
            rel = name.rstrip("/")
            _rel_parts(rel)
            dirs.append(rel)
        else:
            _rel_parts(name)
            files.append((name, name))
    if with_chaos:
        chaos_entry = f"optional/{CHAOS_NAME}"
        if chaos_entry not in names:
            raise RuntimeError("内置 Menyoo 载荷不完整：缺少 Chaos & Fun Pack 插件。")
        files.append((f"{STUFF_NAME}/plugins/{CHAOS_NAME}", chaos_entry))
    files.sort(key=lambda item: item[0].lower())
    dirs = sorted(set(dirs), key=str.lower)
    return files, dirs


def format_open_key(value: str) -> str:
    """把 menyooConfig.ini 里的呼出键统一成可读名称：VK 数字 115 -> F4，F4/f4 -> F4。"""
    text = str(value or "").strip()
    if text.isdigit():
        return _VK_NAMES.get(int(text), text)
    if re.fullmatch(r"f([1-9]|1[0-2])", text, re.I):
        return text.upper()
    return text.upper() if len(text) <= 3 and text.isalpha() else text


def read_open_key(mods_dir: str | os.PathLike) -> str:
    """读取 mods\\menyooStuff\\menyooConfig.ini 中的呼出键，默认 F4。"""
    ini = Path(mods_dir) / STUFF_NAME / "menyooConfig.ini"
    try:
        text = ini.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return "F4"
    match = _OPEN_KEY_RE.search(text)
    return format_open_key(match.group(1)) if match else "F4"


def is_installed(target: str | os.PathLike | None) -> bool:
    if not target:
        return False
    mods = Path(target) / "mods"
    return (mods / DLL_NAME).is_file() and (mods / STUFF_NAME).is_dir()


def installed_version(target: str | os.PathLike | None) -> str:
    """读取已部署 Menyoo 的版本（mods\\menyooStuff\\version.txt），没有则返回空串。"""
    if not target:
        return ""
    version_file = Path(target) / "mods" / STUFF_NAME / "version.txt"
    try:
        text = version_file.read_text(encoding="utf-8-sig", errors="replace").strip()
    except OSError:
        return ""
    return text.splitlines()[0].strip().lstrip("vV")[:32] if text else ""


def deploy(target: str | os.PathLike, mode: str = DEFAULT_MODE, with_chaos: bool = False,
           log: Log = print, progress: Progress | None = None,
           package: str | os.PathLike | None = None, version: str | None = None) -> dict:
    """把 Menyoo DX12 载荷（内置或 GitHub 原仓库最新版）部署到 VODKA 的 mods 目录。"""
    deploy_version = str(version or MENYOO_VERSION)
    if mode not in MODES:
        raise ValueError(f"不支持的 Menyoo 安装模式：{mode}")
    target_path = Path(target).expanduser().resolve()
    if not target_path.is_dir():
        raise RuntimeError(f"VODKA 目录不存在：{target_path}")
    if not is_vodka_dir(target_path):
        raise RuntimeError(f"所选目录不是 VODKA 目录（缺少主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe）：{target_path}")

    custom_package = package is not None
    package_path = Path(package).expanduser() if custom_package else payload_package()
    if not package_path.is_file():
        raise RuntimeError("内置 Menyoo 修改器载荷缺失，请重新获取完整软件。")

    def report(value: int, text: str) -> None:
        if progress:
            progress(max(0, min(100, int(value))), text)

    report(2, "校验部署载荷")
    if not custom_package:
        actual_sha = sha256_file(package_path)
        if actual_sha.lower() != PAYLOAD_SHA256:
            raise RuntimeError("内置 Menyoo 载荷校验失败，请重新获取完整软件。")

    mods_dir = target_path / "mods"
    if mods_dir.exists() and not mods_dir.is_dir():
        raise RuntimeError(f"mods 已存在但不是文件夹：{mods_dir}")
    if mods_dir.is_dir() and backend._is_link_or_junction(mods_dir):
        raise RuntimeError(f"mods 目录是链接或联接点，已停止写入：{mods_dir}")

    branch = vodka_layout.branch_display(target_path)
    log(f"开始部署 Menyoo DX12 v{deploy_version}（{mode_label(mode)}）到 {branch}：{mods_dir}")
    if with_chaos:
        log("已附带可选 Chaos & Fun Pack 混沌插件。")

    with zipfile.ZipFile(package_path) as archive:
        files, dirs = _build_plan(archive, mode, with_chaos)
        total = len(files)
        report(5, "校验部署文件")
        source_hash: dict[str, str] = {}
        for index, (rel, entry) in enumerate(files):
            source_hash[rel] = _sha256_entry(archive, entry)
            if index % 40 == 0 or index == total - 1:
                report(5 + int(25 * (index + 1) / total), "校验部署文件")
        log(f"部署载荷就绪：Menyoo DX12 v{deploy_version}，模式 {mode}（{mode_label(mode)}）")

        # 逐个比对 SHA256：相同跳过，不同或缺失进入待装清单
        same = 0
        todo: list[tuple[str, str]] = []
        new_count = 0
        overwrite_count = 0
        for index, (rel, entry) in enumerate(files):
            destination = mods_dir.joinpath(*_rel_parts(rel))
            if destination.exists() and not destination.is_file():
                raise RuntimeError(f"目标位置被同名文件夹占用，未做任何修改：{destination}")
            if destination.is_file():
                if sha256_file(destination) == source_hash[rel]:
                    same += 1
                else:
                    todo.append((rel, entry))
                    overwrite_count += 1
            else:
                todo.append((rel, entry))
                new_count += 1
            if index % 60 == 0 or index == total - 1:
                report(30 + int(12 * (index + 1) / total), "比对目标目录")
        log(f"比对完成：共 {total} 个文件，新增 {new_count}，需覆盖 {overwrite_count}，已一致跳过 {same}")

        if not todo:
            open_key = read_open_key(mods_dir)
            report(100, "已是最新，无需改动")
            log("已经是最新，不需要改动任何文件。")
            return {
                "status": "latest", "root": str(target_path), "mods": str(mods_dir),
                "branch": branch, "branch_tag": vodka_layout.branch_tag(target_path),
                "mode": mode, "mode_label": mode_label(mode), "with_chaos": bool(with_chaos),
                "total": total, "new": 0, "overwritten": 0, "skipped": same,
                "backed_up": 0, "backup": "", "open_key": open_key, "version": deploy_version,
            }

        if not mods_dir.exists():
            mods_dir.mkdir(parents=True, exist_ok=True)
            log("mods 目录不存在，已新建")
        for rel_dir in dirs:
            mods_dir.joinpath(*_rel_parts(rel_dir)).mkdir(parents=True, exist_ok=True)

        # 被覆盖的旧文件先搬到备份目录，不直接删除
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = target_path / f"mods.bak-menyoo-{stamp}"
        suffix = 1
        while backup.exists():
            backup = target_path / f"mods.bak-menyoo-{stamp}-{suffix}"
            suffix += 1
        backed = 0
        if overwrite_count:
            log(f"正在备份将被覆盖的旧文件 {overwrite_count} 个到：{backup}")
            for index, (rel, entry) in enumerate(todo):
                destination = mods_dir.joinpath(*_rel_parts(rel))
                if destination.is_file():
                    old = backup.joinpath(*_rel_parts(rel))
                    old.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(destination), str(old))
                    backed += 1
                if index % 20 == 0 or index == len(todo) - 1:
                    report(42 + int(4 * (index + 1) / len(todo)), "备份旧文件")
        else:
            log("没有需要备份的旧文件")

        report(46, "写入修改器文件")
        for index, (rel, entry) in enumerate(todo):
            destination = mods_dir.joinpath(*_rel_parts(rel))
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry, "r") as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output, 1024 * 1024)
            if index % 25 == 0 or index == len(todo) - 1:
                report(46 + int(42 * (index + 1) / len(todo)), "写入修改器文件")

        # 复制后逐文件再校验
        report(89, "逐文件校验 SHA256")
        bad: list[str] = []
        for index, (rel, entry) in enumerate(files):
            destination = mods_dir.joinpath(*_rel_parts(rel))
            if not destination.is_file() or sha256_file(destination) != source_hash[rel]:
                bad.append(rel)
            if index % 60 == 0 or index == total - 1:
                report(89 + int(10 * (index + 1) / total), "逐文件校验 SHA256")
        if bad:
            raise RuntimeError("写入后校验失败：" + "、".join(bad[:8]))

    open_key = read_open_key(mods_dir)
    report(100, "Menyoo 修改器部署完成")
    log(f"校验通过：SHA256 全部一致，共 {total} 个文件。")
    return {
        "status": "installed", "root": str(target_path), "mods": str(mods_dir),
        "branch": branch, "branch_tag": vodka_layout.branch_tag(target_path),
        "mode": mode, "mode_label": mode_label(mode), "with_chaos": bool(with_chaos),
        "total": total, "new": new_count, "overwritten": overwrite_count, "skipped": same,
        "backed_up": backed, "backup": str(backup) if backed else "",
        "open_key": open_key, "version": deploy_version,
    }
