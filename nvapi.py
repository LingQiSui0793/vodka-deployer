"""NVIDIA App 驱动信息与 NVAPI shader cache 设置。"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import csv
import json
import os
from pathlib import Path
import subprocess
import time
from typing import Any
import webbrowser

import requests

MCP_URL = "http://127.0.0.1:13508/mcp"
DRIVER_DOWNLOAD_URL = "https://www.nvidia.cn/Download/index.aspx?lang=cn"
# NVIDIA App 前端路由里的“驱动程序”页是 /nvapp/drivers（/drivers 在冷启动时会卡在黑屏加载画面）
NVIDIA_APP_DRIVER_ROUTE = "/nvapp/drivers"
NVIDIA_APP_MAIN_WINDOW_TITLE = "NVIDIA"
NVIDIA_APP_WINDOW_TIMEOUT = 25.0
NVIDIA_APP_ROUTE_DELAY = 3.0
SHADER_CACHE_ENABLE = 0x00198FFF
SHADER_CACHE_SIZE = 0x00AC8497
SHADER_CACHE_UNLIMITED = 0xFFFFFFFF


class NVDRS_SETTING_BINARY(ctypes.Structure):
    _pack_ = 4
    _fields_ = [("len", wintypes.DWORD), ("data", ctypes.c_ubyte * 4096)]


class NVDRS_SETTING_UNION(ctypes.Union):
    _pack_ = 4
    _fields_ = [
        ("dword", wintypes.DWORD),
        ("binary", NVDRS_SETTING_BINARY),
        ("wstring", wintypes.WCHAR * 2048),
        ("qword", ctypes.c_uint64),
    ]


class NVDRS_SETTING_V1(ctypes.Structure):
    _pack_ = 4
    _fields_ = [
        ("version", wintypes.DWORD),
        ("settingName", wintypes.WCHAR * 2048),
        ("settingId", wintypes.DWORD),
        ("settingType", wintypes.DWORD),
        ("location", wintypes.DWORD),
        ("isCurrentPredefined", wintypes.DWORD),
        ("isPredefinedValid", wintypes.DWORD),
        ("predefined", NVDRS_SETTING_UNION),
        ("current", NVDRS_SETTING_UNION),
    ]


NVDRS_SETTING_V1_VERSION = ctypes.sizeof(NVDRS_SETTING_V1) | (1 << 16)

_INTERFACES = {
    "initialize": 0x0150E828,
    "unload": 0xD22BDD7E,
    "get_error": 0x6C2D048C,
    "create_session": 0x0694D52E,
    "destroy_session": 0xDAD9CFF8,
    "load_settings": 0x375DBD6B,
    "save_settings": 0xFCBC7E14,
    "set_setting": 0x577DD202,
    "get_setting": 0x73BF8338,
    "get_base_profile": 0xDA8466A0,
}


class _Nvapi:
    def __init__(self) -> None:
        if os.name != "nt":
            raise RuntimeError("NVAPI 仅支持 Windows NVIDIA 驱动环境。")
        try:
            self.dll = ctypes.WinDLL("nvapi64.dll")
        except OSError as exc:
            raise RuntimeError("无法加载 nvapi64.dll；请确认已安装 NVIDIA 64 位驱动。") from exc
        self.query = self.dll.nvapi_QueryInterface
        self.query.argtypes = [wintypes.DWORD]
        self.query.restype = ctypes.c_void_p
        self.functions = {}
        for name, identifier in _INTERFACES.items():
            address = self.query(identifier)
            if not address:
                raise RuntimeError(f"NVIDIA 驱动不支持所需 NVAPI 接口：{name}")
            self.functions[name] = address

    def call(self, name: str, argtypes: list, *args) -> int:
        prototype = ctypes.CFUNCTYPE(ctypes.c_int, *argtypes)
        function = prototype(self.functions[name])
        return int(function(*args))

    def error(self, status: int) -> str:
        buffer = ctypes.create_string_buffer(64)
        try:
            if self.call("get_error", [ctypes.c_int, ctypes.c_char_p], status, buffer) == 0:
                return buffer.value.decode("utf-8", errors="replace")
        except Exception:
            pass
        return f"NVAPI 状态码 {status}"

    def check(self, status: int, action: str) -> None:
        if status != 0:
            raise RuntimeError(f"{action}失败：{self.error(status)}")


def _new_setting(setting_id: int = 0) -> NVDRS_SETTING_V1:
    setting = NVDRS_SETTING_V1()
    setting.version = NVDRS_SETTING_V1_VERSION
    setting.settingId = setting_id
    return setting


def _read_settings(api: _Nvapi) -> dict:
    session = ctypes.c_void_p()
    api.check(api.call("initialize", []), "初始化 NVAPI")
    try:
        api.check(api.call("create_session", [ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(session)),
                  "创建 NVIDIA DRS 会话")
        try:
            api.check(api.call("load_settings", [ctypes.c_void_p], session), "加载 NVIDIA 配置")
            profile = ctypes.c_void_p()
            api.check(api.call("get_base_profile", [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
                               session, ctypes.byref(profile)), "获取 NVIDIA Base Profile")
            values = {}
            for key, setting_id in (("enabled", SHADER_CACHE_ENABLE), ("size", SHADER_CACHE_SIZE)):
                setting = _new_setting(setting_id)
                api.check(api.call("get_setting", [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
                                                   ctypes.POINTER(NVDRS_SETTING_V1)],
                                   session, profile, setting_id, ctypes.byref(setting)),
                          f"读取 Shader Cache {key}")
                values[key] = int(setting.current.dword)
                values[f"{key}_location"] = int(setting.location)
            values["unlimited"] = values["size"] == SHADER_CACHE_UNLIMITED
            return values
        finally:
            if session.value:
                api.call("destroy_session", [ctypes.c_void_p], session)
    finally:
        api.call("unload", [])


def get_shader_cache() -> dict:
    """读取 Base Profile 的 Shader Cache 开关、容量及其配置来源。"""
    return _read_settings(_Nvapi())


def set_shader_cache_unlimited() -> dict:
    """仅修改 Base Profile 的 Shader Cache 开关和容量，保存后重新读取验证。"""
    before = get_shader_cache()
    api = _Nvapi()
    session = ctypes.c_void_p()
    api.check(api.call("initialize", []), "初始化 NVAPI")
    try:
        api.check(api.call("create_session", [ctypes.POINTER(ctypes.c_void_p)], ctypes.byref(session)),
                  "创建 NVIDIA DRS 会话")
        try:
            api.check(api.call("load_settings", [ctypes.c_void_p], session), "加载 NVIDIA 配置")
            profile = ctypes.c_void_p()
            api.check(api.call("get_base_profile", [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
                               session, ctypes.byref(profile)), "获取 NVIDIA Base Profile")
            for setting_id, value in ((SHADER_CACHE_ENABLE, 1), (SHADER_CACHE_SIZE, SHADER_CACHE_UNLIMITED)):
                setting = _new_setting(setting_id)
                api.check(api.call("get_setting", [ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD,
                                                   ctypes.POINTER(NVDRS_SETTING_V1)],
                                   session, profile, setting_id, ctypes.byref(setting)), "读取待修改的 Shader Cache 设置")
                setting.current.dword = value
                api.check(api.call("set_setting", [ctypes.c_void_p, ctypes.c_void_p,
                                                   ctypes.POINTER(NVDRS_SETTING_V1)],
                                   session, profile, ctypes.byref(setting)), "设置 Shader Cache")
            api.check(api.call("save_settings", [ctypes.c_void_p], session), "保存 NVIDIA 配置")
        finally:
            if session.value:
                api.call("destroy_session", [ctypes.c_void_p], session)
    finally:
        api.call("unload", [])
    after = get_shader_cache()
    if after["enabled"] != 1 or not after["unlimited"]:
        raise RuntimeError("Shader Cache 设置已保存，但重新读取验证未通过；请检查 NVIDIA 驱动配置。")
    return {"before": before, "after": after}


def _mcp_json(response: requests.Response) -> dict:
    content_type = response.headers.get("Content-Type", "").lower()
    if "text/event-stream" not in content_type:
        return response.json()
    data_lines: list[str] = []
    messages = []
    for line in response.text.splitlines() + [""]:
        if line.startswith("data:"):
            data_lines.append(line[5:].strip())
        elif not line and data_lines:
            payload = "\n".join(data_lines)
            data_lines = []
            if payload and payload != "[DONE]":
                messages.append(json.loads(payload))
    if not messages:
        raise ValueError("SSE 响应没有 JSON 数据")
    return messages[-1]


def _mcp_driver_status() -> dict:
    session = requests.Session()
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
    }
    initialize = {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "VodkaDeployer", "version": "1.0"},
        },
    }
    response = session.post(MCP_URL, headers=headers, json=initialize, timeout=5)
    response.raise_for_status()
    session_id = response.headers.get("Mcp-Session-Id")
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    initialized = _mcp_json(response)
    if initialized.get("error"):
        raise RuntimeError(str(initialized["error"]))
    response = session.post(MCP_URL, headers=headers,
                            json={"jsonrpc": "2.0", "method": "notifications/initialized"}, timeout=5)
    response.raise_for_status()
    response = session.post(
        MCP_URL, headers=headers,
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/call",
              "params": {"name": "nvapp_client_get_driver_status", "arguments": {}}},
        timeout=8,
    )
    response.raise_for_status()
    payload = _mcp_json(response)
    if payload.get("error"):
        raise RuntimeError(str(payload["error"]))
    result = payload.get("result") or {}
    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        return structured
    # 兼容仅返回 text content 的 MCP 实现。
    for item in result.get("content") or []:
        if item.get("type") == "text":
            value = json.loads(item.get("text") or "{}")
            if isinstance(value, dict):
                return value
    raise RuntimeError("NVIDIA App MCP 未返回 structuredContent。")


def get_driver_status() -> dict:
    """优先读取 NVIDIA App 本地 MCP，失败时仅回退到本机 nvidia-smi。"""
    mcp_error = ""
    try:
        status = _mcp_driver_status()
        status["source"] = "NVIDIA App"
        return status
    except Exception as exc:
        mcp_error = str(exc)
    executable = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "nvidia-smi.exe"
    if not executable.is_file():
        raise RuntimeError(f"无法查询 NVIDIA 驱动：NVIDIA App 本地接口不可用，且找不到 nvidia-smi.exe。{mcp_error}")
    try:
        completed = subprocess.run(
            [str(executable), "--query-gpu=name,driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=10, shell=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if completed.returncode:
            raise RuntimeError((completed.stderr or completed.stdout).strip())
        rows = [row for row in csv.reader(completed.stdout.splitlines()) if len(row) >= 2]
        if not rows:
            raise RuntimeError("nvidia-smi 未返回 GPU 信息")
        names = []
        for name, _version in rows:
            if name.strip() not in names:
                names.append(name.strip())
        return {
            "source": "nvidia-smi",
            "installedDriver": {"version": rows[0][1].strip()},
            "gpu": "；".join(names),
            "recommendedDrivers": [],
            "status_note": "仅读取到本机版本，未能查询官方推荐版本",
        }
    except Exception as exc:
        raise RuntimeError(f"无法读取 NVIDIA 驱动状态：{exc}") from exc


def _strip_icon_index(value: str) -> Path | None:
    """把注册表 DisplayIcon 的 '"C:\\...\\NVIDIA App.exe",0' 解析成可执行文件路径。"""
    text = str(value or "").strip()
    if not text:
        return None
    if text.startswith('"'):
        end = text.find('"', 1)
        text = text[1:end] if end > 0 else text.strip('"')
    else:
        head, _, tail = text.rpartition(",")
        if head and tail.strip().lstrip("-").isdigit():
            text = head.strip()
    path = Path(os.path.expandvars(text))
    return path if path.is_file() else None


def _registry_nvidia_app_paths() -> list[Path]:
    """从注册表（App Paths 与卸载信息）查 NVIDIA App 实际安装位置，兼容装在非默认目录的电脑。"""
    paths: list[Path] = []
    try:
        import winreg
    except ImportError:
        return paths
    app_path_keys = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\NVIDIA App.exe",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\App Paths\NVIDIA App.exe",
    ]
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for key_name in app_path_keys:
            try:
                with winreg.OpenKey(hive, key_name) as handle:
                    value, _ = winreg.QueryValueEx(handle, "")
                    found = _strip_icon_index(str(value))
                    if found:
                        paths.append(found)
            except OSError:
                continue
    uninstall_keys = [
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
        r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall",
    ]
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for root_name in uninstall_keys:
            try:
                with winreg.OpenKey(hive, root_name) as root:
                    count = winreg.QueryInfoKey(root)[0]
                    children = [winreg.EnumKey(root, index) for index in range(count)]
            except OSError:
                continue
            for child in children:
                try:
                    with winreg.OpenKey(hive, root_name + "\\" + child) as handle:
                        try:
                            display_name = str(winreg.QueryValueEx(handle, "DisplayName")[0] or "")
                        except OSError:
                            continue
                        lowered = display_name.lower()
                        if not lowered.startswith("nvidia app") or "driver settings" in lowered:
                            continue
                        try:
                            icon = str(winreg.QueryValueEx(handle, "DisplayIcon")[0] or "")
                        except OSError:
                            icon = ""
                        found = _strip_icon_index(icon)
                        if found:
                            paths.append(found)
                        try:
                            location = str(winreg.QueryValueEx(handle, "InstallLocation")[0] or "")
                        except OSError:
                            location = ""
                        if location:
                            base = Path(os.path.expandvars(location.strip('"')))
                            paths.extend([base / "CEF" / "NVIDIA App.exe", base / "NVIDIA App.exe"])
                except OSError:
                    continue
    # 卸载项的 DisplayIcon 常指向 NVI2.dll 等图标文件，只保留真正的 NVIDIA App.exe
    return [path for path in paths if path.name.lower() == "nvidia app.exe"]


def find_nvidia_app() -> Path | None:
    """在常见目录、注册表和其它固定盘里查找 NVIDIA App.exe。"""
    candidates: list[Path] = list(_registry_nvidia_app_paths())
    for variable in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA", "ProgramData"):
        root = os.environ.get(variable)
        if not root:
            continue
        base = Path(root) / "NVIDIA Corporation" / "NVIDIA App"
        candidates.extend([base / "CEF" / "NVIDIA App.exe", base / "NVIDIA App.exe"])
    for letter in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        for folder in ("Program Files", "Program Files (x86)"):
            base = Path(f"{letter}:/{folder}/NVIDIA Corporation/NVIDIA App")
            candidates.extend([base / "CEF" / "NVIDIA App.exe", base / "NVIDIA App.exe"])
    seen: set[str] = set()
    for path in candidates:
        if path.name.lower() != "nvidia app.exe":
            continue
        key = str(path).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            if path.is_file():
                return path
        except OSError:
            continue
    return None


def find_geforce_experience() -> Path | None:
    candidates: list[Path] = []
    for variable in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        root = os.environ.get(variable)
        if root:
            base = Path(root) / "NVIDIA Corporation" / "NVIDIA GeForce Experience"
            candidates.append(base / "NVIDIA GeForce Experience.exe")
    for path in candidates:
        try:
            if path.is_file():
                return path
        except OSError:
            continue
    return None


def _launch_detached(executable: Path, args: tuple[str, ...] = ()) -> bool:
    """脱离当前进程启动 GUI 程序；失败时改用 Shell 关联启动。"""
    try:
        subprocess.Popen(
            [str(executable), *args], cwd=str(executable.parent), shell=False, close_fds=True,
        )
        return True
    except OSError:
        pass
    try:
        os.startfile(str(executable))  # type: ignore[attr-defined]
        return True
    except Exception:
        return False


def _find_visible_nvidia_main_window() -> bool:
    """NVIDIA App 主窗口是否已经出现（标题为 NVIDIA；启动加载画面标题是 Nvidia Application）。"""
    try:
        user32 = ctypes.windll.user32
    except AttributeError:
        return False
    found = False

    def callback(hwnd, _lparam):
        nonlocal found
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0:
                return True
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            if buffer.value.strip() == NVIDIA_APP_MAIN_WINDOW_TITLE:
                found = True
                return False
        except Exception:
            return True
        return True

    enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(callback)
    try:
        user32.EnumWindows(enum_proc, 0)
    except Exception:
        return False
    return found


def _start_nvidia_app_plain(executable: Path) -> tuple[bool, subprocess.Popen | None]:
    """不带参数启动 NVIDIA App（带 --url-route 冷启动会卡在深色启动画面）。"""
    try:
        process = subprocess.Popen(
            [str(executable)], cwd=str(executable.parent), shell=False, close_fds=True,
        )
        return True, process
    except OSError:
        pass
    try:
        os.startfile(str(executable))  # type: ignore[attr-defined]
        return True, None
    except Exception:
        return False, None


def _wait_for_nvidia_window(process: subprocess.Popen | None, timeout: float) -> bool:
    """等 NVIDIA App 主窗口出现；进程提前退出时再检查一次窗口。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _find_visible_nvidia_main_window():
            return True
        if process is not None and process.poll() is not None:
            return _find_visible_nvidia_main_window()
        time.sleep(0.35)
    return _find_visible_nvidia_main_window()


