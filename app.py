import os
import sys
import json
import time
import hashlib
import traceback
import threading
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal, QSettings, QSize, QTimer, QUrl, QLocale
from PySide6.QtGui import QIcon, QPixmap, QFont, QColor, QPainter, QDesktopServices, QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGridLayout, QStackedWidget, QLineEdit,
    QFileDialog, QMessageBox, QPlainTextEdit, QProgressBar, QSizePolicy,
    QScrollArea, QDialog, QComboBox, QSpinBox, QCheckBox, QTreeWidget,
    QTreeWidgetItem, QHeaderView, QAbstractItemView, QButtonGroup,
    QToolButton, QSpacerItem
)

import backend
import custom_mod
import i18n
import modifier_updates
import self_update
import kerosene
import menyoo
import nvapi
import official
import runtime_check
import vodka_layout

APP_NAME = "VODKA 一键部署助手"
APP_VERSION = "1.8.3"
ORG_NAME = "VodkaDeployer"

SOFTWARE_UPDATES = [
    ("1.8.3", "2026-12-27", [
        "虚拟内存页数字输入框改用自制控件，彻底修复数字显示乱码。",
    ]),
    ("1.8.2", "2026-12-27", [
        "修复 GitHub 接口限流（HTTP 403）时检查更新失败：软件云端更新与 Menyoo/Kerosene 更新检查自动改走备用通道。",
        "修复虚拟内存页数字输入框数字显示乱码（可变字体字重渲染问题）。",
        "软件更新报告完整内容直接显示在使用说明页界面内，不再需要生成文件查看。",
    ]),
    ("1.8.1", "2026-12-27", [
        "Mod 部署工具补强：scripts/update/plugins/reshade-shaders 结构按原结构落位，散装 .asi 放 mods 根目录。",
        "Menyoo/Kerosene 的 7Z/RAR 包也能自动识别并专用部署；新增 .oiv（OpenIV 包）基础解析。",
        "新增云端更新：从 GitHub 仓库 LingQiSui0793/vodka-deployer 检查并自动更新本软件（SHA256 校验后替换重启）。",
        "新增功能申请入口：填写想要的功能后直接发送到作者邮箱（也可改用 GitHub Issues 提交）。",
    ]),
    ("1.8.0", "2026-12-27", [
        "新增 English 界面语言：右上角可切换中文 / English，日志、状态、弹窗与报告提示同步翻译，选择会自动保存；非中文系统首次启动默认 English。",
        "修改器部署页标注原作者与 GitHub 原仓库（Menyoo DX12 原作者 joeplenty，github.com/joeplenty/menyoo-dx12；Kerosene 原作者 ACDevkit，github.com/ACDevkit/Kerosene），新增“检查 GitHub 更新”和“从 GitHub 获取最新版并部署”：从原仓库 Releases 获取最新更新包，按原仓库 SHA256SUMS 校验后部署到 VODKA 目录，旧文件先备份；更新完成后弹出窗口显示本次更新内容（原仓库发布说明）。",
        "新增 Mod 压缩包部署工具：把别人给的 Mod 压缩包（ZIP / 7Z / RAR / OIV，可多个）拖到软件任意位置即可自动部署，自动识别 Menyoo / Kerosene / 通用 Mod 并放到正确位置；与已部署修改器重复的包自动跳过，不重复部署。Mod 文档原作者：重生游戏（抖音），文档地址在修改器页标注并可一键打开。",
    ]),
    ("1.7.0", "2026-12-26", [
        "“运行库检查”页升级为“运行库检查与修复”：新增“一键修复”按钮——VODKA 目录内运行库文件缺失/校验不符时用内置离线运行库包重装并逐个校验 SHA256（清单仍不符时联网按官方清单补齐）；VC++ 2015-2022 x64/x86、WebView2 缺失时下载微软官方安装包、核验数字签名后静默安装（弹 UAC）；DirectX/主程序/启动器/PowerShell 缺失在报告中给出处理建议；修复后自动复检并生成修复报告（%LOCALAPPDATA%\\VodkaDeployer\\logs\\运行库一键修复-<时间>.txt）。",
        "“运行库检查”页新增“自动查找 VODKA 目录”，启动后自动检索，流程与“一键部署”寻找文件夹完全一致：扫描所有磁盘最新全量包 → 最新包所在文件夹里已解压的 VODKA 目录 → 启动器配置/桌面与开始菜单快捷方式/非系统盘 3 层；不再需要手动填目录。",
        "修改器部署（Menyoo DX12 / Kerosene / 自带修改器压缩包）全面兼容 Vodka Continued 等第三方分支，不再局限于官方 VODKA：自动识别并显示分支（如“Vodka Continued（vodka-continued.exe + vodka-continued-launcher.exe）”），目录定位、运行中拦截、主程序保护、备份、SHA256 校验、部署报告与界面提示都按分支处理；分支版提示在对应启动器的 Mods 页启用 MenyooDX12、Kerosene 由根目录 xinput1_4.dll 加载不受 Mods 开关控制。",
        "运行库检查识别并显示分支名称（[Vodka Continued] 检查通过/未通过），主程序与启动器按当前分支成对文件核验；缺失/校验不符条目给出可修复标记。",
    ]),
    ("1.6.0", "2026-12-26", [
        "支持第三方 VODKA 分支全量包与更新（如 vodka-continued 1.1.0-beta.2）：同一层有 <分支名>.exe + <分支名>-launcher.exe 即成对认可，不再只认 vodka.exe + vodka-launcher.exe。",
        "拖入/选择分支包预检、解压到独立文件夹、一键部署四步、VODKA 更新工具备份覆盖、桌面快捷方式与打开启动器、运行库检查、修改器部署（Menyoo / Kerosene / 自定义压缩包）全部识别分支，并存时优先用分支启动器（如 vodka-continued-launcher.exe）。",
        "版本号保留预发布后缀（如 1.1.0-beta.2）；运行中拦截覆盖 vodka-continued.exe 等分支进程，同时不会误判本部署助手。",
    ]),
    ("1.5.11", "2026-12-26", [
        "一键部署页和“VODKA 更新工具”页各新增“使用教程”按钮：点一下用本机默认播放器直接播放内置教程视频（一键部署教程、更新工具保姆级图解），离线可用，不依赖网络或本地固定路径。",
        "教程视频随完整便携包附带（_internal/assets/tutorials）；一键部署教程压缩为 1080p/30fps 控制体积，更新工具教程保留原片；找不到视频或默认播放器打不开时会弹窗说明。",
    ]),
    ("1.5.10", "2026-12-26", [
        "修复第 3 步打开 NVIDIA App 后停在黑屏启动画面（窗口标题 Nvidia Application）：改为两步法——先不带参数启动 NVIDIA App，等主窗口出现后再发送 --url-route=/nvapp/drivers，NVIDIA App 会直接切到“驱动程序”页面。",
        "修正驱动页路由：原 --url-route=/drivers 冷启动会被当成文件路径，出现 nvfile ERR_NAME_NOT_RESOLVED 并卡黑屏；/nvapp/drivers 才是 NVIDIA App 的驱动页路由。NVIDIA App 已在运行时直接发送跳转并前置显示。",
        "仍不检查驱动更新、不弹确认框；找不到或启动失败时依次回退 GeForce Experience、默认浏览器 NVIDIA 官方驱动下载页。",
    ]),
    ("1.5.9", "2026-12-25", [
        "第 3 步仍不检查驱动更新、不弹确认框；着色器缓存设为无限制后，改为直接打开 NVIDIA App 的驱动页面（--url-route=/drivers）。",
        "仍保留多路径查找 NVIDIA App；本机没装或启动失败时依次回退 GeForce Experience、默认浏览器 NVIDIA 官方驱动下载页。",
    ]),
    ("1.5.8", "2026-12-25", [
        "第 3 步改为：着色器缓存设为无限制后，直接用默认浏览器打开 NVIDIA 官方驱动下载页；不再检查驱动更新，也不再弹出“需要更新驱动”确认框。",
        "不再启动 NVIDIA App（部分电脑上它自身会报 Failed to load URL https://nvfile/... ERR_NAME_NOT_RESOLVED (-105)）；驱动需要更新时直接在打开的官方页面下载安装。",
    ]),
    ("1.5.7", "2026-12-25", [
        "“安装目标目录”与“全量包文件夹”改为始终为同一个目录：改任意一个另一个立即同步，扫描/选择全量包后两者一起切到最新全量包所在文件夹。",
        "安装目标不再自动切到检测到的其它 VODKA 目录；解压/部署直接落在全量包所在文件夹（本体文件夹）。",
        "运行新版时自动刷新本软件快捷方式，并修复桌面已有的“VODKA 启动器.lnk”空白文档图标/失效目标（仅当桌面已有该快捷方式且能找到 VODKA 目录时重写，并通知资源管理器刷新图标）。",
    ]),
    ("1.5.6", "2026-12-25", [
        "修复在别人电脑上 NVIDIA 打不开：不再写死 C 盘默认路径，改为自动在注册表、常见目录、所有固定盘查找 NVIDIA App；启动失败还会尝试 GeForce Experience。",
        "如果对方电脑没装 NVIDIA App / GeForce Experience，自动改用默认浏览器打开 NVIDIA 官方驱动下载页，不再报错卡住。",
        "在 NVIDIA App 官方接口不可用（旧版 App、接口被关闭或查询失败）的电脑上，不再静默跳过驱动检查，而是打开驱动页并提示手动查看更新。",
    ]),
    ("1.5.5", "2026-12-25", [
        "修复“VODKA 更新工具”：拖入整合包后点“备份并覆盖更新”没反应——更新中途失败（如压缩包不是官方全量包、VODKA 未退出、RAR 缺 7z、目录冲突）现在会弹窗写明具体原因，不再静默恢复按钮、只写日志。",
        "拖入或选择压缩包时立即预检：没有同一层 vodka.exe + vodka-launcher.exe 的全量包会被当场拒绝并提示，不会误选中。",
        "点更新前先检测 VODKA / 启动器是否在运行，未退出直接弹窗提醒；更新进行中在按钮右侧显示进度条。",
        "运行库检查失败同样弹窗提示原因，不再静默。",
        "修复桌面快捷方式图标变成空白文档：写入快捷方式时把“图标路径,0”整串当路径传给系统，导致“VODKA 一键部署助手.lnk”和更新后生成的“VODKA 启动器.lnk”显示文档图标；现在正确显示紫色 V（部署助手）与橙色 V（启动器）图标。",
    ]),
    ("1.5.4", "2026-12-25", [
        "新增“软件更新报告”卡片（使用说明页最上方）：显示本软件最近的更新内容，可一键生成并打开报告文件。",
        "每次运行新版 EXE 自动在桌面生成/覆盖固定同名快捷方式“VODKA 一键部署助手.lnk”，指向当前运行的新版程序，并清理桌面旧版本号的部署助手快捷方式。",
        "保留 1.5.3 起的自动桌面快捷方式、1.5.2 起 NVIDIA App 仅在有新版驱动时打开、1.5.1 虚拟内存数字显示修复。",
    ]),
    ("1.5.3", "2026-12-25", [
        "运行后自动在桌面生成“VODKA 一键部署助手.lnk”快捷方式（指向当前程序，带版本号描述）。",
    ]),
    ("1.5.2", "2026-12-25", [
        "NVIDIA 优化步骤只在检测到新版驱动时才打开 NVIDIA App，并说明黑底 NVIDIA 图标窗口是它自己的启动加载画面。",
    ]),
    ("1.5.1", "2026-12-25", [
        "修复虚拟内存页“初始大小 / 最大值”数字显示成乱码，改为加粗大字号并去掉内部内边距。",
    ]),
    ("1.5.0", "2026-12-24", [
        "改为目录版（onedir），启动约 0.6 秒；修改器页新增“自带修改器压缩包”，四步流程可单独执行，更新页支持官网版本列表下载。",
    ]),
]


def software_update_report_text():
    lines = [
        f"{APP_NAME} 软件更新报告",
        f"当前版本：v{APP_VERSION}",
        "作者 / 抖音：凌霜镜",
        "",
        "一、本版本更新内容",
    ]
    current = SOFTWARE_UPDATES[0]
    for item in current[2]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("二、历史版本摘要")
    for version, date, items in SOFTWARE_UPDATES[1:]:
        lines.append(f"v{version}（{date}）")
        for item in items:
            lines.append(f"  - {item}")
    lines.append("")
    lines.append("三、报告保存位置")
    lines.append(f"  {app_data_dir() / 'reports'}")
    return "\n".join(lines) + "\n"


def write_software_update_report():
    folder = app_data_dir() / "reports"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"软件更新报告-v{APP_VERSION}.txt"
    path.write_text(software_update_report_text(), encoding="utf-8-sig")
    return path


def shortcut_check(output_path):
    """打包后自检：验证冻结版能自动创建桌面快捷方式，结果写入 JSON。"""
    data = {"version": APP_VERSION, "frozen": bool(getattr(sys, "frozen", False))}
    try:
        data["shortcut"] = backend.create_app_shortcut(sys.executable, APP_VERSION)
        data["ok"] = True
    except Exception:
        data["ok"] = False
        data["error"] = traceback.format_exc()
    Path(output_path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if data["ok"] else 1


def repair_desktop_shortcuts():
    """刷新本软件桌面快捷方式，并修复桌面已有但图标为空白文档/目标失效的“VODKA 启动器.lnk”。"""
    outcome = {"app_shortcut": "", "launcher": {"ok": False, "reason": ""}, "errors": []}
    try:
        outcome["app_shortcut"] = backend.create_app_shortcut(sys.executable, APP_VERSION)
    except Exception:
        outcome["errors"].append(traceback.format_exc())
    try:
        outcome["launcher"] = backend.repair_launcher_shortcut()
    except Exception:
        outcome["errors"].append(traceback.format_exc())
    return outcome


def repair_shortcuts_check(output_path):
    """打包后自检：验证冻结版能刷新/修复桌面快捷方式（结果写入 JSON）。"""
    outcome = repair_desktop_shortcuts()
    data = {"version": APP_VERSION, "frozen": bool(getattr(sys, "frozen", False)), **outcome}
    data["ok"] = not outcome["errors"]
    Path(output_path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if data["ok"] else 1
DOUYIN_URL = "https://www.douyin.com/user/self?from_tab_name=main"
# Mod 文档（资源汇总表）原作者与地址，标注在修改器页的 Mod 部署工具里
MOD_DOC_AUTHOR = "重生游戏"
MOD_DOC_URL = "https://www.kdocs.cn/l/caDJjXJjKZMO"

# 内置教程视频（随便携包离线附带，点“使用教程”用本机默认播放器打开）
TUTORIAL_VIDEOS = {
    "deploy": ("deploy-tutorial.mp4", "VODKA 一键部署教程", "用本机默认播放器打开《VODKA 一键部署教程》视频"),
    "update": ("update-tutorial.mp4", "VODKA 更新工具教程", "用本机默认播放器打开《VODKA 更新工具保姆级图解》教程视频"),
}


def tutorial_video_path(kind):
    """返回内置教程视频路径：冻结版取 _internal/assets/tutorials，源码运行取项目 assets/tutorials。"""
    filename = TUTORIAL_VIDEOS[kind][0]
    candidates = (
        Path(resource_path(f"tutorials/{filename}")),
        Path(__file__).resolve().parent / "assets" / "tutorials" / filename,
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def open_tutorial_video(parent, kind):
    """用系统默认播放器打开内置教程视频；文件缺失时弹窗说明而不是静默失败。"""
    filename, title, _tooltip = TUTORIAL_VIDEOS[kind]
    path = tutorial_video_path(kind)
    if path is None:
        QMessageBox.warning(
            parent, "找不到教程视频",
            f"没有找到内置教程视频：{filename}\n\n请确认使用的是完整便携包（不要只复制 exe）。",
        )
        return False
    if QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))):
        return True
    QMessageBox.warning(
        parent, "无法播放教程视频",
        f"系统默认播放器没有打开教程视频：\n{path}\n\n可手动到该位置双击播放。",
    )
    return False


def open_nvidia_driver_entry(ctx):
    """直接打开 NVIDIA App 驱动页（不检查驱动更新、不弹确认）；未安装时依次回退 GeForce Experience / 浏览器官方驱动页。"""
    opened = nvapi.open_nvidia_driver_page() or {}
    kind = opened.get("kind") if isinstance(opened, dict) else None
    if kind == "nvidia_app":
        target = opened.get("target", "")
        ctx.write_log(f"已直接打开 NVIDIA App 驱动页：{target}")
        return opened, "已打开 NVIDIA App 驱动页"
    if kind == "geforce_experience":
        target = opened.get("target", "")
        ctx.write_log(f"本机没有 NVIDIA App，已打开 GeForce Experience：{target}；请在“驱动程序”里查看")
        return opened, "已打开 GeForce Experience“驱动程序”页"
    url = (opened.get("url") if isinstance(opened, dict) else "") or nvapi.DRIVER_DOWNLOAD_URL
    ctx.write_log(f"本机没有 NVIDIA App / GeForce Experience，已用默认浏览器打开 NVIDIA 官方驱动下载页：{url}")
    return opened, f"已用浏览器打开 NVIDIA 官方驱动下载页（{url}）"


def resource_path(name):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base / "assets" / name)


def app_data_dir():
    path = Path(os.environ.get("LOCALAPPDATA", Path.home())) / ORG_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def load_app_font():
    font_id = QFontDatabase.addApplicationFont(resource_path("NotoSansSC-VF.ttf"))
    families = QFontDatabase.applicationFontFamilies(font_id)
    return families[0] if families else "Microsoft YaHei UI"


def human_error(exc):
    text = str(exc).strip()
    return text if text else exc.__class__.__name__


class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("card", True)


class PageTitle(QWidget):
    def __init__(self, title, subtitle):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)
        name = QLabel(title)
        name.setObjectName("pageTitle")
        desc = QLabel(subtitle)
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        layout.addWidget(name)
        layout.addWidget(desc)


class PathRow(QWidget):
    def __init__(self, label, mode="directory", filter_text=""):
        super().__init__()
        self.mode = mode
        self.filter_text = filter_text
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        caption = QLabel(label)
        caption.setFixedWidth(112)
        caption.setObjectName("fieldLabel")
        self.edit = QLineEdit()
        self.edit.setClearButtonEnabled(True)
        self.button = QPushButton("浏览")
        self.button.setProperty("secondary", True)
        self.button.setFixedWidth(72)
        self.button.clicked.connect(self.browse)
        layout.addWidget(caption)
        layout.addWidget(self.edit, 1)
        layout.addWidget(self.button)

    def browse(self):
        current = self.edit.text().strip() or str(Path.home())
        if self.mode == "directory":
            value = QFileDialog.getExistingDirectory(self, "选择文件夹", current)
        else:
            value, _ = QFileDialog.getOpenFileName(self, "选择文件", current, self.filter_text)
        if value:
            self.edit.setText(os.path.normpath(value))

    def text(self):
        return self.edit.text().strip()

    def setText(self, value):
        self.edit.setText(str(value or ""))


class FlowStep(Card):
    def __init__(self, number, title, description, on_run=None):
        super().__init__()
        self.setMinimumHeight(126)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)
        top = QHBoxLayout()
        top.setSpacing(6)
        self.number = QLabel(f"0{number}")
        self.number.setObjectName("stepNumber")
        self.state = QLabel("等待")
        self.state.setObjectName("stepWaiting")
        self.state.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.run_button = QPushButton("单独执行")
        self.run_button.setProperty("stepRun", True)
        self.run_button.setCursor(Qt.PointingHandCursor)
        self.run_button.setToolTip(f"只执行第 {number} 步：{title}")
        if on_run is not None:
            self.run_button.clicked.connect(on_run)
        top.addWidget(self.number)
        top.addStretch(1)
        top.addWidget(self.run_button)
        top.addWidget(self.state)
        name = QLabel(title)
        name.setObjectName("stepTitle")
        desc = QLabel(description)
        desc.setObjectName("mutedSmall")
        desc.setWordWrap(True)
        layout.addLayout(top)
        layout.addWidget(name)
        layout.addWidget(desc)
        layout.addStretch(1)

    def set_state(self, state):
        labels = {
            "waiting": ("等待", "stepWaiting"),
            "running": ("进行中", "stepRunning"),
            "ok": ("已完成", "stepOk"),
            "skipped": ("已跳过", "stepOk"),
            "warning": ("需确认", "stepWarning"),
            "error": ("失败", "stepError"),
        }
        text, obj = labels.get(state, labels["waiting"])
        self.state.setText(text)
        self.state.setObjectName(obj)
        self.state.style().unpolish(self.state)
        self.state.style().polish(self.state)


class Worker(QThread):
    log = Signal(str)
    progress = Signal(int, str)
    step = Signal(int, str)
    confirmRequested = Signal(str, str)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, function, parent=None):
        super().__init__(parent)
        self.function = function
        self._confirm_event = threading.Event()
        self._confirm_reply = False

    def run(self):
        try:
            result = self.function(self)
            self.succeeded.emit(result)
        except Exception as exc:
            self.log.emit("错误：" + human_error(exc))
            self.failed.emit(human_error(exc))

    def write_log(self, text):
        self.log.emit(str(text))

    def set_progress(self, value, text=""):
        self.progress.emit(int(value), text)

    def set_step(self, index, state):
        self.step.emit(index, state)

    def confirm(self, title, message):
        self._confirm_reply = False
        self._confirm_event.clear()
        self.confirmRequested.emit(title, message)
        self._confirm_event.wait()
        return self._confirm_reply

    def set_confirm_reply(self, value):
        self._confirm_reply = bool(value)
        self._confirm_event.set()


class DropZone(QFrame):
    fileDropped = Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(112)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignCenter)
        self.title = QLabel("拖入 VODKA 最新全量安装包")
        self.title.setObjectName("dropTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.subtitle = QLabel("支持 ZIP / 7Z / RAR / OIV，也可以点击下方按钮选择")
        self.subtitle.setObjectName("muted")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.file_label = QLabel("尚未选择安装包")
        self.file_label.setObjectName("filePill")
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.subtitle)
        layout.addSpacing(8)
        layout.addWidget(self.file_label)

    def dragEnterEvent(self, event):
        if any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()
            self.setProperty("dragActive", True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)
        for url in event.mimeData().urls():
            if url.isLocalFile():
                path = url.toLocalFile()
                if Path(path).suffix.lower() in (".zip", ".7z", ".rar"):
                    self.fileDropped.emit(path)
                    event.acceptProposedAction()
                    return
        QMessageBox.warning(self, "格式不支持", "请拖入 VODKA 全量 ZIP、7Z 或 RAR 安装包。")

    def set_file(self, path):
        self.file_label.setText(path)


class DonateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("赞赏作者")
        self.setModal(True)
        self.resize(720, 610)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(16)
        title = QLabel("谢谢老板")
        title.setObjectName("donateTitle")
        title.setAlignment(Qt.AlignCenter)
        subtitle = QLabel("作者 / 抖音：凌霜镜\n您的支持，是这个工具持续更新的动力")
        subtitle.setObjectName("muted")
        subtitle.setAlignment(Qt.AlignCenter)
        root.addWidget(title)
        root.addWidget(subtitle)
        cards = QHBoxLayout()
        cards.setSpacing(18)
        for name, image, color in (
            ("微信赞赏", "wechat.jpg", "#07c160"),
            ("支付宝赞赏", "alipay.jpg", "#1677ff"),
        ):
            card = Card()
            lay = QVBoxLayout(card)
            lay.setContentsMargins(12, 12, 12, 12)
            label = QLabel(name)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet(f"font-size:16px;font-weight:700;color:{color};")
            pix = QPixmap(resource_path(image))
            image_label = QLabel()
            image_label.setAlignment(Qt.AlignCenter)
            image_label.setPixmap(pix.scaled(290, 420, Qt.KeepAspectRatio, Qt.SmoothTransformation))
            lay.addWidget(label)
            lay.addWidget(image_label)
            cards.addWidget(card, 1)
        root.addLayout(cards, 1)
        close = QPushButton("关闭")
        close.setProperty("secondary", True)
        close.setFixedWidth(120)
        close.clicked.connect(self.accept)
        root.addWidget(close, 0, Qt.AlignCenter)
        i18n.apply_to_widget(self)


