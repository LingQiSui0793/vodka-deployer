"""VODKA 部署后端。

除明确调用安装、更新、虚拟内存或 NVIDIA 设置函数外，本模块只读取本机信息。
"""
from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from datetime import datetime
from typing import Callable, Iterable

import psutil

import vodka_layout

Log = Callable[[str], object]
_VERSION_RE = re.compile(r"(?<!\d)v?(\d+(?:\.\d+){1,3})(?:-([0-9A-Za-z.-]+))?", re.I)
_PROCESS_NAMES = {"vodka.exe", "vodka-launcher.exe"}
_EMBEDDED_RUNTIME_NAME = "vodka-runtime-offline-0.9.0.zip"


def embedded_runtime_package() -> Path:
    """返回开发目录或 PyInstaller 临时资源目录中的离线运行库包。"""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / _EMBEDDED_RUNTIME_NAME


def embedded_runtime_available() -> bool:
    return embedded_runtime_package().is_file()


def parse_version(text: str) -> tuple:
    """把版本文本转换为可直接比较的元组，正式版高于同号预发布版。"""
    match = _VERSION_RE.search(str(text))
    if not match:
        return (-1, -1, -1, -1, -1, ())
    numbers = [int(part) for part in match.group(1).split(".")]
    numbers = (numbers + [0, 0, 0])[:3]
    prerelease = match.group(2)
    if prerelease is None:
        return (*numbers, 1, 0, ())
    identifiers = []
    for part in prerelease.split("."):
        if part.isdigit():
            identifiers.append((0, int(part), ""))
        else:
            # 数字段优先于非数字段；字母段按不区分大小写排序。
            identifiers.append((1, -1, part.lower()))
    return (*numbers, 0, len(identifiers), tuple(identifiers))


_PACKAGE_SUFFIXES = (".zip", ".7z", ".rar")
_PACKAGE_EXCLUDE_WORDS = ("运行库", "补丁", "部署助手", "一键部署", "便携版", "setup", "installer", "patch")
_PACKAGE_EXCLUDE_TOKENS = {
    "source", "sources", "sourcecode", "src", "source-code", "runtime", "runtimes",
    "linux", "macos", "darwin", "symbols", "debug", "deployer", "installer", "setup", "patch",
}
_SCAN_SKIP_DIRS = {
    "windows", "program files", "program files (x86)", "programdata", "appdata", "$recycle.bin",
    "system volume information", "recovery", "perflogs", "winsxs", "node_modules", ".git", "__pycache__",
    ".venv", "venv", ".workbuddy", ".cache", "msocache", "$windows.~bt", "$windows.~ws", "config.msi",
    "onedrivetemp", "temp", "tmp", "application data", "local settings", "cookies", "netlogon",
}


def _looks_like_vodka_package(path: Path) -> bool:
    """判断文件是否像 VODKA 主程序全量包（排除源码、运行库、补丁与本软件自身压缩包）。"""
    if path.suffix.lower() not in _PACKAGE_SUFFIXES:
        return False
    name = path.name.lower()
    if "vodka" not in name:
        return False
    if any(word in name for word in _PACKAGE_EXCLUDE_WORDS):
        return False
    tokens = set(re.split(r"[^a-z0-9]+", name))
    if tokens & _PACKAGE_EXCLUDE_TOKENS:
        return False
    if re.search(r"(?:^|[-_.])src(?:[-_.]|$)", name):
        return False
    return True


def package_version(path: str | os.PathLike) -> tuple:
    """全量包版本：优先取文件名，文件名没有版本号时取所在文件夹名（如 VODKA-v0.9.2\vodka-win64.zip）。"""
    candidate = Path(path)
    version = parse_version(candidate.name)
    if version[0] < 0:
        version = parse_version(candidate.parent.name)
    return version


def _package_sort_key(path: Path) -> tuple:
    """排序键：官方主程序优先于 rdna 等分支，其次 win64、版本号（新→旧）、full、修改时间。"""
    name = path.name.lower()
    fork_text = f"{name} {path.parent.name.lower()}"
    is_fork = "rdna" in fork_text
    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = 0.0
    return (
        not is_fork,
        "win64" in name or "win-x64" in name,
        package_version(path),
        "full" in name,
        mtime,
        name,
    )


def find_vodka_packages(folder: str | os.PathLike) -> list[str]:
    """递归查找文件夹内的 VODKA Windows 全量压缩包，最新版本排在前面。"""
    base = Path(folder).expanduser()
    if not base.is_dir():
        return []
    packages = []
    for path in base.rglob("*"):
        if path.is_file() and _looks_like_vodka_package(path):
            packages.append(path)
    packages.sort(key=_package_sort_key, reverse=True)
    return [str(path.resolve()) for path in packages]


def detect_vodka_package_folder(folders: Iterable[str | os.PathLike] | None = None) -> str | None:
    """在常用位置（桌面/下载/文档，最多 3 层）快速定位最新的 VODKA 全量包所在文件夹。"""
    if folders is None:
        home = Path.home()
        folders = (home / "Desktop", home / "Downloads", home / "Documents")
    candidates: list[Path] = []
    seen: set[str] = set()
    for folder in folders:
        base = Path(folder).expanduser()
        try:
            key = str(base.resolve()).lower()
        except OSError:
            continue
        if key in seen or not base.is_dir():
            continue
        seen.add(key)
        base_depth = len(base.parts)
        for current, dirs, files in os.walk(base, topdown=True, followlinks=False, onerror=lambda _e: None):
            current_path = Path(current)
            depth = len(current_path.parts) - base_depth
            kept = []
            for directory in dirs:
                low = directory.lower()
                if low in _SCAN_SKIP_DIRS or directory.startswith(".") or directory.startswith("$"):
                    continue
                try:
                    if _is_link_or_junction(current_path / directory):
                        continue
                except OSError:
                    continue
                kept.append(directory)
            dirs[:] = kept if depth < 3 else []
            for filename in files:
                low = filename.lower()
                if "vodka" in low and low.endswith(_PACKAGE_SUFFIXES):
                    candidate = current_path / filename
                    if _looks_like_vodka_package(candidate):
                        candidates.append(candidate)
    if not candidates:
        return None
    candidates.sort(key=_package_sort_key, reverse=True)
    return str(candidates[0].parent.resolve())


