"""Kerosene 修改器部署后端（VODKA 版，布局与官方 install.bat 一致）。

写入 <VODKA目录>：
- xinput1_4.dll            ViceHook 加载器（放在 vodka.exe 旁边，不是 bin 里）
- mods\\ViceHook.dll       脚本钩子
- mods\\Kerosene.asi       修改器本体
- mods\\Kerosene\\          数据、语言包、主题、更新器等（保留用户已有设置/书签/存档）
- mods\\Kerosene\\version.txt（安装后写入版本号 0.14.5-alpha）

被覆盖或移走的旧文件保存到 <VODKA目录>\\Kerosene-backup\\<时间>\\；
不改 vodka.exe 等 VODKA 自身文件，也不动 Menyoo 的文件。
"""
from __future__ import annotations

import os
import re
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Callable

import psutil

import backend
import menyoo
import vodka_layout

Log = Callable[[str], object]
Progress = Callable[[int, str], object]

KEROSENE_VERSION = "0.15.0-alpha"
LOADER_NAME = "xinput1_4.dll"
VICEHOOK_NAME = "ViceHook.dll"
ASI_NAME = "Kerosene.asi"
DATA_NAME = "Kerosene"
BACKUP_ROOT = "Kerosene-backup"
PAYLOAD_NAME = f"kerosene-{KEROSENE_VERSION}-payload.zip"
PAYLOAD_SHA256 = "d1196d83420b6b9cc81e5c2d7dbe44cdcf7a01e148486f1331b8151168b818e2"
PAYLOAD_FILES = 250          # 245 个安装文件 + 5 个许可证文本
PAYLOAD_BYTES = 10440238
MENU_KEY = "F4"
NOTE = "可以无限死眼"

_GAME_PROCESS_NAMES = {"vodka.exe", "larp.exe"}
_VERSION_LINE_RE = re.compile(r"^\s*([0-9A-Za-z][0-9A-Za-z.\-]*)\s*$")


# --------------------------------------------------------------------------- 内置载荷

def payload_package() -> Path:
    """返回开发目录或 PyInstaller 临时资源目录中的 Kerosene 内置载荷。"""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / PAYLOAD_NAME


def payload_available() -> bool:
    return payload_package().is_file()


def payload_info() -> dict:
    path = payload_package()
    exists = path.is_file()
    return {
        "path": str(path),
        "available": exists,
        "bytes": path.stat().st_size if exists else 0,
        "sha256": menyoo.sha256_file(path) if exists else "",
    }


# --------------------------------------------------------------------------- 状态检查

def modifier_dir(target: str | os.PathLike) -> Path:
    """修改器落位目录：LMB 根目录 plugins\\（ViceHook 桥在根目录），VODKA mods\\。"""
    return Path(target) / vodka_layout.modifier_dir_name(target)


def _vicehook_path(root: Path) -> Path:
    """ViceHook.dll 位置：LMB 根目录（桥绑定），VODKA mods\\。"""
    if vodka_layout.target_kind(root) == "lmb":
        return root / VICEHOOK_NAME
    return root / "mods" / VICEHOOK_NAME


def is_installed(target: str | os.PathLike | None) -> bool:
    if not target:
        return False
    root = Path(target)
    mods = modifier_dir(root)
    return (
        (root / LOADER_NAME).is_file()
        and _vicehook_path(root).is_file()
        and (mods / ASI_NAME).is_file()
        and (mods / DATA_NAME).is_dir()
    )


def installed_version(target: str | os.PathLike | None) -> str:
    if not target:
        return ""
    version_file = modifier_dir(target) / DATA_NAME / "version.txt"
    try:
        text = version_file.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return ""
    match = _VERSION_LINE_RE.match(text.splitlines()[0]) if text.strip() else None
    return match.group(1) if match else text.strip()[:32]


