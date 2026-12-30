import os
import sys
import json
import time
import hashlib
import traceback
import threading
import shutil
import html as _html
import math
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QThread, Signal, QSettings, QSize, QTimer, QUrl, QLocale, QRect, QRectF, QPointF, QEvent, QElapsedTimer
from PySide6.QtGui import QIcon, QPixmap, QFont, QColor, QPainter, QDesktopServices, QFontDatabase, QPen, QBrush, QPolygonF, QLinearGradient
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGridLayout, QStackedWidget, QLineEdit,
    QFileDialog, QGraphicsDropShadowEffect, QMessageBox, QPlainTextEdit, QProgressBar, QSizePolicy,
    QScrollArea, QDialog, QComboBox, QSpinBox, QCheckBox, QTreeWidget,
    QTreeWidgetItem, QHeaderView, QAbstractItemView, QButtonGroup,
    QToolButton, QSpacerItem, QBoxLayout
)

import backend
import compat_patch
import custom_mod
import i18n
import modifier_updates
import self_update
import kerosene
import menyoo
import nvapi
import runtime_check
import vodka_layout

APP_NAME = "VODKA 一键部署助手"
APP_VERSION = "1.9.5"
ORG_NAME = "VodkaDeployer"
# 问题反馈 QQ 群（作者公开群号，三个群任选其一加入反馈）
QQ_FEEDBACK_GROUPS = ("872831168", "1081499370", "1132249913")

SOFTWARE_UPDATES = [
    ("1.9.5", "2026-12-30", [
        "【快捷方式去重】桌面快捷方式不再越开越多：每次打开软件、部署/更新/回退、点「桌面快捷方式」按钮前，先检查桌面和部署目标文件夹里是否已有同类快捷方式（按指向和名称判定，含带旧版本号和「(1)/副本」重复件）；已有且指向正确就原样保留、不新建不重写，指向旧版的只更新这一个（改名+刷新指向），完全没有才在桌面加一个，桌面重复件自动清理。",
        "【LMB 修改器布局修正】Menyoo / Kerosene 部署到 LMB 时改走实锤的正确层：根目录 plugins\\（Kerosene 另配根目录 xinput1_4.dll + ViceHook.dll 桥绑定，并确认 vise.ini 的 enable_overlay=true），不再误装到根目录 mods\\ 或 bin\\plugins\\；旧版误装文件部署时自动移到备份。VODKA 仍是 mods\\ 不变。内嵌 DLSS5+MFG 兼容补丁保持 v20。",
        "【问题反馈】顶部入口改为「问题反馈」：弹窗顶部直接列出作者三个 QQ 群号（872831168 / 1081499370 / 1132249913），点「复制群号」即可复制，加群反馈问题最快；原功能申请表单保留在弹窗下方。",
        "【LMB 全面兼容】LMB（Larp More Better）现在和 VODKA 一样全流程可用：一键部署可拖入/扫描 LMB 全量包并部署、桌面放「LMB 启动器 v版本号」快捷方式；更新页支持 LMB 包覆盖更新/回退（备份旧文件、保留 lmb.toml/larp.exe/mods，不误改 VODKA 启动器配置）；运行库页对 LMB 做关键文件完整性检查（larp-launcher.exe、tools\\larp_runtime.dll 等），VODKA 专属运行库（DLSS/MFG 等）明确显示不适用而非缺失；修改器/Mod 页对 LMB 放行+警告；智能检测能认出 LMB 安装与未 Prepare 状态；桌面快捷方式按钮对 LMB 同样有效。DLSS5+MFG 兼容补丁是 VODKA 专属，对 LMB 显示不适用并拦截误装。注意：LMB 修改器按根目录 plugins\\ 布局部署（Kerosene 已实测可呼出）；Menyoo 在 LMB 上仍未实测，可能无法呼出或崩溃，谨慎使用。",
    ]),
    ("1.9.4", "2026-12-29", [
        "【LMB 识别】修改器部署页新增 LMB（Larp More Better）目标识别：手动选择或自动查找（快捷方式）能认出 LMB 目录并显示分支名，Menyoo / Kerosene 可部署到 LMB 的 mods\\（Kerosene 另写根目录 xinput1_4.dll），旧文件先备份。LMB 还没完成首次准备（Prepare to Play）时会明确提示先准备完再部署，不硬装。注意：LMB 0.9.1 原生运行时对 Menyoo/Kerosene 兼容性未验证，可能无法呼出或崩溃，部署确认与日志都会警告，实测通过前请谨慎使用。",
    ]),
    ("1.9.3", "2026-12-29", [
        "【桌面快捷方式按钮】一键部署页底部快捷条新增「桌面快捷方式」按钮：点一下同时在桌面放置/刷新启动器（带分支+版本名，如「VODKA 启动器 v0.7.1」）与部署助手两个快捷方式，旧版本/旧分支的快捷方式自动清理；找不到 VODKA 目录时只放部署助手那个并弹窗说明原因。",
    ]),
    ("1.9.2", "2026-12-29", [
        "【桌面快捷方式】更新/回退与一键部署之后，桌面自动放对应分支+版本的启动器快捷方式（如从 Vodka Continued 1.1.3 回退官方 0.7.1，桌面就是「VODKA 启动器 v0.7.1」；Continued 是「Vodka Continued 启动器 v1.1.3」，RDNA 同理），旧版本/旧分支的启动器快捷方式自动清理，不再留一堆指错版本的快捷方式。",
        "【启动器配置同步】真正部署/更新了全量包时，启动器配置同步指向刚部署版本的主程序（写前自动备份原配置），避免回退后启动器还指着旧分支 exe、着色器版本对不上崩溃；跳过解压、智能检测、运行库修复不会改配置，不冲掉 DLSS5+MFG 兼容补丁的设置。",
    ]),
    ("1.9.1", "2026-12-28", [
        "【新专栏】新增左侧独立页签「DLSS5+MFG 兼容」：一键安装 DLSS5+MFG 兼容补丁 v20（补丁作者：华 / 凌柒穗），解决 RTX 40 系不能同时使用 MFG 多帧生成和 DLSS 5 的崩溃问题，神经渲染强度可开到 100%；仍会有微微闪烁，但是可以接受。RTX 20/30 系不适用，RTX 50 系原生支持不需要；卸载一键切回原 exe。",
    ]),
    ("1.9.0", "2026-12-28", [
        "【大版本】整个界面打散重做：石墨黑科技主题（青色霓虹、等宽标签、HUD 细线），左侧细导航栏 + 顶部状态条，部署步骤改右侧竖向时间线，路径与环境合并主列，日志改底部抽屉条。",
        "【主题切换】顶部状态条新增「经典 / 科技」主题切换：经典紫蓝与新科技石墨青双主题，点选立即生效并自动保存，下次打开保持上次选择。",
        "【实用功能】新增快捷条：一键打开部署/启动器目录与 Mod 文档、复制诊断信息、目标磁盘剩余空间显示、上次部署时间记录。",
        "【新专栏】新增「Mod 部署」：重生游戏 Mod 文档全部 62 个 Mod 一次列全（游戏本体/启动器/修改器/角色/车辆/汉化/玩法），每个带备注与网盘跳转口，下载后拖入任意位置自动部署。",
        "【启动器选择】扫描到的所有启动器版本与分支（官方版 / Vodka Continued / Vodka RDNA AMD 分支、已安装 / 全量包）下拉列出，选哪个部署哪个；包名没版本号时自动读包内 CHANGELOG、所在文件夹版本号，不再显示未知版本。",
        "【AMD 兼容】一键部署第 3 步自动跳过，开始前弹窗提醒检查驱动版本并可一键打开 AMD 官网驱动页；环境页正确显示 AMD 显卡名；AMD 显卡时 RDNA 分支排最前。",
        "【修改器】Menyoo DX12 与 Kerosene 内置载荷更新到原仓库最新版；检查更新后可下拉选择近 30 个历史版本部署（原作者 joeplenty / ACDevkit）。",
        "【离线全家桶】离线运行库包按最新清单更新（MFG Unlocker 1.8.1 等），DLSS 5 Neural Rendering 双版本（RTX 50 签名版 + RTX 20/30/40 兼容版）内置，VC++ 与 WebView2 离线安装包内置，断网也能装齐。",
        "【智能检测】运行库页顶部智能汇总：自动找全部 VODKA 安装并排序（启动器当前优先、排除备份），按显卡型号推荐分支与相关可选组件（AMD→RDNA/FSR，RTX 50→DLSS5 签名版、20/30/40→兼容版），多安装/版本不符/目录不一致直接大白话提示并给一键修复建议。",
        "【桌面快捷方式】一键部署第 4 步在桌面固定生成/覆盖“VODKA 启动器”快捷方式，目标与工作目录都指向刚部署的最新全量包目录，图标取启动器本身，并清理旧版本号快捷方式；智能检测确认启动器目录、运行库一键修复后也会同步更新，日志写明快捷方式与目标路径。",
        "【防装错目录】部署/运行库检查前自动与启动器实际使用的目录对账：不一致时弹窗列出两个路径，可改用启动器目录；运行库页顶部常显两个目录对照，部署后还会复查启动器目录。",
        "【修复】运行库检查定位跳过备份文件夹不再误报缺失；可选组件不匹配也会补齐；部署助手自己的包不再被误扫成启动器。",
        "【启动器打不开】运行库检查页一键清会话锁，不用重启电脑。",
        "【英文界面】补齐 84 条漏译，修复文字截断显示不全，顶部栏紧凑化不挤压。",
        "【界面细节】赞赏作者移到顶部显眼位置，顶部不再与左侧导航重复，导航文字加粗加大。",
        "【科技 HUD】科技主题加满功能性 HUD：面板角括号框与扫描网格、CPU/内存/磁盘实时遥测（环形表+分段条）、GPU/驱动/VODKA 状态 LED、部署进度环形表与分段进度条、时间线节点环、电路走线分隔、切角主按钮、日志时间戳高亮。",
        "【科技 HUD+】再加密一层：CPU/内存历史波形图、导航轨雷达扫描、六边形状态芯片、面板边缘刻度尺、鼠标坐标读数、指挥面板扫描线、底部数据跑马条，环形表改分段弧。",
        "【元素补全】科技主题补回品牌名/副名、功能导航标题与作者署名（作者 / 抖音：凌霜镜），与经典主题逐项对齐不漏项。",
        "【流畅度】HUD 动效提至 60 帧：静态网格/角框/雷达底图缓存成图，扫描线/跑马/雷达只重绘自身小区域，科技主题去掉整卡模糊阴影特效（经典保留），遥测数值不变不重绘。",
    ]),
    ("1.8.7", "2026-12-28", [
        "AMD 显卡兼容：一键部署第 3 步自动跳过；开始部署前弹窗提醒 AMD 用户自己检查驱动版本并去 AMD 官网手动更新（可一键打开官网驱动页，也可直接继续）；环境页也能正确显示 AMD 显卡名。",
        "新增「Mod 部署」专栏：重生游戏 Mod 文档全部 62 个 Mod 列出，每个带网盘跳转口，下载后拖入任意位置自动部署。",
        "修复英文界面文字显示不全：窗口最小宽度加大，字段标签不再固定宽度截断。",
        "界面优化：赞赏作者移到顶部显眼位置，顶部不再重复左侧功能导航，导航文字加粗加大，整体字重与对比度提升。",
        "修改器页：Menyoo DX12 / Kerosene 内置载荷更新到原仓库最新版；检查更新后可下拉选择历史版本部署（原作者 joeplenty / ACDevkit）。",
        "新增“选择启动器版本”：扫描到的所有启动器版本号与对应分支（官方版 / Vodka Continued / Vodka RDNA AMD 分支、已安装 / 全量包）全部列出，选哪个就部署哪个，不再只能自动选最新版；AMD 显卡时 RDNA 分支排最前。",
    ]),
    ("1.8.6", "2026-12-28", [
        "修复运行库检查自动定位可能选中备份文件夹（backup）导致误报大量缺失：定位时跳过备份目录，优先选带运行库的真正安装目录。",
        "DLSS 5 Neural Rendering 两个版本（RTX 50 签名版 + RTX 20/30/40 兼容版）内置进离线运行库包，运行库检查也补查这两项，断网也能装齐 DLSS5。",
        "一键部署第 3 步加 AMD 备注：AMD 驱动需要手动去 AMD 官网下载更新，不想更新可直接跳过第三步；检测到 AMD 显卡时第三步自动跳过，直接进入第四步。",
    ]),
    ("1.8.5", "2026-12-27", [
        "运行库检查页新增「修复启动器打不开（清会话锁）」：关游戏后再开启动器提示“会话正在使用中”时，一键结束残留进程并清理会话锁，不用重启电脑。",
        "内置离线运行库包按当前清单更新（DLSS/Streamline/MFG Unlocker 1.8.1/FSR/XeSS/SDL3/D3D12 及可选 RR/Late Warp/INT8），VC++ x64/x86 与 WebView2 离线安装包一并内置，运行库部署/修复全程不用联网（国内连不上 GitHub 也不怕）；一键部署后可选组件不匹配也会联网补齐，不再只查必需项。",
    ]),
    ("1.8.4", "2026-12-27", [
        "官方版与 Vodka Continued 并存时再加一道保险：启动器配置两种写法都认，部署目标与启动器当前使用的安装不一致时先弹窗警告确认，不再静默装错目录；Menyoo 载荷里的打包残留日志 plugins.log 不再部署。",
        "移除更新工具的「从官网获取全量包」：官网已停，更新改为拖入或选择已有的官方 / Vodka Continued 等分支全量包。",
        "左下角作者署名改大加粗，一眼能看清。",
    ]),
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
    """刷新本软件桌面快捷方式，并修复桌面已有但图标为空白文档/目标失效的启动器快捷方式（重建为当前分支+版本名）。"""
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


def _clear_layout(layout):
    """Detach all widgets/layouts from a layout without deleting widgets."""
    while layout.count():
        item = layout.takeAt(0)
        if item.layout() is not None:
            _clear_layout(item.layout())
            item.layout().deleteLater()
        elif item.widget() is not None:
            item.widget().hide()


# ===== 科技主题 HUD：功能性科幻元素（经典主题全部不绘制/隐藏）=====
CURRENT_THEME = "tech"
HUD_CYAN = QColor(14, 124, 150)
HUD_TEAL = QColor(10, 125, 100)
HUD_AMBER = QColor(185, 130, 10)
HUD_RED = QColor(201, 42, 75)
HUD_LINE = QColor(14, 124, 150, 150)
HUD_FAINT = QColor(14, 124, 150, 42)


def _is_tech():
    return CURRENT_THEME == "tech"


def _hud_color(pct, invert=False):
    """pct=占用率；invert 时 pct=剩余率（越低越危险）。"""
    danger = pct <= 12 if invert else pct >= 90
    warn = pct <= 25 if invert else pct >= 75
    return HUD_RED if danger else HUD_AMBER if warn else HUD_CYAN


_HUD_FRAME_CACHE = {}


def _widget_on_screen(widget):
    """可见且在滚动区视口内才跑动画，避免离屏重绘。"""
    return widget.isVisible() and not widget.visibleRegion().isEmpty()


def draw_hud_frame(painter, rect, brackets=True, grid=False):
    """角括号框 + 切角强调 + 十字准星 + 可选扫描网格（全部手绘，无生僻字形）。

    静态图案按尺寸缓存成 QPixmap：每帧只贴图，不再逐线重画刻度/网格
    （此前每张卡、整页、主窗口每次重绘都要画几百条线）。"""
    if not _is_tech() or rect.width() < 40 or rect.height() < 30:
        return
    w = int(math.ceil(rect.width())) + 1
    h = int(math.ceil(rect.height())) + 1
    try:
        dpr = float(painter.device().devicePixelRatioF())
    except Exception:
        dpr = 1.0
    key = (w, h, brackets, grid, round(dpr, 2))
    pixmap = _HUD_FRAME_CACHE.get(key)
    if pixmap is None:
        if len(_HUD_FRAME_CACHE) > 96:
            _HUD_FRAME_CACHE.clear()
        pixmap = QPixmap(max(1, int(w * dpr)), max(1, int(h * dpr)))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.transparent)
        frame_painter = QPainter(pixmap)
        _draw_hud_frame_uncached(frame_painter, QRectF(0.5, 0.5, w - 1, h - 1), brackets, grid)
        frame_painter.end()
        _HUD_FRAME_CACHE[key] = pixmap
    painter.drawPixmap(QPointF(rect.x() - 0.5, rect.y() - 0.5), pixmap)


def _draw_hud_frame_uncached(painter, rect, brackets=True, grid=False):
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    if grid:
        painter.setPen(QPen(QColor(14, 124, 150, 16), 1))
        gx = x + 24
        while gx < x + w - 4:
            painter.drawLine(int(gx), int(y + 4), int(gx), int(y + h - 4)); gx += 24
        gy = y + 24
        while gy < y + h - 4:
            painter.drawLine(int(x + 4), int(gy), int(x + w - 4), int(gy)); gy += 24
    # 面板边缘刻度尺：上/下短刻度 + 长刻度，左边缘同步
    painter.setPen(QPen(QColor(14, 124, 150, 70), 1))
    tx = x + 28
    while tx < x + w - 20:
        long_tick = int(tx - x) % 140 < 28
        length = 7 if long_tick else 4
        painter.drawLine(QPointF(tx, y + 1), QPointF(tx, y + 1 + length))
        painter.drawLine(QPointF(tx, y + h - 1), QPointF(tx, y + h - 1 - length))
        tx += 28
    ty = y + 28
    while ty < y + h - 20:
        length = 7 if int(ty - y) % 140 < 28 else 4
        painter.drawLine(QPointF(x + 1, ty), QPointF(x + 1 + length, ty))
        ty += 28
    if brackets:
        arm, inset = 16, 1.5
        painter.setPen(QPen(HUD_CYAN, 2))
        for cx, cy, dx, dy in ((x + inset, y + inset, 1, 1), (x + w - inset, y + inset, -1, 1),
                               (x + inset, y + h - inset, 1, -1), (x + w - inset, y + h - inset, -1, -1)):
            painter.drawLine(QPointF(cx, cy), QPointF(cx + dx * arm, cy))
            painter.drawLine(QPointF(cx, cy), QPointF(cx, cy + dy * arm))
        # 右上切角三角强调
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(14, 124, 150, 90)))
        painter.drawPolygon(QPolygonF([QPointF(x + w - 18, y + 1), QPointF(x + w - 1, y + 1),
                                       QPointF(x + w - 1, y + 18)]))
        # 左下十字准星
        painter.setPen(QPen(HUD_LINE, 1))
        cx, cy = x + 12, y + h - 12
        painter.drawLine(QPointF(cx - 5, cy), QPointF(cx + 5, cy))
        painter.drawLine(QPointF(cx, cy - 5), QPointF(cx, cy + 5))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(cx, cy), 3.2, 3.2)
    painter.restore()


class HudBackgroundWidget(QWidget):
    """主窗口底：柔和浅色 + 扫描网格 + 电路走线（科技）；经典纯色。

    整幅静态背景按窗口尺寸缓存成 QPixmap，重绘只贴图（此前子控件
    每次刷新都可能连带重画全窗网格）。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self._bg_cache = None
        self._bg_key = None

    def paintEvent(self, event):
        painter = QPainter(self)
        if not _is_tech():
            painter.fillRect(event.rect(), QColor(232, 236, 244))
            return
        dpr = self.devicePixelRatioF()
        key = (self.width(), self.height(), round(dpr, 2))
        if self._bg_key != key:
            self._bg_key = key
            pixmap = QPixmap(max(1, int(self.width() * dpr)), max(1, int(self.height() * dpr)))
            pixmap.setDevicePixelRatio(dpr)
            bg = QPainter(pixmap)
            bg.fillRect(QRectF(0, 0, self.width(), self.height()), QColor(226, 231, 238))
            w, h = self.width(), self.height()
            bg.setPen(QPen(QColor(14, 124, 150, 20), 1))
            for gx in range(28, w, 28):
                bg.drawLine(gx, 0, gx, h)
            for gy in range(28, h, 28):
                bg.drawLine(0, gy, w, gy)
            bg.setPen(Qt.NoPen)
            bg.setBrush(QBrush(QColor(14, 124, 150, 55)))
            for gx in range(28, w, 140):
                for gy in range(28, h, 140):
                    bg.drawEllipse(QPointF(gx, gy), 1.8, 1.8)
            bg.setBrush(Qt.NoBrush)
            bg.setPen(QPen(QColor(14, 124, 150, 70), 1.4))
            for sx, sy, dx, dy in ((6, 6, 1, 1), (w - 6, 6, -1, 1), (6, h - 6, 1, -1), (w - 6, h - 6, -1, -1)):
                pts = [QPointF(sx, sy), QPointF(sx + dx * 46, sy), QPointF(sx + dx * 62, sy + dy * 16),
                       QPointF(sx + dx * 62, sy + dy * 52)]
                for a, b in zip(pts, pts[1:]):
                    bg.drawLine(a, b)
                bg.setBrush(QBrush(QColor(226, 231, 238)))
                bg.drawEllipse(pts[-1], 3.4, 3.4)
                bg.setBrush(Qt.NoBrush)
            bg.end()
            self._bg_cache = pixmap
        painter.drawPixmap(event.rect().topLeft(), self._bg_cache, event.rect())


class StatusLed(QWidget):
    """状态 LED：发光环 + 呼吸脉冲，颜色表状态（绿就绪/黄忙/红错/灰未知）。"""
    _COLORS = {"ok": HUD_TEAL, "busy": HUD_AMBER, "error": HUD_RED, "off": QColor(138, 156, 174)}
    def __init__(self, state="ok", parent=None):
        super().__init__(parent)
        self._state = state
        self._phase = 0
        self.setFixedSize(16, 16)
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(50)
    def _tick(self):
        if _is_tech() and _widget_on_screen(self):
            self.update()
    def set_state(self, state):
        state = state if state in self._COLORS else "off"
        if state != self._state:
            self._state = state
            self.update()
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        color = QColor(self._COLORS[self._state])
        c = QPointF(8, 8)
        glow = QColor(color); glow.setAlpha(int(53 + 20 * math.sin(self._clock.elapsed() / 420.0)))
        painter.setPen(Qt.NoPen); painter.setBrush(QBrush(glow))
        painter.drawEllipse(c, 7.4, 7.4)
        painter.setBrush(QBrush(color))
        painter.drawEllipse(c, 3.8, 3.8)
        painter.setBrush(QBrush(QColor(255, 255, 255, 170)))
        painter.drawEllipse(QPointF(6.6, 6.6), 1.2, 1.2)


class SegmentedBar(QWidget):
    """分段遥测条：18 格，占用率变色（青/黄/红），未知显示空槽。"""
    def __init__(self, segments=18, parent=None):
        super().__init__(parent)
        self._pct = None
        self._segments = segments
        self._invert = False
        self.setMinimumHeight(12)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    def set_value(self, pct, invert=False):
        pct = None if pct is None else round(max(0.0, min(100.0, float(pct))))
        if pct == self._pct and invert == self._invert:
            return
        self._pct = pct
        self._invert = invert
        self.update()
    def paintEvent(self, event):
        painter = QPainter(self)
        w, h = self.width(), min(self.height(), 12)
        gap = 2.0
        seg_w = max(2.0, (w - gap * (self._segments - 1)) / self._segments)
        filled = 0 if self._pct is None else round(self._pct / 100 * self._segments)
        color = HUD_CYAN if self._pct is None else _hud_color(self._pct, self._invert)
        for i in range(self._segments):
            x = i * (seg_w + gap)
            if i < filled:
                c = QColor(color); c.setAlpha(150 + int(105 * (i + 1) / max(filled, 1)))
                painter.setBrush(QBrush(c)); painter.setPen(Qt.NoPen)
            else:
                painter.setBrush(QBrush(QColor(14, 124, 150, 26)))
                painter.setPen(QPen(QColor(14, 124, 150, 60), 0.7))
            painter.drawRect(QRectF(x, 1, seg_w, h - 2))


class RingGauge(QWidget):
    """环形仪表：270 度弧 + 刻度 + 中心等宽数值 + 底部标签。"""
    def __init__(self, label, size=76, parent=None):
        super().__init__(parent)
        self._label = label
        self._pct = None
        self._invert = False
        self.setFixedSize(size, size + 22)
    def set_value(self, pct, invert=False):
        pct = None if pct is None else round(max(0.0, min(100.0, float(pct))))
        if pct == self._pct and invert == self._invert:
            return
        self._pct = pct
        self._invert = invert
        self.update()
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        size = self.width()
        rect = QRectF(8, 8, size - 16, size - 16)
        center = rect.center(); radius = rect.width() / 2
        # 刻度
        painter.setPen(QPen(QColor(14, 124, 150, 90), 1.2))
        for i in range(13):
            ang = math.radians(135 + i * 22.5)
            r1, r2 = radius + 2.5, radius + (6 if i % 3 == 0 else 4)
            painter.drawLine(QPointF(center.x() + r1 * math.cos(ang), center.y() + r1 * math.sin(ang)),
                             QPointF(center.x() + r2 * math.cos(ang), center.y() + r2 * math.sin(ang)))
        # 分段弧仪表：24 段弧，亮段=当前值，暗段=剩余量程
        painter.setBrush(Qt.NoBrush)
        segments = 24
        lit = 0 if self._pct is None else round(self._pct / 100 * segments)
        for i in range(segments):
            start_angle = (225 - i * 270 / segments) * 16
            span = -(270 / segments - 2.2) * 16
            if i < lit:
                color = QColor(_hud_color(self._pct, self._invert))
                color.setAlpha(150 + int(105 * (i + 1) / max(lit, 1)))
                painter.setPen(QPen(color, 6, Qt.SolidLine, Qt.FlatCap))
            else:
                painter.setPen(QPen(QColor(14, 124, 150, 34), 6, Qt.SolidLine, Qt.FlatCap))
            painter.drawArc(rect, int(start_angle), int(span))
        painter.setPen(QColor(30, 48, 66))
        painter.setFont(QFont("Consolas", 13, QFont.Bold))
        text = "--" if self._pct is None else f"{self._pct:.0f}%"
        painter.drawText(QRectF(0, center.y() - 11, size, 22), Qt.AlignCenter, text)
        painter.setPen(QColor(10, 99, 122))
        painter.setFont(QFont("Microsoft YaHei UI", 9, QFont.Bold))
        painter.drawText(QRectF(0, size + 3, size, 17), Qt.AlignCenter, self._label)



class SparklineWidget(QWidget):
    """CPU/RAM 历史波形：双线 + 填充 + 网格刻度，数据来自遥测刷新（2 秒一点）。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._cpu = []
        self._ram = []
        self.setFixedHeight(72)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    def push(self, cpu, ram):
        if cpu is not None:
            self._cpu = (self._cpu + [max(0.0, min(100.0, float(cpu)))])[-48:]
        if ram is not None:
            self._ram = (self._ram + [max(0.0, min(100.0, float(ram)))])[-48:]
        self.update()
    def paintEvent(self, event):
        if not _is_tech():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        plot = QRectF(44, 22, max(40, w - 56), h - 42)
        painter.setPen(QPen(QColor(14, 124, 150, 90), 1))
        painter.setBrush(QBrush(QColor(14, 124, 150, 10)))
        painter.drawRect(plot)
        painter.setFont(QFont("Consolas", 8, QFont.Bold))
        for pct in (0, 50, 100):
            yy = plot.bottom() - plot.height() * pct / 100
            painter.setPen(QPen(QColor(14, 124, 150, 45), 1, Qt.DashLine))
            painter.drawLine(QPointF(plot.left(), yy), QPointF(plot.right(), yy))
            painter.setPen(QColor(10, 99, 122))
            painter.drawText(QRectF(0, yy - 7, 40, 14), Qt.AlignRight | Qt.AlignVCenter, f"{pct}%")
        for gx in range(1, 8):
            xx = plot.left() + plot.width() * gx / 8
            painter.setPen(QPen(QColor(14, 124, 150, 32), 1))
            painter.drawLine(QPointF(xx, plot.top()), QPointF(xx, plot.bottom()))
        for series, color, label, ly in ((self._cpu, HUD_CYAN, "CPU", 3), (self._ram, HUD_TEAL, "RAM", 3)):
            if len(series) >= 2:
                pts = []
                for i, value in enumerate(series):
                    xx = plot.left() + plot.width() * i / max(len(series) - 1, 1)
                    yy = plot.bottom() - plot.height() * value / 100
                    pts.append(QPointF(xx, yy))
                fill = QPolygonF(pts + [QPointF(plot.right(), plot.bottom()), QPointF(plot.left(), plot.bottom())])
                fill_color = QColor(color); fill_color.setAlpha(34)
                painter.setPen(Qt.NoPen); painter.setBrush(QBrush(fill_color))
                painter.drawPolygon(fill)
                painter.setBrush(Qt.NoBrush); painter.setPen(QPen(color, 1.8))
                for a, b in zip(pts, pts[1:]):
                    painter.drawLine(a, b)
                painter.setPen(Qt.NoPen); painter.setBrush(QBrush(color))
                painter.drawEllipse(pts[-1], 3.0, 3.0)
            painter.setPen(color)
            painter.setFont(QFont("Consolas", 8, QFont.Bold))
            last = "--" if not series else f"{series[-1]:.0f}%"
            painter.drawText(QRectF(plot.left() + 2 + (0 if label == "CPU" else 92), ly, 88, 15),
                             Qt.AlignLeft | Qt.AlignVCenter, f"{label} {last}")
        painter.setPen(QColor(10, 99, 122))
        painter.drawText(QRectF(plot.right() - 118, h - 17, 118, 14), Qt.AlignRight | Qt.AlignVCenter, "HISTORY // 96S")


