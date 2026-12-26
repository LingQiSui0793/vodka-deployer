"""跨分支 VODKA 目录/启动器识别。

官方包：``vodka.exe`` + ``vodka-launcher.exe``
第三方分支（如 vodka-continued）：``<分支名>.exe`` + ``<分支名>-launcher.exe``

所有判断都要求两个文件在同一层成对出现，避免把只有一个 exe 的杂项目录当成 VODKA。
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Iterable

OFFICIAL_MAIN = "vodka.exe"
OFFICIAL_LAUNCHER = "vodka-launcher.exe"

# vodka.exe / vodka-launcher.exe / vodka-continued.exe / vodka-continued-launcher.exe …
# 只接受 ASCII 分支名，避免匹配到“Vodka一键部署助手.exe”。
_PROGRAM_RE = re.compile(r"^vodka(?:[-_][a-z0-9][a-z0-9._-]*)?(?:-launcher)?\.exe$", re.I)


def is_vodka_program_name(name: str) -> bool:
    return bool(_PROGRAM_RE.match(str(name or "").strip()))


def _pairs(directory: str | Path) -> list[tuple[str, str, Path, Path]]:
    """返回目录内所有 (主程序名, 启动器名, 主程序路径, 启动器路径)。"""
    base = Path(directory)
    try:
        files = {entry.name.lower(): entry for entry in base.iterdir() if entry.is_file()}
    except OSError:
        return []
    pairs: list[tuple[str, str, Path, Path]] = []
    for low, launcher_path in files.items():
        if not low.endswith("-launcher.exe"):
            continue
        main_low = low[: -len("-launcher.exe")] + ".exe"
        main_path = files.get(main_low)
        if main_path is None or not is_vodka_program_name(main_low):
            continue
        pairs.append((main_path.name, launcher_path.name, main_path, launcher_path))
    return pairs


def launcher_pair(directory: str | Path) -> tuple[str, str] | None:
    """返回 (主程序名, 启动器名)。

    多个分支并存时优先第三方分支（例如把 vodka-continued 覆盖到原官方目录后，继续用分支启动器）；
    只有官方一对时用官方。同名对按文件名稳定排序。
    """
    pairs = _pairs(directory)
    if not pairs:
        return None

    def sort_key(pair):
        main_name, _launcher_name, _main_path, _launcher_path = pair
        return (main_name.lower() != OFFICIAL_MAIN, main_name.lower())

    best = max(pairs, key=sort_key)
    return best[0], best[1]


def has_launcher(directory: str | Path) -> bool:
    return launcher_pair(directory) is not None


def expected_pair_names(directory: str | Path) -> tuple[str, str]:
    """检查报告用：优先成对的真实名称；残缺目录按已有分支名推断；全无则官方默认。"""
    pair = launcher_pair(directory)
    if pair:
        return pair
    base = Path(directory)
    try:
        names = sorted(entry.name for entry in base.iterdir() if entry.is_file())
    except OSError:
        return OFFICIAL_MAIN, OFFICIAL_LAUNCHER
    for name in names:
        if not is_vodka_program_name(name):
            continue
        low = name.lower()
        if low.endswith("-launcher.exe"):
            return low[: -len("-launcher.exe")] + ".exe", name
        return name, low[: -len(".exe")] + "-launcher.exe"
    return OFFICIAL_MAIN, OFFICIAL_LAUNCHER


def is_vodka_dir(path: str | Path | None) -> bool:
    """目录是否像 VODKA 目录：有完整主程序+启动器对，或至少有一个分支程序文件。"""
    if not path:
        return False
    candidate = Path(path)
    try:
        if not candidate.is_dir():
            return False
        if launcher_pair(candidate):
            return True
        return any(entry.is_file() and is_vodka_program_name(entry.name) for entry in candidate.iterdir())
    except OSError:
        return False


def branch_display(directory: str | Path) -> str:
    """返回目录所属分支的可读名称：官方 ``VODKA 官方版``；``vodka-continued`` → ``Vodka Continued``。"""
    pair = launcher_pair(directory) or expected_pair_names(directory)
    main = pair[0].lower()
    if main == OFFICIAL_MAIN or not main.startswith("vodka-"):
        return "VODKA 官方版"
    stem = main[:-4] if main.endswith(".exe") else main
    label = stem[len("vodka-"):]
    words = [part for part in re.split(r"[-_.]+", label) if part]
    if not words:
        return "VODKA 官方版"
    if words[0].lower() == "vodka":
        return " ".join(word.capitalize() if word.islower() else word for word in words)
    return "Vodka " + " ".join(word.capitalize() if word.islower() else word for word in words)


def branch_tag(directory: str | Path) -> str:
    """分支简称：官方 ``VODKA``；分支为主程序去扩展名，如 ``vodka-continued``。"""
    pair = launcher_pair(directory) or expected_pair_names(directory)
    main = pair[0]
    if main.lower() == OFFICIAL_MAIN:
        return "VODKA"
    return main[:-4] if main.lower().endswith(".exe") else main


def _name_version_key(name: str) -> tuple:
    match = re.search(r"(\d+(?:\.\d+){1,3})(?:-([0-9A-Za-z.-]+))?", name)
    if not match:
        return (-1, -1, -1, -1, "")
    pre = match.group(2) or ""
    # 正式版优先于预发布版（与 backend.parse_version 的排序方向一致：预发布视为更旧）
    return tuple(int(part) for part in match.group(1).split(".")) + (0 if pre else 1, pre)


def resolve_install_root(folder: str | Path | None, deep: bool = False) -> Path | None:
    """从全量包文件夹解析真正可用的 VODKA 目录（与一键部署“找已解压目录”同一规则）。

    顺序：目录本身成对 → 直接子目录成对（多个取版本最新）→（``deep`` 时）向下递归找最浅的成对目录。
    """
    if not folder:
        return None
    base = Path(folder).expanduser()
    try:
        if not base.is_dir():
            return None
    except OSError:
        return None
    if has_launcher(base):
        return base.resolve()
    candidates: list[Path] = []
    try:
        for child in base.iterdir():
            try:
                if child.is_dir() and has_launcher(child):
                    candidates.append(child.resolve())
            except OSError:
                continue
    except OSError:
        pass
    if candidates:
        def sort_key(path: Path):
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = 0.0
            return (_name_version_key(path.name), mtime)
        return max(candidates, key=sort_key)
    if deep:
        best: list[Path] = []
        for current, dirs, _files in os.walk(base, followlinks=False):
            dirs[:] = sorted(name for name in dirs if not name.startswith("."))
            if has_launcher(current):
                best.append(Path(current).resolve())
        if best:
            best.sort(key=lambda p: (len(p.relative_to(base.resolve()).parts), str(p).lower()))
            return best[0]
    return None


def names_launcher_pair(names: Iterable[str]) -> tuple[str, str] | None:
    """从压缩包条目名中找同一层的 (主程序, 启动器) 文件名（保留原大小写）。"""
    layers: dict[str, dict[str, str]] = {}
    for raw in names:
        name = str(raw).replace("\\", "/").strip("/")
        if not name or name.endswith("/"):
            continue
        parts = name.split("/")
        base = parts[-1]
        if not base:
            continue
        layers.setdefault("/".join(parts[:-1]).lower(), {})[base.lower()] = base
    for files in layers.values():
        for low, original in files.items():
            if not low.endswith("-launcher.exe"):
                continue
            main = files.get(low[: -len("-launcher.exe")] + ".exe")
            if main and is_vodka_program_name(main):
                return main, original
    return None