def _stray_moves(target: Path) -> list[tuple[Path, str]]:
    """放错位置或重复的 Kerosene 文件：部署时移到备份目录。

    LMB 正确层是根 plugins\\ + 根 ViceHook.dll；旧版误装的根 mods\\、
    bin\\plugins\\ 都算错位。VODKA 正确层是 mods\\。
    """
    moves: list[tuple[Path, str]] = []
    kind = vodka_layout.target_kind(target)
    if kind == "lmb":
        rels = (ASI_NAME, f"bin/{ASI_NAME}", f"bin/{VICEHOOK_NAME}",
                f"bin/plugins/{ASI_NAME}", f"bin/plugins/{VICEHOOK_NAME}",
                f"mods/{ASI_NAME}", f"mods/{VICEHOOK_NAME}")
    else:
        rels = (ASI_NAME, VICEHOOK_NAME, f"bin/{ASI_NAME}", f"bin/{VICEHOOK_NAME}")
    for rel in rels:
        path = target.joinpath(*rel.split("/"))
        if path.is_file():
            moves.append((path, "放错位置的 Kerosene 文件"))
    if kind == "lmb":
        old_data = target / "mods" / DATA_NAME
        if old_data.is_dir():
            moves.append((old_data, "旧版误装到 mods\\ 的 Kerosene 数据目录"))
    nested = modifier_dir(target) / modifier_dir(target).name
    if (nested / ASI_NAME).is_file():
        moves.append((nested, f"{modifier_dir(target).name}\\{modifier_dir(target).name} 里的重复副本"))
    return moves


def inspect_target(target: str | os.PathLike | None, package: str | os.PathLike | None = None) -> dict:
    """只读检查目标 VODKA 目录的 Kerosene / Menyoo / 加载器状态。"""
    result = {
        "vodka_dir": False, "target_kind": None, "lmb_ready": False,
        "installed": False, "version": "", "loader_present": False,
        "loader_foreign": False, "menyoo_installed": False, "stray": [],
    }
    if not target or not menyoo.is_modifier_target(target):
        return result
    root = Path(target).expanduser().resolve()
    result["vodka_dir"] = menyoo.is_vodka_dir(target)
    result["target_kind"] = vodka_layout.target_kind(root)
    result["lmb_ready"] = vodka_layout.lmb_ready(root)
    result["installed"] = is_installed(root)
    result["version"] = installed_version(root)
    loader = root / LOADER_NAME
    result["loader_present"] = loader.is_file()
    if loader.is_file():
        same = False
        try:
            package_path = Path(package).expanduser() if package is not None else payload_package()
            if package_path.is_file():
                with zipfile.ZipFile(package_path) as archive:
                    same = menyoo.sha256_file(loader) == _sha256_entry(archive, LOADER_NAME)
        except (OSError, KeyError, zipfile.BadZipFile):
            same = False
        own_markers = (modifier_dir(root) / "ViceHookLoader.log").is_file() or _vicehook_path(root).is_file()
        result["loader_foreign"] = (not same) and (not own_markers)
    result["menyoo_installed"] = menyoo.is_installed(root)
    result["stray"] = [path.relative_to(root).as_posix() for path, _ in _stray_moves(root)]
    return result


# --------------------------------------------------------------------------- 部署

def _sha256_entry(archive: zipfile.ZipFile, name: str, chunk_size: int = 1024 * 1024) -> str:
    import hashlib
    digest = hashlib.sha256()
    with archive.open(name, "r") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _rel_parts(rel: str) -> tuple[str, ...]:
    backend._safe_archive_name(rel)
    return PurePosixPath(rel).parts


