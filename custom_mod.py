"""部署用户自带的修改器压缩包（ZIP / 7Z / RAR）到 VODKA 目录。

规则：
- 压缩包里有 mods\\ 顶层文件夹 → 按原结构解压到 VODKA 根目录（mods\\... 落到 <VODKA>\\mods\\...，根目录加载器 DLL 落到 <VODKA>\\）；
- 没有 mods\\ 文件夹（散文件或单个包装文件夹）→ 放进 <VODKA>\\mods\\<压缩包名>\\ 专用文件夹，避免文件散落；
- 也支持用户手动选择「VODKA 根目录」或「mods\\<压缩包名>\\ 专用文件夹」；
- 被覆盖的旧文件先备份到 <VODKA>\\mods.bak-custom-<时间>\\，内容一致的文件自动跳过，写入后逐文件校验 SHA256；
- 拒绝覆盖 vodka.exe / vodka-launcher.exe，拒绝路径穿越/符号链接。
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Callable

import vodka_layout

import psutil

import backend
import menyoo

Log = Callable[[str], object]
Progress = Callable[[int, str], object]

SUPPORTED_SUFFIXES = (".zip", ".7z", ".rar", ".oiv")
MODES = {
    "auto": "自动判断（推荐）",
    "root": "安装根目录（保持压缩包内结构）",
    "mods": "mods\\<压缩包名>\\ 专用文件夹",
}
PROTECTED_ROOT_NAMES = {"vodka.exe", "vodka-launcher.exe", "larp.exe", "larp-launcher.exe"}


def _is_protected_name(name: str) -> bool:
    """保护官方与第三方分支的 VODKA 主程序/启动器（如 vodka-continued.exe、vodka-continued-launcher.exe）。"""
    low = str(name or "").lower()
    return low in PROTECTED_ROOT_NAMES or vodka_layout.is_vodka_program_name(low)
_MARKER_TOP_DIRS = {"mods", "scripts", "plugins", "update", "reshade-shaders"}
_IGNORE_NAMES = {".ds_store", "thumbs.db", "desktop.ini", "__macosx"}
_MAX_FILES = 6000
_MAX_BYTES = 2 * 1024 * 1024 * 1024


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _assert_game_closed() -> None:
    running = []
    for process in psutil.process_iter(["name"]):
        try:
            name = (process.info.get("name") or "").lower()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        if _is_protected_name(name):
            running.append(name)
    if running:
        raise RuntimeError("请先完全退出 VODKA（包括启动器）再部署修改器。")


def _looks_valid(package: Path) -> None:
    if not package.is_file():
        raise RuntimeError(f"修改器压缩包不存在：{package}")
    if package.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise RuntimeError("只支持 ZIP / 7Z / RAR / OIV 格式的修改器压缩包。")


def _extract_archive(package: Path, staging: Path, log: Log) -> None:
    suffix = package.suffix.lower()
    if suffix in (".zip", ".oiv"):
        try:
            archive = zipfile.ZipFile(package)
        except zipfile.BadZipFile as exc:
            raise RuntimeError("压缩包已损坏或不是有效的 ZIP 文件。") from exc
        with archive:
            for info in archive.infolist():
                name = info.filename.rstrip("/")
                if not name:
                    continue
                relative = backend._safe_archive_name(name)
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode):
                    raise RuntimeError(f"压缩包包含不允许的符号链接：{info.filename}")
                destination = backend._assert_safe_destination(staging, relative)
                if info.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    continue
                if destination.exists() and destination.is_dir():
                    raise RuntimeError(f"压缩包内文件与目录冲突：{info.filename}")
                destination.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info, "r") as source, destination.open("wb") as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)
    elif suffix == ".7z":
        try:
            import py7zr
        except ImportError as exc:
            raise RuntimeError("解压 7z 需要安装 py7zr。") from exc
        try:
            with py7zr.SevenZipFile(package, "r") as archive:
                for info in archive.list():
                    name = info.filename.rstrip("/")
                    if name:
                        backend._safe_archive_name(name)
                    if getattr(info, "is_symlink", False):
                        raise RuntimeError(f"压缩包包含不允许的符号链接：{info.filename}")
                archive.extractall(path=staging)
        except RuntimeError:
            raise
        except Exception as exc:
            raise RuntimeError(f"解压 7z 失败：{exc}") from exc
    else:
        executable = backend._find_7z()
        command = [executable, "x", "-y", f"-o{staging}", str(package)]
        completed = subprocess.run(command, capture_output=True, text=True, errors="replace", shell=False)
        if completed.returncode != 0:
            detail = (completed.stdout + "\n" + completed.stderr).strip()
            raise RuntimeError(f"7z.exe 解压 RAR 失败（退出码 {completed.returncode}）：{detail[-800:]}")
    # 排除符号链接/目录联接与不安全的落盘文件
    for current, dirs, files in os.walk(staging, followlinks=False):
        current_path = Path(current)
        for directory in list(dirs):
            if backend._is_link_or_junction(current_path / directory):
                raise RuntimeError(f"压缩包包含不允许的目录链接：{directory}")
        for filename in files:
            path = current_path / filename
            if backend._is_link_or_junction(path):
                raise RuntimeError(f"压缩包包含不允许的文件链接：{filename}")
            backend._safe_archive_name(path.relative_to(staging).as_posix())


def _is_ignored(name: str) -> bool:
    return name.lower() in _IGNORE_NAMES


def _payload_root(staging: Path) -> tuple[Path, str]:
    """去掉单层包装文件夹（mods/scripts 等结构文件夹保留），返回 (payload 根, 包装名)。"""
    try:
        items = [p for p in staging.iterdir() if not _is_ignored(p.name)]
    except OSError:
        items = []
    if len(items) == 1 and items[0].is_dir():
        top = items[0]
        if top.name.lower() not in _MARKER_TOP_DIRS:
            return top, top.name
    return staging, ""


def _collect_files(payload_root: Path) -> list[Path]:
    files: list[Path] = []
    for current, dirs, names in os.walk(payload_root, followlinks=False):
        current_path = Path(current)
        dirs[:] = sorted(d for d in dirs if not _is_ignored(d))
        for name in sorted(names):
            if _is_ignored(name):
                continue
            files.append((current_path / name).relative_to(payload_root))
    return files


def _sanitize_folder(name: str) -> str:
    stem = str(name or "").strip()
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", stem).strip(" .")
    if len(stem) > 60:
        stem = stem[:60].rstrip(" .")
    if not stem or stem.lower() in {"mods", "scripts", "plugins"}:
        stem = "自定义修改器"
    return stem


def _folder_name(package: Path) -> str:
    return _sanitize_folder(package.stem)


def _guess_version(package: Path) -> str:
    version = backend.parse_version(package.name)
    if version and version[0] >= 0:
        return ".".join(str(part) for part in version[:3])
    return ""


def _oiv_plan(payload_root: Path, log: Log):
    """解析 OpenIV .oiv 包的 assembly.xml，返回 [(源相对路径, 目标相对路径)]。

    只处理直接落盘的 <content><add>；需要写入 rpf 内部的 <archive> 条目
    无法安全处理，跳过并记录。没有 assembly.xml 时返回 None（按通用包处理）。
    """
    assembly = payload_root / "assembly.xml"
    if not assembly.is_file():
        return None
    import xml.etree.ElementTree as ET
    try:
        root_el = ET.parse(assembly).getroot()
    except ET.ParseError as exc:
        raise RuntimeError(f".oiv 包的 assembly.xml 解析失败：{exc}") from exc
    pairs = []
    skipped_archive = 0
    for archive_el in root_el.iter("archive"):
        skipped_archive += len(archive_el.findall(".//add"))
    content = root_el.find("content")
    if content is not None:
        for add in content.findall("add"):
            source = (add.get("source") or "").replace("\\", "/").strip("/")
            target = (add.get("target") or "").replace("\\", "/").strip("/")
            if not source or not target:
                continue
            if not (payload_root / source).is_file():
                log(f".oiv 条目源文件缺失，跳过：{source}")
                continue
            pairs.append((Path(source), Path(target)))
    if skipped_archive:
        log(f".oiv 包有 {skipped_archive} 个条目需要写入 rpf 内部，"
            "本工具无法处理，已跳过；如 Mod 不生效请用 OpenIV 安装该包。")
    return pairs


def package_summary(package_path: str | os.PathLike) -> dict:
    """只读摘要（不解压）：文件名、格式、大小。"""
    package = Path(package_path).expanduser()
    if not package.is_file():
        raise RuntimeError(f"修改器压缩包不存在：{package}")
    return {"name": package.name, "suffix": package.suffix.lower(), "bytes": package.stat().st_size}


def deploy(package: str | os.PathLike, target: str | os.PathLike, mode: str = "auto",
           log: Log = print, progress: Progress | None = None) -> dict:
    """把自定义修改器压缩包部署到 VODKA 目录。"""
    package_path = Path(package).expanduser().resolve()
    _looks_valid(package_path)
    if mode not in MODES:
        mode = "auto"
    root = Path(target).expanduser().resolve()
    kind = menyoo.validate_modifier_target(root)
    _assert_game_closed()
    if progress:
        progress(3, "正在解压修改器压缩包")

    branch = vodka_layout.branch_display(root)
    if kind == "lmb":
        log(vodka_layout.LMB_COMPAT_WARNING)
    log(f"目标分支：{branch}（{vodka_layout.branch_tag(root)}）")
    result_base = {
        "modifier": "custom",
        "name": package_path.name,
        "version": _guess_version(package_path),
        "mode": mode,
        "mode_label": MODES[mode],
        "root": str(root),
        "branch": branch,
        "branch_tag": vodka_layout.branch_tag(root), "target_kind": kind,
    }
    with tempfile.TemporaryDirectory(prefix="vodka-custom-") as temporary:
        staging = Path(temporary) / "extract"
        staging.mkdir()
        log(f"正在校验并解压修改器压缩包：{package_path}")
        _extract_archive(package_path, staging, log)
        payload_root, wrapper = _payload_root(staging)
        rels = _collect_files(payload_root)
        if not rels:
            raise RuntimeError("压缩包是空的，或者里面没有可部署的文件。")
        if len(rels) > _MAX_FILES:
            raise RuntimeError(f"压缩包内文件过多（{len(rels)} 个，上限 {_MAX_FILES} 个），已停止部署。")
        total_bytes = sum((payload_root / rel).stat().st_size for rel in rels)
        if total_bytes > _MAX_BYTES:
            raise RuntimeError("压缩包解压后超过 2 GB，已停止部署。")

        top_dirs = {child.name.lower() for child in payload_root.iterdir()
                    if child.is_dir() and not _is_ignored(child.name)}
        has_top_mods = "mods" in top_dirs
        marker_dirs = sorted(top_dirs & _MARKER_TOP_DIRS)
        has_loose_asi = any(rel.parent == Path() and rel.suffix.lower() == ".asi" for rel in rels)
        folder_name = _sanitize_folder(wrapper) if wrapper else _folder_name(package_path)
        oiv_pairs = _oiv_plan(payload_root, log) if package_path.suffix.lower() == ".oiv" else None
        if oiv_pairs is not None:
            if not oiv_pairs:
                raise RuntimeError(".oiv 包里没有可直接落盘的条目（可能全部需要写入 rpf 内部），请用 OpenIV 安装。")
            placement = "OpenIV .oiv 包（按 assembly.xml 目标路径落盘）"
            pairs = oiv_pairs
        elif mode == "root":
            placement = "安装根目录（保持压缩包内结构）"
            pairs = [(rel, rel) for rel in rels]
        elif has_top_mods and mode in ("auto", "mods"):
            placement = "压缩包原结构（mods 文件夹 → VODKA\\mods，根目录文件 → VODKA）"
            pairs = [(rel, rel) for rel in rels]
        elif marker_dirs and mode == "auto":
            placement = (f"压缩包原结构（{'/'.join(marker_dirs)} 文件夹 → 安装根目录对应位置）")
            pairs = [(rel, rel) for rel in rels]
        elif has_loose_asi and mode == "auto":
            placement = "mods\\ 根目录（散装 .asi 插件）"
            pairs = [(rel, Path("mods") / rel) for rel in rels]
        else:
            placement = f"mods\\{folder_name}\\ 专用文件夹"
            pairs = [(rel, Path("mods") / folder_name / rel) for rel in rels]
        result_base["placement"] = placement
        result_base["wrapper"] = wrapper
        log(f"部署位置：{placement}")

        plan = []
        for rel, dest_rel in pairs:
            if _is_protected_name(rel.name):
                raise RuntimeError(f"压缩包包含会覆盖 VODKA 主程序的文件（{rel.as_posix()}），已拒绝部署。")
            dest_rel = Path(*dest_rel.parts)
            if len(dest_rel.parts) == 1 and _is_protected_name(dest_rel.name):
                raise RuntimeError(f"压缩包包含会覆盖 VODKA 主程序的文件（{dest_rel.as_posix()}），已拒绝部署。")
            destination = backend._assert_safe_destination(root, dest_rel)
            source = payload_root / rel
            plan.append((source, destination, dest_rel))

        if progress:
            progress(15, "正在比对现有文件")
        to_write = []
        new_count = overwritten = skipped = 0
        backup_pairs = []
        for source, destination, dest_rel in plan:
            source_sha = _sha256(source)
            if destination.exists():
                if destination.is_dir():
                    raise RuntimeError(f"目标位置已被同名文件夹占用：{destination}")
                if _sha256(destination) == source_sha:
                    skipped += 1
                    continue
                overwritten += 1
                backup_pairs.append((destination, dest_rel))
            else:
                new_count += 1
            to_write.append((source, destination, dest_rel, source_sha))

        if not to_write:
            log(f"全部 {len(plan)} 个文件与压缩包内容一致，已是最新，未改动任何文件。")
            if progress:
                progress(100, "已是最新")
            return {**result_base, "status": "latest", "total": len(plan), "new": 0, "overwritten": 0,
                    "skipped": skipped, "backup": "", "files": [d.as_posix() for _, _, d in plan[:30]],
                    "file_count": len(plan)}

        backup_dir = ""
        if backup_pairs:
            root_resolved = root
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            candidate = root_resolved / f"mods.bak-custom-{stamp}"
            suffix = 1
            while candidate.exists():
                candidate = root_resolved / f"mods.bak-custom-{stamp}-{suffix}"
                suffix += 1
            candidate.mkdir(parents=True, exist_ok=False)
            for destination, dest_rel in backup_pairs:
                target_backup = backend._assert_safe_destination(candidate, dest_rel)
                target_backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination, target_backup)
            backup_dir = str(candidate)
            log(f"已备份 {len(backup_pairs)} 个将被覆盖的旧文件到：{backup_dir}")

        total_write = len(to_write)
        for index, (source, destination, dest_rel, source_sha) in enumerate(to_write, start=1):
            destination.parent.mkdir(parents=True, exist_ok=True)
            temp_target = destination.with_name(destination.name + ".custom-tmp")
            shutil.copy2(source, temp_target)
            os.replace(temp_target, destination)
            actual = _sha256(destination)
            if actual != source_sha:
                raise RuntimeError(f"写入后 SHA256 校验失败：{dest_rel.as_posix()}")
            log(f"写入 {dest_rel.as_posix()}（SHA256 校验通过）")
            if progress:
                progress(int(15 + 85 * index / total_write), f"正在写入 {dest_rel.as_posix()}")

        if progress:
            progress(100, "部署完成")
        log(f"部署完成：共 {len(plan)} 个文件，新增 {new_count}，覆盖 {overwritten}，跳过 {skipped}。")
        return {
            **result_base,
            "status": "installed",
            "total": len(plan),
            "new": new_count,
            "overwritten": overwritten,
            "skipped": skipped,
            "backup": backup_dir,
            "files": [d.as_posix() for _, _, d in plan[:30]],
            "file_count": len(plan),
        }