def open_nvidia_driver_page() -> dict[str, str]:
    """直接打开 NVIDIA App 的“驱动程序”页面。

    两步法：
    1. 先不带参数启动 NVIDIA App（带 --url-route 冷启动会卡在黑屏加载画面）；
    2. 等主窗口出现后，再执行 `--url-route=/nvapp/drivers`，把路由事件发给已运行的窗口，
       前端就会切到“驱动程序”页（已验证勿用旧值 /drivers：冷启动会报 nvfile ERR_NAME_NOT_RESOLVED）。
    如果 NVIDIA App 已在运行，直接发送路由事件即可。仍不检查驱动更新、不弹确认框。
    找不到或启动失败时依次回退 GeForce Experience、默认浏览器官方驱动下载页。
    """
    errors: list[str] = []
    app = find_nvidia_app()
    if app is not None:
        window_ready = _find_visible_nvidia_main_window()
        if not window_ready:
            started, process = _start_nvidia_app_plain(app)
            if started:
                window_ready = _wait_for_nvidia_window(process, NVIDIA_APP_WINDOW_TIMEOUT)
                if window_ready:
                    time.sleep(NVIDIA_APP_ROUTE_DELAY)
                else:
                    errors.append("NVIDIA App 启动后未出现主窗口（可能卡在启动画面）")
            else:
                errors.append(f"NVIDIA App 启动失败：{app}")
        if window_ready:
            route_arg = f"--url-route={NVIDIA_APP_DRIVER_ROUTE}"
            if _launch_detached(app, (route_arg,)):
                return {"kind": "nvidia_app", "target": str(app), "url": ""}
            errors.append("NVIDIA App 驱动页跳转失败")
    else:
        errors.append("未找到 NVIDIA App")
    experience = find_geforce_experience()
    if experience is not None:
        if _launch_detached(experience):
            return {"kind": "geforce_experience", "target": str(experience), "url": ""}
        errors.append(f"GeForce Experience 启动失败：{experience}")
    try:
        if webbrowser.open(DRIVER_DOWNLOAD_URL):
            return {"kind": "browser", "target": DRIVER_DOWNLOAD_URL, "url": DRIVER_DOWNLOAD_URL}
    except Exception as exc:
        errors.append(f"打开浏览器失败：{exc}")
    try:
        os.startfile(DRIVER_DOWNLOAD_URL)  # type: ignore[attr-defined]
        return {"kind": "browser", "target": DRIVER_DOWNLOAD_URL, "url": DRIVER_DOWNLOAD_URL}
    except Exception as exc:
        errors.append(f"Shell 打开网页失败：{exc}")
    raise RuntimeError(
        "打不开 NVIDIA 驱动页面：" + "；".join(errors) +
        f"。请手动在浏览器打开 {DRIVER_DOWNLOAD_URL} 下载驱动。"
    )


def open_nvidia_drivers() -> dict[str, str]:
    """兼容旧接口：直接打开 NVIDIA App 驱动页（含多级回退）。"""
    return open_nvidia_driver_page()


def driver_update_available(status: dict[str, Any]) -> list[dict]:
    """返回官方推荐驱动中明确标记可更新的项目。"""
    recommended = status.get("recommendedDrivers") or []
    if isinstance(recommended, dict):
        recommended = [recommended]
    return [item for item in recommended if isinstance(item, dict) and item.get("isUpdateAvailable") is True]