def _build_plan(archive: zipfile.ZipFile, kind: str = "vodka") -> tuple[list[tuple[str, str]], list[str]]:
    """返回 (文件清单[(相对目标根目录的路径, 载荷条目名)], 目录清单)。

    载荷按 VODKA 布局打包（mods\\...）。LMB 重映射到实锤的正确层：
    mods/Kerosene.asi -> plugins/Kerosene.asi，mods/Kerosene/ -> plugins/Kerosene/，
    mods/ViceHook.dll -> 根目录 ViceHook.dll（ViceHook 桥绑定），
    xinput1_4.dll 两边都在根目录。
    """
    names = set(archive.namelist())
    required = (LOADER_NAME, f"mods/{VICEHOOK_NAME}", f"mods/{ASI_NAME}")
    for name in required:
        if name not in names:
            raise RuntimeError(f"内置 Kerosene 载荷不完整：缺少 {name}。")

    def remap(rel: str) -> str:
        if kind != "lmb":
            return rel
        if rel == f"mods/{VICEHOOK_NAME}":
            return VICEHOOK_NAME
        if rel.startswith("mods/"):
            return "plugins/" + rel[len("mods/"):]
        return rel

    files: list[tuple[str, str]] = [(remap(name), name) for name in required]
    dirs: list[str] = ["plugins" if kind == "lmb" else "mods"]
    prefix = f"mods/{DATA_NAME}/"
    data_entries = [name for name in names if name.startswith(prefix)]
    if not data_entries:
        raise RuntimeError("内置 Kerosene 载荷不完整：缺少 mods\\Kerosene 数据目录。")
    for name in data_entries:
        if name.endswith("/"):
            rel = remap(name.rstrip("/"))
            _rel_parts(rel)
            dirs.append(rel)
        else:
            rel = remap(name)
            _rel_parts(rel)
            files.append((rel, name))
    files.sort(key=lambda item: item[0].lower())
    dirs = sorted(set(dirs), key=str.lower)
    return files, dirs


def _assert_game_closed() -> None:
    running = []
    for process in psutil.process_iter(["name"]):
        try:
            name = (process.info.get("name") or "").lower()
            if name in _GAME_PROCESS_NAMES or vodka_layout.is_vodka_program_name(name):
                running.append(name)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    if running:
        raise RuntimeError("检测到 VODKA 正在运行。请先完全退出游戏后再部署 Kerosene，以免 xinput1_4.dll 被占用。")


def _remember_install(root: Path, kind: str = "vodka") -> None:
    """按官方安装器约定写入 %LOCALAPPDATA%\\Kerosene，方便 update.bat 找到这份安装。"""
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        return
    try:
        folder = Path(base) / "Kerosene"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "installer-vodka-folder.txt").write_text(f'"{root}"\n', encoding="utf-8")
        mods = modifier_dir(root)
        installs = folder / "installs.txt"
        kept: list[str] = []
        if installs.is_file():
            for line in installs.read_text(encoding="utf-8", errors="replace").splitlines():
                parts = line.split("|")
                if line.strip() and len(parts) == 4 and parts[3] != str(mods):
                    kept.append(line)
        label = "LMB" if kind == "lmb" else "Vodka"
        kept.append(f"{label}|larp|{root}|{mods}")
        installs.write_text("\n".join(kept) + "\n", encoding="utf-8")
    except OSError:
        pass