def scan_vodka_packages(extra_folders: Iterable[str | os.PathLike] | None = None,
                        log: Log | None = None,
                        progress: Callable[[int, str], object] | None = None,
                        drives: Iterable[str | os.PathLike] | None = None,
                        max_depth: int = 5,
                        time_budget: float = 25.0) -> list[str]:
    """扫描所有本地固定磁盘（以及 extra_folders）查找 VODKA 全量包，按最新版本优先排序。

    - 跳过系统/程序/缓存等无关大目录与链接，最多向下 max_depth 层；
    - 统一按 (win64、版本号、full、修改时间) 排序，有新版就用新版；
    - 超过 time_budget 秒会提前结束并返回已找到的结果。
    """
    start = time.monotonic()
    deadline = start + max(1.0, float(time_budget))
    found: dict[str, Path] = {}
    truncated = False

    def record(path: Path) -> None:
        try:
            key = str(path.resolve()).lower()
        except OSError:
            key = str(path).lower()
        if key not in found:
            found[key] = path

    def report(value: int, text: str) -> None:
        if progress:
            try:
                progress(int(value), str(text))
            except Exception:
                pass

    roots: list[tuple[Path, str]] = []
    seen_roots: set[str] = set()
    for folder in extra_folders or ():
        if not folder:
            continue
        candidate = Path(folder).expanduser()
        try:
            key = str(candidate.resolve()).lower()
        except OSError:
            key = str(candidate).lower()
        if candidate.is_dir() and key not in seen_roots:
            seen_roots.add(key)
            roots.append((candidate, "指定文件夹"))
    if drives is None:
        drive_roots = [Path(letter + "\\") for letter in available_fixed_drives()]
    else:
        drive_roots = [Path(item).expanduser() for item in drives]
    for root in drive_roots:
        try:
            key = str(root.resolve()).lower()
        except OSError:
            key = str(root).lower()
        if root.is_dir() and key not in seen_roots:
            seen_roots.add(key)
            roots.append((root, f"{root} 磁盘"))

    total = max(1, len(roots))
    for index, (root, label) in enumerate(roots):
        if time.monotonic() > deadline:
            truncated = True
            break
        report(5 + int(85 * index / total), f"正在扫描 {label}")
        if log:
            log(f"正在扫描{label}：{root}")
        base_depth = len(root.parts)
        try:
            for current, dirs, files in os.walk(root, topdown=True, followlinks=False, onerror=lambda _e: None):
                if time.monotonic() > deadline:
                    truncated = True
                    break
                current_path = Path(current)
                depth = len(current_path.parts) - base_depth
                kept = []
                for directory in dirs:
                    low = directory.lower()
                    if low in _SCAN_SKIP_DIRS or directory.startswith(".") or directory.startswith("$"):
                        continue
                    try:
                        if _is_link_or_junction(current_path / directory):
                            continue
                    except OSError:
                        continue
                    kept.append(directory)
                dirs[:] = kept if depth < max_depth else []
                for filename in files:
                    low = filename.lower()
                    if "vodka" in low and low.endswith(_PACKAGE_SUFFIXES):
                        candidate = current_path / filename
                        if _looks_like_vodka_package(candidate):
                            record(candidate)
        except OSError:
            continue
        if truncated:
            break
    report(94, "整理找到的全量包")
    packages = sorted(found.values(), key=_package_sort_key, reverse=True)
    if truncated and log:
        log(f"扫描时间达到 {int(time_budget)} 秒上限，已提前结束；已找到的包仍会列出。")
    return [str(path) for path in packages]


def find_vodka_root(folder: str | os.PathLike) -> str:
    """查找同一层同时包含 VODKA 主程序与启动器（官方或第三方分支）的最浅目录。"""
    base = Path(folder).expanduser()
    if not base.is_dir():
        raise RuntimeError(f"找不到 VODKA 安装目录：{base} 不是有效目录。")
    candidates: list[Path] = []
    for current, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not _is_link_or_junction(Path(current) / d))
        if vodka_layout.has_launcher(current):
            candidates.append(Path(current))
    if not candidates:
        raise RuntimeError(
            f"在 {base} 中未找到同时包含 VODKA 主程序与启动器的目录"
            "（官方为 vodka.exe + vodka-launcher.exe；第三方分支为 <分支名>.exe + <分支名>-launcher.exe，"
            "例如 vodka-continued.exe + vodka-continued-launcher.exe）。"
        )
    candidates.sort(key=lambda p: (len(p.relative_to(base).parts), str(p).lower()))
    return str(candidates[0].resolve())


def _archive_launcher_pair(names: Iterable[str]) -> tuple[str, str] | None:
    return vodka_layout.names_launcher_pair(names)


def inspect_vodka_package(package: str | os.PathLike) -> dict:
    """选中/拖入时预检全量包结构：返回 {ok, reason, main, launcher}；ok=None 表示该格式无法快速预检。"""
    package_path = Path(package).expanduser()
    if not package_path.is_file():
        return {"ok": False, "reason": f"文件不存在或已被移动：{package_path}"}
    suffix = package_path.suffix.lower()
    try:
        if suffix == ".zip":
            with zipfile.ZipFile(package_path) as archive:
                names = [info.filename for info in archive.infolist() if not info.is_dir()]
        elif suffix == ".7z":
            try:
                import py7zr
            except ImportError:
                return {"ok": None, "reason": "本机缺少 7z 支持，无法预检，将在开始更新时校验。"}
            with py7zr.SevenZipFile(package_path, "r") as archive:
                names = [info.filename for info in archive.list() if not info.is_directory]
        elif suffix == ".rar":
            return {"ok": None, "reason": "RAR 无法快速预检，将在开始更新时校验。"}
        else:
            return {"ok": False, "reason": f"不支持的压缩包格式：{suffix or '无扩展名'}。请使用 vodka-win64 或第三方分支的 ZIP / 7Z / RAR 全量包。"}
    except Exception as exc:  # 损坏、未下载完或加密的包
        return {"ok": False, "reason": f"压缩包无法读取（可能损坏、未下载完或已加密）：{exc}"}
    pair = _archive_launcher_pair(names)
    if pair:
        return {"ok": True, "reason": "", "main": pair[0], "launcher": pair[1]}
    return {
        "ok": False,
        "reason": "压缩包里没有同一层同时包含 VODKA 主程序与启动器的目录：官方包需要 vodka.exe + vodka-launcher.exe；"
                  "第三方分支需要 <分支名>.exe + <分支名>-launcher.exe（例如 vodka-continued.exe + vodka-continued-launcher.exe）。",
    }


def _is_link_or_junction(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        is_junction = getattr(path, "is_junction", None)
        return bool(is_junction and is_junction())
    except OSError:
        return True


def _safe_archive_name(name: str) -> Path:
    if not name or "\x00" in name:
        raise RuntimeError("压缩包包含无效的空路径。")
    normalized = name.replace("\\", "/")
    pure = PurePosixPath(normalized)
    if pure.is_absolute() or re.match(r"^[A-Za-z]:", normalized) or normalized.startswith("//"):
        raise RuntimeError(f"压缩包包含不安全的绝对路径：{name}")
    if any(part in {"", ".", ".."} for part in pure.parts):
        raise RuntimeError(f"压缩包包含路径穿越或无效路径：{name}")
    return Path(*pure.parts)


def _assert_safe_destination(root: Path, relative: Path) -> Path:
    destination = root / relative
    current = root
    for part in relative.parts[:-1]:
        current = current / part
        if current.exists() and _is_link_or_junction(current):
            raise RuntimeError(f"目标目录包含链接或联接点，已停止解压：{current}")
    if destination.exists() and _is_link_or_junction(destination):
        raise RuntimeError(f"目标文件是链接或联接点，已停止覆盖：{destination}")
    try:
        destination.resolve(strict=False).relative_to(root.resolve())
    except ValueError as exc:
        raise RuntimeError(f"解压路径越出目标目录：{destination}") from exc
    return destination


def _install_folder_name(package: Path) -> str:
    """压缩包没有顶层文件夹时，为启动器创建的专用文件夹名。

    官方包保持 ``VODKA-v版本-vodka-win64``；第三方分支（如 vodka-continued）直接用去掉扩展名的包名，
    避免把第三方的 1.1.0-beta.2 误标成官方 VODKA。
    """
    stem = package.stem.strip() or "VODKA"
    low = stem.lower()
    is_official_shape = low.startswith("vodka-win64") or low.startswith("vodka-v") or low.startswith("vodka整合") or low == "vodka"
    if not is_official_shape and "vodka" in low:
        return re.sub(r'[<>:"/\\|?*]+', "_", stem).strip(" .") or "VODKA"
    version = package_version(package)
    if version and version[0] >= 0:
        return "VODKA-v" + ".".join(str(part) for part in version[:3]) + "-vodka-win64"
    return stem


def _archive_has_single_root(names: list[str]) -> bool:
    """判断压缩包条目是否已经统一包在一个顶层文件夹里。"""
    roots = set()
    file_at_root = False
    for raw in names:
        normalized = raw.replace("\\", "/").strip("/")
        if not normalized:
            continue
        parts = normalized.split("/")
        roots.add(parts[0])
        if len(roots) > 1:
            return False
        if len(parts) == 1 and not raw.endswith(("/", "\\")):
            file_at_root = True
    return len(roots) == 1 and not file_at_root


def _staging_has_single_root(staging: Path) -> bool:
    items = list(staging.iterdir())
    return len(items) == 1 and items[0].is_dir()


def _extract_zip(package: Path, target: Path, log: Log, destination_root: Path | None = None) -> None:
    with zipfile.ZipFile(package) as archive:
        entries = []
        for info in archive.infolist():
            relative = _safe_archive_name(info.filename.rstrip("/")) if info.filename.rstrip("/") else None
            if relative is None:
                continue
            mode = info.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise RuntimeError(f"压缩包包含不允许的符号链接：{info.filename}")
            entries.append((info, relative))
        extract_base = destination_root or target
        for info, relative in entries:
            destination = _assert_safe_destination(extract_base, relative)
            if info.is_dir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists() and destination.is_dir():
                raise RuntimeError(f"无法解压，文件与现有目录冲突：{destination}")
            with archive.open(info, "r") as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output, 1024 * 1024)
    log(f"ZIP 解压完成：{target}")