class ImagePreviewDialog(QDialog):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.setWindowTitle("虚拟内存调整参考图")
        self.resize(650, 850)
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(image_path)
        label.setPixmap(pixmap.scaled(610, 1050, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        scroll.setWidget(label)
        layout.addWidget(scroll)
        close = QPushButton("关闭")
        close.clicked.connect(self.accept)
        layout.addWidget(close, 0, Qt.AlignCenter)
        i18n.apply_to_widget(self)


class ReleaseNotesDialog(QDialog):
    """GitHub 更新完成后弹出的窗口：显示原作者、原仓库与本次更新内容。"""

    def __init__(self, release, result=None, parent=None, on_deploy=None):
        super().__init__(parent)
        self.release = release or {}
        self.on_deploy = on_deploy
        name = self.release.get("name", "")
        tag = self.release.get("tag", "")
        self.setWindowTitle(f"{name} {tag} 更新内容")
        self.setModal(True)
        self.resize(760, 620)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)
        title = QLabel(f"{name} {tag}")
        title.setObjectName("donateTitle")
        root.addWidget(title)
        author = self.release.get("author", "")
        repo_url = self.release.get("repo_url", "")
        published = str(self.release.get("published_at", ""))[:10]
        meta = QLabel(
            f"原作者：{author}\nGitHub 原仓库：<a href=\"{repo_url}\">{repo_url}</a>"
            + (f"\n发布时间：{published}" if published else "")
        )
        meta.setObjectName("muted")
        meta.setOpenExternalLinks(True)
        meta.setWordWrap(True)
        root.addWidget(meta)
        if result:
            if result.get("duplicate_skipped"):
                summary_text = "已部署的版本与最新版相同或更新，重复部署已跳过，未改动任何文件。"
            elif result.get("status") == "latest":
                summary_text = "全部文件与最新版一致，已是最新，未改动任何文件。"
            else:
                summary_text = (
                    f"部署完成：共 {result.get('total', 0)} 个文件"
                    f"（新增 {result.get('new', 0)}，覆盖 {result.get('overwritten', 0)}，"
                    f"跳过 {result.get('skipped', 0)}）。"
                )
                if result.get("backup"):
                    summary_text += f"\n旧文件备份：{result['backup']}"
            summary = QLabel(summary_text)
            summary.setObjectName("summaryBanner")
            summary.setProperty("ok", True)
            summary.setWordWrap(True)
            root.addWidget(summary)
        notes_title = QLabel("本次更新内容（原仓库发布说明）")
        notes_title.setObjectName("sectionTitle")
        root.addWidget(notes_title)
        notes = QPlainTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(self.release.get("notes") or "原仓库本次发布没有填写更新说明。")
        root.addWidget(notes, 1)
        row = QHBoxLayout()
        open_release = QPushButton("打开 GitHub 发布页")
        open_release.setProperty("secondary", True)
        open_release.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self.release.get("html_url") or repo_url))
        )
        row.addWidget(open_release)
        row.addStretch(1)
        if on_deploy is not None:
            deploy_button = QPushButton("下载并部署最新版")
            deploy_button.clicked.connect(self._deploy)
            row.addWidget(deploy_button)
        close = QPushButton("关闭")
        close.setProperty("secondary", True)
        close.setFixedWidth(120)
        close.clicked.connect(self.accept)
        row.addWidget(close)
        root.addLayout(row)
        i18n.apply_to_widget(self)

    def _deploy(self):
        self.accept()
        if self.on_deploy is not None:
            self.on_deploy()