class RadarWidget(QWidget):
    """导航轨雷达扫描：扫描扇面 + 距离环 + 状态光点（SYS/GPU/OFFLINE 真实状态）。

    60 帧：16ms 精确定时 + 按真实时间算角度；距离环/刻度/标签缓存成
    底图，每帧只画扫描扇面和三个光点（72x90 小区域）。"""
    _BLIPS = (("sys", 35, 0.62), ("gpu", 150, 0.82), ("net", 255, 0.45))
    _COLORS = {"ok": HUD_TEAL, "busy": HUD_AMBER, "error": HUD_RED, "off": QColor(138, 156, 174)}
    def __init__(self, parent=None):
        super().__init__(parent)
        self._angle = 0.0
        self.state_provider = None
        self._base_cache = None
        self.setFixedSize(72, 90)
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)
    def _tick(self):
        if _is_tech() and _widget_on_screen(self):
            self._angle = (self._clock.elapsed() * 0.05625) % 360  # 56.25 度/秒，与原速一致
            self.update()
    def _base_pixmap(self):
        if self._base_cache is not None:
            return self._base_cache
        dpr = self.devicePixelRatioF()
        pixmap = QPixmap(int(72 * dpr), int(90 * dpr))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing, True)
        center = QPointF(36, 36)
        radius = 32
        painter.setBrush(QBrush(QColor(14, 124, 150, 14)))
        painter.setPen(QPen(HUD_LINE, 1.2))
        painter.drawEllipse(center, radius, radius)
        painter.setBrush(Qt.NoBrush)
        for frac in (0.66, 0.33):
            painter.setPen(QPen(QColor(14, 124, 150, 70), 1))
            painter.drawEllipse(center, radius * frac, radius * frac)
        painter.drawLine(QPointF(center.x() - radius, center.y()), QPointF(center.x() + radius, center.y()))
        painter.drawLine(QPointF(center.x(), center.y() - radius), QPointF(center.x(), center.y() + radius))
        for deg in range(0, 360, 30):
            ang = math.radians(deg)
            painter.setPen(QPen(HUD_LINE, 1.2))
            painter.drawLine(QPointF(center.x() + (radius - 4) * math.cos(ang), center.y() + (radius - 4) * math.sin(ang)),
                             QPointF(center.x() + radius * math.cos(ang), center.y() + radius * math.sin(ang)))
        painter.setPen(QColor(10, 99, 122))
        painter.setFont(QFont("Consolas", 8, QFont.Bold))
        painter.drawText(QRectF(0, 71, 72, 16), Qt.AlignCenter, "SCAN // SYS")
        painter.end()
        self._base_cache = pixmap
        return pixmap
    def paintEvent(self, event):
        if not _is_tech():
            return
        painter = QPainter(self)
        painter.drawPixmap(0, 0, self._base_pixmap())
        painter.setRenderHint(QPainter.Antialiasing, True)
        center = QPointF(36, 36)
        radius = 32
        for trail in range(6):
            alpha = 52 - trail * 8
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(10, 125, 100, alpha)))
            painter.drawPie(QRectF(center.x() - radius, center.y() - radius, radius * 2, radius * 2),
                            int(-(self._angle - trail * 7) * 16), int(-7 * 16))
        states = {}
        if self.state_provider is not None:
            try:
                states = self.state_provider() or {}
            except Exception:
                states = {}
        for key, deg, frac in self._BLIPS:
            ang = math.radians(deg)
            pos = QPointF(center.x() + radius * frac * math.cos(ang), center.y() + radius * frac * math.sin(ang))
            diff = (self._angle - deg) % 360
            boost = max(0.0, 1.0 - diff / 140.0)
            color = QColor(self._COLORS.get(states.get(key, "off"), self._COLORS["off"]))
            glow = QColor(color); glow.setAlpha(int(50 + 130 * boost))
            painter.setPen(Qt.NoPen); painter.setBrush(QBrush(glow))
            painter.drawEllipse(pos, 5.5 + 2.5 * boost, 5.5 + 2.5 * boost)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(pos, 2.8, 2.8)


class HexChip(QWidget):
    """六边形状态芯片：科技六边形+状态点，经典回退圆角药丸。"""
    _COLORS = {"ok": HUD_TEAL, "busy": HUD_AMBER, "error": HUD_RED,
               "off": QColor(138, 156, 174), "info": HUD_CYAN}
    def __init__(self, text, state="info", parent=None):
        super().__init__(parent)
        self._text = text
        self._state = state
        self.setFixedHeight(26)
        self._fit_width()
        self.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
    def text(self):
        return self._text
    def _fit_width(self):
        from PySide6.QtGui import QFontMetrics
        metrics = QFontMetrics(QFont("Consolas", 9, QFont.Bold))
        self.setMinimumWidth(metrics.horizontalAdvance(self._text) + 46)
    def setText(self, text):
        self._text = str(text)
        self._fit_width()
        self.update()
    def set_state(self, state):
        state = state if state in self._COLORS else "off"
        if state != self._state:
            self._state = state
            self.update()
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h = self.width(), self.height()
        color = self._COLORS[self._state]
        if _is_tech():
            cut = 9
            poly = QPolygonF([QPointF(cut, 1), QPointF(w - cut, 1), QPointF(w - 1, h / 2),
                              QPointF(w - cut, h - 1), QPointF(cut, h - 1), QPointF(1, h / 2)])
            fill = QColor(color); fill.setAlpha(26)
            painter.setBrush(QBrush(fill)); painter.setPen(QPen(color, 1.2))
            painter.drawPolygon(poly)
            painter.setPen(Qt.NoPen); painter.setBrush(QBrush(color))
            painter.drawEllipse(QPointF(13, h / 2), 3.0, 3.0)
            painter.setPen(QColor(10, 99, 122))
            painter.setFont(QFont("Consolas", 9, QFont.Bold))
            painter.drawText(QRectF(21, 0, w - 29, h), Qt.AlignCenter, self._text)
        else:
            painter.setBrush(QBrush(QColor(255, 255, 255, 38)))
            painter.setPen(QPen(QColor(255, 255, 255, 96), 1))
            painter.drawRoundedRect(QRectF(0.5, 0.5, w - 1, h - 1), 13, 13)
            painter.setPen(QColor(255, 255, 255))
            painter.setFont(QFont("Microsoft YaHei UI", 9, QFont.Bold))
            painter.drawText(self.rect(), Qt.AlignCenter, self._text)