def _find_7z() -> str:
    candidates = []
    found = shutil.which("7z.exe") or shutil.which("7z")
    if found:
        candidates.append(Path(found))
    for env_name in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData"):
        value = os.environ.get(env_name)
        if value:
            candidates.extend(
                [Path(value) / "7-Zip" / "7z.exe", Path(value) / "NVIDIA Corporation" / "NVIDIA App" / "7z.exe"]
            )
    candidates.append(Path(r"C:\Program Files\NVIDIA Corporation\NVIDIA App\7z.exe"))
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    raise RuntimeError("解压 RAR 需要 7z.exe；请安装 7-Zip，或使用 ZIP/7z 格式的 VODKA 全量包。")


def _copy_staged_tree(staging: Path, target: Path) -> None:
    for current, dirs, files in os.walk(staging, followlinks=False):
        current_path = Path(current)
        for directory in list(dirs):
            source_dir = current_path / directory
            if _is_link_or_junction(source_dir):
                raise RuntimeError(f"压缩包包含不允许的目录链接：{source_dir}")
        for filename in files:
            source = current_path / filename
            if _is_link_or_junction(source):
                raise RuntimeError(f"压缩包包含不允许的文件链接：{source}")
            relative = _safe_archive_name(source.relative_to(staging).as_posix())
            destination = _assert_safe_destination(target, relative)
            if destination.exists() and destination.is_dir():
                raise RuntimeError(f"无法解压，文件与现有目录冲突：{destination}")
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        for directory in dirs:
            source_dir = current_path / directory
            relative = _safe_archive_name(source_dir.relative_to(staging).as_posix())
            destination = _assert_safe_destination(target, relative)
            if destination.exists() and not destination.is_dir():
                raise RuntimeError(f"无法创建目录，与现有文件冲突：{destination}")
            destination.mkdir(parents=True, exist_ok=True)


def extract_package(package: str | os.PathLike, target: str | os.PathLike, log: Log = print) -> str:
    """安全解压 ZIP/7z/RAR，绝不清空目标目录，并验证 VODKA 全量包。

    压缩包内已有统一的顶层文件夹时直接解压；没有时自动建一个专用文件夹
    （如 VODKA-v0.9.2-vodka-win64），避免启动器文件散落在目标目录里。
    """
    package_path = Path(package).expanduser().resolve()
    target_path = Path(target).expanduser().resolve()
    if not package_path.is_file():
        raise RuntimeError(f"VODKA 压缩包不存在：{package_path}")
    target_path.mkdir(parents=True, exist_ok=True)
    suffix = package_path.suffix.lower()
    folder_name = _install_folder_name(package_path)
    # 目标本身已是 VODKA 目录（原目录覆盖更新）时直接解压进去，不再套子文件夹
    target_is_vodka_root = vodka_layout.has_launcher(target_path)
    log(f"正在解压 {package_path.name} 到 {target_path}")
    if suffix == ".zip":
        with zipfile.ZipFile(package_path) as archive:
            names = [info.filename for info in archive.infolist()]
        extract_base = target_path if (target_is_vodka_root or _archive_has_single_root(names)) else target_path / folder_name
        _extract_zip(package_path, target_path, log, destination_root=extract_base)
        if extract_base != target_path:
            log(f"已为启动器建立专用文件夹：{extract_base}")
    elif suffix == ".7z":
        try:
            import py7zr
        except ImportError as exc:
            raise RuntimeError("解压 7z 需要安装 py7zr。") from exc
        with tempfile.TemporaryDirectory(prefix="vodka-extract-") as temporary:
            staging = Path(temporary)
            with py7zr.SevenZipFile(package_path, "r") as archive:
                for info in archive.list():
                    _safe_archive_name(info.filename.rstrip("/"))
                    if getattr(info, "is_symlink", False):
                        raise RuntimeError(f"压缩包包含不允许的符号链接：{info.filename}")
                archive.extractall(path=staging)
            extract_base = target_path if (target_is_vodka_root or _staging_has_single_root(staging)) else target_path / folder_name
            _copy_staged_tree(staging, extract_base)
        log(f"7z 解压完成：{extract_base}")
    elif suffix == ".rar":
        executable = _find_7z()
        with tempfile.TemporaryDirectory(prefix="vodka-extract-") as temporary:
            staging = Path(temporary)
            command = [executable, "x", "-y", f"-o{staging}", str(package_path)]
            completed = subprocess.run(command, capture_output=True, text=True, errors="replace", shell=False)
            if completed.returncode != 0:
                detail = (completed.stdout + "\n" + completed.stderr).strip()
                raise RuntimeError(f"7z.exe 解压 RAR 失败（退出码 {completed.returncode}）：{detail[-2000:]}")
            extract_base = target_path if (target_is_vodka_root or _staging_has_single_root(staging)) else target_path / folder_name
            _copy_staged_tree(staging, extract_base)
        log(f"RAR 解压完成：{extract_base}")
    else:
        raise RuntimeError(f"不支持的压缩包格式：{package_path.suffix}")
    return find_vodka_root(target_path)


def detect_existing_install() -> str | None:
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    config = Path(appdata) / "app.skuza.vodka" / "launcher-config.json"
    try:
        data = json.loads(config.read_text(encoding="utf-8-sig"))
        executable = data.get("paths", {}).get("larpExe")
        if not executable:
            return None
        path = Path(os.path.expandvars(str(executable))).expanduser()
        root = path.parent if path.suffix.lower() == ".exe" else path
        if vodka_layout.has_launcher(root):
            return str(root.resolve())
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return None


