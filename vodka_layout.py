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
LMB_MAIN = "larp.exe"
LMB_LAUNCHER = "larp-launcher.exe"
LMB_DISPLAY = "LMB（Larp More Better）"
# LMB 0.9.1 原生运行时对 Menyoo/Kerosene 的兼容性未经验证，部署前必须警告。
LMB_COMPAT_WARNING = "警告：LMB 0.9.1 原生运行时对 Menyoo/Kerosene 兼容性未验证，可能无法呼出或崩溃，部署前已备份。"
LMB_NOT_READY = "LMB 还没完成首次准备（Prepare to Play），准备完再部署"
LMB_KEY_FILES = ("larp-launcher.exe", "tools/larp_runtime.dll", "tools/larp_hal.dll")
LMB_NOT_APPLICABLE = "不适用：该功能是 VODKA 专属，LMB 不需要也不能安装。"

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


def _has_file_ci(directory: Path, name: str) -> bool:
    try:
        return any(entry.is_file() and entry.name.lower() == name.lower()
                   for entry in directory.iterdir())
    except OSError:
        return False


def is_lmb_dir(path: str | Path | None) -> bool:
    """目录是否像 LMB（Larp More Better）：有 larp-launcher.exe，且带 LMB 特征文件。

    特征文件任一即可：lmb.toml（Prepare 后生成）或 tools\\larp_runtime.dll /
    tools\\larp_hal.dll（包内自带）。只凭启动器名不认，避免误认普通目录。
    """
    if not path:
        return False
    candidate = Path(path).expanduser()
    try:
        if not candidate.is_dir() or not _has_file_ci(candidate, LMB_LAUNCHER):
            return False
        if _has_file_ci(candidate, "lmb.toml"):
            return True
        tools = candidate / "tools"
        return tools.is_dir() and (_has_file_ci(tools, "larp_runtime.dll")
                                   or _has_file_ci(tools, "larp_hal.dll"))
    except OSError:
        return False


def lmb_ready(path: str | Path | None) -> bool:
    """LMB 是否已完成首次 Prepare：根目录已生成原生主程序 larp.exe。"""
    if not is_lmb_dir(path):
        return False
    return _has_file_ci(Path(path).expanduser(), LMB_MAIN)


def modifier_dir_name(path: str | Path | None) -> str:
    """修改器落位目录名：LMB 用根目录 plugins\\（根运行时），VODKA 用 mods\\。"""
    return "plugins" if target_kind(path) == "lmb" else "mods"


def target_kind(path: str | Path | None) -> str | None:
    """修改器部署目标类型：``"vodka"`` / ``"lmb"`` / ``None``（都不是）。"""
    # LMB 目录混有单个 stray vodka exe 时仍认 LMB；只有成对 VODKA 才压过 LMB
    if is_lmb_dir(path) and not has_launcher(path):
        return "lmb"
    if is_vodka_dir(path):
        return "vodka"
    if is_lmb_dir(path):
        return "lmb"
    return None


def expected_pair_names(directory: str | Path) -> tuple[str, str]:
    """检查报告用：优先成对的真实名称；残缺目录按已有分支名推断；全无则官方默认。"""
    if is_lmb_dir(directory):
        return LMB_MAIN, LMB_LAUNCHER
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
    if is_lmb_dir(directory):
        return LMB_DISPLAY
    pair = launcher_pair(directory) or expected_pair_names(directory)
    main = pair[0].lower()
    if main == OFFICIAL_MAIN or not main.startswith("vodka-"):
        return "VODKA 官方版"
    stem = main[:-4] if main.endswith(".exe") else main
    label = stem[len("vodka-"):]
    words = [part for part in re.split(r"[-_.]+", label) if part]
    if not words:
        return "VODKA 官方版"
    if label.lower() == "rdna":
        return "Vodka RDNA（AMD 分支）"
    if words[0].lower() == "vodka":
        return " ".join(word.capitalize() if word.islower() else word for word in words)
    return "Vodka " + " ".join(word.capitalize() if word.islower() else word for word in words)


def branch_tag(directory: str | Path) -> str:
    """分支简称：官方 ``VODKA``；分支为主程序去扩展名，如 ``vodka-continued``。"""
    if is_lmb_dir(directory):
        return "LMB"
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
    if has_launcher(base) or is_lmb_dir(base):
        return base.resolve()
    candidates: list[Path] = []
    try:
        for child in base.iterdir():
            try:
                if child.is_dir() and (has_launcher(child) or is_lmb_dir(child)):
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
            lowered = path.name.lower()
            is_backup = any(token in lowered for token in ("backup", "备份", ".bak", "-old"))
            runtime_dirs = sum(
                1 for name in ("dlss", "streamline", "D3D12", "fsr", "xess", "mfg")
                if (path / name).is_dir()
            )
            return (0 if is_backup else 1, runtime_dirs,
                    _name_version_key(path.name), mtime)
        return max(candidates, key=sort_key)
    if deep:
        best: list[Path] = []
        for current, dirs, _files in os.walk(base, followlinks=False):
            dirs[:] = sorted(name for name in dirs if not name.startswith("."))
            if has_launcher(current) or is_lmb_dir(current):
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


def is_install_dir(path: str | Path | None) -> bool:
    """目录是否是可部署/可检查的安装目录：VODKA 成对，或 LMB（启动器+特征文件）。"""
    return bool(path) and (has_launcher(path) or is_lmb_dir(path))


def install_descriptor(directory: str | Path | None) -> dict | None:
    """统一描述安装目录：{kind, main, launcher, ready}。

    LMB 全新包只有启动器、没有 larp.exe（Prepare 后生成），所以 main 给
    期望名、ready=False；快捷方式/部署只用 launcher，不要求 main 存在。
    """
    if not directory:
        return None
    base = Path(directory).expanduser()
    if is_lmb_dir(base):
        return {"kind": "lmb", "main": LMB_MAIN, "launcher": LMB_LAUNCHER,
                "ready": lmb_ready(base)}
    pair = launcher_pair(base)
    if pair:
        return {"kind": "vodka", "main": pair[0], "launcher": pair[1], "ready": True}
    return None


def names_install_descriptor(names: Iterable[str]) -> dict | None:
    """从压缩包条目名识别安装包：VODKA 成对，或 LMB（larp-launcher.exe +
    同层 lmb.toml / tools/larp_runtime.dll / tools/larp_hal.dll）。
    返回 {kind, main, launcher, ready, layer}；LMB 未 Prepare 时 main 为期望名。"""
    layers: dict[str, dict[str, str]] = {}
    for raw in names:
        name = str(raw).replace("\\", "/").strip("/")
        if not name or name.endswith("/"):
            continue
        parts = name.split("/")
        layers.setdefault("/".join(parts[:-1]).lower(), {})[parts[-1].lower()] = parts[-1]
    pair = names_launcher_pair(names)
    if pair:
        return {"kind": "vodka", "main": pair[0], "launcher": pair[1], "ready": True, "layer": ""}
    for layer, files in layers.items():
        launcher = files.get(LMB_LAUNCHER)
        if not launcher:
            continue
        tools_layer = (layer + "/tools").strip("/")
        tools = layers.get(tools_layer, {})
        if "lmb.toml" in files or "larp_runtime.dll" in tools or "larp_hal.dll" in tools:
            return {"kind": "lmb", "main": files.get(LMB_MAIN, LMB_MAIN),
                    "launcher": launcher, "ready": LMB_MAIN in files, "layer": layer}
    return None