class DataTicker(QWidget):
    """数据跑马条：时间/版本/窗口坐标/状态实时滚动（科技主题）。

    60 帧：16ms 精确定时、按真实时间算偏移；背景刻度与文字单元各缓存
    成 QPixmap，每帧只贴图平移（此前每 90ms 全宽重画刻度+多遍文字）。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.content_provider = None
        self._bg_cache = None
        self._bg_key = None
        self._unit_cache = None
        self._unit_text = None
        self.setFixedHeight(26)
        self.setMinimumHeight(26)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)
    def _tick(self):
        if _is_tech() and _widget_on_screen(self):
            self.update()
    def _background(self, w, h):
        dpr = self.devicePixelRatioF()
        key = (w, h, round(dpr, 2))
        if self._bg_key == key:
            return self._bg_cache
        self._bg_key = key
        pixmap = QPixmap(max(1, int(w * dpr)), max(1, int(h * dpr)))
        pixmap.setDevicePixelRatio(dpr)
        painter = QPainter(pixmap)
        painter.setBrush(QBrush(QColor(231, 238, 243)))
        painter.setPen(QPen(QColor(185, 210, 222), 1))
        painter.drawRect(QRectF(0.5, 0.5, w - 1, h - 1))
        painter.setPen(QPen(QColor(14, 124, 150, 70), 1))
        for tx in range(12, w - 8, 28):
            painter.drawLine(tx, 1, tx, 5)
            painter.drawLine(tx, h - 5, tx, h - 1)
        painter.setPen(Qt.NoPen); painter.setBrush(QBrush(HUD_CYAN))
        painter.drawRect(QRectF(1, 1, 62, h - 2))
        painter.setPen(QColor(238, 247, 248))
        painter.setFont(QFont("Consolas", 9, QFont.Bold))
        painter.drawText(QRectF(1, 0, 62, h), Qt.AlignCenter, "DATA //")
        painter.end()
        self._bg_cache = pixmap
        return pixmap
    def _unit(self, text, h):
        if self._unit_text == text and self._unit_cache is not None:
            return self._unit_cache
        self._unit_text = text
        font = QFont("Consolas", 10, QFont.Bold)
        from PySide6.QtGui import QFontMetrics
        unit_w = max(QFontMetrics(font).horizontalAdvance(text), 1)
        dpr = self.devicePixelRatioF()
        pixmap = QPixmap(max(1, int(unit_w * dpr)), max(1, int(h * dpr)))
        pixmap.setDevicePixelRatio(dpr)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setPen(QColor(10, 99, 122))
        painter.setFont(font)
        painter.drawText(QRectF(0, 0, unit_w, h), Qt.AlignVCenter | Qt.AlignLeft, text)
        painter.end()
        self._unit_cache = pixmap
        return pixmap
    def paintEvent(self, event):
        if not _is_tech():
            return
        painter = QPainter(self)
        w, h = self.width(), self.height()
        painter.drawPixmap(0, 0, self._background(w, h))
        text = ""
        if self.content_provider is not None:
            try:
                text = str(self.content_provider() or "")
            except Exception:
                text = ""
        if not text:
            text = f"VODKA DEPLOYER v{APP_VERSION} // OFFLINE READY // AUTO CHECK"
        unit = self._unit(text + "    ///    ", h)
        unit_w = max(unit.width() / unit.devicePixelRatio(), 1)
        offset = (self._clock.elapsed() * 0.028) % unit_w  # 28px/秒匀速
        painter.setClipRect(QRectF(64, 1, w - 65, h - 2))
        xx = 72 - offset
        while xx < w:
            painter.drawPixmap(QPointF(xx, 0), unit)
            xx += unit_w


class CircuitDivider(QWidget):
    """电路走线分隔线：主干 + 折弯支线 + 节点圆。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(14)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    def paintEvent(self, event):
        if not _is_tech():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, cy = self.width(), 7
        painter.setPen(QPen(HUD_LINE, 1.4))
        painter.drawLine(2, cy, max(2, w - 70), cy)
        painter.drawLine(max(2, w - 70), cy, max(2, w - 54), 2)
        painter.drawLine(max(2, w - 54), 2, w - 8, 2)
        painter.setBrush(QBrush(QColor(238, 241, 245)))
        for nx, ny, r in ((2, cy, 3.2), (w // 3, cy, 2.4), (2 * w // 3, cy, 2.4), (w - 8, 2, 3.2)):
            painter.drawEllipse(QPointF(nx, ny), r, r)


class SegmentedProgressBar(QProgressBar):
    """科技：24 格分段进度；经典：原样式。"""
    def paintEvent(self, event):
        if not _is_tech():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        segments, gap = 24, 2.0
        w, h = self.width(), max(10, self.height())
        seg_w = max(2.0, (w - gap * (segments - 1)) / segments)
        pct = 0 if self.maximum() <= self.minimum() else             (self.value() - self.minimum()) / (self.maximum() - self.minimum()) * 100
        filled = round(pct / 100 * segments)
        for i in range(segments):
            x = i * (seg_w + gap)
            if i < filled:
                grad = QLinearGradient(x, 0, x + seg_w, 0)
                grad.setColorAt(0, HUD_CYAN); grad.setColorAt(1, HUD_TEAL)
                painter.setBrush(QBrush(grad)); painter.setPen(Qt.NoPen)
            else:
                painter.setBrush(QBrush(QColor(14, 124, 150, 26)))
                painter.setPen(QPen(QColor(14, 124, 150, 60), 0.7))
            painter.drawRect(QRectF(x, 1, seg_w, h - 2))


class HudButton(QPushButton):
    """科技：切角多边形主按钮；经典：原样式。"""
    def paintEvent(self, event):
        if not _is_tech():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h, cut = self.width(), self.height(), 14
        poly = QPolygonF([QPointF(1, 1), QPointF(w - cut, 1), QPointF(w - 1, cut),
                          QPointF(w - 1, h - 1), QPointF(cut, h - 1), QPointF(1, h - cut)])
        if not self.isEnabled():
            fill, edge, fg = QColor(216, 225, 234), QColor(179, 194, 210), QColor(138, 156, 174)
        elif self.isDown():
            fill, edge, fg = QColor(8, 88, 108), QColor(8, 88, 108), QColor(238, 247, 248)
        elif self.underMouse():
            fill, edge, fg = QColor(10, 125, 143), HUD_CYAN, QColor(238, 247, 248)
        else:
            grad = QLinearGradient(0, 0, w, 0)
            grad.setColorAt(0, HUD_CYAN); grad.setColorAt(1, HUD_TEAL)
            fill, edge, fg = grad, QColor(10, 99, 122), QColor(238, 247, 248)
        painter.setBrush(QBrush(fill)); painter.setPen(QPen(edge, 1.4))
        painter.drawPolygon(poly)
        painter.setPen(QPen(QColor(255, 255, 255, 120), 1.6))
        painter.drawLine(QPointF(8, h - 6), QPointF(30, h - 6))
        painter.setPen(fg)
        painter.setFont(self.font())
        text_rect = QRectF(cut, 0, w - cut * 2, h)
        painter.drawText(text_rect, Qt.AlignCenter, self.text())


class HudNavButton(QPushButton):
    """科技导航：自绘背景/文字保证垂直居中，选中时左侧菱形节点。"""
    def paintEvent(self, event):
        if not _is_tech():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        w, h, cy = self.width(), self.height(), self.height() / 2
        if self.isChecked():
            painter.setBrush(QBrush(QColor(14, 124, 150, 36)))
            painter.setPen(QPen(QColor(185, 210, 222), 1))
            painter.drawRect(QRectF(0.5, 0.5, w - 1, h - 1))
            painter.setPen(Qt.NoPen); painter.setBrush(QBrush(HUD_CYAN))
            painter.drawRect(QRectF(0, 0, 3, h))
            painter.setPen(QPen(HUD_CYAN, 1.6))
            painter.drawLine(QPointF(6, cy), QPointF(11, cy))
            painter.setBrush(QBrush(HUD_TEAL)); painter.setPen(Qt.NoPen)
            painter.drawPolygon(QPolygonF([QPointF(16, cy - 5), QPointF(21, cy),
                                           QPointF(16, cy + 5), QPointF(11, cy)]))
            fg = QColor(10, 99, 122)
        elif self.underMouse():
            painter.setBrush(QBrush(QColor(14, 124, 150, 18)))
            painter.setPen(Qt.NoPen)
            painter.drawRect(QRectF(0.5, 0.5, w - 1, h - 1))
            fg = QColor(30, 48, 66)
        else:
            fg = QColor(77, 99, 120)
        painter.setPen(fg)
        painter.setFont(self.font())
        painter.drawText(QRectF(28, 0, w - 34, h), Qt.AlignLeft | Qt.AlignVCenter, self.text())


class Card(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setProperty("card", True)
        self.sync_shadow()

    def sync_shadow(self):
        """科技主题关掉整卡模糊阴影特效：QGraphicsEffect 会让卡内任何
        子控件刷新都整卡离屏重渲+28px 模糊，是 HUD 动效掉到个位数帧的
        主因；科技主题靠角括号框/边框分层，不需要柔影。经典主题保留。"""
        if _is_tech():
            if self.graphicsEffect() is not None:
                self.setGraphicsEffect(None)
        elif self.graphicsEffect() is None:
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(28)
            shadow.setOffset(0, 8)
            shadow.setColor(QColor(31, 47, 63, 30))
            self.setGraphicsEffect(shadow)

    def paintEvent(self, event):
        super().paintEvent(event)
        if _is_tech():
            draw_hud_frame(QPainter(self), QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
                           grid=self.objectName() in ("hero", "navBar"))


class HudHeroCard(Card):
    """指挥面板：科技主题柔和扫描线上下扫过。

    60 帧：16ms 精确定时、按真实时间算位置；只重绘扫描带新旧位置的
    并集区域（此前每 90ms 整卡 update，连带整卡阴影离屏重渲）。"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_y = None
        self._clock = QElapsedTimer()
        self._clock.start()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)
    def _scan_y(self):
        phase = (self._clock.elapsed() % 7500) / 7500.0  # 7.5 秒一扫，与原速一致
        return 6 + phase * max(self.height() - 12, 1)
    def _tick(self):
        if not _is_tech() or not _widget_on_screen(self):
            self._last_y = None
            return
        yy = self._scan_y()
        if self._last_y is None or abs(yy - self._last_y) > self.height() / 2:
            self.update()
        else:
            top = int(min(yy, self._last_y)) - 20
            bottom = int(max(yy, self._last_y)) + 20
            self.update(QRect(0, max(0, top), self.width(), bottom - max(0, top)))
        self._last_y = yy
    def paintEvent(self, event):
        super().paintEvent(event)
        if not _is_tech():
            return
        painter = QPainter(self)
        w, h = self.width(), self.height()
        yy = self._scan_y()
        grad = QLinearGradient(0, yy - 16, 0, yy + 16)
        grad.setColorAt(0, QColor(14, 124, 150, 0))
        grad.setColorAt(0.5, QColor(14, 124, 150, 30))
        grad.setColorAt(1, QColor(14, 124, 150, 0))
        painter.setPen(Qt.NoPen); painter.setBrush(QBrush(grad))
        painter.drawRect(QRectF(3, yy - 16, w - 6, 32))
        painter.setPen(QPen(QColor(14, 124, 150, 110), 1.2))
        painter.drawLine(QPointF(8, yy), QPointF(w - 8, yy))
        painter.setBrush(QBrush(HUD_TEAL)); painter.setPen(Qt.NoPen)
        painter.drawPolygon(QPolygonF([QPointF(w - 18, yy - 5), QPointF(w - 8, yy), QPointF(w - 18, yy + 5)]))


class PageLogPanel(Card):
    """每页独立日志区：时间戳条目 + 复制日志（报错反馈）+ 清空。"""

    def __init__(self, title, placeholder, height=84, parent=None):
        super().__init__(parent)
        self.page_title = title
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 16)
        layout.setSpacing(8)
        header = QHBoxLayout()
        label = QLabel(title)
        label.setObjectName("sectionTitle")
        header.addWidget(label)
        header.addStretch(1)
        self.copy_button = QPushButton("复制日志")
        self.copy_button.setProperty("textButton", True)
        self.copy_button.setToolTip("复制本页日志，可直接粘贴发给作者/群友排查报错")
        self.copy_button.clicked.connect(self.copy_log)
        header.addWidget(self.copy_button)
        open_logs = QPushButton("打开报告目录")
        open_logs.setProperty("textButton", True)
        open_logs.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(app_data_dir() / "logs"))))
        header.addWidget(open_logs)
        clear = QPushButton("清空")
        clear.setProperty("textButton", True)
        clear.clicked.connect(lambda: self.log.clear())
        header.addWidget(clear)
        layout.addLayout(header)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(3000)
        self.log.setPlaceholderText(placeholder)
        self.log.setFixedHeight(height)
        layout.addWidget(self.log)
        (app_data_dir() / "logs").mkdir(exist_ok=True)

    def append_log(self, text):
        stamp = datetime.now().strftime("%H:%M:%S")
        if _is_tech():
            self.log.appendHtml(
                f'<span style="color:#0a637a;font-weight:700">&gt;&gt; [{stamp}]</span> '
                f'<span style="color:#24586b">{_html.escape(str(text))}</span>')
        else:
            self.log.appendPlainText(f"[{stamp}] {text}")

    def copy_log(self):
        body = self.log.toPlainText().strip() or "（本页暂无日志）"
        header = f"{APP_NAME} v{APP_VERSION} · {self.page_title} · {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        QApplication.clipboard().setText(header + "\n" + body)
        self.append_log("本页日志已复制到剪贴板，可直接粘贴发给作者/群友排查。")


class PageTitle(QWidget):
    def __init__(self, title, subtitle):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        head = QHBoxLayout()
        head.setSpacing(10)
        dot = QLabel("//")
        dot.setObjectName("titleDot")
        dot.setFixedWidth(28)
        dot.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        dot.setMinimumHeight(38)
        name = QLabel(title)
        name.setObjectName("pageTitle")
        name.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        name.setMinimumHeight(38)
        head.addWidget(dot, 0, Qt.AlignVCenter)
        head.addWidget(name, 0, Qt.AlignVCenter)
        head.addStretch(1)
        desc = QLabel(subtitle)
        desc.setObjectName("muted")
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        desc.setMinimumHeight(20)
        desc.setContentsMargins(38, 0, 0, 0)
        layout.addLayout(head)
        layout.addWidget(desc)


class PathRow(QWidget):
    def __init__(self, label, mode="directory", filter_text=""):
        super().__init__()
        self.mode = mode
        self.filter_text = filter_text
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        caption = QLabel(label)
        caption.setFixedWidth(112)
        caption.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        caption.setObjectName("fieldLabel")
        self.edit = QLineEdit()
        self.edit.setClearButtonEnabled(True)
        self.edit.setMinimumWidth(0)
        self.edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.button = QPushButton("浏览")
        self.button.setProperty("secondary", True)
        self.button.setFixedWidth(88)
        self.button.clicked.connect(self.browse)
        layout.addWidget(caption, 0, Qt.AlignVCenter)
        layout.addWidget(self.edit, 1, Qt.AlignVCenter)
        layout.addWidget(self.button, 0, Qt.AlignVCenter)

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
    """部署步骤卡：经典横排与科技竖向时间线两种内部排版。

    两种排版都必须露出「单独执行」按钮：经典卡片较窄，若沿用科技的
    「编号｜文字｜状态+按钮」三列，按钮会被挤出卡片，所以经典改为
    「编号+标题+状态」一行、「说明+单独执行」一行，按钮固定在右下角。
    """

    def __init__(self, number, title, description, on_run=None):
        super().__init__()
        self.setMinimumHeight(96)
        self.number = QLabel(f"0{number}")
        self.number.setObjectName("stepNumber")
        self.number.setAlignment(Qt.AlignCenter)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("stepTitle")
        self.title_label.setWordWrap(True)
        self.desc_label = QLabel(description)
        self.desc_label.setObjectName("mutedSmall")
        self.desc_label.setWordWrap(True)
        self.dots_label = QLabel(" ".join("●" if i < number else "○" for i in range(1, 5)))
        self.dots_label.setObjectName("stepDots")
        self.state = QLabel("等待")
        self.state.setMinimumWidth(76)
        self.state.setObjectName("stepWaiting")
        self.state.setAlignment(Qt.AlignCenter)
        self.run_button = QPushButton("单独执行")
        self.run_button.setMinimumWidth(76)
        self.run_button.setProperty("stepRun", True)
        self.run_button.setCursor(Qt.PointingHandCursor)
        self.run_button.setToolTip(f"只执行第 {number} 步：{title}")
        if on_run is not None:
            self.run_button.clicked.connect(on_run)
        self._layout_theme = None
        self._state_key = "waiting"
        self._root_layout = QVBoxLayout(self)
        self.set_layout_theme("tech")

    def set_layout_theme(self, theme):
        """Re-arrange this step card for classic (horizontal) or tech (timeline)."""
        classic = theme == "classic"
        mode = "classic" if classic else "tech"
        if mode == self._layout_theme:
            self.run_button.show()
            self.state.show()
            return
        self._layout_theme = mode
        _clear_layout(self._root_layout)
        for widget in (self.number, self.title_label, self.desc_label,
                       self.dots_label, self.state, self.run_button):
            widget.setParent(self)
            widget.show()
        root = self._root_layout
        if classic:
            root.setContentsMargins(16, 14, 16, 14)
            root.setSpacing(8)
            self.setMinimumHeight(132)
            self.number.setFixedSize(40, 40)
            self.run_button.setMinimumSize(84, 30)
            self.run_button.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            header = QHBoxLayout()
            header.setSpacing(10)
            header.addWidget(self.number, 0, Qt.AlignVCenter)
            header.addWidget(self.title_label, 1, Qt.AlignVCenter)
            header.addWidget(self.state, 0, Qt.AlignVCenter)
            root.addLayout(header)
            body = QHBoxLayout()
            body.setSpacing(10)
            text_col = QVBoxLayout()
            text_col.setSpacing(4)
            text_col.addWidget(self.desc_label)
            text_col.addWidget(self.dots_label)
            body.addLayout(text_col, 1)
            body.addWidget(self.run_button, 0, Qt.AlignBottom)
            root.addLayout(body, 1)
        else:
            root.setContentsMargins(16, 16, 16, 16)
            root.setSpacing(0)
            self.setMinimumHeight(96)
            self.number.setFixedSize(48, 48)
            self.run_button.setMinimumSize(0, 0)
            self.run_button.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            row = QHBoxLayout()
            row.setSpacing(16)
            row.addWidget(self.number, 0, Qt.AlignTop)
            text_col = QVBoxLayout()
            text_col.setSpacing(4)
            text_col.addWidget(self.title_label)
            text_col.addWidget(self.desc_label)
            text_col.addWidget(self.dots_label)
            row.addLayout(text_col, 1)
            side = QVBoxLayout()
            side.setContentsMargins(14, 0, 0, 0)
            side.setSpacing(8)
            side.addWidget(self.state)
            side.addWidget(self.run_button)
            side.addStretch(1)
            row.addLayout(side)
            root.addLayout(row)
        self.updateGeometry()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not _is_tech():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        # 编号节点环 + 向下电路走线（时间线节点感）
        geo = self.number.geometry()
        center = QPointF(geo.center())
        ring_color = {"ok": HUD_TEAL, "skipped": HUD_TEAL, "running": HUD_AMBER,
                      "warning": HUD_AMBER, "error": HUD_RED}.get(self._state_key, HUD_CYAN)
        painter.setBrush(Qt.NoBrush)
        painter.setPen(QPen(ring_color, 1.8))
        painter.drawEllipse(center, geo.width() / 2 + 4, geo.height() / 2 + 4)
        painter.setPen(QPen(QColor(14, 124, 150, 70), 1.2, Qt.DashLine))
        painter.drawArc(QRectF(center.x() - geo.width() / 2 - 8, center.y() - geo.height() / 2 - 8,
                               geo.width() + 16, geo.height() + 16), 30 * 16, 120 * 16)
        if self._layout_theme == "tech":
            painter.setPen(QPen(HUD_LINE, 1.4))
            painter.drawLine(QPointF(center.x(), geo.bottom() + 6),
                             QPointF(center.x(), self.height() - 8))
            painter.setBrush(QBrush(QColor(238, 241, 245)))
            painter.drawEllipse(QPointF(center.x(), self.height() - 8), 3.0, 3.0)
        # 状态 LED（状态药丸左侧）
        sgeo = self.state.geometry()
        led = {"ok": HUD_TEAL, "skipped": HUD_TEAL, "running": HUD_AMBER,
               "warning": HUD_AMBER, "error": HUD_RED}.get(self._state_key, QColor(138, 156, 174))
        painter.setPen(Qt.NoPen)
        glow = QColor(led); glow.setAlpha(60)
        painter.setBrush(QBrush(glow))
        painter.drawEllipse(QPointF(sgeo.left() - 9, sgeo.center().y()), 6.4, 6.4)
        painter.setBrush(QBrush(led))
        painter.drawEllipse(QPointF(sgeo.left() - 9, sgeo.center().y()), 3.4, 3.4)

    def set_state(self, state):
        labels = {
            "waiting": ("等待", "stepWaiting"),
            "running": ("进行中", "stepRunning"),
            "ok": ("已完成", "stepOk"),
            "skipped": ("已跳过", "stepOk"),
            "warning": ("需确认", "stepWarning"),
            "error": ("失败", "stepError"),
        }
        self._state_key = state
        text, obj = labels.get(state, labels["waiting"])
        self.state.setText(text)
        self.state.setObjectName(obj)
        self.state.style().unpolish(self.state)
        self.state.style().polish(self.state)
        self.update()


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
        self.setMinimumHeight(128)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(8)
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

    def paintEvent(self, event):
        super().paintEvent(event)
        if _is_tech():
            draw_hud_frame(QPainter(self), QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), grid=True)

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
    """问题反馈入口：顶部 QQ 群号（主要入口，可复制），下方保留功能申请表单。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("问题反馈")
        self.setModal(True)
        self.resize(620, 720)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(10)
        title = QLabel("遇到问题？加 QQ 群反馈")
        title.setObjectName("donateTitle")
        root.addWidget(title)
        qq_hint = QLabel("作者 QQ 群（任选一个加入，群里反馈问题、提功能都行）：")
        qq_hint.setObjectName("muted")
        qq_hint.setWordWrap(True)
        root.addWidget(qq_hint)
        for group_no in QQ_FEEDBACK_GROUPS:
            row = QHBoxLayout()
            label = QLabel(f"QQ 群：{group_no}")
            label.setObjectName("donateTitle")
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            row.addWidget(label)
            row.addStretch(1)
            copy_button = QPushButton("复制群号")
            copy_button.setProperty("secondary", True)
            copy_button.clicked.connect(
                lambda _checked=False, no=group_no, btn=copy_button: self._copy_group(no, btn))
            row.addWidget(copy_button)
            root.addLayout(row)
        form_title = QLabel("也可以在这里提交功能申请")
        form_title.setObjectName("donateTitle")
        root.addWidget(form_title)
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

    def _copy_group(self, group_no, button):
        QApplication.clipboard().setText(group_no)
        button.setText("已复制")

    def _submit(self):
        feature = self.feature_edit.toPlainText().strip()
        if not feature:
            QMessageBox.warning(self, "问题反馈", "请先填写想要的功能。")
            return
        title = self.title_edit.text()
        scenario = self.scenario_edit.toPlainText()
        contact = self.contact_edit.text()
        worker = Worker(lambda w: self_update.submit_feature_request(
            title, feature, scenario, contact, APP_VERSION), self)
        self._submit_worker = worker

        def on_success(_result):
            QMessageBox.information(self, "问题反馈", "申请已发送到作者邮箱，感谢反馈！")
            self.accept()

        def on_failure(message):
            answer = QMessageBox.question(
                self, "问题反馈",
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

    def paintEvent(self, event):
        super().paintEvent(event)
        if _is_tech():
            draw_hud_frame(QPainter(self), QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), grid=True)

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



def _same_dir(a, b):
    try:
        return os.path.normcase(os.path.normpath(str(a))) == os.path.normcase(os.path.normpath(str(b)))
    except Exception:
        return False


def confirm_dir_matches_launcher(parent, target, action="部署"):
    """目标目录与启动器配置当前目录不一致时弹窗对账。
    返回应使用的目录字符串；用户取消返回 None。无启动器配置/一致时原样返回。"""
    if vodka_layout.is_lmb_dir(target):
        return str(target)  # LMB 无 VODKA 启动器配置，不与 VODKA 目录对账
    detected = backend.detect_existing_install()
    if not detected or _same_dir(target, detected):
        return str(target)
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Warning)
    box.setWindowTitle("目录不一致：可能装错地方")
    box.setText(
        f"⚠ 你要{action}的目录，和 VODKA 启动器实际使用的目录不是同一个！\n\n"
        f"启动器当前使用：\n{detected}\n\n"
        f"本次{action}目录：\n{target}\n\n"
        "如果装到另一个目录，启动器里仍会显示运行库缺失（牛头不对马嘴）。\n"
        "建议改用启动器目录。")
    use_launcher = box.addButton("改用启动器目录", QMessageBox.AcceptRole)
    keep = box.addButton("仍用当前目录", QMessageBox.ActionRole)
    box.addButton("取消", QMessageBox.RejectRole)
    box.setDefaultButton(use_launcher)
    box.exec()
    clicked = box.clickedButton()
    if clicked is use_launcher:
        return detected
    if clicked is keep:
        return str(target)
    return None

class DeployPage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.root_path = None
        self.last_report = None
        self.steps = []
        self._single_step_running = False
        # ===== 新布局：左主列（指挥面板+路径/环境合并）｜右竖向时间线｜底部日志抽屉 =====
        root = QVBoxLayout(self)
        self.root_layout = root
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
        self.page_title = PageTitle("一键安装与部署", "扫描全量包、补齐运行库、优化 NVIDIA，并启动 VODKA 检查环境。")
        root.addWidget(self.page_title)

        main_row = QHBoxLayout()
        main_row.setSpacing(14)
        left_col = QVBoxLayout()
        left_col.setSpacing(12)

        # 指挥面板：原 hero 收进主列顶部，按钮改到底部一行
        hero = HudHeroCard()
        self.hero = hero
        hero.setObjectName("hero")
        hero.setMinimumWidth(0)
        hero.setMinimumHeight(212)
        hero.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(22, 16, 22, 16)
        hero_layout.setSpacing(10)
        title = QLabel("四步就绪，直接开玩")
        title.setObjectName("heroTitle")
        title.setMinimumHeight(38)
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.hero_subtitle = QLabel("按顺序自动执行，失败时停在现场并给出原因；也可点每步的“单独执行”只做其中一步")
        self.hero_subtitle.setObjectName("heroSubtitle")
        self.hero_subtitle.setWordWrap(True)
        self.hero_subtitle.setMinimumHeight(36)
        self.hero_subtitle.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.hero_subtitle.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        hero_layout.addWidget(title)
        hero_layout.addWidget(self.hero_subtitle)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for chip_text in ("STEP 01-04", "OFFLINE READY", "AUTO CHECK"):
            chip = HexChip(chip_text, "ok" if chip_text == "OFFLINE READY" else "info")
            chips.addWidget(chip)
        chips.addStretch(1)
        hero_layout.addLayout(chips)
        hero_buttons = QHBoxLayout()
        hero_buttons.setSpacing(10)
        self.tutorial_button = QPushButton("使用教程")
        self.tutorial_button.setObjectName("heroTutorialButton")
        self.tutorial_button.setMinimumSize(124, 46)
        self.tutorial_button.setCursor(Qt.PointingHandCursor)
        self.tutorial_button.setToolTip(TUTORIAL_VIDEOS["deploy"][2])
        self.tutorial_button.clicked.connect(lambda: open_tutorial_video(self, "deploy"))
        self.start_button = HudButton("开始一键部署")
        self.start_button.setObjectName("heroButton")
        self.start_button.setMinimumSize(200, 46)
        self.start_button.clicked.connect(self.start_deploy)
        hero_buttons.addWidget(self.start_button, 1)
        hero_buttons.addWidget(self.tutorial_button)
        hero_layout.addLayout(hero_buttons)
        left_col.addWidget(hero)

        self.summary = QLabel("")
        self.summary.setObjectName("summaryBanner")
        self.summary.setWordWrap(True)
        self.summary.setVisible(False)
        left_col.addWidget(self.summary)

        # 路径 + 环境合并成一张主卡：环境改底部横向规格条
        config_card = Card()
        self.config_card = config_card
        config_card.setMinimumWidth(0)
        config_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        config = QVBoxLayout(config_card)
        config.setContentsMargins(20, 16, 20, 16)
        config.setSpacing(11)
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
        runtime_caption.setMinimumWidth(112)
        runtime_caption.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        runtime_caption.setObjectName("fieldCaption")
        runtime_display = QLineEdit()
        runtime_display.setMinimumWidth(0)
        runtime_display.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        runtime_display.setReadOnly(True)
        runtime_display.setText(
            "已内置 · VODKA 0.9.0 离线安装包（必选 + 全部可选）"
            if backend.embedded_runtime_available() else "内置包未找到，将使用官方在线安装脚本"
        )
        runtime_display.setCursorPosition(0)
        runtime_display.setToolTip("由 Ling 制作的一键运行库安装包已内置于本软件，无需另行选择。")
        runtime_row.addWidget(runtime_caption, 0, Qt.AlignVCenter)
        runtime_row.addWidget(runtime_display, 1, Qt.AlignVCenter)
        config.addLayout(runtime_row)
        package_row = QHBoxLayout()
        self.scan_button = QPushButton("扫描全量包")
        self.scan_button.setProperty("secondary", True)
        self.scan_button.clicked.connect(self.scan_packages)
        self.package_label = QLabel("启动后会自动扫描所有磁盘，查找最新的 VODKA 全量包")
        self.package_label.setObjectName("mutedSmall")
        self.package_label.setWordWrap(True)
        self.package_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        package_row.addWidget(self.scan_button, 0, Qt.AlignVCenter)
        package_row.addWidget(self.package_label, 1, Qt.AlignVCenter)
        config.addLayout(package_row)
        choice_row = QHBoxLayout()
        choice_caption = QLabel("选择启动器版本")
        choice_caption.setMinimumWidth(112)
        choice_caption.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        choice_caption.setObjectName("fieldCaption")
        self.launcher_choice = QComboBox()
        self.launcher_choice.setMinimumWidth(0)
        self.launcher_choice.setMinimumContentsLength(12)
        self.launcher_choice.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.launcher_choice.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.launcher_choice.setToolTip("扫描到的所有启动器版本与分支，选哪个就部署哪个")
        self.launcher_choice.addItem("（扫描后在这里选择要部署的版本）")
        self._launcher_choices = []
        self._chosen_package = ""
        self._chosen_installed_root = ""
        self.launcher_choice.currentIndexChanged.connect(self._on_launcher_choice_changed)
        choice_row.addWidget(choice_caption, 0, Qt.AlignVCenter)
        choice_row.addWidget(self.launcher_choice, 1, Qt.AlignVCenter)
        config.addLayout(choice_row)
        self.check_button = QPushButton("单独检查当前运行库")
        self.check_button.setProperty("textButton", True)
        self.check_button.clicked.connect(lambda: self.app.open_runtime_check(self.root_path))
        config.addWidget(self.check_button, 0, Qt.AlignLeft)
        env_card = Card()
        self.env_card = env_card
        env_card.setMinimumWidth(0)
        env_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        env_box = QVBoxLayout(env_card)
        env_box.setContentsMargins(20, 16, 20, 16)
        env_box.setSpacing(11)
        env_head = QHBoxLayout()
        env_title = QLabel("当前环境 // ENV")
        env_title.setObjectName("sectionTitle")
        env_title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        env_head.addWidget(env_title, 0, Qt.AlignVCenter)
        env_head.addStretch(1)
        refresh = QPushButton("重新读取环境")
        refresh.setProperty("secondary", True)
        self.env_refresh_button = refresh
        self._env_loading = False
        self._env_cache = None
        refresh.clicked.connect(lambda: self.refresh_environment(force=True))
        env_head.addWidget(refresh, 0, Qt.AlignVCenter)
        env_box.addLayout(env_head)
        env_strip = QHBoxLayout()
        self.env_strip = env_strip
        env_strip.setSpacing(10)
        self.env_labels = {}
        for key, caption in (("os", "系统"), ("gpu", "显卡"), ("driver", "驱动"), ("ram_gb", "内存"), ("vodka_path", "VODKA")):
            cell = QVBoxLayout()
            cell.setSpacing(2)
            cap = QLabel(caption)
            cap.setObjectName("envCaption")
            label = QLabel("检测中…")
            label.setObjectName("envText")
            label.setWordWrap(True)
            cell.addWidget(cap)
            cell.addWidget(label)
            env_strip.addLayout(cell, 2 if key in ("gpu", "vodka_path") else 1)
            self.env_labels[key] = label
        env_box.addLayout(env_strip)
        # HUD 遥测簇（科技主题）：环形表 + 分段条 + 状态 LED，实时数据
        self.telemetry = QFrame()
        self.telemetry.setObjectName("telemetryPanel")
        tele = QVBoxLayout(self.telemetry)
        tele.setContentsMargins(14, 10, 14, 10)
        tele.setSpacing(8)
        tele_row = QHBoxLayout()
        tele_row.setSpacing(14)
        self.ring_cpu = RingGauge("CPU 占用")
        self.ring_ram = RingGauge("内存占用")
        self.ring_disk = RingGauge("磁盘剩余")
        tele_row.addWidget(self.ring_cpu)
        tele_row.addWidget(self.ring_ram)
        tele_row.addWidget(self.ring_disk)
        bars = QGridLayout()
        bars.setSpacing(6)
        bars.setColumnStretch(2, 1)
        self.tele_bars = {}
        self.tele_values = {}
        for row, (key, caption) in enumerate((("cpu", "CPU"), ("ram", "RAM"), ("disk", "DISK"))):
            cap = QLabel(caption); cap.setObjectName("envCaption")
            cap.setFixedWidth(40); cap.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            val = QLabel("--"); val.setObjectName("teleValue")
            val.setFixedWidth(46); val.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            bar = SegmentedBar()
            bars.addWidget(cap, row, 0, Qt.AlignVCenter)
            bars.addWidget(val, row, 1, Qt.AlignVCenter)
            bars.addWidget(bar, row, 2, Qt.AlignVCenter)
            self.tele_bars[key] = bar
            self.tele_values[key] = val
        tele_row.addLayout(bars, 1)
        bars.setVerticalSpacing(10)
        leds = QVBoxLayout()
        leds.setSpacing(5)
        self.tele_leds = {}
        for key, caption in (("gpu", "GPU"), ("driver", "DRIVER"), ("vodka", "VODKA"), ("offline", "OFFLINE")):
            chip = HexChip(caption, "off")
            chip.setFixedWidth(104)
            leds.addWidget(chip)
            self.tele_leds[key] = chip
        self.tele_leds["offline"].set_state("ok")
        tele_row.addLayout(leds)
        tele.addLayout(tele_row)
        self.sparkline = SparklineWidget()
        tele.addWidget(self.sparkline)
        env_box.addWidget(self.telemetry)
        self._disk_free_pct = None
        try:
            backend.psutil.cpu_percent(interval=None)
        except Exception:
            pass
        self._tele_timer = QTimer(self)
        self._tele_timer.timeout.connect(self.update_telemetry)
        self._tele_timer.start(2000)
        QTimer.singleShot(600, self.update_telemetry)
        left_col.addWidget(config_card, 1)
        left_col.addWidget(env_card)
        main_row.addLayout(left_col, 1)

        # 右侧竖向时间线：四步纵排 + 进度钉在底部
        timeline_card = Card()
        self.timeline_card = timeline_card
        timeline_card.setFixedWidth(292)
        timeline = QVBoxLayout(timeline_card)
        self.timeline_layout = timeline
        timeline.setContentsMargins(16, 16, 16, 16)
        timeline.setSpacing(10)
        timeline_title = QLabel("部署流程 // PIPELINE")
        self.timeline_title = timeline_title
        timeline_title.setObjectName("sectionTitle")
        timeline.addWidget(timeline_title)
        self.timeline_divider = CircuitDivider()
        timeline.addWidget(self.timeline_divider)
        for index, (number, name, desc) in enumerate((
            (1, "解压全量包", "自动定位最新版本\n验证启动器文件"),
            (2, "安装运行库", "内置离线安装包\n自动安装全部组件"),
            (3, "NVIDIA 优化", "缓存设为无限制\n核验官方驱动状态\nAMD 显卡自动跳过"),
            (4, "打开启动器并检查", "桌面创建快捷方式\n打开 VODKA 启动器"),
        )):
            step = FlowStep(number, name, desc, on_run=lambda checked=False, i=index: self.run_single_step(i))
            self.steps.append(step)
            timeline.addWidget(step)
        timeline.addStretch(1)
        self.progress = SegmentedProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setMinimumHeight(12)
        self.progress_ring = RingGauge("部署进度", size=72)
        self.progress_ring.set_value(0)
        self.progress_pct = QLabel("0%")
        self.progress_pct.setObjectName("teleValue")
        self.progress_text = QLabel("准备就绪")
        self.progress_text.setObjectName("mutedSmall")
        self.progress_text.setWordWrap(True)
        prog_row = QHBoxLayout()
        prog_row.setSpacing(12)
        prog_row.addWidget(self.progress_ring)
        prog_col = QVBoxLayout()
        prog_col.setSpacing(6)
        prog_col.addWidget(self.progress_pct)
        prog_col.addWidget(self.progress)
        prog_col.addWidget(self.progress_text)
        prog_row.addLayout(prog_col, 1)
        timeline.addLayout(prog_row)
        main_row.addWidget(timeline_card, 0)
        root.addLayout(main_row, 1)

        # 实用快捷条：打开目录 / Mod 文档 / 复制诊断 / 磁盘空间 / 上次部署
        utility = Card()
        self.utility = utility
        utility.setObjectName("utilityBar")
        util_row = QHBoxLayout(utility)
        util_row.setContentsMargins(14, 8, 14, 8)
        util_row.setSpacing(8)
        util_caption = QLabel("快捷 // TOOLS")
        util_caption.setObjectName("envCaption")
        util_caption.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        util_row.addWidget(util_caption, 0, Qt.AlignVCenter)
        for text, handler, tooltip in (
            ("打开部署目录", self.open_target_dir, ""),
            ("打开启动器目录", self.open_launcher_dir, ""),
            ("桌面快捷方式", self.place_desktop_shortcuts,
             "一键在桌面放置启动器与部署助手快捷方式（启动器带分支+版本名，旧快捷方式自动清理）"),
            ("打开 Mod 文档", lambda: QDesktopServices.openUrl(QUrl(MOD_DOC_URL)), ""),
            ("复制诊断信息", self.copy_diagnostics, ""),
        ):
            btn = QPushButton(text)
            btn.setProperty("utility", True)
            btn.setCursor(Qt.PointingHandCursor)
            if tooltip:
                btn.setToolTip(tooltip)
            if text == "桌面快捷方式":
                self.shortcut_button = btn
            btn.clicked.connect(handler)
            util_row.addWidget(btn)
        util_row.addStretch(1)
        self.disk_label = QLabel("磁盘剩余：读取中")
        self.disk_label.setObjectName("diskInfo")
        self.disk_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        util_row.addWidget(self.disk_label, 0, Qt.AlignVCenter)
        self.last_deploy_label = QLabel("")
        self.last_deploy_label.setObjectName("diskInfo")
        self.last_deploy_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        util_row.addWidget(self.last_deploy_label, 0, Qt.AlignVCenter)
        root.addWidget(utility)
        self.target.edit.textChanged.connect(lambda _t: self.refresh_disk_space())
        self.refresh_disk_space()
        self.refresh_last_deploy()

        # 底部日志抽屉条：本页独立日志（复制/清空）
        self.log_panel = PageLogPanel("部署日志 // LOG", "部署过程、驱动状态和缺失项会显示在这里；报错时点「复制日志」发给作者排查。", height=96)
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)
        QTimer.singleShot(500, self.auto_locate_packages)

    def set_layout_theme(self, theme):
        """Rebuild deploy page arrangement per theme; widgets/state preserved."""
        classic = theme == "classic"
        _clear_layout(self.root_layout)
        _clear_layout(self.timeline_layout)
        blocks = [self.page_title, self.hero, self.summary, self.config_card,
                  self.env_card, self.timeline_card, self.utility, self.log_panel,
                  self.timeline_title, self.timeline_divider, self.progress,
                  self.progress_text, self.progress_ring, self.progress_pct] + list(self.steps)
        for w in blocks:
            w.setParent(self)
        root = self.root_layout
        root.addWidget(self.page_title); self.page_title.show()
        if classic:
            # Classic: hero banner full width, 4 steps horizontal, path|env two columns, log bottom
            root.addWidget(self.hero); self.hero.show()
            root.addWidget(self.summary)
            steps_row = QHBoxLayout(); steps_row.setSpacing(12)
            for step in self.steps:
                step.set_layout_theme("classic")
                steps_row.addWidget(step, 1); step.show(); step.run_button.show()
            root.addLayout(steps_row)
            prog_row = QHBoxLayout(); prog_row.setSpacing(12)
            prog_row.addWidget(self.progress, 1); self.progress.show()
            prog_row.addWidget(self.progress_text); self.progress_text.show()
            root.addLayout(prog_row)
            mid = QHBoxLayout(); mid.setSpacing(14)
            mid.addWidget(self.config_card, 3); self.config_card.show()
            self.env_strip.setDirection(QBoxLayout.TopToBottom)
            mid.addWidget(self.env_card, 2); self.env_card.show()
            root.addLayout(mid, 1)
            self.timeline_card.hide(); self.timeline_title.hide()
            self.timeline_divider.hide(); self.progress_ring.hide(); self.progress_pct.hide()
            self.telemetry.hide()
            root.addWidget(self.utility); self.utility.show()
            self.log_panel.log.setFixedHeight(120)
            root.addWidget(self.log_panel); self.log_panel.show()
        else:
            # Tech: command panel left, right vertical timeline, log drawer
            main_row = QHBoxLayout(); main_row.setSpacing(14)
            left_col = QVBoxLayout(); left_col.setSpacing(12)
            left_col.addWidget(self.hero); self.hero.show()
            left_col.addWidget(self.summary)
            left_col.addWidget(self.config_card, 1); self.config_card.show()
            self.env_strip.setDirection(QBoxLayout.LeftToRight)
            left_col.addWidget(self.env_card); self.env_card.show()
            main_row.addLayout(left_col, 1)
            self.timeline_layout.addWidget(self.timeline_title); self.timeline_title.show()
            self.timeline_layout.addWidget(self.timeline_divider); self.timeline_divider.show()
            self.telemetry.show(); self.update_telemetry()
            for step in self.steps:
                step.set_layout_theme("tech")
                self.timeline_layout.addWidget(step); step.show(); step.run_button.show()
            self.timeline_layout.addStretch(1)
            prog_row = QHBoxLayout(); prog_row.setSpacing(12)
            prog_row.addWidget(self.progress_ring); self.progress_ring.show()
            prog_col = QVBoxLayout(); prog_col.setSpacing(6)
            prog_col.addWidget(self.progress_pct); self.progress_pct.show()
            prog_col.addWidget(self.progress); self.progress.show()
            prog_col.addWidget(self.progress_text); self.progress_text.show()
            prog_row.addLayout(prog_col, 1)
            self.timeline_layout.addLayout(prog_row)
            main_row.addWidget(self.timeline_card, 0); self.timeline_card.show()
            root.addLayout(main_row, 1)
            root.addWidget(self.utility); self.utility.show()
            self.log_panel.log.setFixedHeight(96)
            root.addWidget(self.log_panel); self.log_panel.show()
        if self.summary.text():
            self.summary.show()

    # ------------------------------------------------------------------ 实用快捷功能
    def _open_dir(self, path, label):
        target = Path(str(path or "")).expanduser()
        if target.is_file():
            target = target.parent
        if not str(target) or not target.is_dir():
            QMessageBox.information(self, label, f"目录还不存在：{target or '未定位'}")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def open_target_dir(self):
        self._open_dir(self.target.text(), "打开部署目录")

    def open_launcher_dir(self):
        path = str(self.root_path) if self.root_path else self.env_labels.get("vodka_path").text() if "vodka_path" in self.env_labels else ""
        if not path or path in ("读取中", "未检测到"):
            detected = backend.detect_existing_install()
            path = str(detected) if detected else self.target.text()
        self._open_dir(path, "打开启动器目录")

    def _shortcut_launcher_root(self):
        """「桌面快捷方式」按钮用的当前 VODKA 目录：已部署目录 → 启动器配置
        检测 → 环境检测路径 → 安装目标目录里找；都无效返回 None。"""
        env_path = ""
        label = self.env_labels.get("vodka_path") if hasattr(self, "env_labels") else None
        if label is not None:
            env_path = label.text().strip()
            if env_path in ("读取中", "未检测到"):
                env_path = ""
        candidates = [
            str(self.root_path) if self.root_path else "",
            backend.detect_existing_install() or "",
            env_path,
            self.target.text().strip(),
        ]
        for candidate in candidates:
            if not candidate:
                continue
            path = Path(candidate).expanduser()
            if path.is_file():
                path = path.parent
            if not path.is_dir():
                continue
            if vodka_layout.is_install_dir(path):
                return path.resolve()
            try:
                found = Path(backend.find_vodka_root(path))
            except Exception:
                continue
            if vodka_layout.is_install_dir(found):
                return found.resolve()
        return None

    def place_desktop_shortcuts(self):
        """快捷条「桌面快捷方式」：一次在桌面放置启动器 + 部署助手两个快捷方式。"""
        button = getattr(self, "shortcut_button", None)
        if button is not None:
            button.setEnabled(False)
        try:
            root = self._shortcut_launcher_root()
            result = backend.create_both_desktop_shortcuts(
                sys.executable, APP_VERSION, root=root,
                app_is_frozen=bool(getattr(sys, "frozen", False)))
        except Exception as exc:
            self.append_log(f"桌面快捷方式放置失败：{human_error(exc)}")
            QMessageBox.warning(self, "桌面快捷方式", f"放置失败：{human_error(exc)}")
            return
        finally:
            if button is not None:
                button.setEnabled(True)
        launcher = result.get("launcher") or {}
        app_shortcut = result.get("app") or {}
        lines = []
        if launcher.get("ok"):
            self.append_log(
                f"桌面快捷方式：启动器已放置：{launcher['shortcut']} → 目标 {launcher.get('target', '')}")
            lines.append(f"启动器快捷方式：{launcher['shortcut']}")
        else:
            self.append_log(f"桌面快捷方式：启动器未放置：{launcher.get('error', '未知原因')}")
            lines.append(f"启动器快捷方式未放置：{launcher.get('error', '未知原因')}")
        if app_shortcut.get("ok"):
            self.append_log(
                f"桌面快捷方式：部署助手已放置：{app_shortcut['shortcut']} → 目标 {app_shortcut.get('target', '')}")
            lines.append(f"部署助手快捷方式：{app_shortcut['shortcut']}")
        else:
            self.append_log(f"桌面快捷方式：部署助手未放置：{app_shortcut.get('error', '未知原因')}")
            lines.append(f"部署助手快捷方式未放置：{app_shortcut.get('error', '未知原因')}")
        if result.get("ok"):
            self.app.top_status.setText("桌面快捷方式已放置")
            QMessageBox.information(self, "桌面快捷方式", "\n".join(lines))
        else:
            self.app.top_status.setText("桌面快捷方式部分未放置")
            QMessageBox.warning(self, "桌面快捷方式", "\n".join(lines))

    def refresh_disk_space(self):
        try:
            text = self.target.text().strip() or str(Path.home())
            probe = Path(text)
            while not probe.exists() and probe.parent != probe:
                probe = probe.parent
            usage = shutil.disk_usage(str(probe))
            free_gb = usage.free / (1024 ** 3)
            total_gb = usage.total / (1024 ** 3)
            drive = probe.drive or str(probe)
            self.disk_label.setText(f"磁盘 {drive} 剩余 {free_gb:.1f} / {total_gb:.0f} GB")
            self._disk_free_pct = (usage.free / usage.total * 100) if usage.total else None
            self.disk_label.setProperty("low", free_gb < 20)
            self.disk_label.style().unpolish(self.disk_label)
            self.disk_label.style().polish(self.disk_label)
        except Exception:
            self.disk_label.setText("磁盘剩余：未知")

    def refresh_last_deploy(self):
        last = str(QSettings(ORG_NAME, APP_NAME).value("last_deploy_time", "") or "")
        self.last_deploy_label.setText(f"上次部署：{last}" if last else "上次部署：暂无记录")

    def copy_diagnostics(self):
        lines = [f"{APP_NAME} v{APP_VERSION}", f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"]
        captions = {"os": "系统", "gpu": "显卡", "driver": "驱动", "ram_gb": "内存", "vodka_path": "VODKA"}
        for key, caption in captions.items():
            label = self.env_labels.get(key)
            lines.append(f"{caption}：{label.text() if label else '未知'}")
        lines.append(f"全量包文件夹：{self.source.text()}")
        lines.append(f"安装目标目录：{self.target.text()}")
        lines.append(self.disk_label.text())
        lines.append(self.last_deploy_label.text())
        QApplication.clipboard().setText("\n".join(lines))
        self.append_log("诊断信息已复制到剪贴板，可直接粘贴发给作者/群友排查。")
        self.app.top_status.setText("诊断信息已复制")

    def append_log(self, text):
        self.log_panel.append_log(text)

    def set_progress(self, value, text):
        self.progress.setValue(value)
        self.progress_text.setText(text)
        if hasattr(self, "progress_ring"):
            self.progress_ring.set_value(value)
            self.progress_pct.setText(f"{int(value)}%")

    def update_telemetry(self):
        """HUD 遥测刷新：CPU/RAM 实时、磁盘剩余、GPU/驱动/VODKA LED。"""
        if not hasattr(self, "tele_bars") or not _is_tech():
            return
        try:
            cpu = backend.psutil.cpu_percent(interval=None)
            ram = backend.psutil.virtual_memory().percent
        except Exception:
            cpu = ram = None
        disk = getattr(self, "_disk_free_pct", None)
        self.tele_bars["cpu"].set_value(cpu)
        self.tele_bars["ram"].set_value(ram)
        self.tele_bars["disk"].set_value(disk, invert=True)
        for _key, _val in (("cpu", cpu), ("ram", ram), ("disk", disk)):
            _text = "--" if _val is None else f"{_val:.0f}%"
            if self.tele_values[_key].text() != _text:
                self.tele_values[_key].setText(_text)
        self.ring_cpu.set_value(cpu)
        self.ring_ram.set_value(ram)
        self.ring_disk.set_value(disk, invert=True)
        self.sparkline.push(cpu, ram)
        def _led(key, label_key):
            text = self.env_labels.get(label_key).text() if label_key in self.env_labels else ""
            self.tele_leds[key].set_state(
                "ok" if text and text not in ("未检测到", "检测中…", "检测超时", "未知") else "off")
        _led("gpu", "gpu"); _led("driver", "driver"); _led("vodka", "vodka_path")
        try:
            self.app.rail_leds["gpu"].set_state(self.tele_leds["gpu"]._state)
        except Exception:
            pass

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
        if hasattr(self, "progress_ring"):
            self.progress_ring.set_value(0)
            self.progress_pct.setText("0%")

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
                        if child.is_dir() and vodka_layout.is_install_dir(child):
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
        raise RuntimeError("还没有可用的 VODKA / LMB 目录：请先单独执行第 1 步“解压全量包”，或在上方选择已安装的目录。")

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
            raise RuntimeError("已扫描所有本地磁盘，未找到 VODKA / LMB 全量包。请放入官方 vodka-win64、第三方分支（如 vodka-continued）或 LMB 全量包 ZIP/7Z/RAR。")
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
        before_root = vodka_layout.resolve_install_root(install_target) or install_target
        before_pairs = backend.snapshot_launcher_pairs(before_root)
        install_root = backend.extract_package(package, install_target, log=ctx.write_log)
        version = backend._package_version(package, Path(install_root))
        ctx.write_log(f"全量包验证通过：{install_root}（VODKA 启动器版本 v{version}）")
        pair = backend.resolve_deployed_pair(install_root, package, before_pairs)
        shortcut = ""
        if pair:
            backend.sync_launcher_config(install_root, pair[0], log=ctx.write_log)
            try:
                info = backend.create_desktop_shortcut_info(
                    install_root, version=version, launcher_name=pair[1])
                shortcut = info["shortcut"]
                ctx.write_log(f"已在桌面创建对应版本启动器快捷方式：{shortcut} → 目标 {info['target']}，工作目录 {info['working_dir']}")
            except Exception as exc:
                ctx.write_log("桌面快捷方式创建失败：" + str(exc))
        ctx.set_progress(100, "第 1 步完成")
        return {"root": str(install_root), "package": str(package), "version": version,
                "target": str(install_target), "folder": str(package.parent),
                "shortcut": shortcut, "launcher": pair[1] if pair else ""}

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
        shortcut_line = f"桌面快捷方式：{result['shortcut']}。" if result.get("shortcut") else ""
        self.set_summary(
            f"第 1 步已完成：已解压 {Path(result['package']).name} 到 {root}（VODKA 启动器 v{result['version']}）。"
            f"{shortcut_line}"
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
        self.set_summary(f"第 2 步已完成：运行库处理完成（LMB 为关键文件检查，VODKA 专属运行库不适用），目录 {root}。", True)
        self.append_log(f"第 2 步已完成：内置运行库已安装到 {root}")

    def _single_task_nvidia(self, ctx):
        if backend.detect_gpu_vendor() == "amd":
            ctx.write_log("检测到 AMD 显卡，跳过第 3 步 NVIDIA 优化。"
                          "备注：AMD 驱动需要手动去 AMD 官网下载更新；不想更新可直接跳过本步。")
            ctx.set_progress(100, "第 3 步已跳过（AMD 显卡）")
            return {"page": "AMD 显卡，已跳过第 3 步；驱动请手动去 AMD 官网下载更新，不想更新可直接跳过"}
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
        ctx.write_log("单独执行第 4 步：打开启动器并检查运行库")
        root = self._resolve_install_root()
        self.root_path = root
        version = self._installed_version_text(root)
        ctx.write_log(f"目标目录：{root}（启动器版本 v{version}）")
        ctx.set_progress(10, "在桌面创建启动器快捷方式")
        shortcut = ""
        launcher_name = ""
        try:
            info = backend.create_desktop_shortcut_info(root, version=version)
            shortcut = info["shortcut"]
            launcher_name = info.get("launcher", "")
            ctx.write_log(f"已在桌面创建对应版本启动器快捷方式：{shortcut} → 目标 {info['target']}，工作目录 {info['working_dir']}")
        except Exception as exc:
            ctx.write_log("桌面快捷方式创建失败：" + str(exc))
        ctx.set_progress(35, "打开启动器（不启动游戏）")
        launcher = Path(backend.launch_vodka(root, launcher_name=launcher_name))
        ctx.write_log(f"已打开启动器 {launcher.name}（只打开启动器，不自动启动游戏）")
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

    def refresh_environment(self, force=False):
        # 独立后台线程读取，不走 run_task：不占忙碌状态、不阻塞界面、可重复点（防重入）
        if getattr(self, "_env_loading", False):
            return
        if self._env_cache is not None and not force:
            self.show_environment(self._env_cache)
            return
        self._env_loading = True
        self.env_refresh_button.setEnabled(False)
        self.env_refresh_button.setText("检测中…")
        for label in self.env_labels.values():
            if label.text() in ("", "读取中", "未检测到"):
                label.setText("检测中…")
        worker = Worker(lambda ctx: backend.get_system_info(force=force), self)
        self._env_worker = worker
        # 看门狗：12 秒没回来先把界面放开，避免看起来卡死
        QTimer.singleShot(12000, lambda: self._env_timeout(worker))
        worker.succeeded.connect(lambda info: self._env_done(worker, info))
        worker.failed.connect(lambda message: self._env_failed(worker, message))
        worker.start()

    def _env_release(self, worker):
        if getattr(self, "_env_worker", None) is not worker:
            return False
        self._env_worker = None
        self._env_loading = False
        self.env_refresh_button.setEnabled(True)
        self.env_refresh_button.setText("重新读取环境")
        return True

    def _env_done(self, worker, info):
        if self._env_release(worker):
            self._env_cache = info
            self.show_environment(info)
            self.append_log("当前环境读取完成。")

    def _env_failed(self, worker, message):
        if self._env_release(worker):
            for label in self.env_labels.values():
                label.setText("未检测到")
            self.append_log(f"当前环境读取失败：{message}")

    def _env_timeout(self, worker):
        if getattr(self, "_env_worker", None) is worker and self._env_loading:
            self._env_release(worker)
            for label in self.env_labels.values():
                if label.text() == "检测中…":
                    label.setText("检测超时")
            self.append_log("当前环境读取超时（12 秒），已放开界面；可点「重新读取环境」重试。")

    def show_environment(self, info):
        captions = {"os": "系统", "gpu": "显卡", "driver": "驱动", "ram_gb": "内存", "vodka_path": "VODKA"}
        for key, label in self.env_labels.items():
            value = info.get(key) or "未检测到"
            if key == "ram_gb" and value != "未检测到":
                value = f"{value} GB"
            label.setText(str(value))
        if info.get("vodka_path") and not self.root_path:
            self.root_path = Path(info["vodka_path"])
        if info.get("vodka_path"):
            self.apply_detected_target(info["vodka_path"])
        self.update_telemetry()

    def _is_vodka_target(self, path_text):
        if not path_text:
            return False
        return vodka_layout.is_install_dir(Path(path_text))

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
                self.package_label.setText("未自动找到 VODKA / LMB 全量包：可点“扫描全量包”重试，或手动选择文件夹")
                self.append_log("已扫描所有本地磁盘，未找到 VODKA 全量包。")
            else:
                self.package_label.setText("未找到 VODKA 全量包（已扫描所有本地磁盘）")
                self.append_log("扫描完成：所有本地磁盘均未找到 VODKA 全量包。")
                QMessageBox.warning(self, "未找到 VODKA 全量包", "已扫描所有本地磁盘，仍未找到 VODKA 全量包。\n请确认已下载官方 vodka-win64 ZIP/7Z/RAR（文件名或所在文件夹带版本号），或手动选择全量包所在文件夹。")
            return
        self._populate_launcher_choices(packages)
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

    def _populate_launcher_choices(self, packages):
        self._launcher_choices = backend.list_launcher_choices(packages)
        self.launcher_choice.blockSignals(True)
        self.launcher_choice.clear()
        if self._launcher_choices:
            for choice in self._launcher_choices:
                self.launcher_choice.addItem(choice["label"])
            self.launcher_choice.setCurrentIndex(0)
        else:
            self.launcher_choice.addItem("（未扫描到启动器）")
        self.launcher_choice.blockSignals(False)
        if self._launcher_choices:
            self._on_launcher_choice_changed(0)
            self.append_log(f"已列出 {len(self._launcher_choices)} 个启动器版本供选择（分支+版本见下拉框）。")

    def _on_launcher_choice_changed(self, index):
        if index < 0 or index >= len(self._launcher_choices):
            return
        choice = self._launcher_choices[index]
        if choice["kind"] == "package":
            self._chosen_package = choice["path"]
            self._chosen_installed_root = ""
            folder = str(Path(choice["path"]).parent)
            self._syncing_paths = True
            try:
                self.source.setText(folder)
            finally:
                self._syncing_paths = False
            self.apply_package_folder_target(folder)
            self.package_label.setText(f"已选择：{choice['branch']} v{choice['version']}（{Path(choice['path']).name}）")
        else:
            self._chosen_package = ""
            self._chosen_installed_root = choice["path"]
            self._set_target_text(choice["path"])
            self.package_label.setText(f"已选择已安装版本：{choice['branch']} — {choice['path']}")
        self.append_log(f"选择部署：{choice['label']}")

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
        self.package_label.setText("正在扫描所有磁盘，查找最新的 VODKA / LMB 全量包……")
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
        self.package_label.setText("正在扫描所有磁盘，查找最新的 VODKA / LMB 全量包……")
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
        if backend.detect_gpu_vendor() == "amd":
            box = QMessageBox(self)
            box.setWindowTitle("AMD 显卡驱动提醒")
            box.setText(
                "检测到 AMD 显卡。\n\n"
                "第 3 步 NVIDIA 优化会自动跳过。AMD 驱动需要你自己检查版本并手动更新："
                "请去 AMD 官网下载最新驱动，更新后再部署更稳。\n"
                "不想更新也可以直接继续部署。")
            open_button = box.addButton("打开 AMD 官网驱动页", QMessageBox.ActionRole)
            continue_button = box.addButton("继续部署", QMessageBox.AcceptRole)
            box.addButton("取消", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is open_button:
                QDesktopServices.openUrl(QUrl("https://www.amd.com/zh-cn/support/download/drivers.html"))
                return
            if box.clickedButton() is not continue_button:
                return
        try:
            source, target, tool = self.validate_inputs()
        except Exception as exc:
            QMessageBox.warning(self, "无法开始", human_error(exc))
            return
        chosen = confirm_dir_matches_launcher(self, target, "部署")
        if chosen is None:
            return
        if not _same_dir(chosen, target):
            target = Path(chosen)
            self._set_target_text(str(target)) if hasattr(self, "_set_target_text") else None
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
        QSettings(ORG_NAME, APP_NAME).setValue("last_deploy_time", datetime.now().strftime("%Y-%m-%d %H:%M"))
        self.refresh_last_deploy()
        self.refresh_disk_space()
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
            if self._chosen_package and Path(self._chosen_package).is_file():
                package = Path(self._chosen_package)
                ctx.write_log(f"按所选版本部署：{package}")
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
            deployed_pair = None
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
                    raise RuntimeError("已扫描所有本地磁盘，未找到 VODKA / LMB 全量包，也没有找到已解压好的目录。请放入官方 vodka-win64、第三方分支（如 vodka-continued）或 LMB 的 ZIP/7Z/RAR 全量包。")
                self._located_package_folder = str(package.parent)
                self._located_package_name = package.name
                if len(packages) > 1:
                    ctx.write_log(f"共找到 {len(packages)} 个全量包，已选最新版；其他包所在文件夹：{packages[1].parent}")
                ctx.write_log(f"第一步：使用最新版全量包 {package}")
                if self._target_auto and not self._is_vodka_target(str(target)):
                    install_target = package.parent
                    ctx.write_log(f"安装目标：全量包所在文件夹（本体文件夹）{install_target}")
                ctx.set_progress(8, "解压并验证全量包")
                before_root = (existing[0] if existing else
                               vodka_layout.resolve_install_root(install_target) or install_target)
                before_pairs = backend.snapshot_launcher_pairs(before_root)
                install_root = backend.extract_package(package, install_target, log=ctx.write_log)
                self.root_path = install_root
                ctx.write_log(f"全量包验证通过：{install_root}")
                version = backend._package_version(package, Path(install_root))
                ctx.write_log(f"VODKA 启动器版本：v{version}")
                # 刚解压的包是哪一分支以包本身/新落地文件为准（RAR 预检拿不到时靠解压前后对比），
                # 不能用覆盖后目录的启发式，否则官方包覆盖 Continued 目录会指回 Continued。
                deployed_pair = backend.resolve_deployed_pair(install_root, package, before_pairs)
                if deployed_pair:
                    backend.sync_launcher_config(install_root, deployed_pair[0], log=ctx.write_log)
                ctx.set_step(0, "ok")

            is_lmb = vodka_layout.is_lmb_dir(install_root)
            ctx.set_step(1, "running")
            ctx.set_progress(28, "释放并安装内置离线运行库")
            if is_lmb:
                ctx.write_log("第二步：LMB 不适用 VODKA 内置离线运行库，改为 LMB 关键文件完整性检查")
            else:
                ctx.write_log("第二步：使用内置一键运行库工具，安装必选及全部可选组件")
            backend.install_runtimes(install_root, tool=tool, log=ctx.write_log)
            ctx.set_step(1, "ok" if not is_lmb else "skipped")

            if is_lmb:
                ctx.write_log("第三步：NVIDIA 优化为 VODKA 流程，LMB 跳过；首次打开 LMB 启动器完成 Prepare to Play。")
                ctx.set_progress(69, "LMB 跳过第 3 步")
                ctx.set_step(2, "skipped")
            elif backend.detect_gpu_vendor() == "amd":
                ctx.write_log("第三步：检测到 AMD 显卡，直接跳过 NVIDIA 优化，进入第四步。"
                              "备注：AMD 驱动需要手动去 AMD 官网下载更新；不想更新可直接跳过第三步。")
                ctx.set_progress(69, "AMD 显卡，跳过第 3 步")
                ctx.set_step(2, "skipped")
            else:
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
            ctx.set_progress(82, "在桌面创建启动器快捷方式")
            shortcut = ""
            launcher_name = deployed_pair[1] if deployed_pair else ""
            try:
                # 实际解压时显式传刚部署包的启动器；skip_extract 时不传，按启动器配置分支推导且不改配置。
                info = backend.create_desktop_shortcut_info(
                    install_root, version=version, launcher_name=launcher_name)
                shortcut = info["shortcut"]
                launcher_name = info.get("launcher", launcher_name)
                ctx.write_log(f"已在桌面创建对应版本启动器快捷方式：{shortcut} → 目标 {info['target']}，工作目录 {info['working_dir']}（刚部署的最新全量包目录）")
            except Exception as exc:
                ctx.write_log("桌面快捷方式创建失败：" + str(exc))
            ctx.set_progress(86, "打开启动器（不启动游戏）")
            launcher = Path(backend.launch_vodka(install_root, launcher_name=launcher_name))
            ctx.write_log(f"第四步：已打开启动器 {launcher.name}（只打开启动器，不自动启动游戏）" + ("；LMB 请先完成 Prepare to Play。" if is_lmb else ""))
            ctx.set_progress(91, "检查运行库并生成缺失清单")
            report = runtime_check.check_runtimes(install_root)
            self.last_report = report
            log_dir = app_data_dir() / "logs"
            report_path = log_dir / f"运行库检查-{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
            runtime_check.export_report(report, report_path)
            for line in report["text"].splitlines():
                ctx.write_log(line)
            ctx.write_log(f"检查报告：{report_path}")
            detected = None if is_lmb else backend.detect_existing_install()
            if detected and not _same_dir(detected, install_root):
                ctx.write_log(f"⚠ 复查：启动器当前目录 {detected} 与本次部署目录 {install_root} 不一致，正在核验启动器目录运行库……")
                try:
                    launcher_report = runtime_check.check_runtimes(detected)
                    if launcher_report["passed"]:
                        ctx.write_log("复查结果：启动器目录运行库必需项全部通过。")
                    else:
                        ctx.write_log(f"⚠ 复查结果：启动器目录仍缺 {len(launcher_report['missing'])} 项（{'、'.join(launcher_report['missing'][:6])}），请到运行库页对启动器目录一键修复。")
                except Exception as exc:
                    ctx.write_log("复查启动器目录失败：" + str(exc))
            elif detected:
                ctx.write_log(f"复查：部署目录与启动器当前目录一致（{detected}）。")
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
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(12)
        header.addWidget(PageTitle(
            "VODKA / LMB 更新工具",
            "拖入或选择已有的全量包（VODKA 官方 / Vodka Continued 等分支，或 LMB）；备份后覆盖原有启动器，并显示通俗版更新内容。",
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
        pick_hint = QLabel("支持 VODKA 官方、Vodka Continued 等分支与 LMB 全量包（ZIP / 7Z / RAR）")
        pick_hint.setObjectName("mutedSmall")
        pick_row.addWidget(pick)
        pick_row.addWidget(pick_hint, 1)
        root.addLayout(pick_row)

        self.package_status = QLabel("尚未选择全量包：把全量包拖到上方，或点“选择全量安装包”。")
        self.package_status.setObjectName("mutedSmall")
        self.package_status.setWordWrap(True)
        root.addWidget(self.package_status)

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
        self.log_panel = PageLogPanel("更新日志 // LOG", "全量包选择、预检与覆盖更新过程会显示在这里；报错时点「复制日志」发给作者排查。")
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)

    def append_log(self, text):
        self.log_panel.append_log(text)

    def open_douyin(self):
        QDesktopServices.openUrl(QUrl(DOUYIN_URL))

    def adopt_target(self, path):
        if path and not self.target.text().strip():
            self.target.setText(os.path.normpath(str(path)))

    def set_package(self, path):
        candidate = Path(path)
        check = backend.inspect_vodka_package(candidate)
        if check.get("ok") is False:
            self.package = None
            self.drop.set_file("尚未选择安装包")
            self.package_status.setText("未选中：" + check["reason"])
            self.append_log(f"全量包预检未通过：{candidate} —— {check['reason']}")
            QMessageBox.warning(
                self, "这不是可用的全量包",
                f"{candidate.name}\n\n{check['reason']}\n\n"
                "支持官方 vodka-win64、第三方分支（如 vodka-continued）与 LMB 全量包；"
                "VODKA 压缩包同一层需保留 主程序.exe + 主程序-launcher.exe 两个文件；"
                "LMB 包需 larp-launcher.exe + tools\\larp_runtime.dll（larp.exe 首次 Prepare 后生成）。",
            )
            return
        self.package = candidate
        self.drop.set_file(str(self.package))
        self.append_log(f"已选择更新包：{path}")
        if self.package.is_file():
            size_mb = self.package.stat().st_size / 1048576
            pair_text = ""
            if check.get("main") and check.get("launcher"):
                pair_text = f"：{check['main']} + {check['launcher']}"
            note = f"，已预检包含启动器文件{pair_text}" if check.get("ok") else "，" + str(check.get("reason") or "")
            self.package_status.setText(f"当前已选全量包：{self.package.name}（{size_mb:.1f} MB{note}）")

    def choose_package(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择全量包", str(Path.home() / "Desktop"), "全量包 (*.zip *.7z *.rar)")
        if path:
            self.set_package(path)

    def start_update(self):
        if not self.package or not self.package.is_file():
            QMessageBox.warning(self, "缺少全量包", "请先拖入或选择一个全量包。")
            return
        target = self.target.text()
        if not target:
            QMessageBox.warning(self, "缺少目录", "请选择原有的 VODKA / LMB 启动器目录。")
            return
        running = backend.vodka_running_processes(include_lmb=True)
        if running:
            QMessageBox.warning(
                self, "请先退出游戏/启动器",
                "检测到 VODKA / LMB 或启动器正在运行：" + "、".join(running) + "\n\n"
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
            ctx.write_log("更新：开始校验、备份并覆盖")
            return backend.vault_update(self.package, target, log=ctx.write_log)

        def done(result):
            self.update_progress.setVisible(False)
            self.update_button.setEnabled(True)
            self.notes.setPlainText(result["notes"])
            self.app.deploy_page.root_path = Path(result["root"])
            self.app.modifier_page.adopt_root(result["root"])
            self.app.runtime_page.set_root(result["root"])
            if result.get("shortcut"):
                shortcut_line = f"\n\n桌面快捷方式：\n{result['shortcut']}"
                self.append_log(f"桌面快捷方式已创建：{result['shortcut']} → 目标 {result.get('target', '')}")
            else:
                shortcut_line = "\n\n桌面快捷方式：创建失败，请查看更新日志手动创建"
                self.append_log("桌面快捷方式创建失败，请查看更新日志手动创建。")
            QMessageBox.information(self, "更新完成", f"已更新到 {result['version']}\n\n备份位置：\n{result['backup']}{shortcut_line}\n\n更新内容已显示在当前页面。")

        def failed(message):
            self.update_progress.setVisible(False)
            self.update_button.setEnabled(True)
            self.append_log("更新失败：" + message)
            QMessageBox.warning(
                self, "更新未完成",
                "备份并覆盖更新没有执行完成：\n\n" + message +
                "\n\n本次未做任何修改；完整过程见“一键部署”页的部署日志。",
            )

        self.app.run_task(
            task, on_done=done, on_error=failed,
            busy_text="正在备份并更新",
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

        hero = Card()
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
        config.setContentsMargins(22, 20, 22, 20)
        config.setSpacing(8)
        config_title = QLabel("部署设置")
        config_title.setObjectName("sectionTitle")
        config.addWidget(config_title)
        settings = QSettings(ORG_NAME, APP_NAME)
        self.target = PathRow("VODKA / LMB 目录")
        # 上次记录的是有效 LMB/VODKA 目标时优先保留（不被 VODKA 检测冲掉），否则用启动器检测
        saved_target = str(settings.value("menyoo_target", "") or "")
        initial_target = saved_target if menyoo.is_modifier_target(saved_target) else (
            backend.detect_existing_install() or saved_target)
        self.target.setText(initial_target)
        self.target.edit.editingFinished.connect(self.refresh_state)
        config.addWidget(self.target)

        find_row = QHBoxLayout()
        find_row.setContentsMargins(122, 0, 0, 0)
        find_row.setSpacing(10)
        self.find_button = QPushButton("自动查找 VODKA / LMB 目录")
        self.find_button.setProperty("secondary", True)
        self.find_button.clicked.connect(self.auto_find)
        find_hint = QLabel("自动定位启动器文件夹（配置 → 快捷方式 → 非系统盘 3 层；VODKA 官方与 Vodka Continued 等分支、LMB 都可识别，LMB 兼容性未验证）")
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
        history_row = QHBoxLayout()
        history_caption = QLabel("历史版本")
        history_caption.setMinimumWidth(112)
        history_caption.setObjectName("fieldCaption")
        self.history_choice = QComboBox()
        self.history_choice.addItem("（点“检查 GitHub 更新”后列出历史版本）")
        self._history_releases = []
        self.history_deploy_button = QPushButton("部署所选历史版本")
        self.history_deploy_button.setProperty("secondary", True)
        self.history_deploy_button.clicked.connect(self.start_history_deploy)
        history_row.addWidget(history_caption)
        history_row.addWidget(self.history_choice, 1)
        history_row.addWidget(self.history_deploy_button)
        source_layout.addLayout(history_row)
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
        mode_caption.setMinimumWidth(112)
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
        cmode_caption.setMinimumWidth(112)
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
        side.setContentsMargins(22, 20, 22, 20)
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

        self.log_panel = PageLogPanel("修改器日志 // LOG", "修改器的比对、备份、写入和 SHA256 校验过程会显示在这里；报错时点「复制日志」发给作者排查。", height=72)
        self.log = self.log_panel.log
        root.addWidget(self.log_panel, 1)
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
        kind = vodka_layout.target_kind(target)
        if kind is None:
            self.state_label.setText("当前状态：该目录既不是 VODKA（主程序与启动器成对文件），也不是 LMB（larp-launcher.exe + lmb.toml 或 tools\\larp_runtime.dll）")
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
                + ("\n" + vodka_layout.LMB_COMPAT_WARNING if kind == "lmb" else "")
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
        if kind == "lmb":
            if not vodka_layout.lmb_ready(target):
                lines.append("LMB 还没完成首次准备（Prepare to Play），准备完再部署")
            lines.append(vodka_layout.LMB_COMPAT_WARNING)
            lines.append("分支提示：Menyoo 部署后在 LMB 启动器的模组入口启用/实测；Kerosene 由根目录 xinput1_4.dll 加载")
        elif vodka_layout.branch_tag(target) != "VODKA":
            lines.append(f"分支提示：{branch_text} 的 Mods 页可启用/停用 MenyooDX12；Kerosene 由根目录 xinput1_4.dll 加载，不受 Mods 开关控制")
        self.state_label.setText("\n".join(lines))

    def set_target(self, path):
        if path:
            self.target.setText(os.path.normpath(str(path)))
        self.refresh_state()

    def adopt_root(self, path):
        if path and not menyoo.is_modifier_target(self.target.text().strip()):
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
            return menyoo.detect_modifier_dir()

        def done(path):
            self.find_button.setEnabled(True)
            if silent and menyoo.is_modifier_target(self.target.text().strip()):
                self.refresh_state()
                return  # 静默自动查找不冲掉已选的有效目标（含 LMB）
            if path:
                previous = os.path.normpath(self.target.text().strip()) if self.target.text().strip() else ""
                changed = previous.lower() != os.path.normpath(str(path)).lower()
                self.set_target(path)
                QSettings(ORG_NAME, APP_NAME).setValue("menyoo_target", str(path))
                if changed:
                    branch = vodka_layout.branch_display(path)
                    self.append_log(f"已定位启动器文件夹（{branch}）：修改器将部署到 {path}")
            else:
                self.refresh_state()
                self.append_log("未自动找到 VODKA / LMB 启动器文件夹，请手动选择包含主程序与启动器（如 vodka.exe / vodka-continued.exe，或 LMB 的 larp-launcher.exe）的文件夹。")
                if not silent:
                    QMessageBox.information(self, "未找到 VODKA / LMB 目录", "没有自动找到 VODKA / LMB 安装目录。\n请点击“浏览”手动选择包含主程序与启动器的文件夹（VODKA 官方 vodka.exe + vodka-launcher.exe、第三方分支如 vodka-continued.exe + vodka-continued-launcher.exe，或 LMB 的 larp-launcher.exe）。")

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
            import json as _json
            import urllib.request as _urlreq
            latest = modifier_updates.fetch_latest(kind)
            releases = [latest]
            try:
                source_info = modifier_updates.SOURCES[kind]
                request = _urlreq.Request(
                    f"https://api.github.com/repos/{source_info['repo']}/releases?per_page=30",
                    headers={"User-Agent": "VodkaDeployer", "Accept": "application/vnd.github+json"})
                with _urlreq.urlopen(request, timeout=20) as response:
                    raw_list = _json.loads(response.read().decode("utf-8", "replace"))
                releases = []
                for raw in raw_list:
                    try:
                        releases.append(modifier_updates.normalize_release(kind, raw))
                    except Exception:
                        continue
                if not releases:
                    releases = [latest]
            except Exception:
                pass
            return {"latest": latest, "releases": releases}

        def done(payload):
            release = payload["latest"]
            self._history_releases = payload["releases"]
            self.history_choice.clear()
            for item in self._history_releases:
                self.history_choice.addItem(
                    f"{item['tag']}（{str(item['published_at'])[:10]}）")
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

    def _lmb_warning_suffix(self, target):
        if vodka_layout.target_kind(target) == "lmb":
            return "\n\n" + vodka_layout.LMB_COMPAT_WARNING
        return ""

    def _validate_modifier_target_ui(self, target):
        """目标不合格时弹窗并返回 False；LMB 未 Prepare 给明确提示。"""
        kind = vodka_layout.target_kind(target)
        if kind is None:
            QMessageBox.warning(self, "不是 VODKA / LMB 目录", "请先选择 VODKA 安装目录（包含主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe），或 LMB 目录（larp-launcher.exe + lmb.toml 或 tools\\larp_runtime.dll）。")
            return False
        if kind == "lmb" and not vodka_layout.lmb_ready(target):
            QMessageBox.warning(self, "LMB 还没准备好", vodka_layout.LMB_NOT_READY + "。\n请先打开 LMB 启动器完成首次 Prepare to Play，生成 larp.exe 后再部署修改器。")
            return False
        return True

    def start_history_deploy(self):
        index = self.history_choice.currentIndex()
        if index < 0 or index >= len(getattr(self, "_history_releases", [])):
            QMessageBox.information(self, "先检查更新", "先点“检查 GitHub 更新”，历史版本列出来后再选。")
            return
        self.start_github_deploy(self._history_releases[index])

    def start_github_deploy(self, release=None):
        kind = self.kind
        if kind not in ("menyoo", "kerosene"):
            return
        target = self.target.text().strip()
        if not target or not Path(target).is_dir():
            QMessageBox.warning(self, "不是 VODKA / LMB 目录", "请先选择 VODKA 或 LMB 安装目录，再从 GitHub 获取最新版部署。")
            return
        if not self._validate_modifier_target_ui(target):
            return
        if not self._confirm_target_matches_launcher(target):
            return
        source = modifier_updates.SOURCES[kind]
        version_text = f"最新版 {release['tag']}" if release else "最新版"
        message = (
            f"将从 GitHub 原仓库获取 {source['name']} {version_text} 并部署到：\n{target}\n\n"
            f"原作者：{source['author']}\nGitHub 原仓库：{source['repo_url']}\n\n"
            "下载后会按原仓库 SHA256SUMS 校验，旧文件先备份，重复文件自动跳过；"
            "更新完成后会弹出窗口显示本次更新内容。建议先关闭游戏。是否继续？"
            + self._lmb_warning_suffix(target)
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
            if release is not None:
                import re as _re
                cache_folder = cache_root / kind / _re.sub(r"[^0-9A-Za-z._-]+", "_", release["tag"])
                downloaded = modifier_updates.download_release(
                    release, cache_folder, log=ctx.write_log,
                    progress=lambda v, t: ctx.set_progress(3 + int(v * 0.37), t))
                result = modifier_updates.deploy_archive(
                    downloaded["path"], target, mode=mode, with_chaos=with_chaos,
                    log=ctx.write_log,
                    progress=lambda v, t: ctx.set_progress(40 + int(v * 0.6), t))
                result["release"] = release
                result["downloaded"] = downloaded
                return result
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

    def paintEvent(self, event):
        super().paintEvent(event)
        if _is_tech():
            draw_hud_frame(QPainter(self), QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), grid=True)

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

    def _confirm_target_matches_launcher(self, target):
        """部署目标与启动器配置里真正在用的安装不一致时，先警告确认，避免装错目录还报成功。"""
        if vodka_layout.target_kind(target) == "lmb":
            return True
        detected = backend.detect_existing_install()
        if not detected:
            return True
        if os.path.normcase(os.path.normpath(str(target))) == os.path.normcase(os.path.normpath(detected)):
            return True
        branch = vodka_layout.branch_display(detected)
        message = (
            "注意：你选的部署目录和 VODKA 启动器当前使用的安装不一致。\n\n"
            f"启动器当前使用（{branch}）：\n{detected}\n\n"
            f"本次将部署到：\n{target}\n\n"
            "如果平时是用启动器那个目录进游戏，装到这里游戏里是呼不出菜单的。\n"
            "确定要部署到上面这个目录吗？"
        )
        return QMessageBox.question(self, "部署目录与启动器不一致", message,
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes

    def start_deploy(self):
        target = self.target.text().strip()
        if not target or not Path(target).is_dir():
            QMessageBox.warning(self, "路径无效", "请选择 VODKA 或 LMB 安装目录（VODKA 含主程序与启动器成对文件，LMB 含 larp-launcher.exe）。")
            return
        if not self._validate_modifier_target_ui(target):
            return
        if self.kind != "custom" and not self._confirm_target_matches_launcher(target):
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
            "只写入 mods\\ 目录；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>，不删除其他文件。\n建议先关闭游戏。是否继续？"
            + self._lmb_warning_suffix(target)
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
                if result.get("target_kind") == "lmb":
                    enable_line = f"在 LMB 启动器的模组入口启用 MenyooDX12 并实测，再进游戏按 {result['open_key']} 呼出；兼容性未验证，无法呼出或崩溃请删 plugins\\MenyooDX12.dll 并恢复备份。"
                else:
                    enable_line = f"回到 VODKA 启动器刷新 Mods 列表并启用 MenyooDX12，再进游戏按 {result['open_key']} 呼出。"
                QMessageBox.information(
                    self, "Menyoo 修改器部署完成",
                    f"已安装 {result['total']} 个文件（新增 {result['new']}，覆盖 {result['overwritten']}，跳过 {result['skipped']}）\n"
                    f"位置：{result['mods']}{backup_line}\n\n"
                    f"{enable_line}\n部署报告：{report_path}",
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
            "写入：xinput1_4.dll（目标根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）",
        ]
        if state["loader_foreign"]:
            lines += ["", "注意：检测到已有其他模组的 xinput1_4.dll，继续会先备份旧文件再替换，可能影响该模组。"]
        if state["menyoo_installed"]:
            lines += ["", "注意：当前已安装 Menyoo，两者默认都用 F4 呼出，可能互相干扰；建议只保留一个或改键。"]
        lines += ["", "被覆盖的旧文件先备份到 Kerosene-backup\\<时间>\\；不动 Menyoo 的文件。建议先关闭游戏。是否继续？"]
        if vodka_layout.target_kind(target) == "lmb":
            lines += ["", vodka_layout.LMB_COMPAT_WARNING]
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
                    + (f"回到 LMB 启动器进游戏实测，按 {result['menu_key']} 呼出菜单；兼容性未验证，无法呼出或崩溃请恢复备份。备注：{result['note']}。\n部署报告：{report_path}"
                     if result.get("target_kind") == "lmb" else
                     f"回到 VODKA 启动器点 Play 进游戏，按 {result['menu_key']} 呼出菜单；备注：{result['note']}。\n部署报告：{report_path}"),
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
        if not target or not Path(target).is_dir() or not menyoo.is_modifier_target(target):
            QMessageBox.warning(
                self, "不是 VODKA / LMB 目录",
                "Mod 压缩包已收到，但还没有有效的 VODKA / LMB 目录。\n"
                "请先点“自动查找 VODKA / LMB 目录”或“浏览”选择包含主程序与启动器的文件夹，再点“自动部署 Mod 压缩包”。",
            )
            self.refresh_state()
            return
        if not self._validate_modifier_target_ui(target):
            self.refresh_state()
            return
        if not self._confirm_target_matches_launcher(target):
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
            "建议先关闭游戏。是否开始自动部署？"
            + self._lmb_warning_suffix(target)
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
                + ("\n\n在 LMB 启动器的模组入口启用需要的 Mod 并实测；兼容性未验证。\n"
                   if vodka_layout.target_kind(target) == "lmb" else
                   "\n\n回到 VODKA 启动器刷新 Mods 列表并启用需要的 Mod。\n")
                + f"Mod 文档原作者：{MOD_DOC_AUTHOR}（抖音）\n{MOD_DOC_URL}",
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



MOD_DOC_ITEMS = [
    ('【游戏本体】GTA6大葱哥泄露', 'https://pan.quark.cn/s/b35941b0ada5', '启动器目前N卡推荐伏特加，A卡推荐LARP'),
    ('【修改器】larp启动器专用 本人推荐用下面的Kerosene', 'https://pan.quark.cn/s/1d750ba4ffe8', ''),
    ('【启动器】larp 1.4', 'https://pan.quark.cn/s/e76da1a9d62e', '当前最新版本支持N卡和A卡'),
    ('larp闪退修复', 'https://pan.quark.cn/s/26016ac67079', 'LARP 闪退修复文件'),
    ('跳过序章存档+100%通关存档', 'https://pan.quark.cn/s/92e24f711704', ''),
    ('【修改器】Kerosene', 'https://pan.quark.cn/s/13d9115bf238', '当前最好用修改器之一 支持伏特加和larp'),
    ('曼迪替换露西亚mod 可更换男女主外观', 'https://pan.quark.cn/s/b517c3be6865', '支持伏特加和larp'),
    ('exe文件 game_scarlett_master.exe', 'https://pan.quark.cn/s/ad88dac34381', '缺exe文件的来这下'),
    ('联机插件，依赖larp启动器', 'https://pan.quark.cn/s/817b39a3f56a', 'Bug较多，跟兄弟开黑跑跑图对枪还行'),
    ('【启动器】vodka伏特加 当前最新0.7.6', 'https://pan.quark.cn/s/45bc9489c22d', '支持N/A卡，A卡优化还不完美'),
    ('伏特加运行库全部文件', 'https://pan.quark.cn/s/ba4e119b6f50', '解压后全部文件拖启动器根目录'),
    ('伏特加F9 F10菜单汉化', 'https://pan.quark.cn/s/a28281983e16', ''),
    ('艾达王Mod 脸模替换女主', 'https://pan.quark.cn/s/4c82670b93c9', ''),
    ('中文配音Mod', 'https://pan.quark.cn/s/709609b7c08b', ''),
    ('女主体型调整Mod', 'https://pan.quark.cn/s/b62362f68d83', ''),
    ('热咖啡Mod', 'https://pan.baidu.com/s/1rjmQLRCE8ui3RiRZltjnEA?pwd=csyx', '提取码 csyx，内置视频安装教程'),
    ('艾什莉 克莱尔脸模Mod', 'https://pan.quark.cn/s/2d4ff5f536bb', ''),
    ('超能力Mod', 'https://pan.quark.cn/s/df1736ba953a', '可飞行，镭射眼，冲击波等等'),
    ('Menyoo修改器-刷车带预览图', 'https://pan.quark.cn/s/f0b8f20dddca', ''),
    ('路人与电台字幕', 'https://pan.quark.cn/s/5a718a9b2eea', ''),
    ('LMB启动器', 'https://pan.quark.cn/s/91c302db7eea', ''),
    ('特狼谱Mod', 'https://pan.quark.cn/s/efa7820f92e3', ''),
    ('DLC全解锁', 'https://pan.quark.cn/s/75aee00e1e03', ''),
    ('蜘蛛侠Mod', 'https://pan.quark.cn/s/01c1c0e147a7', ''),
    ('房产宠物MOD', 'https://pan.quark.cn/s/cb8adcb92b3c', ''),
    ('一起跳舞', 'https://pan.quark.cn/s/79d6a178c51b', ''),
    ('街区经营与地盘争夺', 'https://pan.quark.cn/s/2a2d7724053a', ''),
    ('随身武器柜与数字快捷栏', 'https://pan.quark.cn/s/57db31de6cf9', ''),
    ('附近收集品高亮', 'https://pan.quark.cn/s/06b42c8b390e', ''),
    ('善恶业力与理智控制', 'https://pan.quark.cn/s/6e28f255b66f', ''),
    ('蒂法-内含12套服装', 'https://pan.quark.cn/s/177f27ca84f1', ''),
    ('车载电台轮盘与播客点播', 'https://pan.quark.cn/s/29082a29d2b0', ''),
    ('极简车速与转速仪表', 'https://pan.quark.cn/s/2f1bf9112fa8', ''),
    ('开局就可用作弊码', 'https://pan.quark.cn/s/a7ea553a3f0e', ''),
    ('beautyLu-v0.4.7 角色切换妆容发型体型调整', 'https://pan.quark.cn/s/da156c72feaa', ''),
    ('F9F10汉化 0.9版本及以上专用', 'https://pan.quark.cn/s/ab65639b5ecc', ''),
    ('真实车标一键安装器', 'https://pan.quark.cn/s/4d47237686da', ''),
    ('室内奔跑', 'https://pan.quark.cn/s/805452ffd8fa', ''),
    ('电话激活飞行汽车', 'https://pan.quark.cn/s/0c7b5135977b', ''),
    ('网易云音乐车载电台', 'https://pan.quark.cn/s/91d2fc46ffbe', ''),
    ('现实热门车整合包（当前8台）', 'https://pan.quark.cn/s/ea9eecee6893', '小米/极氪/宝马/路特斯/奔驰/小鹏汇天'),
    ('兰博基尼Revuelto', 'https://pan.quark.cn/s/564f16584510', ''),
    ('奔驰AMG-C43', 'https://pan.quark.cn/s/dfe3330612a3', ''),
    ('法拉利SF90', 'https://pan.quark.cn/s/84d797d6afaa', ''),
    ('奥迪RS7-R', 'https://pan.quark.cn/s/51dd207f0200', ''),
    ('布加迪ChironPurSport', 'https://pan.quark.cn/s/b3e9a97110b4', ''),
    ('手机交友 约会系统热咖啡', 'https://pan.quark.cn/s/4601d32b80b3', ''),
    ('露西亚新造型（换脸换发换身材）', 'https://pan.quark.cn/s/e770b7275751', ''),
    ('Vicky 去掉纹身', 'https://pan.quark.cn/s/9067750fe90d', ''),
    ('宝马 M4 替代 Cypher', 'https://pan.quark.cn/s/8523f9e12ad1', ''),
    ('车辆槽位 Car Slots v0.6.1（额外100个存车位）', 'https://pan.quark.cn/s/71d3744a8e9a', ''),
    ('房车安家', 'https://pan.quark.cn/s/7a1e03b84ee0', ''),
    ('崔佛', 'https://pan.quark.cn/s/f671d03687be', ''),
    ('迈阿密战术执勤 Mod 警察模组+SWAT军队模组', 'https://pan.quark.cn/s/92bdf32d2379', '玩法丰富，独立经济系统'),
    ('钢铁侠MK85', 'https://pan.quark.cn/s/787ea0b34616', ''),
    ('奥迪R8', 'https://pan.quark.cn/s/7b42916110f2', ''),
    ('宝马M3旅行版', 'https://pan.quark.cn/s/f2194479e551', ''),
    ('杜卡迪 Streetfighter V4 S', 'https://pan.quark.cn/s/2f7ef5801332', ''),
    ('宝马 M5 竞速版', 'https://pan.quark.cn/s/03e88aa22c23', ''),
    ('日产 GT-R R35 Rocket Bunny宽体', 'https://pan.quark.cn/s/0d033f09784a', ''),
    ('长筒袜合集28款', 'https://pan.quark.cn/s/41791762e577', '商店可买，衣柜独立分类'),
    ('vodka社区接棒后版本', 'https://pan.quark.cn/s/0e9affaf5a7e', '官方停更后其他团队继续做的版本'),
]


class ModPage(QWidget):
    """Mod 部署专栏：重生游戏 Mod 文档全部条目 + 跳转口，下载后拖入任意位置自动部署。"""

    def __init__(self, app):
        super().__init__()
        self.app = app
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)
        root.addWidget(PageTitle("Mod 部署", "Mod 文档原作者：重生游戏（抖音）· 点「打开下载」跳转网盘，下载后把压缩包拖到软件任意位置即可自动部署"))
        card = Card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(8)
        head = QHBoxLayout()
        title = QLabel(f"全部 Mod（{len(MOD_DOC_ITEMS)} 个）")
        title.setObjectName("sectionTitle")
        head.addWidget(title)
        head.addStretch(1)
        doc_button = QPushButton("打开原 Mod 文档")
        doc_button.setProperty("secondary", True)
        doc_button.clicked.connect(lambda: (self.append_log("打开原 Mod 文档（重生游戏）"), QDesktopServices.openUrl(QUrl(MOD_DOC_URL))))
        head.addWidget(doc_button)
        layout.addLayout(head)
        for name, url, note in MOD_DOC_ITEMS:
            row = QHBoxLayout()
            row.setSpacing(10)
            label = QLabel(name + (f"\n{note}" if note else ""))
            label.setWordWrap(True)
            row.addWidget(label, 1)
            button = QPushButton("打开下载")
            button.setProperty("secondary", True)
            button.clicked.connect(lambda checked=False, u=url, n=name: (self.append_log(f"打开下载：{n}"), QDesktopServices.openUrl(QUrl(u))))
            row.addWidget(button)
            layout.addLayout(row)
        root.addWidget(card)
        self.log_panel = PageLogPanel("Mod 日志 // LOG", "打开下载、跳转文档等操作会记录在这里；报错时点「复制日志」发给作者排查。")
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)
        root.addStretch(1)

    def append_log(self, text):
        self.log_panel.append_log(text)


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
            "VODKA 按包内官方清单逐项核验文件与 SHA256 并检查系统组件，缺失可一键修复；LMB 做关键文件完整性检查，VODKA 专属运行库显示不适用。",
        ))
        self.smart_banner = QLabel("智能检测：点「自动查找」后汇总全部安装、显卡推荐与修复建议。")
        self.smart_banner.setObjectName("summaryBanner")
        self.smart_banner.setWordWrap(True)
        root.addWidget(self.smart_banner)
        card = Card()
        lay = QVBoxLayout(card)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        self.root_row = PathRow("VODKA / LMB 目录")
        detected = backend.detect_existing_install()
        self.root_row.setText(str(detected or ""))
        self.root_row.edit.editingFinished.connect(self._update_root_status)
        lay.addWidget(self.root_row)

        find_row = QHBoxLayout()
        find_row.setContentsMargins(122, 0, 0, 0)
        find_row.setSpacing(10)
        self.find_button = QPushButton("自动查找 VODKA / LMB 目录")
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
        self.dir_compare = QLabel("")
        self.dir_compare.setWordWrap(True)
        self.dir_compare.setContentsMargins(122, 0, 0, 0)
        lay.addWidget(self.dir_compare)

        options = QHBoxLayout()
        self.optional = QCheckBox("同时检查可选组件（DLSS RR、Late Warp、INT8）")
        self.check_button = QPushButton("开始检查")
        self.check_button.clicked.connect(self.start_check)
        self.repair_button = QPushButton("一键修复")
        self.repair_button.setToolTip("修复缺失或校验不符的运行库文件：先用内置离线运行库包重装并校验 SHA256，必要时联网按当前清单补齐；VC++ / WebView2 缺失时下载微软官方安装包并静默安装")
        self.repair_button.clicked.connect(self.start_repair)
        self.unlock_button = QPushButton("修复启动器打不开（清会话锁）")
        self.unlock_button.setProperty("secondary", True)
        self.unlock_button.setToolTip("关游戏后再开启动器提示“会话正在使用中 / could not open the launcher window”时点这里：结束残留的 VODKA 进程并清理启动器会话锁文件")
        self.unlock_button.clicked.connect(self.clear_session_lock)
        self.export_button = QPushButton("导出检查报告")
        self.export_button.setProperty("secondary", True)
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_current)
        options.addWidget(self.optional)
        options.addStretch(1)
        options.addWidget(self.unlock_button)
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
        self.log_panel = PageLogPanel("运行库日志 // LOG", "目录定位、检查与一键修复过程会显示在这里；报错时点「复制日志」发给作者排查。")
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)
        self._update_root_status()
        # 自动检索在进入本页时触发（MainWindow.navigate），与一键部署扫描互不抢占

    def append_log(self, text):
        self.log_panel.append_log(text)


    def clear_session_lock(self):
        answer = QMessageBox.question(
            self, "修复启动器打不开（清会话锁）",
            "这会结束残留的 VODKA 游戏和启动器进程，并清理启动器会话锁文件。\n"
            "如果游戏还开着，请先存档退出。继续吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        result = backend.clear_launcher_session_lock()
        killed = "、".join(result["killed"]) or "无残留进程"
        message = f"已清理：结束进程 {killed}；删除锁文件 {len(result['removed'])} 个。"
        if result["errors"]:
            message += "\n部分失败：" + "；".join(result["errors"])
        message += "\n现在重新打开 VODKA 启动器试试；还打不开就重启电脑。"
        self.status_label.setText(message)
        QMessageBox.information(self, "修复启动器打不开（清会话锁）", message)

    def _set_busy(self, busy):
        self._busy = bool(busy)
        self.check_button.setEnabled(not busy)
        self.repair_button.setEnabled(not busy)
        self.find_button.setEnabled(not busy and not self._locating)
        self.optional.setEnabled(not busy)

    def _update_root_status(self):
        text = self.root_row.text().strip()
        detected = backend.detect_existing_install()
        if hasattr(self, "dir_compare"):
            if detected and text and not _same_dir(text, detected):
                self.dir_compare.setText(f"⚠ 目录不一致！启动器当前目录：{detected}　|　检查目录：{text}　—— 检查/修复的是检查目录，启动器里仍可能显示缺失。")
                self.dir_compare.setStyleSheet("color:#ffb020;font-weight:800;")
            elif detected:
                self.dir_compare.setText(f"启动器当前目录：{detected}　|　检查目录：{text or '未选择'}　✓ 一致")
                self.dir_compare.setStyleSheet("color:#00ffc8;font-weight:700;")
            else:
                self.dir_compare.setText(f"启动器当前目录：未检测到（启动器未运行过或配置缺失）　|　检查目录：{text or '未选择'}")
                self.dir_compare.setStyleSheet("")
        if not text:
            self.root_status.setText("")
            return
        target = Path(text)
        if target.is_dir() and vodka_layout.is_lmb_dir(target):
            ready_text = "已完成 Prepare" if vodka_layout.lmb_ready(target) else "还没完成首次 Prepare to Play（larp.exe 未生成）"
            self.root_status.setText(
                f"已识别：{vodka_layout.branch_display(target)} v{backend.installed_version_text(target)}"
                f"（larp-launcher.exe，{ready_text}）；VODKA 专属运行库不适用，只查关键文件")
            if hasattr(self, "dir_compare"):
                self.dir_compare.setText(f"LMB 目录：{text}（不与 VODKA 启动器配置对账）")
                self.dir_compare.setStyleSheet("color:#00ffc8;font-weight:700;")
        elif target.is_dir() and vodka_layout.is_vodka_dir(target):
            pair = vodka_layout.expected_pair_names(target)
            self.root_status.setText(
                f"已识别：{vodka_layout.branch_display(target)}（{pair[0]} + {pair[1]}）"
            )
        elif target.is_dir():
            self.root_status.setText("该文件夹里没有可识别的 VODKA / LMB 安装（VODKA 需主程序+启动器成对，LMB 需 larp-launcher.exe + tools\\larp_runtime.dll）")
        else:
            self.root_status.setText("目录不存在，请点“自动查找 VODKA / LMB 目录”或“浏览”重新选择")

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
            try:
                installs = backend.find_all_installs(result.get("packages") or ())
                self.smart_banner.setText(backend.smart_summary(installs, root or self.root_row.text().strip()))
                self.append_log(self.smart_banner.text())
            except Exception:
                pass
            if root:
                self.set_root(root)
                detected = result.get("detected")
                if detected and _same_dir(detected, root):
                    try:
                        detected_version = backend.installed_version_text(root)
                        info = backend.create_desktop_shortcut_info(
                            root, version=detected_version if detected_version != "未知" else "")
                        self.append_log(f"智能检测已确认启动器当前目录，桌面快捷方式已覆盖更新：{info['shortcut']} → 目标 {info['target']}，工作目录 {info['working_dir']}")
                    except Exception as exc:
                        self.append_log("桌面快捷方式更新失败：" + str(exc))
                branch = vodka_layout.branch_display(root)
                self.locate_status.setText(f"已自动定位 {branch}：{root}（{result.get('how', '')}）")
                self.append_log(f"运行库检查：已自动定位 {branch} 目录：{root}（{result.get('how', '')}）")
            else:
                self.locate_status.setText("未自动找到 VODKA 目录：可放入全量包后重试，或手动选择包含成对主程序与启动器的文件夹")
                if not silent:
                    self.append_log("运行库检查：未自动找到 VODKA 目录。")
                    QMessageBox.information(
                        self, "未找到 VODKA 目录",
                        "没有自动找到 VODKA 目录。\n请确认已放入官方或第三方分支（如 vodka-continued）全量包并完成解压，或点“浏览”手动选择含主程序与启动器的文件夹。",
                    )

        def failed(message):
            self._locating = False
            self.find_button.setEnabled(not self._busy)
            self.locate_status.setText("自动查找未完成，可点击“自动查找 VODKA 目录”重试")
            self.append_log("运行库检查：自动查找目录失败：" + message)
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
            QMessageBox.warning(self, "缺少目录", "请先点“自动查找 VODKA / LMB 目录”或“浏览”选择所在目录。")
            return
        chosen = confirm_dir_matches_launcher(self, path, "检查")
        if chosen is None:
            return
        if not _same_dir(chosen, path):
            path = chosen
            self.set_root(path)
        self._set_busy(True)
        self.status_label.setText("正在检查运行库……")
        include_optional = self.optional.isChecked()

        def task(ctx):
            ctx.write_log(f"开始检查运行库：{path}")
            return runtime_check.check_runtimes(path, include_optional=include_optional)

        def failed(message):
            self._set_busy(False)
            self.status_label.setText("检查未完成")
            self.append_log("运行库检查失败：" + message)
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
            QMessageBox.warning(self, "缺少目录", "请先点“自动查找 VODKA / LMB 目录”或“浏览”选择有效目录，再点“一键修复”。")
            return
        chosen = confirm_dir_matches_launcher(self, path, "修复")
        if chosen is None:
            return
        if not _same_dir(chosen, path):
            path = chosen
            self.set_root(path)
        if vodka_layout.is_lmb_dir(path):
            answer = QMessageBox.question(
                self, "LMB 完整性检查",
                f"LMB 目录：\n{path}\n\n"
                "VODKA 专属运行库（DLSS/MFG 等）对 LMB 不适用，不会安装。\n"
                "这里只检查 LMB 关键文件；缺失时请用 LMB 全量包覆盖更新或重新部署补齐。\n\n是否继续检查？",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
            if answer != QMessageBox.Yes:
                return
            self.start_check()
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
            try:
                repaired_version = backend.installed_version_text(path)
                info = backend.create_desktop_shortcut_info(
                    path, version=repaired_version if repaired_version != "未知" else "")
                self.append_log(f"修复后桌面快捷方式已覆盖更新：{info['shortcut']} → 目标 {info['target']}，工作目录 {info['working_dir']}")
            except Exception as exc:
                self.append_log("桌面快捷方式更新失败：" + str(exc))
            self.summary.setText(summary_text)
            self.status_label.setText("一键修复完成")
            self.append_log(summary_text + (f" 修复报告：{report_path}" if report_path else ""))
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
            self.append_log("一键修复失败：" + message)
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
        labels = {"ok": "正常", "missing": "缺失", "mismatch": "校验不符", "skipped": "跳过/不适用"}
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
        self.append_log(report["summary"])
        try:
            self.smart_banner.setText(backend.smart_summary(backend.find_all_installs(), report.get("root"), report))
        except Exception:
            pass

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



class CompatPage(QWidget):
    """DLSS5 + MFG 兼容补丁独立页（作者：华 / 凌柒穗）。"""
    def __init__(self, app):
        super().__init__()
        self.app = app
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)
        root.addWidget(PageTitle(
            "DLSS5 + MFG 兼容",
            "RTX 40 系专用：同时开启 DLSS 5 神经渲染与 MFG 多帧生成 3x/4x，不再崩溃。补丁作者：华 / 凌柒穗。",
        ))
        dir_card = Card()
        dir_lay = QVBoxLayout(dir_card)
        dir_lay.setContentsMargins(18, 16, 18, 16)
        dir_lay.setSpacing(8)
        self.root_row = PathRow("VODKA 目录")
        detected = backend.detect_existing_install()
        self.root_row.setText(str(detected or ""))
        self.root_row.edit.editingFinished.connect(self.refresh_compat_status)
        dir_lay.addWidget(self.root_row)
        hint = QLabel("选择要安装补丁的 VODKA 文件夹（与运行库检查页同一个目录）；LMB 不适用本补丁。操作前请完全关闭游戏和启动器。")
        hint.setObjectName("mutedSmall")
        hint.setWordWrap(True)
        dir_lay.addWidget(hint)
        root.addWidget(dir_card)
        # ---- DLSS5 + MFG 4x 兼容补丁（作者：华 / 凌柒穗）
        compat_card = Card()
        compat_lay = QVBoxLayout(compat_card)
        compat_lay.setContentsMargins(18, 14, 18, 14)
        compat_lay.setSpacing(6)
        compat_title = QLabel("DLSS5 + MFG 4x 兼容补丁 v20 · 补丁作者：华 / 凌柒穗")
        compat_title.setObjectName("sectionTitle")
        compat_lay.addWidget(compat_title)
        compat_desc = QLabel(
            "解决了 RTX 40 系不能同时使用 MFG 多帧生成和 DLSS 5 的崩溃问题，神经渲染强度可开到 100%。仍会有微微闪烁，但是可以接受；鬼影与影子黄边已消除。\n"
            "基于 VODKA v0.9.2 源码构建，安装即以 compat exe 替代原主程序（Vodka Continued 独有功能没有，游戏本体与运行库共用）；"
            "RTX 20/30 系不适用，RTX 50 系原生支持不需要。卸载一键切回原 exe。操作前请完全关闭游戏和启动器。"
        )
        compat_desc.setObjectName("muted")
        compat_desc.setWordWrap(True)
        compat_lay.addWidget(compat_desc)
        compat_row = QHBoxLayout()
        compat_row.setSpacing(10)
        self.compat_status = QLabel("")
        self.compat_status.setObjectName("mutedSmall")
        self.compat_status.setWordWrap(True)
        self.compat_install_button = QPushButton("一键安装兼容补丁")
        self.compat_install_button.clicked.connect(self.install_compat_patch)
        self.compat_uninstall_button = QPushButton("卸载（切回原 exe）")
        self.compat_uninstall_button.setProperty("secondary", True)
        self.compat_uninstall_button.clicked.connect(self.uninstall_compat_patch)
        compat_row.addWidget(self.compat_status, 1)
        compat_row.addWidget(self.compat_uninstall_button)
        compat_row.addWidget(self.compat_install_button)
        compat_lay.addLayout(compat_row)
        root.addWidget(compat_card)
        self.log_panel = PageLogPanel("兼容补丁日志 // LOG", "安装 / 卸载过程会显示在这里；报错时点「复制日志」发给作者排查。")
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)
        root.addStretch(1)
        self.refresh_compat_status()

    def append_log(self, text):
        self.log_panel.append_log(text)

    def refresh_compat_status(self):
        try:
            state = compat_patch.status(self.root_row.text().strip())
        except Exception as exc:
            self.compat_status.setText(f"状态检测失败：{exc}")
            return
        series = state["series"]
        if series == 40:
            gpu_text = f"显卡 {state['gpu']}（RTX 40 系，适用）"
        elif series in (20, 30):
            gpu_text = f"显卡 {state['gpu']}（RTX {series} 系，不适用）"
        elif series == 50:
            gpu_text = f"显卡 {state['gpu']}（RTX 50 系，原生支持，不需要）"
        else:
            gpu_text = f"显卡 {state['gpu'] or '未识别'}（补丁仅适用于 RTX 40 系）"
        installed_text = "当前已安装 compat 补丁" if state["installed"] else "当前未安装"
        package_text = "" if state["package_available"] else "；警告：内置补丁包缺失"
        if not state.get("applicable", True):
            self.compat_status.setText(state.get("not_applicable_reason") or "不适用：当前目录不是 VODKA。")
            self.compat_install_button.setEnabled(False)
            self.compat_uninstall_button.setEnabled(False)
            return
        self.compat_status.setText(f"{gpu_text}；{installed_text}{package_text}")
        self.compat_install_button.setEnabled(series not in (20, 30, 50) and not state["installed"])
        self.compat_uninstall_button.setEnabled(state["installed"] or state["exe_present"])

    def install_compat_patch(self):
        root = self.root_row.text().strip()
        if not root:
            QMessageBox.warning(self, "DLSS5 + MFG 4x 兼容补丁", "请先选择 VODKA 目录。")
            return
        answer = QMessageBox.question(
            self, "一键安装兼容补丁",
            "补丁作者：华 / 凌柒穗\n\n"
            f"将把 compat exe 与启动脚本写入：\n{root}\n"
            "并备份、修改启动器配置指向 compat exe，桌面创建启动快捷方式。\n"
            "基于 v0.9.2 替代原主程序，Continued 独有功能没有；仍会有微微闪烁，但是可以接受。\n"
            "请确认游戏和启动器已完全关闭。继续吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            result = compat_patch.install(root, log=self.append_log)
        except Exception as exc:
            QMessageBox.warning(self, "一键安装兼容补丁", str(exc))
            self.append_log(f"兼容补丁安装失败：{exc}")
            return
        self.refresh_compat_status()
        QMessageBox.information(
            self, "一键安装兼容补丁",
            "安装完成。以后用桌面「VODKA DLSS5+MFG兼容」快捷方式启动（必须经启动脚本，环境变量才生效），"
            "游戏里开启 DLSS 插帧 4x + 神经渲染即可，强度可开 100%。\n"
            f"原配置备份：{result['config_backup']}")

    def uninstall_compat_patch(self):
        root = self.root_row.text().strip()
        if not root:
            QMessageBox.warning(self, "DLSS5 + MFG 4x 兼容补丁", "请先选择 VODKA 目录。")
            return
        answer = QMessageBox.question(
            self, "卸载兼容补丁",
            "将把启动器配置切回原 exe，并删除 compat exe、启动脚本与桌面快捷方式。\n"
            "请确认游戏和启动器已完全关闭。继续吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            result = compat_patch.uninstall(root, log=self.append_log)
        except Exception as exc:
            QMessageBox.warning(self, "卸载兼容补丁", str(exc))
            self.append_log(f"兼容补丁卸载失败：{exc}")
            return
        self.refresh_compat_status()
        QMessageBox.information(self, "卸载兼容补丁", f"已切回原 exe：{result['restored_exe']}")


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
        lay.setContentsMargins(22, 20, 22, 20)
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
        right_lay.setContentsMargins(22, 20, 22, 20)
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
        self.log_panel = PageLogPanel("虚拟内存日志 // LOG", "分页文件读取、写入与回读确认会显示在这里；报错时点「复制日志」发给作者排查。")
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)
        QTimer.singleShot(200, self.refresh)

    def append_log(self, text):
        self.log_panel.append_log(text)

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
                self.append_log("已恢复 Windows 自动管理分页文件，重启计算机后生效")
            else:
                self.append_log(f"虚拟内存已写入并回读确认：{args[0]} 盘 初始 {args[1]} MB / 最大 {args[2]} MB，重启计算机后生效")
            QMessageBox.information(self, "设置完成", f"虚拟内存设置已写入并回读确认，重启计算机后生效。\n\n原设置备份：{backup}")

        def failed(message):
            self.apply_button.setEnabled(True)
            self.auto_button.setEnabled(True)
            self.append_log("虚拟内存设置失败：" + message)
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
            "每次运行本软件（目录版 EXE）会先检查桌面/程序文件夹是否已有“VODKA 一键部署助手”快捷方式：已有且指向当前程序就不新建、不重写，指向旧版的只更新这一个，完全没有才在桌面加一个，不会每次打开多一个；启动器快捷方式同理去重。一键部署页底部快捷条有「桌面快捷方式」按钮，点一下同时在桌面放置/刷新启动器（带分支+版本名）与部署助手两个快捷方式，旧快捷方式自动清理；找不到 VODKA 目录时只放部署助手那个并弹窗说明。页面最上方“软件更新报告”卡片显示本软件最近更新内容，点“生成并打开软件更新报告”会生成报告文件并打开，报告保存在 %LOCALAPPDATA%\\VodkaDeployer\\reports\\软件更新报告-v版本号.txt。\n\n"
            "1. 准备 VODKA 官方全量包\n"
            "软件启动后自动扫描所有本地磁盘（桌面、下载、文档及各盘文件夹），找到多个全量包时按版本号自动选用最新版；也可点“扫描全量包”重新扫描或手动选择文件夹。文件名或所在文件夹带版本号均可（如 vodka-win64-v0.9.2.zip、VODKA-v0.9.2\\vodka-win64.zip），不使用源码包、运行库包或单独 Setup 安装器。已检测到原 VODKA 目录时，安装目标默认直接使用原目录，保留 mods、配置等额外文件；没有检测到原目录时，安装目标默认放在最新全量包所在文件夹（本体文件夹），不再放到桌面。\n\n"
            "2. 内置离线运行库\n"
            "已内置按当前清单制作的离线运行库包，自动安装必选及全部可选组件，无需另行选择工具。安装器会在复制前后校验 SHA256，相同文件跳过，不同旧文件先备份；若与当前 VODKA 清单（含可选组件）仍有差异，再联网执行 get-runtimes.ps1 补齐。\n\n"
            "3. NVIDIA 自动化边界\n"
            "着色器缓存通过 NVIDIA 官方 NVAPI 直接设置并回读验证。驱动状态优先通过 NVIDIA App 官方本地接口查询；其公开接口不支持自动安装驱动，只有检测到新版驱动时才打开 NVIDIA App 驱动页（会先出现黑底只有 NVIDIA 图标的加载画面，属 NVIDIA App 自身启动画面，稍等进入即可；无更新时不会弹窗），安装后点击继续。不会把打开页面误报为更新完成。\n\n"
            "4. 打开启动器与检查\n"
            "四步流程的每一步右上角都有“单独执行”按钮：可以只解压全量包、只安装运行库、只做 NVIDIA 优化、或只打开启动器并检查，按需单独执行；也可以直接点“开始一键部署”一次跑完四步。一键部署时会先检查安装目标/本体文件夹里是否已有解压好的 VODKA 目录（vodka.exe + vodka-launcher.exe）：有且版本不早于最新全量包时直接跳过第 1 步解压，从第 2 步继续；若全量包版本更新则仍会解压新版。解压时如果压缩包内没有顶层文件夹，软件会自动建立专用文件夹（如 VODKA-v0.9.2-vodka-win64），启动器文件不会散落在目标目录里；目标是原 VODKA 目录时直接覆盖原目录。解压并安装运行库后，软件在桌面创建对应分支+版本的启动器快捷方式（如官方“VODKA 启动器 v0.7.1”、Vodka Continued“Vodka Continued 启动器 v1.1.3”、RDNA 同理），旧版本/旧分支的启动器快捷方式自动清理，启动器配置同步指向刚部署版本的主程序（写前备份原配置），并只打开对应启动器（不会自动启动游戏）；随后按包内官方清单检查必需文件及 SHA256，同时检查 VC++、WebView2、DirectX 和 PowerShell，报告缺失与校验不符项。\n\n"
            "5. VODKA 更新与虚拟内存\n"
            "VODKA 更新先备份被覆盖文件，不删除存档、配置或缓存。更新/回退完成后桌面自动放对应分支+版本的启动器快捷方式（如从 Vodka Continued 1.1.3 回退官方 0.7.1，桌面就是“VODKA 启动器 v0.7.1”），旧版本/旧分支快捷方式自动清理，启动器配置同步指向刚更新版本的主程序（写前备份原配置）。更新页拖入或选择已有的官方 / Vodka Continued 等分支全量包后点“备份并覆盖更新”；右上角“最新更新内容报告在这里”按钮可跳转到作者的抖音主页。虚拟内存页提供与右侧参考图对应的常用档位（8G 内存 8192 / 12288、16G 内存 16384 / 24576、32G 内存 32768 / 49152），点档位只会填入初始大小和最大值，仍需点击“应用设置”确认。修改需要管理员授权，原设置保存在本软件报告目录，重启后生效；“高级系统设置”会请求管理员授权后打开 Windows 的“系统属性 → 高级”窗口。\n\n"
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
        report_lay.setContentsMargins(22, 20, 22, 20)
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
        self.log_panel = PageLogPanel("说明日志 // LOG", "更新报告生成等操作会记录在这里；报错时点「复制日志」发给作者排查。")
        self.log = self.log_panel.log
        root.addWidget(self.log_panel)
        root.addStretch(1)

    def append_log(self, text):
        if hasattr(self, "log_panel"):
            self.log_panel.append_log(text)

    def refresh_report(self):
        self.report_text.setPlainText(i18n.tr(software_update_report_text()))

    def open_update_report(self):
        try:
            path = write_software_update_report()
        except Exception as exc:
            self.append_log(f"生成软件更新报告失败：{human_error(exc)}")
            QMessageBox.warning(self, "生成失败", f"无法生成软件更新报告：{human_error(exc)}")
            return
        self.report_path.setText(f"已保存：{path}")
        self.append_log(f"软件更新报告已生成：{path}")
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
        self.resize(1400, 900)
        self.setMinimumSize(1240, 780)
        self.workers = []
        self.current_busy = ""
        central = HudBackgroundWidget()
        self.central = central
        self.setCentralWidget(central)
        # ===== 新布局：左侧细导航栏 + 右列（顶部状态条 + 页面）=====
        root = QHBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 10)
        root.setSpacing(12)

        rail = Card()
        self.rail = rail
        rail.setObjectName("navBar")
        rail.setFixedWidth(188)
        self.sidebar = rail
        rail_col = QVBoxLayout(rail)
        self.rail_col = rail_col
        rail_col.setContentsMargins(12, 16, 12, 14)
        rail_col.setSpacing(8)
        logo = QLabel()
        self.brand_logo = logo
        logo.setPixmap(QPixmap(resource_path("icon.png")).scaled(40, 40, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        logo.setFixedSize(48, 48)
        logo.setAlignment(Qt.AlignCenter)
        logo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        rail_col.addWidget(logo, 0, Qt.AlignHCenter)
        name = QLabel("VODKA")
        self.brand_name = name
        name.setObjectName("brandName")
        sub = QLabel("一键部署助手")
        self.brand_sub = sub
        sub.setObjectName("brandSub")
        rail_col.addWidget(name)
        rail_col.addWidget(sub)
        nav_caption = QLabel("功能导航 // NAV")
        self.nav_caption = nav_caption
        nav_caption.setObjectName("navCaption")
        rail_col.addWidget(nav_caption)
        # HUD 状态簇（科技细轨）：SYS/GPU/NET LED + 电路分隔
        self.rail_hud = QWidget()
        rail_hud_col = QVBoxLayout(self.rail_hud)
        rail_hud_col.setContentsMargins(2, 2, 2, 2)
        rail_hud_col.setSpacing(5)
        self.rail_leds = {}
        for key, caption in (("sys", "SYS"), ("gpu", "GPU"), ("net", "OFFLINE")):
            row = QHBoxLayout(); row.setSpacing(6)
            led = StatusLed("ok" if key != "gpu" else "off")
            cap = QLabel(caption); cap.setObjectName("envCaption")
            cap.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            row.addWidget(led, 0, Qt.AlignVCenter); row.addWidget(cap, 0, Qt.AlignVCenter); row.addStretch(1)
            rail_hud_col.addLayout(row)
            self.rail_leds[key] = led
        rail_hud_col.addWidget(CircuitDivider())
        self.radar = RadarWidget()
        self.radar.state_provider = lambda: {k: led._state for k, led in self.rail_leds.items()}
        rail_hud_col.addWidget(self.radar, 0, Qt.AlignHCenter)
        rail_col.addWidget(self.rail_hud)
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []
        self.page_keys = ["deploy", "vault", "modifier", "mod", "pagefile", "runtime", "compat", "help"]
        self.page_index = {key: index for index, key in enumerate(self.page_keys)}
        for index, text in enumerate(("总览与部署", "VODKA 更新", "修改器部署", "Mod 部署", "虚拟内存", "运行库检查", "DLSS5+MFG 兼容", "使用说明")):
            if index in (2, 4, 7):
                sep = QFrame()
                sep.setObjectName("navSep")
                sep.setFixedHeight(1)
                rail_col.addWidget(sep)
            button = HudNavButton(text)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setMinimumHeight(44)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda checked, i=index: self.navigate(i))
            self.nav_group.addButton(button, index)
            self.nav_buttons.append(button)
            rail_col.addWidget(button)
        rail_col.addStretch(1)
        author = QLabel("作者 / 抖音：凌霜镜")
        self.author_label = author
        author.setObjectName("authorText")
        author.setWordWrap(True)
        author.setAlignment(Qt.AlignCenter)
        rail_col.addWidget(author)
        version = QLabel(f"v{APP_VERSION}")
        self.version_label = version
        version.setObjectName("versionText")
        version.setAlignment(Qt.AlignCenter)
        version.setMinimumHeight(20)
        rail_col.addWidget(version)
        root.addWidget(rail)

        right_col = QVBoxLayout()
        right_col.setSpacing(12)
        # 顶部状态条：状态 LED + 赞赏 + 工具 + 语言
        header = Card()
        self.header = header
        header.setObjectName("topBar")
        toolbar = QHBoxLayout(header)
        toolbar.setContentsMargins(16, 9, 16, 9)
        toolbar.setSpacing(10)
        strip_caption = QLabel("STATUS //")
        strip_caption.setObjectName("navCaption")
        strip_caption.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        toolbar.addWidget(strip_caption, 0, Qt.AlignVCenter)
        self.status_led = StatusLed("ok")
        toolbar.addWidget(self.status_led, 0, Qt.AlignVCenter)
        self.top_status = QLabel("已就绪")
        self.top_status.setObjectName("topStatus")
        self.top_status.setAlignment(Qt.AlignCenter)
        self.top_status.setFixedHeight(32)
        self.top_status.setMinimumWidth(84)
        toolbar.addWidget(self.top_status, 0, Qt.AlignVCenter)
        toolbar.addStretch(1)
        donate = QPushButton("赞赏作者")
        donate.setObjectName("donateButton")
        donate.clicked.connect(lambda: DonateDialog(self).exec())
        toolbar.addWidget(donate, 0, Qt.AlignVCenter)
        for text, handler in (("问题反馈", self.open_feature_request), ("检查软件更新", self.check_self_update)):
            button = QToolButton()
            button.setText(text)
            button.setObjectName("toolbarButton")
            button.setSizePolicy(QSizePolicy.Minimum, QSizePolicy.Fixed)
            button.clicked.connect(handler)
            toolbar.addWidget(button)
        theme_label = QLabel("主题")
        theme_label.setObjectName("mutedSmall")
        theme_label.setAlignment(Qt.AlignCenter)
        toolbar.addWidget(theme_label, 0, Qt.AlignVCenter)
        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_buttons = {}
        saved_theme = str(settings.value("theme", "tech") or "tech")
        if saved_theme not in ("classic", "tech"):
            saved_theme = "tech"
        self.current_theme = saved_theme
        for theme_key, theme_text in (("classic", "经典"), ("tech", "科技")):
            theme_button = QToolButton()
            theme_button.setText(theme_text)
            theme_button.setObjectName("themeButton")
            theme_button.setCheckable(True)
            theme_button.setChecked(theme_key == saved_theme)
            theme_button.setCursor(Qt.PointingHandCursor)
            theme_button.setToolTip("切换界面主题（经典紫蓝 / 科技石墨青），立即生效并自动保存")
            theme_button.clicked.connect(lambda checked, key=theme_key: self._on_theme_changed(key))
            self.theme_group.addButton(theme_button)
            self.theme_buttons[theme_key] = theme_button
            toolbar.addWidget(theme_button)
        language_label = QLabel("语言")
        language_label.setObjectName("mutedSmall")
        language_label.setAlignment(Qt.AlignCenter)
        toolbar.addWidget(language_label, 0, Qt.AlignVCenter)
        self.language_combo = QComboBox()
        self.language_combo.setMinimumWidth(118)
        self.language_combo.setProperty("_i18n_skip", True)
        self.language_combo.addItem("中文", "zh")
        self.language_combo.addItem("English", "en")
        language_index = self.language_combo.findData(i18n.get_language())
        if language_index >= 0:
            self.language_combo.setCurrentIndex(language_index)
        self.language_combo.currentIndexChanged.connect(self._on_language_changed)
        toolbar.addWidget(self.language_combo)
        right_col.addWidget(header)
        self.ticker = DataTicker()
        self.ticker.content_provider = lambda: (
            f"{datetime.now().strftime('%H:%M:%S')} // VODKA DEPLOYER v{APP_VERSION} // "
            f"WIN {self.width()}x{self.height()} // {self.top_status.text()} // OFFLINE READY")
        right_col.addWidget(self.ticker)

        content = QVBoxLayout()
        content.setContentsMargins(2, 2, 2, 0)
        content.setSpacing(10)
        self.stack = QStackedWidget()
        self.deploy_page = DeployPage(self)
        self.vault_page = VaultPage(self)
        self.modifier_page = ModifierPage(self)
        self.mod_page = ModPage(self)
        self.pagefile_page = PagefilePage(self)
        self.runtime_page = RuntimePage(self)
        self.compat_page = CompatPage(self)
        self.help_page = HelpPage()
        for page in (self.deploy_page, self.vault_page, self.modifier_page, self.mod_page, self.pagefile_page, self.runtime_page, self.compat_page, self.help_page):
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
        content.addWidget(self.stack, 1)

        self.bottom_bar = QWidget()
        bottom = QHBoxLayout(self.bottom_bar)
        bottom.setContentsMargins(2, 0, 2, 0)
        self.bottom_status = QLabel("所有功能均集成在此软件中")
        self.bottom_status.setObjectName("mutedSmall")
        self.bottom_status.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        bottom.addWidget(self.bottom_status, 0, Qt.AlignVCenter)
        bottom.addStretch(1)
        self.coord_label = QLabel("X:---- Y:----")
        self.coord_label.setObjectName("coordReadout")
        self.coord_label.setAlignment(Qt.AlignCenter)
        self.coord_label.setFixedSize(118, 24)  # 定宽：鼠标移动改字不触发布局重排
        bottom.addWidget(self.coord_label, 0, Qt.AlignVCenter)
        local_note = QLabel("本地运行 · 配置自动保存")
        local_note.setObjectName("mutedSmall")
        local_note.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        bottom.addWidget(local_note, 0, Qt.AlignVCenter)
        content.addWidget(self.bottom_bar)
        right_col.addLayout(content, 1)
        root.addLayout(right_col, 1)
        self._last_coord = (-99, -99)
        QApplication.instance().installEventFilter(self)
        self.navigate(0)
        self._apply_shell_layout(self.current_theme)
        self.deploy_page.set_layout_theme(self.current_theme)
        self.apply_language(i18n.get_language(), save=False)
        QTimer.singleShot(300, self.deploy_page.refresh_environment)
        geometry = settings.value("geometry")
        if geometry:
            self.restoreGeometry(geometry)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.MouseMove and _is_tech() and hasattr(self, "coord_label"):
            try:
                pos = self.mapFromGlobal(event.globalPosition().toPoint())
                if abs(pos.x() - self._last_coord[0]) >= 4 or abs(pos.y() - self._last_coord[1]) >= 4:
                    self._last_coord = (pos.x(), pos.y())
                    self.coord_label.setText(f"X:{pos.x():04d} Y:{pos.y():04d}")
            except Exception:
                pass
        return super().eventFilter(watched, event)

    def _on_language_changed(self, _index):
        self.apply_language(str(self.language_combo.currentData() or "zh"))

    def _on_theme_changed(self, theme):
        theme = apply_theme(QApplication.instance(), theme)
        self.current_theme = theme
        QSettings(ORG_NAME, APP_NAME).setValue("theme", theme)
        for key, button in self.theme_buttons.items():
            button.setChecked(key == theme)
        self._apply_shell_layout(theme)
        self.deploy_page.set_layout_theme(theme)
        self.apply_language(i18n.get_language(), save=False)
        for widget in self.findChildren(QWidget):
            if isinstance(widget, Card):
                widget.sync_shadow()
            widget.update()
        self.central.update()

    def _apply_shell_layout(self, theme):
        """Two distinct shells: classic wide sidebar+top header; tech slim rail+status strip."""
        classic = theme == "classic"
        for w in (self.rail, self.header, self.ticker, self.stack, self.bottom_bar):
            w.setParent(self.central)
        old = self.central.layout()
        if old is not None:
            _clear_layout(old)
            QWidget().setLayout(old)
        if classic:
            self.rail.setFixedWidth(232)
            self.rail_col.setContentsMargins(12, 16, 12, 14); self.rail_col.setSpacing(8)
            self.brand_logo.setFixedSize(48, 48)
            for _lbl in (self.brand_name, self.brand_sub, self.nav_caption):
                _lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.brand_name.show(); self.brand_sub.show(); self.nav_caption.show()
            self.author_label.show(); self.version_label.show()
            self.rail_hud.hide(); self.status_led.hide()
            for b, t in zip(self.nav_buttons, ("总览与部署", "VODKA 更新", "修改器部署", "Mod 部署", "虚拟内存", "运行库检查", "DLSS5+MFG 兼容", "使用说明")):
                b.setMinimumHeight(52); b.setText(t)
            self.ticker.hide(); self.coord_label.hide()
            root = QVBoxLayout(self.central)
            root.setContentsMargins(14, 12, 14, 10); root.setSpacing(12)
            root.addWidget(self.header); self.header.show()
            body = QHBoxLayout(); body.setSpacing(14)
            body.addWidget(self.rail); self.rail.show()
            right = QVBoxLayout(); right.setSpacing(10)
            right.addWidget(self.stack, 1); self.stack.show()
            right.addWidget(self.bottom_bar); self.bottom_bar.show()
            body.addLayout(right, 1)
            root.addLayout(body, 1)
        else:
            self.rail.setFixedWidth(124)
            self.rail_col.setContentsMargins(10, 12, 10, 12); self.rail_col.setSpacing(5)
            self.brand_logo.setFixedSize(40, 40)
            for _lbl in (self.brand_name, self.brand_sub, self.nav_caption):
                _lbl.setAlignment(Qt.AlignCenter)
            self.brand_name.show(); self.brand_sub.show(); self.nav_caption.show()
            self.author_label.show(); self.version_label.show()
            self.rail_hud.show(); self.status_led.show()
            for b, t in zip(self.nav_buttons, ("总览与部署", "VODKA 更新", "修改器部署", "Mod 部署", "虚拟内存", "运行库检查", "DLSS5+MFG 兼容", "使用说明")):
                b.setMinimumHeight(42); b.setText(t)
            root = QHBoxLayout(self.central)
            root.setContentsMargins(14, 12, 14, 10); root.setSpacing(12)
            root.addWidget(self.rail); self.rail.show()
            right = QVBoxLayout(); right.setSpacing(12)
            right.addWidget(self.header); self.header.show()
            right.addWidget(self.ticker); self.ticker.show(); self.coord_label.show()
            right.addWidget(self.stack, 1); self.stack.show()
            right.addWidget(self.bottom_bar); self.bottom_bar.show()
            root.addLayout(right, 1)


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
        i18n.apply_to_widget(self)
        if hasattr(self, "help_page"):
            self.help_page.refresh_report()
        if hasattr(self, "modifier_page"):
            self.modifier_page.refresh_source_label()
            i18n.apply_to_widget(self.modifier_page)

    def paintEvent(self, event):
        super().paintEvent(event)
        if _is_tech():
            draw_hud_frame(QPainter(self), QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), grid=True)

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
        if index == self.page_index.get("compat") and hasattr(self, "compat_page"):
            # 进入兼容页时同步运行库页目录并刷新 GPU/安装状态
            runtime_root = self.runtime_page.root_row.text().strip()
            if runtime_root and not self.compat_page.root_row.text().strip():
                self.compat_page.root_row.setText(runtime_root)
            self.compat_page.refresh_compat_status()

    def open_runtime_check(self, path=None):
        if path:
            self.runtime_page._auto_located = True
        self.runtime_page.set_root(path or self.deploy_page.root_path or self.deploy_page.target.text())
        self.navigate(self.page_index["runtime"])
        if path:
            self.runtime_page.start_check()

    def set_busy(self, text):
        self.current_busy = text
        if hasattr(self, "status_led"):
            self.status_led.set_state("busy")
            self.rail_leds["sys"].set_state("busy")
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
        self.status_led.set_state("ok")
        self.rail_leds["sys"].set_state("ok")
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
        self.status_led.set_state("error")
        self.rail_leds["sys"].set_state("error")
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


STYLE_TECH = """
* { font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 13px; font-weight: 500; color: #33465a; }
QMainWindow, QWidget { background: #e2e7ee; }
QLabel { background: transparent; }
QFrame#topBar { background: #eef1f5; border: 1px solid #ccd6e1; border-radius: 4px; }
QFrame#navBar { background: #e7ecf1; border: 1px solid #ccd6e1; border-radius: 4px; }
QFrame#navSep { background: #ccd6e1; border: 0; margin: 6px 4px; max-height: 1px; }
QFrame#utilityBar { background: #eef1f5; border: 1px solid #ccd6e1; border-left: 3px solid #0e7c96; border-radius: 4px; }
QLabel#brandName { color: #1e3042; font-family: "Segoe UI", sans-serif; font-size: 17px; font-weight: 800; letter-spacing: 2px; }
QLabel#brandSub { color: #0e7c96; font-size: 11px; font-weight: 700; letter-spacing: 1px; }
QLabel#authorText { color: #07566b; background: rgba(14,124,150,0.14); border: 1px solid #7fb3c4; border-left: 3px solid #0a7d64; border-radius: 3px; padding: 7px 6px; font-size: 12px; font-weight: 800; }
QLabel#navCaption { color: #8a9cae; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 10px; font-weight: 700; letter-spacing: 1px; padding: 2px 2px; }
QPushButton#navButton { background: transparent; color: #4d6378; border: 1px solid transparent; border-left: 3px solid transparent; border-radius: 3px; padding: 10px 12px; font-size: 13px; font-weight: 700; text-align: left; }
QPushButton#navButton:hover { background: rgba(14,124,150,0.07); color: #1e3042; }
QPushButton#navButton:pressed { background: rgba(14,124,150,0.12); }
QPushButton#navButton:checked { background: rgba(14,124,150,0.14); color: #0a637a; border-color: #b9d2de; border-left: 3px solid #0e7c96; }
QPushButton#navButton:focus { border-color: #0e7c96; }
QLabel#versionText { color: #0a7d64; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
QLabel#titleDot { color: #0e7c96; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 18px; font-weight: 800; }
QLabel#pageTitle { font-size: 26px; font-weight: 800; color: #1e3042; letter-spacing: 1px; }
QLabel#muted { color: #64788c; font-size: 12px; font-weight: 500; }
QLabel#mutedSmall { color: #64788c; font-size: 11px; font-weight: 500; }
QLabel#topStatus { color: #0a7d64; background: rgba(10,125,100,0.09); border: 1px solid #a8d2c2; border-radius: 3px; padding: 0px 14px; font-size: 12px; font-weight: 700; }
QLabel#diskInfo { color: #0a637a; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 11px; font-weight: 600; }
QLabel#diskInfo[low="true"] { color: #8f6200; }
QToolButton#toolbarButton { background: #e9eef3; border: 1px solid #b3c2d2; border-radius: 3px; padding: 8px 16px; color: #42586e; font-size: 12px; font-weight: 700; }
QToolButton#toolbarButton:hover { border-color: #0e7c96; color: #0a637a; background: #e2ebf0; }
QToolButton#toolbarButton:pressed { background: #d5e2ea; }
QToolButton#toolbarButton:focus { border-color: #0e7c96; }
QFrame[card="true"] { background: #eef1f5; border: 1px solid #ccd6e1; border-radius: 4px; }
QFrame#hero { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #d2e6ec, stop:0.55 #e2e9f0, stop:1 #d9e4ec); border: 1px solid #9fc6d2; border-radius: 4px; }
QLabel#heroTitle { color: #1e3042; font-size: 26px; font-weight: 800; letter-spacing: 1px; }
QLabel#heroSubtitle { color: #46657a; font-size: 12px; font-weight: 500; }
QLabel#heroChip { color: #0a637a; background: rgba(14,124,150,0.08); border: 1px solid #9fc6d2; border-radius: 3px; padding: 4px 12px; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QPushButton#heroButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0e7c96, stop:1 #0a7d64); color: #eef7f8; border: 1px solid #0a637a; border-radius: 3px; font-size: 15px; font-weight: 800; padding: 0px 24px; text-align: center; }
QPushButton#heroButton:hover { background: #0a7d8f; }
QPushButton#heroButton:pressed { background: #08586c; }
QPushButton#heroButton:focus { border-color: #0e7c96; }
QPushButton#heroButton:disabled { background: #d8e1ea; color: #8a9cae; border-color: #b3c2d2; }
QPushButton#heroTutorialButton { background: rgba(255,255,255,0.25); color: #3d5064; border: 1px solid #a8bccd; border-radius: 3px; font-size: 14px; font-weight: 700; padding: 13px 20px; }
QPushButton#heroTutorialButton:hover { border-color: #0e7c96; color: #0a637a; }
QPushButton#heroTutorialButton:pressed { background: #d5e2ea; }
QPushButton[stepRun="true"] { background: transparent; color: #0a637a; border: 1px solid #b3c2d2; border-radius: 3px; padding: 4px 12px; font-size: 11px; font-weight: 700; min-height: 0; }
QPushButton[stepRun="true"]:hover { border-color: #0e7c96; color: #0a637a; background: rgba(14,124,150,0.08); }
QPushButton[stepRun="true"]:pressed { background: rgba(14,124,150,0.15); }
QPushButton[stepRun="true"]:disabled { color: #8a9cae; border-color: #ccd6e1; background: transparent; }
QPushButton[utility="true"] { background: #e9eef3; color: #42586e; border: 1px solid #b3c2d2; border-radius: 3px; padding: 8px 14px; font-size: 12px; font-weight: 700; }
QPushButton[utility="true"]:hover { border-color: #0e7c96; color: #0a637a; background: #e2ebf0; }
QPushButton[utility="true"]:pressed { background: #d5e2ea; }
QPushButton#douyinButton { background: rgba(201,42,75,0.08); color: #c92a4b; border: 1px solid #e5aebc; border-radius: 3px; padding: 10px 18px; font-weight: 700; }
QPushButton#douyinButton:hover { border-color: #c92a4b; background: rgba(201,42,75,0.13); }
QLabel#stepNumber { color: #0a637a; background: rgba(14,124,150,0.08); border: 1px solid #9fc6d2; border-radius: 3px; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 16px; font-weight: 800; }
QLabel#stepTitle { font-size: 15px; font-weight: 800; color: #1e3042; }
QLabel#stepDots { color: #0e7c96; font-size: 9px; letter-spacing: 3px; }
QLabel#stepWaiting, QLabel#stepRunning, QLabel#stepOk, QLabel#stepWarning, QLabel#stepError { border: 1px solid #b3c2d2; border-radius: 3px; padding: 4px 12px; font-size: 11px; font-weight: 700; }
QLabel#stepWaiting { background: #e9eef3; color: #64788c; }
QLabel#stepRunning { background: rgba(217,164,32,0.13); color: #8f6200; border-color: #ddc07a; }
QLabel#stepOk { background: rgba(10,125,100,0.09); color: #0a7d64; border-color: #a8d2c2; }
QLabel#stepWarning { background: rgba(217,164,32,0.13); color: #8f6200; border-color: #ddc07a; }
QLabel#stepError { background: rgba(201,42,75,0.08); color: #c92a4b; border-color: #e5aebc; }
QLabel#sectionTitle { font-size: 15px; font-weight: 800; color: #1e3042; letter-spacing: 1px; }
QLabel#fieldLabel, QLabel#fieldCaption { color: #42586e; font-size: 13px; font-weight: 700; }
QLabel#envCaption { color: #0a637a; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
QLabel#envText { color: #33465a; font-size: 12px; font-weight: 600; }
QLineEdit, QComboBox, QSpinBox { background: #f0f3f7; border: 1px solid #b3c2d2; border-radius: 3px; padding: 10px 14px; min-height: 20px; selection-background-color: #9fc6d2; selection-color: #1e3042; color: #1e3042; placeholder-text-color: #8a9cae; }
QLineEdit:hover, QComboBox:hover, QSpinBox:hover { border-color: #9fc6d2; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 2px solid #0e7c96; background: #eef4f6; padding: 9px 13px; }
QLineEdit:read-only { background: #e7ecf1; color: #64788c; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled { background: #d8e1ea; color: #8a9cae; border-color: #ccd6e1; }
QComboBox { padding-right: 36px; font-weight: 600; }
QComboBox:focus { padding-right: 35px; }
QComboBox::drop-down { border: 0; width: 32px; }
QComboBox::down-arrow { image: url("__CHEVRON__"); width: 14px; height: 9px; }
QComboBox QAbstractItemView { background: #eef1f5; border: 1px solid #b3c2d2; border-radius: 3px; padding: 6px; selection-background-color: rgba(14,124,150,0.15); selection-color: #0a637a; outline: 0; }
QSpinBox { padding-right: 32px; font-size: 15px; font-weight: 700; }
QSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 28px; border: 0; background: transparent; }
QSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 28px; border: 0; background: transparent; }
QSpinBox::up-arrow { image: url("__CHEVRON_UP__"); width: 12px; height: 8px; }
QSpinBox::down-arrow { image: url("__CHEVRON__"); width: 12px; height: 8px; }
QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0e7c96, stop:1 #0a7d64); color: #eef7f8; border: 1px solid #0a637a; border-radius: 3px; padding: 11px 22px; font-weight: 700; }
QPushButton:hover { background: #0a7d8f; }
QPushButton:pressed { background: #08586c; }
QPushButton:focus { border-color: #0a637a; }
QPushButton:disabled { background: #d8e1ea; color: #8a9cae; border-color: #b3c2d2; }
QPushButton[secondary="true"] { background: #e9eef3; color: #42586e; border: 1px solid #b3c2d2; }
QPushButton[secondary="true"]:hover { border-color: #0e7c96; color: #0a637a; background: #e2ebf0; }
QPushButton[secondary="true"]:pressed { background: #d5e2ea; }
QPushButton[textButton="true"] { background: transparent; border: 0; color: #0a637a; padding: 6px 4px; text-align: left; font-weight: 700; }
QPushButton[textButton="true"]:hover { color: #0e7c96; text-decoration: underline; }
QPushButton[textButton="true"]:pressed { color: #0a637a; }
QPushButton[presetButton="true"] { background: #e9eef3; color: #64788c; border: 1px solid #b3c2d2; border-radius: 3px; padding: 10px 14px; font-weight: 700; }
QPushButton[presetButton="true"]:hover { border-color: #0e7c96; color: #1e3042; }
QPushButton[presetButton="true"]:checked { background: rgba(14,124,150,0.15); color: #0a637a; border-color: #0e7c96; }
QPushButton[modifierChoice="true"] { background: #e9eef3; color: #33465a; border: 1px solid #b3c2d2; border-radius: 3px; padding: 11px 18px; text-align: left; font-weight: 700; }
QPushButton[modifierChoice="true"]:hover { border-color: #0e7c96; background: #e2ebf0; }
QPushButton[modifierChoice="true"]:checked { background: rgba(14,124,150,0.15); color: #0a637a; border-color: #0e7c96; }
QLabel#tagPill { background: #e9eef3; color: #64788c; border: 1px solid #b3c2d2; border-radius: 3px; padding: 5px 12px; font-size: 11px; font-weight: 700; }
QLabel#tagPillAccent { background: rgba(10,125,100,0.09); color: #0a7d64; border: 1px solid #a8d2c2; border-radius: 3px; padding: 5px 12px; font-size: 11px; font-weight: 700; }
QPushButton#donateButton { background: rgba(217,164,32,0.14); color: #8f6200; border: 1px solid #ddc07a; border-radius: 3px; padding: 10px 22px; font-size: 13px; font-weight: 800; }
QPushButton#donateButton:hover { background: #d9a420; border-color: #d9a420; }
QPushButton#donateButton:pressed { background: #b8891a; }
QProgressBar { background: #d3dce6; border: 0; border-radius: 3px; height: 8px; text-align: center; color: transparent; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0e7c96, stop:1 #0a7d64); border-radius: 3px; }
QPlainTextEdit, QTextEdit { background: #dbe3ec; border-left: 3px solid #0e7c96; color: #24586b; border: 1px solid #c3cfdc; border-radius: 3px; padding: 12px 14px; font-family: "Consolas", "Microsoft YaHei UI", "Noto Sans SC", monospace; font-size: 11px; selection-background-color: #9fc6d2; selection-color: #1e3042; placeholder-text-color: #7d93a8; }
QPlainTextEdit:focus, QTextEdit:focus { border: 2px solid #0e7c96; padding: 11px 13px; }
QFrame#dropZone { background: #e6edf2; border: 1px dashed #9fc6d2; border-radius: 4px; }
QFrame#dropZone[dragActive="true"] { background: rgba(14,124,150,0.08); border: 2px dashed #0e7c96; }
QLabel#dropTitle { font-size: 20px; font-weight: 800; color: #1e3042; letter-spacing: 1px; }
QLabel#filePill { background: rgba(14,124,150,0.08); color: #0a637a; border: 1px solid #9fc6d2; border-radius: 3px; padding: 6px 14px; font-size: 11px; font-weight: 600; }
QLabel#summaryBanner { background: rgba(217,164,32,0.13); color: #8f6200; border: 1px solid #ddc07a; border-radius: 3px; padding: 12px 16px; font-weight: 700; }
QLabel#summaryBanner[ok="true"] { background: rgba(10,125,100,0.09); color: #0a7d64; border-color: #a8d2c2; }
QTableWidget, QListWidget, QTreeWidget { background: #eef1f5; border: 1px solid #ccd6e1; border-radius: 4px; alternate-background-color: #e7ecf1; padding: 6px; outline: 0; }
QTreeWidget::item, QListWidget::item { padding: 8px; border-bottom: 1px solid #dbe3ec; border-radius: 6px; }
QTreeWidget::item:hover, QListWidget::item:hover { background: rgba(14,124,150,0.08); }
QTreeWidget::item:selected, QListWidget::item:selected { background: rgba(14,124,150,0.15); color: #0a637a; }
QHeaderView::section { background: #e7ecf1; color: #0a637a; border: 0; border-bottom: 1px solid #ccd6e1; padding: 10px; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
QFrame#separator { background: #ccd6e1; border: 0; max-height: 1px; }
QPushButton#imageButton { background: #e9eef3; border: 1px solid #b3c2d2; border-radius: 4px; padding: 6px; }
QPushButton#imageButton:hover { border-color: #0e7c96; }
QLabel#donateTitle { font-size: 26px; font-weight: 800; color: #1e3042; letter-spacing: 1px; }
QLabel#helpText { font-size: 13px; color: #64788c; line-height: 1.7; }
QScrollArea { background: transparent; border: 0; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: #b3c2d2; border-radius: 3px; min-height: 48px; }
QScrollBar::handle:vertical:hover { background: #0e7c96; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px 4px; }
QScrollBar::handle:horizontal { background: #b3c2d2; border-radius: 3px; min-width: 48px; }
QScrollBar::handle:horizontal:hover { background: #0e7c96; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QCheckBox, QRadioButton { color: #42586e; spacing: 10px; background: transparent; font-weight: 600; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid #b3c2d2; background: #f0f3f7; }
QCheckBox::indicator:hover { border-color: #0e7c96; }
QCheckBox::indicator:checked { background: #0e7c96; border-color: #0e7c96; }
QRadioButton::indicator { width: 18px; height: 18px; border-radius: 9px; border: 1px solid #b3c2d2; background: #f0f3f7; }
QRadioButton::indicator:hover { border-color: #0e7c96; }
QRadioButton::indicator:checked { background: #0e7c96; border: 5px solid rgba(14,124,150,0.15); }
QDialog, QMessageBox { background: #e2e7ee; }
QTabWidget::pane { border: 1px solid #ccd6e1; border-radius: 4px; background: #eef1f5; top: -1px; }
QTabBar::tab { background: #e9eef3; color: #64788c; border: 1px solid #b3c2d2; border-radius: 3px; padding: 9px 18px; margin-right: 8px; font-weight: 700; }
QTabBar::tab:hover { color: #0a637a; border-color: #0e7c96; }
QTabBar::tab:selected { background: rgba(14,124,150,0.15); color: #0a637a; border-color: #0e7c96; }
QToolTip { background: #1e3042; color: #eef1f5; border: 0; border-radius: 8px; padding: 8px 12px; font-size: 12px; font-weight: 600; }
QToolButton#themeButton { background: #e9eef3; border: 1px solid #b3c2d2; border-radius: 3px; padding: 8px 14px; color: #64788c; font-size: 12px; font-weight: 700; }
QToolButton#themeButton:hover { border-color: #0e7c96; color: #0a637a; }
QToolButton#themeButton:pressed { background: #d5e2ea; }
QToolButton#themeButton:checked { background: #0e7c96; color: #eef7f8; border-color: #0e7c96; }
QFrame#telemetryPanel { background: rgba(14,124,150,0.05); border: 1px solid #b9d2de; border-radius: 4px; }
QLabel#teleValue { color: #0a637a; font-family: "Consolas", "Microsoft YaHei UI", monospace; font-size: 12px; font-weight: 800; min-width: 44px; }
QPushButton#navButton { padding: 0px 8px 0px 28px; }
QLabel#stepNumber { border-radius: 3px; }
QLabel#coordReadout { color: #0a637a; font-family: "Consolas", "Microsoft YaHei UI", monospace; font-size: 11px; font-weight: 700; letter-spacing: 1px; padding: 0px 10px; border: 1px solid #b9d2de; border-radius: 3px; background: rgba(14,124,150,0.06); }
"""

STYLE_CLASSIC = """
* { font-family: "Microsoft YaHei UI", "Segoe UI", sans-serif; font-size: 13px; font-weight: 500; color: #2b3852; }
QMainWindow, QWidget { background: #e9edf5; }
QLabel { background: transparent; }
QFrame#topBar { background: #ffffff; border: 1px solid #dde4f0; border-radius: 18px; }
QFrame#navBar { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #16223c, stop:1 #0d1526); border: 1px solid #dde4f0; border-radius: 18px; }
QFrame#navSep { background: #dde4f0; border: 0; margin: 6px 4px; max-height: 1px; }
QFrame#utilityBar { background: #ffffff; border: 1px solid #dde4f0; border-left: 3px solid #6c5ce7; border-radius: 18px; }
QLabel#brandName { color: #ffffff; font-family: "Segoe UI", sans-serif; font-size: 22px; font-weight: 800; letter-spacing: 4px; }
QLabel#brandSub { color: #b9adf5; font-size: 11px; font-weight: 600; letter-spacing: 3px; }
QLabel#authorText { color: #ffffff; background: rgba(255,255,255,0.09); border: 1px solid rgba(255,255,255,0.20); border-radius: 12px; padding: 8px 10px; font-size: 12px; font-weight: 700; }
QLabel#navCaption { color: #93a3bd; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 10px; font-weight: 700; letter-spacing: 2px; padding: 6px 4px 2px 4px; }
QPushButton#navButton { background: transparent; color: #c3cfe2; border: 1px solid transparent; border-left: 3px solid transparent; border-radius: 12px; padding: 10px 12px; font-size: 13px; font-weight: 700; text-align: left; }
QPushButton#navButton:hover { background: rgba(255,255,255,0.08); color: #ffffff; }
QPushButton#navButton:pressed { background: rgba(255,255,255,0.13); }
QPushButton#navButton:checked { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7a68f0, stop:1 #5a48d6); color: #ffffff; border-color: transparent; border-left: 3px solid #ffffff; }
QPushButton#navButton:focus { border-color: #6c5ce7; }
QLabel#versionText { color: #b9adf5; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
QLabel#titleDot { color: #6c5ce7; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 18px; font-weight: 800; }
QLabel#pageTitle { font-size: 26px; font-weight: 800; color: #1b2942; letter-spacing: 1px; }
QLabel#muted { color: #6b778c; font-size: 12px; font-weight: 500; }
QLabel#mutedSmall { color: #6b778c; font-size: 11px; font-weight: 500; }
QLabel#topStatus { color: #0a8a66; background: rgba(12,166,120,0.09); border: 1px solid #a8dcc8; border-radius: 999px; padding: 6px 14px; font-size: 12px; font-weight: 700; }
QLabel#diskInfo { color: #5945cf; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 11px; font-weight: 600; }
QLabel#diskInfo[low="true"] { color: #9a6a00; }
QToolButton#toolbarButton { background: #eef1f8; border: 1px solid #c9d4e8; border-radius: 12px; padding: 8px 16px; color: #42506a; font-size: 12px; font-weight: 700; }
QToolButton#toolbarButton:hover { border-color: #6c5ce7; color: #5945cf; background: #e9e4fb; }
QToolButton#toolbarButton:pressed { background: #ddd3f8; }
QToolButton#toolbarButton:focus { border-color: #6c5ce7; }
QFrame[card="true"] { background: #ffffff; border: 1px solid #dde4f0; border-radius: 18px; }
QFrame#hero { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #7a68f0, stop:0.55 #5f4bd8, stop:1 #4636b8); border: 1px solid #5f4bd8; border-radius: 18px; }
QLabel#heroTitle { color: #ffffff; font-size: 26px; font-weight: 800; letter-spacing: 1px; }
QLabel#heroSubtitle { color: #ded9ff; font-size: 12px; font-weight: 500; }
QLabel#heroChip { color: #ffffff; background: rgba(255,255,255,0.15); border: 1px solid rgba(255,255,255,0.38); border-radius: 999px; padding: 4px 12px; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QPushButton#heroButton { background: #ffffff; color: #5945cf; border: 1px solid #ffffff; border-radius: 12px; font-size: 15px; font-weight: 800; padding: 13px 24px; }
QPushButton#heroButton:hover { background: #f1eeff; }
QPushButton#heroButton:pressed { background: #e2dbfb; }
QPushButton#heroButton:focus { border-color: #6c5ce7; }
QPushButton#heroButton:disabled { background: #e3e8f2; color: #93a3bd; border-color: #c9d4e8; }
QPushButton#heroTutorialButton { background: transparent; color: #ffffff; border: 1px solid rgba(255,255,255,0.55); border-radius: 12px; font-size: 14px; font-weight: 700; padding: 13px 20px; }
QPushButton#heroTutorialButton:hover { border-color: #ffffff; color: #ffffff; }
QPushButton#heroTutorialButton:pressed { background: #ddd3f8; }
QPushButton[stepRun="true"] { background: transparent; color: #5945cf; border: 1px solid #c9d4e8; border-radius: 999px; padding: 4px 12px; font-size: 11px; font-weight: 700; min-height: 0; }
QPushButton[stepRun="true"]:hover { border-color: #6c5ce7; color: #5945cf; background: rgba(108,92,231,0.07); }
QPushButton[stepRun="true"]:pressed { background: rgba(108,92,231,0.14); }
QPushButton[stepRun="true"]:disabled { color: #93a3bd; border-color: #dde4f0; background: transparent; }
QPushButton[utility="true"] { background: #eef1f8; color: #42506a; border: 1px solid #c9d4e8; border-radius: 12px; padding: 8px 14px; font-size: 12px; font-weight: 700; }
QPushButton[utility="true"]:hover { border-color: #6c5ce7; color: #5945cf; background: #e9e4fb; }
QPushButton[utility="true"]:pressed { background: #ddd3f8; }
QPushButton#douyinButton { background: rgba(230,73,128,0.09); color: #c92a4b; border: 1px solid #f0b9cd; border-radius: 12px; padding: 10px 18px; font-weight: 700; }
QPushButton#douyinButton:hover { border-color: #c92a4b; background: rgba(230,73,128,0.15); }
QLabel#stepNumber { color: #5945cf; background: rgba(108,92,231,0.07); border: 1px solid #c4baf5; border-radius: 12px; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 16px; font-weight: 800; }
QLabel#stepTitle { font-size: 15px; font-weight: 800; color: #1b2942; }
QLabel#stepDots { color: #6c5ce7; font-size: 9px; letter-spacing: 4px; }
QLabel#stepWaiting, QLabel#stepRunning, QLabel#stepOk, QLabel#stepWarning, QLabel#stepError { border: 1px solid #c9d4e8; border-radius: 999px; padding: 4px 12px; font-size: 11px; font-weight: 700; }
QLabel#stepWaiting { background: #eef1f8; color: #6b778c; }
QLabel#stepRunning { background: rgba(217,164,32,0.13); color: #9a6a00; border-color: #e3cd8f; }
QLabel#stepOk { background: rgba(12,166,120,0.09); color: #0a8a66; border-color: #a8dcc8; }
QLabel#stepWarning { background: rgba(217,164,32,0.13); color: #9a6a00; border-color: #e3cd8f; }
QLabel#stepError { background: rgba(230,73,128,0.09); color: #c92a4b; border-color: #f0b9cd; }
QLabel#sectionTitle { font-size: 15px; font-weight: 800; color: #1b2942; letter-spacing: 1px; }
QLabel#fieldLabel, QLabel#fieldCaption { color: #42506a; font-size: 13px; font-weight: 700; }
QLabel#envCaption { color: #5945cf; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 10px; font-weight: 700; letter-spacing: 2px; }
QLabel#envText { color: #2b3852; font-size: 12px; font-weight: 600; }
QLineEdit, QComboBox, QSpinBox { background: #ffffff; border: 1px solid #c9d4e8; border-radius: 12px; padding: 10px 14px; min-height: 20px; selection-background-color: #c4baf5; selection-color: #1b2942; color: #1b2942; placeholder-text-color: #93a3bd; }
QLineEdit:hover, QComboBox:hover, QSpinBox:hover { border-color: #c4baf5; }
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 2px solid #6c5ce7; background: #f7f5ff; padding: 9px 13px; }
QLineEdit:read-only { background: #f2f5fb; color: #6b778c; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled { background: #e3e8f2; color: #93a3bd; border-color: #dde4f0; }
QComboBox { padding-right: 36px; font-weight: 600; }
QComboBox:focus { padding-right: 35px; }
QComboBox::drop-down { border: 0; width: 32px; }
QComboBox::down-arrow { image: url("__CHEVRON__"); width: 14px; height: 9px; }
QComboBox QAbstractItemView { background: #ffffff; border: 1px solid #c9d4e8; border-radius: 12px; padding: 6px; selection-background-color: rgba(108,92,231,0.14); selection-color: #5945cf; outline: 0; }
QSpinBox { padding-right: 32px; font-size: 15px; font-weight: 700; }
QSpinBox::up-button { subcontrol-origin: border; subcontrol-position: top right; width: 28px; border: 0; background: transparent; }
QSpinBox::down-button { subcontrol-origin: border; subcontrol-position: bottom right; width: 28px; border: 0; background: transparent; }
QSpinBox::up-arrow { image: url("__CHEVRON_UP__"); width: 12px; height: 8px; }
QSpinBox::down-arrow { image: url("__CHEVRON__"); width: 12px; height: 8px; }
QPushButton { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7a68f0, stop:1 #5a48d6); color: #ffffff; border: 1px solid #5a48d6; border-radius: 12px; padding: 11px 22px; font-weight: 700; }
QPushButton:hover { background: #6c5ce7; }
QPushButton:pressed { background: #4c3cc0; }
QPushButton:focus { border-color: #5945cf; }
QPushButton:disabled { background: #e3e8f2; color: #93a3bd; border-color: #c9d4e8; }
QPushButton[secondary="true"] { background: #eef1f8; color: #42506a; border: 1px solid #c9d4e8; }
QPushButton[secondary="true"]:hover { border-color: #6c5ce7; color: #5945cf; background: #e9e4fb; }
QPushButton[secondary="true"]:pressed { background: #ddd3f8; }
QPushButton[textButton="true"] { background: transparent; border: 0; color: #5945cf; padding: 6px 4px; text-align: left; font-weight: 700; }
QPushButton[textButton="true"]:hover { color: #6c5ce7; text-decoration: underline; }
QPushButton[textButton="true"]:pressed { color: #5945cf; }
QPushButton[presetButton="true"] { background: #eef1f8; color: #6b778c; border: 1px solid #c9d4e8; border-radius: 12px; padding: 10px 14px; font-weight: 700; }
QPushButton[presetButton="true"]:hover { border-color: #6c5ce7; color: #1b2942; }
QPushButton[presetButton="true"]:checked { background: rgba(108,92,231,0.14); color: #5945cf; border-color: #6c5ce7; }
QPushButton[modifierChoice="true"] { background: #eef1f8; color: #2b3852; border: 1px solid #c9d4e8; border-radius: 12px; padding: 11px 18px; text-align: left; font-weight: 700; }
QPushButton[modifierChoice="true"]:hover { border-color: #6c5ce7; background: #e9e4fb; }
QPushButton[modifierChoice="true"]:checked { background: rgba(108,92,231,0.14); color: #5945cf; border-color: #6c5ce7; }
QLabel#tagPill { background: #eef1f8; color: #6b778c; border: 1px solid #c9d4e8; border-radius: 999px; padding: 5px 12px; font-size: 11px; font-weight: 700; }
QLabel#tagPillAccent { background: rgba(12,166,120,0.09); color: #0a8a66; border: 1px solid #a8dcc8; border-radius: 999px; padding: 5px 12px; font-size: 11px; font-weight: 700; }
QPushButton#donateButton { background: #e64980; color: #ffffff; border: 1px solid #e64980; border-radius: 12px; padding: 10px 22px; font-size: 13px; font-weight: 800; }
QPushButton#donateButton:hover { background: #d6336c; border-color: #d6336c; }
QPushButton#donateButton:pressed { background: #b81f57; }
QProgressBar { background: #e1e7f2; border: 0; border-radius: 999px; height: 8px; text-align: center; color: transparent; }
QProgressBar::chunk { background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #8a72ee, stop:1 #5a48d6); border-radius: 999px; }
QPlainTextEdit, QTextEdit { background: #121e33; color: #c9d6ee; border: 1px solid #263453; border-radius: 12px; padding: 12px 14px; font-family: "Microsoft YaHei UI", "Noto Sans SC", sans-serif; font-size: 11px; selection-background-color: #c4baf5; selection-color: #1b2942; placeholder-text-color: #7186a5; }
QPlainTextEdit:focus, QTextEdit:focus { border: 2px solid #6c5ce7; padding: 11px 13px; }
QFrame#dropZone { background: #f4f1ff; border: 1px dashed #c4baf5; border-radius: 18px; }
QFrame#dropZone[dragActive="true"] { background: rgba(108,92,231,0.07); border: 2px dashed #6c5ce7; }
QLabel#dropTitle { font-size: 20px; font-weight: 800; color: #1b2942; letter-spacing: 1px; }
QLabel#filePill { background: rgba(108,92,231,0.07); color: #5945cf; border: 1px solid #c4baf5; border-radius: 999px; padding: 6px 14px; font-size: 11px; font-weight: 600; }
QLabel#summaryBanner { background: rgba(217,164,32,0.13); color: #9a6a00; border: 1px solid #e3cd8f; border-radius: 12px; padding: 12px 16px; font-weight: 700; }
QLabel#summaryBanner[ok="true"] { background: rgba(12,166,120,0.09); color: #0a8a66; border-color: #a8dcc8; }
QTableWidget, QListWidget, QTreeWidget { background: #ffffff; border: 1px solid #dde4f0; border-radius: 18px; alternate-background-color: #f2f5fb; padding: 6px; outline: 0; }
QTreeWidget::item, QListWidget::item { padding: 8px; border-bottom: 1px solid #e8edf6; border-radius: 6px; }
QTreeWidget::item:hover, QListWidget::item:hover { background: rgba(108,92,231,0.07); }
QTreeWidget::item:selected, QListWidget::item:selected { background: rgba(108,92,231,0.14); color: #5945cf; }
QHeaderView::section { background: #f2f5fb; color: #5945cf; border: 0; border-bottom: 1px solid #dde4f0; padding: 10px; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
QFrame#separator { background: #dde4f0; border: 0; max-height: 1px; }
QPushButton#imageButton { background: #eef1f8; border: 1px solid #c9d4e8; border-radius: 18px; padding: 6px; }
QPushButton#imageButton:hover { border-color: #6c5ce7; }
QLabel#donateTitle { font-size: 26px; font-weight: 800; color: #1b2942; letter-spacing: 1px; }
QLabel#helpText { font-size: 13px; color: #6b778c; line-height: 1.7; }
QScrollArea { background: transparent; border: 0; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: #c9d4e8; border-radius: 999px; min-height: 48px; }
QScrollBar::handle:vertical:hover { background: #6c5ce7; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px 4px; }
QScrollBar::handle:horizontal { background: #c9d4e8; border-radius: 999px; min-width: 48px; }
QScrollBar::handle:horizontal:hover { background: #6c5ce7; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QCheckBox, QRadioButton { color: #42506a; spacing: 10px; background: transparent; font-weight: 600; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid #c9d4e8; background: #ffffff; }
QCheckBox::indicator:hover { border-color: #6c5ce7; }
QCheckBox::indicator:checked { background: #6c5ce7; border-color: #6c5ce7; }
QRadioButton::indicator { width: 18px; height: 18px; border-radius: 9px; border: 1px solid #c9d4e8; background: #ffffff; }
QRadioButton::indicator:hover { border-color: #6c5ce7; }
QRadioButton::indicator:checked { background: #6c5ce7; border: 5px solid rgba(108,92,231,0.14); }
QDialog, QMessageBox { background: #e9edf5; }
QTabWidget::pane { border: 1px solid #dde4f0; border-radius: 18px; background: #ffffff; top: -1px; }
QTabBar::tab { background: #eef1f8; color: #6b778c; border: 1px solid #c9d4e8; border-radius: 12px; padding: 9px 18px; margin-right: 8px; font-weight: 700; }
QTabBar::tab:hover { color: #5945cf; border-color: #6c5ce7; }
QTabBar::tab:selected { background: rgba(108,92,231,0.14); color: #5945cf; border-color: #6c5ce7; }
QToolTip { background: #1b2942; color: #ffffff; border: 0; border-radius: 8px; padding: 8px 12px; font-size: 12px; font-weight: 600; }
QToolButton#themeButton { background: #eef1f8; border: 1px solid #c9d4e8; border-radius: 12px; padding: 8px 14px; color: #6b778c; font-size: 12px; font-weight: 700; }
QToolButton#themeButton:hover { border-color: #6c5ce7; color: #5945cf; }
QToolButton#themeButton:pressed { background: #ddd3f8; }
QToolButton#themeButton:checked { background: #6c5ce7; color: #ffffff; border-color: #6c5ce7; }

"""

THEMES = {"tech": STYLE_TECH, "classic": STYLE_CLASSIC}
STYLE = STYLE_TECH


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



def apply_theme(app, theme):
    """实时切换主题样式表（经典/科技），无需重启；返回实际生效的主题名。"""
    theme = theme if theme in THEMES else "tech"
    global CURRENT_THEME
    CURRENT_THEME = theme
    font_family = load_app_font()
    stylesheet = THEMES[theme].replace("Microsoft YaHei UI", font_family).replace(
        "__CHEVRON_UP__", resource_path("chevron-up.png").replace("\\", "/")
    ).replace(
        "__CHEVRON__", resource_path("chevron-down.png").replace("\\", "/")
    )
    app.setStyleSheet(stylesheet)
    return theme


def build_app(argv):
    i18n.install_qt_patches()
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(ORG_NAME)
    app.setStyle("Fusion")
    font_family = load_app_font()
    saved_theme = str(QSettings(ORG_NAME, APP_NAME).value("theme", "tech") or "tech")
    global CURRENT_THEME
    CURRENT_THEME = saved_theme if saved_theme in THEMES else "tech"
    stylesheet = THEMES.get(saved_theme, STYLE_TECH).replace("Microsoft YaHei UI", font_family).replace(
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
        # 运行目录版 EXE 时自动生成/刷新本软件快捷方式，并修复桌面已有的启动器快捷方式空白图标/失效目标（重建为当前分支+版本名）；失败不影响主流程，只写日志。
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