def _powershell() -> str:
    found = shutil.which("powershell.exe") or shutil.which("powershell")
    if found:
        return found
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    candidate = Path(system_root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    if candidate.is_file():
        return str(candidate)
    raise RuntimeError("找不到 Windows PowerShell。")


def _run_and_log(command: list[str] | str, log: Log, cwd: Path | None = None, attempts: int = 1) -> None:
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    returncode = 1
    for attempt in range(1, max(1, attempts) + 1):
        process = subprocess.Popen(
            command,
            cwd=str(cwd) if cwd else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
            creationflags=creationflags,
        )
        assert process.stdout is not None
        for line in process.stdout:
            log(line.rstrip())
        returncode = process.wait()
        if returncode == 0:
            return
        if attempt < attempts:
            log(f"命令退出码 {returncode}，2 秒后进行第 {attempt + 1}/{attempts} 次尝试；已完成的组件会跳过下载。")
            time.sleep(2)
    program = Path(command[0]).name if isinstance(command, list) else "cmd.exe"
    raise RuntimeError(f"命令执行失败（退出码 {returncode}）：{program}")


def _powershell_utf8_expression(script: Path, arguments: list[str]) -> str:
    def quote(value):
        return "'" + str(value).replace("'", "''") + "'"

    return (
        "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
        "$ProgressPreference = 'SilentlyContinue'; "
        f"try {{ & {quote(script)} " + " ".join(
            str(value) if re.fullmatch(r"-[A-Za-z][A-Za-z0-9_-]*", str(value)) else quote(value)
            for value in arguments
        ) + " } catch { Write-Host ('[ERROR] ' + $_.Exception.Message); exit 1 }; "
        "if ($LASTEXITCODE) { exit $LASTEXITCODE }"
    )


def _run_powershell_utf8(script: Path, arguments: list[str], log: Log,
                         cwd: Path | None = None, attempts: int = 1) -> None:
    """通过 UTF-8 BOM 包装脚本使用 -File，避免 -EncodedCommand 产生 CLIXML。"""
    with tempfile.TemporaryDirectory(prefix="vodka-ps-invoke-") as temporary:
        wrapper = Path(temporary) / "invoke.ps1"
        wrapper.write_text(_powershell_utf8_expression(script, arguments), encoding="utf-8-sig")
        command = [_powershell(), "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
                   "-File", str(wrapper)]
        _run_and_log(command, log, cwd=cwd, attempts=attempts)


def run_elevated(executable: str | os.PathLike, parameters: str | Iterable[str] = "", *, wait: bool = True,
                 hidden: bool = False, cwd: str | os.PathLike | None = None) -> int:
    """通过 ShellExecuteEx(runas) 启动程序；默认等待并返回进程退出码。"""
    if os.name != "nt":
        raise RuntimeError("管理员提权仅支持 Windows。")

    class SHELLEXECUTEINFO(ctypes.Structure):
        _fields_ = [
            ("cbSize", wintypes.DWORD), ("fMask", wintypes.ULONG), ("hwnd", wintypes.HWND),
            ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR),
            ("lpParameters", wintypes.LPCWSTR), ("lpDirectory", wintypes.LPCWSTR),
            ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE), ("lpIDList", ctypes.c_void_p),
            ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
            ("dwHotKey", wintypes.DWORD), ("hIconOrMonitor", wintypes.HANDLE), ("hProcess", wintypes.HANDLE),
        ]

    args = parameters if isinstance(parameters, str) else subprocess.list2cmdline(list(parameters))
    info = SHELLEXECUTEINFO()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x00000040 | 0x00000100  # SEE_MASK_NOCLOSEPROCESS | SEE_MASK_NOASYNC
    info.lpVerb = "runas"
    info.lpFile = str(executable)
    info.lpParameters = args
    info.lpDirectory = str(cwd) if cwd else None
    info.nShow = 0 if hidden else 1
    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell = shell32.ShellExecuteExW
    shell.argtypes = [ctypes.POINTER(SHELLEXECUTEINFO)]
    shell.restype = wintypes.BOOL
    if not shell(ctypes.byref(info)):
        error = ctypes.get_last_error()
        if error == 1223:
            raise RuntimeError("用户取消了管理员授权，操作未执行。")
        raise RuntimeError(f"无法启动管理员进程（Windows 错误 {error}）。")
    if not wait:
        if info.hProcess:
            ctypes.windll.kernel32.CloseHandle(info.hProcess)
        return 0
    if not info.hProcess:
        raise RuntimeError("管理员进程已启动，但无法取得进程句柄。")
    try:
        ctypes.windll.kernel32.WaitForSingleObject(info.hProcess, 0xFFFFFFFF)
        exit_code = wintypes.DWORD()
        if not ctypes.windll.kernel32.GetExitCodeProcess(info.hProcess, ctypes.byref(exit_code)):
            raise RuntimeError("无法读取管理员进程退出码。")
        return int(exit_code.value)
    finally:
        ctypes.windll.kernel32.CloseHandle(info.hProcess)


def _install_embedded_runtimes(root: Path, package: Path, log: Log) -> None:
    """安全释放用户提供的离线包，以其无界面模式安装全部组件。"""
    with tempfile.TemporaryDirectory(prefix="vodka-runtime-pack-") as temporary:
        staging = Path(temporary)
        log("正在释放内置 VODKA 0.9.0 离线运行库包（约 1 GB，请稍候）……")
        _extract_zip(package, staging, log)
        scripts = sorted(staging.rglob("Install-VODKA-Runtimes.ps1"))
        if len(scripts) != 1 or not (scripts[0].parent / "manifest.json").is_file():
            raise RuntimeError("内置运行库包不完整：未唯一定位安装脚本和 manifest.json。")
        installer = scripts[0]
        log("正在静默安装必选及全部可选运行库，并逐个校验 SHA256……")
        _run_powershell_utf8(installer, ["-NoGui", "-Target", str(root)], log, cwd=installer.parent)
        log("内置离线运行库安装器执行完成。")


def install_runtimes(root: str | os.PathLike, tool: str | os.PathLike | None = None, log: Log = print) -> None:
    """默认使用内置离线包；仅在当前官方必需清单不匹配时联网补齐。"""
    root_path = Path(root).expanduser().resolve()
    used_embedded = False
    if tool:
        tool_path = Path(tool).expanduser().resolve()
        if not tool_path.is_file():
            raise RuntimeError(f"一键运行库工具不存在：{tool_path}")
        log(f"正在运行自定义一键运行库工具：{tool_path.name}")
        suffix = tool_path.suffix.lower()
        if suffix == ".exe":
            returncode = run_elevated(tool_path, hidden=False, cwd=tool_path.parent)
            if returncode:
                raise RuntimeError(f"一键运行库工具执行失败（退出码 {returncode}）。")
        elif suffix in {".bat", ".cmd"}:
            # cmd.exe 的 /s /c 需要保留这一组双引号；不能直接依赖 list2cmdline。
            comspec = os.environ.get("COMSPEC", "cmd.exe")
            command = f'"{comspec}" /d /s /c ""{tool_path}""'
            _run_and_log(command, log, cwd=tool_path.parent)
        elif suffix == ".ps1":
            _run_and_log([_powershell(), "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass",
                          "-File", str(tool_path)], log, cwd=tool_path.parent)
        else:
            raise RuntimeError("一键运行库工具仅支持 .exe、.bat、.cmd 或 .ps1。")
    elif embedded_runtime_available():
        _install_embedded_runtimes(root_path, embedded_runtime_package(), log)
        used_embedded = True
    else:
        log("未找到内置离线运行库包，改用 VODKA 官方在线安装脚本。")

    script = root_path / "scripts" / "get-runtimes.ps1"
    if not script.is_file():
        raise RuntimeError(f"找不到 VODKA 运行库脚本：{script}")
    if used_embedded:
        # 离线包版本可能低于主程序包；只根据官方清单判断是否需要联网，不受系统项影响。
        from runtime_check import check_runtimes
        report = check_runtimes(root_path)
        if report["manifest_passed"]:
            log("内置运行库已匹配当前 VODKA 官方必需清单，无需联网下载。")
            return
        log("内置包与当前 VODKA 官方必需清单仍有差异，将联网补齐或更新。")
    log("正在执行 VODKA 官方运行库安装脚本……")
    _run_powershell_utf8(script, ["-Destination", str(root_path)], log, cwd=root_path, attempts=3)
    log("运行库安装脚本执行完成。")


def launch_vodka(root: str | os.PathLike) -> str:
    root_path = Path(root).expanduser().resolve()
    pair = vodka_layout.launcher_pair(root_path)
    if not pair:
        default_main, default_launcher = vodka_layout.expected_pair_names(root_path)
        raise RuntimeError(f"找不到 VODKA 启动器：{root_path / default_launcher}（也可能是 {default_launcher}）")
    launcher = root_path / pair[1]
    if not launcher.is_file():
        raise RuntimeError(f"找不到 VODKA 启动器：{launcher}")
    subprocess.Popen([str(launcher)], cwd=str(root_path), shell=False)
    return str(launcher)