class FeatureRequestDialog(QDialog):
    """功能申请入口：填写后打开 GitHub Issue 新建页（预填），作者在 Issues 查看。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("功能申请")
        self.setModal(True)
        self.resize(620, 560)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(10)
        title = QLabel("想要什么功能？告诉作者")
        title.setObjectName("donateTitle")
        root.addWidget(title)
        hint = QLabel("填写后点「提交申请」，会直接发送到作者邮箱，不需要任何账号。")
        hint.setObjectName("muted")
        hint.setWordWrap(True)
        root.addWidget(hint)
        root.addWidget(QLabel("一句话标题"))
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("例如：希望支持一键备份存档")
        root.addWidget(self.title_edit)
        root.addWidget(QLabel("想要的功能（必填）"))
        self.feature_edit = QPlainTextEdit()
        self.feature_edit.setPlaceholderText("详细描述你想要的功能…")
        root.addWidget(self.feature_edit, 1)
        root.addWidget(QLabel("使用场景（选填）"))
        self.scenario_edit = QPlainTextEdit()
        self.scenario_edit.setPlaceholderText("你会在什么情况下用它…")
        self.scenario_edit.setMaximumHeight(90)
        root.addWidget(self.scenario_edit)
        root.addWidget(QLabel("联系方式（选填，QQ / 抖音 / 邮箱）"))
        self.contact_edit = QLineEdit()
        root.addWidget(self.contact_edit)
        row = QHBoxLayout()
        open_issues = QPushButton("查看已有申请")
        open_issues.setProperty("secondary", True)
        open_issues.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self_update.REPO_URL + "/issues")))
        row.addWidget(open_issues)
        row.addStretch(1)
        cancel = QPushButton("取消")
        cancel.setProperty("secondary", True)
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        submit = QPushButton("提交申请")
        submit.clicked.connect(self._submit)
        row.addWidget(submit)
        root.addLayout(row)
        i18n.apply_to_widget(self)

    def _submit(self):
        feature = self.feature_edit.toPlainText().strip()
        if not feature:
            QMessageBox.warning(self, "功能申请", "请先填写想要的功能。")
            return
        title = self.title_edit.text()
        scenario = self.scenario_edit.toPlainText()
        contact = self.contact_edit.text()
        worker = Worker(lambda w: self_update.submit_feature_request(
            title, feature, scenario, contact, APP_VERSION), self)
        self._submit_worker = worker

        def on_success(_result):
            QMessageBox.information(self, "功能申请", "申请已发送到作者邮箱，感谢反馈！")
            self.accept()

        def on_failure(message):
            answer = QMessageBox.question(
                self, "功能申请",
                f"{message}\n\n改用 GitHub Issues 提交吗？（需要 GitHub 账号）")
            if answer == QMessageBox.Yes:
                url = self_update.feature_request_url(title, feature, scenario, contact, APP_VERSION)
                QDesktopServices.openUrl(QUrl(url))
                self.accept()

        worker.succeeded.connect(on_success)
        worker.failed.connect(on_failure)
        worker.start()


class ModDropZone(QFrame):
    """Mod 压缩包部署工具的拖放区：拖进来自动识别并部署。"""

    filesDropped = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("dropZone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(96)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignCenter)
        self.title = QLabel("拖入 Mod 压缩包，自动部署")
        self.title.setObjectName("dropTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.subtitle = QLabel(
            "把别人给的 Mod 压缩包（ZIP / 7Z / RAR / OIV）拖到软件任意位置，或拖到这里，软件会自动识别类型并部署到 VODKA 目录。"
        )
        self.subtitle.setObjectName("muted")
        self.subtitle.setAlignment(Qt.AlignCenter)
        self.subtitle.setWordWrap(True)
        self.file_label = QLabel("尚未拖入 Mod 压缩包")
        self.file_label.setObjectName("filePill")
        self.file_label.setAlignment(Qt.AlignCenter)
        self.file_label.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.subtitle)
        layout.addSpacing(6)
        layout.addWidget(self.file_label)

    def _archives(self, event):
        paths = []
        for url in event.mimeData().urls():
            if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in custom_mod.SUPPORTED_SUFFIXES:
                paths.append(url.toLocalFile())
        return paths

    def dragEnterEvent(self, event):
        if self._archives(event):
            event.acceptProposedAction()
            self.setProperty("dragActive", True)
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setProperty("dragActive", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        self.dragLeaveEvent(event)
        paths = self._archives(event)
        if paths:
            self.file_label.setText("、".join(Path(path).name for path in paths))
            self.filesDropped.emit(paths)
            event.acceptProposedAction()


class DeployPage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.root_path = None
        self.last_report = None
        self.steps = []
        self._single_step_running = False
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.addWidget(PageTitle("一键安装与部署", "扫描全量包、补齐运行库、优化 NVIDIA，并启动 VODKA 检查环境。"))

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(24, 22, 24, 22)
        hero_text = QVBoxLayout()
        title = QLabel("四步就绪，直接开玩")
        title.setObjectName("heroTitle")
        self.hero_subtitle = QLabel("按顺序自动执行，失败时停在现场并给出原因；也可点每步的“单独执行”只做其中一步")
        self.hero_subtitle.setObjectName("heroSubtitle")
        hero_text.addWidget(title)
        hero_text.addWidget(self.hero_subtitle)
        self.tutorial_button = QPushButton("使用教程")
        self.tutorial_button.setObjectName("heroTutorialButton")
        self.tutorial_button.setMinimumSize(132, 46)
        self.tutorial_button.setCursor(Qt.PointingHandCursor)
        self.tutorial_button.setToolTip(TUTORIAL_VIDEOS["deploy"][2])
        self.tutorial_button.clicked.connect(lambda: open_tutorial_video(self, "deploy"))
        self.start_button = QPushButton("开始一键部署")
        self.start_button.setObjectName("heroButton")
        self.start_button.setMinimumSize(170, 46)
        self.start_button.clicked.connect(self.start_deploy)
        hero_layout.addLayout(hero_text, 1)
        hero_layout.addWidget(self.tutorial_button)
        hero_layout.addWidget(self.start_button)
        root.addWidget(hero)

        flow = QHBoxLayout()
        flow.setSpacing(12)
        for index, (number, name, desc) in enumerate((
            (1, "解压全量包", "自动定位最新版本\n验证启动器文件"),
            (2, "安装运行库", "内置离线安装包\n自动安装全部组件"),
            (3, "NVIDIA 优化", "缓存设为无限制\n核验官方驱动状态"),
            (4, "打开启动器并检查", "桌面创建快捷方式\n打开 VODKA 启动器"),
        )):
            step = FlowStep(number, name, desc, on_run=lambda checked=False, i=index: self.run_single_step(i))
            self.steps.append(step)
            flow.addWidget(step, 1)
        root.addLayout(flow)

        progress_row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress_text = QLabel("准备就绪")
        self.progress_text.setObjectName("mutedSmall")
        self.progress_text.setFixedWidth(180)
        progress_row.addWidget(self.progress, 1)
        progress_row.addWidget(self.progress_text)
        root.addLayout(progress_row)
        self.summary = QLabel("")
        self.summary.setObjectName("summaryBanner")
        self.summary.setWordWrap(True)
        self.summary.setVisible(False)
        root.addWidget(self.summary)

        body = QHBoxLayout()
        body.setSpacing(16)
        config_card = Card()
        config = QVBoxLayout(config_card)
        config.setContentsMargins(18, 18, 18, 18)
        config.setSpacing(12)
        config_title = QLabel("部署路径")
        config_title.setObjectName("sectionTitle")
        config.addWidget(config_title)
        settings = QSettings(ORG_NAME, APP_NAME)
        detected = backend.detect_existing_install()
        self._fallback_target = str(Path.home() / "Desktop" / "VODKA")
        self._scan_running = False
        self._located_package_folder = ""
        self._located_package_name = ""
        self._target_auto = True
        self._setting_target = False
        self._syncing_paths = False
        self.source = PathRow("全量包文件夹")
        detected_package_folder = backend.detect_vodka_package_folder()
        saved_source = str(settings.value("source", "") or "")
        # 安装目标目录始终与全量包文件夹保持同一个目录
        initial_folder = os.path.normpath(str(detected_package_folder or saved_source or (Path.home() / "Desktop")))
        self.source.setText(initial_folder)
        self.source.edit.editingFinished.connect(self.refresh_local_package_label)
        self.target = PathRow("安装目标目录")
        self._set_target_text(initial_folder)
        self._target_auto_value = initial_folder
        self.source.edit.textChanged.connect(self._on_source_text_changed)
        self.target.edit.textChanged.connect(self._on_target_text_changed)
        self.target.edit.editingFinished.connect(self.refresh_local_package_label)
        self.target.edit.setToolTip(
            "始终与“全量包文件夹”保持同一个目录：把全量包解压/部署到全量包所在文件夹（本体文件夹），保留压缩包、mods、配置等文件。"
        )
        config.addWidget(self.source)
        config.addWidget(self.target)
        runtime_row = QHBoxLayout()
        runtime_caption = QLabel("运行库工具")
        runtime_caption.setFixedWidth(112)
        runtime_caption.setObjectName("fieldCaption")
        runtime_display = QLineEdit()
        runtime_display.setReadOnly(True)
        runtime_display.setText(
            "已内置 · VODKA 0.9.0 离线安装包（必选 + 全部可选）"
            if backend.embedded_runtime_available() else "内置包未找到，将使用官方在线安装脚本"
        )
        runtime_display.setCursorPosition(0)
        runtime_display.setToolTip("由 Ling 制作的一键运行库安装包已内置于本软件，无需另行选择。")
        runtime_row.addWidget(runtime_caption)
        runtime_row.addWidget(runtime_display, 1)
        config.addLayout(runtime_row)
        package_row = QHBoxLayout()
        self.scan_button = QPushButton("扫描全量包")
        self.scan_button.setProperty("secondary", True)
        self.scan_button.clicked.connect(self.scan_packages)
        self.package_label = QLabel("启动后会自动扫描所有磁盘，查找最新的 VODKA 全量包")
        self.package_label.setObjectName("mutedSmall")
        self.package_label.setWordWrap(True)
        package_row.addWidget(self.scan_button)
        package_row.addWidget(self.package_label, 1)
        config.addLayout(package_row)
        self.check_button = QPushButton("单独检查当前运行库")
        self.check_button.setProperty("textButton", True)
        self.check_button.clicked.connect(lambda: self.app.open_runtime_check(self.root_path))
        config.addWidget(self.check_button, 0, Qt.AlignLeft)
        body.addWidget(config_card, 3)

        env_card = Card()
        env = QVBoxLayout(env_card)
        env.setContentsMargins(18, 18, 18, 18)
        env_title = QLabel("当前环境")
        env_title.setObjectName("sectionTitle")
        env.addWidget(env_title)
        self.env_labels = {}
        for key, caption in (("os", "系统"), ("gpu", "显卡"), ("driver", "驱动"), ("ram_gb", "内存"), ("vodka_path", "VODKA")):
            label = QLabel(f"{caption}：读取中")
            label.setObjectName("envText")
            label.setWordWrap(True)
            env.addWidget(label)
            self.env_labels[key] = label
        refresh = QPushButton("重新读取环境")
        refresh.setProperty("secondary", True)
        refresh.clicked.connect(self.refresh_environment)
        env.addStretch(1)
        env.addWidget(refresh)
        body.addWidget(env_card, 2)
        root.addLayout(body)

        log_card = Card()
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(16, 12, 16, 12)
        log_header = QHBoxLayout()
        log_title = QLabel("部署日志")
        log_title.setObjectName("sectionTitle")
        clear = QPushButton("清空")
        clear.setProperty("textButton", True)
        clear.clicked.connect(lambda: self.log.clear())
        open_logs = QPushButton("打开报告目录")
        open_logs.setProperty("textButton", True)
        open_logs.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(app_data_dir() / "logs"))))
        log_header.addWidget(log_title)
        log_header.addStretch(1)
        log_header.addWidget(open_logs)
        log_header.addWidget(clear)
        log_layout.addLayout(log_header)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(3000)
        self.log.setPlaceholderText("部署过程、驱动状态和缺失项会显示在这里。")
        self.log.setMinimumHeight(130)
        log_layout.addWidget(self.log)
        root.addWidget(log_card, 1)
        (app_data_dir() / "logs").mkdir(exist_ok=True)
        QTimer.singleShot(500, self.auto_locate_packages)

    def append_log(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log.appendPlainText(f"[{stamp}] {text}")

    def set_progress(self, value, text):
        self.progress.setValue(value)
        self.progress_text.setText(text)

    def set_step(self, index, state):
        if 0 <= index < len(self.steps):
            self.steps[index].set_state(state)

    def set_summary(self, text, ok):
        self.summary.setText(text)
        self.summary.setProperty("ok", ok)
        self.summary.style().unpolish(self.summary)
        self.summary.style().polish(self.summary)
        self.summary.setVisible(bool(text))

    def reset_steps(self):
        for step in self.steps:
            step.set_state("waiting")
        self.progress.setValue(0)
        self.progress_text.setText("准备中")

    # ------------------------------------------------------------------ 四步单独执行

    def _set_step_buttons_enabled(self, enabled):
        for step in self.steps:
            step.run_button.setEnabled(enabled)

    def _restore_after_single(self):
        self.start_button.setEnabled(True)
        self.scan_button.setEnabled(True)
        self._set_step_buttons_enabled(True)
        self.hero_subtitle.setText("按顺序自动执行，失败时停在现场并给出原因；也可点每步的“单独执行”只做其中一步")

    def _find_existing_extracted(self, target_text):
        """在安装目标/本体文件夹里找已解压好的 VODKA 目录（官方或第三方分支的主程序+启动器成对），多个时取版本最新。"""
        if not target_text:
            return None
        target = Path(target_text)
        if not target.is_dir():
            return None
        try:
            resolved_target = target.resolve()
        except OSError:
            resolved_target = target
        candidates = []
        if self._is_vodka_target(str(target)):
            candidates.append(resolved_target)
        else:
            try:
                for child in target.iterdir():
                    try:
                        if child.is_dir() and vodka_layout.has_launcher(child):
                            candidates.append(child.resolve())
                    except OSError:
                        continue
            except OSError:
                pass
        if not candidates:
            try:
                found = Path(backend.find_vodka_root(target)).resolve()
                if found != resolved_target:
                    candidates.append(found)
            except RuntimeError:
                pass
        if not candidates:
            return None

        def sort_key(path):
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = 0.0
            return (backend.parse_version(path.name), mtime)

        best = max(candidates, key=sort_key)
        version = backend.parse_version(best.name)
        version_text = backend.installed_version_text(best)
        return best, version, version_text, (best == resolved_target)

    def _resolve_install_root(self):
        target_text = self.target.text().strip()
        if target_text:
            target = Path(target_text)
            if target.is_dir():
                if self._is_vodka_target(str(target)):
                    return target.resolve()
                try:
                    return Path(backend.find_vodka_root(target)).resolve()
                except RuntimeError:
                    pass
        if self.root_path and Path(self.root_path).is_dir():
            return Path(self.root_path).resolve()
        raise RuntimeError("还没有可用的 VODKA 目录：请先单独执行第 1 步“解压全量包”，或在上方选择已安装的 VODKA 目录。")

    def _installed_version_text(self, root):
        return backend.installed_version_text(root)

    def run_single_step(self, index):
        if self._single_step_running:
            return
        if index not in (0, 1, 2, 3):
            return
        titles = ("解压全量包", "安装运行库", "NVIDIA 优化", "打开启动器并检查")
        tasks = (self._single_task_extract, self._single_task_runtimes, self._single_task_nvidia, self._single_task_launcher)
        dones = (self._single_done_extract, self._single_done_runtimes, self._single_done_nvidia, self._single_done_launcher)
        title = titles[index]
        self._single_step_running = True
        self.start_button.setEnabled(False)
        self.scan_button.setEnabled(False)
        self._set_step_buttons_enabled(False)
        self.steps[index].set_state("running")
        self.progress.setValue(0)
        self.progress_text.setText(f"第 {index + 1} 步进行中")
        self.hero_subtitle.setText(f"正在单独执行第 {index + 1} 步：{title}…")
        self.set_summary(f"正在单独执行第 {index + 1} 步：{title}……", False)

        def done(result):
            self._single_step_running = False
            self._restore_after_single()
            try:
                dones[index](result)
            except Exception as exc:
                self._single_step_failed(index, human_error(exc))

        def failed(message):
            self._single_step_running = False
            self._restore_after_single()
            self._single_step_failed(index, message)

        self.app.run_task(tasks[index], on_done=done, on_error=failed, busy_text=f"正在单独执行第 {index + 1} 步：{title}")

    def _single_step_failed(self, index, message):
        self.steps[index].set_state("error")
        self.progress_text.setText(f"第 {index + 1} 步未完成")
        self.set_summary(f"第 {index + 1} 步未完成：{message}", False)

    def _single_task_extract(self, ctx):
        ctx.write_log("单独执行第 1 步：解压全量包")
        source_text = self.source.text().strip()
        target_text = self.target.text().strip()
        if not target_text:
            raise RuntimeError("请先填写安装目标目录。")
        target = Path(target_text)
        if target.exists() and not target.is_dir():
            raise RuntimeError("安装目标已被同名文件占用。")
        ctx.set_progress(5, "扫描所有磁盘查找最新全量包")
        found = backend.scan_vodka_packages(
            extra_folders=[source_text] if source_text else (), log=None,
            progress=lambda value, text: ctx.set_progress(5 + int(value * 0.1), text), time_budget=20.0,
        )
        packages = [Path(path) for path in found]
        if not packages:
            raise RuntimeError("已扫描所有本地磁盘，未找到 VODKA 全量包。请放入官方 vodka-win64 ZIP/7Z/RAR，或第三方分支（如 vodka-continued）全量包。")
        package = packages[0]
        self._located_package_folder = str(package.parent)
        self._located_package_name = package.name
        if len(packages) > 1:
            ctx.write_log(f"共找到 {len(packages)} 个全量包，已选最新版；其他包所在文件夹：{packages[1].parent}")
        ctx.write_log(f"使用最新版全量包：{package}")
        install_target = target
        if self._target_auto and not self._is_vodka_target(str(target)):
            install_target = package.parent
            ctx.write_log(f"安装目标：全量包所在文件夹（本体文件夹）{install_target}")
        ctx.set_progress(20, "解压并验证全量包")
        install_root = backend.extract_package(package, install_target, log=ctx.write_log)
        version = backend._package_version(package, Path(install_root))
        ctx.write_log(f"全量包验证通过：{install_root}（VODKA 启动器版本 v{version}）")
        ctx.set_progress(100, "第 1 步完成")
        return {"root": str(install_root), "package": str(package), "version": version,
                "target": str(install_target), "folder": str(package.parent)}

    def _single_done_extract(self, result):
        root = Path(result["root"])
        self.root_path = root
        self.steps[0].set_state("ok")
        self.progress.setValue(100)
        self.progress_text.setText("第 1 步完成")
        if result.get("folder"):
            self.source.setText(result["folder"])
            self.package_label.setText(f"已选择：{Path(result['package']).name}（最新版）")
            QSettings(ORG_NAME, APP_NAME).setValue("source", result["folder"])
        if result.get("target"):
            QSettings(ORG_NAME, APP_NAME).setValue("target", str(result["target"]))
        self.app.modifier_page.adopt_root(str(root))
        self.app.runtime_page.set_root(str(root))
        self.set_summary(
            f"第 1 步已完成：已解压 {Path(result['package']).name} 到 {root}（VODKA 启动器 v{result['version']}）。"
            "接下来可点第 2 步“单独执行”安装运行库，或直接点“开始一键部署”。", True)
        self.append_log(f"第 1 步已完成：{root}")

    def _single_task_runtimes(self, ctx):
        ctx.write_log("单独执行第 2 步：安装内置离线运行库")
        root = self._resolve_install_root()
        self.root_path = root
        ctx.write_log(f"目标 VODKA 目录：{root}")
        ctx.set_progress(10, "释放并安装内置离线运行库")
        backend.install_runtimes(root, tool=None, log=ctx.write_log)
        ctx.set_progress(100, "第 2 步完成")
        return {"root": str(root)}

    def _single_done_runtimes(self, result):
        root = Path(result["root"])
        self.root_path = root
        self.steps[1].set_state("ok")
        self.progress.setValue(100)
        self.progress_text.setText("第 2 步完成")
        self.app.runtime_page.set_root(str(root))
        self.set_summary(f"第 2 步已完成：内置运行库（必选 + 全部可选）已安装并校验，目录 {root}。", True)
        self.append_log(f"第 2 步已完成：内置运行库已安装到 {root}")

    def _single_task_nvidia(self, ctx):
        ctx.write_log("单独执行第 3 步：NVIDIA 优化")
        ctx.set_progress(10, "设置着色器缓存为无限制")
        ctx.write_log("通过 NVIDIA 官方 NVAPI 设置着色器缓存")
        cache = nvapi.set_shader_cache_unlimited()
        ctx.write_log(f"着色器缓存已验证：开启，无限制（0x{cache['after']['size']:08X}）")
        ctx.set_progress(60, "直接打开 NVIDIA App 驱动页")
        ctx.write_log("不检查驱动更新，直接打开 NVIDIA App 驱动页")
        opened, where = open_nvidia_driver_entry(ctx)
        ctx.set_progress(100, "第 3 步完成")
        return {"page": where}

    def _single_done_nvidia(self, result):
        self.steps[2].set_state("ok")
        self.progress.setValue(100)
        self.progress_text.setText("第 3 步完成")
        self.set_summary(
            f"第 3 步已完成：着色器缓存已设为无限制；{result.get('page', '已打开 NVIDIA App 驱动页')}。",
            True,
        )
        self.append_log("第 3 步已完成：NVIDIA 优化（着色器缓存无限制 + 打开 NVIDIA App 驱动页）")

    def _single_task_launcher(self, ctx):
        ctx.write_log("单独执行第 4 步：打开 VODKA 启动器并检查运行库")
        root = self._resolve_install_root()
        self.root_path = root
        version = self._installed_version_text(root)
        ctx.write_log(f"目标 VODKA 目录：{root}（启动器版本 v{version}）")
        ctx.set_progress(10, "在桌面创建 VODKA 启动器快捷方式")
        shortcut = ""
        try:
            shortcut = backend.create_desktop_shortcut(root, version=version)
            ctx.write_log(f"已在桌面创建快捷方式（VODKA 启动器 v{version}）：{shortcut}")
        except Exception as exc:
            ctx.write_log("桌面快捷方式创建失败：" + str(exc))
        ctx.set_progress(35, "打开 VODKA 启动器（不启动游戏）")
        launcher = Path(backend.launch_vodka(root))
        ctx.write_log(f"已打开 VODKA 启动器 {launcher.name}（只打开启动器，不自动启动游戏）")
        ctx.set_progress(55, "检查运行库并生成缺失清单")
        report = runtime_check.check_runtimes(root)
        self.last_report = report
        log_dir = app_data_dir() / "logs"
        report_path = log_dir / f"运行库检查-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
        runtime_check.export_report(report, report_path)
        for line in report["text"].splitlines():
            ctx.write_log(line)
        ctx.write_log(f"检查报告：{report_path}")
        ctx.set_progress(100, "第 4 步完成")
        return {"root": str(root), "report": report, "report_path": str(report_path), "shortcut": shortcut, "version": version}

    def _single_done_launcher(self, result):
        report = result["report"]
        self.root_path = Path(result["root"])
        self.app.modifier_page.adopt_root(result["root"])
        self.app.runtime_page.set_root(result["root"])
        self.app.runtime_page.show_report(report)
        self.steps[3].set_state("ok" if report["passed"] else "warning")
        self.progress.setValue(100)
        self.progress_text.setText("第 4 步完成")
        if report["passed"]:
            text = (f"第 4 步已完成：已打开 VODKA 启动器（未启动游戏），桌面快捷方式已更新，"
                    f"必需运行库检查通过（VODKA v{result['version']}）。")
        else:
            missing = "、".join(report["missing"][:8]) or "存在校验不一致文件"
            text = (f"第 4 步已完成：已打开 VODKA 启动器（未启动游戏），但运行库检查发现 {len(report['missing'])} 个缺失项："
                    f"{missing}。详见“运行库检查”页。")
        self.set_summary(text, report["passed"])
        self.append_log(f"第 4 步已完成：检查报告 {result['report_path']}")

    def refresh_environment(self):
        self.app.run_task(
            lambda ctx: backend.get_system_info(),
            on_done=self.show_environment,
            busy_text="正在读取系统环境",
            log_to_deploy=False,
        )

    def show_environment(self, info):
        captions = {"os": "系统", "gpu": "显卡", "driver": "驱动", "ram_gb": "内存", "vodka_path": "VODKA"}
        for key, label in self.env_labels.items():
            value = info.get(key) or "未检测到"
            if key == "ram_gb" and value != "未检测到":
                value = f"{value} GB"
            label.setText(f"{captions[key]}：{value}")
        if info.get("vodka_path") and not self.root_path:
            self.root_path = Path(info["vodka_path"])
        if info.get("vodka_path"):
            self.apply_detected_target(info["vodka_path"])

    def _is_vodka_target(self, path_text):
        if not path_text:
            return False
        return vodka_layout.is_vodka_dir(Path(path_text))

    def _set_target_text(self, value):
        self._setting_target = True
        try:
            self.target.setText(os.path.normpath(str(value)))
        finally:
            self._setting_target = False

    def _on_source_text_changed(self, text):
        """修改“全量包文件夹”时，“安装目标目录”始终同步为同一个目录。"""
        if self._syncing_paths:
            return
        self._syncing_paths = True
        try:
            self._set_target_text(text)
        finally:
            self._syncing_paths = False
        self._target_auto = True
        self._target_auto_value = os.path.normpath(text.strip()) if text.strip() else ""

    def _on_target_text_changed(self, text):
        """修改“安装目标目录”时，“全量包文件夹”同样同步为同一个目录。"""
        if self._setting_target or self._syncing_paths:
            return
        self._syncing_paths = True
        try:
            self.source.setText(text)
        finally:
            self._syncing_paths = False
        self._target_auto = True
        self._target_auto_value = os.path.normpath(text.strip()) if text.strip() else ""

    def apply_detected_target(self, path):
        """安装目标目录固定与全量包文件夹一致，不再切换到检测到的其它 VODKA 目录。"""
        return

    def apply_package_folder_target(self, folder):
        """把安装目标目录设为与全量包文件夹同一个目录（扫描/选择全量包后调用）。"""
        if not folder:
            return
        folder_text = os.path.normpath(str(folder))
        self._target_auto = True
        self._target_auto_value = folder_text
        current = self.target.text().strip()
        if current and os.path.normcase(os.path.normpath(current)) == os.path.normcase(folder_text):
            return
        self._set_target_text(folder_text)
        self.append_log(f"安装目标使用全量包所在文件夹（本体文件夹）：{folder_text}（与全量包文件夹为同一个目录）")

    def refresh_local_package_label(self):
        folder = self.source.text().strip()
        packages = backend.find_vodka_packages(folder) if folder and Path(folder).is_dir() else []
        if packages:
            newest = Path(packages[0])
            self.package_label.setText(f"已选择：{newest.name}（该文件夹共 {len(packages)} 个包，已选最新版）")
            self.package_label.setToolTip(str(newest))
        else:
            self.package_label.setText("该文件夹暂无全量包；点“扫描全量包”会在所有磁盘查找最新版")

    def apply_scan_result(self, packages, automatic=False):
        if not packages:
            if automatic:
                self.package_label.setText("未自动找到 VODKA 全量包：可点“扫描全量包”重试，或手动选择文件夹")
                self.append_log("已扫描所有本地磁盘，未找到 VODKA 全量包。")
            else:
                self.package_label.setText("未找到 VODKA 全量包（已扫描所有本地磁盘）")
                self.append_log("扫描完成：所有本地磁盘均未找到 VODKA 全量包。")
                QMessageBox.warning(self, "未找到 VODKA 全量包", "已扫描所有本地磁盘，仍未找到 VODKA 全量包。\n请确认已下载官方 vodka-win64 ZIP/7Z/RAR（文件名或所在文件夹带版本号），或手动选择全量包所在文件夹。")
            return
        newest = Path(packages[0])
        folder = str(newest.parent)
        self._syncing_paths = True
        try:
            self.source.setText(folder)
        finally:
            self._syncing_paths = False
        QSettings(ORG_NAME, APP_NAME).setValue("source", folder)
        self.apply_package_folder_target(folder)
        others = [Path(item) for item in packages[1:]]
        if automatic:
            self.package_label.setText(f"已自动定位最新版：{newest.name}（共找到 {len(packages)} 个包）")
            self.append_log(f"自动定位全量包：{newest}（共找到 {len(packages)} 个包，已选最新版）")
        else:
            self.package_label.setText(f"已选择：{newest.name}（共找到 {len(packages)} 个包，已选最新版）")
            self.append_log(f"扫描完成：共找到 {len(packages)} 个 VODKA 全量包，已选最新版 {newest}")
        if others:
            listed = "；".join(str(item) for item in others[:4])
            self.append_log(f"其他版本：{listed}" + ("……" if len(others) > 4 else ""))
        self.package_label.setToolTip("找到的全量包（最新在前）：\n" + "\n".join(str(item) for item in packages[:8]))
        self.set_progress(100, "已找到最新全量包")

    def _scan_task(self, ctx, current_folder, with_log=False):
        packages = backend.scan_vodka_packages(
            extra_folders=[current_folder] if current_folder else (),
            log=ctx.write_log if with_log else None,
            progress=lambda value, text: ctx.set_progress(value, text),
        )
        detected = backend.detect_existing_install() or menyoo.detect_vodka_dir()
        return {"packages": packages, "detected": detected}

    def auto_locate_packages(self):
        if self._scan_running:
            return
        self._scan_running = True
        self.scan_button.setEnabled(False)
        self.package_label.setText("正在扫描所有磁盘，查找最新的 VODKA 全量包……")
        current_folder = self.source.text().strip()

        def task(ctx):
            return self._scan_task(ctx, current_folder, with_log=False)

        def done(result):
            self._scan_running = False
            self.scan_button.setEnabled(True)
            self.apply_scan_result(result["packages"], automatic=True)
            self.apply_detected_target(result.get("detected"))

        def failed(message):
            self._scan_running = False
            self.scan_button.setEnabled(True)
            self.package_label.setText("自动扫描未完成，可点击“扫描全量包”重试")
            self.append_log("自动扫描全量包失败：" + message)

        self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在扫描所有磁盘查找全量包", log_to_deploy=False)

    def scan_packages(self):
        if self._scan_running:
            return
        self._scan_running = True
        self.scan_button.setEnabled(False)
        self.package_label.setText("正在扫描所有磁盘，查找最新的 VODKA 全量包……")
        self.set_progress(2, "正在扫描所有磁盘")
        current_folder = self.source.text().strip()

        def task(ctx):
            return self._scan_task(ctx, current_folder, with_log=True)

        def done(result):
            self._scan_running = False
            self.scan_button.setEnabled(True)
            self.apply_scan_result(result["packages"], automatic=False)
            self.apply_detected_target(result.get("detected"))

        def failed(message):
            self._scan_running = False
            self.scan_button.setEnabled(True)
            self.package_label.setText("扫描失败，请重试")
            self.append_log("扫描全量包失败：" + message)

        self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在扫描所有磁盘查找全量包")

    def validate_inputs(self):
        source_text = self.source.text().strip()
        target_text = self.target.text().strip()
        if not target_text:
            raise RuntimeError("请填写安装目标目录。")
        target = Path(target_text)
        if target.exists() and not target.is_dir():
            raise RuntimeError("安装目标已被同名文件占用。")
        if not backend.embedded_runtime_available():
            raise RuntimeError("内置离线运行库资源缺失。请重新获取完整软件，不要只复制 EXE 的壳文件。")
        return source_text, target, None

    def start_deploy(self):
        try:
            source, target, tool = self.validate_inputs()
        except Exception as exc:
            QMessageBox.warning(self, "无法开始", human_error(exc))
            return
        if target.exists() and any(target.iterdir()):
            if self._is_vodka_target(str(target)):
                confirm_title = "确认部署到原 VODKA 目录"
                confirm_text = (
                    f"检测到原 VODKA 目录：\n{target}\n\n将直接把新版程序覆盖到原目录，保留 mods、配置等额外文件。\n"
                    "最后一步只打开 VODKA 启动器并在桌面创建快捷方式，不会自动启动游戏。建议先关闭 VODKA。是否继续？"
                )
            elif os.path.normcase(os.path.normpath(str(target))) == os.path.normcase(os.path.normpath(self.source.text().strip())):
                confirm_title = "确认解压到全量包文件夹"
                confirm_text = (
                    f"将把最新全量包解压到全量包所在文件夹（本体文件夹）：\n{target}\n\n"
                    "不会删除该文件夹里的压缩包和其他文件。最后一步只打开 VODKA 启动器并在桌面创建快捷方式，不会自动启动游戏。是否继续？"
                )
            else:
                confirm_title = "确认部署到已有目录"
                confirm_text = f"目标目录已有文件：\n{target}\n\n将覆盖同名程序文件，不删除其他文件。建议先关闭 VODKA。是否继续？"
            answer = QMessageBox.question(self, confirm_title, confirm_text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                return
        settings = QSettings(ORG_NAME, APP_NAME)
        if source:
            settings.setValue("source", str(source))
        settings.setValue("target_auto", "1" if self._target_auto else "0")
        settings.remove("runtime_tool")
        self._located_package_folder = ""
        self._located_package_name = ""
        self.reset_steps()
        self.set_summary("", False)
        self.start_button.setEnabled(False)
        self._set_step_buttons_enabled(False)
        self.hero_subtitle.setText("部署进行中，请勿关闭软件")

        def task(ctx):
            ctx.set_step(0, "running")
            ctx.set_progress(3, "扫描所有磁盘查找最新 VODKA 全量包")
            ctx.write_log("正在扫描所有本地磁盘，查找最新的 VODKA 全量包……")
            found = backend.scan_vodka_packages(
                extra_folders=[source] if source else (),
                log=None,
                progress=lambda value, text: ctx.set_progress(3 + int(value * 0.05), text),
                time_budget=20.0,
            )
            packages = [Path(path) for path in found]
            package = packages[0] if packages else None
            existing = self._find_existing_extracted(str(target))
            skip_extract = False
            if existing:
                existing_root, existing_version, existing_version_text, is_target_root = existing
                if package is None:
                    skip_extract = True
                else:
                    package_version = backend.parse_version(str(backend._package_version(package, existing_root)))
                    if existing_version[0] >= 0:
                        skip_extract = existing_version[:3] >= package_version[:3]
                    else:
                        # 目标本身就是 VODKA 目录但名字没版本号时按原目录处理：仍然解压更新
                        skip_extract = not is_target_root
            install_target = target
            if skip_extract:
                install_root = str(existing_root)
                version = existing_version_text
                self.root_path = install_root
                if package is not None:
                    self._located_package_folder = str(package.parent)
                    self._located_package_name = package.name
                    ctx.write_log(
                        f"检测到已解压好的 VODKA 目录：{install_root}（v{version}），不早于最新全量包，跳过第 1 步解压")
                else:
                    ctx.write_log(f"未找到全量包，但检测到已解压好的 VODKA 目录：{install_root}（v{version}），跳过第 1 步解压")
                ctx.write_log(f"VODKA 启动器版本：v{version}")
                ctx.set_progress(25, "已跳过第 1 步：使用已解压好的 VODKA 目录")
                ctx.set_step(0, "skipped")
            else:
                if package is None:
                    raise RuntimeError("已扫描所有本地磁盘，未找到 VODKA 全量包，也没有找到已解压好的 VODKA 目录。请放入官方 vodka-win64 或第三方分支（如 vodka-continued）的 ZIP/7Z/RAR 全量包。")
                self._located_package_folder = str(package.parent)
                self._located_package_name = package.name
                if len(packages) > 1:
                    ctx.write_log(f"共找到 {len(packages)} 个全量包，已选最新版；其他包所在文件夹：{packages[1].parent}")
                ctx.write_log(f"第一步：使用最新版全量包 {package}")
                if self._target_auto and not self._is_vodka_target(str(target)):
                    install_target = package.parent
                    ctx.write_log(f"安装目标：全量包所在文件夹（本体文件夹）{install_target}")
                ctx.set_progress(8, "解压并验证全量包")
                install_root = backend.extract_package(package, install_target, log=ctx.write_log)
                self.root_path = install_root
                ctx.write_log(f"全量包验证通过：{install_root}")
                version = backend._package_version(package, Path(install_root))
                ctx.write_log(f"VODKA 启动器版本：v{version}")
                ctx.set_step(0, "ok")

            ctx.set_step(1, "running")
            ctx.set_progress(28, "释放并安装内置离线运行库")
            ctx.write_log("第二步：使用内置一键运行库工具，安装必选及全部可选组件")
            backend.install_runtimes(install_root, tool=tool, log=ctx.write_log)
            ctx.set_step(1, "ok")

            ctx.set_step(2, "running")
            ctx.set_progress(58, "设置着色器缓存为无限制")
            ctx.write_log("第三步：通过 NVIDIA 官方 NVAPI 设置着色器缓存")
            cache = nvapi.set_shader_cache_unlimited()
            ctx.write_log(f"着色器缓存已验证：开启，无限制（0x{cache['after']['size']:08X}）")
            ctx.set_progress(69, "直接打开 NVIDIA App 驱动页")
            ctx.write_log("第三步：不检查驱动更新，直接打开 NVIDIA App 驱动页")
            opened, where = open_nvidia_driver_entry(ctx)
            ctx.set_step(2, "ok")

            ctx.set_step(3, "running")
            ctx.set_progress(82, "在桌面创建 VODKA 启动器快捷方式")
            shortcut = ""
            try:
                shortcut = backend.create_desktop_shortcut(install_root, version=version)
                ctx.write_log(f"已在桌面创建快捷方式（VODKA 启动器 v{version}）：{shortcut}")
            except Exception as exc:
                ctx.write_log("桌面快捷方式创建失败：" + str(exc))
            ctx.set_progress(86, "打开 VODKA 启动器（不启动游戏）")
            launcher = Path(backend.launch_vodka(install_root))
            ctx.write_log(f"第四步：已打开 VODKA 启动器 {launcher.name}（只打开启动器，不自动启动游戏）")
            ctx.set_progress(91, "检查运行库并生成缺失清单")
            report = runtime_check.check_runtimes(install_root)
            self.last_report = report
            log_dir = app_data_dir() / "logs"
            report_path = log_dir / f"运行库检查-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
            runtime_check.export_report(report, report_path)
            for line in report["text"].splitlines():
                ctx.write_log(line)
            ctx.write_log(f"检查报告：{report_path}")
            ctx.set_progress(100, "部署与检查完成")
            ctx.set_step(3, "ok" if report["passed"] else "warning")
            return {"root": str(install_root), "report": report, "report_path": str(report_path),
                    "shortcut": shortcut, "version": version,
                    "target": str(install_target), "skipped_extract": skip_extract}

        def done(result):
            self.start_button.setEnabled(True)
            self._set_step_buttons_enabled(True)
            report = result["report"]
            self.hero_subtitle.setText("部署完成，运行库检查报告已生成")
            if self._located_package_folder:
                self.source.setText(self._located_package_folder)
                self.package_label.setText(f"已选择：{self._located_package_name}（最新版）")
                QSettings(ORG_NAME, APP_NAME).setValue("source", self._located_package_folder)
            if result.get("target"):
                QSettings(ORG_NAME, APP_NAME).setValue("target", str(result["target"]))
            self.app.modifier_page.adopt_root(result["root"])
            self.app.runtime_page.set_root(result["root"])
            self.app.runtime_page.show_report(report)
            shortcut_line = f"\n桌面快捷方式：{result['shortcut']}" if result.get("shortcut") else "\n桌面快捷方式：创建失败，可查看日志手动创建"
            version_line = f"VODKA 启动器版本：v{result.get('version', '未知')}"
            if report["passed"]:
                QMessageBox.information(
                    self, "部署完成",
                    f"已打开 VODKA 启动器（不会自动启动游戏），必需运行库检查通过。\n\n{version_line}\n安装位置：{result['root']}{shortcut_line}\n检查报告：{result['report_path']}",
                )
            else:
                missing = "、".join(report["missing"][:8]) or "存在校验不一致文件"
                QMessageBox.warning(
                    self, "部署完成，但有缺失项",
                    f"已打开 VODKA 启动器（不会自动启动游戏），检查发现 {len(report['missing'])} 个缺失项。\n{missing}\n\n{version_line}\n安装位置：{result['root']}{shortcut_line}\n详细清单已写入日志和检查报告。",
                )

        def failed(_):
            self.start_button.setEnabled(True)
            self._set_step_buttons_enabled(True)
            self.hero_subtitle.setText("流程已停止；请根据日志处理后重新部署")
            for index, step in enumerate(self.steps):
                if step.state.text() == "进行中":
                    step.set_state("error")

        self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在执行一键部署")


class VaultPage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.package = None
        self.releases = []
        self._fetching = False
        self._downloading = False
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(12)
        header.addWidget(PageTitle(
            "VODKA 更新工具",
            "拖入全量包，或从官网获取版本列表并选择版本下载；备份后覆盖原有启动器，并显示通俗版更新内容。",
        ), 1)
        self.tutorial_button = QPushButton("使用教程")
        self.tutorial_button.setProperty("secondary", True)
        self.tutorial_button.setCursor(Qt.PointingHandCursor)
        self.tutorial_button.setToolTip(TUTORIAL_VIDEOS["update"][2])
        self.tutorial_button.clicked.connect(lambda: open_tutorial_video(self, "update"))
        header.addWidget(self.tutorial_button, 0, Qt.AlignVCenter)
        self.douyin_button = QPushButton("最新更新内容报告在这里 →")
        self.douyin_button.setObjectName("douyinButton")
        self.douyin_button.setCursor(Qt.PointingHandCursor)
        self.douyin_button.setToolTip("打开抖音主页查看最新更新内容报告\n" + DOUYIN_URL)
        self.douyin_button.clicked.connect(self.open_douyin)
        header.addWidget(self.douyin_button, 0, Qt.AlignVCenter)
        root.addLayout(header)

        self.drop = DropZone()
        self.drop.fileDropped.connect(self.set_package)
        root.addWidget(self.drop)

        pick_row = QHBoxLayout()
        pick_row.setSpacing(10)
        pick = QPushButton("选择全量安装包")
        pick.setProperty("secondary", True)
        pick.clicked.connect(self.choose_package)
        pick_hint = QLabel("也可以直接从下方官网版本列表下载并自动选中")
        pick_hint.setObjectName("mutedSmall")
        pick_row.addWidget(pick)
        pick_row.addWidget(pick_hint, 1)
        root.addLayout(pick_row)

        official_card = Card()
        ol = QVBoxLayout(official_card)
        ol.setContentsMargins(18, 12, 18, 12)
        ol.setSpacing(8)
        official_top = QHBoxLayout()
        official_title = QLabel("从官网获取全量包")
        official_title.setObjectName("sectionTitle")
        source_hint = QLabel("官方来源：vodka.build · git.vodka.build · 官方镜像（下载后按 SHA256SUMS.txt 校验）")
        source_hint.setObjectName("mutedSmall")
        self.open_site_button = QPushButton("打开官网")
        self.open_site_button.setProperty("textButton", True)
        self.open_site_button.setCursor(Qt.PointingHandCursor)
        self.open_site_button.setToolTip(official.OFFICIAL_SITE_URL)
        self.open_site_button.clicked.connect(self.open_official_site)
        official_top.addWidget(official_title)
        official_top.addSpacing(8)
        official_top.addWidget(source_hint, 1)
        official_top.addWidget(self.open_site_button)
        ol.addLayout(official_top)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        self.versions = QComboBox()
        self.versions.setMinimumWidth(240)
        self.versions.setToolTip("点“获取官网版本”后在这里选择要下载的版本")
        self.versions.currentIndexChanged.connect(self.show_selected_release)
        self.fetch_button = QPushButton("获取官网版本")
        self.fetch_button.setProperty("secondary", True)
        self.fetch_button.clicked.connect(lambda: self.fetch_versions(True))
        self.download_button = QPushButton("下载并选中")
        self.download_button.setEnabled(False)
        self.download_button.clicked.connect(self.download_selected)
        controls.addWidget(self.versions, 1)
        controls.addWidget(self.fetch_button)
        controls.addWidget(self.download_button)
        ol.addLayout(controls)

        self.official_status = QLabel("点“获取官网版本”读取官方版本列表，选择版本后点“下载并选中”；下载完成会自动校验 SHA256 并填入上方。")
        self.official_status.setObjectName("mutedSmall")
        self.official_status.setWordWrap(True)
        ol.addWidget(self.official_status)
        self.official_progress = QProgressBar()
        self.official_progress.setRange(0, 100)
        self.official_progress.setValue(0)
        self.official_progress.setTextVisible(False)
        self.official_progress.setFixedHeight(6)
        self.official_progress.setVisible(False)
        ol.addWidget(self.official_progress)
        root.addWidget(official_card)

        card = Card()
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(10)
        self.target = PathRow("原启动器目录")
        detected = backend.detect_existing_install()
        settings = QSettings(ORG_NAME, APP_NAME)
        self.target.setText(settings.value("vault_target", str(detected or "")))
        lay.addWidget(self.target)
        info = QLabel("更新前自动备份将被覆盖的文件；不删除存档、配置、缓存或任何额外文件。")
        info.setObjectName("muted")
        info.setWordWrap(True)
        lay.addWidget(info)
        update_row = QHBoxLayout()
        update_row.setSpacing(12)
        self.update_button = QPushButton("备份并覆盖更新")
        self.update_button.setMinimumHeight(40)
        self.update_button.clicked.connect(self.start_update)
        update_row.addWidget(self.update_button, 0, Qt.AlignLeft)
        self.update_progress = QProgressBar()
        self.update_progress.setRange(0, 0)
        self.update_progress.setTextVisible(False)
        self.update_progress.setFixedHeight(6)
        self.update_progress.setVisible(False)
        update_row.addWidget(self.update_progress, 1)
        lay.addLayout(update_row)
        root.addWidget(card)

        notes_title = QLabel("更新完成后的版本说明")
        notes_title.setObjectName("sectionTitle")
        root.addWidget(notes_title)
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setPlaceholderText("更新成功后，这里会显示新版本更新内容。")
        self.notes.setMinimumHeight(70)
        root.addWidget(self.notes, 1)

    def open_douyin(self):
        QDesktopServices.openUrl(QUrl(DOUYIN_URL))

    def open_official_site(self):
        QDesktopServices.openUrl(QUrl(official.OFFICIAL_SITE_URL))

    def adopt_target(self, path):
        if path and not self.target.text().strip():
            self.target.setText(os.path.normpath(str(path)))

    def fetch_versions(self, explicit=True):
        if self._fetching or self._downloading:
            return
        self._fetching = True
        self.fetch_button.setEnabled(False)
        self.download_button.setEnabled(False)
        self.official_progress.setVisible(False)
        self.official_status.setText("正在从官网读取版本列表（vodka.build / git.vodka.build / 官方镜像）……")

        def task(ctx):
            return official.fetch_official_releases(timeout=8.0)

        def done(result):
            self._fetching = False
            self.fetch_button.setEnabled(True)
            self.releases = result["releases"]
            fallback = bool(result.get("fallback"))
            source_label = result.get("source_label") or result.get("source_host") or ""
            for rel in self.releases:
                rel["fallback"] = fallback
                rel["source_label"] = source_label
            self.versions.blockSignals(True)
            self.versions.clear()
            for index, rel in enumerate(self.releases):
                size = int((rel.get("zip") or {}).get("size") or 0)
                label = rel["tag"]
                if rel.get("prerelease"):
                    label += "（预发布）"
                elif index == 0:
                    label += "（最新稳定版）"
                if size:
                    label += f" · {size / 1048576:.1f} MB"
                self.versions.addItem(label, rel)
            self.versions.blockSignals(False)
            if self.releases:
                self.versions.setCurrentIndex(0)
            self.download_button.setEnabled(bool(self.releases))
            if fallback:
                self.official_status.setText(
                    f"官网当前无法访问，已改用{source_label}：共 {len(self.releases)} 个版本。"
                    "选择版本后点“下载并选中”（仍按同版本 SHA256SUMS.txt 校验）。")
            else:
                self.official_status.setText(
                    f"已从官网获取 {len(self.releases)} 个版本（来源：{source_label}）。选择版本后点“下载并选中”。")
            self.show_selected_release()
            self.app.deploy_page.append_log(
                f"已获取 VODKA 版本列表：共 {len(self.releases)} 个版本（来源 {source_label}）")

        def failed(message):
            self._fetching = False
            self.fetch_button.setEnabled(True)
            self.download_button.setEnabled(bool(self.releases))
            self.official_status.setText("获取官网版本失败：" + message)
            self.app.deploy_page.append_log("获取官网版本失败：" + message)
            if explicit:
                QMessageBox.warning(self, "无法从官网获取版本", message + "\n\n仍可点“打开官网”手动下载，或把已有全量包拖到上方。")

        self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在从官网获取版本列表", log_to_deploy=False)

    def show_selected_release(self, *_):
        rel = self.versions.currentData()
        if not rel:
            return
        bits = [rel["tag"]]
        if rel.get("prerelease"):
            bits.append("预发布")
        date = str(rel.get("published_at") or "")[:10]
        if date:
            bits.append(date)
        size = int((rel.get("zip") or {}).get("size") or 0)
        if size:
            bits.append(f"vodka-win64.zip {size / 1048576:.1f} MB")
        host = rel.get("source_label") or rel.get("source_host") or ""
        if host:
            bits.append("来源 " + host)
        self.official_status.setText(" · ".join(bits) + "。点“下载并选中”会下载到“下载\\VODKA全量包\\版本号\\”并校验 SHA256。")

    def download_selected(self):
        rel = self.versions.currentData()
        if not rel:
            QMessageBox.warning(self, "缺少版本", "请先点“获取官网版本”，再从列表中选择要下载的版本。")
            return
        if self._downloading or self._fetching:
            return
        tag = rel["tag"]
        host = rel.get("source_label") or rel.get("source_host") or rel.get("source") or "官网"
        answer = QMessageBox.question(
            self, "从官网下载全量包",
            f"将下载：{tag} · {(rel.get('zip') or {}).get('name', 'vodka-win64.zip')}\n"
            f"来源：{host}\n保存到：下载\\VODKA全量包\\{tag}\\，下载后按 SHA256SUMS.txt 校验。\n\n是否继续？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self._downloading = True
        self.fetch_button.setEnabled(False)
        self.download_button.setEnabled(False)
        self.official_progress.setValue(0)
        self.official_progress.setVisible(True)
        self.official_status.setText(f"正在下载 {tag} 全量包……")

        def task(ctx):
            return official.download_official_package(rel, log=ctx.write_log, progress=ctx.set_progress)

        def done(result):
            self._downloading = False
            self.fetch_button.setEnabled(True)
            self.download_button.setEnabled(bool(self.releases))
            self.official_progress.setValue(100)
            self.set_package(result["path"])
            self.official_status.setText(
                f"下载完成并通过 SHA256 校验：{result['tag']}（{result['size'] / 1048576:.1f} MB）已选中，可直接点“备份并覆盖更新”。")
            QMessageBox.information(
                self, "全量包下载完成",
                f"已下载并校验 SHA256：\n{result['path']}\n\n版本：{result['tag']}\nSHA256：{result['sha256']}\n\n已自动选中该全量包，可直接点“备份并覆盖更新”。",
            )

        def failed(message):
            self._downloading = False
            self.fetch_button.setEnabled(True)
            self.download_button.setEnabled(bool(self.releases))
            self.official_progress.setVisible(False)
            self.official_status.setText("下载失败：" + message)
            QMessageBox.warning(self, "下载全量包失败", message)

        worker = self.app.run_task(task, on_done=done, on_error=failed, busy_text=f"正在从官网下载 {tag} 全量包")
        worker.progress.connect(self.on_download_progress)

    def on_download_progress(self, value, text):
        self.official_progress.setValue(max(0, min(100, int(value))))
        if text:
            self.official_status.setText(text)

    def set_package(self, path):
        candidate = Path(path)
        check = backend.inspect_vodka_package(candidate)
        if check.get("ok") is False:
            self.package = None
            self.drop.set_file("尚未选择安装包")
            self.official_status.setText("未选中：" + check["reason"])
            self.app.deploy_page.append_log(f"VODKA 全量包预检未通过：{candidate} —— {check['reason']}")
            QMessageBox.warning(
                self, "这不是可用的 VODKA 全量包",
                f"{candidate.name}\n\n{check['reason']}\n\n"
                "支持官方 vodka-win64 与第三方分支（如 vodka-continued）全量包；"
                "压缩包同一层需保留 主程序.exe + 主程序-launcher.exe 两个文件"
                "（官方为 vodka.exe + vodka-launcher.exe，vodka-continued 为 vodka-continued.exe + vodka-continued-launcher.exe）。",
            )
            return
        self.package = candidate
        self.drop.set_file(str(self.package))
        self.app.deploy_page.append_log(f"VODKA 已选择更新包：{path}")
        if self.package.is_file():
            size_mb = self.package.stat().st_size / 1048576
            pair_text = ""
            if check.get("main") and check.get("launcher"):
                pair_text = f"：{check['main']} + {check['launcher']}"
            note = f"，已预检包含启动器文件{pair_text}" if check.get("ok") else "，" + str(check.get("reason") or "")
            self.official_status.setText(f"当前已选全量包：{self.package.name}（{size_mb:.1f} MB{note}）")

    def choose_package(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择 VODKA 全量包", str(Path.home() / "Desktop"), "VODKA 全量包 (*.zip *.7z *.rar)")
        if path:
            self.set_package(path)

    def start_update(self):
        if not self.package or not self.package.is_file():
            QMessageBox.warning(self, "缺少全量包", "请先拖入、选择全量包，或从官网版本列表下载一个。")
            return
        target = self.target.text()
        if not target:
            QMessageBox.warning(self, "缺少目录", "请选择原有的 VODKA 启动器目录。")
            return
        running = backend.vodka_running_processes()
        if running:
            QMessageBox.warning(
                self, "请先退出 VODKA",
                "检测到 VODKA 或启动器正在运行：" + "、".join(running) + "\n\n"
                "请先完全退出 VODKA 启动器和游戏，再点“备份并覆盖更新”。",
            )
            return
        answer = QMessageBox.question(
            self, "确认覆盖更新",
            f"将使用：{self.package.name}\n覆盖到：{target}\n\n更新前会备份所有被覆盖的文件，不删除存档、配置或缓存。请确认 VODKA 已关闭，是否继续？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        self.update_button.setEnabled(False)
        self.update_progress.setVisible(True)
        QSettings(ORG_NAME, APP_NAME).setValue("vault_target", target)

        def task(ctx):
            ctx.write_log("VODKA 更新：开始校验、备份并覆盖")
            return backend.vault_update(self.package, target, log=ctx.write_log)

        def done(result):
            self.update_progress.setVisible(False)
            self.update_button.setEnabled(True)
            self.notes.setPlainText(result["notes"])
            self.app.deploy_page.root_path = Path(result["root"])
            self.app.modifier_page.adopt_root(result["root"])
            self.app.runtime_page.set_root(result["root"])
            QMessageBox.information(self, "VODKA 更新完成", f"已更新到 {result['version']}\n\n备份位置：\n{result['backup']}\n\n更新内容已显示在当前页面。")

        def failed(message):
            self.update_progress.setVisible(False)
            self.update_button.setEnabled(True)
            self.app.deploy_page.append_log("VODKA 更新失败：" + message)
            QMessageBox.warning(
                self, "VODKA 更新未完成",
                "备份并覆盖更新没有执行完成：\n\n" + message +
                "\n\n本次未做任何修改；完整过程见“一键部署”页的部署日志。",
            )

        self.app.run_task(
            task, on_done=done, on_error=failed,
            busy_text="正在备份并更新 VODKA",
        )


class ModifierPage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.last_result = None
        self.kind = "menyoo"
        self.setAcceptDrops(True)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(7)
        root.addWidget(PageTitle(
            "修改器部署",
            "选择 Menyoo DX12、Kerosene（可从 GitHub 原仓库获取最新版），或用 Mod 压缩包部署工具拖入别人给的 Mod 包自动部署；官方 VODKA 与 Vodka Continued 等分支通用，不改游戏本体，旧文件先备份，重复的包自动跳过。",
        ))

        choices = QHBoxLayout()
        choices.setSpacing(12)
        self.kind_group = QButtonGroup(self)
        self.kind_group.setExclusive(True)
        self.kind_buttons = {}
        for kind, text, tip in (
            ("menyoo", "Menyoo DX12 v4.1.0  ·  刷车带预览图 / 简体中文", "Menyoo DX12 v4.1.0：刷车带预览图、简体中文界面，装入 VODKA 的 mods 文件夹"),
            ("kerosene", "Kerosene 0.14.5-alpha  ·  可以无限死眼", "Kerosene 0.14.5-alpha：剧情模式离线菜单，备注：可以无限死眼"),
            ("custom", "Mod 压缩包部署工具  ·  拖进来自动部署", "把别人给的 Mod 压缩包拖到软件任意位置，自动识别 Menyoo / Kerosene / 通用 Mod 并部署进 VODKA；重复的包自动跳过"),
        ):
            button = QPushButton(text)
            button.setCheckable(True)
            button.setProperty("modifierChoice", True)
            button.setCursor(Qt.PointingHandCursor)
            button.setMinimumHeight(40)
            button.setToolTip(tip)
            button.clicked.connect(lambda checked=False, k=kind: self.set_kind(k))
            self.kind_group.addButton(button)
            self.kind_buttons[kind] = button
            choices.addWidget(button, 1)
        root.addLayout(choices)

        hero = QFrame()
        hero.setObjectName("hero")
        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(24, 10, 24, 10)
        hero_text = QVBoxLayout()
        self.hero_title = QLabel("")
        self.hero_title.setObjectName("heroTitle")
        self.hero_subtitle = QLabel("")
        self.hero_subtitle.setObjectName("heroSubtitle")
        hero_text.addWidget(self.hero_title)
        hero_text.addWidget(self.hero_subtitle)
        self.start_button = QPushButton("开始部署修改器")
        self.start_button.setObjectName("heroButton")
        self.start_button.setMinimumSize(190, 44)
        self.start_button.clicked.connect(self.start_deploy)
        hero_layout.addLayout(hero_text, 1)
        hero_layout.addWidget(self.start_button)
        root.addWidget(hero)

        body = QHBoxLayout()
        body.setSpacing(16)
        config_card = Card()
        config = QVBoxLayout(config_card)
        config.setContentsMargins(18, 14, 18, 14)
        config.setSpacing(8)
        config_title = QLabel("部署设置")
        config_title.setObjectName("sectionTitle")
        config.addWidget(config_title)
        settings = QSettings(ORG_NAME, APP_NAME)
        self.target = PathRow("VODKA 目录")
        # 始终优先使用 VODKA 启动器所在文件夹；没有检测到时才退回上次记录的目录
        initial_target = backend.detect_existing_install() or str(settings.value("menyoo_target", "") or "")
        self.target.setText(initial_target)
        self.target.edit.editingFinished.connect(self.refresh_state)
        config.addWidget(self.target)

        find_row = QHBoxLayout()
        find_row.setContentsMargins(122, 0, 0, 0)
        find_row.setSpacing(10)
        self.find_button = QPushButton("自动查找 VODKA 目录")
        self.find_button.setProperty("secondary", True)
        self.find_button.clicked.connect(self.auto_find)
        find_hint = QLabel("自动定位 VODKA 启动器文件夹（配置 → 快捷方式 → 非系统盘 3 层；官方与 Vodka Continued 等分支都可识别）")
        find_hint.setObjectName("mutedSmall")
        find_hint.setWordWrap(True)
        find_row.addWidget(self.find_button)
        find_row.addWidget(find_hint, 1)
        config.addLayout(find_row)

        # ---- GitHub 原仓库更新（Menyoo / Kerosene）：标注原作者与原仓库地址
        self.source_box = QWidget()
        source_layout = QVBoxLayout(self.source_box)
        source_layout.setContentsMargins(0, 0, 0, 0)
        source_layout.setSpacing(6)
        self.source_label = QLabel("")
        self.source_label.setObjectName("muted")
        self.source_label.setWordWrap(True)
        self.source_label.setOpenExternalLinks(True)
        source_layout.addWidget(self.source_label)
        source_buttons = QHBoxLayout()
        source_buttons.setSpacing(10)
        self.check_update_button = QPushButton("检查 GitHub 更新")
        self.check_update_button.setProperty("secondary", True)
        self.check_update_button.clicked.connect(self.check_github_update)
        self.github_deploy_button = QPushButton("从 GitHub 获取最新版并部署")
        self.github_deploy_button.clicked.connect(self.start_github_deploy)
        self.open_repo_button = QPushButton("打开 GitHub 原仓库")
        self.open_repo_button.setProperty("secondary", True)
        self.open_repo_button.clicked.connect(self.open_source_repo)
        source_buttons.addWidget(self.check_update_button)
        source_buttons.addWidget(self.github_deploy_button)
        source_buttons.addWidget(self.open_repo_button)
        source_buttons.addStretch(1)
        source_layout.addLayout(source_buttons)
        self.source_status = QLabel("")
        self.source_status.setObjectName("mutedSmall")
        self.source_status.setWordWrap(True)
        source_layout.addWidget(self.source_status)
        config.addWidget(self.source_box)

        # ---- Menyoo DX12 专属选项
        self.menyoo_options = QWidget()
        mo = QVBoxLayout(self.menyoo_options)
        mo.setContentsMargins(0, 0, 0, 0)
        mo.setSpacing(10)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(10)
        mode_caption = QLabel("安装模式")
        mode_caption.setFixedWidth(112)
        mode_caption.setObjectName("fieldLabel")
        self.mode = QComboBox()
        for value, label in (
            ("both", "完整版：Trainer + Online Co-Op（推荐）"),
            ("trainer", "单人修改器：Trainer"),
            ("online", "联机合作：Online Co-Op"),
        ):
            self.mode.addItem(label, value)
        saved_mode = str(settings.value("menyoo_mode", menyoo.DEFAULT_MODE) or menyoo.DEFAULT_MODE)
        mode_index = self.mode.findData(saved_mode)
        if mode_index >= 0:
            self.mode.setCurrentIndex(mode_index)
        self.mode.currentIndexChanged.connect(self.update_mode_hint)
        mode_row.addWidget(mode_caption)
        mode_row.addWidget(self.mode, 1)
        mo.addLayout(mode_row)
        self.mode_hint = QLabel("")
        self.mode_hint.setObjectName("mutedSmall")
        self.mode_hint.setContentsMargins(122, 0, 0, 0)
        self.mode_hint.setWordWrap(True)
        mo.addWidget(self.mode_hint)
        self.chaos = QCheckBox("附带 Chaos & Fun Pack 混沌插件（可选，装入 mods\\menyooStuff\\plugins\\）")
        self.chaos.setChecked(str(settings.value("menyoo_chaos", "false")).lower() in ("true", "1"))
        mo.addWidget(self.chaos)
        info = QLabel(
            "只写入 <VODKA>\\mods\\：MenyooDX12.dll + menyooStuff\\（配置、8 国语言含简体中文、807 张预览图卡）。\n"
            "被覆盖的旧文件先移到 mods.bak-menyoo-<时间>；内容一致的文件自动跳过；不删除你额外加进 menyooStuff 的存档、截图和自建脚本。"
        )
        info.setObjectName("muted")
        info.setWordWrap(True)
        mo.addWidget(info)
        config.addWidget(self.menyoo_options)

        # ---- Kerosene 专属选项
        self.kerosene_options = QWidget()
        ko = QVBoxLayout(self.kerosene_options)
        ko.setContentsMargins(0, 0, 0, 0)
        ko.setSpacing(10)
        tags = QHBoxLayout()
        tags.setSpacing(8)
        note_pill = QLabel("备注：可以无限死眼")
        note_pill.setObjectName("tagPillAccent")
        key_pill = QLabel("呼出键 F4")
        key_pill.setObjectName("tagPill")
        count_pill = QLabel("245 个文件")
        count_pill.setObjectName("tagPill")
        tags.addWidget(note_pill)
        tags.addWidget(key_pill)
        tags.addWidget(count_pill)
        tags.addStretch(1)
        ko.addLayout(tags)
        kinfo = QLabel(
            "写入：xinput1_4.dll（VODKA 根目录，ViceHook 加载器）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（数据、主题、简体中文等语言包）。\n"
            "被覆盖或移走的旧文件先备份到 <VODKA>\\Kerosene-backup\\<时间>\\；内容一致的文件自动跳过；不动 Menyoo 的文件和你已有的设置、书签。"
        )
        kinfo.setObjectName("muted")
        kinfo.setWordWrap(True)
        ko.addWidget(kinfo)
        khint = QLabel("提示：VODKA / Vodka Continued 启动器的 Mods 开关无法开关 Kerosene（由根目录 xinput1_4.dll 加载 ViceHook）；不想用时把 VODKA 根目录的 xinput1_4.dll 改名即可。")
        khint.setObjectName("mutedSmall")
        khint.setWordWrap(True)
        ko.addWidget(khint)
        config.addWidget(self.kerosene_options)

        # ---- 自带修改器压缩包
        self.custom_options = QWidget()
        co = QVBoxLayout(self.custom_options)
        co.setContentsMargins(0, 0, 0, 0)
        co.setSpacing(8)
        self.mod_drop_zone = ModDropZone()
        self.mod_drop_zone.filesDropped.connect(self.handle_dropped_archives)
        co.addWidget(self.mod_drop_zone)
        doc_row = QHBoxLayout()
        doc_row.setSpacing(10)
        doc_label = QLabel(
            f"Mod 文档原作者：{MOD_DOC_AUTHOR}（抖音）\n"
            f"Mod 文档：<a href=\"{MOD_DOC_URL}\">{MOD_DOC_URL}</a>"
        )
        doc_label.setObjectName("muted")
        doc_label.setWordWrap(True)
        doc_label.setOpenExternalLinks(True)
        doc_row.addWidget(doc_label, 1)
        open_doc = QPushButton("打开 Mod 文档")
        open_doc.setProperty("secondary", True)
        open_doc.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(MOD_DOC_URL)))
        doc_row.addWidget(open_doc)
        co.addLayout(doc_row)
        self.custom_package = PathRow("Mod 压缩包", mode="file", filter_text="Mod 压缩包 (*.zip *.7z *.rar *.oiv)")
        self.custom_package.edit.setPlaceholderText("选择或把别人的 Mod 压缩包（ZIP / 7Z / RAR / OIV）拖到软件任意位置")
        self.custom_package.edit.setToolTip("别人给你的 Mod 压缩包（ZIP / 7Z / RAR / OIV）；拖进来会自动识别并部署。")
        self.custom_package.edit.textChanged.connect(self.refresh_state)
        co.addWidget(self.custom_package)
        cmode_row = QHBoxLayout()
        cmode_row.setSpacing(10)
        cmode_caption = QLabel("放置方式")
        cmode_caption.setFixedWidth(112)
        cmode_caption.setObjectName("fieldLabel")
        self.custom_mode = QComboBox()
        for value, label in (
            ("auto", "自动判断：有 mods\\ 文件夹按原结构；散文件放进 mods\\<压缩包名>\\"),
            ("root", "VODKA 根目录：保持压缩包内目录结构"),
            ("mods", "放进 mods\\<压缩包名>\\ 专用文件夹"),
        ):
            self.custom_mode.addItem(label, value)
        saved_custom_mode = str(settings.value("custom_mode", "auto") or "auto")
        mode_index = self.custom_mode.findData(saved_custom_mode)
        if mode_index >= 0:
            self.custom_mode.setCurrentIndex(mode_index)
        cmode_row.addWidget(cmode_caption)
        cmode_row.addWidget(self.custom_mode, 1)
        co.addLayout(cmode_row)
        cmod_hint = QLabel(
            "支持 ZIP / 7Z / RAR / OIV，可一次拖入多个：自动识别 Menyoo / Kerosene / 通用 Mod 并放到正确位置；"
            "与已部署修改器重复的包自动跳过，不重复部署；被覆盖的旧文件先备份，内容一致自动跳过，写入后逐文件校验 SHA256；"
            "拒绝覆盖 VODKA 主程序/启动器（官方与第三方分支，如 vodka-continued.exe / vodka-continued-launcher.exe）。"
        )
        cmod_hint.setObjectName("muted")
        cmod_hint.setWordWrap(True)
        co.addWidget(cmod_hint)
        config.addWidget(self.custom_options)
        body.addWidget(config_card, 3)

        info_card = Card()
        side = QVBoxLayout(info_card)
        side.setContentsMargins(18, 14, 18, 14)
        side.setSpacing(5)
        side_title = QLabel("安装内容与热键")
        side_title.setObjectName("sectionTitle")
        side.addWidget(side_title)

        self.menyoo_info = QWidget()
        mi = QVBoxLayout(self.menyoo_info)
        mi.setContentsMargins(0, 0, 0, 0)
        mi.setSpacing(5)
        for line_text in (
            "修改器：Menyoo DX12（内置 v4.1.0，可从 GitHub 更新到最新版）",
            "原作者：joeplenty",
            "GitHub 原仓库：https://github.com/joeplenty/menyoo-dx12",
            "位置：mods\\MenyooDX12.dll + mods\\menyooStuff\\",
            "呼出键：F4（游戏内 Settings 或 menyooConfig.ini 可改）",
            "F6 传送到路点 · Ctrl+F7 热重载配置 / 语言 / 脚本",
            "部署后：回到 VODKA / Vodka Continued 启动器刷新 Mods 列表并启用 MenyooDX12",
            "卸载：删除 mods\\MenyooDX12.dll 和 mods\\menyooStuff\\",
        ):
            label = QLabel(line_text)
            label.setObjectName("envText")
            label.setWordWrap(True)
            mi.addWidget(label)
        side.addWidget(self.menyoo_info)

        self.kerosene_info = QWidget()
        ki = QVBoxLayout(self.kerosene_info)
        ki.setContentsMargins(0, 0, 0, 0)
        ki.setSpacing(5)
        for line_text in (
            "修改器：Kerosene（内置 0.14.5-alpha，可从 GitHub 更新到最新版；剧情模式离线菜单）",
            "原作者：ACDevkit",
            "GitHub 原仓库：https://github.com/ACDevkit/Kerosene",
            "备注：可以无限死眼",
            "位置：xinput1_4.dll（根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\",
            "呼出键：F4 · F3 纯净录制 · F2 幽灵视角 · F11 穿墙 · F12 第一人称 · F1 Spooner",
            "语言：Settings → Language 选简体中文，重启游戏生效",
            "加载：VODKA / Vodka Continued 启动器的 Mods 开关对 Kerosene 无效（由根目录 xinput1_4.dll 启动 ViceHook）；不想用把 xinput1_4.dll 改名",
            "卸载：删 xinput1_4.dll、mods\\ViceHook.dll、mods\\Kerosene.asi、mods\\Kerosene\\",
        ):
            label = QLabel(line_text)
            label.setObjectName("envText")
            label.setWordWrap(True)
            ki.addWidget(label)
        side.addWidget(self.kerosene_info)

        self.custom_info = QWidget()
        ci = QVBoxLayout(self.custom_info)
        ci.setContentsMargins(0, 0, 0, 0)
        ci.setSpacing(5)
        for line_text in (
            "用途：别人丢来一个 Mod 压缩包（ZIP / 7Z / RAR / OIV），拖到软件任意位置即可自动部署进 VODKA，可一次拖多个。",
            f"Mod 文档原作者：{MOD_DOC_AUTHOR}（抖音）",
            f"Mod 文档：{MOD_DOC_URL}",
            "自动识别：Menyoo / Kerosene 上游包走专用部署，通用 Mod 按结构自动放置；与已部署修改器重复的包自动跳过。",
            "自动判断：压缩包里有 mods\\ 文件夹 → 按原结构部署到 VODKA 根目录（mods\\... 进 mods，根目录加载器留在根目录）。",
            "没有 mods\\ 文件夹的散文件或带包装文件夹 → 放进 mods\\<压缩包名>\\ 专用文件夹，不散落。",
            "备份：被覆盖的旧文件先移到 mods.bak-custom-<时间>\\，内容一致自动跳过；写入后逐文件校验 SHA256。",
            "保护：拒绝覆盖 VODKA 主程序/启动器（包括第三方分支），不删除其他修改器或存档；建议先关闭 VODKA。",
            "快捷：也可以直接把修改器压缩包拖进本页面，会自动切到自定义模式。",
        ):
            label = QLabel(line_text)
            label.setObjectName("envText")
            label.setWordWrap(True)
            ci.addWidget(label)
        side.addWidget(self.custom_info)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("separator")
        side.addWidget(line)
        self.state_label = QLabel("")
        self.state_label.setObjectName("envText")
        self.state_label.setWordWrap(True)
        side.addWidget(self.state_label)
        side.addStretch(1)
        body.addWidget(info_card, 2)
        root.addLayout(body)

        self.summary = QLabel("")
        self.summary.setObjectName("summaryBanner")
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)

        progress_row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress_text = QLabel("准备就绪")
        self.progress_text.setObjectName("mutedSmall")
        self.progress_text.setFixedWidth(200)
        progress_row.addWidget(self.progress, 1)
        progress_row.addWidget(self.progress_text)
        root.addLayout(progress_row)

        log_card = Card()
        log_layout = QVBoxLayout(log_card)
        log_layout.setContentsMargins(16, 8, 16, 8)
        log_header = QHBoxLayout()
        log_title = QLabel("部署日志")
        log_title.setObjectName("sectionTitle")
        clear = QPushButton("清空")
        clear.setProperty("textButton", True)
        clear.clicked.connect(lambda: self.log.clear())
        open_logs = QPushButton("打开报告目录")
        open_logs.setProperty("textButton", True)
        open_logs.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(app_data_dir() / "logs"))))
        log_header.addWidget(log_title)
        log_header.addStretch(1)
        log_header.addWidget(open_logs)
        log_header.addWidget(clear)
        log_layout.addLayout(log_header)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setPlaceholderText("修改器的比对、备份、写入和 SHA256 校验过程会显示在这里。")
        self.log.setFixedHeight(54)
        log_layout.addWidget(self.log)
        root.addWidget(log_card, 1)
        (app_data_dir() / "logs").mkdir(exist_ok=True)
        self.update_mode_hint()
        saved_custom_package = str(settings.value("custom_package", "") or "")
        if saved_custom_package:
            self.custom_package.setText(saved_custom_package)
        saved_kind = str(settings.value("modifier_kind", "menyoo") or "menyoo")
        self.set_kind(saved_kind if saved_kind in ("menyoo", "kerosene", "custom") else "menyoo", save=False)
        QTimer.singleShot(700, self.auto_find_if_needed)

    # ------------------------------------------------------------------ 修改器切换

    def default_subtitle(self):
        if self.kind == "kerosene":
            return "剧情模式菜单，备注：可以无限死眼；旧文件先备份到 Kerosene-backup，重复部署自动跳过"
        if self.kind == "custom":
            return "Mod 压缩包部署工具：拖进别人的 Mod ZIP/7Z/RAR，自动识别并部署进 VODKA；重复的包自动跳过，旧文件先备份"
        return "mods 文件夹模式：刷车带预览图、简体中文界面；旧文件先备份，重复部署自动跳过"

    def set_kind(self, kind, save=True):
        if kind not in ("menyoo", "kerosene", "custom"):
            kind = "menyoo"
        self.kind = kind
        for key, button in self.kind_buttons.items():
            button.setChecked(key == kind)
        self.menyoo_options.setVisible(kind == "menyoo")
        self.kerosene_options.setVisible(kind == "kerosene")
        self.custom_options.setVisible(kind == "custom")
        self.menyoo_info.setVisible(kind == "menyoo")
        self.kerosene_info.setVisible(kind == "kerosene")
        self.custom_info.setVisible(kind == "custom")
        self.source_box.setVisible(kind in ("menyoo", "kerosene"))
        self.refresh_source_label()
        if kind == "menyoo":
            self.hero_title.setText("Menyoo DX12 · 一键装进 VODKA")
            self.start_button.setText("部署 Menyoo DX12")
            summary = "已选择 Menyoo DX12：选择 VODKA 目录和安装模式后，点击右上角“部署 Menyoo DX12”。"
        elif kind == "kerosene":
            self.hero_title.setText("Kerosene · 一键装进 VODKA")
            self.start_button.setText("部署 Kerosene")
            summary = "已选择 Kerosene 0.14.5-alpha（备注：可以无限死眼）：确认 VODKA 目录后，点击右上角“部署 Kerosene”。"
        else:
            self.hero_title.setText("Mod 压缩包部署工具 · 拖进来自动部署")
            self.start_button.setText("自动部署 Mod 压缩包")
            summary = "已选择 Mod 压缩包部署工具：把 ZIP / 7Z / RAR / OIV 拖到软件任意位置即可自动部署；重复的修改器包会自动跳过。"
        self.hero_subtitle.setText(self.default_subtitle())
        self.set_summary(summary, False)
        self.progress.setValue(0)
        self.progress_text.setText("准备就绪")
        if save:
            QSettings(ORG_NAME, APP_NAME).setValue("modifier_kind", kind)
        self.refresh_state()

    def update_mode_hint(self):
        hints = {
            "both": "完整版：同时安装修改器（Trainer）与联机合作（Online Co-Op）组件，推荐。",
            "trainer": "单人修改器：只安装 Trainer 组件，文件更少。",
            "online": "联机合作：只安装 Online Co-Op 组件。",
        }
        self.mode_hint.setText(hints.get(self.mode.currentData(), ""))

    def refresh_state(self):
        target = self.target.text().strip()
        if not target:
            self.state_label.setText("当前状态：尚未选择 VODKA 目录")
            return
        if not menyoo.is_vodka_dir(target):
            self.state_label.setText("当前状态：该目录缺少 VODKA 主程序与启动器（官方或第三方分支成对文件）")
            return
        branch_text = vodka_layout.branch_display(target)
        pair = vodka_layout.expected_pair_names(target)
        if self.kind == "custom":
            package = self.custom_package.text().strip()
            package_text = f"已选压缩包：{Path(package).name}" if package else "尚未选择修改器压缩包"
            self.state_label.setText(
                f"目标：{branch_text}（{pair[0]} + {pair[1]}）\n"
                f"自定义压缩包模式 · {package_text}\n"
                "把 ZIP / 7Z / RAR / OIV 拖进页面或点“浏览”选择；部署时自动判断放置位置，旧文件先备份到 mods.bak-custom-<时间>。"
            )
            return
        root = Path(target)
        menyoo_here = menyoo.is_installed(root)
        kstate = kerosene.inspect_target(root)
        menyoo_version = menyoo.installed_version(root) if menyoo_here else ""
        menyoo_text = f"Menyoo：已安装 v{menyoo_version}" if menyoo_version else ("Menyoo：已安装" if menyoo_here else "Menyoo：未安装")
        if kstate["installed"]:
            ver = kstate["version"] or kerosene.KEROSENE_VERSION
            kerosene_text = f"Kerosene：已安装 v{ver}"
        else:
            kerosene_text = "Kerosene：未安装"
        lines = [f"目标：{branch_text}（{pair[0]} + {pair[1]}）", f"{menyoo_text} · {kerosene_text}"]
        if kstate["loader_foreign"]:
            lines.append("xinput1_4.dll：已有其他模组/加载器的文件，部署时会先备份再替换")
        elif kstate["loader_present"] and not kstate["installed"]:
            lines.append("xinput1_4.dll：已有 ViceHook 加载器，部署会补齐其余文件")
        if kstate["stray"]:
            lines.append(f"发现 {len(kstate['stray'])} 个放错位置或重复的 Kerosene 文件，部署时会移走")
        if menyoo_here and kstate["installed"]:
            lines.append("注意：都用 F4 呼出，同时装易冲突；建议只留一个或改键")
        if vodka_layout.branch_tag(target) != "VODKA":
            lines.append(f"分支提示：{branch_text} 的 Mods 页可启用/停用 MenyooDX12；Kerosene 由根目录 xinput1_4.dll 加载，不受 Mods 开关控制")
        self.state_label.setText("\n".join(lines))

    def set_target(self, path):
        if path:
            self.target.setText(os.path.normpath(str(path)))
        self.refresh_state()

    def adopt_root(self, path):
        if path and not menyoo.is_vodka_dir(self.target.text().strip()):
            self.set_target(path)

    def append_log(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log.appendPlainText(f"[{stamp}] {text}")

    def set_progress(self, value, text):
        self.progress.setValue(value)
        self.progress_text.setText(text)

    def auto_find_if_needed(self):
        # 启动后在后台定位 VODKA 启动器所在文件夹，找到后直接使用启动器目录
        self.auto_find(silent=True)

    def auto_find(self, silent=False):
        self.find_button.setEnabled(False)
        if not silent:
            self.append_log("正在自动查找 VODKA 启动器文件夹……")

        def task(ctx):
            return menyoo.detect_vodka_dir()

        def done(path):
            self.find_button.setEnabled(True)
            if path:
                previous = os.path.normpath(self.target.text().strip()) if self.target.text().strip() else ""
                changed = previous.lower() != os.path.normpath(str(path)).lower()
                self.set_target(path)
                QSettings(ORG_NAME, APP_NAME).setValue("menyoo_target", str(path))
                if changed:
                    branch = vodka_layout.branch_display(path)
                    self.append_log(f"已定位 VODKA 启动器文件夹（{branch}）：修改器将部署到 {path}")
            else:
                self.refresh_state()
                self.append_log("未自动找到 VODKA 启动器文件夹，请手动选择包含主程序与启动器（如 vodka.exe / vodka-continued.exe）的文件夹。")
                if not silent:
                    QMessageBox.information(self, "未找到 VODKA 目录", "没有自动找到 VODKA 安装目录。\n请点击“浏览”手动选择包含 VODKA 主程序与启动器（官方 vodka.exe + vodka-launcher.exe，或第三方分支如 vodka-continued.exe + vodka-continued-launcher.exe）的文件夹。")

        def failed(message):
            self.find_button.setEnabled(True)
            if not silent:
                self.append_log("自动查找失败：" + message)

        worker = self.app.run_task(task, on_done=done, on_error=failed,
                                   busy_text="正在查找 VODKA 启动器文件夹", log_to_deploy=False)
        worker.log.connect(self.append_log)


    # ------------------------------------------------------------------ GitHub 原仓库更新

    def refresh_source_label(self):
        if self.kind not in ("menyoo", "kerosene"):
            return
        source = modifier_updates.SOURCES[self.kind]
        embedded = menyoo.MENYOO_VERSION if self.kind == "menyoo" else kerosene.KEROSENE_VERSION
        self.source_label.setText(
            f"原作者：{source['author']} · GitHub 原仓库："
            f"<a href=\"{source['repo_url']}\">{source['repo_url']}</a>\n"
            f"内置离线版本 v{embedded}；点“从 GitHub 获取最新版并部署”会从原仓库下载最新更新包，校验后部署到 VODKA 目录。"
        )
        if not self.source_status.text():
            self.source_status.setText("GitHub 最新版：尚未检查")

    def open_source_repo(self):
        if self.kind in modifier_updates.SOURCES:
            QDesktopServices.openUrl(QUrl(modifier_updates.SOURCES[self.kind]["repo_url"]))

    def _embedded_version(self):
        return menyoo.MENYOO_VERSION if self.kind == "menyoo" else kerosene.KEROSENE_VERSION

    def _installed_version(self):
        target = self.target.text().strip()
        if self.kind == "menyoo":
            return menyoo.installed_version(target)
        if self.kind == "kerosene":
            return kerosene.installed_version(target)
        return ""

    def check_github_update(self):
        kind = self.kind
        if kind not in ("menyoo", "kerosene"):
            return
        source = modifier_updates.SOURCES[kind]
        self.check_update_button.setEnabled(False)
        self.github_deploy_button.setEnabled(False)
        self.source_status.setText("正在查询 GitHub 原仓库最新版……")
        self.append_log(f"正在查询 {source['name']} GitHub 原仓库最新版：{source['repo_url']}")

        def task(ctx):
            return modifier_updates.fetch_latest(kind)

        def done(release):
            self.check_update_button.setEnabled(True)
            self.github_deploy_button.setEnabled(True)
            embedded = self._embedded_version()
            installed = self._installed_version()
            current = installed or embedded
            newer = backend.parse_version(release["version"]) > backend.parse_version(current)
            self.source_status.setText(
                f"GitHub 最新版：{release['tag']}（{str(release['published_at'])[:10]}） · "
                f"内置 v{embedded}" + (f" · 已部署 v{installed}" if installed else "")
                + (" · 有新版本可更新" if newer else " · 已是最新")
            )
            self.append_log(f"{release['name']} GitHub 最新版：{release['tag']}（原作者 {release['author']}）")
            dialog = ReleaseNotesDialog(
                release, parent=self,
                on_deploy=(lambda: self.start_github_deploy(release)) if newer else None,
            )
            dialog.exec()

        def failed(message):
            self.check_update_button.setEnabled(True)
            self.github_deploy_button.setEnabled(True)
            self.source_status.setText("检查 GitHub 更新失败：" + message)
            self.append_log("检查 GitHub 更新失败：" + message)

        worker = self.app.run_task(task, on_done=done, on_error=failed,
                                   busy_text="正在查询 GitHub 原仓库最新版", log_to_deploy=False)
        worker.log.connect(self.append_log)

    def start_github_deploy(self, release=None):
        kind = self.kind
        if kind not in ("menyoo", "kerosene"):
            return
        target = self.target.text().strip()
        if not target or not Path(target).is_dir() or not menyoo.is_vodka_dir(target):
            QMessageBox.warning(self, "不是 VODKA 目录", "请先选择 VODKA 安装目录（包含主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe），再从 GitHub 获取最新版部署。")
            return
        source = modifier_updates.SOURCES[kind]
        version_text = f"最新版 {release['tag']}" if release else "最新版"
        message = (
            f"将从 GitHub 原仓库获取 {source['name']} {version_text} 并部署到：\n{target}\n\n"
            f"原作者：{source['author']}\nGitHub 原仓库：{source['repo_url']}\n\n"
            "下载后会按原仓库 SHA256SUMS 校验，旧文件先备份，重复文件自动跳过；"
            "更新完成后会弹出窗口显示本次更新内容。建议先关闭 VODKA。是否继续？"
        )
        if QMessageBox.question(self, f"确认从 GitHub 更新 {source['name']}", message,
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        mode = self.mode.currentData() if kind == "menyoo" else menyoo.DEFAULT_MODE
        with_chaos = self.chaos.isChecked() if kind == "menyoo" else False
        if kind == "menyoo":
            settings = QSettings(ORG_NAME, APP_NAME)
            settings.setValue("menyoo_mode", mode)
            settings.setValue("menyoo_chaos", "true" if with_chaos else "false")
        self._begin_deploy(f"正在从 GitHub 获取 {source['name']} 最新版并部署……",
                           f"正在更新 {source['name']}")
        cache_root = app_data_dir() / "modifier-updates"

        def task(ctx):
            return modifier_updates.update_and_deploy(
                kind, target, cache_root, mode=mode, with_chaos=with_chaos,
                log=ctx.write_log, progress=ctx.set_progress,
            )

        def done(result):
            self.last_result = result
            self._finish_deploy_ui()
            self.show_result(result)
            self.refresh_state()
            report_path = self.write_report(result)
            self.append_log(f"部署报告：{report_path}")
            release_info = result.get("release") or {}
            self.source_status.setText(
                f"GitHub 最新版：{release_info.get('tag', '')} · 已部署 v{result.get('version', '')}"
            )
            # 每次更新后弹出窗口，显示本次更新了什么内容
            ReleaseNotesDialog(release_info, result=result, parent=self).exec()

        def failed(message):
            self._finish_deploy_ui()
            self.set_summary("GitHub 更新未完成：" + message, False)
            self.source_status.setText("GitHub 更新失败：" + message)

        worker = self.app.run_task(task, on_done=done, on_error=failed,
                                   busy_text=f"正在更新 {source['name']}", log_to_deploy=False)
        worker.log.connect(self.append_log)
        worker.progress.connect(self.set_progress)

    # ------------------------------------------------------------------ Mod 压缩包拖入自动部署

    def handle_dropped_archives(self, paths):
        archives = []
        seen = set()
        for path in paths or []:
            candidate = Path(path)
            if candidate.suffix.lower() not in custom_mod.SUPPORTED_SUFFIXES or not candidate.is_file():
                continue
            key = str(candidate.resolve()).lower()
            if key in seen:
                continue
            seen.add(key)
            archives.append(str(candidate))
        if not archives:
            return
        self.set_kind("custom")
        self.custom_package.setText(os.path.normpath(archives[0]))
        if hasattr(self, "mod_drop_zone"):
            self.mod_drop_zone.file_label.setText("、".join(Path(path).name for path in archives))
        self.append_log(f"已拖入 {len(archives)} 个 Mod 压缩包，开始自动部署。")
        self.start_mod_archives(archives)

    # ------------------------------------------------------------------ 部署入口

    def dragEnterEvent(self, event):
        try:
            urls = event.mimeData().urls()
        except Exception:
            urls = []
        if any(url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in custom_mod.SUPPORTED_SUFFIXES for url in urls):
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [
            url.toLocalFile() for url in event.mimeData().urls()
            if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in custom_mod.SUPPORTED_SUFFIXES
        ]
        if paths:
            event.acceptProposedAction()
            self.handle_dropped_archives(paths)

    def start_deploy(self):
        target = self.target.text().strip()
        if not target or not Path(target).is_dir():
            QMessageBox.warning(self, "路径无效", "请选择 VODKA 安装目录（包含主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe）。")
            return
        if not menyoo.is_vodka_dir(target):
            QMessageBox.warning(self, "不是 VODKA 目录", "所选目录缺少 VODKA 主程序与启动器（官方或第三方分支成对文件），请重新选择 VODKA 安装目录。")
            return
        if self.kind == "kerosene":
            self.start_kerosene(target)
        elif self.kind == "custom":
            self.start_custom(target)
        else:
            self.start_menyoo(target)

    def _begin_deploy(self, summary_text, busy_text):
        self.progress.setValue(0)
        self.progress_text.setText("准备部署")
        self.start_button.setEnabled(False)
        self.find_button.setEnabled(False)
        self.check_update_button.setEnabled(False)
        self.github_deploy_button.setEnabled(False)
        self.hero_subtitle.setText("部署进行中，请勿关闭软件")
        self.set_summary(summary_text, False)
        settings = QSettings(ORG_NAME, APP_NAME)
        settings.setValue("menyoo_target", self.target.text().strip())
        settings.setValue("modifier_kind", self.kind)

    def _finish_deploy_ui(self):
        self.start_button.setEnabled(True)
        self.find_button.setEnabled(True)
        self.check_update_button.setEnabled(True)
        self.github_deploy_button.setEnabled(True)
        self.hero_subtitle.setText(self.default_subtitle())

    def start_menyoo(self, target):
        if not menyoo.payload_available():
            QMessageBox.warning(self, "资源缺失", "内置 Menyoo 修改器载荷缺失，请重新获取完整软件。")
            return
        mode = self.mode.currentData()
        with_chaos = self.chaos.isChecked()
        extra = "\n附带：Chaos & Fun Pack 混沌插件" if with_chaos else ""
        message = (
            f"将把 Menyoo DX12 v{menyoo.MENYOO_VERSION}（{menyoo.mode_label(mode)}）部署到：\n{target}\n{extra}\n\n"
            "只写入 mods\\ 目录；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>，不删除其他文件。\n建议先关闭 VODKA。是否继续？"
        )
        if QMessageBox.question(self, "确认部署 Menyoo 修改器", message, QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        settings = QSettings(ORG_NAME, APP_NAME)
        settings.setValue("menyoo_mode", mode)
        settings.setValue("menyoo_chaos", "true" if with_chaos else "false")
        self._begin_deploy("正在部署 Menyoo 修改器……", "正在部署 Menyoo 修改器")

        def task(ctx):
            ctx.write_log("Menyoo 部署：开始比对、备份、写入并校验")
            return menyoo.deploy(target, mode=mode, with_chaos=with_chaos, log=ctx.write_log, progress=ctx.set_progress)

        def done(result):
            self.last_result = result
            self._finish_deploy_ui()
            self.show_result(result)
            self.refresh_state()
            report_path = self.write_report(result)
            self.append_log(f"部署报告：{report_path}")
            if result["status"] == "latest":
                QMessageBox.information(
                    self, "Menyoo 已是最新",
                    f"全部 {result['total']} 个文件与部署包一致，未改动任何文件。\n\n呼出键：{result['open_key']}\n部署报告：{report_path}",
                )
            else:
                backup_line = f"\n旧文件备份：{result['backup']}" if result["backup"] else ""
                QMessageBox.information(
                    self, "Menyoo 修改器部署完成",
                    f"已安装 {result['total']} 个文件（新增 {result['new']}，覆盖 {result['overwritten']}，跳过 {result['skipped']}）\n"
                    f"位置：{result['mods']}{backup_line}\n\n"
                    f"回到 VODKA 启动器刷新 Mods 列表并启用 MenyooDX12，再进游戏按 {result['open_key']} 呼出。\n部署报告：{report_path}",
                )

        def failed(message):
            self._finish_deploy_ui()
            self.set_summary("部署未完成：" + message, False)

        worker = self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在部署 Menyoo 修改器")
        worker.log.connect(self.append_log)
        worker.progress.connect(self.set_progress)

    def start_kerosene(self, target):
        if not kerosene.payload_available():
            QMessageBox.warning(self, "资源缺失", "内置 Kerosene 修改器载荷缺失，请重新获取完整软件。")
            return
        state = kerosene.inspect_target(target)
        lines = [
            f"将把 Kerosene {kerosene.KEROSENE_VERSION}（备注：{kerosene.NOTE}）部署到：",
            target,
            "",
            "写入：xinput1_4.dll（VODKA 根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）",
        ]
        if state["loader_foreign"]:
            lines += ["", "注意：检测到已有其他模组的 xinput1_4.dll，继续会先备份旧文件再替换，可能影响该模组。"]
        if state["menyoo_installed"]:
            lines += ["", "注意：当前已安装 Menyoo，两者默认都用 F4 呼出，可能互相干扰；建议只保留一个或改键。"]
        lines += ["", "被覆盖的旧文件先备份到 Kerosene-backup\\<时间>\\；不动 Menyoo 的文件。建议先关闭 VODKA。是否继续？"]
        if QMessageBox.question(self, "确认部署 Kerosene 修改器", "\n".join(lines), QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        self._begin_deploy("正在部署 Kerosene 修改器……", "正在部署 Kerosene 修改器")

        def task(ctx):
            ctx.write_log("Kerosene 部署：开始比对、备份、写入并校验")
            return kerosene.deploy(target, log=ctx.write_log, progress=ctx.set_progress)

        def done(result):
            self.last_result = result
            self._finish_deploy_ui()
            self.show_result(result)
            self.refresh_state()
            report_path = self.write_report(result)
            self.append_log(f"部署报告：{report_path}")
            if result["status"] == "latest":
                QMessageBox.information(
                    self, "Kerosene 已是最新",
                    f"全部 {result['total']} 个文件与部署包一致，未改动任何文件。\n\n呼出键：{result['menu_key']}　备注：{result['note']}\n部署报告：{report_path}",
                )
            else:
                backup_line = f"\n旧文件备份：{result['backup']}" if result["backup"] else ""
                moved_line = f"，移走重复/错位 {result['moved']} 个" if result["moved"] else ""
                foreign_line = "\n注意：原来的 xinput1_4.dll 不是 ViceHook 加载器，已备份后替换。" if result["loader_foreign_replaced"] else ""
                QMessageBox.information(
                    self, "Kerosene 修改器部署完成",
                    f"已安装 {result['total']} 个文件（新增 {result['new']}，覆盖 {result['overwritten']}，跳过 {result['skipped']}{moved_line}）\n"
                    f"位置：{result['root']}{backup_line}{foreign_line}\n\n"
                    f"回到 VODKA 启动器点 Play 进游戏，按 {result['menu_key']} 呼出菜单；备注：{result['note']}。\n部署报告：{report_path}",
                )

        def failed(message):
            self._finish_deploy_ui()
            self.set_summary("部署未完成：" + message, False)

        worker = self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在部署 Kerosene 修改器")
        worker.log.connect(self.append_log)
        worker.progress.connect(self.set_progress)

    def start_custom(self, target):
        package_text = self.custom_package.text().strip()
        if not package_text:
            QMessageBox.warning(self, "缺少 Mod 压缩包", "请先把 Mod 压缩包（ZIP / 7Z / RAR / OIV）拖到软件任意位置，或点“浏览”选择。")
            return
        package = Path(package_text)
        if not package.is_file():
            QMessageBox.warning(self, "压缩包不存在", f"找不到 Mod 压缩包：\n{package}")
            return
        if package.suffix.lower() not in custom_mod.SUPPORTED_SUFFIXES:
            QMessageBox.warning(self, "格式不支持", "Mod 部署工具只支持 ZIP / 7Z / RAR / OIV 压缩包。")
            return
        self.start_mod_archives([str(package)], target=target)

    def start_mod_archives(self, packages, target=None):
        """Mod 压缩包部署工具：自动识别每个包并依次自动部署，重复的修改器包跳过。"""
        target = (target or self.target.text().strip())
        if not target or not Path(target).is_dir() or not menyoo.is_vodka_dir(target):
            QMessageBox.warning(
                self, "不是 VODKA 目录",
                "Mod 压缩包已收到，但还没有有效的 VODKA 目录。\n"
                "请先点“自动查找 VODKA 目录”或“浏览”选择包含主程序与启动器的文件夹，再点“自动部署 Mod 压缩包”。",
            )
            self.refresh_state()
            return
        # 同一个包拖入多次只部署一次
        unique = []
        seen = set()
        for package in packages:
            key = str(Path(package).resolve()).lower()
            if key not in seen:
                seen.add(key)
                unique.append(str(package))
        detected_lines = []
        for package in unique:
            detected = modifier_updates.detect_archive_kind(package)
            detected_lines.append(f"· {Path(package).name}（{detected['label']}）")
        custom_mode = self.custom_mode.currentData()
        mode_label = custom_mod.MODES.get(custom_mode, custom_mod.MODES["auto"])
        message = (
            f"将自动部署 {len(unique)} 个 Mod 压缩包到：\n{target}\n\n"
            + "\n".join(detected_lines)
            + f"\n\n通用 Mod 放置方式：{mode_label}\n"
            "Menyoo / Kerosene 包走专用部署；与已部署修改器重复的包自动跳过，不重复部署；"
            "被覆盖的旧文件先备份，不删除其他文件；拒绝覆盖 VODKA 主程序。\n"
            f"Mod 文档原作者：{MOD_DOC_AUTHOR}（抖音）{MOD_DOC_URL}\n"
            "建议先关闭 VODKA。是否开始自动部署？"
        )
        if QMessageBox.question(self, "确认自动部署 Mod 压缩包", message,
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            self.append_log("已取消 Mod 自动部署。")
            return
        settings = QSettings(ORG_NAME, APP_NAME)
        settings.setValue("custom_package", unique[0])
        settings.setValue("custom_mode", custom_mode)
        mode = self.mode.currentData()
        with_chaos = self.chaos.isChecked()
        self._begin_deploy("正在自动部署 Mod 压缩包……", "正在自动部署 Mod 压缩包")

        def task(ctx):
            results = []
            total = len(unique)
            for index, package in enumerate(unique):
                ctx.write_log(f"Mod 自动部署（{index + 1}/{total}）：{Path(package).name}")
                base = int(index * 100 / total)
                span = max(1, int(100 / total))
                result = modifier_updates.deploy_archive(
                    package, target, mode=mode, with_chaos=with_chaos,
                    custom_mode=custom_mode, log=ctx.write_log,
                    progress=lambda value, text, b=base, sp=span: ctx.set_progress(
                        b + int(value * sp / 100), text),
                )
                result["package_name"] = Path(package).name
                results.append(result)
            return results

        def done(results):
            self._finish_deploy_ui()
            self.refresh_state()
            lines = []
            for result in results:
                self.last_result = result
                self.show_result(result)
                report_path = self.write_report(result)
                self.append_log(f"部署报告：{report_path}")
                name = result.get("package_name") or result.get("name") or result.get("modifier", "Mod")
                if result.get("duplicate_skipped"):
                    lines.append(f"· {name}：与已部署修改器重复，已跳过")
                elif result["status"] == "latest":
                    lines.append(f"· {name}：已是最新，未改动")
                else:
                    lines.append(
                        f"· {name}：部署完成（新增 {result['new']}，覆盖 {result['overwritten']}，"
                        f"跳过 {result['skipped']}）"
                    )
            QMessageBox.information(
                self, "Mod 自动部署完成",
                "\n".join(lines)
                + f"\n\n回到 VODKA 启动器刷新 Mods 列表并启用需要的 Mod。\n"
                f"Mod 文档原作者：{MOD_DOC_AUTHOR}（抖音）\n{MOD_DOC_URL}",
            )

        def failed(message):
            self._finish_deploy_ui()
            self.set_summary("Mod 自动部署未完成：" + message, False)

        worker = self.app.run_task(task, on_done=done, on_error=failed,
                                   busy_text="正在自动部署 Mod 压缩包", log_to_deploy=False)
        worker.log.connect(self.append_log)
        worker.progress.connect(self.set_progress)
    # ------------------------------------------------------------------ 结果展示与报告

    def set_summary(self, text, ok):
        self.summary.setText(text)
        self.summary.setProperty("ok", ok)
        self.summary.style().unpolish(self.summary)
        self.summary.style().polish(self.summary)

    def show_result(self, result):
        branch = result.get("branch") or ""
        tag = result.get("branch_tag", "VODKA")
        launcher = branch if (branch and tag != "VODKA") else "VODKA"
        label = f"（{launcher}）" if launcher != "VODKA" else ""
        if result.get("modifier") == "custom":
            if result["status"] == "latest":
                text = f"自定义修改器已是最新{label}：全部 {result['total']} 个文件与压缩包内容一致，未改动任何文件。"
                self.progress_text.setText("已是最新")
            else:
                backup = f"；旧文件已备份到 {Path(result['backup']).name}" if result["backup"] else ""
                text = (f"部署完成{label}：{result['name']}，共 {result['total']} 个文件（新增 {result['new']}，覆盖 {result['overwritten']}，"
                        f"跳过 {result['skipped']}），放置：{result['placement']}{backup}。")
                self.progress_text.setText("部署完成")
            self.set_summary(text, True)
            self.progress.setValue(100)
            return
        if result.get("modifier") == "kerosene":
            if result["status"] == "latest":
                text = (f"Kerosene 已是最新{label}：全部 {result['total']} 个文件与部署包一致，未改动任何文件。"
                        f"呼出键 {result['menu_key']}；回到 {launcher} 启动器进游戏即可。")
            else:
                backup = f"；旧文件已备份到 {Path(result['backup']).name}" if result["backup"] else ""
                moved = f"，移走重复/错位 {result['moved']} 个" if result["moved"] else ""
                text = (f"部署完成{label}：Kerosene {result['version']}（备注：{result['note']}），共 {result['total']} 个文件（新增 {result['new']}，"
                        f"覆盖 {result['overwritten']}，跳过 {result['skipped']}{moved}）{backup}。呼出键 {result['menu_key']}；回到 {launcher} 启动器点 Play 进游戏。")
            self.progress_text.setText("部署完成" if result["status"] == "installed" else "已是最新")
        else:
            if result["status"] == "latest":
                text = (f"Menyoo 已是最新{label}：全部 {result['total']} 个文件与部署包一致，未改动任何文件。"
                        f"呼出键 {result['open_key']}；回到 {launcher} 启动器刷新 Mods 列表即可。")
            else:
                backup = f"；旧文件已备份到 {Path(result['backup']).name}" if result["backup"] else ""
                chaos = "，含 Chaos 插件" if result["with_chaos"] else ""
                text = (f"部署完成{label}：{result['mode_label']}，共 {result['total']} 个文件（新增 {result['new']}，覆盖 {result['overwritten']}，"
                        f"跳过 {result['skipped']}{chaos}）{backup}。呼出键 {result['open_key']}；回到 {launcher} 启动器刷新 Mods 列表并启用 MenyooDX12。")
            self.progress_text.setText("部署完成" if result["status"] == "installed" else "已是最新")
        self.set_summary(text, True)
        self.progress.setValue(100)

    def write_report(self, result):
        log_dir = app_data_dir() / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        is_custom = result.get("modifier") == "custom"
        is_kerosene = result.get("modifier") == "kerosene"
        prefix = "自定义修改器" if is_custom else ("Kerosene" if is_kerosene else "Menyoo")
        path = log_dir / f"{prefix}部署-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
        if is_custom:
            title = f"自定义修改器部署报告：{result.get('name', '')}"
            detail = [
                f"压缩包：{result.get('name', '')}",
                f"放置方式：{result.get('placement', '')}（{result.get('mode_label', '')}）",
                f"文件：共 {result['total']}，新增 {result['new']}，覆盖 {result['overwritten']}，跳过 {result['skipped']}",
                f"旧文件备份：{result['backup'] or '无'}",
                "文件清单（前 30 个）：" + ("、".join(result.get("files", [])) or "无"),
            ]
        elif is_kerosene:
            title = f"Kerosene {result.get('version', '')} 修改器部署报告"
            detail = [
                f"模式：Kerosene {result['version']}（备注：{result['note']}）",
                f"文件：共 {result['total']}，新增 {result['new']}，覆盖 {result['overwritten']}，跳过 {result['skipped']}，移走重复/错位 {result['moved']}",
                f"旧文件备份：{result['backup'] or '无'}",
                f"呼出键：{result['menu_key']}（F3 纯净录制，F2 幽灵视角，F11 穿墙，F12 第一人称，F1 Spooner）",
            ]
        else:
            title = f"Menyoo DX12 v{result.get('version', '')} 修改器部署报告"
            detail = [
                f"安装位置：{result['mods']}",
                f"模式：{result['mode_label']}",
                f"Chaos 插件：{'是' if result['with_chaos'] else '否'}",
                f"文件：共 {result['total']}，新增 {result['new']}，覆盖 {result['overwritten']}，跳过 {result['skipped']}",
                f"旧文件备份：{result['backup'] or '无'}",
                f"呼出键：{result['open_key']}（F6 传送路点，Ctrl+F7 热重载）",
            ]
        credit = []
        if is_custom:
            credit = [f"Mod 文档原作者：{MOD_DOC_AUTHOR}（抖音）", f"Mod 文档：{MOD_DOC_URL}"]
        elif is_kerosene:
            credit = ["原作者：ACDevkit", "GitHub 原仓库：https://github.com/ACDevkit/Kerosene"]
        else:
            credit = ["原作者：joeplenty", "GitHub 原仓库：https://github.com/joeplenty/menyoo-dx12"]
        if result.get("release"):
            credit.append(f"GitHub 发布：{result['release'].get('tag', '')} {result['release'].get('html_url', '')}")
        lines = [
            title,
            *credit,
            f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"结果：{'已是最新，未改动' if result['status'] == 'latest' else '部署完成'}",
            f"VODKA 目录：{result['root']}（{result.get('branch', vodka_layout.branch_display(result['root']))}）",
            *detail,
            "",
            "部署日志：",
            self.log.toPlainText(),
        ]
        path.write_text("\n".join(lines), encoding="utf-8")
        return path


class RuntimePage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.report = None
        self.last_repair = None
        self._busy = False
        self._locating = False
        self._auto_located = False
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)
        root.addWidget(PageTitle(
            "运行库检查与修复",
            "按当前 VODKA 包内官方清单逐项核验文件与 SHA256，并检查系统组件；缺失或校验不符可一键修复（官方与 Vodka Continued 等分支通用）。",
        ))
        card = Card()
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        self.root_row = PathRow("VODKA 目录")
        detected = backend.detect_existing_install()
        self.root_row.setText(str(detected or ""))
        self.root_row.edit.editingFinished.connect(self._update_root_status)
        lay.addWidget(self.root_row)

        find_row = QHBoxLayout()
        find_row.setContentsMargins(122, 0, 0, 0)
        find_row.setSpacing(10)
        self.find_button = QPushButton("自动查找 VODKA 目录")
        self.find_button.setProperty("secondary", True)
        self.find_button.clicked.connect(lambda: self.auto_locate(silent=False))
        self.locate_status = QLabel("进入本页后自动扫描所有磁盘，与一键部署寻找文件夹同一流程（最新全量包 → 已解压的 VODKA 目录 → 启动器配置 / 快捷方式 / 非系统盘）")
        self.locate_status.setObjectName("mutedSmall")
        self.locate_status.setWordWrap(True)
        find_row.addWidget(self.find_button)
        find_row.addWidget(self.locate_status, 1)
        lay.addLayout(find_row)

        self.root_status = QLabel("")
        self.root_status.setObjectName("mutedSmall")
        self.root_status.setContentsMargins(122, 0, 0, 0)
        self.root_status.setWordWrap(True)
        lay.addWidget(self.root_status)

        options = QHBoxLayout()
        self.optional = QCheckBox("同时检查可选组件（DLSS RR、Late Warp、INT8）")
        self.check_button = QPushButton("开始检查")
        self.check_button.clicked.connect(self.start_check)
        self.repair_button = QPushButton("一键修复")
        self.repair_button.setToolTip("修复缺失或校验不符的运行库文件：先用内置离线运行库包重装并校验 SHA256，必要时联网按当前清单补齐；VC++ / WebView2 缺失时下载微软官方安装包并静默安装")
        self.repair_button.clicked.connect(self.start_repair)
        self.export_button = QPushButton("导出检查报告")
        self.export_button.setProperty("secondary", True)
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_current)
        options.addWidget(self.optional)
        options.addStretch(1)
        options.addWidget(self.export_button)
        options.addWidget(self.check_button)
        options.addWidget(self.repair_button)
        lay.addLayout(options)
        self.status_label = QLabel("准备就绪")
        self.status_label.setObjectName("mutedSmall")
        self.status_label.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.status_label)
        root.addWidget(card)
        self.summary = QLabel("尚未检查")
        self.summary.setObjectName("summaryBanner")
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["状态", "组件", "说明"])
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setSelectionMode(QAbstractItemView.NoSelection)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.header().setSectionResizeMode(2, QHeaderView.Stretch)
        root.addWidget(self.tree, 1)
        self._update_root_status()
        # 自动检索在进入本页时触发（MainWindow.navigate），与一键部署扫描互不抢占

    def _set_busy(self, busy):
        self._busy = bool(busy)
        self.check_button.setEnabled(not busy)
        self.repair_button.setEnabled(not busy)
        self.find_button.setEnabled(not busy and not self._locating)
        self.optional.setEnabled(not busy)

    def _update_root_status(self):
        text = self.root_row.text().strip()
        if not text:
            self.root_status.setText("")
            return
        target = Path(text)
        if target.is_dir() and vodka_layout.is_vodka_dir(target):
            pair = vodka_layout.expected_pair_names(target)
            self.root_status.setText(
                f"已识别：{vodka_layout.branch_display(target)}（{pair[0]} + {pair[1]}）"
            )
        elif target.is_dir():
            self.root_status.setText("该文件夹里没有成对的 VODKA 主程序与启动器（官方 vodka.exe + vodka-launcher.exe，或分支如 vodka-continued.exe + vodka-continued-launcher.exe）")
        else:
            self.root_status.setText("目录不存在，请点“自动查找 VODKA 目录”或“浏览”重新选择")

    def set_root(self, path):
        if path:
            self.root_row.setText(os.path.normpath(str(path)))
        self._update_root_status()

    # ------------------------------------------------------------------ 自动定位（与一键部署同一流程）

    def auto_locate(self, silent=False):
        if self._busy or self._locating:
            return
        self._auto_located = True
        self._locating = True
        self.find_button.setEnabled(False)
        self.locate_status.setText("正在扫描所有磁盘，查找最新 VODKA 全量包与已安装的启动器目录……")
        current = self.root_row.text().strip()

        def task(ctx):
            ctx.write_log("运行库检查：按一键部署同一流程自动检索 VODKA 启动器目录……")
            extra = [current] if current and Path(current).is_dir() else ()
            packages = backend.scan_vodka_packages(
                extra_folders=extra, log=None,
                progress=lambda value, text: ctx.set_progress(value, text), time_budget=20.0,
            )
            detected = backend.detect_existing_install() or menyoo.detect_vodka_dir()
            root, how = runtime_check.locate_vodka_root(packages, detected)
            return {"packages": packages, "detected": detected, "root": root, "how": how}

        def done(result):
            self._locating = False
            self.find_button.setEnabled(not self._busy)
            root = result.get("root")
            if root:
                self.set_root(root)
                branch = vodka_layout.branch_display(root)
                self.locate_status.setText(f"已自动定位 {branch}：{root}（{result.get('how', '')}）")
                self.app.deploy_page.append_log(f"运行库检查：已自动定位 {branch} 目录：{root}（{result.get('how', '')}）")
            else:
                self.locate_status.setText("未自动找到 VODKA 目录：可放入全量包后重试，或手动选择包含成对主程序与启动器的文件夹")
                if not silent:
                    self.app.deploy_page.append_log("运行库检查：未自动找到 VODKA 目录。")
                    QMessageBox.information(
                        self, "未找到 VODKA 目录",
                        "没有自动找到 VODKA 目录。\n请确认已放入官方或第三方分支（如 vodka-continued）全量包并完成解压，或点“浏览”手动选择含主程序与启动器的文件夹。",
                    )

        def failed(message):
            self._locating = False
            self.find_button.setEnabled(not self._busy)
            self.locate_status.setText("自动查找未完成，可点击“自动查找 VODKA 目录”重试")
            self.app.deploy_page.append_log("运行库检查：自动查找目录失败：" + message)
            if not silent:
                QMessageBox.warning(self, "自动查找未完成", "自动查找 VODKA 目录失败：\n\n" + message)

        self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在自动查找 VODKA 启动器目录", log_to_deploy=False)

    # ------------------------------------------------------------------ 检查

    def _on_task_log(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        line = str(text).strip()
        if line:
            self.status_label.setText(f"[{stamp}] {line[:160]}")

    def start_check(self):
        if self._busy:
            return
        path = self.root_row.text().strip()
        if not path:
            QMessageBox.warning(self, "缺少目录", "请先点“自动查找 VODKA 目录”或“浏览”选择 VODKA 所在目录。")
            return
        self._set_busy(True)
        self.status_label.setText("正在检查运行库……")
        include_optional = self.optional.isChecked()

        def task(ctx):
            ctx.write_log(f"开始检查运行库：{path}")
            return runtime_check.check_runtimes(path, include_optional=include_optional)

        def failed(message):
            self._set_busy(False)
            self.status_label.setText("检查未完成")
            self.app.deploy_page.append_log("运行库检查失败：" + message)
            QMessageBox.warning(self, "运行库检查未完成", "检查没有执行完成：\n\n" + message)

        worker = self.app.run_task(
            task, on_done=lambda report: (self._set_busy(False), self.status_label.setText("检查完成"), self.show_report(report)),
            on_error=failed, busy_text="正在核验运行库文件",
        )
        worker.log.connect(self._on_task_log)

    def start_repair(self):
        if self._busy:
            return
        path = self.root_row.text().strip()
        if not path or not Path(path).is_dir():
            QMessageBox.warning(self, "缺少目录", "请先点“自动查找 VODKA 目录”或“浏览”选择有效的 VODKA 目录，再点“一键修复”。")
            return
        answer = QMessageBox.question(
            self, "一键修复运行库",
            f"将检查并修复以下目录的运行库：\n{path}\n\n"
            "修复内容：\n"
            "• VODKA 目录内运行库文件缺失 / 校验不符：用内置离线运行库包重装并逐个校验 SHA256，清单仍不符时联网按官方清单补齐（官方与 Vodka Continued 等分支通用）\n"
            "• VC++ 2015-2022 x64 / x86、WebView2 缺失：下载微软官方安装包，校验数字签名后静默安装（会弹出管理员授权 UAC）\n"
            "• DirectX 系统文件、主程序 / 启动器缺失：自动修复不适用，报告中给出处理建议\n"
            "• 不会改动游戏本体、存档、配置或修改器\n\n是否继续？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes,
        )
        if answer != QMessageBox.Yes:
            return
        self._set_busy(True)
        self.status_label.setText("正在一键修复运行库（可能弹出 UAC 授权，请留意任务栏）……")
        self.summary.setText("正在一键修复运行库，请稍候……")
        self.summary.setProperty("ok", False)
        self.summary.style().unpolish(self.summary)
        self.summary.style().polish(self.summary)
        include_optional = self.optional.isChecked()

        def task(ctx):
            ctx.write_log(f"开始一键修复运行库：{path}")
            return runtime_check.repair_runtimes(
                path, include_optional=include_optional, log=ctx.write_log, progress=ctx.set_progress,
            )

        def on_done(result):
            self._set_busy(False)
            self.last_repair = result
            report_path = ""
            try:
                log_dir = app_data_dir() / "logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                report_path = str(log_dir / f"运行库一键修复-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt")
                Path(report_path).write_text(result["text"], encoding="utf-8")
            except Exception:
                report_path = ""
            fixed_count = len(result.get("fixed", []))
            remaining = result.get("remaining", [])
            required_left = [item for item in remaining if item.get("required")]
            self.show_report(result["after"])
            if result.get("passed") and not remaining:
                summary_text = f"一键修复完成：共修复 {fixed_count} 项，运行库检查全部通过。"
            elif result.get("passed"):
                summary_text = f"一键修复完成：已修复 {fixed_count} 项，必需项全部通过；仍有 {len(remaining)} 个可选组件待处理。"
            elif fixed_count:
                summary_text = f"一键修复完成：已修复 {fixed_count} 项，仍有 {len(required_left)} 项必需项需处理（见下方列表与修复报告）。"
            else:
                summary_text = f"一键修复未改动任何项目：仍有 {len(required_left)} 项必需项需处理，请按修复报告的建议手动处理。"
            self.summary.setText(summary_text)
            self.status_label.setText("一键修复完成")
            self.app.deploy_page.append_log(summary_text + (f" 修复报告：{report_path}" if report_path else ""))
            tips = [summary_text]
            if remaining:
                tips.append("仍需处理：")
                tips.extend(f"• {item['name']}" for item in remaining[:6])
                if len(remaining) > 6:
                    tips.append(f"……其余 {len(remaining) - 6} 项见修复报告")
            if report_path:
                tips.append(f"\n修复报告：{report_path}")
            if result.get("passed") and not remaining:
                QMessageBox.information(self, "一键修复完成", "\n".join(tips))
            else:
                QMessageBox.warning(self, "一键修复完成，仍有待处理项", "\n".join(tips))

        def failed(message):
            self._set_busy(False)
            self.status_label.setText("一键修复未完成")
            self.summary.setText("一键修复未完成：" + message)
            self.app.deploy_page.append_log("一键修复失败：" + message)
            QMessageBox.warning(self, "一键修复未完成", "一键修复没有执行完成：\n\n" + message)

        worker = self.app.run_task(task, on_done=on_done, on_error=failed, busy_text="正在一键修复运行库")
        worker.log.connect(self._on_task_log)

    def show_report(self, report):
        self.report = report
        self.export_button.setEnabled(True)
        self.tree.clear()
        branch_text = f"（{report.get('branch') or vodka_layout.branch_display(report.get('root') or self.root_row.text().strip())}）"
        self.summary.setText(report["summary"] + branch_text if branch_text not in report["summary"] else report["summary"])
        self.summary.setProperty("ok", report["passed"])
        self.summary.style().unpolish(self.summary)
        self.summary.style().polish(self.summary)
        labels = {"ok": "正常", "missing": "缺失", "mismatch": "校验不符", "skipped": "可选未装"}
        colors = {"ok": "#16856b", "missing": "#d14343", "mismatch": "#d14343", "skipped": "#8a94a6"}
        for item in report["items"]:
            status = item["status"]
            required = "必需" if item["required"] else "可选"
            details = item["details"]
            if item.get("repair_error"):
                details = f"{details}；修复未完成：{item['repair_error']}"
            row = QTreeWidgetItem([labels.get(status, status), f"{item['name']}（{required}）", details])
            row.setForeground(0, QColor(colors.get(status, "#5c6678")))
            row.setToolTip(2, item.get("path", ""))
            self.tree.addTopLevelItem(row)
        self.app.deploy_page.append_log(report["summary"])

    def export_current(self):
        if not self.report:
            return
        path, _ = QFileDialog.getSaveFileName(self, "导出运行库检查报告", str(Path.home() / "Desktop" / "VODKA运行库检查报告.txt"), "文本报告 (*.txt)")
        if path:
            runtime_check.export_report(self.report, path)
            QMessageBox.information(self, "导出完成", path)


PAGEFILE_PRESETS = (
    ("8G 内存", 8192, 12288),
    ("16G 内存", 16384, 24576),
    ("32G 内存", 32768, 49152),
)


def _mb_to_gb_text(mb):
    gb = mb / 1024
    if abs(gb - round(gb)) < 0.05:
        return f"{int(round(gb))} GB"
    return f"{gb:.1f} GB"


def _pagefile_drive(name):
    text = str(name).strip()
    if len(text) >= 2 and text[1] == ":" and text[0].isalpha():
        return text[0].upper() + ":"
    return text



class NumberSpin(QWidget):
    """自制数字输入框：QSpinBox 内部编辑框在部分系统上数字显示乱码，改用普通输入框。"""

    valueChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._min, self._max, self._step = 0, 262144, 1024
        self._suffix = ""
        self._special = ""
        self._value = 0
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.edit = QLineEdit()
        self.edit.setMinimumHeight(44)
        self.edit.editingFinished.connect(self._commit_text)
        layout.addWidget(self.edit, 1)
        buttons = QVBoxLayout()
        buttons.setContentsMargins(0, 0, 0, 0)
        buttons.setSpacing(0)
        self.up_button = QToolButton()
        self.up_button.setText("▲")
        self.down_button = QToolButton()
        self.down_button.setText("▼")
        for button in (self.up_button, self.down_button):
            button.setFixedWidth(28)
            button.setMinimumHeight(22)
            buttons.addWidget(button)
        self.up_button.clicked.connect(lambda: self.setValue(self._value + self._step))
        self.down_button.clicked.connect(lambda: self.setValue(self._value - self._step))
        layout.addLayout(buttons)
        self._render()

    def setRange(self, minimum, maximum):
        self._min, self._max = minimum, maximum

    def setSingleStep(self, step):
        self._step = step

    def setSuffix(self, suffix):
        self._suffix = suffix
        self._render()

    def setSpecialValueText(self, text):
        self._special = text
        self._render()

    def value(self):
        return self._value

    def setValue(self, value):
        value = max(self._min, min(self._max, int(value)))
        changed = value != self._value
        self._value = value
        self._render()
        if changed:
            self.valueChanged.emit(value)

    def _render(self):
        if self._value == self._min and self._special:
            text = self._special
        else:
            text = f"{self._value}{self._suffix}"
        if self.edit.text() != text:
            self.edit.setText(text)

    def _commit_text(self):
        digits = "".join(ch for ch in self.edit.text() if ch.isdigit())
        self.setValue(int(digits) if digits else self._min)
        self._render()


class PagefilePage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self._items_by_drive = {}
        self._loading = False
        self._setting_values = False
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.addWidget(PageTitle("虚拟内存调整工具", "读取或修改 Windows 高级系统设置中的分页文件，修改后重启生效。"))
        body = QHBoxLayout()
        body.setSpacing(16)
        left = Card()
        lay = QVBoxLayout(left)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(9)
        title = QLabel("当前设置")
        title.setObjectName("sectionTitle")
        lay.addWidget(title)
        self.current = QLabel("正在读取…")
        self.current.setObjectName("envText")
        self.current.setWordWrap(True)
        lay.addWidget(self.current)
        explain = QLabel("盘符 / 位置 = pagefile.sys 所在磁盘；初始 / 最大值 = 允许占用的最小 / 最大空间（1 GB = 1024 MB）。")
        explain.setObjectName("mutedSmall")
        explain.setWordWrap(True)
        lay.addWidget(explain)
        self.table = QTreeWidget()
        self.table.setHeaderLabels(["盘符 / 位置", "初始大小", "最大值"])
        self.table.setRootIsDecorated(False)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setMaximumHeight(124)
        header = self.table.header()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        lay.addWidget(self.table)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setObjectName("separator")
        lay.addWidget(line)
        form = QGridLayout()
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(10)
        self.drive = QComboBox()
        self.initial = NumberSpin()
        self.maximum = NumberSpin()
        for spin in (self.initial, self.maximum):
            spin.setRange(0, 262144)
            spin.setSingleStep(1024)
            spin.setSuffix(" MB")
            spin.setSpecialValueText("请填写")
            spin.valueChanged.connect(self.on_values_changed)
        self.drive.currentIndexChanged.connect(self.on_drive_changed)
        form.addWidget(QLabel("设置盘符"), 0, 0)
        form.addWidget(self.drive, 0, 1)
        form.addWidget(QLabel("初始大小"), 1, 0)
        form.addWidget(self.initial, 1, 1)
        form.addWidget(QLabel("最大值"), 2, 0)
        form.addWidget(self.maximum, 2, 1)
        lay.addLayout(form)

        preset_title = QLabel("常用档位（对应右侧参考图；点一下只填入数值，确认后再点“应用设置”）")
        preset_title.setObjectName("mutedSmall")
        preset_title.setWordWrap(True)
        lay.addWidget(preset_title)
        preset_grid = QGridLayout()
        preset_grid.setHorizontalSpacing(8)
        preset_grid.setVerticalSpacing(8)
        self.preset_group = QButtonGroup(self)
        self.preset_group.setExclusive(True)
        self.preset_buttons = []
        for index, (name, initial_mb, maximum_mb) in enumerate(PAGEFILE_PRESETS):
            button = QPushButton(f"{name}\n{initial_mb} / {maximum_mb} MB")
            button.setCheckable(True)
            button.setProperty("presetButton", True)
            button.setCursor(Qt.PointingHandCursor)
            button.setToolTip(f"初始大小 {initial_mb} MB，最大值 {maximum_mb} MB（右侧参考图：{name}）")
            button.clicked.connect(lambda checked=False, i=initial_mb, m=maximum_mb: self.apply_preset(i, m))
            self.preset_group.addButton(button, index)
            self.preset_buttons.append(button)
            preset_grid.addWidget(button, 0, index)
        lay.addLayout(preset_grid)

        buttons = QHBoxLayout()
        self.apply_button = QPushButton("应用设置")
        self.apply_button.clicked.connect(lambda: self.apply(False))
        self.auto_button = QPushButton("恢复系统管理")
        self.auto_button.setProperty("secondary", True)
        self.auto_button.clicked.connect(lambda: self.apply(True))
        self.advanced_button = QPushButton("高级系统设置")
        self.advanced_button.setProperty("secondary", True)
        self.advanced_button.clicked.connect(self.open_advanced)
        buttons.addWidget(self.apply_button)
        buttons.addWidget(self.auto_button)
        lay.addLayout(buttons)
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(16)
        self.refresh_button = QPushButton("重新读取当前值")
        self.refresh_button.setProperty("textButton", True)
        self.refresh_button.clicked.connect(self.refresh)
        bottom_row.addWidget(self.advanced_button)
        bottom_row.addWidget(self.refresh_button)
        bottom_row.addStretch(1)
        lay.addLayout(bottom_row)
        body.addWidget(left, 3)

        right = Card()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(18, 18, 18, 18)
        guide_title = QLabel("虚拟内存调整参考图")
        guide_title.setObjectName("sectionTitle")
        right_lay.addWidget(guide_title)
        guide_text = QLabel("左侧档位与这张参考图的数值一一对应，点档位只会填入数值；具体数值请按实际需求选择。")
        guide_text.setWordWrap(True)
        guide_text.setObjectName("muted")
        right_lay.addWidget(guide_text)
        self.guide = QPushButton()
        self.guide.setObjectName("imageButton")
        self.guide.setCursor(Qt.PointingHandCursor)
        pixmap = QPixmap(resource_path("pagefile-guide.jpg"))
        self.guide.setIcon(QIcon(pixmap))
        self.guide.setIconSize(QSize(380, 500))
        self.guide.clicked.connect(lambda: ImagePreviewDialog(resource_path("pagefile-guide.jpg"), self).exec())
        right_lay.addWidget(self.guide, 1, Qt.AlignCenter)
        body.addWidget(right, 2)
        root.addLayout(body, 1)
        QTimer.singleShot(200, self.refresh)

    def refresh(self):
        self.app.run_task(
            lambda ctx: backend.read_pagefile_settings(),
            on_done=self.show_settings,
            busy_text="正在读取虚拟内存",
            log_to_deploy=False,
        )

    def show_settings(self, data):
        total_mb = int(data.get("total_ram_mb") or 0)
        auto = bool(data.get("automatic"))
        ram_text = f"{total_mb} MB（{_mb_to_gb_text(total_mb)}）" if total_mb else "未知"
        auto_text = "是（Windows 自动管理所有盘符的分页文件）" if auto else "否（当前使用手动设置的分页文件）"
        self.current.setText(f"物理内存：{ram_text}\n系统自动管理：{auto_text}")

        self.table.clear()
        self._items_by_drive = {}
        for item in data["items"]:
            drive = _pagefile_drive(item["name"])
            self._items_by_drive[drive] = item
            if item.get("managed"):
                initial_text = maximum_text = "系统管理"
            else:
                initial_text = f"{item['initial']} MB（{_mb_to_gb_text(item['initial'])}）"
                maximum_text = f"{item['maximum']} MB（{_mb_to_gb_text(item['maximum'])}）"
            self.table.addTopLevelItem(QTreeWidgetItem([
                f"{drive.rstrip(':')} 盘 · {item['name']}",
                initial_text,
                maximum_text,
            ]))
        if not data["items"]:
            row_text = "由 Windows 自动管理所有盘符" if auto else "当前没有设置分页文件"
            self.table.addTopLevelItem(QTreeWidgetItem([row_text, "—", "—"]))

        previous_drive = self.drive.currentText()
        drives = backend.available_fixed_drives()
        self._loading = True
        self.drive.clear()
        for letter in drives:
            self.drive.addItem(letter)
        target_drive = ""
        if previous_drive and self.drive.findText(previous_drive) >= 0 and (
            previous_drive in self._items_by_drive or not self._items_by_drive
        ):
            target_drive = previous_drive
        if not target_drive and self._items_by_drive:
            for letter in self._items_by_drive:
                if self.drive.findText(letter) >= 0:
                    target_drive = letter
                    break
        if not target_drive and drives:
            target_drive = drives[0]
        if target_drive:
            self.drive.setCurrentText(target_drive)
        self._loading = False
        if self.initial.value() == 0 and self.maximum.value() == 0:
            self.fill_for_drive(self.drive.currentText())
        else:
            self.sync_preset_selection()

    def on_drive_changed(self, _index):
        if self._loading:
            return
        self.fill_for_drive(self.drive.currentText())

    def fill_for_drive(self, drive):
        item = self._items_by_drive.get(drive)
        if item and not item.get("managed"):
            self.set_values(item["initial"], item["maximum"])
        else:
            self.sync_preset_selection()

    def apply_preset(self, initial_mb, maximum_mb):
        self.set_values(initial_mb, maximum_mb)

    def set_values(self, initial_mb, maximum_mb):
        self._setting_values = True
        self.initial.setValue(int(initial_mb))
        self.maximum.setValue(int(maximum_mb))
        self._setting_values = False
        self.sync_preset_selection()

    def on_values_changed(self, _value):
        if not self._setting_values:
            self.sync_preset_selection()

    def sync_preset_selection(self):
        match = None
        for index, (_, initial_mb, maximum_mb) in enumerate(PAGEFILE_PRESETS):
            if self.initial.value() == initial_mb and self.maximum.value() == maximum_mb:
                match = index
                break
        self.preset_group.setExclusive(False)
        for index, button in enumerate(self.preset_buttons):
            button.setChecked(index == match)
        self.preset_group.setExclusive(True)

    def open_advanced(self):
        try:
            backend.open_advanced_system_settings()
        except Exception as exc:
            QMessageBox.warning(self, "无法打开高级系统设置", human_error(exc))

    def apply(self, automatic):
        if automatic:
            message = "将恢复 Windows 自动管理所有盘符的分页文件。原设置会先保存，重启后生效。是否继续？"
        else:
            if self.initial.value() <= 0 or self.maximum.value() <= 0:
                QMessageBox.warning(self, "需要填写数值", "请填写初始大小和最大值，或点击上方常用档位快速填入。")
                return
            if self.initial.value() > self.maximum.value():
                QMessageBox.warning(self, "数值无效", "初始大小不能大于最大值。")
                return
            message = f"此操作会修改 Windows 虚拟内存：\n{self.drive.currentText()}\\pagefile.sys\n初始 {self.initial.value()} MB，最大 {self.maximum.value()} MB\n\n设置错误可能影响系统稳定性。原设置会先保存，重启后生效。是否继续？"
        if QMessageBox.question(self, "确认修改虚拟内存", message, QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            backup = app_data_dir() / "logs" / f"虚拟内存修改前-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
            backup.write_text(json.dumps(backend.read_pagefile_settings(), ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception as exc:
            QMessageBox.warning(self, "无法备份原设置", human_error(exc))
            return
        self.apply_button.setEnabled(False)
        self.auto_button.setEnabled(False)
        args = (self.drive.currentText(), self.initial.value(), self.maximum.value(), automatic)

        def task(ctx):
            ctx.write_log("修改虚拟内存，等待管理员授权")
            return backend.apply_pagefile(*args)

        def done(result):
            self.apply_button.setEnabled(True)
            self.auto_button.setEnabled(True)
            self.refresh()
            if args[3]:
                self.app.deploy_page.append_log("已恢复 Windows 自动管理分页文件，重启计算机后生效")
            else:
                self.app.deploy_page.append_log(f"虚拟内存已写入并回读确认：{args[0]} 盘 初始 {args[1]} MB / 最大 {args[2]} MB，重启计算机后生效")
            QMessageBox.information(self, "设置完成", f"虚拟内存设置已写入并回读确认，重启计算机后生效。\n\n原设置备份：{backup}")

        def failed(message):
            self.apply_button.setEnabled(True)
            self.auto_button.setEnabled(True)
            self.app.deploy_page.append_log("虚拟内存设置失败：" + message)
            box = QMessageBox(self)
            box.setIcon(QMessageBox.Warning)
            box.setWindowTitle("设置失败")
            box.setText("虚拟内存没有设置成功")
            box.setInformativeText(message)
            box.exec()

        self.app.run_task(task, on_done=done, on_error=failed, busy_text="正在修改虚拟内存")


class HelpPage(QWidget):
    def __init__(self):
        super().__init__()
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.addWidget(PageTitle("使用说明", "部署前的必要准备与自动化边界。"))
        card = Card()
        lay = QVBoxLayout(card)
        lay.setContentsMargins(22, 22, 22, 22)
        text = QLabel(
            "0. 桌面快捷方式与软件更新报告\n"
            "每次运行本软件（目录版 EXE）会自动在桌面生成/更新固定同名的“VODKA 一键部署助手.lnk”快捷方式（指向当前运行的程序，描述带版本号）；以后运行更新的版本会自动覆盖旧快捷方式指向新版，并清理桌面旧版本号的部署助手快捷方式。页面最上方“软件更新报告”卡片显示本软件最近更新内容，点“生成并打开软件更新报告”会生成报告文件并打开，报告保存在 %LOCALAPPDATA%\\VodkaDeployer\\reports\\软件更新报告-v版本号.txt。\n\n"
            "1. 准备 VODKA 官方全量包\n"
            "软件启动后自动扫描所有本地磁盘（桌面、下载、文档及各盘文件夹），找到多个全量包时按版本号自动选用最新版；也可点“扫描全量包”重新扫描或手动选择文件夹。文件名或所在文件夹带版本号均可（如 vodka-win64-v0.9.2.zip、VODKA-v0.9.2\\vodka-win64.zip），不使用源码包、运行库包或单独 Setup 安装器。已检测到原 VODKA 目录时，安装目标默认直接使用原目录，保留 mods、配置等额外文件；没有检测到原目录时，安装目标默认放在最新全量包所在文件夹（本体文件夹），不再放到桌面。\n\n"
            "2. 内置离线运行库\n"
            "已内置 Ling 制作的 VODKA 0.9.0 一键运行库包，自动安装必选及全部可选组件，无需另行选择工具。安装器会在复制前后校验 SHA256，相同文件跳过，不同旧文件先备份。内置副本另按 0.9.2 官方清单补齐 7 个许可文本；若与当前 VODKA 官方必需清单仍有差异，再联网执行 get-runtimes.ps1 补齐。\n\n"
            "3. NVIDIA 自动化边界\n"
            "着色器缓存通过 NVIDIA 官方 NVAPI 直接设置并回读验证。驱动状态优先通过 NVIDIA App 官方本地接口查询；其公开接口不支持自动安装驱动，只有检测到新版驱动时才打开 NVIDIA App 驱动页（会先出现黑底只有 NVIDIA 图标的加载画面，属 NVIDIA App 自身启动画面，稍等进入即可；无更新时不会弹窗），安装后点击继续。不会把打开页面误报为更新完成。\n\n"
            "4. 打开启动器与检查\n"
            "四步流程的每一步右上角都有“单独执行”按钮：可以只解压全量包、只安装运行库、只做 NVIDIA 优化、或只打开启动器并检查，按需单独执行；也可以直接点“开始一键部署”一次跑完四步。一键部署时会先检查安装目标/本体文件夹里是否已有解压好的 VODKA 目录（vodka.exe + vodka-launcher.exe）：有且版本不早于最新全量包时直接跳过第 1 步解压，从第 2 步继续；若全量包版本更新则仍会解压新版。解压时如果压缩包内没有顶层文件夹，软件会自动建立专用文件夹（如 VODKA-v0.9.2-vodka-win64），启动器文件不会散落在目标目录里；目标是原 VODKA 目录时直接覆盖原目录。解压并安装运行库后，软件在桌面创建带版本号的“VODKA 启动器”快捷方式，并只打开 VODKA 启动器（不会自动启动游戏）；随后按包内官方清单检查必需文件及 SHA256，同时检查 VC++、WebView2、DirectX 和 PowerShell，报告缺失与校验不符项。\n\n"
            "5. VODKA 更新与虚拟内存\n"
            "VODKA 更新先备份被覆盖文件，不删除存档、配置或缓存。更新页可点“获取官网版本”从官网/官方镜像读取版本列表（官网不可用时自动改用官方镜像站上的社区备份并明确标注），选择版本后点“下载并选中”下载全量包并自动校验 SHA256；右上角“最新更新内容报告在这里”按钮可跳转到作者的抖音主页。虚拟内存页提供与右侧参考图对应的常用档位（8G 内存 8192 / 12288、16G 内存 16384 / 24576、32G 内存 32768 / 49152），点档位只会填入初始大小和最大值，仍需点击“应用设置”确认。修改需要管理员授权，原设置保存在本软件报告目录，重启后生效；“高级系统设置”会请求管理员授权后打开 Windows 的“系统属性 → 高级”窗口。\n\n"
            "6. 修改器部署（Menyoo / Kerosene / 自带压缩包）— 官方 VODKA 与 Vodka Continued 等分支通用\n"
            "在“修改器部署”页先选择要装的修改器，再确认 VODKA 目录与对应选项，点击右上角部署按钮。页面会自动定位并识别分支（官方版或如 Vodka Continued：vodka-continued.exe + vodka-continued-launcher.exe），修改器部署、运行中拦截、主程序保护、旧文件备份与 SHA256 校验全部按当前分支处理。\n"
            "Menyoo DX12 v4.1.0：可选完整版 / 单人修改器 / 联机合作与 Chaos 插件，只写入 mods\\ 目录（MenyooDX12.dll + menyooStuff\\），不改 dxgi.dll / version.dll / 游戏本体；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>。部署后在 VODKA / Vodka Continued 启动器刷新 Mods 列表并启用 MenyooDX12，进游戏按 F4 呼出。\n"
            "Kerosene 0.14.5-alpha（备注：可以无限死眼）：写入 xinput1_4.dll（VODKA 根目录，ViceHook 加载器）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）；被覆盖或移走的旧文件先备份到 Kerosene-backup\\<时间>\\，不动 Menyoo 的文件和你的设置、书签。VODKA / Vodka Continued 启动器的 Mods 开关无法开关 Kerosene（由根目录 xinput1_4.dll 启动加载），不想用时把 xinput1_4.dll 改名即可。两个修改器默认都用 F4 呼出，同时安装可能互相干扰，建议只保留一个或改键。\n\n"
            "自带修改器压缩包：在“修改器部署”页最右侧选择“自带修改器压缩包”，把别人的 ZIP / 7Z / RAR / OIV 拖进页面（或点“浏览”选择），确认 VODKA 目录后点“部署自定义压缩包”。自动判断规则：压缩包里有 mods\\ 文件夹 → 按原结构部署到 VODKA 根目录（mods\\... 进 mods，根目录加载器留在根目录）；没有 mods\\ 文件夹的散文件或带包装文件夹 → 放进 mods\\<压缩包名>\\ 专用文件夹。也可手动选择“VODKA 根目录”或“mods\\<压缩包名>\\ 专用文件夹”。被覆盖的旧文件先备份到 mods.bak-custom-<时间>\\，内容一致自动跳过，写入后逐文件校验 SHA256；拒绝覆盖任何分支的主程序/启动器（vodka.exe / vodka-launcher.exe / vodka-continued.exe / vodka-continued-launcher.exe 等）。\n\n"
            "7. 运行库检查与一键修复（官方与 Vodka Continued 等分支通用）\n"
            "“运行库检查”页启动后会自动检索 VODKA 启动器目录，流程与“一键部署”寻找文件夹完全一样：扫描所有磁盘找最新全量包 → 最新包所在文件夹里已解压的 VODKA 目录 → 启动器配置 / 桌面与开始菜单快捷方式 / 非系统盘 3 层定位；也可点“自动查找 VODKA 目录”重试或手动浏览。检查按当前目录所属分支的 scripts\\get-runtimes.ps1 清单逐项核验文件与 SHA256，并检查对应分支的主程序/启动器、VC++ 2015-2022 x64/x86、WebView2、DirectX 与 PowerShell。\n"
            "点“一键修复”后：VODKA 目录内缺失或校验不符的运行库文件用内置离线运行库包重装并逐个校验 SHA256（当前清单仍有差异时联网按官方脚本补齐）；VC++ x64/x86、WebView2 缺失时下载微软官方安装包、核验 Microsoft 数字签名后静默安装（会弹出管理员授权 UAC）；DirectX / PowerShell / 主程序 / 启动器缺失会自动修复不了，在修复报告里给出处理建议。修复结束自动复检并弹出结果，修复报告保存在 %LOCALAPPDATA%\\VodkaDeployer\\logs\\运行库一键修复-<时间>.txt。\n\n"
            "8. English / GitHub 更新 / Mod 压缩包部署工具\n"
            "右上角可切换中文 / English 界面语言。修改器页标注了原作者与 GitHub 原仓库：Menyoo DX12 原作者 joeplenty（https://github.com/joeplenty/menyoo-dx12），Kerosene 原作者 ACDevkit（https://github.com/ACDevkit/Kerosene）；点“检查 GitHub 更新”可查看原仓库最新版与更新内容，点“从 GitHub 获取最新版并部署”会下载最新更新包、按原仓库 SHA256SUMS 校验后部署，更新完成后弹出窗口显示本次更新内容。Mod 压缩包部署工具：把别人给的 Mod 压缩包拖到软件任意位置即可自动部署，可一次拖多个；与已部署修改器重复的包自动跳过。Mod 文档原作者：重生游戏（抖音），文档地址 https://www.kdocs.cn/l/caDJjXJjKZMO 。\n\n"
            "安全提示\n"
            "只使用 VODKA 官方发布包，并核对其官方 SHA256。驱动更新期间不要强制关机。修改器仅用于单人/合作模式，请勿在公开战局使用。"
        )
        text.setWordWrap(True)
        text.setObjectName("helpText")
        lay.addWidget(text)

        report_card = Card()
        report_lay = QVBoxLayout(report_card)
        report_lay.setContentsMargins(22, 18, 22, 18)
        report_lay.setSpacing(9)
        report_title = QLabel(f"软件更新报告（本软件 v{APP_VERSION}）")
        report_title.setObjectName("sectionTitle")
        report_lay.addWidget(report_title)
        self.report_text = QPlainTextEdit()
        self.report_text.setReadOnly(True)
        self.report_text.setMinimumHeight(280)
        self.refresh_report()
        report_lay.addWidget(self.report_text)
        report_row = QHBoxLayout()
        self.report_button = QPushButton("生成并打开软件更新报告")
        self.report_button.clicked.connect(self.open_update_report)
        report_row.addWidget(self.report_button)
        self.report_path = QLabel("")
        self.report_path.setObjectName("mutedSmall")
        self.report_path.setWordWrap(True)
        report_row.addWidget(self.report_path, 1)
        report_lay.addLayout(report_row)
        root.insertWidget(1, report_card)
        root.addWidget(card)
        root.addStretch(1)

    def refresh_report(self):
        self.report_text.setPlainText(i18n.tr(software_update_report_text()))

    def open_update_report(self):
        try:
            path = write_software_update_report()
        except Exception as exc:
            QMessageBox.warning(self, "生成失败", f"无法生成软件更新报告：{human_error(exc)}")
            return
        self.report_path.setText(f"已保存：{path}")
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        settings = QSettings(ORG_NAME, APP_NAME)
        saved_language = str(settings.value("language", "") or "")
        if saved_language not in i18n.LANGUAGES:
            saved_language = "zh" if QLocale.system().name().lower().startswith("zh") else "en"
        i18n.set_language(saved_language)
        self.setAcceptDrops(True)
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")
        self.setWindowIcon(QIcon(resource_path("icon.png")))
        self.resize(1280, 880)
        self.setMinimumSize(1100, 760)
        self.workers = []
        self.current_busy = ""
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        self.sidebar = sidebar
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(218)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 24, 18, 20)
        side.setSpacing(8)
        brand = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(QPixmap(resource_path("icon.png")).scaled(42, 42, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        names = QVBoxLayout()
        name = QLabel("VODKA")
        name.setObjectName("brandName")
        sub = QLabel("一键部署助手")
        sub.setObjectName("brandSub")
        names.addWidget(name)
        names.addWidget(sub)
        brand.addWidget(logo)
        brand.addLayout(names)
        brand.addStretch(1)
        side.addLayout(brand)
        side.addSpacing(26)
        nav_caption = QLabel("功能导航")
        nav_caption.setObjectName("navCaption")
        side.addWidget(nav_caption)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []
        self.page_keys = ["deploy", "vault", "modifier", "pagefile", "runtime", "help"]
        self.page_index = {key: index for index, key in enumerate(self.page_keys)}
        for index, text in enumerate(("总览与部署", "VODKA 更新", "修改器部署", "虚拟内存", "运行库检查", "使用说明")):
            button = QPushButton(text)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setMinimumHeight(44)
            button.clicked.connect(lambda checked, i=index: self.navigate(i))
            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)
            side.addWidget(button)
        side.addStretch(1)
        version = QLabel(f"作者 / 抖音：凌霜镜\nVERSION  {APP_VERSION}\n本地运行 · 配置自动保存")
        version.setObjectName("versionText")
        side.addWidget(version)
        root.addWidget(sidebar)

        content = QVBoxLayout()
        content.setContentsMargins(26, 20, 26, 0)
        content.setSpacing(14)
        toolbar = QHBoxLayout()
        self.top_status = QLabel("已就绪")
        self.top_status.setObjectName("topStatus")
        toolbar.addWidget(self.top_status)
        toolbar.addStretch(1)
        for text, key in (("VODKA 更新", "vault"), ("修改器部署", "modifier"), ("虚拟内存", "pagefile"), ("运行库检查", "runtime")):
            button = QToolButton()
            button.setText(text)
            button.setObjectName("toolbarButton")
            button.clicked.connect(lambda checked=False, i=self.page_index[key]: self.navigate(i))
            toolbar.addWidget(button)
        for text, handler in (("功能申请", self.open_feature_request), ("检查软件更新", self.check_self_update)):
            button = QToolButton()
            button.setText(text)
            button.setObjectName("toolbarButton")
            button.clicked.connect(handler)
            toolbar.addWidget(button)
        language_label = QLabel("语言")
        language_label.setObjectName("mutedSmall")
        toolbar.addWidget(language_label)
        self.language_combo = QComboBox()
        self.language_combo.setProperty("_i18n_skip", True)
        self.language_combo.addItem("中文", "zh")
        self.language_combo.addItem("English", "en")
        language_index = self.language_combo.findData(i18n.get_language())
        if language_index >= 0:
            self.language_combo.setCurrentIndex(language_index)
        self.language_combo.currentIndexChanged.connect(self._on_language_changed)
        toolbar.addWidget(self.language_combo)
        content.addLayout(toolbar)

        self.stack = QStackedWidget()
        self.deploy_page = DeployPage(self)
        self.vault_page = VaultPage(self)
        self.modifier_page = ModifierPage(self)
        self.pagefile_page = PagefilePage(self)
        self.runtime_page = RuntimePage(self)
        self.help_page = HelpPage()
        for page in (self.deploy_page, self.vault_page, self.modifier_page, self.pagefile_page, self.runtime_page, self.help_page):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        content.addWidget(self.stack, 1)

        bottom = QHBoxLayout()
        self.bottom_status = QLabel("所有功能均集成在此软件中")
        self.bottom_status.setObjectName("mutedSmall")
        bottom.addWidget(self.bottom_status)
        bottom.addStretch(1)
        donate = QPushButton("赞赏作者")
        donate.setObjectName("donateButton")
        donate.clicked.connect(lambda: DonateDialog(self).exec())
        bottom.addWidget(donate)
        content.addLayout(bottom)
        root.addLayout(content, 1)
        self.navigate(0)
        self.apply_language(i18n.get_language(), save=False)
        QTimer.singleShot(300, self.deploy_page.refresh_environment)
        geometry = settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)

    def _on_language_changed(self, _index):
        self.apply_language(str(self.language_combo.currentData() or "zh"))


    def open_feature_request(self):
        FeatureRequestDialog(self).exec()

    def check_self_update(self):
        self.top_status.setText("正在检查软件更新…")
        worker = Worker(lambda w: self_update.fetch_latest(), self)
        self._update_worker = worker

        def on_success(release):
            if not self_update.is_newer(release["version"], APP_VERSION):
                self.top_status.setText(f"已是最新版 v{APP_VERSION}")
                QMessageBox.information(
                    self, "检查软件更新",
                    f"当前已是最新版 v{APP_VERSION}（GitHub 最新 {release['tag']}）。")
                return
            self.top_status.setText(f"发现新版 {release['tag']}")
            ReleaseNotesDialog(release, parent=self,
                               on_deploy=lambda: self._download_self_update(release)).exec()

        def on_failure(message):
            self.top_status.setText("检查软件更新失败")
            QMessageBox.warning(self, "检查软件更新", message)

        worker.succeeded.connect(on_success)
        worker.failed.connect(on_failure)
        worker.start()

    def _download_self_update(self, release):
        target = self_update.install_dir()
        if target is None:
            QDesktopServices.openUrl(QUrl(release["html_url"]))
            return
        confirm = QMessageBox.question(
            self, "云端更新",
            f"将下载 {release['tag']} 并自动替换当前软件后重启。\n"
            "下载包会先按 SHA256SUMS.txt 校验，校验不通过不会安装。继续吗？")
        if confirm != QMessageBox.Yes:
            return
        self.top_status.setText("正在下载新版…")

        def work(w):
            staged = self_update.download_and_stage(
                release, app_data_dir() / "updates",
                log=w.write_log, progress=w.set_progress)
            return staged

        worker = Worker(work, self)
        self._update_worker = worker

        def on_success(staged):
            self_update.apply_update(Path(staged), target)
            QMessageBox.information(self, "云端更新", "新版已准备好，软件将自动重启完成更新。")
            QApplication.quit()

        def on_failure(message):
            self.top_status.setText("云端更新失败")
            QMessageBox.warning(self, "云端更新", message)

        worker.succeeded.connect(on_success)
        worker.failed.connect(on_failure)
        worker.start()

    def apply_language(self, language, save=True):
        language = i18n.set_language(language)
        if save:
            QSettings(ORG_NAME, APP_NAME).setValue("language", language)
        index = self.language_combo.findData(language)
        if index >= 0 and self.language_combo.currentIndex() != index:
            self.language_combo.blockSignals(True)
            self.language_combo.setCurrentIndex(index)
            self.language_combo.blockSignals(False)
        self.sidebar.setFixedWidth(248 if language == "en" else 218)
        i18n.apply_to_widget(self)
        if hasattr(self, "help_page"):
            self.help_page.refresh_report()
        if hasattr(self, "modifier_page"):
            self.modifier_page.refresh_source_label()
            i18n.apply_to_widget(self.modifier_page)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls() if event.mimeData() else []
        if any(url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in custom_mod.SUPPORTED_SUFFIXES
               for url in urls):
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [
            url.toLocalFile() for url in event.mimeData().urls()
            if url.isLocalFile() and Path(url.toLocalFile()).suffix.lower() in custom_mod.SUPPORTED_SUFFIXES
        ]
        if paths:
            event.acceptProposedAction()
            self.navigate(self.page_index["modifier"])
            self.modifier_page.handle_dropped_archives(paths)

    def navigate(self, index):
        self.stack.setCurrentIndex(index)
        self.nav_buttons[index].setChecked(True)
        if index == self.page_index.get("runtime") and hasattr(self, "runtime_page"):
            page = self.runtime_page
            # 首次进入“运行库检查”页时按一键部署同一流程自动检索启动器目录
            if not page._auto_located and not page._busy and not page._locating:
                QTimer.singleShot(50, lambda: page.auto_locate(silent=True))

    def open_runtime_check(self, path=None):
        if path:
            self.runtime_page._auto_located = True
        self.runtime_page.set_root(path or self.deploy_page.root_path or self.deploy_page.target.text())
        self.navigate(self.page_index["runtime"])
        if path:
            self.runtime_page.start_check()

    def set_busy(self, text):
        self.current_busy = text
        self.top_status.setText(text)
        self.bottom_status.setText(text)

    def run_task(self, function, on_done=None, on_error=None, busy_text="正在处理", log_to_deploy=True):
        worker = Worker(function, self)
        self.workers.append(worker)
        self.set_busy(busy_text)
        if log_to_deploy:
            worker.log.connect(self.deploy_page.append_log)
        worker.progress.connect(self.deploy_page.set_progress)
        worker.step.connect(self.deploy_page.set_step)
        worker.confirmRequested.connect(self.handle_worker_confirm)
        worker.succeeded.connect(lambda result: self.finish_task(worker, result, on_done, on_error))
        worker.failed.connect(lambda message: self.fail_task(worker, message, on_error))
        worker.start()
        return worker

    def handle_worker_confirm(self, title, message):
        worker = self.sender()
        answer = QMessageBox.question(self, title, message, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        worker.set_confirm_reply(answer == QMessageBox.Yes)

    def finish_task(self, worker, result, on_done, on_error):
        self.cleanup_worker(worker)
        self.top_status.setText("已完成")
        self.bottom_status.setText("操作已完成")
        if on_done:
            try:
                on_done(result)
            except Exception as exc:
                self.fail_task(None, human_error(exc), on_error)

    def fail_task(self, worker, message, on_error):
        if worker:
            self.cleanup_worker(worker)
        self.top_status.setText("需要处理")
        self.bottom_status.setText(message)
        if on_error:
            on_error(message)
        else:
            QMessageBox.warning(self, "操作未完成", message)

    def cleanup_worker(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)
        worker.deleteLater()

    def closeEvent(self, event):
        QSettings(ORG_NAME, APP_NAME).setValue("geometry", self.saveGeometry())
        if self.workers:
            QMessageBox.warning(self, "任务仍在运行", "部署、更新或检查尚未结束。为避免文件损坏，请等待任务完成后再关闭软件。")
            event.ignore()
            return
        event.accept()


STYLE = """
* { font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 13px; color: #20293b; }
QMainWindow, QWidget { background: #f4f6fa; }
QFrame#sidebar { background: #121a2b; }
QLabel { background: transparent; }
QLabel#brandName { color: #ffffff; font-family: "Segoe UI", sans-serif; font-size: 20px; font-weight: 800; letter-spacing: 2px; }
QLabel#brandSub { color: #9ca9bf; font-size: 12px; }
QLabel#navCaption { color: #6f7e98; font-size: 11px; padding-left: 10px; }
QPushButton#navButton { background: transparent; color: #aebbd0; border: 0; border-radius: 9px; text-align: left; padding-left: 16px; font-weight: 600; }
QPushButton#navButton:hover { background: #1b2740; color: #ffffff; }
QPushButton#navButton:checked { background: #6c5ce7; color: #ffffff; }
QLabel#versionText { color: #63728b; font-family: "Consolas", monospace; font-size: 10px; line-height: 1.6; padding: 10px; }
QLabel#pageTitle { font-size: 25px; font-weight: 750; color: #152037; }
QLabel#muted { color: #6d788c; font-size: 12px; }
QLabel#mutedSmall { color: #7d889b; font-size: 11px; }
QLabel#topStatus { color: #66748a; font-size: 12px; }
QToolButton#toolbarButton { background: #ffffff; border: 1px solid #e1e6ef; border-radius: 8px; padding: 7px 12px; color: #4f5c72; }
QToolButton#toolbarButton:hover { border-color: #8f7cf0; color: #604ad7; }
QFrame[card="true"] { background: #ffffff; border: 1px solid #e4e9f1; border-radius: 13px; }
QFrame#hero { background: #6757db; border: 0; border-radius: 14px; }
QLabel#heroTitle { color: #ffffff; font-size: 24px; font-weight: 750; }
QLabel#heroSubtitle { color: #ded9ff; font-size: 12px; }
QPushButton#heroButton { background: #ffffff; color: #5945cf; border: 0; border-radius: 10px; font-size: 14px; font-weight: 750; padding: 10px 18px; }
QPushButton#heroButton:hover { background: #f0edff; }
QPushButton#heroTutorialButton { background: #7d6fe4; color: #ffffff; border: 1px solid #a79cf0; border-radius: 10px; font-size: 14px; font-weight: 700; padding: 10px 16px; }
QPushButton#heroTutorialButton:hover { background: #8c7fea; border-color: #c3bbf7; }
QPushButton[stepRun="true"] { background: #f3f1ff; color: #5a48d6; border: 1px solid #d9d2fb; border-radius: 9px; padding: 1px 7px; font-size: 10px; font-weight: 700; min-height: 0; }
QPushButton[stepRun="true"]:hover { background: #e8e3ff; border-color: #a99af5; }
QPushButton[stepRun="true"]:disabled { background: #f5f6fa; color: #a8b0c0; border-color: #e3e7ef; }
QPushButton#douyinButton { background: #fff0f6; color: #d6336c; border: 1px solid #ffc2d6; border-radius: 10px; padding: 8px 14px; font-weight: 700; }
QPushButton#douyinButton:hover { background: #ffe3ee; border-color: #ff9fbe; }
QLabel#stepNumber { color: #8a72ee; font-family: "Segoe UI", sans-serif; font-size: 19px; font-weight: 800; }
QLabel#stepTitle { font-size: 14px; font-weight: 700; }
QLabel#stepWaiting { color: #98a2b3; font-size: 11px; }
QLabel#stepRunning { color: #6c5ce7; font-size: 11px; font-weight: 700; }
QLabel#stepOk { color: #16856b; font-size: 11px; font-weight: 700; }
QLabel#stepWarning { color: #c78020; font-size: 11px; font-weight: 700; }
QLabel#stepError { color: #d14343; font-size: 11px; font-weight: 700; }
QLabel#sectionTitle { font-size: 15px; font-weight: 700; color: #243047; }
QLabel#fieldLabel { color: #536177; font-weight: 600; }
QLabel#envText { color: #4d5b71; font-size: 12px; padding: 3px 0; }
QLineEdit, QComboBox, QSpinBox { background: #f8f9fc; border: 1px solid #dfe5ee; border-radius: 8px; padding: 8px 10px; min-height: 20px; selection-background-color: #7b68e8; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #8c79ee; background: #ffffff; }
QComboBox { padding-right: 30px; }
QComboBox::drop-down { border: 0; width: 28px; }
QComboBox::down-arrow { image: url("__CHEVRON__"); width: 14px; height: 9px; }
QSpinBox { padding-right: 28px; font-family: "Microsoft YaHei UI", sans-serif; font-size: 16px; font-weight: 400; }
QSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 26px; border: 0; border-top-right-radius: 8px; background: transparent; }
QSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 26px; border: 0; border-bottom-right-radius: 8px; background: transparent; }
QSpinBox::up-button:hover, QSpinBox::down-button:hover { background: #eef0f6; }
QSpinBox::up-arrow { image: url("__CHEVRON_UP__"); width: 12px; height: 8px; }
QSpinBox::down-arrow { image: url("__CHEVRON__"); width: 12px; height: 8px; }
QPushButton { background: #6c5ce7; color: #ffffff; border: 0; border-radius: 8px; padding: 9px 16px; font-weight: 650; }
QPushButton:hover { background: #5d4bd7; }
QPushButton:disabled { background: #b8b2d7; color: #eeecf7; }
QPushButton[secondary="true"] { background: #eef0f6; color: #4a586e; border: 1px solid #e0e5ee; }
QPushButton[secondary="true"]:hover { background: #e4e7f0; color: #5d4bd7; }
QPushButton[textButton="true"] { background: transparent; color: #6956db; padding: 5px 0; text-align: left; }
QPushButton[textButton="true"]:hover { color: #4935bd; }
QPushButton[presetButton="true"] { background: #f8f9fc; color: #3f4b63; border: 1px solid #dfe5ee; padding: 8px 10px; font-weight: 650; }
QPushButton[presetButton="true"]:hover { border-color: #b9aef5; background: #f4f2ff; color: #5a48d6; }
QPushButton[presetButton="true"]:checked { border-color: #6757db; background: #efedff; color: #5546c9; }
QPushButton[modifierChoice="true"] { background: #ffffff; color: #2a3550; border: 1px solid #e1e6ef; border-radius: 11px; padding: 8px 14px; text-align: left; font-weight: 650; }
QPushButton[modifierChoice="true"]:hover { border-color: #b9aef5; background: #faf9ff; color: #2a3550; }
QPushButton[modifierChoice="true"]:checked { background: #f1eeff; border: 1px solid #6c5ce7; color: #4b3bc4; }
QLabel#tagPill { background: #eef0f6; color: #4a586e; border-radius: 8px; padding: 5px 10px; font-size: 11px; font-weight: 650; }
QLabel#tagPillAccent { background: #fff3dc; color: #9a6412; border-radius: 8px; padding: 5px 10px; font-size: 11px; font-weight: 700; }
QPushButton#donateButton { background: #fff0f4; color: #d94976; border: 1px solid #ffd7e2; padding: 7px 16px; }
QPushButton#donateButton:hover { background: #ffe5ed; }
QProgressBar { background: #e3e7ef; border: 0; border-radius: 4px; height: 8px; }
QProgressBar::chunk { background: #6c5ce7; border-radius: 4px; }
QPlainTextEdit { background: #f8f9fc; border: 1px solid #e1e6ee; border-radius: 8px; padding: 8px; font-family: "Microsoft YaHei UI", sans-serif; font-size: 11px; color: #445168; }
QFrame#dropZone { background: #f7f5ff; border: 2px dashed #b7a9f1; border-radius: 14px; }
QFrame#dropZone[dragActive="true"] { background: #ece7ff; border-color: #6c5ce7; }
QLabel#dropTitle { font-size: 20px; font-weight: 750; color: #4d3eb7; }
QLabel#filePill { background: #ebe7fb; color: #5b4bae; border-radius: 8px; padding: 6px 10px; font-size: 11px; }
QLabel#summaryBanner { background: #fff5e8; color: #9b6319; border: 1px solid #f5dfbd; border-radius: 9px; padding: 12px; font-weight: 650; }
QLabel#summaryBanner[ok="true"] { background: #eaf8f3; color: #14775f; border-color: #c8e9dd; }
QTreeWidget { background: #ffffff; border: 1px solid #e1e6ef; border-radius: 10px; alternate-background-color: #f8f9fc; padding: 5px; }
QTreeWidget::item { padding: 6px; border-bottom: 1px solid #f0f2f6; }
QHeaderView::section { background: #f0f2f7; color: #536177; border: 0; padding: 8px; font-weight: 700; }
QFrame#separator { color: #e4e8ef; max-height: 1px; }
QPushButton#imageButton { background: #f7f8fb; border: 1px solid #e1e6ee; border-radius: 8px; padding: 4px; }
QLabel#donateTitle { font-size: 28px; font-weight: 800; color: #5b45cc; }
QLabel#helpText { font-size: 13px; color: #46546a; line-height: 1.6; }
QScrollArea { background: transparent; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #cbd2de; border-radius: 4px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QCheckBox { color: #526076; spacing: 8px; background: transparent; }
QToolTip { background: #172136; color: #ffffff; border: 0; padding: 6px; }
"""


def _file_fingerprint(path):
    target = Path(path)
    if not target.is_file():
        return {"available": False, "bytes": 0, "sha256": ""}
    digest = hashlib.sha256()
    with target.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return {"available": True, "bytes": target.stat().st_size, "sha256": digest.hexdigest()}


def self_check(output_path):
    """打包后自检：把内嵌资源状态写入指定 JSON 文件后退出，不启动界面。"""
    runtime = _file_fingerprint(backend.embedded_runtime_package())
    payload = _file_fingerprint(menyoo.payload_package())
    kerosene_payload = _file_fingerprint(kerosene.payload_package())
    data = {
        "app": APP_NAME,
        "version": APP_VERSION,
        "frozen": bool(getattr(sys, "frozen", False)),
        "runtime_embedded": runtime,
        "menyoo_embedded": payload,
        "menyoo_payload_expected_sha256": menyoo.PAYLOAD_SHA256,
        "menyoo_payload_matches": payload["sha256"].lower() == menyoo.PAYLOAD_SHA256,
        "menyoo_modes": sorted(menyoo.MODES),
        "kerosene_embedded": kerosene_payload,
        "kerosene_payload_expected_sha256": kerosene.PAYLOAD_SHA256,
        "kerosene_payload_matches": kerosene_payload["sha256"].lower() == kerosene.PAYLOAD_SHA256,
        "kerosene_version": kerosene.KEROSENE_VERSION,
        "kerosene_note": kerosene.NOTE,
        "tutorials": {kind: _file_fingerprint(tutorial_video_path(kind) or "") for kind in TUTORIAL_VIDEOS},
        "modifier_sources": {
            kind: {"author": info["author"], "repo_url": info["repo_url"]}
            for kind, info in modifier_updates.SOURCES.items()
        },
        "repo_url": self_update.REPO_URL,
        "mod_doc": {"author": MOD_DOC_AUTHOR, "douyin": MOD_DOC_AUTHOR, "url": MOD_DOC_URL},
    }
    Path(output_path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


def startup_check(output_path):
    """启动耗时自检：不显示到用户桌面（配合 QT_QPA_PLATFORM=offscreen）测量到主窗口就绪的耗时。"""
    started = time.perf_counter()
    app = build_app([sys.argv[0]])
    window = MainWindow()
    window.show()
    app.processEvents()
    elapsed = time.perf_counter() - started
    data = {
        "app": APP_NAME,
        "version": APP_VERSION,
        "frozen": bool(getattr(sys, "frozen", False)),
        "startup_seconds": round(elapsed, 3),
        "window_title": window.windowTitle(),
    }
    Path(output_path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    window.close()
    app.processEvents()
    return 0


def build_app(argv):
    i18n.install_qt_patches()
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setStyle("Fusion")
    font_family = load_app_font()
    stylesheet = STYLE.replace("Microsoft YaHei UI", font_family).replace(
        "__CHEVRON_UP__", resource_path("chevron-up.png").replace("\\", "/")
    ).replace(
        "__CHEVRON__", resource_path("chevron-down.png").replace("\\", "/")
    )
    app.setStyleSheet(stylesheet)
    app.setFont(QFont(font_family, 9))
    return app


def main():
    for flag, func, default_name in (
        ("--self-check", self_check, "vodka-deployer-selfcheck.json"),
        ("--startup-check", startup_check, "vodka-deployer-startup.json"),
        ("--shortcut-check", shortcut_check, "vodka-deployer-shortcut.json"),
        ("--repair-shortcuts", repair_shortcuts_check, "vodka-deployer-repair.json"),
    ):
        if flag in sys.argv:
            index = sys.argv.index(flag)
            output = sys.argv[index + 1] if len(sys.argv) > index + 1 else str(Path.cwd() / default_name)
            try:
                raise SystemExit(func(output))
            except SystemExit:
                raise
            except Exception:
                try:
                    Path(output + ".err.txt").write_text(traceback.format_exc(), encoding="utf-8")
                except Exception:
                    pass
                raise SystemExit(1)
    if sys.platform != "win32":
        raise SystemExit("此软件仅支持 Windows。")
    if getattr(sys, "frozen", False):
        # 运行目录版 EXE 时自动生成/刷新本软件快捷方式，并修复桌面已有的“VODKA 启动器.lnk”空白图标/失效目标；失败不影响主流程，只写日志。
        try:
            outcome = repair_desktop_shortcuts()
            if outcome["errors"]:
                raise RuntimeError("\n".join(outcome["errors"]))
        except Exception:
            try:
                log_dir = app_data_dir() / "logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                (log_dir / "app-shortcut.log").write_text(traceback.format_exc(), encoding="utf-8")
            except Exception:
                pass
    app = build_app(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
