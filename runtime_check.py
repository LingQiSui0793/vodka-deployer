"""根据 VODKA 自带 PowerShell 清单动态检查运行库，并支持一键修复（兼容官方与 Vodka Continued 等分支）。"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import time
from typing import Callable, Iterator
import urllib.parse
import urllib.request

import vodka_layout

_PS_SINGLE = r"'(?:''|[^'])*'"
_PS_DOUBLE = r'"(?:`.|[^"`])*"'
_PS_STRING = rf"(?:{_PS_SINGLE}|{_PS_DOUBLE})"


def _unquote(value: str) -> str:
    value = value.strip()
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    if value.startswith('"') and value.endswith('"'):
        return re.sub(r"`(.)", r"\1", value[1:-1])
    return value


def _block(text: str, opening: int) -> tuple[str, int]:
    """提取 PowerShell @{...} 块，跳过引号和注释中的括号。"""
    if opening >= len(text) or text[opening] != "{":
        raise ValueError("内部清单解析位置无效")
    depth = 0
    quote = None
    index = opening
    while index < len(text):
        char = text[index]
        if quote == "'":
            if char == "'":
                if index + 1 < len(text) and text[index + 1] == "'":
                    index += 2
                    continue
                quote = None
        elif quote == '"':
            if char == "`":
                index += 2
                continue
            if char == '"':
                quote = None
        else:
            if char in {"'", '"'}:
                quote = char
            elif char == "#":
                newline = text.find("\n", index)
                if newline < 0:
                    break
                index = newline
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return text[opening + 1:index], index + 1
        index += 1
    raise RuntimeError("get-runtimes.ps1 的组件清单括号不完整。")


def _component_blocks(text: str) -> Iterator[tuple[str, str]]:
    """生成 $runtimes 顶层的名称和内容，不误取嵌套 hashtable。"""
    depth = 0
    quote = None
    index = 0
    while index < len(text):
        char = text[index]
        if quote == "'":
            if char == "'":
                if index + 1 < len(text) and text[index + 1] == "'":
                    index += 2
                    continue
                quote = None
            index += 1
            continue
        if quote == '"':
            if char == "`":
                index += 2
                continue
            if char == '"':
                quote = None
            index += 1
            continue
        if char in {"'", '"'}:
            quote = char
            index += 1
            continue
        if char == "#":
            newline = text.find("\n", index)
            index = len(text) if newline < 0 else newline + 1
            continue
        if char == "{":
            depth += 1
            index += 1
            continue
        if char == "}":
            depth -= 1
            index += 1
            continue
        if depth == 0:
            match = re.match(r"([A-Za-z0-9_]+)\s*=\s*@\{", text[index:])
            if match:
                name = match.group(1)
                opening = index + match.end() - 1
                content, end = _block(text, opening)
                yield name, content
                index = end
                continue
        index += 1


def parse_runtime_manifest(script_path: str | os.PathLike) -> list[dict]:
    """从 param 默认数组和 $runtimes hashtable 解析组件、文件与 SHA256。"""
    path = Path(script_path)
    text = path.read_text(encoding="utf-8-sig", errors="strict")
    match = re.search(r"\$runtimes\s*=\s*@\{", text, re.I)
    if not match:
        raise RuntimeError(f"运行库脚本缺少 $runtimes 清单：{path}")
    manifest_text, _ = _block(text, match.end() - 1)
    components_match = re.search(r"\$Components\s*=\s*@\((.*?)\)", text[:match.start()], re.I | re.S)
    if not components_match:
        raise RuntimeError("运行库脚本缺少 $Components 默认组件数组。")
    required_names = {_unquote(item) for item in re.findall(_PS_STRING, components_match.group(1))}
    components = []
    for name, content in _component_blocks(manifest_text):
        label_match = re.search(rf"(?im)^\s*Label\s*=\s*({_PS_STRING})", content)
        folder_match = re.search(rf"(?im)^\s*Folder\s*=\s*({_PS_STRING})", content)
        if not label_match:
            raise RuntimeError(f"组件 {name} 缺少 Label，无法可靠检查运行库。")
        files = []
        file_pattern = re.compile(rf"New-RuntimeFile\s+({_PS_STRING})\s+({_PS_STRING})", re.I)
        for file_match in file_pattern.finditer(content):
            filename = _unquote(file_match.group(1))
            sha256 = _unquote(file_match.group(2))
            if not re.fullmatch(r"[0-9A-Fa-f]{64}", sha256):
                raise RuntimeError(f"组件 {name} 的文件 {filename} 具有无效 SHA256。")
            files.append({"name": filename, "sha256": sha256.upper()})
        if not files:
            raise RuntimeError(f"组件 {name} 未解析到 New-RuntimeFile 文件。")
        components.append({
            "id": name,
            "label": _unquote(label_match.group(1)),
            "folder": _unquote(folder_match.group(1)) if folder_match else "",
            "required": name in required_names,
            "files": files,
        })
    if not components:
        raise RuntimeError("未能从运行库脚本解析任何组件。")
    missing_defaults = required_names - {component["id"] for component in components}
    if missing_defaults:
        raise RuntimeError(f"默认组件未出现在清单中：{', '.join(sorted(missing_defaults))}")
    return components


def _safe_runtime_path(root: Path, folder: str, filename: str) -> Path:
    combined = Path(folder) / Path(filename.replace("/", os.sep))
    if combined.is_absolute() or ".." in combined.parts:
        raise ValueError("清单路径越出 VODKA 安装目录")
    path = (root / combined).resolve()
    try:
        path.relative_to(root)
    except ValueError as exc:
        raise ValueError("清单路径越出 VODKA 安装目录") from exc
    return path


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().upper()


def _item(name: str, required: bool, status: str, details: str, path: str = "",
          key: str = "", fix: str = "") -> dict:
    return {
        "name": name, "required": required, "status": status, "details": details,
        "path": path, "key": key, "fix": fix,
    }


def _registry_value(root_key, key_path: str, value_name: str, access: int) -> str | int | None:
    import winreg
    try:
        with winreg.OpenKey(root_key, key_path, 0, access) as key:
            value, _kind = winreg.QueryValueEx(key, value_name)
            return value
    except (OSError, FileNotFoundError):
        return None


def _vc_runtime(architecture: str) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "仅 Windows 支持注册表检查"
    import winreg
    key_path = rf"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\{architecture}"
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        installed = _registry_value(winreg.HKEY_LOCAL_MACHINE, key_path, "Installed", winreg.KEY_READ | view)
        if installed == 1:
            version = _registry_value(winreg.HKEY_LOCAL_MACHINE, key_path, "Version", winreg.KEY_READ | view)
            return True, f"已安装，版本 {version or '未知'}"
    return False, "注册表未找到已安装的 VC++ 2015-2022 运行库"


def _webview2() -> tuple[bool, str]:
    client_id = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    if os.name == "nt":
        import winreg
        for hive, hive_name in ((winreg.HKEY_LOCAL_MACHINE, "HKLM"), (winreg.HKEY_CURRENT_USER, "HKCU")):
            for prefix in (r"SOFTWARE\Microsoft\EdgeUpdate\Clients", r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients"):
                version = _registry_value(hive, rf"{prefix}\{client_id}", "pv", winreg.KEY_READ)
                if version:
                    return True, f"已安装，版本 {version}（{hive_name}）"
    for env_name in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        base = os.environ.get(env_name)
        if base and (Path(base) / "Microsoft" / "EdgeWebView" / "Application").is_dir():
            return True, "检测到 Edge WebView2 Runtime 目录"
    return False, "未检测到 Microsoft Edge WebView2 Runtime"


def _system_items(root: Path) -> list[dict]:
    items = []
    for architecture, display, fix in (("x64", "VC++ 2015-2022 x64", "vc_x64"), ("x86", "VC++ 2015-2022 x86", "vc_x86")):
        ok, details = _vc_runtime(architecture)
        items.append(_item(display, True, "ok" if ok else "missing", details, key=fix, fix=fix))
    ok, details = _webview2()
    items.append(_item("Microsoft Edge WebView2", True, "ok" if ok else "missing", details, key="webview2", fix="webview2"))
    system_root = Path(os.environ.get("SystemRoot", r"C:\Windows"))
    directx_dir = system_root / "System32"
    missing_directx = [name for name in ("dxgi.dll", "d3d11.dll", "d3d12.dll") if not (directx_dir / name).is_file()]
    items.append(_item(
        "DirectX (dxgi/d3d11/d3d12)", True, "ok" if not missing_directx else "missing",
        "系统 DirectX 文件齐全" if not missing_directx else "缺少：" + "、".join(missing_directx), str(directx_dir),
        key="directx",
    ))
    main_name, launcher_name = vodka_layout.expected_pair_names(root)
    branch = vodka_layout.branch_display(root)
    for key, executable in (("main", main_name), ("launcher", launcher_name)):
        path = root / executable
        ok = path.is_file()
        if ok:
            details = f"{branch} 程序文件存在"
        elif key == "main":
            details = f"{branch} 主程序缺失（{executable}）"
        else:
            details = f"{branch} 启动器缺失（{launcher_name}）"
        items.append(_item(executable, True, "ok" if ok else "missing", details, str(path), key=key))
    powershell = shutil.which("powershell.exe") or shutil.which("powershell")
    if not powershell:
        candidate = system_root / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        powershell = str(candidate) if candidate.is_file() else None
    items.append(_item("Windows PowerShell", True, "ok" if powershell else "missing",
                       f"已找到：{powershell}" if powershell else "找不到 powershell.exe", powershell or "", key="powershell"))
    return items


def _lmb_items(root: Path) -> list[dict]:
    items = []
    for relative in vodka_layout.LMB_KEY_FILES:
        path = root / relative
        ok = path.is_file()
        items.append(_item(relative, True, "ok" if ok else "missing",
                           "LMB 关键文件存在" if ok else f"LMB 关键文件缺失：{relative}",
                           str(path), key=f"lmb:{relative}", fix="lmb_files"))
    ready = vodka_layout.lmb_ready(root)
    items.append(_item("larp.exe（Prepare 生成）", False, "ok" if ready else "skipped",
                       "已完成首次 Prepare to Play" if ready
                       else "还没完成首次准备（Prepare to Play）：打开 LMB 启动器完成准备后生成，部署修改器前必须先准备",
                       str(root / "larp.exe"), key="lmb_ready"))
    items.append(_item("lmb.toml（Prepare 生成）", False,
                       "ok" if (root / "lmb.toml").is_file() else "skipped",
                       "偏好配置已生成" if (root / "lmb.toml").is_file() else "未生成（首次 Prepare 后生成）",
                       str(root / "lmb.toml"), key="lmb_toml"))
    for name in ("DLSS / MFG / Neural Rendering 等 VODKA 专属运行库",
                 "VC++ / WebView2（VODKA 启动器组件）"):
        items.append(_item(name, False, "skipped",
                           "不适用：LMB 不需要也不能安装 VODKA 专属运行库",
                           "", key="not_applicable"))
    return items


def _check_lmb(root_path: Path) -> dict:
    branch = vodka_layout.branch_display(root_path)
    items = _lmb_items(root_path)
    missing = [i["name"] for i in items if i["status"] == "missing"]
    required = [i for i in items if i["required"]]
    required_ok = sum(i["status"] == "ok" for i in required)
    passed = required_ok == len(required)
    ready = vodka_layout.lmb_ready(root_path)
    summary = (f"[{branch}] 关键文件齐全（{required_ok}/{len(required)}）"
               + ("，已完成 Prepare。" if ready else "，但还没完成首次 Prepare to Play。")
               if passed else
               f"[{branch}] 关键文件缺失（{required_ok}/{len(required)}）：{'、'.join(missing)}")
    lines = ["LMB 完整性检查报告", "=" * 36, f"安装目录：{root_path}",
             f"识别的分支：{branch}（LMB）", f"结果：{summary}", "", "详细项目："]
    status_names = {"ok": "正常", "missing": "缺失", "mismatch": "校验不符", "skipped": "跳过/不适用"}
    for item in items:
        lines.append(f"[{status_names[item['status']]}] [{'必需' if item['required'] else '可选'}] {item['name']}")
        lines.append(f"  {item['details']}")
        if item["path"]:
            lines.append(f"  路径：{item['path']}")
    return {"root": str(root_path), "branch": branch, "branch_tag": "LMB", "kind": "lmb",
            "ready": ready, "items": items, "missing": missing, "mismatches": [],
            "passed": passed, "required_total": len(required), "required_ok": required_ok,
            "manifest_required_total": len(required), "manifest_required_ok": required_ok,
            "manifest_passed": passed, "manifest_all_passed": passed,
            "summary": summary, "text": "\n".join(lines)}


def check_runtimes(root: str | os.PathLike, include_optional: bool = False) -> dict:
    """检查脚本声明的每个文件（包括许可证）及 VODKA 所需系统组件。兼容官方与第三方分支。"""
    root_path = Path(root).expanduser().resolve()
    if vodka_layout.is_lmb_dir(root_path):
        return _check_lmb(root_path)
    script = root_path / "scripts" / "get-runtimes.ps1"
    if not script.is_file():
        raise RuntimeError(
            f"找不到运行库清单脚本：{script}\n（当前目录：{root_path}；请确认选择的是 VODKA 安装目录，"
            "官方 vodka.exe + vodka-launcher.exe 或分支如 vodka-continued.exe + vodka-continued-launcher.exe 所在目录）"
        )
    branch = vodka_layout.branch_display(root_path)
    components = parse_runtime_manifest(script)
    items = []
    for component in components:
        required = component["required"]
        for file_info in component["files"]:
            relative = str(Path(component["folder"]) / file_info["name"]) if component["folder"] else file_info["name"]
            name = f"{component['label']} — {relative}"
            key = f"file:{component['id']}:{relative.replace(os.sep, '/')}"
            if not required and not include_optional:
                path = root_path / component["folder"] / file_info["name"]
                items.append(_item(name, False, "skipped", "可选组件，未纳入本次检查", str(path), key=key, fix="vodka_files"))
                continue
            try:
                path = _safe_runtime_path(root_path, component["folder"], file_info["name"])
            except ValueError as exc:
                items.append(_item(name, required, "mismatch", str(exc), key=key, fix="vodka_files"))
                continue
            if not path.is_file():
                items.append(_item(name, required, "missing", "文件缺失", str(path), key=key, fix="vodka_files"))
                continue
            try:
                actual = _sha256(path)
            except OSError as exc:
                items.append(_item(name, required, "missing", f"无法读取文件：{exc}", str(path), key=key, fix="vodka_files"))
                continue
            if actual != file_info["sha256"]:
                items.append(_item(name, required, "mismatch",
                                   f"SHA256 不匹配：实际 {actual}，应为 {file_info['sha256']}", str(path), key=key, fix="vodka_files"))
            else:
                items.append(_item(name, required, "ok", "文件存在且 SHA256 校验通过", str(path), key=key, fix="vodka_files"))
    # DLSS 5 Neural Rendering 不在 get-runtimes.ps1 清单里（启动器单独管理），
    # 这里补查两个后端文件：RTX 50 签名版与 RTX 20/30/40 兼容版。
    for label, folder, expected in (
        ("DLSS 5 Neural Rendering 310.9.16 (RTX 50, NVIDIA-signed)", "dlss",
         "2BC19BC09A7B89DD44F73E2AC0108FCC586E2154BDD0830F242F4F040E28789F"),
        ("DLSS 5 Neural Rendering 310.9.16 (RTX 20/30/40 兼容版)", "dlss-nr-compat",
         "CDFA6C1EC784867182164C7836F324F087B5C9F374D0C9FE46F54999FEABF3ED"),
    ):
        relative = f"{folder}/nvngx_dlssnr.dll"
        path = root_path / folder / "nvngx_dlssnr.dll"
        name = f"{label} — {relative}"
        key = f"file:DLSSNR:{relative}"
        if not include_optional:
            items.append(_item(name, False, "skipped", "可选组件，未纳入本次检查",
                               str(path), key=key, fix="vodka_files"))
        elif not path.is_file():
            items.append(_item(name, False, "missing", "文件缺失", str(path),
                               key=key, fix="vodka_files"))
        else:
            try:
                actual = _sha256(path)
            except OSError as exc:
                actual = ""
                items.append(_item(name, False, "missing", f"无法读取文件：{exc}",
                                   str(path), key=key, fix="vodka_files"))
            if actual == expected:
                items.append(_item(name, False, "ok", "文件存在且 SHA256 校验通过",
                                   str(path), key=key, fix="vodka_files"))
            elif actual:
                items.append(_item(name, False, "mismatch",
                                   f"SHA256 不匹配：实际 {actual}，应为 {expected}",
                                   str(path), key=key, fix="vodka_files"))
    manifest_required_items = [item for item in items if item["required"]]
    manifest_required_ok = sum(item["status"] == "ok" for item in manifest_required_items)
    items.extend(_system_items(root_path))
    missing = [item["name"] for item in items if item["status"] == "missing"]
    mismatches = [item["name"] for item in items if item["status"] == "mismatch"]
    required_items = [item for item in items if item["required"]]
    required_ok = sum(item["status"] == "ok" for item in required_items)
    required_total = len(required_items)
    passed = required_total > 0 and required_ok == required_total
    optional_missing = [item["name"] for item in items if not item["required"] and item["status"] in {"missing", "mismatch"}]
    if passed:
        summary = f"[{branch}] 检查通过：{required_ok}/{required_total} 项必需检查正常。"
    else:
        summary = f"[{branch}] 检查未通过：{required_ok}/{required_total} 项必需检查正常，仍有必需组件缺失或校验失败。"
    lines = [
        "VODKA 运行库与系统环境检查报告",
        "=" * 36,
        f"安装目录：{root_path}",
        f"识别的分支：{branch}（{vodka_layout.branch_tag(root_path)}）",
        f"检查范围：{'必需及可选组件' if include_optional else '仅必需组件（可选组件已跳过）'}",
        f"结果：{summary}",
        "",
        "详细项目：",
    ]
    status_names = {"ok": "正常", "missing": "缺失", "mismatch": "校验不符", "skipped": "跳过"}
    for item in items:
        requirement = "必需" if item["required"] else "可选"
        lines.append(f"[{status_names[item['status']]}] [{requirement}] {item['name']}")
        lines.append(f"  {item['details']}")
        if item["path"]:
            lines.append(f"  路径：{item['path']}")
    required_missing = [item["name"] for item in required_items if item["status"] != "ok"]
    lines.extend(["", "必需项待处理清单："])
    lines.extend([f"- {name}" for name in required_missing] or ["- 无"])
    if optional_missing:
        lines.extend(["", "可选组件提示（不影响必需检查通过）："])
        lines.extend(f"- {name}" for name in optional_missing)
    report = {
        "root": str(root_path),
        "branch": branch,
        "branch_tag": vodka_layout.branch_tag(root_path),
        "items": items,
        "missing": missing,
        "mismatches": mismatches,
        "passed": passed,
        "required_total": required_total,
        "required_ok": required_ok,
        "manifest_required_total": len(manifest_required_items),
        "manifest_required_ok": manifest_required_ok,
        "manifest_passed": bool(manifest_required_items) and manifest_required_ok == len(manifest_required_items),
        "manifest_all_passed": bool(items) and all(
            item["status"] == "ok" for item in items if item.get("fix") == "vodka_files"
        ) if include_optional else bool(manifest_required_items) and manifest_required_ok == len(manifest_required_items),
        "summary": summary,
        "text": "\n".join(lines),
    }
    return report


def export_report(report: dict, path: str | os.PathLike) -> str:
    """将中文完整报告导出为 UTF-8 文本；.json 路径则导出结构化 JSON。"""
    destination = Path(path).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.suffix.lower() == ".json":
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        destination.write_text(report["text"], encoding="utf-8")
    return str(destination.resolve())


# --------------------------------------------------------------------------- 自动定位（与一键部署找文件夹同一流程）

def locate_vodka_root(packages: list[str] | tuple[str, ...] = (), detected: str | None = None,
                      current: str | None = None) -> tuple[str | None, str]:
    """按“一键部署找文件夹”的同一流程确定要检查的 VODKA 目录。

    1. 最新全量包所在文件夹里已解压好的 VODKA 目录（与一键部署“目标/本体文件夹”一致：目录本身或直接子目录成对）；
    2. 启动器配置 → 桌面/开始菜单快捷方式 → 非系统盘 3 层定位到的已安装目录；
    3. 仍然没有时保留传入的当前目录（若有效）。
    返回 ``(目录, 来源说明)``；找不到返回 ``(None, 说明)``。
    """
    tried: list[str] = []
    for item in packages or ():
        package_folder = Path(item).expanduser().parent
        key = str(package_folder).lower()
        if key in tried:
            continue
        tried.append(key)
        root = vodka_layout.resolve_install_root(package_folder)
        if root is not None:
            return str(root), f"最新全量包所在文件夹里已解压的 {vodka_layout.branch_display(root)} 目录：{package_folder}"
    if detected:
        candidate = Path(detected).expanduser()
        if candidate.is_dir() and vodka_layout.is_install_dir(candidate):
            return str(candidate.resolve()), "启动器配置 / 快捷方式 / 非系统盘定位到的已安装目录"
    if current:
        candidate = Path(current).expanduser()
        if candidate.is_dir() and vodka_layout.is_install_dir(candidate):
            return str(candidate.resolve()), "沿用当前填写的目录"
    if packages:
        return None, "已找到全量包，但尚未解压出 VODKA / LMB 目录（请先运行一键部署/解压）"
    return None, "所有磁盘未找到 VODKA / LMB 全量包或已安装目录"


# --------------------------------------------------------------------------- 一键修复

REDIST = {
    "vc_x64": {
        "label": "VC++ 2015-2022 x64 运行库",
        "url": "https://aka.ms/vs/17/release/vc_redist.x64.exe",
        "file": "vc_redist.x64.exe",
        "args": ["/install", "/quiet", "/norestart"],
    },
    "vc_x86": {
        "label": "VC++ 2015-2022 x86 运行库",
        "url": "https://aka.ms/vs/17/release/vc_redist.x86.exe",
        "file": "vc_redist.x86.exe",
        "args": ["/install", "/quiet", "/norestart"],
    },
    "webview2": {
        "label": "Microsoft Edge WebView2 Runtime",
        "url": "https://go.microsoft.com/fwlink/?linkid=2124701",
        "file": "MicrosoftEdgeWebView2RuntimeInstallerX64.exe",
        "args": ["/silent", "/install"],
    },
}
# 0 成功；3010/1641 成功但需重启；1638 已有更新版本（视为已修好）
_INSTALL_OK_CODES = {0, 3010, 1641, 1638}
_REPAIR_UA = "VodkaDeployer/1.7.0 (runtime repair)"


def _powershell_exe() -> str:
    found = shutil.which("powershell.exe") or shutil.which("powershell")
    if found:
        return found
    system_root = os.environ.get("SystemRoot", r"C:\Windows")
    candidate = Path(system_root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(candidate)


def _download_file(url: str, destination: Path, log: Callable[[str], object]) -> None:
    """流式下载到 .part 临时文件，成功后原子替换。"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": _REPAIR_UA})
    try:
        with urllib.request.urlopen(request, timeout=30) as response, temporary.open("wb") as handle:
            total = int(response.headers.get("Content-Length") or 0) if getattr(response, "headers", None) else 0
            done = 0
            marked = 0
            while True:
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                done += len(chunk)
                if total and (done - marked >= max(1, total // 10)):
                    marked = done
                    log(f"  已下载 {done * 100 // total}%（{done // 1024} / {total // 1024} KB）")
        if temporary.stat().st_size < 1024:
            raise RuntimeError("下载的文件异常（体积过小）")
        os.replace(temporary, destination)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _authenticode_subject(path: Path) -> str:
    """读取 Authenticode 签名者主题；仅当签名有效时返回，否则返回 INVALID:...。"""
    import subprocess

    script = (
        "$sig = Get-AuthenticodeSignature -LiteralPath $env:VODKA_SIG_TARGET; "
        "if ($sig.Status -eq 'Valid' -and $sig.SignerCertificate) { Write-Output $sig.SignerCertificate.Subject } "
        "else { Write-Output ('INVALID:' + $sig.Status) }"
    )
    env = dict(os.environ)
    env["VODKA_SIG_TARGET"] = str(path)
    completed = subprocess.run(
        [_powershell_exe(), "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=60,
    )
    return (completed.stdout or "").strip()


def _is_microsoft_signed(path: Path) -> bool:
    try:
        subject = _authenticode_subject(path)
    except Exception:
        return False
    return subject.startswith("CN=Microsoft") or "Microsoft Corporation" in subject


def _ensure_redistributable(key: str, download_dir: str | os.PathLike | None, log: Callable[[str], object]) -> Path:
    info = REDIST[key]
    folder = Path(download_dir) if download_dir else (
        Path(os.environ.get("LOCALAPPDATA") or os.environ.get("TEMP") or ".") / "VodkaDeployer" / "redist"
    )
    target = folder / info["file"]
    import sys
    bundled = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / "assets" / "redist" / info["file"]
    if bundled.is_file() and _is_microsoft_signed(bundled):
        log(f"{info['label']} 使用内置离线安装包（Microsoft 数字签名有效），无需联网。")
        return bundled
    if target.is_file() and _is_microsoft_signed(target):
        log(f"{info['label']} 官方安装包已缓存且数字签名有效：{target}")
        return target
    log(f"正在下载 {info['label']} 官方安装包：{info['url']}")
    _download_file(info["url"], target, log)
    if not _is_microsoft_signed(target):
        raise RuntimeError(f"{info['label']} 安装包未通过 Microsoft 数字签名校验，已停止执行")
    log(f"{info['label']} 安装包下载完成，Microsoft 数字签名校验通过。")
    return target


def _default_install_vodka_files(root: Path, log: Callable[[str], object]) -> None:
    import backend
    backend.install_runtimes(root, log=log)


def _default_run_installer(executable: Path, args: list[str]) -> int:
    import backend
    return backend.run_elevated(executable, args, wait=True, hidden=True)


def _manual_hint(item: dict) -> str:
    fix = item.get("fix") or ""
    key = item.get("key") or ""
    if fix == "lmb_files":
        return "LMB 关键文件缺失：请到“VODKA 更新”页用 LMB 全量包覆盖更新补齐，或重新一键部署 LMB；不要装 VODKA 运行库（不适用）。"
    if fix == "vodka_files":
        return "请联网后重试一键修复；或打开“总览与部署”重新解压/覆盖更新全量包补齐，再点“开始检查”。"
    if fix in REDIST:
        return f"自动下载或安装未完成：{item.get('repair_error') or '请检查网络与 UAC 授权'}；可联网重试，或手动安装官方包。"
    if key == "directx":
        return "系统 DirectX 文件缺失：请以管理员身份运行 sfc /scannow，或通过 Windows 更新/系统修复恢复 DirectX。"
    if key in ("main", "launcher"):
        return "VODKA 主程序或启动器缺失：请打开“总览与部署”重新解压全量包，或用“VODKA 更新”覆盖更新后再检查（修改器与存档不会被动）。"
    if key == "powershell":
        return "Windows PowerShell 缺失：请在“Windows 功能”中启用 Windows PowerShell，或修复系统组件。"
    return "该项需要手动处理，详见上方说明。"


def build_repair_report(before: dict, after: dict, fixed: list[dict], remaining: list[dict],
                        actions: list[str], notes: list[str], branch: str = "") -> str:
    root = after.get("root") or before.get("root") or ""
    required_remaining = [item for item in remaining if item.get("required")]
    optional_remaining = [item for item in remaining if not item.get("required")]
    lines = [
        "运行库一键修复报告",
        "=" * 36,
        f"时间：{time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"安装目录：{root}",
        f"识别的分支：{branch or after.get('branch') or before.get('branch') or 'VODKA'}",
        f"修复前：{before.get('summary', '')}",
        f"修复后：{after.get('summary', '')}",
        "",
        "已执行的操作：",
    ]
    lines.extend(f"- {action}" for action in actions) if actions else lines.append("- 无需修复（检查已全部通过）")
    lines.extend(["", f"已修复项目（{len(fixed)} 项）："])
    if fixed:
        for item in fixed:
            lines.append(f"- {item['name']}：{item['details']}")
    else:
        lines.append("- 无")
    if notes:
        lines.extend(["", "过程提示："])
        lines.extend(f"- {note}" for note in notes)
    lines.extend(["", f"仍需处理（必需 {len(required_remaining)} 项 / 可选 {len(optional_remaining)} 项）："])
    if remaining:
        for item in remaining:
            requirement = "必需" if item.get("required") else "可选"
            lines.append(f"- [{requirement}] {item['name']}：{item.get('details', '')}")
            lines.append(f"  处理建议：{_manual_hint(item)}")
            if item.get("path"):
                lines.append(f"  路径：{item['path']}")
    else:
        lines.append("- 无，全部通过。")
    lines.extend(["", "修复后完整检查明细：", after.get("text", "")])
    return "\n".join(lines)


def repair_runtimes(root: str | os.PathLike, include_optional: bool = False,
                    log: Callable[[str], object] | None = None,
                    progress: Callable[[int, str], object] | None = None,
                    download_dir: str | os.PathLike | None = None,
                    install_vodka_files: Callable[[Path, Callable[[str], object]], None] | None = None,
                    run_installer: Callable[[Path, list[str]], int] | None = None) -> dict:
    """一键修复运行库（官方与 Vodka Continued 等分支通用）。

    1. VODKA 目录内运行库文件缺失/校验不符 → 用内置离线运行库包重装，若当前清单仍不符则按官方脚本联网补齐；
    2. 系统 VC++ x64/x86、WebView2 缺失 → 下载官方安装包、校验 Microsoft 数字签名后静默提权安装；
    3. DirectX/PowerShell/主程序/启动器缺失 → 自动修复不适用，在报告中给出处理建议；
    4. 最后重新检查并生成修复报告。不会改动存档、配置或修改器。
    """

    def emit(text: str) -> None:
        if log:
            log(str(text))

    def report_progress(value: int, text: str = "") -> None:
        if progress:
            try:
                progress(int(value), str(text))
            except Exception:
                pass

    root_path = Path(root).expanduser().resolve()
    if not root_path.is_dir():
        raise RuntimeError(f"目录不存在：{root_path}")
    emit(f"开始一键修复运行库：{root_path}")
    report_progress(2, "检查当前运行库状态")
    before = check_runtimes(root_path, include_optional)
    branch = before.get("branch", "")
    emit(f"当前分支：{branch}；修复前：{before['summary']}")
    bad_items = [item for item in before["items"] if item["status"] in {"missing", "mismatch"}]
    actions: list[str] = []
    notes: list[str] = []
    if not bad_items:
        emit("检查已全部正常，无需修复。")
        report_progress(100, "无需修复")
        text = build_repair_report(before, before, [], [], [], [], branch)
        return {
            "status": "ok", "fixed": [], "remaining": [], "before": before, "after": before,
            "actions": [], "notes": [], "text": text, "passed": before["passed"],
        }

    if before.get("kind") == "lmb":
        notes.append("LMB 不适用 VODKA 内置离线运行库与 VC++/WebView2 自动安装；"
                     "关键文件缺失请用 LMB 全量包覆盖更新或重新部署补齐。")
        emit(notes[-1])
    # 第一步：VODKA 目录里的运行库文件
    vodka_bad = [item for item in bad_items if item.get("fix") == "vodka_files"]
    if vodka_bad:
        report_progress(8, "修复 VODKA 运行库文件")
        emit(f"发现 {len(vodka_bad)} 个 VODKA 运行库文件缺失或校验不符，使用内置离线运行库包修复（仍不符时按当前清单联网补齐）……")
        installer = install_vodka_files or _default_install_vodka_files
        try:
            installer(root_path, emit)
            actions.append("使用内置离线运行库包修复了 VODKA 目录运行库文件（并逐文件校验 SHA256）")
        except Exception as exc:
            message = str(exc).strip() or exc.__class__.__name__
            notes.append(f"VODKA 运行库文件修复未全部完成：{message}")
            emit(f"VODKA 运行库文件修复未全部完成：{message}")

    # 第二步：系统组件（VC++ x64/x86、WebView2）
    refresh = {item.get("key"): item for item in _system_items(root_path)}
    runner = run_installer or _default_run_installer
    for item in bad_items:
        fix = item.get("fix") or ""
        if fix not in REDIST:
            continue
        now = refresh.get(item.get("key"))
        if now and now["status"] == "ok":
            continue
        info = REDIST[fix]
        step = {"vc_x64": 66, "vc_x86": 76, "webview2": 84}.get(fix, 80)
        report_progress(step, f"安装 {info['label']}")
        emit(f"{item['name']} 缺失：准备安装 {info['label']}（会弹出管理员授权 UAC，请点“是”）……")
        try:
            executable = _ensure_redistributable(fix, download_dir, emit)
            emit(f"正在静默安装 {info['label']}（约需 1–2 分钟，请稍候）……")
            code = runner(executable, list(info["args"]))
            if hasattr(code, "returncode"):
                code = code.returncode
            code = int(code)
            emit(f"{info['label']} 安装程序退出码：{code}")
            if code not in _INSTALL_OK_CODES:
                raise RuntimeError(f"安装程序返回退出码 {code}")
            actions.append(f"下载并静默安装 {info['label']}（退出码 {code}）")
        except Exception as exc:
            message = str(exc).strip() or exc.__class__.__name__
            item["repair_error"] = message
            notes.append(f"{info['label']} 自动安装未完成：{message}")
            emit(f"{info['label']} 自动安装未完成：{message}")

    # 第三步：重新检查
    report_progress(92, "重新检查修复结果")
    after = check_runtimes(root_path, include_optional)
    bad_keys = {(item.get("key") or item["name"]) for item in bad_items}
    fixed = [item for item in after["items"] if item["status"] == "ok" and (item.get("key") or item["name"]) in bad_keys]
    remaining = [item for item in after["items"] if item["status"] in {"missing", "mismatch"}]
    error_by_key = {item.get("key"): item.get("repair_error") for item in bad_items if item.get("repair_error")}
    for item in remaining:
        key = item.get("key") or ""
        if error_by_key.get(key):
            item["repair_error"] = error_by_key[key]
    if after["passed"] and not remaining:
        emit(f"一键修复完成：共修复 {len(fixed)} 项，运行库检查全部通过。")
    elif after["passed"]:
        emit(f"一键修复完成：已修复 {len(fixed)} 项，必需项全部通过，仍有 {len(remaining)} 个可选组件待处理。")
    elif fixed:
        emit(f"一键修复完成：已修复 {len(fixed)} 项，仍有 {len(remaining)} 项需处理（见修复报告）。")
    else:
        emit(f"一键修复未能改动任何项目：仍有 {len(remaining)} 项需处理（见修复报告）。")
    report_progress(100, "修复完成" if after["passed"] else "修复完成，仍有待处理项")
    text = build_repair_report(before, after, fixed, remaining, actions, notes, branch)
    return {
        "status": "repaired" if after["passed"] else ("partial" if fixed else "unresolved"),
        "fixed": fixed, "remaining": remaining, "before": before, "after": after,
        "actions": actions, "notes": notes, "text": text, "passed": after["passed"],
    }