def desktop_directory() -> Path:
    """返回当前用户桌面目录（兼容重定向/OneDrive 桌面），失败时回退到 %USERPROFILE%\\Desktop。"""
    if os.name == "nt":
        try:
            buffer = ctypes.create_unicode_buffer(260)
            result = ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buffer)
            if result == 0 and buffer.value:
                candidate = Path(buffer.value)
                if candidate.is_dir():
                    return candidate
        except Exception:
            pass
    return Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"


def _powershell_quote(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _powershell_encoded_args(script: str) -> list[str]:
    """把 PowerShell 脚本按 UTF-16LE Base64 编码传入 -EncodedCommand，避免中文路径/引号经命令行转码变成乱码。"""
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    return [_powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded]


def _split_icon_location(icon_location: str) -> tuple[str, int]:
    """把 WScript 风格的 '路径,索引'（如 'vodka-launcher.exe,0'）拆成 IShellLink 需要的路径和整数索引。"""
    text = str(icon_location or "")
    if "," in text:
        path, _, index_text = text.rpartition(",")
        try:
            return path, int(index_text)
        except ValueError:
            pass
    return text, 0


def _save_shortcut_ctypes(shortcut_path: Path, target: Path, working_dir: Path, description: str, icon_location: str) -> str:
    """不依赖 pywin32/PowerShell，直接用 Windows Shell COM（IShellLinkW + IPersistFile）写 .lnk；冻结版也能用。"""
    ole32 = ctypes.windll.ole32
    guids = {
        "clsid": "{00021401-0000-0000-C000-000000000046}",
        "ishelllink": "{000214F9-0000-0000-C000-000000000046}",
        "ipersist": "{0000010B-0000-0000-C000-000000000046}",
    }

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

    def make_guid(text: str) -> GUID:
        value = GUID()
        ole32.CLSIDFromString(text, ctypes.byref(value))
        return value

    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoCreateInstance.argtypes = [
        ctypes.POINTER(GUID), ctypes.c_void_p, wintypes.DWORD,
        ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p),
    ]
    ole32.CoCreateInstance.restype = ctypes.c_long
    init_hr = ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED

    def com_call(ptr, index, argtypes, *args):
        vtable = ctypes.cast(ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        prototype = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)
        return prototype(vtable[index])(ptr, *args)

    def call_checked(hr, label):
        if hr < 0:
            raise RuntimeError(f"{label} 失败（HRESULT 0x{hr & 0xFFFFFFFF:08X}）")

    def release(ptr):
        try:
            com_call(ptr, 2, [], )
        except Exception:
            pass

    link = ctypes.c_void_p()
    try:
        clsid = make_guid(guids["clsid"])
        iid = make_guid(guids["ishelllink"])
        call_checked(
            ole32.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(link)),
            "创建 ShellLink 对象",
        )
        call_checked(com_call(link, 20, [wintypes.LPCWSTR], str(target)), "SetPath")
        call_checked(com_call(link, 7, [wintypes.LPCWSTR], description), "SetDescription")
        call_checked(com_call(link, 9, [wintypes.LPCWSTR], str(working_dir)), "SetWorkingDirectory")
        # 注意：IShellLink.SetIconLocation 的图标索引是单独的整数参数，不能把 "路径,0" 整串塞进路径（否则资源管理器显示空白文档图标）
        icon_path, icon_index = _split_icon_location(icon_location)
        if icon_path:
            call_checked(com_call(link, 17, [wintypes.LPCWSTR, ctypes.c_int], icon_path, icon_index), "SetIconLocation")
        persist = ctypes.c_void_p()
        iid_persist = make_guid(guids["ipersist"])
        call_checked(
            com_call(link, 0, [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(iid_persist), ctypes.byref(persist)),
            "QueryInterface(IPersistFile)",
        )
        try:
            call_checked(com_call(persist, 6, [wintypes.LPCWSTR, wintypes.BOOL], str(shortcut_path), True), "IPersistFile.Save")
        finally:
            release(persist)
        if not shortcut_path.is_file():
            raise RuntimeError("保存后未找到快捷方式文件")
        return str(shortcut_path)
    finally:
        if link.value:
            release(link)
        if init_hr >= 0:
            ole32.CoUninitialize()


def _save_shortcut(shortcut_path: Path, target: Path, working_dir: Path, description: str, icon_location: str) -> str:
    """优先用 Shell COM（ctypes，进程内）写入 .lnk；失败再走 pywin32 / PowerShell 兜底。"""
    last_error: object = "未知错误"
    com_error = ""
    try:
        return _save_shortcut_ctypes(shortcut_path, target, working_dir, description, icon_location)
    except Exception as exc:
        last_error = exc
        com_error = f"{type(exc).__name__}: {exc}"
    try:
        import win32com.client  # type: ignore
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortcut(str(shortcut_path))
        shortcut.TargetPath = str(target)
        shortcut.WorkingDirectory = str(working_dir)
        shortcut.Description = description
        shortcut.IconLocation = icon_location
        shortcut.Save()
        if shortcut_path.is_file():
            return str(shortcut_path)
        last_error = "保存后未找到快捷方式文件"
    except Exception as exc:
        last_error = exc
    try:
        script = (
            "$s = (New-Object -ComObject WScript.Shell).CreateShortcut(" + _powershell_quote(str(shortcut_path)) + "); "
            "$s.TargetPath = " + _powershell_quote(str(target)) + "; "
            "$s.WorkingDirectory = " + _powershell_quote(str(working_dir)) + "; "
            "$s.Description = " + _powershell_quote(description) + "; "
            "$s.IconLocation = " + _powershell_quote(icon_location) + "; "
            "$s.Save()"
        )
        completed = subprocess.run(
            _powershell_encoded_args(script),
            capture_output=True, text=True, encoding="utf-8", errors="replace", shell=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if completed.returncode == 0 and shortcut_path.is_file():
            return str(shortcut_path)
        detail = (completed.stderr or completed.stdout).strip()[-300:]
        last_error = detail or f"PowerShell 退出码 {completed.returncode}"
    except Exception as exc:
        last_error = exc
    detail = f"{last_error}"
    if com_error:
        detail += f"；进程内 ShellLink 失败：{com_error}"
    raise RuntimeError(f"创建桌面快捷方式失败：{detail}")


def _notify_shell_icons_changed() -> None:
    """通知资源管理器刷新快捷方式图标，避免修好后仍显示旧的空白文档图标（失败不影响主流程）。"""
    try:
        ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)  # SHCNE_ASSOCCHANGED
    except Exception:
        pass


def create_desktop_shortcut(root: str | os.PathLike, name: str = "VODKA 启动器.lnk", version: str = "") -> str:
    """在桌面创建 VODKA 启动器快捷方式（指向官方或第三方分支的启动器 exe，描述里带版本号），返回 .lnk 路径。"""
    root_path = Path(root).expanduser().resolve()
    pair = vodka_layout.launcher_pair(root_path)
    if not pair:
        _main, expected_launcher = vodka_layout.expected_pair_names(root_path)
        raise RuntimeError(f"找不到 VODKA 启动器，无法创建快捷方式：{root_path}（需要 {expected_launcher} 与同名前缀的主程序）")
    launcher = root_path / pair[1]
    if not launcher.is_file():
        raise RuntimeError(f"找不到 VODKA 启动器，无法创建快捷方式：{launcher}")
    description = f"VODKA 启动器 v{version}" if version else "VODKA 启动器"
    shortcut_path = desktop_directory() / name
    if shortcut_path.suffix.lower() != ".lnk":
        shortcut_path = shortcut_path.with_suffix(".lnk")
    result = _save_shortcut(shortcut_path, launcher, root_path, description, f"{launcher},0")
    _notify_shell_icons_changed()
    return result


def _shortcut_target(lnk: Path) -> str:
    """读取 .lnk 的 TargetPath；失败返回空字符串（清理旧快捷方式时只删指向本软件的）。"""
    try:
        import win32com.client  # type: ignore
        shell = win32com.client.Dispatch("WScript.Shell")
        return str(shell.CreateShortcut(str(lnk)).TargetPath or "")
    except Exception:
        pass
    try:
        script = (
            "$s = (New-Object -ComObject WScript.Shell).CreateShortcut(" + _powershell_quote(str(lnk)) + "); "
            "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Write-Output $s.TargetPath"
        )
        completed = subprocess.run(
            _powershell_encoded_args(script),
            capture_output=True, text=True, encoding="utf-8", errors="replace", shell=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if completed.returncode == 0:
            return completed.stdout.strip()
    except Exception:
        pass
    return ""


def _cleanup_old_app_shortcuts(desktop: Path, keep: Path, exe_name: str) -> None:
    """删除桌面旧版本创建的“VODKA 一键部署助手*.lnk”（只删目标指回本软件 exe 的快捷方式）。"""
    try:
        entries = list(desktop.glob("*.lnk"))
    except Exception:
        return
    for entry in entries:
        if entry.name.lower() == keep.name.lower():
            continue
        stem = entry.stem.strip().lower()
        if not (stem.startswith("vodka 一键部署助手") or stem.startswith("vodka一键部署助手")):
            continue
        target = Path(_shortcut_target(entry)).name.lower()
        if target != exe_name.lower():
            continue
        try:
            entry.unlink()
        except Exception:
            continue


def create_app_shortcut(executable: str | os.PathLike, version: str = "", name: str = "VODKA 一键部署助手.lnk") -> str:
    """在桌面创建/覆盖更新本软件自己的快捷方式（指向当前 exe，描述带版本号），并清理旧版部署助手快捷方式。"""
    exe_path = Path(executable).expanduser().resolve()
    if not exe_path.is_file():
        raise RuntimeError(f"找不到部署助手主程序，无法创建快捷方式：{exe_path}")
    description = f"{'VODKA 一键部署助手'} v{version}" if version else "VODKA 一键部署助手"
    shortcut_path = desktop_directory() / name
    if shortcut_path.suffix.lower() != ".lnk":
        shortcut_path = shortcut_path.with_suffix(".lnk")
    result = _save_shortcut(shortcut_path, exe_path, exe_path.parent, description, f"{exe_path},0")
    _cleanup_old_app_shortcuts(shortcut_path.parent, shortcut_path, exe_path.name)
    _notify_shell_icons_changed()
    return result


def repair_launcher_shortcut(extra_roots: Iterable[str | os.PathLike] = ()) -> dict:
    """修复桌面上已存在的“VODKA 启动器.lnk”：目标失效（复制来的/旧路径）或图标为空白文档时，按真实 VODKA 目录重建。

    只处理桌面已有该快捷方式的情况，不会凭空新建；找不到真实 VODKA 目录时返回 ok=False。
    """
    link = desktop_directory() / "VODKA 启动器.lnk"
    if not link.is_file():
        return {"ok": False, "reason": "桌面没有 VODKA 启动器快捷方式，跳过修复", "shortcut": str(link)}
    candidates: list[Path] = []
    target = _shortcut_target(link)
    if target:
        candidates.append(Path(target).parent)
    detected = detect_existing_install()
    if detected:
        candidates.append(Path(detected))
    for value in extra_roots:
        if value:
            candidates.append(Path(value))
    root: Path | None = None
    for candidate in candidates:
        try:
            if candidate and vodka_layout.has_launcher(candidate):
                root = candidate.resolve()
                break
        except OSError:
            continue
    if root is None:
        return {"ok": False, "reason": "未找到可用的 VODKA 安装目录，无法修复 VODKA 启动器快捷方式", "shortcut": str(link)}
    version = installed_version_text(root)
    if version == "未知":
        version = ""
    saved = create_desktop_shortcut(root, version=version)
    return {"ok": True, "shortcut": saved, "root": str(root), "version": version}


def vodka_running_processes() -> list[str]:
    """返回当前正在运行的 VODKA 相关进程名（官方 vodka*.exe 及 vodka-continued 等第三方分支）。"""
    running = []
    for process in psutil.process_iter(["name"]):
        try:
            name = (process.info.get("name") or "").lower()
            if vodka_layout.is_vodka_program_name(name):
                running.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return sorted(set(running))


def _assert_vodka_stopped() -> None:
    if vodka_running_processes():
        raise RuntimeError("检测到 VODKA 或启动器正在运行。请先完全退出后再更新，以免文件被占用。")


def _plain_markdown(text: str) -> str:
    text = re.sub(r"!\[[^]]*]\([^)]*\)", "", text)
    text = re.sub(r"\[([^]]+)]\([^)]*\)", r"\1", text)
    text = re.sub(r"[*_`~>#]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" -\t")


def _release_notes(root: Path) -> str:
    changelogs = sorted(root.rglob("CHANGELOG.md"), key=lambda p: len(p.parts))
    if not changelogs:
        return "新包未包含 CHANGELOG.md，暂无更新说明。"
    text = changelogs[0].read_text(encoding="utf-8-sig", errors="replace")
    headings = list(re.finditer(r"^##\s+(.+?)\s*$", text, re.M))
    if not headings:
        compact = _plain_markdown(text)
        return compact[:1600] or "更新日志为空。"
    start = headings[0].end()
    end = headings[1].start() if len(headings) > 1 else len(text)
    section = text[start:end]
    candidates: list[str] = []
    current_heading = ""
    for raw_line in section.splitlines():
        heading = re.match(r"^###\s+(.+)", raw_line)
        if heading:
            current_heading = _plain_markdown(heading.group(1))
            continue
        line = _plain_markdown(raw_line)
        if not line or len(line) < 12:
            continue
        if line.startswith(("⚠", "Upgrading from", "Rolling back to")):
            continue
        if raw_line.lstrip().startswith("-") or line.startswith("**"):
            summary = line
            if current_heading:
                summary = f"{current_heading}：{summary}"
            candidates.append(summary)
    if not candidates:
        compact = _plain_markdown(section)
        return compact[:1600] or "最新版本没有详细更新说明。"
    notes = []
    for candidate in candidates[:8]:
        if len(candidate) > 220:
            candidate = candidate[:217].rstrip() + "…"
        if re.search(r"\b(add|added|support|new|introduce)\b", candidate, re.I):
            action = "新增"
        elif re.search(r"\b(fix|fixed|repair|crash|hang|issue)\b", candidate, re.I):
            action = "修复"
        else:
            action = "改进"
        notes.append(f"• {action}：{candidate}")
    return "\n".join(notes)


def _filename_version_text(name: str) -> str:
    """从文件名/文件夹名提取展示用版本号，保留 beta/rc/pre 等预发布后缀（不吞掉 -win64 等平台后缀）。"""
    match = re.search(
        r"(?<!\d)v?(\d+(?:\.\d+){1,3})(?:-(alpha|beta|rc|pre|dev)([0-9A-Za-z.]*))?",
        str(name or ""), re.I,
    )
    if not match:
        return ""
    suffix = f"-{match.group(2)}{match.group(3)}" if match.group(2) else ""
    return f"{match.group(1)}{suffix}"


def installed_version_text(root: str | os.PathLike) -> str:
    """已安装 VODKA 目录的版本号文本：目录名带预发布后缀优先，其次 CHANGELOG，再看目录名。"""
    root_path = Path(root)
    folder_version = _filename_version_text(root_path.name)
    if folder_version and "-" in folder_version:
        return folder_version
    changelog = root_path / "CHANGELOG.md"
    if changelog.is_file():
        try:
            head = changelog.read_text(encoding="utf-8-sig", errors="replace")[:2000]
            match = _VERSION_RE.search(head)
            if match:
                return match.group(0).lstrip("vV")
        except OSError:
            pass
    if folder_version:
        return folder_version
    return "未知"


def _package_version(package: Path, root: Path) -> str:
    filename_version = _filename_version_text(package.name)
    if filename_version and "-" in filename_version:
        # 第三方预发布包（如 vodka-continued-1.1.0-beta.2-win64.zip）：文件名里的 beta.2 比 CHANGELOG 标题更准确
        return filename_version
    changelog = root / "CHANGELOG.md"
    sources = []
    if changelog.is_file():
        sources.append(changelog.read_text(encoding="utf-8-sig", errors="replace")[:2000])
    sources.append(package.name)
    for source in sources:
        match = _VERSION_RE.search(source)
        if match:
            return match.group(0).lstrip("vV")
    return "未知版本"


def vault_update(package: str | os.PathLike, target: str | os.PathLike, log: Log = print) -> dict:
    """保留用户文件的保险库式覆盖更新；所有被覆盖文件先进入时间戳备份。"""
    package_path = Path(package).expanduser().resolve()
    target_path = Path(target).expanduser().resolve()
    if not target_path.is_dir():
        raise RuntimeError(f"现有 VODKA 目录不存在：{target_path}")
    existing_root = Path(find_vodka_root(target_path))
    _assert_vodka_stopped()
    with tempfile.TemporaryDirectory(prefix="vodka-update-") as temporary:
        staged_root = Path(extract_package(package_path, Path(temporary) / "package", log=log))
        _assert_vodka_stopped()
        new_files = []
        new_directories = []
        for current, dirs, files in os.walk(staged_root):
            current_path = Path(current)
            for directory in dirs:
                new_directories.append((current_path / directory).relative_to(staged_root))
            for filename in files:
                new_files.append((current_path / filename).relative_to(staged_root))
        for relative in new_directories:
            destination = _assert_safe_destination(existing_root, relative)
            if destination.exists() and not destination.is_dir():
                raise RuntimeError(f"更新目录与现有文件冲突，未做任何修改：{destination}")
        files_to_copy = []
        files_to_backup = []
        for relative in new_files:
            source = staged_root / relative
            destination = _assert_safe_destination(existing_root, relative)
            if destination.exists() and destination.is_dir():
                raise RuntimeError(f"更新文件与现有目录冲突，未做任何修改：{destination}")
            files_to_copy.append((source, destination))
            if destination.is_file():
                files_to_backup.append((destination, relative))
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        backup = target_path.parent / f"{target_path.name}-backup-{timestamp}"
        suffix = 1
        while backup.exists():
            backup = target_path.parent / f"{target_path.name}-backup-{timestamp}-{suffix}"
            suffix += 1
        backup.mkdir(parents=True, exist_ok=False)
        log(f"备份 {len(files_to_backup)} 个将被覆盖的文件到：{backup}")
        for source, relative in files_to_backup:
            destination = backup / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        for source, destination in files_to_copy:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)
        version = _package_version(package_path, staged_root)
        notes = _release_notes(staged_root)
    log("VODKA 覆盖更新完成，额外用户文件均已保留。")
    return {"root": str(existing_root), "backup": str(backup), "version": version, "notes": notes}


def get_system_info() -> dict:
    gpu = "未检测到"
    driver = "未知"
    try:
        from nvapi import get_driver_status
        status = get_driver_status()
        gpu_value = status.get("gpu", "未检测到")
        if isinstance(gpu_value, list):
            gpu = "；".join(str(item.get("name", item)) if isinstance(item, dict) else str(item) for item in gpu_value)
        else:
            gpu = str(gpu_value)
        installed = status.get("installedDriver") or {}
        driver = str(installed.get("version", "未知"))
    except Exception:
        pass
    if gpu == "未检测到":
        smi = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
        if smi.is_file():
            try:
                result = subprocess.run(
                    [str(smi), "--query-gpu=name", "--format=csv,noheader"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                    timeout=10, shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                names = [line.strip() for line in result.stdout.splitlines() if line.strip()]
                if result.returncode == 0 and names:
                    gpu = "；".join(dict.fromkeys(names))
            except (OSError, subprocess.SubprocessError):
                pass
    version = sys.getwindowsversion()
    windows_name = "Windows 11" if version.major == 10 and version.build >= 22000 else f"Windows {version.major}.{version.minor}"
    return {
        "os": f"{sys.platform} {os.name}" if os.name != "nt" else f"{windows_name} (build {version.build})",
        "ram_gb": round(psutil.virtual_memory().total / (1024 ** 3), 1),
        "gpu": gpu,
        "driver": driver,
        "vodka_path": detect_existing_install(),
    }


def available_fixed_drives() -> list[str]:
    """返回可放置分页文件的本机固定盘符。"""
    if os.name != "nt":
        return []
    drives = []
    get_logical = ctypes.windll.kernel32.GetLogicalDrives
    get_logical.restype = wintypes.DWORD
    get_type = ctypes.windll.kernel32.GetDriveTypeW
    get_type.argtypes = [wintypes.LPCWSTR]
    get_type.restype = wintypes.UINT
    bitmask = int(get_logical())
    for index in range(26):
        if bitmask & (1 << index):
            letter = chr(ord("A") + index)
            if get_type(f"{letter}:\\") == 3:  # DRIVE_FIXED
                drives.append(f"{letter}:")
    return drives


_PAGEFILE_REG_PATH = r"HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management"


def _is_auto_paging_placeholder(text: str) -> bool:
    """Windows 自动管理分页文件时会在 PagingFiles 写入 '?:\\pagefile.sys' 这类通配占位项。"""
    normalized = str(text or "").strip().replace("/", "\\").lower()
    if not normalized:
        return False
    return normalized.startswith(("?:\\", "*:\\"))


def _parse_paging_entries(lines) -> list[dict]:
    """把注册表 PagingFiles 条目（如 'D:\\pagefile.sys 32768 49152'）解析为列表；0 0 表示系统管理。"""
    items = []
    for raw in lines or []:
        text = str(raw).strip()
        if not text:
            continue
        if _is_auto_paging_placeholder(text):
            continue
        parts = text.split()
        name = parts[0]
        initial = 0
        maximum = 0
        if len(parts) >= 3:
            try:
                initial = max(0, int(parts[1]))
                maximum = max(0, int(parts[2]))
            except (TypeError, ValueError):
                initial = maximum = 0
        items.append({
            "name": name, "initial": initial, "maximum": maximum,
            "managed": initial == 0 and maximum == 0,
        })
    return items


def read_pagefile_settings() -> dict:
    """读取系统自动管理状态与注册表 PagingFiles 中的分页文件配置（0 0 表示系统管理）。"""
    script = r"""
$cs = Get-CimInstance Win32_ComputerSystem
$mm = Get-ItemProperty -LiteralPath 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management'
$pf = @($mm.PagingFiles | Where-Object { $_ -and ([string]$_).Trim() })
@{ automatic = [bool]$cs.AutomaticManagedPagefile; total_ram_mb = [math]::Round($cs.TotalPhysicalMemory / 1MB); paging_files = $pf } | ConvertTo-Json -Depth 4 -Compress
"""
    completed = subprocess.run(
        [_powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace", shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if completed.returncode:
        raise RuntimeError(f"读取虚拟内存设置失败：{(completed.stderr or completed.stdout).strip()[-1500:]}")
    try:
        data = json.loads(completed.stdout.strip())
        lines = data.get("paging_files") or []
        if isinstance(lines, str):
            lines = [lines]
        has_auto_placeholder = any(_is_auto_paging_placeholder(item) for item in lines)
        return {
            "automatic": bool(data.get("automatic")) or has_auto_placeholder,
            "total_ram_mb": int(data.get("total_ram_mb") or 0),
            "items": _parse_paging_entries(lines),
        }
    except (ValueError, TypeError, KeyError) as exc:
        raise RuntimeError("Windows 返回了无法识别的虚拟内存设置。") from exc


def build_pagefile_update_script(result_path: Path, letter: str, initial: int, maximum: int,
                                 automatic: bool, reg_path: str = _PAGEFILE_REG_PATH) -> str:
    """生成提权执行的 PowerShell 脚本：直接改注册表 PagingFiles / AutomaticManagedPagefile，失败自动回滚。"""
    name = f"{letter}:\\pagefile.sys"
    script = r"""
$ErrorActionPreference = 'Stop'
$result = '__RESULT__'
$mm = '__REG_PATH__'
$letter = '__LETTER__'
$name = '__NAME__'
$initial = __INITIAL__
$maximum = __MAXIMUM__
$modeAuto = __MODE__
$orig = Get-ItemProperty -LiteralPath $mm
$origPaging = @($orig.PagingFiles | Where-Object { $_ -and ([string]$_).Trim() })
$hadAuto = $null -ne $orig.PSObject.Properties['AutomaticManagedPagefile']
$origAuto = $null
if ($hadAuto) { $origAuto = [int]$orig.AutomaticManagedPagefile }
$script:newPaging = @($origPaging | ForEach-Object { ([string]$_).Trim() })
function Write-Result([bool]$ok, [string]$err) {
    @{
        success = $ok; error = $err; automatic = $modeAuto; letter = $letter
        paging_files = @($script:newPaging)
        backup = @{ paging_files = @($origPaging); had_auto = $hadAuto; auto = $origAuto }
    } | ConvertTo-Json -Depth 6 -Compress | Set-Content -LiteralPath $result -Encoding UTF8
}
try {
    if ($modeAuto) {
        # 恢复系统自动管理：PagingFiles 改回 Windows 的通配占位项，并打开自动管理开关
        $autoPaging = @('?:\pagefile.sys')
        $script:newPaging = @($autoPaging)
        Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$autoPaging) -Type MultiString
        $readAuto = @((Get-ItemProperty -LiteralPath $mm).PagingFiles | Where-Object { $_ -and ([string]$_).Trim() } | ForEach-Object { ([string]$_).Trim() })
        if (($readAuto -join '|') -ne ($autoPaging -join '|')) { throw '写入自动管理分页列表后回读不一致' }
        New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value 1 -PropertyType DWord -Force | Out-Null
        $check = [int](Get-ItemProperty -LiteralPath $mm).AutomaticManagedPagefile
        if ($check -ne 1) { throw '写入自动管理开关后回读不一致' }
        Write-Result $true ''
        exit 0
    }
    $newPaging = @()
    foreach ($entry in $origPaging) {
        $trim = ([string]$entry).Trim()
        # 丢弃 Windows 的自动管理占位项（?:\pagefile.sys 等），否则“自动管理”仍会被系统视为开启
        if ($trim -match '^[?*]:\\') { continue }
        if ($trim -match ('^' + [regex]::Escape($letter) + ':\\pagefile\.sys(\s|$)')) { continue }
        $newPaging += $trim
    }
    $newPaging += ($name + ' ' + $initial + ' ' + $maximum)
    $script:newPaging = @($newPaging)
    # 先写 PagingFiles 并回读，成功后再关闭自动管理，避免只改了一半
    Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$newPaging) -Type MultiString
    $readBack = @((Get-ItemProperty -LiteralPath $mm).PagingFiles | Where-Object { $_ -and ([string]$_).Trim() } | ForEach-Object { ([string]$_).Trim() })
    if (($readBack -join '|') -ne ($newPaging -join '|')) { throw '写入分页文件列表后回读不一致' }
    New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value 0 -PropertyType DWord -Force | Out-Null
    $check = [int](Get-ItemProperty -LiteralPath $mm).AutomaticManagedPagefile
    if ($check -ne 0) { throw '写入自动管理开关后回读不一致' }
    Write-Result $true ''
} catch {
    $message = $_.Exception.Message
    # 回滚，避免留下“自动管理已关闭但分页文件没设上”的状态
    try {
        if ($origPaging.Count -gt 0) {
            Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$origPaging) -Type MultiString
        } else {
            Remove-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -ErrorAction SilentlyContinue
        }
        if ($hadAuto) {
            New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value $origAuto -PropertyType DWord -Force | Out-Null
        } else {
            Remove-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -ErrorAction SilentlyContinue
        }
    } catch {}
    Write-Result $false $message
    exit 1
}
"""
    return (script.replace("__RESULT__", str(result_path).replace("'", "''"))
            .replace("__REG_PATH__", reg_path.replace("'", "''"))
            .replace("__LETTER__", letter)
            .replace("__NAME__", name)
            .replace("__INITIAL__", str(int(initial)))
            .replace("__MAXIMUM__", str(int(maximum)))
            .replace("__MODE__", "$true" if automatic else "$false"))


def apply_pagefile(drive: str, initial_mb: int, maximum_mb: int, automatic: bool = False) -> None:
    """以管理员权限设置指定盘符的页面文件，或恢复系统自动管理，并在写入后回读校验。"""
    match = re.fullmatch(r"\s*([A-Za-z])(?::)?(?:\\)?\s*", str(drive))
    if not match:
        raise ValueError("盘符格式无效，请输入例如 C 或 C:\\。")
    letter = match.group(1).upper()
    if isinstance(initial_mb, bool) or isinstance(maximum_mb, bool):
        raise ValueError("虚拟内存大小必须是整数 MB。")
    try:
        initial, maximum = int(initial_mb), int(maximum_mb)
    except (TypeError, ValueError) as exc:
        raise ValueError("虚拟内存大小必须是整数 MB。") from exc
    if not (0 < initial <= maximum <= 262144):
        raise ValueError("虚拟内存必须满足 0 < 初始大小 <= 最大大小 <= 262144 MB。")
    # 临时结果文件避免提权进程与非提权 UI 之间的控制台编码问题。
    handle, result_name = tempfile.mkstemp(prefix="vodka-pagefile-", suffix=".json")
    os.close(handle)
    result_path = Path(result_name)
    ps_script = build_pagefile_update_script(result_path, letter, initial, maximum, automatic)
    encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
    try:
        returncode = run_elevated(_powershell(), ["-NoLogo", "-NoProfile", "-NonInteractive",
                                                   "-EncodedCommand", encoded], hidden=True)
        detail = ""
        success = False
        try:
            result = json.loads(result_path.read_text(encoding="utf-8-sig"))
            detail = result.get("error") or ""
            success = bool(result.get("success"))
        except (OSError, ValueError, AttributeError):
            pass
        if returncode or not success:
            raise RuntimeError(f"设置虚拟内存失败（退出码 {returncode}）。{detail or '请确认已授予管理员权限。'}")
        current = read_pagefile_settings()
        if automatic:
            if not current.get("automatic"):
                raise RuntimeError("设置后回读校验失败：系统自动管理仍未开启，请重新打开“高级系统设置”确认。")
            return
        if current.get("automatic"):
            raise RuntimeError("设置后回读校验失败：系统仍处于自动管理状态，请重试。")
        expected_name = f"{letter}:\\pagefile.sys".lower()
        match_item = next((item for item in current.get("items", []) if str(item.get("name", "")).lower() == expected_name), None)
        if not match_item or int(match_item.get("initial", -1)) != initial or int(match_item.get("maximum", -1)) != maximum:
            raise RuntimeError(f"设置后回读校验失败：{letter} 盘分页文件不是 {initial} / {maximum} MB，请重试或手动设置。")
    finally:
        try:
            result_path.unlink()
        except OSError:
            pass


def open_advanced_system_settings() -> None:
    """打开 Windows“系统属性 → 高级”窗口。

    SystemPropertiesAdvanced.exe 带 requireAdministrator 清单，普通 Popen 会报
    WinError 740（请求的操作需要提升）；改用 ShellExecuteEx(runas) 触发 UAC 后打开。
    """
    executable = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "SystemPropertiesAdvanced.exe"
    if not executable.is_file():
        raise RuntimeError(f"找不到高级系统设置程序：{executable}")
    run_elevated(executable, wait=False, hidden=False)