def deploy(target: str | os.PathLike, log: Log = print, progress: Progress | None = None,
           package: str | os.PathLike | None = None, version: str | None = None) -> dict:
    """把 Kerosene 载荷（内置或 GitHub 原仓库最新版）部署到 VODKA 目录。"""
    deploy_version = str(version or KEROSENE_VERSION)
    target_path = Path(target).expanduser().resolve()
    if not target_path.is_dir():
        raise RuntimeError(f"目标目录不存在：{target_path}")
    kind = menyoo.validate_modifier_target(target_path)

    custom_package = package is not None
    package_path = Path(package).expanduser() if custom_package else payload_package()
    if not package_path.is_file():
        raise RuntimeError("内置 Kerosene 修改器载荷缺失，请重新获取完整软件。")

    def report(value: int, text: str) -> None:
        if progress:
            progress(max(0, min(100, int(value))), text)

    report(2, "校验部署载荷")
    if not custom_package and menyoo.sha256_file(package_path).lower() != PAYLOAD_SHA256:
        raise RuntimeError("内置 Kerosene 载荷校验失败，请重新获取完整软件。")
    _assert_game_closed()

    mods_dir = modifier_dir(target_path)
    if mods_dir.exists() and not mods_dir.is_dir():
        raise RuntimeError(f"{mods_dir.name} 已存在但不是文件夹：{mods_dir}")
    if mods_dir.is_dir() and backend._is_link_or_junction(mods_dir):
        raise RuntimeError(f"{mods_dir.name} 目录是链接或联接点，已停止写入：{mods_dir}")
    loader_path = target_path / LOADER_NAME
    if loader_path.exists() and not loader_path.is_file():
        raise RuntimeError(f"xinput1_4.dll 被同名文件夹占用，已停止部署：{loader_path}")

    branch = vodka_layout.branch_display(target_path)
    if kind == "lmb":
        log(vodka_layout.LMB_COMPAT_WARNING)
    log(f"开始部署 Kerosene {deploy_version}（{branch} 版）到：{target_path}")
    log(f"备注：{NOTE}。")

    with zipfile.ZipFile(package_path) as archive:
        files, dirs = _build_plan(archive, kind)
        total = len(files)
        report(5, "校验部署文件")
        source_hash: dict[str, str] = {}
        for index, (rel, entry) in enumerate(files):
            source_hash[rel] = _sha256_entry(archive, entry)
            if index % 30 == 0 or index == total - 1:
                report(5 + int(25 * (index + 1) / total), "校验部署文件")
        log(f"部署载荷就绪：Kerosene {deploy_version}（{total} 个文件）")

        same = 0
        todo: list[tuple[str, str]] = []
        new_count = 0
        overwrite_count = 0
        for index, (rel, entry) in enumerate(files):
            destination = target_path.joinpath(*_rel_parts(rel))
            if destination.exists() and not destination.is_file():
                raise RuntimeError(f"目标位置被同名文件夹占用，未做任何修改：{destination}")
            if destination.is_file():
                if menyoo.sha256_file(destination) == source_hash[rel]:
                    same += 1
                else:
                    todo.append((rel, entry))
                    overwrite_count += 1
            else:
                todo.append((rel, entry))
                new_count += 1
            if index % 50 == 0 or index == total - 1:
                report(30 + int(12 * (index + 1) / total), "比对目标目录")

        moves = _stray_moves(target_path)
        expected_version = (deploy_version + "\r\n").encode("utf-8")
        version_path = mods_dir / DATA_NAME / "version.txt"
        try:
            needs_version = version_path.read_bytes() != expected_version
        except OSError:
            needs_version = True

        extra = f"，需移走 {len(moves)} 个重复/错位文件" if moves else ""
        log(f"比对完成：共 {total} 个文件，新增 {new_count}，需覆盖 {overwrite_count}，已一致跳过 {same}{extra}")
        if not todo and not moves and not needs_version:
            report(100, "已是最新，无需改动")
            log("已经是最新，不需要改动任何文件。")
            return {
                "status": "latest", "modifier": "kerosene", "version": deploy_version,
                "root": str(target_path), "branch": branch, "branch_tag": vodka_layout.branch_tag(target_path), "target_kind": kind,
                "mods": str(mods_dir), "total": total,
                "new": 0, "overwritten": 0, "skipped": same, "moved": 0,
                "backed_up": 0, "backup": "", "menu_key": MENU_KEY, "note": NOTE,
                "version_file_written": False, "loader_foreign_replaced": False,
            }

        if not mods_dir.exists():
            mods_dir.mkdir(parents=True, exist_ok=True)
            log(f"{mods_dir.name} 目录不存在，已新建")
        for rel_dir in dirs:
            target_path.joinpath(*_rel_parts(rel_dir)).mkdir(parents=True, exist_ok=True)

        backup: Path | None = None

        def ensure_backup() -> Path:
            nonlocal backup
            if backup is None:
                stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
                backup_root = target_path / BACKUP_ROOT
                candidate = backup_root / stamp
                suffix = 1
                while candidate.exists():
                    candidate = backup_root / f"{stamp}-{suffix}"
                    suffix += 1
                candidate.mkdir(parents=True, exist_ok=False)
                backup = candidate
                log(f"正在备份将被覆盖或移走的旧文件到：{candidate}")
            return backup

        loader_foreign_replaced = False
        if loader_path.is_file() and any(rel == LOADER_NAME for rel, _ in todo):
            own_markers = (mods_dir / "ViceHookLoader.log").is_file() or _vicehook_path(target_path).is_file()
            if not own_markers:
                loader_foreign_replaced = True
                log("检测到已有的 xinput1_4.dll 不是 ViceHook 加载器（可能属于其他模组），将先备份再替换。")

        moved_count = 0
        for source, reason in moves:
            rel = source.relative_to(target_path)
            destination = ensure_backup().joinpath(*rel.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(source), str(destination))
            moved_count += 1
            log(f"已移走{reason}：{rel.as_posix()}")

        backed = 0
        for rel, entry in todo:
            destination = target_path.joinpath(*_rel_parts(rel))
            if destination.is_file():
                old = ensure_backup().joinpath(*_rel_parts(rel))
                old.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(destination), str(old))
                backed += 1
        if needs_version and version_path.is_file():
            old = ensure_backup() / mods_dir.name / DATA_NAME / "version.txt"
            old.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(version_path), str(old))
            backed += 1
        if backed == 0 and moved_count == 0:
            log("没有需要备份的旧文件")
        elif backed:
            log(f"已备份将被覆盖的旧文件 {backed} 个。")

        report(44, "写入 Kerosene 文件")
        for index, (rel, entry) in enumerate(todo):
            destination = target_path.joinpath(*_rel_parts(rel))
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry, "r") as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output, 1024 * 1024)
            if index % 20 == 0 or index == len(todo) - 1:
                report(44 + int(42 * (index + 1) / len(todo)), "写入 Kerosene 文件")

        if needs_version:
            version_path.parent.mkdir(parents=True, exist_ok=True)
            version_path.write_bytes(expected_version)

        report(88, "逐文件校验 SHA256")
        bad: list[str] = []
        for index, (rel, entry) in enumerate(files):
            destination = target_path.joinpath(*_rel_parts(rel))
            if not destination.is_file() or menyoo.sha256_file(destination) != source_hash[rel]:
                bad.append(rel)
            if index % 50 == 0 or index == total - 1:
                report(88 + int(11 * (index + 1) / total), "逐文件校验 SHA256")
        if bad:
            raise RuntimeError("写入后校验失败：" + "、".join(bad[:8]))
        try:
            version_ok = version_path.read_bytes() == expected_version
        except OSError:
            version_ok = False
        if not version_ok:
            raise RuntimeError(f"写入后校验失败：{mods_dir.name}\\Kerosene\\version.txt 不一致。")

    if kind == "lmb":
        # LMB 根运行时靠 vise.ini 的 enable_overlay 打开覆盖层（2026-12-30 实锤）。
        # 只改已有 vise.ini 里的这一项，改前备份；没有该文件不臆造格式，只提示。
        vise_ini = target_path / "vise.ini"
        if vise_ini.is_file():
            try:
                text = vise_ini.read_text(encoding="utf-8-sig", errors="replace")
                if "enable_overlay=true" not in text.replace(" ", "").lower():
                    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
                    backup_ini = target_path / BACKUP_ROOT / stamp / "vise.ini"
                    backup_ini.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(vise_ini, backup_ini)
                    if "enable_overlay" in text.lower():
                        text = re.sub(r"(?im)^\s*enable_overlay\s*=.*$", "enable_overlay=true", text)
                    else:
                        text = text.rstrip("\r\n") + "\nenable_overlay=true\n"
                    vise_ini.write_text(text, encoding="utf-8")
                    log("已把根目录 vise.ini 的 enable_overlay 设为 true（原文件已备份）。")
            except OSError as exc:
                log(f"vise.ini 未能修改（{exc}），请手动确认 enable_overlay=true。")
        else:
            log("未找到根目录 vise.ini，请确认 LMB 运行时完整；Kerosene 文件已按 plugins\\ 布局部署。")

    _remember_install(target_path, kind)
    report(100, "Kerosene 部署完成")
    log(f"校验通过：SHA256 全部一致，共 {total} 个文件。")
    return {
        "status": "installed", "modifier": "kerosene", "version": deploy_version,
        "root": str(target_path), "branch": branch, "branch_tag": vodka_layout.branch_tag(target_path), "target_kind": kind,
        "mods": str(mods_dir), "total": total,
        "new": new_count, "overwritten": overwrite_count, "skipped": same, "moved": moved_count,
        "backed_up": backed, "backup": str(backup) if backup else "", "menu_key": MENU_KEY, "note": NOTE,
        "version_file_written": needs_version, "loader_foreign_replaced": loader_foreign_replaced,
    }
