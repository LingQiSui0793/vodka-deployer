"""界面语言（中文 / English）。

源码里的界面文案保持中文，English 模式在显示层翻译：
- 精确词条优先，其次按最长片段替换（日志、状态等动态拼接文本也能翻）；
- Windows 路径、URL、带中文的真实文件名会被保护，不会被误翻；
- 内部逻辑用的字符串（比较、文件名、配置键）不受影响。
"""
from __future__ import annotations

import re

LANGUAGES = ("zh", "en")
_language = "zh"
_pattern = None

# 新增界面文案的翻译（GitHub 更新 / Mod 部署工具 / 语言切换等）
EXTRA = {
    "DLSS5+MFG 兼容": "DLSS5+MFG Compat",
    "DLSS5 + MFG 兼容": "DLSS5 + MFG Compat",
    "RTX 40 系专用：同时开启 DLSS 5 神经渲染与 MFG 多帧生成 3x/4x，不再崩溃。补丁作者：华 / 凌柒穗。": "For RTX 40 series: run DLSS 5 Neural Rendering together with MFG 3x/4x frame generation without crashing. Patch by Hua / LingQisui.",
    "选择要安装补丁的 VODKA 文件夹（与运行库检查页同一个目录）；操作前请完全关闭游戏和启动器。": "Select the VODKA folder to install the patch into (same folder as the Runtime Check page); fully close the game and launcher first.",
    "DLSS5 + MFG 4x 兼容补丁 v20 · 补丁作者：华 / 凌柒穗": "DLSS5 + MFG 4x Compat Patch v20 · by Hua / LingQisui",
    "解决了 RTX 40 系不能同时使用 MFG 多帧生成和 DLSS 5 的崩溃问题，神经渲染强度可开到 100%。仍会有微微闪烁，但是可以接受；鬼影与影子黄边已消除。\n基于 VODKA v0.9.2 源码构建，安装即以 compat exe 替代原主程序（Vodka Continued 独有功能没有，游戏本体与运行库共用）；RTX 20/30 系不适用，RTX 50 系原生支持不需要。卸载一键切回原 exe。操作前请完全关闭游戏和启动器。": "Fixes the crash when RTX 40 series cards use MFG frame generation and DLSS 5 together; Neural Rendering strength can go to 100%. Slight flicker remains but is acceptable; ghosting and shadow halo are gone.\nBuilt from VODKA v0.9.2 source; installing replaces the main exe with the compat exe (Vodka Continued exclusive features are absent; game files and runtimes are shared). Not for RTX 20/30; RTX 50 supports it natively. Uninstall switches back in one click. Fully close the game and launcher first.",
    "一键安装兼容补丁": "Install Compat Patch",
    "卸载（切回原 exe）": "Uninstall (Restore Original exe)",
    "兼容补丁日志 // LOG": "Compat Patch Log // LOG",
    "安装 / 卸载过程会显示在这里；报错时点「复制日志」发给作者排查。": "Install / uninstall progress shows here; on error, copy the log and send it to the author.",
    "当前已安装 compat 补丁": "Compat patch installed",
    "当前未安装": "Not installed",
    "显卡": "GPU",
    "（RTX 40 系，适用）": " (RTX 40 series, supported)",
    "（RTX 50 系，原生支持，不需要）": " (RTX 50 series, natively supported, not needed)",
    "系，不适用）": " series, not supported)",
    "未识别": "not detected",
    "（补丁仅适用于 RTX 40 系）": " (patch is for RTX 40 series only)",
    "；警告：内置补丁包缺失": "; warning: built-in patch package missing",
    "状态检测失败：": "Status check failed: ",
    "DLSS5 + MFG 4x 兼容补丁": "DLSS5 + MFG 4x Compat Patch",
    "请先选择 VODKA 目录。": "Select the VODKA folder first.",
    "卸载兼容补丁": "Uninstall Compat Patch",
    "功能申请": "Feature Request",
    "问题反馈": "Feedback",
    "遇到问题？加 QQ 群反馈": "Problem? Join a QQ group for feedback",
    "作者 QQ 群（任选一个加入，群里反馈问题、提功能都行）：": "Author's QQ groups (join any one to report problems or request features):",
    "QQ 群：": "QQ group: ",
    "复制群号": "Copy Group No.",
    "已复制": "Copied",
    "也可以在这里提交功能申请": "Or submit a feature request here",
    "检查软件更新": "Check for Updates",
    "想要什么功能？告诉作者": "What feature do you want? Tell the author",
    "一句话标题": "One-line title",
    "想要的功能（必填）": "Requested feature (required)",
    "使用场景（选填）": "Use case (optional)",
    "联系方式（选填，QQ / 抖音 / 邮箱）": "Contact (optional, QQ / Douyin / email)",
    "查看已有申请": "View Existing Requests",
    "提交到 GitHub": "Submit to GitHub",
    "取消": "Cancel",
    "云端更新": "Cloud Update",
    "正在检查软件更新…": "Checking for updates…",
    "正在下载新版…": "Downloading the new version…",
    "检查软件更新失败": "Update check failed",
    "云端更新失败": "Cloud update failed",
    "语言": "Language",
    "中文": "中文",
    "原作者": "Original author",
    "原作者：": "Original author: ",
    "GitHub 原仓库": "Original GitHub repository",
    "GitHub 原仓库：": "Original GitHub repository: ",
    "打开 GitHub 原仓库": "Open Original GitHub Repo",
    "检查 GitHub 更新": "Check GitHub for Updates",
    "从 GitHub 获取最新版并部署": "Get Latest from GitHub & Deploy",
    "正在查询 GitHub 原仓库最新版": "Checking the original GitHub repository for the latest release",
    "正在查询 GitHub 原仓库最新版……": "Checking the original GitHub repository for the latest release...",
    "正在读取 GitHub 校验文件": "Reading the GitHub checksum file",
    "更新包已缓存并通过校验": "Update package already cached and verified",
    "校验部署载荷": "Verifying deployment payload",
    "校验部署文件": "Verifying deployment files",
    "部署载荷就绪": "Deployment payload ready",
    "更新内容": "What's New",
    "发布说明": "Release Notes",
    "查看更新内容": "View What's New",
    "下载并部署最新版": "Download & Deploy Latest",
    "Mod 压缩包部署工具": "Mod Archive Deployment Tool",
    "拖入 Mod 压缩包，自动部署": "Drop a Mod Archive to Deploy Automatically",
    "把别人给的 Mod 压缩包（ZIP / 7Z / RAR）拖到软件任意位置，或拖到这里，软件会自动识别类型并部署到 VODKA 目录。": "Drag a Mod archive someone gave you (ZIP / 7Z / RAR) anywhere onto this app, or drop it here. The app detects the type and deploys it to your VODKA folder automatically.",
    "尚未拖入 Mod 压缩包": "No Mod archive dropped yet",
    "Mod 文档": "Mod Documentation",
    "Mod 文档原作者": "Mod documentation by",
    "抖音": "Douyin",
    "重生游戏": "重生游戏",
    "打开 Mod 文档": "Open Mod Documentation",
    "自动识别": "Auto-detected",
    "通用 Mod 压缩包": "generic Mod archive",
    "确定": "OK",
    "取消": "Cancel",
    "是": "Yes",
    "否": "No",
    "关闭": "Close",
    "保存": "Save",
    "打开": "Open",
    '新增 English 界面语言：右上角可切换中文 / English，日志、状态、弹窗与报告提示同步翻译，选择会自动保存；非中文系统首次启动默认 English。': 'Added an English UI language: switch between Chinese / English in the top-right corner; logs, status text, dialogs and report prompts are translated too, and your choice is saved. Non-Chinese systems default to English on first launch.',
    '修改器部署页标注原作者与 GitHub 原仓库（Menyoo DX12 原作者 joeplenty，github.com/joeplenty/menyoo-dx12；Kerosene 原作者 ACDevkit，github.com/ACDevkit/Kerosene），新增“检查 GitHub 更新”和“从 GitHub 获取最新版并部署”：从原仓库 Releases 获取最新更新包，按原仓库 SHA256SUMS 校验后部署到 VODKA 目录，旧文件先备份；更新完成后弹出窗口显示本次更新内容（原仓库发布说明）。': "The Mod Menu page now credits the original authors and GitHub repositories (Menyoo DX12 by joeplenty, github.com/joeplenty/menyoo-dx12; Kerosene by ACDevkit, github.com/ACDevkit/Kerosene), with new 'Check GitHub for Updates' and 'Get Latest from GitHub & Deploy' actions: the latest package is fetched from the original repo's Releases, verified against its SHA256SUMS, and deployed to your VODKA folder with old files backed up first. After each update a window shows what changed (the original release notes).",
    '新增 Mod 压缩包部署工具：把别人给的 Mod 压缩包（ZIP / 7Z / RAR，可多个）拖到软件任意位置即可自动部署，自动识别 Menyoo / Kerosene / 通用 Mod 并放到正确位置；与已部署修改器重复的包自动跳过，不重复部署。Mod 文档原作者：重生游戏（抖音），文档地址在修改器页标注并可一键打开。': 'Added a Mod archive deployment tool: drag Mod archives someone gave you (ZIP / 7Z / RAR, multiple at once) anywhere onto the app to deploy automatically. Menyoo / Kerosene / generic Mods are detected and placed correctly; packages duplicating an already-deployed mod menu are skipped. Mod documentation by 重生游戏 (Douyin); its address is credited on the Mod Menu page and opens in one click.',
    '本次更新内容（原仓库发布说明）': "What's New (original release notes)",
    '打开 GitHub 发布页': 'Open GitHub Release Page',
    'Mod 压缩包': 'Mod Archive',
    '选择或把别人的 Mod 压缩包（ZIP / 7Z / RAR）拖到软件任意位置': 'Choose a Mod archive, or drag one (ZIP / 7Z / RAR) anywhere onto this app',
    '别人给你的 Mod 压缩包（ZIP / 7Z / RAR）；拖进来会自动识别并部署。': 'A Mod archive someone gave you (ZIP / 7Z / RAR); dropping it in detects and deploys it automatically.',
    '支持 ZIP / 7Z / RAR，可一次拖入多个：自动识别 Menyoo / Kerosene / 通用 Mod 并放到正确位置；与已部署修改器重复的包自动跳过，不重复部署；被覆盖的旧文件先备份，内容一致自动跳过，写入后逐文件校验 SHA256；拒绝覆盖 VODKA 主程序/启动器（官方与第三方分支，如 vodka-continued.exe / vodka-continued-launcher.exe）。': 'Supports ZIP / 7Z / RAR, multiple at once: Menyoo / Kerosene / generic Mods are detected and placed correctly; packages duplicating an already-deployed mod menu are skipped; overwritten files are backed up first, identical files are skipped, and SHA256 is verified file by file after writing. Overwriting the VODKA main executable/launcher is refused (official and third-party branches such as vodka-continued.exe / vodka-continued-launcher.exe).',
    '修改器：Menyoo DX12（内置 v4.1.0，可从 GitHub 更新到最新版）': 'Mod menu: Menyoo DX12 (built-in v4.1.0; update to the latest from GitHub)',
    '原作者：joeplenty': 'Original author: joeplenty',
    'GitHub 原仓库：https://github.com/joeplenty/menyoo-dx12': 'Original GitHub repository: https://github.com/joeplenty/menyoo-dx12',
    '修改器：Kerosene（内置 0.14.5-alpha，可从 GitHub 更新到最新版；剧情模式离线菜单）': 'Mod menu: Kerosene (built-in 0.14.5-alpha; update to the latest from GitHub; story-mode offline menu)',
    '原作者：ACDevkit': 'Original author: ACDevkit',
    'GitHub 原仓库：https://github.com/ACDevkit/Kerosene': 'Original GitHub repository: https://github.com/ACDevkit/Kerosene',
    '用途：别人丢来一个 Mod 压缩包（ZIP / 7Z / RAR），拖到软件任意位置即可自动部署进 VODKA，可一次拖多个。': 'Purpose: someone gives you a Mod archive (ZIP / 7Z / RAR); drag it anywhere onto this app to deploy it into VODKA automatically. Multiple archives at once are supported.',
    '自动识别：Menyoo / Kerosene 上游包走专用部署，通用 Mod 按结构自动放置；与已部署修改器重复的包自动跳过。': 'Auto-detection: Menyoo / Kerosene upstream packages use their dedicated deployment; generic Mods are placed by structure; packages duplicating an already-deployed mod menu are skipped.',
    'Mod 压缩包部署工具：拖进别人的 Mod ZIP/7Z/RAR，自动识别并部署进 VODKA；重复的包自动跳过，旧文件先备份': "Mod archive deployment tool: drop in someone else's Mod ZIP/7Z/RAR to auto-detect and deploy into VODKA; duplicate packages are skipped and old files are backed up first",
    '最新版': 'latest version',
    '将从 GitHub 原仓库获取 ': 'Will fetch ',
    ' 并部署到：\n': ' from the original GitHub repository and deploy it to:\n',
    '\n\n原作者：': '\n\nOriginal author: ',
    '\nGitHub 原仓库：': '\nOriginal GitHub repository: ',
    '\n\n下载后会按原仓库 SHA256SUMS 校验，旧文件先备份，重复文件自动跳过；更新完成后会弹出窗口显示本次更新内容。建议先关闭 VODKA。是否继续？': "\n\nThe download is verified against the original repo's SHA256SUMS, old files are backed up first, and duplicate files are skipped. After the update, a window shows what changed. Closing VODKA first is recommended. Continue?",
    '正在自动部署 Mod 压缩包……': 'Deploying Mod archive automatically...',
    '正在自动部署 Mod 压缩包': 'Deploying Mod archive automatically',
    ' 更新内容': " What's New",
    '已部署的版本与最新版相同或更新，重复部署已跳过，未改动任何文件。': 'The deployed version is the same as or newer than the latest; duplicate deployment was skipped and nothing was changed.',
    '原仓库本次发布没有填写更新说明。': 'The original repository did not include release notes for this release.',
    '选择 Menyoo DX12、Kerosene（可从 GitHub 原仓库获取最新版），或用 Mod 压缩包部署工具拖入别人给的 Mod 包自动部署；官方 VODKA 与 Vodka Continued 等分支通用，不改游戏本体，旧文件先备份，重复的包自动跳过。': "Choose Menyoo DX12 or Kerosene (latest versions available from their original GitHub repositories), or use the Mod archive deployment tool to drop in someone else's Mod package. Works with official VODKA and branches such as Vodka Continued, never modifies the game itself, backs up old files first, and skips duplicate packages.",
    'Mod 压缩包部署工具  ·  拖进来自动部署': 'Mod Archive Deployment Tool  ·  Drop to Deploy',
    '把别人给的 Mod 压缩包拖到软件任意位置，自动识别 Menyoo / Kerosene / 通用 Mod 并部署进 VODKA；重复的包自动跳过': 'Drag a Mod archive someone gave you anywhere onto this app; Menyoo / Kerosene / generic Mods are detected and deployed into VODKA automatically; duplicate packages are skipped',
    'Mod 文档原作者：': 'Mod documentation by: ',
    '（抖音）\nMod 文档：<a href="': ' (Douyin)\nMod documentation: <a href="',
    'Mod 压缩包 (*.zip *.7z *.rar)': 'Mod archives (*.zip *.7z *.rar)',
    '（抖音）': ' (Douyin)',
    'Mod 文档：': 'Mod documentation: ',
    '已选择 Mod 压缩包部署工具：把 ZIP / 7Z / RAR 拖到软件任意位置即可自动部署；重复的修改器包会自动跳过。': 'Mod archive deployment tool selected: drag a ZIP / 7Z / RAR anywhere onto this app to deploy automatically; duplicate mod menu packages are skipped.',
    'Menyoo：已安装 v': 'Menyoo: installed v',
    ' · GitHub 原仓库：<a href="': ' · Original GitHub repository: <a href="',
    '</a>\n内置离线版本 v': '</a>\nBuilt-in offline version v',
    '；点“从 GitHub 获取最新版并部署”会从原仓库下载最新更新包，校验后部署到 VODKA 目录。': "; 'Get Latest from GitHub & Deploy' downloads the latest package from the original repository, verifies it, and deploys it to your VODKA folder.",
    'GitHub 最新版：尚未检查': 'Latest on GitHub: not checked yet',
    '正在查询 ': 'Checking ',
    ' GitHub 原仓库最新版：': ' original GitHub repository for the latest release: ',
    '请先选择 VODKA 安装目录（包含主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe），再从 GitHub 获取最新版部署。': 'Select your VODKA installation folder first (containing the main executable and launcher, e.g. vodka.exe + vodka-launcher.exe or vodka-continued.exe + vodka-continued-launcher.exe), then fetch the latest version from GitHub.',
    '最新版 ': 'latest version ',
    '正在从 GitHub 获取 ': 'Fetching ',
    ' 最新版并部署……': ' latest version from GitHub and deploying...',
    '正在更新 ': 'Updating ',
    '已拖入 ': 'Dropped ',
    ' 个 Mod 压缩包，开始自动部署。': ' Mod archive(s); starting automatic deployment.',
    '缺少 Mod 压缩包': 'No Mod Archive',
    '请先把 Mod 压缩包（ZIP / 7Z / RAR）拖到软件任意位置，或点“浏览”选择。': 'Drag a Mod archive (ZIP / 7Z / RAR) anywhere onto this app first, or click Browse to choose one.',
    'Mod 部署工具只支持 ZIP / 7Z / RAR 压缩包。': 'The Mod deployment tool only supports ZIP / 7Z / RAR archives.',
    'Mod 压缩包已收到，但还没有有效的 VODKA 目录。\n请先点“自动查找 VODKA 目录”或“浏览”选择包含主程序与启动器的文件夹，再点“自动部署 Mod 压缩包”。': "Mod archive received, but there is no valid VODKA folder yet.\nClick 'Find VODKA Folder Automatically' or Browse to select the folder containing the main executable and launcher, then click 'Deploy Mod Archive Automatically'.",
    '\n\n通用 Mod 放置方式：': '\n\nGeneric Mod placement: ',
    '\nMenyoo / Kerosene 包走专用部署；与已部署修改器重复的包自动跳过，不重复部署；被覆盖的旧文件先备份，不删除其他文件；拒绝覆盖 VODKA 主程序。\nMod 文档原作者：': '\nMenyoo / Kerosene packages use dedicated deployment; packages duplicating an already-deployed mod menu are skipped; overwritten files are backed up first and nothing else is deleted; overwriting the VODKA main executable is refused.\nMod documentation by: ',
    '\n建议先关闭 VODKA。是否开始自动部署？': '\nClosing VODKA first is recommended. Start automatic deployment?',
    '确认自动部署 Mod 压缩包': 'Confirm Automatic Mod Deployment',
    '已取消 Mod 自动部署。': 'Automatic Mod deployment cancelled.',
    'Mod 自动部署完成': 'Automatic Mod Deployment Complete',
    '\nGitHub 原仓库：<a href="': '\nOriginal GitHub repository: <a href="',
    '全部文件与最新版一致，已是最新，未改动任何文件。': 'All files already match the latest version; nothing was changed.',
    'Mod 压缩包部署工具 · 拖进来自动部署': 'Mod Archive Deployment Tool · Drop to Deploy',
    '自动部署 Mod 压缩包': 'Deploy Mod Archive Automatically',
    ' GitHub 最新版：': ' latest on GitHub: ',
    '（原作者 ': ' (original author ',
    '检查 GitHub 更新失败：': 'Checking GitHub for updates failed: ',
    '确认从 GitHub 更新 ': 'Confirm GitHub Update: ',
    'GitHub 最新版：': 'Latest on GitHub: ',
    ' · 已部署 v': ' · deployed v',
    'GitHub 更新未完成：': 'GitHub update did not finish: ',
    'GitHub 更新失败：': 'GitHub update failed: ',
    '找不到 Mod 压缩包：\n': 'Mod archive not found:\n',
    '将自动部署 ': 'Will automatically deploy ',
    ' 个 Mod 压缩包到：\n': ' Mod archive(s) to:\n',
    'Mod 自动部署未完成：': 'Automatic Mod deployment did not finish: ',
    ' 个文件与部署包一致，未改动任何文件。呼出键 ': ' files already match the deployment package; nothing was changed. Menu key ',
    'GitHub 发布：': 'GitHub release: ',
    '\n发布时间：': '\nPublished: ',
    ' · 有新版本可更新': ' · a newer version is available',
    ' · 已是最新': ' · already up to date',
    ' 个文件与部署包一致，未改动任何文件。\n\n呼出键：': ' files already match the deployment package; nothing was changed.\n\nMenu key: ',
    'Mod 自动部署（': 'Automatic Mod deployment (',
    '\n\n回到 VODKA 启动器刷新 Mods 列表并启用需要的 Mod。\nMod 文档原作者：': '\n\nReturn to the VODKA launcher, refresh the Mods list, and enable the Mods you need.\nMod documentation by: ',
    '（抖音）\n': ' (Douyin)\n',
    '） · 内置 v': ') · built-in v',
    '：与已部署修改器重复，已跳过': ': duplicates the deployed mod menu; skipped',
    '：已是最新，未改动': ': already up to date; nothing changed',
    '：部署完成（新增 ': ': deployed (new ',
    '8. English / GitHub 更新 / Mod 压缩包部署工具\n右上角可切换中文 / English 界面语言。修改器页标注了原作者与 GitHub 原仓库：Menyoo DX12 原作者 joeplenty（https://github.com/joeplenty/menyoo-dx12），Kerosene 原作者 ACDevkit（https://github.com/ACDevkit/Kerosene）；点“检查 GitHub 更新”可查看原仓库最新版与更新内容，点“从 GitHub 获取最新版并部署”会下载最新更新包、按原仓库 SHA256SUMS 校验后部署，更新完成后弹出窗口显示本次更新内容。Mod 压缩包部署工具：把别人给的 Mod 压缩包拖到软件任意位置即可自动部署，可一次拖多个；与已部署修改器重复的包自动跳过。Mod 文档原作者：重生游戏（抖音），文档地址 https://www.kdocs.cn/l/caDJjXJjKZMO 。\n\n': "8. English / GitHub Updates / Mod Archive Deployment Tool\nSwitch the UI language between Chinese / English in the top-right corner. The Mod Menu page credits the original authors and GitHub repositories: Menyoo DX12 by joeplenty (https://github.com/joeplenty/menyoo-dx12) and Kerosene by ACDevkit (https://github.com/ACDevkit/Kerosene). 'Check GitHub for Updates' shows the latest version and what's new; 'Get Latest from GitHub & Deploy' downloads the latest package, verifies it against the original repo's SHA256SUMS, deploys it, and then pops up a window showing what changed. Mod archive deployment tool: drag Mod archives someone gave you anywhere onto the app to deploy automatically, multiple at once; packages duplicating an already-deployed mod menu are skipped. Mod documentation by 重生游戏 (Douyin): https://www.kdocs.cn/l/caDJjXJjKZMO .\n\n",
    'HTTP 403（GitHub 接口限流，请稍后再试）': 'HTTP 403 (GitHub API rate limit; try again later)',
    'HTTP 404（原仓库暂无发布包）': 'HTTP 404 (the original repository has no release package yet)',
    '最新发布缺少可下载的更新包。': 'The latest release has no downloadable update package.',
    '最新发布没有提供 SHA256 校验文件，无法校验，已取消下载。': 'The latest release provides no SHA256 checksum file, so it cannot be verified; download cancelled.',
    '读取原仓库校验文件：': 'Reading the original repository checksum file: ',
    '开始从 GitHub 原仓库下载 ': 'Downloading from the original GitHub repository: ',
    'Menyoo DX12 修改器': 'Menyoo DX12 mod menu',
    'Kerosene 修改器': 'Kerosene mod menu',
    '自动识别：': 'Auto-detected: ',
    ' 是': ' is a ',
    '，开始自动部署。': '; starting automatic deployment.',
    '正在查询 GitHub 原仓库最新版：': 'Checking the original GitHub repository for the latest release: ',
    '原仓库最新版：': 'Latest from the original repository: ',
    '不支持的修改器：': 'Unsupported mod menu: ',
    ' 原仓库返回的发布信息无效。': ' original repository returned invalid release information.',
    ' 原仓库最新发布缺少版本号。': " original repository's latest release is missing a version number.",
    ' 最新发布 ': ' latest release ',
    ' 里没有找到适合 VODKA 的 Windows 更新包，请到原仓库手动查看：': ' has no Windows update package suitable for VODKA; please check the original repository manually: ',
    '校验文件中没有 ': 'The checksum file has no SHA256 for ',
    ' 的 SHA256，已取消下载。': '; download cancelled.',
    '本地缓存已有 ': 'Local cache already has ',
    '…。已删除下载文件，请重试。': '... The downloaded file was deleted; please retry.',
    '这个压缩包里没有 menyooStuff 文件夹，不是 Menyoo DX12 更新包。': 'This archive has no menyooStuff folder; it is not a Menyoo DX12 update package.',
    'Menyoo 更新包缺少完整版 DLL（bins/both），已停止部署。': 'The Menyoo update package is missing the full-version DLL (bins/both); deployment stopped.',
    '这个压缩包里没有 mods/Kerosene.asi，不是 Kerosene 更新包。': 'This archive has no mods/Kerosene.asi; it is not a Kerosene update package.',
    '，与拖入的修改器包重复，跳过部署。需要更新请用“从 GitHub 获取最新版并部署”（原作者 ': " is already deployed and duplicates the dropped mod menu package; deployment skipped. To update, use 'Get Latest from GitHub & Deploy' (original author ",
    '重复的修改器已跳过': 'Duplicate mod menu skipped',
    'Kerosene 版本：': 'Kerosene version: ',
    '（原作者 ACDevkit，原仓库 ': ' (original author ACDevkit, original repository ',
    '无法从 GitHub 原仓库获取 ': 'Could not fetch ',
    ' 最新版（': ' latest version from the original GitHub repository (',
    '）。\n原作者：': ').\nOriginal author: ',
    '\n原仓库：': '\nOriginal repository: ',
    ' 原仓库返回的数据无法解析。': ' original repository returned data that could not be parsed.',
    '读取 SHA256 校验文件失败（': 'Failed to read the SHA256 checksum file (',
    '下载更新包失败（': 'Failed to download the update package (',
    'Menyoo DX12 版本：v': 'Menyoo DX12 version: v',
    '（原作者 joeplenty，原仓库 ': ' (original author joeplenty, original repository ',
    'Kerosene 更新包不完整：缺少 ': 'Kerosene update package is incomplete: missing ',
    '，已停止部署。': '; deployment stopped.',
    '正在下载更新包：': 'Downloading update package: ',
    '部署载荷就绪：Menyoo DX12 v': 'Deployment payload ready: Menyoo DX12 v',
    '部署载荷就绪：Kerosene ': 'Deployment payload ready: Kerosene ',
    '警告：LMB 0.9.1 原生运行时对 Menyoo/Kerosene 兼容性未验证，可能无法呼出或崩溃，部署前已备份。': 'Warning: Menyoo/Kerosene compatibility with the LMB 0.9.1 native runtime is unverified; the menu may not open or the game may crash. Existing files are backed up before deployment.',
    'LMB 还没完成首次准备（Prepare to Play），准备完再部署': 'LMB has not finished its first-time preparation (Prepare to Play) yet; finish that before deploying',
    'LMB 还没准备好': 'LMB Is Not Ready Yet',
    '。\n请先打开 LMB 启动器完成首次 Prepare to Play，生成 larp.exe 后再部署修改器。': '.\nOpen the LMB launcher and finish the first Prepare to Play so larp.exe is generated, then deploy the mod menu.',
    '不是 VODKA / LMB 目录': 'Not a VODKA / LMB Folder',
    '请先选择 VODKA 安装目录（包含主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe），或 LMB 目录（larp-launcher.exe + lmb.toml 或 tools\\larp_runtime.dll）。': 'Select a VODKA install folder (main executable + launcher, e.g. vodka.exe + vodka-launcher.exe or vodka-continued.exe + vodka-continued-launcher.exe), or an LMB folder (larp-launcher.exe + lmb.toml or tools\\larp_runtime.dll) first.',
    '请先选择 VODKA 或 LMB 安装目录，再从 GitHub 获取最新版部署。': 'Select a VODKA or LMB install folder first, then get the latest version from GitHub and deploy.',
    '请选择 VODKA 或 LMB 安装目录（VODKA 含主程序与启动器成对文件，LMB 含 larp-launcher.exe）。': 'Select a VODKA or LMB install folder (VODKA has a main executable + launcher pair; LMB has larp-launcher.exe).',
    '当前状态：该目录既不是 VODKA（主程序与启动器成对文件），也不是 LMB（larp-launcher.exe + lmb.toml 或 tools\\larp_runtime.dll）': 'Status: this folder is neither VODKA (main executable + launcher pair) nor LMB (larp-launcher.exe + lmb.toml or tools\\larp_runtime.dll)',
    '分支提示：Menyoo 部署后在 LMB 启动器的模组入口启用/实测；Kerosene 由根目录 xinput1_4.dll 加载': 'Branch note: after deploying Menyoo, enable and test it in the LMB launcher mod entry; Kerosene is loaded by xinput1_4.dll in the root folder',
    'VODKA / LMB 目录': 'VODKA / LMB Folder',
    '自动查找 VODKA / LMB 目录': 'Find VODKA / LMB Folder Automatically',
    '自动定位启动器文件夹（配置 → 快捷方式 → 非系统盘 3 层；VODKA 官方与 Vodka Continued 等分支、LMB 都可识别，LMB 兼容性未验证）': 'Locate the launcher folder automatically (config -> shortcuts -> 3 levels on non-system drives; official VODKA, Vodka Continued and other branches, and LMB are all recognized; LMB compatibility is unverified)',
    '已定位启动器文件夹（': 'Located launcher folder (',
    '未自动找到 VODKA / LMB 启动器文件夹，请手动选择包含主程序与启动器（如 vodka.exe / vodka-continued.exe，或 LMB 的 larp-launcher.exe）的文件夹。': 'No VODKA / LMB launcher folder was found automatically; manually select the folder containing the main executable and launcher (e.g. vodka.exe / vodka-continued.exe, or larp-launcher.exe for LMB).',
    '未找到 VODKA / LMB 目录': 'VODKA / LMB Folder Not Found',
    '没有自动找到 VODKA / LMB 安装目录。\n请点击“浏览”手动选择包含主程序与启动器的文件夹（VODKA 官方 vodka.exe + vodka-launcher.exe、第三方分支如 vodka-continued.exe + vodka-continued-launcher.exe，或 LMB 的 larp-launcher.exe）。': 'No VODKA / LMB install folder was found automatically.\nClick "Browse" and manually select the folder containing the main executable and launcher (official VODKA vodka.exe + vodka-launcher.exe, a third-party branch such as vodka-continued.exe + vodka-continued-launcher.exe, or larp-launcher.exe for LMB).',
    '在 LMB 启动器的模组入口启用 MenyooDX12 并实测，再进游戏按 ': 'Enable MenyooDX12 in the LMB launcher mod entry and test it, then in game press ',
    ' 呼出；兼容性未验证，无法呼出或崩溃请删 mods\\MenyooDX12.dll 并恢复备份。': ' to open it; compatibility is unverified — if it does not open or crashes, delete mods\\MenyooDX12.dll and restore the backup.',
    '写入：xinput1_4.dll（目标根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）': 'Writes: xinput1_4.dll (target root) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\ (245 files in total)',
    '回到 LMB 启动器进游戏实测，按 ': 'Go back to the LMB launcher, enter the game to test, and press ',
    ' 呼出菜单；兼容性未验证，无法呼出或崩溃请恢复备份。备注：': ' to open the menu; compatibility is unverified — if it does not open or crashes, restore the backup. Note: ',
    'Mod 压缩包已收到，但还没有有效的 VODKA / LMB 目录。\n请先点“自动查找 VODKA / LMB 目录”或“浏览”选择包含主程序与启动器的文件夹，再点“自动部署 Mod 压缩包”。': 'The Mod archive was received, but there is no valid VODKA / LMB folder yet.\nClick "Find VODKA / LMB Folder Automatically" or "Browse" to select the folder containing the main executable and launcher, then click "Deploy Mod Archive Automatically".',
    '\n\n在 LMB 启动器的模组入口启用需要的 Mod 并实测；兼容性未验证。\n': '\n\nEnable the Mods you need in the LMB launcher mod entry and test them; compatibility is unverified.\n',
    '建议先关闭游戏。是否继续？': 'Closing the game first is recommended. Continue?',
    '建议先关闭游戏。是否开始自动部署？': 'Closing the game first is recommended. Start automatic deployment?',
    '更新完成后会弹出窗口显示本次更新内容。建议先关闭游戏。是否继续？': 'When the update finishes, a window will show what changed. Closing the game first is recommended. Continue?',
    '只写入 mods\\ 目录；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>，不删除其他文件。\n建议先关闭游戏。是否继续？': 'Only writes to the mods\\ folder; old files being overwritten are backed up to mods.bak-menyoo-<time> first, and no other files are deleted.\nClosing the game first is recommended. Continue?',
    '被覆盖的旧文件先备份到 Kerosene-backup\\<时间>\\；不动 Menyoo 的文件。建议先关闭游戏。是否继续？': 'Old files being overwritten are backed up to Kerosene-backup\\<time>\\ first; Menyoo files are not touched. Closing the game first is recommended. Continue?',
    '【LMB 识别】修改器部署页新增 LMB（Larp More Better）目标识别：手动选择或自动查找（快捷方式）能认出 LMB 目录并显示分支名，Menyoo / Kerosene 可部署到 LMB 的 mods\\（Kerosene 另写根目录 xinput1_4.dll），旧文件先备份。LMB 还没完成首次准备（Prepare to Play）时会明确提示先准备完再部署，不硬装。注意：LMB 0.9.1 原生运行时对 Menyoo/Kerosene 兼容性未验证，可能无法呼出或崩溃，部署确认与日志都会警告，实测通过前请谨慎使用。': '[LMB Recognition] The Mod Menu page now recognizes LMB (Larp More Better) targets: manual selection or automatic search (shortcuts) identifies an LMB folder and shows the branch name; Menyoo / Kerosene can be deployed into LMB mods\\ (Kerosene also writes xinput1_4.dll to the root), with old files backed up first. If LMB has not finished its first preparation (Prepare to Play), the app clearly asks you to finish that first instead of force-installing. Note: Menyoo/Kerosene compatibility with the LMB 0.9.1 native runtime is unverified; the menu may not open or the game may crash. Deployment confirmations and logs warn about this — use with care until it is tested.',
    '所选目录不是 VODKA 目录，也不是 LMB 目录（VODKA 需主程序与启动器成对，如 vodka.exe + vodka-launcher.exe；LMB 需 larp-launcher.exe 与 lmb.toml 或 tools\\larp_runtime.dll）：': 'The selected folder is neither a VODKA folder nor an LMB folder (VODKA needs a main executable + launcher pair, e.g. vodka.exe + vodka-launcher.exe; LMB needs larp-launcher.exe plus lmb.toml or tools\\larp_runtime.dll): ',
    '目标目录不存在：': 'Target folder does not exist: ',
    '【LMB 全面兼容】': '[Full LMB Compatibility] ',
    'VODKA / LMB 更新工具': 'VODKA / LMB Update Tool',
    '拖入或选择已有的全量包（VODKA 官方 / Vodka Continued 等分支，或 LMB）；备份后覆盖原有启动器，并显示通俗版更新内容。': 'Drop or select a full package (official VODKA / Vodka Continued and other branches, or LMB); it backs up and overwrites the existing launcher, then shows plain-language release notes.',
    '支持 VODKA 官方、Vodka Continued 等分支与 LMB 全量包（ZIP / 7Z / RAR）': 'Supports official VODKA, Vodka Continued and other branches, and LMB full packages (ZIP / 7Z / RAR)',
    '这不是可用的全量包': 'Not a Usable Full Package',
    '选择全量包': 'Select Full Package',
    '全量包 (*.zip *.7z *.rar)': 'Full Package (*.zip *.7z *.rar)',
    'VODKA 按包内官方清单逐项核验文件与 SHA256 并检查系统组件，缺失可一键修复；LMB 做关键文件完整性检查，VODKA 专属运行库显示不适用。': 'VODKA files are verified against the official manifest with SHA256 plus system components, with one-click repair; LMB gets a key-file integrity check, and VODKA-only runtimes are shown as not applicable.',
    '自动查找 VODKA / LMB 目录': 'Find VODKA / LMB Folder Automatically',
    '不适用：DLSS5+MFG 兼容补丁是 VODKA 专属，LMB 不能安装，也不需要。': 'Not applicable: the DLSS5+MFG compat patch is VODKA-only; LMB cannot and does not need to install it.',
    '选择要安装补丁的 VODKA 文件夹（与运行库检查页同一个目录）；LMB 不适用本补丁。操作前请完全关闭游戏和启动器。': 'Select the VODKA folder to install the patch into (same folder as the Runtime Check page); this patch does not apply to LMB. Fully close the game and launcher first.',
    'LMB 完整性检查': 'LMB Integrity Check',
    'LMB 关键文件齐全': 'LMB key files complete',
    '还没完成首次 Prepare to Play': 'first Prepare to Play not finished yet',
    '不适用：LMB 不需要也不能安装 VODKA 专属运行库': 'Not applicable: LMB does not need and cannot install VODKA-only runtimes',
    '跳过/不适用': 'Skipped / N/A',
    '正在扫描所有磁盘，查找最新的 VODKA / LMB 全量包……': 'Scanning all drives for the latest VODKA / LMB full package...',
    '未自动找到 VODKA / LMB 全量包：可点“扫描全量包”重试，或手动选择文件夹': 'No VODKA / LMB full package found automatically: click "Scan Full Packages" to retry, or select a folder manually',
    '更新完成': 'Update Complete',
    '更新未完成': 'Update Incomplete',
    '请先退出游戏/启动器': 'Exit the Game/Launcher First',
    '检测到游戏正在运行。请先完全退出游戏后再部署 Menyoo，以免文件被占用。': 'The game is running. Fully exit the game before deploying Menyoo so files are not locked.',
}

TRANSLATIONS = {
 "\n\n不会删除该文件夹里的压缩包和其他文件。最后一步只打开 VODKA 启动器并在桌面创建快捷方式，不会自动启动游戏。是否继续？": "\n\nArchives and other files in that folder will not be deleted. The final step only opens the VODKA launcher and creates a desktop shortcut; it will not start the game automatically. Continue?",
 "\n\n仍可点“打开官网”手动下载，或把已有全量包拖到上方。": "\n\nYou can still click \"Open Official Website\" to download manually, or drag an existing full package above.",
 "\n\n修复内容：\n• VODKA 目录内运行库文件缺失 / 校验不符：用内置离线运行库包重装并逐个校验 SHA256，清单仍不符时联网按官方清单补齐（官方与 Vodka Continued 等分支通用）\n• VC++ 2015-2022 x64 / x86、WebView2 缺失：下载微软官方安装包，校验数字签名后静默安装（会弹出管理员授权 UAC）\n• DirectX 系统文件、主程序 / 启动器缺失：自动修复不适用，报告中给出处理建议\n• 不会改动游戏本体、存档、配置或修改器\n\n是否继续？": "\n\nRepairs:\n• Missing / mismatched runtime files in the VODKA folder: reinstall from the built-in offline runtime package and verify SHA256 one by one; if the manifest still does not match, complete them online from the official manifest (works for the official build, Vodka Continued, and other branches)\n• VC++ 2015-2022 x64 / x86 or WebView2 missing: download the official Microsoft installer, verify its digital signature, then install silently (an administrator UAC prompt will appear)\n• DirectX system files, main executable / launcher missing: automatic repair does not apply; handling advice is given in the report\n• Will not modify the game itself, saves, settings, or mod menus\n\nContinue?",
 "\n\n压缩包：": "\n\nArchive: ",
 "\n\n只写入 mods\\ 目录；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>，不删除其他文件。\n建议先关闭 VODKA。是否继续？": "\n\nOnly writes to the mods\\ folder; old files being overwritten are backed up to mods.bak-menyoo-<time> first, and no other files are deleted.\nWe recommend closing VODKA first. Continue?",
 "\n\n可手动到该位置双击播放。": "\n\nYou can manually go to that location and double-click to play it.",
 "\n\n回到 VODKA 启动器刷新 Mods 列表并启用 MenyooDX12，再进游戏按 ": "\n\nGo back to the VODKA launcher, refresh the Mods list and enable MenyooDX12, then in game press ",
 "\n\n回到 VODKA 启动器点 Play 进游戏，按 ": "\n\nGo back to the VODKA launcher, click Play to enter the game, and press ",
 "\n\n备份位置：\n": "\n\nBackup location:\n",
 "\n\n将直接把新版程序覆盖到原目录，保留 mods、配置等额外文件。\n最后一步只打开 VODKA 启动器并在桌面创建快捷方式，不会自动启动游戏。建议先关闭 VODKA。是否继续？": "\n\nThe new version will be written directly over the original folder, keeping mods, configuration, and other extra files.\nThe final step only opens the VODKA launcher and creates a desktop shortcut; it will not start the game automatically. We recommend closing VODKA first. Continue?",
 "\n\n将覆盖同名程序文件，不删除其他文件。建议先关闭 VODKA。是否继续？": "\n\nFiles with the same name will be overwritten; no other files will be deleted. It is recommended to close VODKA first. Continue?",
 "\n\n已自动选中该全量包，可直接点“备份并覆盖更新”。": "\n\nThis full package has been selected automatically; you can click \"Back Up and Overwrite Update\" now.",
 "\n\n支持官方 vodka-win64 与第三方分支（如 vodka-continued）全量包；压缩包同一层需保留 主程序.exe + 主程序-launcher.exe 两个文件（官方为 vodka.exe + vodka-launcher.exe，vodka-continued 为 vodka-continued.exe + vodka-continued-launcher.exe）。": "\n\nSupports full packages of official vodka-win64 and third-party forks (such as vodka-continued); the archive must keep both <main>.exe + <main>-launcher.exe in the same folder (official: vodka.exe + vodka-launcher.exe; vodka-continued: vodka-continued.exe + vodka-continued-launcher.exe).",
 "\n\n更新内容已显示在当前页面。": "\n\nRelease notes are now shown on this page.",
 "\n\n更新前会备份所有被覆盖的文件，不删除存档、配置或缓存。请确认 VODKA 已关闭，是否继续？": "\n\nBefore updating, all files that will be overwritten are backed up; saves, settings, and caches are not deleted. Make sure VODKA is closed. Continue?",
 "\n\n本次未做任何修改；完整过程见“一键部署”页的部署日志。": "\n\nNo changes were made this time; see the deployment log on the \"One-Click Deployment\" page for the full process.",
 "\n\n版本：": "\n\nVersion: ",
 "\n\n被覆盖的旧文件会先备份到 mods.bak-custom-<时间>，不删除其他文件；拒绝覆盖 VODKA 主程序。\n建议先关闭 VODKA。是否继续？": "\n\nFiles that will be overwritten will first be backed up to mods.bak-custom-<time>; no other files will be deleted, and overwriting the VODKA main executable is blocked.\nIt is recommended to close VODKA first. Continue?",
 "\n\n请先完全退出 VODKA 启动器和游戏，再点“备份并覆盖更新”。": "\n\nFully exit the VODKA launcher and game first, then click \"Back Up and Overwrite Update\".",
 "\n\n请确认使用的是完整便携包（不要只复制 exe）。": "\n\nPlease make sure you are using the complete portable package (do not copy only the exe).",
 "\n\n部署报告：": "\n\nDeployment report: ",
 "\n$ErrorActionPreference = 'Stop'\n$result = '__RESULT__'\n$mm = '__REG_PATH__'\n$letter = '__LETTER__'\n$name = '__NAME__'\n$initial = __INITIAL__\n$maximum = __MAXIMUM__\n$modeAuto = __MODE__\n$orig = Get-ItemProperty -LiteralPath $mm\n$origPaging = @($orig.PagingFiles | Where-Object { $_ -and ([string]$_).Trim() })\n$hadAuto = $null -ne $orig.PSObject.Properties['AutomaticManagedPagefile']\n$origAuto = $null\nif ($hadAuto) { $origAuto = [int]$orig.AutomaticManagedPagefile }\n$script:newPaging = @($origPaging | ForEach-Object { ([string]$_).Trim() })\nfunction Write-Result([bool]$ok, [string]$err) {\n    @{\n        success = $ok; error = $err; automatic = $modeAuto; letter = $letter\n        paging_files = @($script:newPaging)\n        backup = @{ paging_files = @($origPaging); had_auto = $hadAuto; auto = $origAuto }\n    } | ConvertTo-Json -Depth 6 -Compress | Set-Content -LiteralPath $result -Encoding UTF8\n}\ntry {\n    if ($modeAuto) {\n        # 恢复系统自动管理：PagingFiles 改回 Windows 的通配占位项，并打开自动管理开关\n        $autoPaging = @('?:\\pagefile.sys')\n        $script:newPaging = @($autoPaging)\n        Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$autoPaging) -Type MultiString\n        $readAuto = @((Get-ItemProperty -LiteralPath $mm).PagingFiles | Where-Object { $_ -and ([string]$_).Trim() } | ForEach-Object { ([string]$_).Trim() })\n        if (($readAuto -join '|') -ne ($autoPaging -join '|')) { throw '写入自动管理分页列表后回读不一致' }\n        New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value 1 -PropertyType DWord -Force | Out-Null\n        $check = [int](Get-ItemProperty -LiteralPath $mm).AutomaticManagedPagefile\n        if ($check -ne 1) { throw '写入自动管理开关后回读不一致' }\n        Write-Result $true ''\n        exit 0\n    }\n    $newPaging = @()\n    foreach ($entry in $origPaging) {\n        $trim = ([string]$entry).Trim()\n        # 丢弃 Windows 的自动管理占位项（?:\\pagefile.sys 等），否则“自动管理”仍会被系统视为开启\n        if ($trim -match '^[?*]:\\\\') { continue }\n        if ($trim -match ('^' + [regex]::Escape($letter) + ':\\\\pagefile\\.sys(\\s|$)')) { continue }\n        $newPaging += $trim\n    }\n    $newPaging += ($name + ' ' + $initial + ' ' + $maximum)\n    $script:newPaging = @($newPaging)\n    # 先写 PagingFiles 并回读，成功后再关闭自动管理，避免只改了一半\n    Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$newPaging) -Type MultiString\n    $readBack = @((Get-ItemProperty -LiteralPath $mm).PagingFiles | Where-Object { $_ -and ([string]$_).Trim() } | ForEach-Object { ([string]$_).Trim() })\n    if (($readBack -join '|') -ne ($newPaging -join '|')) { throw '写入分页文件列表后回读不一致' }\n    New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value 0 -PropertyType DWord -Force | Out-Null\n    $check = [int](Get-ItemProperty -LiteralPath $mm).AutomaticManagedPagefile\n    if ($check -ne 0) { throw '写入自动管理开关后回读不一致' }\n    Write-Result $true ''\n} catch {\n    $message = $_.Exception.Message\n    # 回滚，避免留下“自动管理已关闭但分页文件没设上”的状态\n    try {\n        if ($origPaging.Count -gt 0) {\n            Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$origPaging) -Type MultiString\n        } else {\n            Remove-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -ErrorAction SilentlyContinue\n        }\n        if ($hadAuto) {\n            New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value $origAuto -PropertyType DWord -Force | Out-Null\n        } else {\n            Remove-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -ErrorAction SilentlyContinue\n        }\n    } catch {}\n    Write-Result $false $message\n    exit 1\n}\n": "\n$ErrorActionPreference = 'Stop'\n$result = '__RESULT__'\n$mm = '__REG_PATH__'\n$letter = '__LETTER__'\n$name = '__NAME__'\n$initial = __INITIAL__\n$maximum = __MAXIMUM__\n$modeAuto = __MODE__\n$orig = Get-ItemProperty -LiteralPath $mm\n$origPaging = @($orig.PagingFiles | Where-Object { $_ -and ([string]$_).Trim() })\n$hadAuto = $null -ne $orig.PSObject.Properties['AutomaticManagedPagefile']\n$origAuto = $null\nif ($hadAuto) { $origAuto = [int]$orig.AutomaticManagedPagefile }\n$script:newPaging = @($origPaging | ForEach-Object { ([string]$_).Trim() })\nfunction Write-Result([bool]$ok, [string]$err) {\n    @{\n        success = $ok; error = $err; automatic = $modeAuto; letter = $letter\n        paging_files = @($script:newPaging)\n        backup = @{ paging_files = @($origPaging); had_auto = $hadAuto; auto = $origAuto }\n    } | ConvertTo-Json -Depth 6 -Compress | Set-Content -LiteralPath $result -Encoding UTF8\n}\ntry {\n    if ($modeAuto) {\n        # Restore system automatic management: set PagingFiles back to the Windows wildcard placeholder entry and turn on the automatic management switch\n        $autoPaging = @('?:\\pagefile.sys')\n        $script:newPaging = @($autoPaging)\n        Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$autoPaging) -Type MultiString\n        $readAuto = @((Get-ItemProperty -LiteralPath $mm).PagingFiles | Where-Object { $_ -and ([string]$_).Trim() } | ForEach-Object { ([string]$_).Trim() })\n        if (($readAuto -join '|') -ne ($autoPaging -join '|')) { throw 'Read-back mismatch after writing the automatic-management paging list' }\n        New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value 1 -PropertyType DWord -Force | Out-Null\n        $check = [int](Get-ItemProperty -LiteralPath $mm).AutomaticManagedPagefile\n        if ($check -ne 1) { throw 'Read-back mismatch after writing the automatic management switch' }\n        Write-Result $true ''\n        exit 0\n    }\n    $newPaging = @()\n    foreach ($entry in $origPaging) {\n        $trim = ([string]$entry).Trim()\n        # Drop Windows automatic-management placeholder entries (?:\\pagefile.sys, etc.), otherwise the system will still treat \"automatic management\" as enabled\n        if ($trim -match '^[?*]:\\\\') { continue }\n        if ($trim -match ('^' + [regex]::Escape($letter) + ':\\\\pagefile\\.sys(\\s|$)')) { continue }\n        $newPaging += $trim\n    }\n    $newPaging += ($name + ' ' + $initial + ' ' + $maximum)\n    $script:newPaging = @($newPaging)\n    # Write PagingFiles first and read it back; only turn off automatic management after that succeeds, to avoid a half-applied change\n    Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$newPaging) -Type MultiString\n    $readBack = @((Get-ItemProperty -LiteralPath $mm).PagingFiles | Where-Object { $_ -and ([string]$_).Trim() } | ForEach-Object { ([string]$_).Trim() })\n    if (($readBack -join '|') -ne ($newPaging -join '|')) { throw 'Read-back mismatch after writing the paging file list' }\n    New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value 0 -PropertyType DWord -Force | Out-Null\n    $check = [int](Get-ItemProperty -LiteralPath $mm).AutomaticManagedPagefile\n    if ($check -ne 0) { throw 'Read-back mismatch after writing the automatic management switch' }\n    Write-Result $true ''\n} catch {\n    $message = $_.Exception.Message\n    # Roll back, to avoid leaving a state where \"automatic management is off but the paging file was not set\"\n    try {\n        if ($origPaging.Count -gt 0) {\n            Set-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -Value ([string[]]$origPaging) -Type MultiString\n        } else {\n            Remove-ItemProperty -LiteralPath $mm -Name 'PagingFiles' -ErrorAction SilentlyContinue\n        }\n        if ($hadAuto) {\n            New-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -Value $origAuto -PropertyType DWord -Force | Out-Null\n        } else {\n            Remove-ItemProperty -LiteralPath $mm -Name 'AutomaticManagedPagefile' -ErrorAction SilentlyContinue\n        }\n    } catch {}\n    Write-Result $false $message\n    exit 1\n}\n",
 "\n位置：": "\nLocation: ",
 "\n保存到：下载\\VODKA全量包\\": "\nSave to: 下载\\VODKA全量包\\",
 "\n修复报告：": "\nRepair report: ",
 "\n安装位置：": "\nInstallation location: ",
 "\n把 ZIP / 7Z / RAR 拖进页面或点“浏览”选择；部署时自动判断放置位置，旧文件先备份到 mods.bak-custom-<时间>。": "\nDrag the ZIP / 7Z / RAR onto the page or click \"Browse\" to select it; placement is detected automatically during deployment, and old files are first backed up to mods.bak-custom-<time>.",
 "\n放置方式：": "\nPlacement:",
 "\n旧文件备份：": "\nOld file backup: ",
 "\n本地运行 · 配置自动保存": "\nRuns locally · Settings saved automatically",
 "\n来源：": "\nSource: ",
 "\n桌面快捷方式：": "\nDesktop shortcut: ",
 "\n桌面快捷方式：创建失败，可查看日志手动创建": "\nDesktop shortcut: creation failed; check the log to create it manually",
 "\n检查报告：": "\nCheck report: ",
 "\n注意：原来的 xinput1_4.dll 不是 ViceHook 加载器，已备份后替换。": "\nNote: the original xinput1_4.dll was not the ViceHook loader; it was backed up and replaced.",
 "\n系统自动管理：": "\nManaged automatically by Windows: ",
 "\n覆盖到：": "\nOverwrite destination: ",
 "\n详细清单已写入日志和检查报告。": "\nDetailed list written to the log and check report.",
 "\n部署报告：": "\nDeployment report:",
 "\n附带：Chaos & Fun Pack 混沌插件": "\nIncludes: Chaos & Fun Pack chaos plugin",
 "\n（当前目录：": "\n(Current folder: ",
 "  处理建议：": "  Recommendation: ",
 "  已下载 ": "  Downloaded ",
 "  路径：": "  Path: ",
 " MB\n\n设置错误可能影响系统稳定性。原设置会先保存，重启后生效。是否继续？": " MB\n\nIncorrect settings may affect system stability. Your original settings will be saved first, and the change takes effect after a restart. Continue?",
 " MB / 最大 ": " MB / maximum ",
 " MB（右侧参考图：": " MB (reference image on the right: ",
 " MB）已选中，可直接点“备份并覆盖更新”。": " MB) is selected; you can click \"Back Up and Overwrite Update\" now.",
 " MB，最大 ": " MB, maximum ",
 " MB，最大值 ": " MB, maximum ",
 " MB，请重试或手动设置。": " MB; please retry or set it manually.",
 " MB，重启计算机后生效": " MB; takes effect after restarting the computer",
 " 下载驱动。": " download the driver.",
 " 不是有效目录。": " is not a valid folder.",
 " 与同名前缀的主程序）": " and the main executable with the same name prefix)",
 " 且 SHA256 一致，跳过下载：": " already exists with a matching SHA256; skipping download: ",
 " 个": " items",
 " 个 VODKA 全量包，已选最新版 ": " VODKA full package(s); selected the latest version ",
 " 个 VODKA 运行库文件缺失或校验不符，使用内置离线运行库包修复（仍不符时按当前清单联网补齐）……": " VODKA runtime library files are missing or failed verification; repairing with the built-in offline runtime package (downloading online per the current manifest if still mismatched)…",
 " 个。": " items.",
 " 个全量包，已选最新版；其他包所在文件夹：": " full package(s) in total, latest selected; the other packages are in folder: ",
 " 个到：": " files to: ",
 " 个包）": " packages)",
 " 个包，已选最新版）": " package(s); latest version selected)",
 " 个可选组件待处理。": " optional components need attention.",
 " 个将被覆盖的文件到：": " files to be overwritten to: ",
 " 个将被覆盖的旧文件到：": " files to be overwritten to: ",
 " 个放错位置或重复的 Kerosene 文件，部署时会移走": " misplaced or duplicate Kerosene file(s) will be moved away during deployment",
 " 个文件。": " files.",
 " 个文件与内置版本一致，未改动任何文件。\n\n呼出键：": " files match the built-in version; no files were changed.\n\nToggle key: ",
 " 个文件与内置版本一致，未改动任何文件。呼出键 ": " files already match the bundled version; no files were changed. Menu key: ",
 " 个文件与压缩包内容一致，已是最新，未改动任何文件。": " files match the archive contents and are already up to date; no files were changed.",
 " 个文件与压缩包内容一致，未改动任何文件。": " file(s) match the archive contents; no files were changed.",
 " 个文件与压缩包内容一致，未改动任何文件。\n\n部署报告：": " files match the archive contents; no files were changed.\n\nDeployment report: ",
 " 个文件（新增 ": " files (new: ",
 " 个文件）": " files)",
 " 个文件，新增 ": " files, added ",
 " 个版本。选择版本后点“下载并选中”（仍按同版本 SHA256SUMS.txt 校验）。": " version(s). After selecting a version, click \"Download and Select\" (still verified against the SHA256SUMS.txt for the same version).",
 " 个版本（来源 ": " versions (source ",
 " 个版本（来源：": " versions (source: ",
 " 个缺失项。\n": " missing item(s).\n",
 " 个缺失项：": " missing item(s): ",
 " 个重复/错位文件": " duplicate/misplaced files",
 " 个），已停止部署。": " files), deployment stopped.",
 " 个，上限 ": " items, limit ",
 " 中未找到同时包含 VODKA 主程序与启动器的目录（官方为 vodka.exe + vodka-launcher.exe；第三方分支为 <分支名>.exe + <分支名>-launcher.exe，例如 vodka-continued.exe + vodka-continued-launcher.exe）。": " does not contain a folder with both the VODKA main executable and launcher (official: vodka.exe + vodka-launcher.exe; third-party branches: <branch name>.exe + <branch name>-launcher.exe, e.g. vodka-continued.exe + vodka-continued-launcher.exe).",
 " 主程序缺失（": " main executable missing (",
 " 修复报告：": " Repair report: ",
 " 修改器部署报告": " mod menu deployment report",
 " 全量包": " full package",
 " 全量包……": " full package…",
 " 全量包：": " full package: ",
 " 具有无效 SHA256。": " has an invalid SHA256.",
 " 到 ": " to ",
 " 启动器刷新 Mods 列表即可。": " launcher and refresh the Mods list.",
 " 启动器刷新 Mods 列表并启用 MenyooDX12。": " launcher, refresh the Mods list and enable MenyooDX12.",
 " 启动器点 Play 进游戏。": " launcher and click Play to enter the game.",
 " 启动器缺失（": " launcher is missing (",
 " 启动器进游戏即可。": " launcher and enter the game.",
 " 呼出。\n部署报告：": " to open the menu.\nDeployment report: ",
 " 呼出菜单；备注：": " to open the menu; note: ",
 " 备份：": "  Backup: ",
 " 失败（HRESULT 0x": " failed (HRESULT 0x",
 " 字节）": " bytes)",
 " 安装包下载完成，Microsoft 数字签名校验通过。": " installer download complete; Microsoft digital signature verified.",
 " 安装包未通过 Microsoft 数字签名校验，已停止执行": " installer failed Microsoft digital signature verification; execution stopped",
 " 安装程序退出码：": " installer exit code: ",
 " 官方安装包已缓存且数字签名有效：": " official installer is cached and its digital signature is valid: ",
 " 官方安装包：": " official installer: ",
 " 未解析到 New-RuntimeFile 文件。": " did not resolve to a New-RuntimeFile file.",
 " 次尝试；已完成的组件会跳过下载。": " attempt(s); completed components will skip downloading.",
 " 步未完成": " incomplete",
 " 步未完成：": " not completed: ",
 " 步进行中": " in progress",
 " 步：": ": ",
 " 版）到：": " edition) to: ",
 " 的 Mods 页可启用/停用 MenyooDX12；Kerosene 由根目录 xinput1_4.dll 加载，不受 Mods 开关控制": "'s Mods page can enable/disable MenyooDX12; Kerosene is loaded by xinput1_4.dll in the root folder and is not controlled by the Mods toggle",
 " 的文件 ": " file ",
 " 的校验值，已取消下载。": "'s checksum; download canceled.",
 " 的校验文件：": "'s checksum file: ",
 " 盘 · ": " drive · ",
 " 盘 初始 ": " drive, initial ",
 " 盘分页文件不是 ": " drive page file is not ",
 " 目录：": " folder: ",
 " 磁盘": " drive",
 " 秒上限，已提前结束；已找到的包仍会列出。": "-second limit and ended early; packages found so far will still be listed.",
 " 程序文件存在": " program file exists",
 " 缺失：准备安装 ": " is missing: preparing to install ",
 " 缺少 Label，无法可靠检查运行库。": " is missing a Label, so runtime libraries cannot be checked reliably.",
 " 自动安装未完成：": " automatic installation did not finish: ",
 " 软件更新报告": " Software Update Report",
 " 项 / 可选 ": " items / optional ",
 " 项必需检查正常。": " required checks passed.",
 " 项必需检查正常，仍有必需组件缺失或校验失败。": " required checks passed, but required components are still missing or failed verification.",
 " 项必需项需处理（见下方列表与修复报告）。": " required items need attention (see the list below and the repair report).",
 " 项必需项需处理，请按修复报告的建议手动处理。": " required item(s) need attention. Please follow the recommendations in the repair report to handle them manually.",
 " 项见修复报告": " items; see the repair report",
 " 项需处理（见修复报告）。": " item(s) need attention (see the repair report).",
 " 项）：": " items):",
 " 项，仍有 ": " items, still ",
 " 项，必需项全部通过，仍有 ": " items; all required items passed, with ",
 " 项，必需项全部通过；仍有 ": " items, all required items passed; there are still ",
 " 项，运行库检查全部通过。": " items, all runtime library checks passed.",
 "- 无": "- None",
 "- 无需修复（检查已全部通过）": "- No repair needed (all checks passed)",
 "- 无，全部通过。": "- None, all passed.",
 "0. 桌面快捷方式与软件更新报告\n每次运行本软件（目录版 EXE）会自动在桌面生成/更新固定同名的“VODKA 一键部署助手.lnk”快捷方式（指向当前运行的程序，描述带版本号）；以后运行更新的版本会自动覆盖旧快捷方式指向新版，并清理桌面旧版本号的部署助手快捷方式。页面最上方“软件更新报告”卡片显示本软件最近更新内容，点“生成并打开软件更新报告”会生成报告文件并打开，报告保存在 %LOCALAPPDATA%\\VodkaDeployer\\reports\\软件更新报告-v版本号.txt。\n\n1. 准备 VODKA 官方全量包\n软件启动后自动扫描所有本地磁盘（桌面、下载、文档及各盘文件夹），找到多个全量包时按版本号自动选用最新版；也可点“扫描全量包”重新扫描或手动选择文件夹。文件名或所在文件夹带版本号均可（如 vodka-win64-v0.9.2.zip、VODKA-v0.9.2\\vodka-win64.zip），不使用源码包、运行库包或单独 Setup 安装器。已检测到原 VODKA 目录时，安装目标默认直接使用原目录，保留 mods、配置等额外文件；没有检测到原目录时，安装目标默认放在最新全量包所在文件夹（本体文件夹），不再放到桌面。\n\n2. 内置离线运行库\n已内置 Ling 制作的 VODKA 0.9.0 一键运行库包，自动安装必选及全部可选组件，无需另行选择工具。安装器会在复制前后校验 SHA256，相同文件跳过，不同旧文件先备份。内置副本另按 0.9.2 官方清单补齐 7 个许可文本；若与当前 VODKA 官方必需清单仍有差异，再联网执行 get-runtimes.ps1 补齐。\n\n3. NVIDIA 自动化边界\n着色器缓存通过 NVIDIA 官方 NVAPI 直接设置并回读验证。驱动状态优先通过 NVIDIA App 官方本地接口查询；其公开接口不支持自动安装驱动，只有检测到新版驱动时才打开 NVIDIA App 驱动页（会先出现黑底只有 NVIDIA 图标的加载画面，属 NVIDIA App 自身启动画面，稍等进入即可；无更新时不会弹窗），安装后点击继续。不会把打开页面误报为更新完成。\n\n4. 打开启动器与检查\n四步流程的每一步右上角都有“单独执行”按钮：可以只解压全量包、只安装运行库、只做 NVIDIA 优化、或只打开启动器并检查，按需单独执行；也可以直接点“开始一键部署”一次跑完四步。一键部署时会先检查安装目标/本体文件夹里是否已有解压好的 VODKA 目录（vodka.exe + vodka-launcher.exe）：有且版本不早于最新全量包时直接跳过第 1 步解压，从第 2 步继续；若全量包版本更新则仍会解压新版。解压时如果压缩包内没有顶层文件夹，软件会自动建立专用文件夹（如 VODKA-v0.9.2-vodka-win64），启动器文件不会散落在目标目录里；目标是原 VODKA 目录时直接覆盖原目录。解压并安装运行库后，软件在桌面创建带版本号的“VODKA 启动器”快捷方式，并只打开 VODKA 启动器（不会自动启动游戏）；随后按包内官方清单检查必需文件及 SHA256，同时检查 VC++、WebView2、DirectX 和 PowerShell，报告缺失与校验不符项。\n\n5. VODKA 更新与虚拟内存\nVODKA 更新先备份被覆盖文件，不删除存档、配置或缓存。更新页拖入或选择已有的官方 / Vodka Continued 等分支全量包后点“备份并覆盖更新”；右上角“最新更新内容报告在这里”按钮可跳转到作者的抖音主页。虚拟内存页提供与右侧参考图对应的常用档位（8G 内存 8192 / 12288、16G 内存 16384 / 24576、32G 内存 32768 / 49152），点档位只会填入初始大小和最大值，仍需点击“应用设置”确认。修改需要管理员授权，原设置保存在本软件报告目录，重启后生效；“高级系统设置”会请求管理员授权后打开 Windows 的“系统属性 → 高级”窗口。\n\n6. 修改器部署（Menyoo / Kerosene / 自带压缩包）— 官方 VODKA 与 Vodka Continued 等分支通用\n在“修改器部署”页先选择要装的修改器，再确认 VODKA 目录与对应选项，点击右上角部署按钮。页面会自动定位并识别分支（官方版或如 Vodka Continued：vodka-continued.exe + vodka-continued-launcher.exe），修改器部署、运行中拦截、主程序保护、旧文件备份与 SHA256 校验全部按当前分支处理。\nMenyoo DX12 v4.1.0：可选完整版 / 单人修改器 / 联机合作与 Chaos 插件，只写入 mods\\ 目录（MenyooDX12.dll + menyooStuff\\），不改 dxgi.dll / version.dll / 游戏本体；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>。部署后在 VODKA / Vodka Continued 启动器刷新 Mods 列表并启用 MenyooDX12，进游戏按 F4 呼出。\nKerosene 0.14.5-alpha（备注：可以无限死眼）：写入 xinput1_4.dll（VODKA 根目录，ViceHook 加载器）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）；被覆盖或移走的旧文件先备份到 Kerosene-backup\\<时间>\\，不动 Menyoo 的文件和你的设置、书签。VODKA / Vodka Continued 启动器的 Mods 开关无法开关 Kerosene（由根目录 xinput1_4.dll 启动加载），不想用时把 xinput1_4.dll 改名即可。两个修改器默认都用 F4 呼出，同时安装可能互相干扰，建议只保留一个或改键。\n\n自带修改器压缩包：在“修改器部署”页最右侧选择“自带修改器压缩包”，把别人的 ZIP / 7Z / RAR 拖进页面（或点“浏览”选择），确认 VODKA 目录后点“部署自定义压缩包”。自动判断规则：压缩包里有 mods\\ 文件夹 → 按原结构部署到 VODKA 根目录（mods\\... 进 mods，根目录加载器留在根目录）；没有 mods\\ 文件夹的散文件或带包装文件夹 → 放进 mods\\<压缩包名>\\ 专用文件夹。也可手动选择“VODKA 根目录”或“mods\\<压缩包名>\\ 专用文件夹”。被覆盖的旧文件先备份到 mods.bak-custom-<时间>\\，内容一致自动跳过，写入后逐文件校验 SHA256；拒绝覆盖任何分支的主程序/启动器（vodka.exe / vodka-launcher.exe / vodka-continued.exe / vodka-continued-launcher.exe 等）。\n\n7. 运行库检查与一键修复（官方与 Vodka Continued 等分支通用）\n“运行库检查”页启动后会自动检索 VODKA 启动器目录，流程与“一键部署”寻找文件夹完全一样：扫描所有磁盘找最新全量包 → 最新包所在文件夹里已解压的 VODKA 目录 → 启动器配置 / 桌面与开始菜单快捷方式 / 非系统盘 3 层定位；也可点“自动查找 VODKA 目录”重试或手动浏览。检查按当前目录所属分支的 scripts\\get-runtimes.ps1 清单逐项核验文件与 SHA256，并检查对应分支的主程序/启动器、VC++ 2015-2022 x64/x86、WebView2、DirectX 与 PowerShell。\n点“一键修复”后：VODKA 目录内缺失或校验不符的运行库文件用内置离线运行库包重装并逐个校验 SHA256（当前清单仍有差异时联网按官方脚本补齐）；VC++ x64/x86、WebView2 缺失时下载微软官方安装包、核验 Microsoft 数字签名后静默安装（会弹出管理员授权 UAC）；DirectX / PowerShell / 主程序 / 启动器缺失会自动修复不了，在修复报告里给出处理建议。修复结束自动复检并弹出结果，修复报告保存在 %LOCALAPPDATA%\\VodkaDeployer\\logs\\运行库一键修复-<时间>.txt。\n\n安全提示\n只使用 VODKA 官方发布包，并核对其官方 SHA256。驱动更新期间不要强制关机。修改器仅用于单人/合作模式，请勿在公开战局使用。": "0. Desktop Shortcut and Software Update Report\nEach time you run this software (the folder-version EXE), it automatically creates/updates a desktop shortcut with the fixed name \"VODKA 一键部署助手.lnk\" (pointing to the currently running program, with the version number in its description); running a newer version later automatically repoints the old shortcut to the new version and removes old-version Deployment Assistant shortcuts from the desktop. The \"Software Update Report\" card at the very top of the page shows this software's recent changes. Clicking \"Generate and Open Software Update Report\" generates and opens the report file, which is saved to %LOCALAPPDATA%\\VodkaDeployer\\reports\\软件更新报告-v版本号.txt.\n\n1. Prepare the Official VODKA Full Package\nOn startup, the software automatically scans all local drives (Desktop, Downloads, Documents, and folders on each drive). If multiple full packages are found, the latest version is selected automatically; you can also click \"Scan for Full Packages\" to rescan or select a folder manually. The version number may be in the filename or its containing folder (e.g. vodka-win64-v0.9.2.zip, VODKA-v0.9.2\\vodka-win64.zip). Source packages, runtime packages, and standalone Setup installers are not used. If an existing VODKA folder is detected, it is used directly as the installation target by default, preserving extra files such as mods and configuration; if no existing folder is detected, the installation target defaults to the folder containing the latest full package (the main game folder), not the Desktop.\n\n2. Built-in Offline Runtime Libraries\nLing's VODKA 0.9.0 one-click runtime package is built in and automatically installs the required and all optional components, with no need to select tools separately. The installer verifies SHA256 before and after copying; identical files are skipped, and differing old files are backed up first. The built-in copy also includes 7 license texts added from the official 0.9.2 manifest; if it still differs from the current official VODKA required manifest, get-runtimes.ps1 is run online to fill in the gaps.\n\n3. NVIDIA Automation Boundaries\nThe shader cache is set directly through NVIDIA's official NVAPI and verified by reading it back. Driver status is queried first through the NVIDIA App's official local interface; its public interface does not support automatic driver installation, so the NVIDIA App driver page is opened only when a newer driver is detected (a black loading screen with only the NVIDIA logo appears first — that is the NVIDIA App's own startup screen, just wait for it to load; no window pops up when there is no update). Click Continue after installing. Opening the page is never misreported as a completed update.\n\n4. Open the Launcher and Check\nEach of the four steps has a \"Run This Step Only\" button in its top-right corner: you can extract only the full package, install only the runtime libraries, apply only the NVIDIA optimizations, or only open the launcher and check, as needed; or click \"Start One-Click Deployment\" to run all four steps at once. During one-click deployment, the software first checks whether the installation target / main game folder already contains an extracted VODKA folder (vodka.exe + vodka-launcher.exe): if it does and its version is not older than the latest full package, Step 1 (extraction) is skipped and deployment continues from Step 2; if the full package is newer, the new version is still extracted. If the archive has no top-level folder, the software automatically creates a dedicated folder (e.g. VODKA-v0.9.2-vodka-win64) so launcher files are not scattered in the target folder; if the target is the existing VODKA folder, it is overwritten directly. After extraction and runtime installation, the software creates a versioned \"VODKA 启动器\" shortcut on the Desktop and opens only the VODKA launcher (it does not start the game automatically); it then checks the required files and their SHA256 against the official manifest in the package, and also checks VC++, WebView2, DirectX, and PowerShell, reporting anything missing or failing verification.\n\n5. VODKA Updates and Virtual Memory\nVODKA updates back up overwritten files first and do not delete saves, configuration, or caches. On the Update page, drop in or select an existing full package (official / Vodka Continued and other branches), then click \"Back Up and Overwrite to Update\"; the \"Latest Update Report Here\" button in the top-right corner jumps to the author's Douyin profile. The Virtual Memory page provides common presets matching the reference image on the right (8G RAM: 8192 / 12288, 16G RAM: 16384 / 24576, 32G RAM: 32768 / 49152). Clicking a preset only fills in the initial size and maximum size; you still need to click \"Apply Settings\" to confirm. Changes require administrator authorization, the original settings are saved in this software's report folder, and they take effect after a restart; \"Advanced System Settings\" requests administrator authorization and then opens the Windows \"System Properties → Advanced\" window.\n\n6. Mod Menu Deployment (Menyoo / Kerosene / Your Own Archive) — Works with Official VODKA and Branches such as Vodka Continued\nOn the \"Mod Menu Deployment\" page, first select the mod menu to install, then confirm the VODKA folder and the relevant options, and click the Deploy button in the top-right corner. The page automatically locates and identifies the branch (official version, or e.g. Vodka Continued: vodka-continued.exe + vodka-continued-launcher.exe), and mod menu deployment, running-process interception, main executable protection, old-file backup, and SHA256 verification are all handled according to the current branch.\nMenyoo DX12 v4.1.0: choose the Full version / Single-player mod menu / Online co-op and Chaos plugins. It writes only to the mods\\ folder (MenyooDX12.dll + menyooStuff\\), without modifying dxgi.dll / version.dll / the game itself; overwritten old files are first backed up to mods.bak-menyoo-<time>. After deployment, refresh the Mods list in the VODKA / Vodka Continued launcher, enable MenyooDX12, and press F4 in-game to open it.\nKerosene 0.14.5-alpha (note: unlimited Dead Eye): writes xinput1_4.dll (VODKA root folder, the ViceHook loader) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\ (245 files in total); overwritten or moved old files are first backed up to Kerosene-backup\\<time>\\, without touching Menyoo's files or your settings and bookmarks. The Mods toggle in the VODKA / Vodka Continued launcher cannot enable or disable Kerosene (it is loaded at startup by xinput1_4.dll in the root folder); to stop using it, simply rename xinput1_4.dll. Both mod menus open with F4 by default and may interfere with each other if installed together, so keep only one or change the key binding.\n\nYour own mod menu archive: on the \"Mod Menu Deployment\" page, select \"Your Own Mod Menu Archive\" on the far right, drag someone else's ZIP / 7Z / RAR into the page (or click \"Browse\" to select it), confirm the VODKA folder, and click \"Deploy Custom Archive\". Automatic rules: if the archive contains a mods\\ folder → deploy to the VODKA root folder preserving the original structure (mods\\... goes into mods, root-folder loaders stay in the root); loose files with no mods\\ folder, or files in a wrapper folder → placed in a dedicated mods\\<archive name>\\ folder. You can also manually choose \"VODKA Root Folder\" or \"Dedicated mods\\<archive name>\\ Folder\". Overwritten old files are first backed up to mods.bak-custom-<time>\\, identical content is skipped automatically, and SHA256 is verified file by file after writing; overwriting any branch's main executable/launcher (vodka.exe / vodka-launcher.exe / vodka-continued.exe / vodka-continued-launcher.exe, etc.) is refused.\n\n7. Runtime Check and One-Click Repair (Works with Official VODKA and Branches such as Vodka Continued)\nAfter startup, the \"Runtime Check\" page automatically searches for the VODKA launcher folder, using exactly the same process as \"One-Click Deployment\" folder search: scan all drives for the latest full package → the extracted VODKA folder in the latest package's folder → launcher configuration / Desktop and Start Menu shortcuts / 3-level search on non-system drives; you can also click \"Find VODKA Folder Automatically\" to retry or browse manually. The check verifies files and SHA256 item by item against the scripts\\get-runtimes.ps1 manifest for the branch the current folder belongs to, and checks that branch's main executable/launcher, VC++ 2015-2022 x64/x86, WebView2, DirectX, and PowerShell.\nAfter clicking \"One-Click Repair\": missing or verification-failing runtime files in the VODKA folder are reinstalled from the built-in offline runtime package and verified one by one with SHA256 (if the current manifest still differs, the official script is used online to fill in the gaps); if VC++ x64/x86 or WebView2 is missing, the official Microsoft installer is downloaded, its Microsoft digital signature is verified, and it is installed silently (an administrator UAC prompt will appear); missing DirectX / PowerShell / main executable / launcher cannot be repaired automatically, and handling suggestions are given in the repair report. When repair finishes, the check runs again automatically and the result pops up; the repair report is saved to %LOCALAPPDATA%\\VodkaDeployer\\logs\\运行库一键修复-<时间>.txt.\n\nSafety Notes\nUse only official VODKA release packages and verify their official SHA256. Do not force-shutdown during a driver update. Mod menus are for single-player/co-op modes only; do not use them in public sessions.",
 "16G 内存": "16 GB RAM",
 "245 个文件": "245 files",
 "32G 内存": "32 GB RAM",
 "7z 解压完成：": "7z extraction complete: ",
 "7z.exe 解压 RAR 失败（退出码 ": "7z.exe failed to extract the RAR (exit code ",
 "8G 内存": "8 GB RAM",
 "Chaos 插件：": "Chaos plugin: ",
 "F6 传送到路点 · Ctrl+F7 热重载配置 / 语言 / 脚本": "F6 teleports to waypoint · Ctrl+F7 hot-reloads configuration / language / scripts",
 "GeForce Experience 启动失败：": "GeForce Experience failed to start: ",
 "Kerosene 0.14.5-alpha  ·  可以无限死眼": "Kerosene 0.14.5-alpha  ·  Unlimited Dead Eye",
 "Kerosene 0.14.5-alpha：剧情模式离线菜单，备注：可以无限死眼": "Kerosene 0.14.5-alpha: Story Mode offline menu, note: unlimited Dead Eye is available",
 "Kerosene · 一键装进 VODKA": "Kerosene · One-click install into VODKA",
 "Kerosene 修改器部署完成": "Kerosene mod menu deployment complete",
 "Kerosene 已是最新": "Kerosene is already up to date",
 "Kerosene 部署完成": "Kerosene Deployment Complete",
 "Kerosene 部署：开始比对、备份、写入并校验": "Kerosene deployment: starting comparison, backup, writing, and verification",
 "Kerosene：已安装 v": "Kerosene: Installed v",
 "Kerosene：未安装": "Kerosene: Not installed",
 "Menyoo DX12 v4.1.0  ·  刷车带预览图 / 简体中文": "Menyoo DX12 v4.1.0  ·  Vehicle spawning with preview images / Simplified Chinese",
 "Menyoo DX12 v4.1.0：刷车带预览图、简体中文界面，装入 VODKA 的 mods 文件夹": "Menyoo DX12 v4.1.0: vehicle spawner with preview images and a Simplified Chinese interface, installed into VODKA's mods folder",
 "Menyoo DX12 · 一键装进 VODKA": "Menyoo DX12 · One-Click Install into VODKA",
 "Menyoo 修改器部署完成": "Menyoo Mod Menu Deployment Complete",
 "Menyoo 已是最新": "Menyoo is already up to date",
 "Menyoo 部署：开始比对、备份、写入并校验": "Menyoo deployment: starting comparison, backup, writing, and verification",
 "Menyoo：已安装": "Menyoo: Installed",
 "Menyoo：未安装": "Menyoo: Not Installed",
 "NVAPI 仅支持 Windows NVIDIA 驱动环境。": "NVAPI is only supported in a Windows NVIDIA driver environment.",
 "NVAPI 状态码 ": "NVAPI status code ",
 "NVIDIA App MCP 未返回 structuredContent。": "NVIDIA App MCP did not return structuredContent.",
 "NVIDIA App 启动后未出现主窗口（可能卡在启动画面）": "NVIDIA App did not show its main window after starting (it may be stuck on the splash screen)",
 "NVIDIA App 启动失败：": "Failed to launch NVIDIA App: ",
 "NVIDIA App 驱动页跳转失败": "Failed to open the NVIDIA App drivers page",
 "NVIDIA 优化": "NVIDIA Optimization",
 "NVIDIA 优化步骤只在检测到新版驱动时才打开 NVIDIA App，并说明黑底 NVIDIA 图标窗口是它自己的启动加载画面。": "The NVIDIA optimization step only opens NVIDIA App when a new driver is detected, and explains that the window with the NVIDIA icon on a black background is its own startup loading screen.",
 "NVIDIA 驱动不支持所需 NVAPI 接口：": "NVIDIA driver does not support the required NVAPI interface: ",
 "PowerShell 退出码 ": "PowerShell exit code ",
 "RAR 无法快速预检，将在开始更新时校验。": "RAR cannot be pre-checked quickly; it will be verified when the update starts.",
 "RAR 解压完成：": "RAR extraction complete: ",
 "SHA256 不匹配：实际 ": "SHA256 mismatch: actual ",
 "SHA256 校验失败：期望 ": "SHA256 verification failed: expected ",
 "SHA256SUMS.txt 中没有 ": "SHA256SUMS.txt does not contain ",
 "SSE 响应没有 JSON 数据": "The SSE response contains no JSON data",
 "Shader Cache 设置已保存，但重新读取验证未通过；请检查 NVIDIA 驱动配置。": "Shader Cache setting saved, but read-back verification failed; please check the NVIDIA driver configuration.",
 "Shell 打开网页失败：": "Shell failed to open the webpage: ",
 "VC++ 2015-2022 x64 运行库": "VC++ 2015-2022 x64 Runtime Libraries",
 "VC++ 2015-2022 x86 运行库": "VC++ 2015-2022 x86 runtime library",
 "VODKA 一键部署助手": "VODKA One-Click Deployment Assistant",
 "VODKA 一键部署助手.lnk": "VODKA 一键部署助手.lnk",
 "VODKA 一键部署教程": "VODKA One-Click Deployment Tutorial",
 "VODKA 主程序或启动器缺失：请打开“总览与部署”重新解压全量包，或用“VODKA 更新”覆盖更新后再检查（修改器与存档不会被动）。": "VODKA main executable or launcher is missing: open \"Overview & Deployment\" to re-extract the full package, or use \"VODKA Update\" to overwrite-update, then check again (mod menus and saves will not be touched).",
 "VODKA 全量包 (*.zip *.7z *.rar)": "VODKA Full Package (*.zip *.7z *.rar)",
 "VODKA 全量包预检未通过：": "VODKA full package pre-check failed: ",
 "VODKA 压缩包不存在：": "VODKA archive does not exist: ",
 "VODKA 启动器": "VODKA launcher",
 "VODKA 启动器 v": "VODKA Launcher v",
 "VODKA 启动器.lnk": "VODKA 启动器.lnk",
 "VODKA 启动器版本：v": "VODKA launcher version: v",
 "VODKA 官方版": "VODKA (official)",
 "VODKA 已选择更新包：": "VODKA update package selected: ",
 "VODKA 更新": "VODKA Update",
 "VODKA 更新失败：": "VODKA update failed: ",
 "VODKA 更新完成": "VODKA update complete",
 "VODKA 更新工具": "VODKA Update Tool",
 "VODKA 更新工具教程": "VODKA Update Tool Tutorial",
 "VODKA 更新未完成": "VODKA Update Incomplete",
 "VODKA 更新：开始校验、备份并覆盖": "VODKA update: starting verification, backup, and overwrite",
 "VODKA 根目录（保持压缩包内结构）": "VODKA root folder (keep the structure inside the archive)",
 "VODKA 根目录：保持压缩包内目录结构": "VODKA Root: Preserve the folder structure inside the archive",
 "VODKA 目录": "VODKA Folder",
 "VODKA 目录不存在：": "VODKA folder does not exist: ",
 "VODKA 目录：": "VODKA folder: ",
 "VODKA 覆盖更新完成，额外用户文件均已保留。": "VODKA overwrite update complete; all extra user files have been kept.",
 "VODKA 运行库一键修复报告": "VODKA Runtime Libraries One-Click Repair Report",
 "VODKA 运行库与系统环境检查报告": "VODKA Runtime and System Environment Check Report",
 "VODKA 运行库文件修复未全部完成：": "VODKA runtime file repair did not fully complete: ",
 "VODKA全量包": "VODKA全量包",
 "VODKA运行库检查报告.txt": "VODKA运行库检查报告.txt",
 "Windows PowerShell 缺失：请在“Windows 功能”中启用 Windows PowerShell，或修复系统组件。": "Windows PowerShell is missing: enable Windows PowerShell in \"Windows Features\", or repair the system components.",
 "Windows 返回了无法识别的虚拟内存设置。": "Windows returned unrecognized virtual memory settings.",
 "ZIP 解压完成：": "ZIP extraction complete: ",
 "\\ 专用文件夹": "\\ dedicated folder",
 "\\pagefile.sys\n初始 ": "\\pagefile.sys\nInitial: ",
 "\\，下载后按 SHA256SUMS.txt 校验。\n\n是否继续？": "\\, then verify it against SHA256SUMS.txt after downloading.\n\nContinue?",
 "] 检查未通过：": "] check failed: ",
 "] 检查通过：": "] Check passed: ",
 "get-runtimes.ps1 的组件清单括号不完整。": "The component list parentheses in get-runtimes.ps1 are incomplete.",
 "mods 已存在但不是文件夹：": "mods already exists but is not a folder: ",
 "mods 文件夹模式：刷车带预览图、简体中文界面；旧文件先备份，重复部署自动跳过": "mods folder mode: vehicle spawning with preview images, Simplified Chinese interface; old files are backed up first, and repeat deployments are skipped automatically",
 "mods 目录不存在，已新建": "mods folder did not exist; created it",
 "mods 目录是链接或联接点，已停止写入：": "mods folder is a link or junction; writing stopped: ",
 "mods\\<压缩包名>\\ 专用文件夹": "mods\\<archive name>\\ dedicated folder",
 "mods\\mods 里的重复副本": "Duplicate copy in mods\\mods",
 "nvidia-smi 未返回 GPU 信息": "nvidia-smi did not return GPU information",
 "vodka 一键部署助手": "vodka one-click deployment assistant",
 "vodka一键部署助手": "vodka一键部署助手",
 "vodka整合": "vodka整合",
 "xinput1_4.dll 被同名文件夹占用，已停止部署：": "xinput1_4.dll is occupied by a folder with the same name; deployment stopped: ",
 "xinput1_4.dll：已有 ViceHook 加载器，部署会补齐其余文件": "xinput1_4.dll: ViceHook loader already present; deployment will add the remaining files",
 "xinput1_4.dll：已有其他模组/加载器的文件，部署时会先备份再替换": "xinput1_4.dll: a file from another mod/loader already exists; it will be backed up before being replaced during deployment",
 "“安装目标目录”与“全量包文件夹”改为始终为同一个目录：改任意一个另一个立即同步，扫描/选择全量包后两者一起切到最新全量包所在文件夹。": "\"Installation target folder\" and \"full package folder\" are now always the same folder: changing either one syncs the other immediately, and after scanning for or selecting a full package, both switch together to the folder containing the latest full package.",
 "“运行库检查”页升级为“运行库检查与修复”：新增“一键修复”按钮——VODKA 目录内运行库文件缺失/校验不符时用内置离线运行库包重装并逐个校验 SHA256（清单仍不符时联网按官方清单补齐）；VC++ 2015-2022 x64/x86、WebView2 缺失时下载微软官方安装包、核验数字签名后静默安装（弹 UAC）；DirectX/主程序/启动器/PowerShell 缺失在报告中给出处理建议；修复后自动复检并生成修复报告（%LOCALAPPDATA%\\VodkaDeployer\\logs\\运行库一键修复-<时间>.txt）。": "The \"Runtime Libraries Check\" page is now \"Runtime Libraries Check & Repair\": added a \"One-Click Repair\" button — if runtime files in the VODKA folder are missing or fail verification, it reinstalls them from the built-in offline runtime package and verifies each SHA256 (if the manifest still doesn't match, it downloads the missing files online per the official manifest); if VC++ 2015-2022 x64/x86 or WebView2 is missing, it downloads the official Microsoft installer, verifies its digital signature, then installs silently (UAC prompt); missing DirectX/main executable/launcher/PowerShell are covered with advice in the report; after repair it rechecks automatically and generates a repair report (%LOCALAPPDATA%\\VodkaDeployer\\logs\\运行库一键修复-<time>.txt).",
 "“运行库检查”页新增“自动查找 VODKA 目录”，启动后自动检索，流程与“一键部署”寻找文件夹完全一致：扫描所有磁盘最新全量包 → 最新包所在文件夹里已解压的 VODKA 目录 → 启动器配置/桌面与开始菜单快捷方式/非系统盘 3 层；不再需要手动填目录。": "The \"Runtime Libraries Check\" page now has \"Automatically Find VODKA Folder\", which searches automatically on startup using exactly the same process as folder-finding in \"One-Click Deployment\": scan all drives for the latest full package → the extracted VODKA folder in the folder containing the latest package → launcher config / desktop and Start menu shortcuts / non-system drives, in three tiers; you no longer need to enter the folder manually.",
 "……其余 ": "…and ",
 "…。已删除下载文件，请重试或到官网手动下载。": "…. The downloaded file has been deleted; please try again or download manually from the official website.",
 "…，实际 ": "…, actual ",
 "　备注：": "　Note: ",
 "。\n部署报告：": ".\nDeployment report: ",
 "。呼出键 ": ". Toggle key: ",
 "。点“下载并选中”会下载到“下载\\VODKA全量包\\版本号\\”并校验 SHA256。": ". Clicking \"Download and Select\" downloads to \"下载\\VODKA全量包\\版本号\\\" and verifies SHA256.",
 "。详见“运行库检查”页。": ". See the \"Runtime Check\" page for details.",
 "。请使用 vodka-win64 或第三方分支的 ZIP / 7Z / RAR 全量包。": ". Please use a ZIP / 7Z / RAR full package for vodka-win64 or a third-party branch.",
 "。请手动在浏览器打开 ": ". Please manually open this in your browser: ",
 "一、本版本更新内容": "1. What's New in This Version",
 "一键修复": "One-Click Repair",
 "一键修复失败：": "One-Click Repair failed: ",
 "一键修复完成": "One-Click Repair Complete",
 "一键修复完成，仍有待处理项": "One-Click Repair complete, but some items still need attention",
 "一键修复完成：共修复 ": "One-Click Repair complete: fixed ",
 "一键修复完成：已修复 ": "One-Click Repair complete: repaired ",
 "一键修复未完成": "One-Click Repair incomplete",
 "一键修复未完成：": "One-Click Repair did not complete: ",
 "一键修复未改动任何项目：仍有 ": "One-Click Repair did not change anything: there are still ",
 "一键修复未能改动任何项目：仍有 ": "One-Click Repair could not change any items: still ",
 "一键修复没有执行完成：\n\n": "One-Click Repair did not finish:\n\n",
 "一键修复运行库": "One-Click Runtime Library Repair",
 "一键安装与部署": "One-Click Install & Deploy",
 "一键运行库工具不存在：": "One-click runtime tool does not exist: ",
 "一键运行库工具仅支持 .exe、.bat、.cmd 或 .ps1。": "The one-click runtime tool only supports .exe, .bat, .cmd, or .ps1.",
 "一键运行库工具执行失败（退出码 ": "The one-click runtime tool failed (exit code ",
 "一键部署": "One-Click Deployment",
 "一键部署助手": "One-Click Deployment Assistant",
 "一键部署页和“VODKA 更新工具”页各新增“使用教程”按钮：点一下用本机默认播放器直接播放内置教程视频（一键部署教程、更新工具保姆级图解），离线可用，不依赖网络或本地固定路径。": "The One-Click Deployment page and the \"VODKA Update Tool\" page each now have a \"Tutorial\" button: click it to play the built-in tutorial video directly in your default local player (the one-click deployment tutorial and the step-by-step illustrated update tool guide). It works offline and does not depend on a network connection or a fixed local path.",
 "三、报告保存位置": "3. Where Reports Are Saved",
 "下载全量包失败": "Failed to Download Full Package",
 "下载失败：": "Download failed: ",
 "下载完成并校验通过": "Download complete and verification passed",
 "下载完成并通过 SHA256 校验：": "Download complete and SHA256 verified: ",
 "下载并选中": "Download and Select",
 "下载并静默安装 ": "Download and silently install ",
 "下载的文件异常（体积过小）": "The downloaded file is abnormal (too small)",
 "不再启动 NVIDIA App（部分电脑上它自身会报 Failed to load URL https://nvfile/... ERR_NAME_NOT_RESOLVED (-105)）；驱动需要更新时直接在打开的官方页面下载安装。": "NVIDIA App is no longer launched (on some PCs it itself reports Failed to load URL https://nvfile/... ERR_NAME_NOT_RESOLVED (-105)); if the driver needs updating, download and install it directly from the official page that opens.",
 "不支持的 Menyoo 安装模式：": "Unsupported Menyoo installation mode: ",
 "不支持的压缩包格式：": "Unsupported archive format: ",
 "不是 VODKA 目录": "Not a VODKA folder",
 "不检查驱动更新，直接打开 NVIDIA App 驱动页": "Don't check for driver updates; open the NVIDIA App driver page directly",
 "也可以直接从下方官网版本列表下载并自动选中": "Or download directly from the official website version list below and have it selected automatically",
 "二、历史版本摘要": "II. Summary of Previous Versions",
 "仅 Windows 支持注册表检查": "Registry checks are only supported on Windows",
 "仅必需组件（可选组件已跳过）": "Required components only (optional components skipped)",
 "仅读取到本机版本，未能查询官方推荐版本": "Only local version read; could not query official recommended version",
 "仍不检查驱动更新、不弹确认框；找不到或启动失败时依次回退 GeForce Experience、默认浏览器 NVIDIA 官方驱动下载页。": "Still does not check for driver updates or show a confirmation dialog; if not found or launch fails, it falls back in order to GeForce Experience and the official NVIDIA driver download page in the default browser.",
 "仍保留多路径查找 NVIDIA App；本机没装或启动失败时依次回退 GeForce Experience、默认浏览器 NVIDIA 官方驱动下载页。": "Multiple paths are still tried to find NVIDIA App; if it is not installed on this PC or fails to launch, it falls back in order to GeForce Experience, then to the NVIDIA official driver download page in the default browser.",
 "仍需处理（必需 ": "Still needs attention (required ",
 "仍需处理：": "Still needs attention: ",
 "从官网下载全量包": "Download Full Package from Official Website",
 "从官网获取全量包": "Get the full package from the official website",
 "任务仍在运行": "Task Still Running",
 "位置：mods\\MenyooDX12.dll + mods\\menyooStuff\\": "Location: mods\\MenyooDX12.dll + mods\\menyooStuff\\",
 "位置：xinput1_4.dll（根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\": "Location: xinput1_4.dll (root folder) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\",
 "作者 / 抖音：凌霜镜": "Author / Douyin: 凌霜镜",
 "左下角作者署名改大加粗，一眼能看清。": "The author credit in the bottom-left corner is now larger and bold.",
 "修复启动器打不开（清会话锁）": "Fix Launcher Won't Open (Clear Session Lock)",
 "运行库检查页新增「修复启动器打不开（清会话锁）」：关游戏后再开启动器提示“会话正在使用中”时，一键结束残留进程并清理会话锁，不用重启电脑。": "Added \"Fix Launcher Won't Open (Clear Session Lock)\" on the Runtime page: if the launcher says the session is in use after closing the game, one click ends leftover processes and clears the session lock, no reboot needed.",
 "移除更新工具的「从官网获取全量包」：官网已停，更新改为拖入或选择已有的官方 / Vodka Continued 等分支全量包。": "Removed \"Get Full Package from Official Website\" from the update tool: the official website is gone, so updates now use a full package you drop in or select (official / Vodka Continued and other branches).",
 "拖入或选择已有的全量包（官方 / Vodka Continued 等分支）；备份后覆盖原有启动器，并显示通俗版更新内容。": "Drop in or select an existing full package (official / Vodka Continued and other branches); it backs up then overwrites the existing launcher and shows the update notes in plain language.",
 "支持官方与 Vodka Continued 等分支全量包（ZIP / 7Z / RAR）": "Supports full packages from official VODKA and branches such as Vodka Continued (ZIP / 7Z / RAR)",
 "尚未选择全量包：把全量包拖到上方，或点“选择全量安装包”。": "No full package selected yet: drop one above, or click \"Select Full Package\".",
 "请先拖入或选择一个全量包。": "Please drop in or select a full package first.",
 "官方版与 Vodka Continued 并存时再加一道保险：启动器配置两种写法都认，部署目标与启动器当前使用的安装不一致时先弹窗警告确认，不再静默装错目录；Menyoo 载荷里的打包残留日志 plugins.log 不再部署。": "Extra safeguard when official VODKA and Vodka Continued coexist: both launcher-config layouts are recognized, and deploying to a folder that differs from the install the launcher currently uses now asks for confirmation first instead of silently installing to the wrong folder. The leftover packaging log plugins.log in the Menyoo payload is no longer deployed.",
 "作者 / 抖音：凌霜镜\nVERSION  ": "Author / Douyin: 凌霜镜\nVERSION  ",
 "作者 / 抖音：凌霜镜\n您的支持，是这个工具持续更新的动力": "Author / Douyin: 凌霜镜\nYour support keeps this tool updated",
 "使用内置离线运行库包修复了 VODKA 目录运行库文件（并逐文件校验 SHA256）": "Repaired the VODKA folder runtime library files using the built-in offline runtime package (verified each file's SHA256)",
 "使用教程": "How to Use",
 "使用最新版全量包：": "Using latest full package: ",
 "使用说明": "User Guide",
 "便携版": "Portable Edition",
 "保存 NVIDIA 配置": "Save NVIDIA Settings",
 "保存后未找到快捷方式文件": "Shortcut file not found after saving",
 "保护：拒绝覆盖 VODKA 主程序/启动器（包括第三方分支），不删除其他修改器或存档；建议先关闭 VODKA。": "Protection: refuses to overwrite the VODKA main executable/launcher (including third-party branches) and does not delete other mod menus or saves; closing VODKA first is recommended.",
 "保留 1.5.3 起的自动桌面快捷方式、1.5.2 起 NVIDIA App 仅在有新版驱动时打开、1.5.1 虚拟内存数字显示修复。": "Retains automatic desktop shortcuts from 1.5.3, NVIDIA App opening only when a newer driver is available from 1.5.2, and the virtual memory number display fix from 1.5.1.",
 "修复": "Repair",
 "修复 VODKA 运行库文件": "Repair VODKA Runtime Files",
 "修复“VODKA 更新工具”：拖入整合包后点“备份并覆盖更新”没反应——更新中途失败（如压缩包不是官方全量包、VODKA 未退出、RAR 缺 7z、目录冲突）现在会弹窗写明具体原因，不再静默恢复按钮、只写日志。": "Fixed the \"VODKA Update Tool\": clicking \"Back Up and Overwrite to Update\" after dropping in a package did nothing. If an update now fails midway (for example, the archive is not an official full package, VODKA is still running, RAR is missing 7z, or there is a folder conflict), a dialog explains the specific reason instead of silently re-enabling the button and only writing to the log.",
 "修复前：": "Before repair: ",
 "修复后完整检查明细：": "Full check details after repair: ",
 "修复后：": "After repair: ",
 "修复在别人电脑上 NVIDIA 打不开：不再写死 C 盘默认路径，改为自动在注册表、常见目录、所有固定盘查找 NVIDIA App；启动失败还会尝试 GeForce Experience。": "Fixed NVIDIA not opening on other people's PCs: no longer hardcodes the default C: drive path; it now searches the registry, common folders, and all fixed drives for NVIDIA App, and falls back to GeForce Experience if launching fails.",
 "修复完成": "Repair Complete",
 "修复完成，仍有待处理项": "Repair complete, but some items still need attention",
 "修复桌面快捷方式图标变成空白文档：写入快捷方式时把“图标路径,0”整串当路径传给系统，导致“VODKA 一键部署助手.lnk”和更新后生成的“VODKA 启动器.lnk”显示文档图标；现在正确显示紫色 V（部署助手）与橙色 V（启动器）图标。": "Fixed desktop shortcut icons turning into blank documents: when writing shortcuts, the whole \"icon path,0\" string was passed to the system as a path, causing \"VODKA 一键部署助手.lnk\" and the \"VODKA 启动器.lnk\" generated after updates to show a document icon; they now correctly show the purple V (Deployment Assistant) and orange V (launcher) icons.",
 "修复第 3 步打开 NVIDIA App 后停在黑屏启动画面（窗口标题 Nvidia Application）：改为两步法——先不带参数启动 NVIDIA App，等主窗口出现后再发送 --url-route=/nvapp/drivers，NVIDIA App 会直接切到“驱动程序”页面。": "Fixed Step 3 opening NVIDIA App and getting stuck on a black splash screen (window title: Nvidia Application): now uses a two-step approach — first launches NVIDIA App with no arguments, waits for the main window, then sends --url-route=/nvapp/drivers, and NVIDIA App switches directly to the \"Drivers\" page.",
 "修复缺失或校验不符的运行库文件：先用内置离线运行库包重装并校验 SHA256，必要时联网按当前清单补齐；VC++ / WebView2 缺失时下载微软官方安装包并静默安装": "Repair missing or mismatched runtime library files: first reinstall using the built-in offline runtime package and verify SHA256, completing them online from the current manifest if needed; if VC++ / WebView2 is missing, download the official Microsoft installer and install silently",
 "修复虚拟内存页“初始大小 / 最大值”数字显示成乱码，改为加粗大字号并去掉内部内边距。": "Fixed garbled numbers for \"Initial size / Maximum size\" on the virtual memory page; they are now shown in bold, larger type with internal padding removed.",
 "修改器压缩包": "Mod Menu Archive",
 "修改器压缩包 (*.zip *.7z *.rar)": "Mod menu archive (*.zip *.7z *.rar)",
 "修改器压缩包不存在：": "Mod menu archive does not exist: ",
 "修改器的比对、备份、写入和 SHA256 校验过程会显示在这里。": "The mod menu comparison, backup, writing, and SHA256 verification process will be shown here.",
 "修改器部署": "Mod Menu Deployment",
 "修改器部署（Menyoo DX12 / Kerosene / 自带修改器压缩包）全面兼容 Vodka Continued 等第三方分支，不再局限于官方 VODKA：自动识别并显示分支（如“Vodka Continued（vodka-continued.exe + vodka-continued-launcher.exe）”），目录定位、运行中拦截、主程序保护、备份、SHA256 校验、部署报告与界面提示都按分支处理；分支版提示在对应启动器的 Mods 页启用 MenyooDX12、Kerosene 由根目录 xinput1_4.dll 加载不受 Mods 开关控制。": "Mod menu deployment (Menyoo DX12 / Kerosene / custom mod menu archives) is now fully compatible with third-party forks such as Vodka Continued, not just official VODKA: the fork is detected and shown automatically (for example, \"Vodka Continued (vodka-continued.exe + vodka-continued-launcher.exe)\"), and folder location, running-process blocking, main executable protection, backups, SHA256 verification, deployment reports, and UI prompts are all handled per fork. Fork users are prompted to enable MenyooDX12 on the Mods page of the corresponding launcher, while Kerosene is loaded by xinput1_4.dll in the root folder and is not controlled by the Mods toggle.",
 "修改器：Kerosene 0.14.5-alpha（剧情模式离线菜单）": "Mod Menu: Kerosene 0.14.5-alpha (Story Mode offline menu)",
 "修改器：Menyoo DX12 v4.1.0（原作者 joeplenty）": "Mod menu: Menyoo DX12 v4.1.0 (original author joeplenty)",
 "修改虚拟内存，等待管理员授权": "Changing virtual memory; waiting for administrator approval",
 "修正驱动页路由：原 --url-route=/drivers 冷启动会被当成文件路径，出现 nvfile ERR_NAME_NOT_RESOLVED 并卡黑屏；/nvapp/drivers 才是 NVIDIA App 的驱动页路由。NVIDIA App 已在运行时直接发送跳转并前置显示。": "Fixed the driver page route: the old --url-route=/drivers cold start was treated as a file path, causing an nvfile ERR_NAME_NOT_RESOLVED error and a stuck black screen; /nvapp/drivers is the actual NVIDIA App driver page route. If NVIDIA App is already running, the jump is sent directly and the window is brought to the front.",
 "全部 ": "All ",
 "全量包下载完成": "Full Package Download Complete",
 "全量包文件夹": "Full package folder",
 "全量包验证通过：": "Full package verification passed: ",
 "共找到 ": "Found ",
 "关闭": "Close",
 "其他版本：": "Other versions: ",
 "内存": "Memory",
 "内置 Kerosene 修改器载荷缺失，请重新获取完整软件。": "Built-in Kerosene mod menu payload is missing. Please obtain the complete app again.",
 "内置 Kerosene 载荷不完整：缺少 ": "The built-in Kerosene payload is incomplete: missing ",
 "内置 Kerosene 载荷不完整：缺少 mods\\Kerosene 数据目录。": "Built-in Kerosene payload incomplete: missing mods\\Kerosene data folder.",
 "内置 Kerosene 载荷校验失败，请重新获取完整软件。": "Built-in Kerosene payload verification failed. Please obtain the complete app again.",
 "内置 Menyoo 修改器载荷缺失，请重新获取完整软件。": "Built-in Menyoo mod menu payload is missing. Please obtain the complete app again.",
 "内置 Menyoo 载荷不完整：缺少 ": "Built-in Menyoo payload is incomplete: missing ",
 "内置 Menyoo 载荷不完整：缺少 Chaos & Fun Pack 插件。": "Built-in Menyoo payload is incomplete: Chaos & Fun Pack plugin is missing.",
 "内置 Menyoo 载荷不完整：缺少 menyooStuff。": "Built-in Menyoo payload is incomplete: menyooStuff is missing.",
 "内置 Menyoo 载荷校验失败，请重新获取完整软件。": "Built-in Menyoo payload verification failed. Please obtain the complete app again.",
 "内置包与当前 VODKA 官方必需清单仍有差异，将联网补齐或更新。": "Built-in package still differs from the current official VODKA required manifest; will complete or update online.",
 "内置包未找到，将使用官方在线安装脚本": "Built-in package not found; the official online install script will be used",
 "内置离线安装包\n自动安装全部组件": "Built-in offline installers\nInstalls all components automatically",
 "内置离线运行库安装器执行完成。": "Built-in offline runtime installer finished.",
 "内置离线运行库资源缺失。请重新获取完整软件，不要只复制 EXE 的壳文件。": "Built-in offline runtime resources are missing. Please obtain the complete app again; do not copy only the EXE shell file.",
 "内置载荷就绪：Kerosene ": "Built-in payload ready: Kerosene ",
 "内置载荷就绪：Menyoo DX12 v": "Bundled payload ready: Menyoo DX12 v",
 "内置运行库包不完整：未唯一定位安装脚本和 manifest.json。": "The bundled runtime package is incomplete: could not uniquely locate the install script and manifest.json.",
 "内置运行库已匹配当前 VODKA 官方必需清单，无需联网下载。": "The built-in runtime libraries match the current official VODKA required manifest; no online download needed.",
 "内部清单解析位置无效": "Invalid internal manifest parsing position",
 "写入 ": "Writing ",
 "写入 Kerosene 文件": "Write Kerosene files",
 "写入修改器文件": "Writing Mod Menu Files",
 "写入后 SHA256 校验失败：": "SHA256 verification failed after writing: ",
 "写入后校验失败：": "Post-write verification failed: ",
 "写入后校验失败：mods\\Kerosene\\version.txt 不一致。": "Post-write verification failed: mods\\Kerosene\\version.txt does not match.",
 "写入：xinput1_4.dll（VODKA 根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）": "Writes: xinput1_4.dll (VODKA root folder) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\ (245 files total)",
 "写入：xinput1_4.dll（VODKA 根目录，ViceHook 加载器）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（数据、主题、简体中文等语言包）。\n被覆盖或移走的旧文件先备份到 <VODKA>\\Kerosene-backup\\<时间>\\；内容一致的文件自动跳过；不动 Menyoo 的文件和你已有的设置、书签。": "Writes: xinput1_4.dll (VODKA root, ViceHook loader) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\ (data, themes, Simplified Chinese and other language packs).\nOld files that are overwritten or moved are first backed up to <VODKA>\\Kerosene-backup\\<time>\\; identical files are skipped automatically; Menyoo files and your existing settings and bookmarks are left untouched.",
 "准备中": "Preparing",
 "准备就绪": "Ready",
 "准备部署": "Preparing to Deploy",
 "分支提示：": "Fork note: ",
 "创建 NVIDIA DRS 会话": "Create NVIDIA DRS session",
 "创建 ShellLink 对象": "Create ShellLink object",
 "创建桌面快捷方式失败：": "Failed to create desktop shortcut: ",
 "初始化 NVAPI": "Initialize NVAPI",
 "初始大小": "Initial Size",
 "初始大小 ": "Initial size: ",
 "初始大小不能大于最大值。": "Initial size cannot be larger than the maximum size.",
 "别人丢给你一个修改器 ZIP/7Z/RAR，选好后自动判断放置位置并部署进 VODKA": "If someone gives you a mod menu ZIP/7Z/RAR, select it and its placement is detected automatically and deployed into VODKA",
 "别人给你的修改器压缩包（ZIP / 7Z / RAR）；也可以直接把文件拖进本页面。": "A mod menu archive someone gave you (ZIP / 7Z / RAR); you can also drag the file directly onto this page.",
 "剧情模式菜单，备注：可以无限死眼；旧文件先备份到 Kerosene-backup，重复部署自动跳过": "Story Mode menu. Note: unlimited Dead Eye; old files are backed up to Kerosene-backup first, and repeat deployments are skipped automatically",
 "功能导航": "Navigation",
 "加载 NVIDIA 配置": "Load NVIDIA profile",
 "加载：VODKA / Vodka Continued 启动器的 Mods 开关对 Kerosene 无效（由根目录 xinput1_4.dll 启动 ViceHook）；不想用把 xinput1_4.dll 改名": "Loading: the Mods toggle in the VODKA / Vodka Continued launcher has no effect on Kerosene (ViceHook is started by xinput1_4.dll in the root folder); if you don't want to use it, rename xinput1_4.dll",
 "单人修改器：Trainer": "Single-player mod menu: Trainer",
 "单人修改器：只安装 Trainer 组件，文件更少。": "Single-player mod menu: installs only the Trainer component, with fewer files.",
 "单独执行": "Run This Step Only",
 "单独执行第 1 步：解压全量包": "Run Step 1 Only: Extract Full Package",
 "单独执行第 2 步：安装内置离线运行库": "Run Step 2 Only: Install Built-in Offline Runtime Libraries",
 "单独执行第 3 步：NVIDIA 优化": "Run Step 3 Only: NVIDIA Optimization",
 "单独执行第 4 步：打开 VODKA 启动器并检查运行库": "Run Step 4 Only: Open the VODKA Launcher and Check Runtime Libraries",
 "单独检查当前运行库": "Check Current Runtime Libraries Only",
 "卸载：删 xinput1_4.dll、mods\\ViceHook.dll、mods\\Kerosene.asi、mods\\Kerosene\\": "Uninstall: delete xinput1_4.dll, mods\\ViceHook.dll, mods\\Kerosene.asi, mods\\Kerosene\\",
 "卸载：删除 mods\\MenyooDX12.dll 和 mods\\menyooStuff\\": "Uninstall: delete mods\\MenyooDX12.dll and mods\\menyooStuff\\",
 "压缩包不存在": "Archive Does Not Exist",
 "压缩包内文件与目录冲突：": "File/folder conflict inside archive: ",
 "压缩包内文件过多（": "Too many files in the archive (",
 "压缩包包含不允许的文件链接：": "The archive contains a disallowed file link: ",
 "压缩包包含不允许的目录链接：": "Archive contains a disallowed directory link: ",
 "压缩包包含不允许的符号链接：": "Archive contains a disallowed symbolic link: ",
 "压缩包包含不安全的绝对路径：": "Archive contains an unsafe absolute path: ",
 "压缩包包含会覆盖 VODKA 主程序的文件（": "The archive contains a file that would overwrite the VODKA main executable (",
 "压缩包包含无效的空路径。": "The archive contains an invalid empty path.",
 "压缩包包含路径穿越或无效路径：": "The archive contains a path traversal or invalid path: ",
 "压缩包原结构（mods 文件夹 → VODKA\\mods，根目录文件 → VODKA）": "Archive's original structure (mods folder → VODKA\\mods, root files → VODKA)",
 "压缩包已损坏或不是有效的 ZIP 文件。": "The archive is corrupted or is not a valid ZIP file.",
 "压缩包无法读取（可能损坏、未下载完或已加密）：": "The archive cannot be read (it may be corrupted, an incomplete download, or encrypted): ",
 "压缩包是空的，或者里面没有可部署的文件。": "The archive is empty, or it contains no deployable files.",
 "压缩包解压后超过 2 GB，已停止部署。": "Archive exceeds 2 GB after extraction; deployment stopped.",
 "压缩包里没有同一层同时包含 VODKA 主程序与启动器的目录：官方包需要 vodka.exe + vodka-launcher.exe；第三方分支需要 <分支名>.exe + <分支名>-launcher.exe（例如 vodka-continued.exe + vodka-continued-launcher.exe）。": "The archive does not contain a folder where the VODKA main executable and launcher are at the same level: the official package needs vodka.exe + vodka-launcher.exe; a third-party fork needs <fork-name>.exe + <fork-name>-launcher.exe (for example vodka-continued.exe + vodka-continued-launcher.exe).",
 "压缩包：": "Archive: ",
 "原启动器目录": "Original launcher folder",
 "发现 ": "Found ",
 "只写入 <VODKA>\\mods\\：MenyooDX12.dll + menyooStuff\\（配置、8 国语言含简体中文、807 张预览图卡）。\n被覆盖的旧文件先移到 mods.bak-menyoo-<时间>；内容一致的文件自动跳过；不删除你额外加进 menyooStuff 的存档、截图和自建脚本。": "Only writes to <VODKA>\\mods\\: MenyooDX12.dll + menyooStuff\\ (configuration, 8 languages including Simplified Chinese, and 807 preview image cards).\nOld files being overwritten are first moved to mods.bak-menyoo-<time>; identical files are skipped automatically; saves, screenshots, and custom scripts you added to menyooStuff are not deleted.",
 "只执行第 ": "Run only Step ",
 "只支持 ZIP / 7Z / RAR 格式的修改器压缩包。": "Only ZIP / 7Z / RAR mod menu archives are supported.",
 "可以无限死眼": "Unlimited Dead Eye",
 "可选": "Optional",
 "可选未装": "Optional, not installed",
 "可选组件提示（不影响必需检查通过）：": "Optional component notes (do not affect the required check passing): ",
 "可选组件，未纳入本次检查": "Optional component, not included in this check",
 "同时检查可选组件（DLSS RR、Late Warp、INT8）": "Also check optional components (DLSS RR, Late Warp, INT8)",
 "否": "No",
 "否（当前使用手动设置的分页文件）": "No (currently using a manually configured page file)",
 "启动后会自动扫描所有磁盘，查找最新的 VODKA 全量包": "On startup, all disks are scanned automatically for the latest VODKA full package",
 "启动器配置 / 快捷方式 / 非系统盘定位到的已安装 VODKA 目录": "Installed VODKA folder located via launcher config / shortcut / non-system drives",
 "呼出键 F4": "Menu key: F4",
 "呼出键：": "Toggle key: ",
 "呼出键：F4 · F3 纯净录制 · F2 幽灵视角 · F11 穿墙 · F12 第一人称 · F1 Spooner": "Menu key: F4 · F3 clean recording · F2 ghost view · F11 noclip · F12 first person · F1 Spooner",
 "呼出键：F4（游戏内 Settings 或 menyooConfig.ini 可改）": "Menu key: F4 (can be changed in the in-game Settings or menyooConfig.ini)",
 "命令执行失败（退出码 ": "Command failed (exit code ",
 "命令退出码 ": "Command exit code ",
 "四步就绪，直接开玩": "Ready in four steps — jump straight in",
 "在 ": "in ",
 "在 NVIDIA App 官方接口不可用（旧版 App、接口被关闭或查询失败）的电脑上，不再静默跳过驱动检查，而是打开驱动页并提示手动查看更新。": "On PCs where the official NVIDIA App interface is unavailable (old App version, interface disabled, or query failed), the driver check is no longer skipped silently; instead, the driver page opens with a prompt to check for updates manually.",
 "在桌面创建 VODKA 启动器快捷方式": "Create a VODKA launcher shortcut on the desktop",
 "备份 ": "Backing up ",
 "备份并覆盖更新": "Back Up and Update (Overwrite)",
 "备份并覆盖更新没有执行完成：\n\n": "Backup and overwrite update did not finish:\n\n",
 "备份旧文件": "Back up old files",
 "备份：被覆盖的旧文件先移到 mods.bak-custom-<时间>\\，内容一致自动跳过；写入后逐文件校验 SHA256。": "Backup: overwritten old files are first moved to mods.bak-custom-<time>\\, identical content is skipped automatically; SHA256 is verified file by file after writing.",
 "备注：": "Note: ",
 "备注：可以无限死眼": "Note: Unlimited Dead Eye",
 "失败": "Failed",
 "失败：": "Failed: ",
 "如果对方电脑没装 NVIDIA App / GeForce Experience，自动改用默认浏览器打开 NVIDIA 官方驱动下载页，不再报错卡住。": "If the other PC does not have NVIDIA App / GeForce Experience installed, the NVIDIA official driver download page is opened in the default browser instead, so it no longer errors out and gets stuck.",
 "始终与“全量包文件夹”保持同一个目录：把全量包解压/部署到全量包所在文件夹（本体文件夹），保留压缩包、mods、配置等文件。": "Always the same folder as the \"full package folder\": the full package is extracted/deployed into the folder containing it (the main folder), keeping the archive, mods, configuration, and other files.",
 "存在校验不一致文件": "Files with verification mismatches found",
 "安装 ": "Installing ",
 "安装位置：": "Install location: ",
 "安装内容与热键": "Installation Contents and Hotkeys",
 "安装模式": "Installation Mode",
 "安装目录：": "Installation folder: ",
 "安装目标不再自动切到检测到的其它 VODKA 目录；解压/部署直接落在全量包所在文件夹（本体文件夹）。": "The install target no longer switches automatically to another detected VODKA folder; extraction/deployment goes directly into the folder containing the full package (the main folder).",
 "安装目标使用全量包所在文件夹（本体文件夹）：": "Installation target uses the folder containing the full package (game folder): ",
 "安装目标已被同名文件占用。": "The install target is already occupied by a file with the same name.",
 "安装目标目录": "Installation Target Folder",
 "安装目标：全量包所在文件夹（本体文件夹）": "Install target: the folder containing the full package (the main folder)",
 "安装程序返回退出码 ": "Installer returned exit code ",
 "安装运行库": "Install Runtime Libraries",
 "完整版：Trainer + Online Co-Op": "Full version: Trainer + Online Co-Op",
 "完整版：Trainer + Online Co-Op（推荐）": "Full Version: Trainer + Online Co-Op (Recommended)",
 "完整版：同时安装修改器（Trainer）与联机合作（Online Co-Op）组件，推荐。": "Full version: installs both the mod menu (Trainer) and Online Co-Op components. Recommended.",
 "官方来源均无响应": "No response from any official source",
 "官方来源：vodka.build · git.vodka.build · 官方镜像（下载后按 SHA256SUMS.txt 校验）": "Official sources: vodka.build · git.vodka.build · official mirror (verify against SHA256SUMS.txt after downloading)",
 "官网": "Official Website",
 "官网当前无法访问，已改用": "The official website is currently unreachable; switched to ",
 "导出完成": "Export Complete",
 "导出检查报告": "Export Check Report",
 "导出运行库检查报告": "Export runtime check report",
 "将下载：": "Will download: ",
 "将使用：": "Will use: ",
 "将恢复 Windows 自动管理所有盘符的分页文件。原设置会先保存，重启后生效。是否继续？": "This will restore Windows automatically managing the page file for all drives. The current settings will be saved first and take effect after a restart. Continue?",
 "将把 Kerosene ": "Kerosene ",
 "将把 Menyoo DX12 v": "Will deploy Menyoo DX12 v",
 "将把最新全量包解压到全量包所在文件夹（本体文件夹）：\n": "The latest full package will be extracted to the folder containing it (the main folder):\n",
 "将把自定义修改器压缩包部署到：\n": "The custom mod menu archive will be deployed to:\n",
 "将检查并修复以下目录的运行库：\n": "Runtime libraries in the following folder will be checked and repaired:\n",
 "尚未检查": "Not checked yet",
 "尚未选择修改器压缩包": "No mod menu archive selected yet",
 "尚未选择安装包": "No installer selected yet",
 "左侧档位与这张参考图的数值一一对应，点档位只会填入数值；具体数值请按实际需求选择。": "The presets on the left match the values in this reference image one-to-one; clicking a preset only fills in the values. Choose the values based on your actual needs.",
 "已下载并校验 SHA256：\n": "Downloaded and SHA256-verified:\n",
 "已为启动器建立专用文件夹：": "Created a dedicated folder for the launcher: ",
 "已从官网获取 ": "Fetched from the official website: ",
 "已保存：": "Saved: ",
 "已修复项目（": "Items repaired (",
 "已内置 · VODKA 0.9.0 离线安装包（必选 + 全部可选）": "Built-in · VODKA 0.9.0 offline installer (required + all optional)",
 "已在桌面创建快捷方式（VODKA 启动器 v": "Created a desktop shortcut (VODKA Launcher v",
 "已在桌面覆盖快捷方式（VODKA 启动器 v": "Overwrote the desktop shortcut (VODKA Launcher v",
 "智能检测已确认启动器当前目录，桌面快捷方式已覆盖更新：": "Smart detection confirmed the launcher folder; desktop shortcut updated: ",
 "修复后桌面快捷方式已覆盖更新：": "Desktop shortcut updated after repair: ",
 "桌面快捷方式更新失败：": "Failed to update desktop shortcut: ",
 "目标 ": "target ",
 "工作目录 ": "working folder ",
 "（刚部署的最新全量包目录）": " (the just-deployed latest package folder)",
 "已备份 ": "Backed up ",
 "已备份将被覆盖的旧文件 ": "Backed up old files that will be overwritten ",
 "已安装 ": "Installed ",
 "已安装，版本 ": "Installed, version ",
 "已完成": "Completed",
 "已定位 VODKA 启动器文件夹（": "Located VODKA launcher folder (",
 "已就绪": "Ready",
 "已恢复 Windows 自动管理分页文件，重启计算机后生效": "Restored Windows automatic page file management; takes effect after restarting the computer",
 "已打开 GeForce Experience“驱动程序”页": "Opened the GeForce Experience \"Drivers\" page",
 "已打开 NVIDIA App 驱动页": "Opened the NVIDIA App driver page",
 "已打开 VODKA 启动器 ": "Opened the VODKA launcher ",
 "已打开 VODKA 启动器（不会自动启动游戏），必需运行库检查通过。\n\n": "Opened the VODKA launcher (the game will not start automatically); required runtime libraries check passed.\n\n",
 "已打开 VODKA 启动器（不会自动启动游戏），检查发现 ": "Opened the VODKA launcher (the game will not start automatically); the check found ",
 "已执行的操作：": "Actions performed: ",
 "已扫描所有本地磁盘，仍未找到 VODKA 全量包。\n请确认已下载官方 vodka-win64 ZIP/7Z/RAR（文件名或所在文件夹带版本号），或手动选择全量包所在文件夹。": "Scanned all local drives and still did not find a VODKA full package.\nMake sure you have downloaded the official vodka-win64 ZIP/7Z/RAR (with the version number in the filename or its containing folder), or manually select the folder containing the full package.",
 "已扫描所有本地磁盘，未找到 VODKA 全量包。": "Scanned all local drives; no VODKA full package found.",
 "已扫描所有本地磁盘，未找到 VODKA 全量包。请放入官方 vodka-win64 ZIP/7Z/RAR，或第三方分支（如 vodka-continued）全量包。": "Scanned all local disks; no VODKA full package found. Please add an official vodka-win64 ZIP/7Z/RAR, or a full package from a third-party branch (such as vodka-continued).",
 "已扫描所有本地磁盘，未找到 VODKA 全量包，也没有找到已解压好的 VODKA 目录。请放入官方 vodka-win64 或第三方分支（如 vodka-continued）的 ZIP/7Z/RAR 全量包。": "Scanned all local drives; found neither a VODKA full package nor an extracted VODKA folder. Please provide the official vodka-win64 or a third-party fork (e.g. vodka-continued) ZIP/7Z/RAR full package.",
 "已找到全量包，但尚未解压出 VODKA 目录（请先运行一键部署/解压）": "Full package found, but VODKA folder not extracted yet (please run one-click deployment/extraction first)",
 "已找到最新全量包": "Latest Full Package Found",
 "已找到：": "Found: ",
 "已是最新": "Already up to date",
 "已是最新，无需改动": "Already up to date, no changes needed",
 "已是最新，未改动": "Already up to date, no changes made",
 "已更新到 ": "Updated to ",
 "已用浏览器打开 NVIDIA 官方驱动下载页（": "Opened the NVIDIA official driver download page in your browser (",
 "已直接打开 NVIDIA App 驱动页：": "Opened the NVIDIA App drivers page directly: ",
 "已移走": "Moved",
 "已经是最新，不需要改动任何文件。": "Already up to date; no files need to be changed.",
 "已自动定位 ": "Automatically located ",
 "已自动定位最新版：": "Latest version located automatically: ",
 "已获取 VODKA 版本列表：共 ": "Fetched the VODKA version list: ",
 "已识别：": "Identified: ",
 "已跳过": "Skipped",
 "已跳过第 1 步：使用已解压好的 VODKA 目录": "Skipped Step 1: using the already-extracted VODKA folder",
 "已选压缩包：": "Selected archive: ",
 "已选择 Kerosene 0.14.5-alpha（备注：可以无限死眼）：确认 VODKA 目录后，点击右上角“部署 Kerosene”。": "Selected Kerosene 0.14.5-alpha (note: unlimited Dead Eye): after confirming the VODKA folder, click \"Deploy Kerosene\" in the top-right corner.",
 "已选择 Menyoo DX12：选择 VODKA 目录和安装模式后，点击右上角“部署 Menyoo DX12”。": "Menyoo DX12 selected: after choosing the VODKA folder and installation mode, click \"Deploy Menyoo DX12\" in the top-right corner.",
 "已选择自定义修改器压缩包：": "Selected custom mod menu archive: ",
 "已选择自带修改器压缩包：把 ZIP / 7Z / RAR 拖进本页面或点“浏览”选择，确认 VODKA 目录后点击右上角“部署自定义压缩包”。": "Custom mod menu archive selected: drag a ZIP / 7Z / RAR into this page or click \"Browse\" to select one, confirm the VODKA folder, then click \"Deploy Custom Archive\" at the top right.",
 "已选择：": "Selected: ",
 "已部署 ": "Deployed ",
 "已附带可选 Chaos & Fun Pack 混沌插件。": "Optional Chaos & Fun Pack plugin included.",
 "常用档位（对应右侧参考图；点一下只填入数值，确认后再点“应用设置”）": "Common presets (matching the reference image on the right; clicking only fills in the values—confirm, then click \"Apply Settings\")",
 "应用设置": "Apply Settings",
 "开始一键修复运行库：": "Starting One-Click Repair for runtime libraries: ",
 "开始一键部署": "Start One-Click Deployment",
 "开始下载 ": "Starting download ",
 "开始检查": "Start Check",
 "开始检查运行库：": "Starting runtime libraries check: ",
 "开始部署 Kerosene ": "Starting Kerosene deployment ",
 "开始部署 Menyoo DX12 v": "Starting deployment of Menyoo DX12 v",
 "开始部署修改器": "Start Deploying Mod Menu",
 "当前分支：": "Current fork: ",
 "当前已选全量包：": "Currently selected full package: ",
 "当前没有设置分页文件": "No page file is currently set",
 "当前版本：v": "Current version: v",
 "当前状态：尚未选择 VODKA 目录": "Current status: no VODKA folder selected yet",
 "当前状态：该目录缺少 VODKA 主程序与启动器（官方或第三方分支成对文件）": "Current status: this folder is missing the VODKA main executable and launcher (the official or third-party fork pair)",
 "当前环境": "Current environment",
 "当前设置": "Current Settings",
 "微信赞赏": "WeChat Tip",
 "必需": "Required",
 "必需及可选组件": "Required and Optional Components",
 "必需项待处理清单：": "Required items needing attention:",
 "快捷：也可以直接把修改器压缩包拖进本页面，会自动切到自定义模式。": "Shortcut: you can also drag a mod menu archive directly onto this page to switch to custom mode automatically.",
 "总览与部署": "Overview & Deployment",
 "恢复系统管理": "Restore System Management",
 "所有功能均集成在此软件中": "All features are integrated into this app",
 "所有磁盘未找到 VODKA 全量包或已安装目录": "No VODKA full package or installed folder found on any drive",
 "所选目录不是 VODKA 目录（缺少主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe）：": "The selected folder is not a VODKA folder (missing the main executable and launcher, e.g. vodka.exe + vodka-launcher.exe or vodka-continued.exe + vodka-continued-launcher.exe): ",
 "所选目录不是 VODKA 目录（缺少主程序与启动器，如 vodka.exe + vodka-launcher.exe 或第三方分支对应文件）：": "The selected folder is not a VODKA folder (missing the main executable and launcher, such as vodka.exe + vodka-launcher.exe or the corresponding third-party fork files): ",
 "所选目录缺少 VODKA 主程序与启动器（官方或第三方分支成对文件），请重新选择 VODKA 安装目录。": "The selected folder is missing the VODKA main executable and launcher (the official or third-party fork file pair). Please select the VODKA installation folder again.",
 "打不开 NVIDIA 驱动页面：": "Cannot open NVIDIA drivers page: ",
 "打开 VODKA 启动器（不启动游戏）": "Open the VODKA launcher (without starting the game)",
 "打开启动器并检查": "Open Launcher and Check",
 "打开官网": "Open Official Website",
 "打开抖音主页查看最新更新内容报告\n": "Open the Douyin profile to view the latest update report\n",
 "打开报告目录": "Open Report Folder",
 "打开浏览器失败：": "Failed to open browser: ",
 "扫描全量包": "Scan for Full Packages",
 "扫描全量包、补齐运行库、优化 NVIDIA，并启动 VODKA 检查环境。": "Scan for the full package, complete the runtime libraries, optimize NVIDIA, and launch VODKA to check the environment.",
 "扫描全量包失败：": "Failed to scan for full package: ",
 "扫描失败，请重试": "Scan failed; please try again",
 "扫描完成：共找到 ": "Scan complete: found ",
 "扫描完成：所有本地磁盘均未找到 VODKA 全量包。": "Scan complete: no VODKA full package found on any local drive.",
 "扫描所有磁盘查找最新 VODKA 全量包": "Scan All Drives for Latest VODKA Full Package",
 "扫描所有磁盘查找最新全量包": "Scan All Disks for the Latest Full Package",
 "扫描时间达到 ": "Scan reached the ",
 "找不到 VODKA 启动器，无法创建快捷方式：": "Could not find the VODKA launcher, so the shortcut cannot be created: ",
 "找不到 VODKA 启动器：": "Could not find the VODKA launcher: ",
 "找不到 VODKA 安装目录：": "Could not find the VODKA installation folder: ",
 "找不到 VODKA 运行库脚本：": "VODKA runtime library script not found: ",
 "找不到 Windows PowerShell。": "Windows PowerShell not found.",
 "找不到 powershell.exe": "powershell.exe not found",
 "找不到修改器压缩包：\n": "Mod menu archive not found:\n",
 "找不到教程视频": "Tutorial video not found",
 "找不到运行库清单脚本：": "Runtime library manifest script not found: ",
 "找不到部署助手主程序，无法创建快捷方式：": "Could not find the Deployment Assistant main executable, so the shortcut cannot be created: ",
 "找不到高级系统设置程序：": "Advanced System Settings program not found: ",
 "找到的全量包（最新在前）：\n": "Full packages found (newest first):\n",
 "拖入 VODKA 最新全量安装包": "Drop the latest VODKA full package here",
 "拖入/选择分支包预检、解压到独立文件夹、一键部署四步、VODKA 更新工具备份覆盖、桌面快捷方式与打开启动器、运行库检查、修改器部署（Menyoo / Kerosene / 自定义压缩包）全部识别分支，并存时优先用分支启动器（如 vodka-continued-launcher.exe）。": "Branch packages are now recognized across drag-and-drop/selection pre-checks, extraction to a separate folder, the four one-click deployment steps, VODKA update tool backup/overwrite, desktop shortcuts and opening the launcher, runtime library checks, and mod menu deployment (Menyoo / Kerosene / custom archives); when multiple branches coexist, the branch launcher is preferred (e.g. vodka-continued-launcher.exe).",
 "拖入全量包，或从官网获取版本列表并选择版本下载；备份后覆盖原有启动器，并显示通俗版更新内容。": "Drag in a full package, or get the version list from the official website and select a version to download; the existing launcher is backed up and then overwritten, and plain-language update notes are shown.",
 "拖入或选择压缩包时立即预检：没有同一层 vodka.exe + vodka-launcher.exe 的全量包会被当场拒绝并提示，不会误选中。": "Pre-checks immediately when an archive is dragged in or selected: a full package without vodka.exe + vodka-launcher.exe at the same level is rejected on the spot with a prompt, so it will not be selected by mistake.",
 "指定文件夹": "Specified folder",
 "按当前 VODKA 包内官方清单逐项核验文件与 SHA256，并检查系统组件；缺失或校验不符可一键修复（官方与 Vodka Continued 等分支通用）。": "Verifies files and SHA256 values item by item against the official manifest in the current VODKA package and checks system components; missing or mismatched items can be fixed with One-Click Repair (works with official and Vodka Continued and other forks).",
 "按顺序自动执行，失败时停在现场并给出原因；也可点每步的“单独执行”只做其中一步": "Runs automatically in order and stops in place with the reason if something fails; you can also click \"Run This Step Only\" on any step to run just that step",
 "提示：VODKA / Vodka Continued 启动器的 Mods 开关无法开关 Kerosene（由根目录 xinput1_4.dll 加载 ViceHook）；不想用时把 VODKA 根目录的 xinput1_4.dll 改名即可。": "Note: The Mods toggle in the VODKA / Vodka Continued launcher cannot enable or disable Kerosene (ViceHook is loaded by xinput1_4.dll in the root folder); if you don't want it, rename xinput1_4.dll in the VODKA root folder.",
 "操作已完成": "Operation complete",
 "操作未完成": "Operation did not complete",
 "支付宝赞赏": "Support via Alipay",
 "支持 ZIP / 7Z / RAR（也可以直接把压缩包拖进本页面）；被覆盖的旧文件先备份到 mods.bak-custom-<时间>，内容一致自动跳过，写入后逐文件校验 SHA256；拒绝覆盖 VODKA 主程序/启动器（官方与第三方分支，如 vodka-continued.exe / vodka-continued-launcher.exe）。": "Supports ZIP / 7Z / RAR (you can also drag the archive directly onto this page); overwritten old files are first backed up to mods.bak-custom-<time>, identical content is skipped automatically, and SHA256 is verified file by file after writing; overwriting the VODKA main executable/launcher is refused (official and third-party forks, such as vodka-continued.exe / vodka-continued-launcher.exe).",
 "支持 ZIP / 7Z / RAR，也可以点击下方按钮选择": "Supports ZIP / 7Z / RAR, or click the button below to select",
 "支持第三方 VODKA 分支全量包与更新（如 vodka-continued 1.1.0-beta.2）：同一层有 <分支名>.exe + <分支名>-launcher.exe 即成对认可，不再只认 vodka.exe + vodka-launcher.exe。": "Supports full packages and updates from third-party VODKA forks (such as vodka-continued 1.1.0-beta.2): a matching <branch-name>.exe + <branch-name>-launcher.exe pair in the same folder is recognized, instead of only vodka.exe + vodka-launcher.exe.",
 "改为目录版（onedir），启动约 0.6 秒；修改器页新增“自带修改器压缩包”，四步流程可单独执行，更新页支持官网版本列表下载。": "Switched to a folder-based (onedir) build that starts in about 0.6 seconds; the mod menu page gained a \"Bundled Mod Menu Archive\" option, each of the four steps can be run separately, and the update page supports downloading from the official website's version list.",
 "改进": "Improvements",
 "放置方式": "Placement",
 "放置方式：": "Placement: ",
 "放进 mods\\<压缩包名>\\ 专用文件夹": "Put into a dedicated mods\\<archive-name>\\ folder",
 "放错位置的 Kerosene 文件": "Misplaced Kerosene files",
 "教程视频随完整便携包附带（_internal/assets/tutorials）；一键部署教程压缩为 1080p/30fps 控制体积，更新工具教程保留原片；找不到视频或默认播放器打不开时会弹窗说明。": "Tutorial videos are included with the complete portable package (_internal/assets/tutorials); the one-click deployment tutorial is compressed to 1080p/30fps to keep the size down, while the update tool tutorial keeps the original quality; if the video cannot be found or the default player cannot open it, a dialog will explain.",
 "数值无效": "Invalid value",
 "整理找到的全量包": "Organizing the full packages found",
 "文件不存在或已被移动：": "File does not exist or has been moved: ",
 "文件存在且 SHA256 校验通过": "File exists and SHA256 verification passed",
 "文件清单（前 30 个）：": "File list (first 30):",
 "文件缺失": "File missing",
 "文件：共 ": "Files: total ",
 "文本报告 (*.txt)": "Text Report (*.txt)",
 "新包未包含 CHANGELOG.md，暂无更新说明。": "The new package does not include CHANGELOG.md, so no release notes are available yet.",
 "新增": "Added",
 "新增“软件更新报告”卡片（使用说明页最上方）：显示本软件最近的更新内容，可一键生成并打开报告文件。": "Added a \"Software Update Report\" card (at the top of the Help page): it shows this app's recent changes and can generate and open the report file in one click.",
 "无": "None",
 "无扩展名": "No extension",
 "无法从官网获取版本": "Could not get versions from the official website",
 "无法从官网获取版本列表（": "Unable to get the version list from the official website (",
 "无法创建目录，与现有文件冲突：": "Cannot create folder; it conflicts with an existing file: ",
 "无法加载 nvapi64.dll；请确认已安装 NVIDIA 64 位驱动。": "Unable to load nvapi64.dll; please make sure the 64-bit NVIDIA driver is installed.",
 "无法启动管理员进程（Windows 错误 ": "Unable to start the administrator process (Windows error ",
 "无法备份原设置": "Unable to back up the current settings",
 "无法开始": "Cannot start",
 "无法打开高级系统设置": "Unable to Open Advanced System Settings",
 "无法播放教程视频": "Unable to play the tutorial video",
 "无法查询 NVIDIA 驱动：NVIDIA App 本地接口不可用，且找不到 nvidia-smi.exe。": "Unable to query the NVIDIA driver: the NVIDIA App local interface is unavailable, and nvidia-smi.exe was not found.",
 "无法生成软件更新报告：": "Unable to generate the software update report: ",
 "无法解压，文件与现有目录冲突：": "Cannot extract; file conflicts with the existing folder: ",
 "无法读取 NVIDIA 驱动状态：": "Unable to read NVIDIA driver status: ",
 "无法读取文件：": "Unable to read file: ",
 "无法读取管理员进程退出码。": "Unable to read the elevated process exit code.",
 "无需修复": "No Repair Needed",
 "旧文件备份：": "Old file backup: ",
 "时间：": "Time: ",
 "是": "Yes",
 "是（Windows 自动管理所有盘符的分页文件）": "Yes (Windows automatically manages the page file on all drives)",
 "显卡": "GPU",
 "更新前自动备份将被覆盖的文件；不删除存档、配置、缓存或任何额外文件。": "Files that will be overwritten are backed up automatically before updating; saves, settings, cache, and any extra files are not deleted.",
 "更新完成后的版本说明": "Release notes after the update completes",
 "更新成功后，这里会显示新版本更新内容。": "After a successful update, the new version's release notes will appear here.",
 "更新文件与现有目录冲突，未做任何修改：": "Update files conflict with the existing folder; no changes were made: ",
 "更新日志为空。": "The changelog is empty.",
 "更新目录与现有文件冲突，未做任何修改：": "The update folder conflicts with an existing file; no changes were made: ",
 "最大值": "Maximum",
 "最新全量包所在文件夹里已解压的 VODKA 目录：": "Extracted VODKA folder inside the folder containing the latest full package: ",
 "最新更新内容报告在这里 →": "The latest update report is here →",
 "最新版本没有详细更新说明。": "No detailed release notes for the latest version.",
 "最近更新（v": "Recent updates (v",
 "未找到 NVIDIA App": "NVIDIA App not found",
 "未找到 VODKA 全量包": "No VODKA Full Package Found",
 "未找到 VODKA 全量包（已扫描所有本地磁盘）": "No VODKA full package found (all local drives scanned)",
 "未找到 VODKA 目录": "VODKA folder not found",
 "未找到全量包，但检测到已解压好的 VODKA 目录：": "No full package found, but an already-extracted VODKA folder was detected: ",
 "未找到内置离线运行库包，改用 VODKA 官方在线安装脚本。": "Built-in offline runtime package not found; using VODKA's official online install script instead.",
 "未找到可用的 VODKA 安装目录，无法修复 VODKA 启动器快捷方式": "No usable VODKA installation folder found; cannot repair the VODKA launcher shortcut",
 "未检测到": "Not detected",
 "未检测到 Microsoft Edge WebView2 Runtime": "Microsoft Edge WebView2 Runtime not detected",
 "未知": "Unknown",
 "未知版本": "Unknown version",
 "未知错误": "Unknown error",
 "未能从运行库脚本解析任何组件。": "Could not parse any components from the runtime library script.",
 "未自动找到 VODKA 全量包：可点“扫描全量包”重试，或手动选择文件夹": "No VODKA full package found automatically: click \"Scan for Full Package\" to retry, or select a folder manually",
 "未自动找到 VODKA 启动器文件夹，请手动选择包含主程序与启动器（如 vodka.exe / vodka-continued.exe）的文件夹。": "Could not automatically find the VODKA launcher folder. Please manually select the folder containing the main executable and launcher (such as vodka.exe / vodka-continued.exe).",
 "未自动找到 VODKA 目录：可放入全量包后重试，或手动选择包含成对主程序与启动器的文件夹": "VODKA folder not found automatically: add a full package and try again, or manually select a folder containing a matching main executable and launcher pair",
 "未选中：": "Not selected: ",
 "本地已有 ": "Local copy exists: ",
 "本地已有同名文件但 SHA256 不一致，将重新下载。": "A local file with the same name exists but its SHA256 does not match; it will be downloaded again.",
 "本地文件已存在并通过校验": "Local file already exists and passed verification",
 "本机没有 NVIDIA App / GeForce Experience，已用默认浏览器打开 NVIDIA 官方驱动下载页：": "NVIDIA App / GeForce Experience was not found on this PC; opened the NVIDIA official driver download page in the default browser:",
 "本机没有 NVIDIA App，已打开 GeForce Experience：": "NVIDIA App is not installed on this PC; opened GeForce Experience: ",
 "本机缺少 7z 支持，无法预检，将在开始更新时校验。": "This PC lacks 7z support, so it cannot be pre-checked; it will be verified when the update starts.",
 "来源 ": "Source: ",
 "校验不符": "Verification mismatch",
 "校验内置文件": "Verify Built-in Files",
 "校验内置载荷": "Verify Built-in Payload",
 "校验通过：SHA256 全部一致，共 ": "Verification passed: all SHA256 hashes match, ",
 "格式不支持": "Unsupported format",
 "桌面创建快捷方式\n打开 VODKA 启动器": "Create desktop shortcut\nOpen VODKA launcher",
 "桌面快捷方式创建失败：": "Failed to create desktop shortcut: ",
 "桌面没有 VODKA 启动器快捷方式，跳过修复": "No VODKA launcher shortcut on desktop, skipping repair",
 "检查完成": "Check Complete",
 "检查已全部正常，无需修复。": "All checks passed; no repair needed.",
 "检查当前运行库状态": "Check Current Runtime Library Status",
 "检查报告：": "Check report: ",
 "检查未完成": "Check Incomplete",
 "检查没有执行完成：\n\n": "The check did not complete:\n\n",
 "检查范围：": "Check scope: ",
 "检查运行库并生成缺失清单": "Check Runtime Libraries and List What's Missing",
 "检测到 Edge WebView2 Runtime 目录": "Detected Edge WebView2 Runtime folder",
 "检测到 VODKA 或启动器正在运行。请先完全退出后再更新，以免文件被占用。": "VODKA or its launcher is running. Please exit completely before updating to avoid files being in use.",
 "检测到 VODKA 或启动器正在运行：": "VODKA or its launcher is running: ",
 "检测到 VODKA 正在运行。请先完全退出游戏后再部署 Kerosene，以免 xinput1_4.dll 被占用。": "VODKA is running. Please fully exit the game before deploying Kerosene so xinput1_4.dll is not in use.",
 "检测到原 VODKA 目录：\n": "Detected existing VODKA folder:\n",
 "检测到已有的 xinput1_4.dll 不是 ViceHook 加载器（可能属于其他模组），将先备份再替换。": "Detected that the existing xinput1_4.dll is not the ViceHook loader (it may belong to another mod); it will be backed up before being replaced.",
 "检测到已解压好的 VODKA 目录：": "Detected an extracted VODKA folder: ",
 "模式：": "Mode: ",
 "模式：Kerosene ": "Mode: Kerosene ",
 "正在一键修复运行库": "Running one-click runtime repair",
 "正在一键修复运行库（可能弹出 UAC 授权，请留意任务栏）……": "Running one-click runtime repair (a UAC prompt may appear; keep an eye on the taskbar)...",
 "正在一键修复运行库，请稍候……": "Running One-Click Repair for the runtime libraries, please wait...",
 "正在下载 ": "Downloading ",
 "正在从官网下载 ": "Downloading from the official website ",
 "正在从官网获取版本列表": "Fetching the version list from the official website",
 "正在从官网读取版本列表（vodka.build / git.vodka.build / 官方镜像）……": "Reading version list from the official website (vodka.build / git.vodka.build / official mirror)...",
 "正在修改虚拟内存": "Modifying Virtual Memory",
 "正在写入 ": "Writing ",
 "正在单独执行第 ": "Running Step ",
 "正在处理": "Processing",
 "正在备份将被覆盖或移走的旧文件到：": "Backing up old files that will be overwritten or moved to: ",
 "正在备份将被覆盖的旧文件 ": "Backing up old files that will be overwritten ",
 "正在备份并更新 VODKA": "Backing Up and Updating VODKA",
 "正在执行 VODKA 官方运行库安装脚本……": "Running the official VODKA runtime library installation script…",
 "正在执行一键部署": "Running One-Click Deployment",
 "正在扫描": "Scanning",
 "正在扫描 ": "Scanning ",
 "正在扫描所有本地磁盘，查找最新的 VODKA 全量包……": "Scanning all local drives for the latest VODKA full package…",
 "正在扫描所有磁盘": "Scanning all drives",
 "正在扫描所有磁盘查找全量包": "Scanning all drives for the full package",
 "正在扫描所有磁盘，查找最新 VODKA 全量包与已安装的启动器目录……": "Scanning all disks for the latest VODKA full package and installed launcher folders…",
 "正在扫描所有磁盘，查找最新的 VODKA 全量包……": "Scanning all drives for the latest VODKA full package...",
 "正在查找 VODKA 启动器文件夹": "Looking for VODKA launcher folder",
 "正在校验 SHA256": "Verifying SHA256",
 "正在校验并解压修改器压缩包：": "Verifying and extracting mod menu archive: ",
 "正在核验运行库文件": "Verifying runtime library files",
 "正在检查运行库……": "Checking runtime libraries…",
 "正在比对现有文件": "Comparing existing files",
 "正在自动查找 VODKA 启动器文件夹……": "Automatically looking for the VODKA launcher folder...",
 "正在自动查找 VODKA 启动器目录": "Automatically looking for the VODKA launcher folder",
 "正在解压 ": "Extracting ",
 "正在解压修改器压缩包": "Extracting mod menu archive",
 "正在读取 SHA256SUMS.txt": "Reading SHA256SUMS.txt",
 "正在读取…": "Reading…",
 "正在读取系统环境": "Reading system environment",
 "正在读取虚拟内存": "Reading virtual memory settings",
 "正在运行自定义一键运行库工具：": "Running the custom one-click runtime tool: ",
 "正在部署 Kerosene 修改器": "Deploying the Kerosene mod menu",
 "正在部署 Kerosene 修改器……": "Deploying the Kerosene mod menu…",
 "正在部署 Menyoo 修改器": "Deploying the Menyoo mod menu",
 "正在部署 Menyoo 修改器……": "Deploying Menyoo mod menu...",
 "正在部署自定义修改器压缩包": "Deploying Custom Mod Menu Archive",
 "正在部署自定义修改器压缩包……": "Deploying custom mod menu archive…",
 "正在释放内置 VODKA 0.9.0 离线运行库包（约 1 GB，请稍候）……": "Extracting built-in VODKA 0.9.0 offline runtime package (about 1 GB, please wait)...",
 "正在静默安装 ": "Silently installing ",
 "正在静默安装必选及全部可选运行库，并逐个校验 SHA256……": "Silently installing required and all optional runtime libraries, verifying SHA256 one by one...",
 "正常": "OK",
 "此操作会修改 Windows 虚拟内存：\n": "This will modify Windows virtual memory (page file):\n",
 "此软件仅支持 Windows。": "This app only supports Windows.",
 "每次运行新版 EXE 自动在桌面生成/覆盖固定同名快捷方式“VODKA 一键部署助手.lnk”，指向当前运行的新版程序，并清理桌面旧版本号的部署助手快捷方式。": "Each time the new EXE runs, it automatically creates/overwrites a fixed-name shortcut on the desktop, \"VODKA 一键部署助手.lnk\", pointing to the currently running new version, and cleans up old-version Deployment Assistant shortcuts on the desktop.",
 "比对完成：共 ": "Comparison complete: ",
 "比对目标目录": "Comparing Target Folder",
 "没有 mods\\ 文件夹的散文件或带包装文件夹 → 放进 mods\\<压缩包名>\\ 专用文件夹，不散落。": "Loose files without a mods\\ folder or with a wrapper folder → placed in a dedicated mods\\<archive name>\\ folder, not scattered.",
 "没有找到内置教程视频：": "Built-in tutorial video not found: ",
 "没有找到带 vodka-win64.zip 的 Windows 版本": "No Windows release containing vodka-win64.zip was found",
 "没有自动找到 VODKA 安装目录。\n请点击“浏览”手动选择包含 VODKA 主程序与启动器（官方 vodka.exe + vodka-launcher.exe，或第三方分支如 vodka-continued.exe + vodka-continued-launcher.exe）的文件夹。": "Could not automatically find the VODKA installation folder.\nClick \"Browse\" and manually select the folder containing the VODKA main executable and launcher (official vodka.exe + vodka-launcher.exe, or a third-party fork such as vodka-continued.exe + vodka-continued-launcher.exe).",
 "没有自动找到 VODKA 目录。\n请确认已放入官方或第三方分支（如 vodka-continued）全量包并完成解压，或点“浏览”手动选择含主程序与启动器的文件夹。": "Could not automatically find the VODKA folder.\nPlease make sure you have added and extracted an official or third-party fork (such as vodka-continued) full package, or click \"Browse\" to manually select the folder containing the main executable and launcher.",
 "没有需要备份的旧文件": "No old files need backing up",
 "沿用当前填写的 VODKA 目录": "Use the VODKA folder currently entered",
 "注册表未找到已安装的 VC++ 2015-2022 运行库": "VC++ 2015-2022 runtime not found in registry",
 "注意：当前已安装 Menyoo，两者默认都用 F4 呼出，可能互相干扰；建议只保留一个或改键。": "Note: Menyoo is currently installed, and both use F4 by default to open, so they may interfere with each other; keeping only one or rebinding the key is recommended.",
 "注意：检测到已有其他模组的 xinput1_4.dll，继续会先备份旧文件再替换，可能影响该模组。": "Note: an existing xinput1_4.dll from another mod was detected. Continuing will back up the old file before replacing it, which may affect that mod.",
 "注意：都用 F4 呼出，同时装易冲突；建议只留一个或改键": "Note: both open with F4, so installing both can easily cause conflicts; keep only one or rebind the key",
 "流程已停止；请根据日志处理后重新部署": "The process has stopped; please resolve the issue based on the log, then deploy again",
 "浏览": "Browse",
 "清单路径越出 VODKA 安装目录": "The manifest path escapes the VODKA installation folder",
 "清空": "Clear",
 "点“获取官网版本”后在这里选择要下载的版本": "Click \"Get Official Versions\", then select the version to download here",
 "点“获取官网版本”读取官方版本列表，选择版本后点“下载并选中”；下载完成会自动校验 SHA256 并填入上方。": "Click \"Get Official Versions\" to load the official version list, select a version, then click \"Download and Select\"; when the download finishes, its SHA256 is verified automatically and filled in above.",
 "点更新前先检测 VODKA / 启动器是否在运行，未退出直接弹窗提醒；更新进行中在按钮右侧显示进度条。": "Before updating, the app now checks whether VODKA / the launcher is running and shows a reminder dialog if it has not exited; while the update is in progress, a progress bar is shown to the right of the button.",
 "版本号保留预发布后缀（如 1.1.0-beta.2）；运行中拦截覆盖 vodka-continued.exe 等分支进程，同时不会误判本部署助手。": "Version numbers keep prerelease suffixes (e.g. 1.1.0-beta.2); running branch processes such as vodka-continued.exe are blocked from being overwritten, without falsely flagging this Deployment Assistant.",
 "物理内存：": "Physical Memory: ",
 "状态": "Status",
 "现有 VODKA 目录不存在：": "Existing VODKA folder does not exist: ",
 "生成失败": "Generation Failed",
 "生成并打开软件更新报告": "Generate and open software update report",
 "用户取消了管理员授权，操作未执行。": "You canceled the administrator approval, so the operation was not performed.",
 "用本机默认播放器打开《VODKA 一键部署教程》视频": "Open the \"VODKA One-Click Deployment Tutorial\" video with your default player",
 "用本机默认播放器打开《VODKA 更新工具保姆级图解》教程视频": "Open the \"VODKA Update Tool Step-by-Step Illustrated Guide\" tutorial video with your default player",
 "用途：别人丢来一个修改器压缩包（ZIP / 7Z / RAR），选好后一键部署进 VODKA。": "Purpose: if someone sends you a mod menu archive (ZIP / 7Z / RAR), select it and deploy it into VODKA in one click.",
 "由 Ling 制作的一键运行库安装包已内置于本软件，无需另行选择。": "The one-click runtime library installer by Ling is built into this app; no need to select it separately.",
 "由 Windows 自动管理所有盘符": "Let Windows automatically manage all drives",
 "盘符 / 位置": "Drive / Location",
 "盘符 / 位置 = pagefile.sys 所在磁盘；初始 / 最大值 = 允许占用的最小 / 最大空间（1 GB = 1024 MB）。": "Drive / location = the drive where pagefile.sys is located; initial / maximum = the minimum / maximum space allowed (1 GB = 1024 MB).",
 "盘符格式无效，请输入例如 C 或 C:\\。": "Invalid drive letter format; enter, for example, C or C:\\.",
 "目录不存在，请点“自动查找 VODKA 目录”或“浏览”重新选择": "Folder does not exist; click \"Find VODKA Folder Automatically\" or \"Browse\" to select again",
 "目标 VODKA 目录：": "Target VODKA folder: ",
 "目标不是 VODKA 目录（缺少主程序与启动器，如 vodka.exe + vodka-launcher.exe 或第三方分支对应文件）。": "The target is not a VODKA folder (missing the main executable and launcher, e.g. vodka.exe + vodka-launcher.exe or the corresponding third-party branch files).",
 "目标位置已被同名文件夹占用：": "The target location is already occupied by a folder with the same name: ",
 "目标位置被同名文件夹占用，未做任何修改：": "The target location is occupied by a folder with the same name; no changes were made: ",
 "目标分支：": "Target fork: ",
 "目标文件是链接或联接点，已停止覆盖：": "The target file is a link or junction; overwriting stopped: ",
 "目标目录包含链接或联接点，已停止解压：": "Target folder contains a link or junction; extraction stopped: ",
 "目标目录已有文件：\n": "The target folder already contains files:\n",
 "目标：": "Target: ",
 "直接打开 NVIDIA App 驱动页": "Open NVIDIA App Drivers Page Directly",
 "着色器缓存已验证：开启，无限制（0x": "Shader cache verified: on, Unlimited (0x",
 "确认修改虚拟内存": "Confirm Virtual Memory Change",
 "确认覆盖更新": "Confirm overwrite update",
 "确认解压到全量包文件夹": "Confirm Extraction to Full Package Folder",
 "确认部署 Kerosene 修改器": "Confirm Kerosene Mod Menu Deployment",
 "确认部署 Menyoo 修改器": "Confirm Menyoo Mod Menu Deployment",
 "确认部署到原 VODKA 目录": "Confirm Deployment to Original VODKA Folder",
 "确认部署到已有目录": "Confirm Deployment to Existing Folder",
 "确认部署自定义修改器": "Confirm Custom Mod Menu Deployment",
 "社区备份镜像 AlphaJack/vodka_backup（git.gtahub.st）": "Community backup mirror AlphaJack/vodka_backup (git.gtahub.st)",
 "第 ": "Step ",
 "第 1 步完成": "Step 1 complete",
 "第 1 步已完成：": "Step 1 completed: ",
 "第 1 步已完成：已解压 ": "Step 1 complete: extracted ",
 "第 2 步完成": "Step 2 Complete",
 "第 2 步已完成：内置运行库已安装到 ": "Step 2 complete: built-in runtime libraries installed to ",
 "第 2 步已完成：内置运行库（必选 + 全部可选）已安装并校验，目录 ": "Step 2 complete: built-in runtime libraries (required + all optional) installed and verified, folder ",
 "第 3 步仍不检查驱动更新、不弹确认框；着色器缓存设为无限制后，改为直接打开 NVIDIA App 的驱动页面（--url-route=/drivers）。": "Step 3 still does not check for driver updates or show a confirmation dialog; after setting the shader cache to Unlimited, it now opens the NVIDIA App drivers page directly (--url-route=/drivers).",
 "第 3 步完成": "Step 3 Complete",
 "第 3 步已完成：NVIDIA 优化（着色器缓存无限制 + 打开 NVIDIA App 驱动页）": "Step 3 complete: NVIDIA optimization (shader cache Unlimited + opened NVIDIA App drivers page)",
 "第 3 步已完成：着色器缓存已设为无限制；": "Step 3 completed: shader cache set to Unlimited; ",
 "第 3 步改为：着色器缓存设为无限制后，直接用默认浏览器打开 NVIDIA 官方驱动下载页；不再检查驱动更新，也不再弹出“需要更新驱动”确认框。": "Step 3 now works as follows: after setting the shader cache to Unlimited, it opens the NVIDIA official driver download page directly in the default browser; it no longer checks for driver updates or shows a \"driver update required\" confirmation dialog.",
 "第 4 步完成": "Step 4 complete",
 "第 4 步已完成：已打开 VODKA 启动器（未启动游戏），但运行库检查发现 ": "Step 4 complete: the VODKA launcher has been opened (game not started), but the runtime check found ",
 "第 4 步已完成：已打开 VODKA 启动器（未启动游戏），桌面快捷方式已更新，必需运行库检查通过（VODKA v": "Step 4 complete: the VODKA launcher has been opened (game not started), the desktop shortcut has been updated, and the required runtime library check passed (VODKA v",
 "第 4 步已完成：检查报告 ": "Step 4 complete: check report ",
 "第一步：使用最新版全量包 ": "Step 1: Using the latest full package ",
 "第三步：不检查驱动更新，直接打开 NVIDIA App 驱动页": "Step 3: Do not check for driver updates; open the NVIDIA App drivers page directly",
 "第三步：通过 NVIDIA 官方 NVAPI 设置着色器缓存": "Step 3: Set the shader cache via NVIDIA's official NVAPI",
 "第二步：使用内置一键运行库工具，安装必选及全部可选组件": "Step 2: Use the built-in one-click runtime libraries tool to install the required and all optional components",
 "第四步：已打开 VODKA 启动器 ": "Step 4: opened the VODKA launcher ",
 "等待": "Waiting",
 "管理员提权仅支持 Windows。": "Administrator elevation is only supported on Windows.",
 "管理员进程已启动，但无法取得进程句柄。": "The administrator process started, but its process handle could not be obtained.",
 "系统": "System",
 "系统 DirectX 文件缺失：请以管理员身份运行 sfc /scannow，或通过 Windows 更新/系统修复恢复 DirectX。": "System DirectX files are missing: run sfc /scannow as administrator, or restore DirectX through Windows Update / system repair.",
 "系统 DirectX 文件齐全": "System DirectX files are complete",
 "系统管理": "System Managed",
 "系统默认播放器没有打开教程视频：\n": "The system's default player did not open the tutorial video:\n",
 "组件": "Component",
 "组件 ": "Component ",
 "结果：": "Result: ",
 "缓存设为无限制\n核验官方驱动状态": "Set shader cache to unlimited\nVerify official driver status",
 "缺失": "Missing",
 "缺少修改器压缩包": "Missing Mod Menu Archive",
 "缺少全量包": "Missing full package",
 "缺少版本": "Missing version",
 "缺少目录": "Missing Folder",
 "缺少：": "Missing: ",
 "联机合作：Online Co-Op": "Online Co-Op",
 "联机合作：只安装 Online Co-Op 组件。": "Online co-op: installs only the Online Co-Op component.",
 "自动下载或安装未完成：": "Automatic download or installation incomplete: ",
 "自动判断（推荐）": "Auto-detect (recommended)",
 "自动判断：压缩包里有 mods\\ 文件夹 → 按原结构部署到 VODKA 根目录（mods\\... 进 mods，根目录加载器留在根目录）。": "Automatic detection: if the archive contains a mods\\ folder → deploy to the VODKA root preserving the original structure (mods\\... goes into mods, and the root loader stays in the root).",
 "自动判断：有 mods\\ 文件夹按原结构；散文件放进 mods\\<压缩包名>\\": "Automatic detection: if there is a mods\\ folder, preserve the original structure; loose files go into mods\\<archive name>\\",
 "自动定位 VODKA 启动器文件夹（配置 → 快捷方式 → 非系统盘 3 层；官方与 Vodka Continued 等分支都可识别）": "Automatically locate the VODKA launcher folder (config → shortcut → 3 levels deep on non-system drives; recognizes official, Vodka Continued, and other branches)",
 "自动定位全量包：": "Auto-locate full package: ",
 "自动定位最新版本\n验证启动器文件": "Automatically locate the latest version\nVerify launcher files",
 "自动扫描全量包失败：": "Auto-scan for full package failed: ",
 "自动扫描未完成，可点击“扫描全量包”重试": "Automatic scan did not finish; click \"Scan for Full Package\" to try again",
 "自动查找 VODKA 目录": "Auto-Find VODKA Folder",
 "自动查找 VODKA 目录失败：\n\n": "Failed to automatically find the VODKA folder:\n\n",
 "自动查找失败：": "Automatic search failed: ",
 "自动查找未完成": "Auto-find incomplete",
 "自动查找未完成，可点击“自动查找 VODKA 目录”重试": "Automatic search didn't finish; click \"Find VODKA Folder Automatically\" to retry",
 "自定义修改器": "Custom mod menu",
 "自定义修改器只支持 ZIP / 7Z / RAR 压缩包。": "Custom mod menus only support ZIP / 7Z / RAR archives.",
 "自定义修改器已是最新": "Custom mod menu is already up to date",
 "自定义修改器部署完成": "Custom mod menu deployment complete",
 "自定义修改器部署报告：": "Custom mod menu deployment report: ",
 "自定义修改器部署：开始校验压缩包 ": "Custom mod menu deployment: starting archive verification ",
 "自带修改器压缩包  ·  丢一个 ZIP 自动部署": "Bundled Mod Menu Archive  ·  Drop a ZIP to Deploy Automatically",
 "自带修改器压缩包 · 一键部署": "Custom Mod Menu Archive · One-Click Deployment",
 "自带修改器压缩包：拖进或选择别人的修改器 ZIP/7Z/RAR，自动判断放置位置并部署进 VODKA；旧文件先备份": "Bring your own mod menu archive: drag in or select someone else's mod menu ZIP/7Z/RAR, placement is detected automatically and deployed into VODKA; old files are backed up first",
 "获取 NVIDIA Base Profile": "Get NVIDIA Base Profile",
 "获取官网版本": "Fetch Version from Official Website",
 "获取官网版本失败：": "Failed to get official versions: ",
 "虚拟内存": "Virtual Memory",
 "虚拟内存修改前-": "虚拟内存修改前-",
 "虚拟内存大小必须是整数 MB。": "Virtual memory size must be a whole number of MB.",
 "虚拟内存已写入并回读确认：": "Virtual memory written and read back confirmed: ",
 "虚拟内存必须满足 0 < 初始大小 <= 最大大小 <= 262144 MB。": "Virtual memory must satisfy 0 < initial size <= maximum size <= 262144 MB.",
 "虚拟内存没有设置成功": "Virtual memory was not set successfully",
 "虚拟内存设置失败：": "Failed to set virtual memory: ",
 "虚拟内存设置已写入并回读确认，重启计算机后生效。\n\n原设置备份：": "Virtual memory settings written and verified by reading them back; they will take effect after restarting your computer.\n\nOriginal settings backup: ",
 "虚拟内存调整参考图": "Virtual memory adjustment reference image",
 "虚拟内存调整工具": "Virtual Memory Adjustment Tool",
 "补丁": "Patch",
 "被覆盖的旧文件先备份到 Kerosene-backup\\<时间>\\；不动 Menyoo 的文件。建议先关闭 VODKA。是否继续？": "Old files that will be overwritten are first backed up to Kerosene-backup\\<time>\\; Menyoo files are not touched. It is recommended to close VODKA first. Continue?",
 "解压 7z 失败：": "Failed to extract 7z: ",
 "解压 7z 需要安装 py7zr。": "Extracting 7z requires py7zr to be installed.",
 "解压 RAR 需要 7z.exe；请安装 7-Zip，或使用 ZIP/7z 格式的 VODKA 全量包。": "Extracting RAR requires 7z.exe; please install 7-Zip, or use a VODKA full package in ZIP/7z format.",
 "解压全量包": "Extract Full Package",
 "解压并验证全量包": "Extract and Verify Full Package",
 "解压路径越出目标目录：": "Extraction path escapes the target folder: ",
 "设置 Shader Cache": "Set Shader Cache",
 "设置后回读校验失败：": "Read-back verification after applying settings failed: ",
 "设置后回读校验失败：系统仍处于自动管理状态，请重试。": "Read-back verification after applying settings failed: the system is still in automatic management mode. Please try again.",
 "设置后回读校验失败：系统自动管理仍未开启，请重新打开“高级系统设置”确认。": "Read-back verification after applying settings failed: system automatic management is still not enabled. Please reopen \"Advanced system settings\" to confirm.",
 "设置失败": "Failed to apply settings",
 "设置完成": "Setup complete",
 "设置盘符": "Drive Letter",
 "设置着色器缓存为无限制": "Set Shader Cache to Unlimited",
 "设置虚拟内存失败（退出码 ": "Failed to set virtual memory (exit code ",
 "识别的分支：": "Detected branch: ",
 "该文件夹暂无全量包；点“扫描全量包”会在所有磁盘查找最新版": "No full package in this folder yet; click \"Scan for Full Package\" to search all drives for the latest version",
 "该文件夹里没有成对的 VODKA 主程序与启动器（官方 vodka.exe + vodka-launcher.exe，或分支如 vodka-continued.exe + vodka-continued-launcher.exe）": "This folder does not contain a matching VODKA main executable and launcher pair (official vodka.exe + vodka-launcher.exe, or a fork such as vodka-continued.exe + vodka-continued-launcher.exe)",
 "该版本没有 Windows 全量包 vodka-win64.zip。": "This version has no Windows full package vodka-win64.zip.",
 "该版本没有提供 SHA256SUMS.txt，无法校验文件，已取消下载。": "This version does not provide SHA256SUMS.txt, so the file cannot be verified. Download canceled.",
 "该项需要手动处理，详见上方说明。": "This item needs manual handling; see the notes above.",
 "详细项目：": "Details: ",
 "语言：Settings → Language 选简体中文，重启游戏生效": "Language: Settings → Language, select Simplified Chinese, restart the game to apply",
 "说明": "Notes",
 "请先填写安装目标目录。": "Please enter the installation target folder first.",
 "请先完全退出 VODKA（包括启动器）再部署修改器。": "Please exit VODKA completely (including the launcher) before deploying the mod menu.",
 "请先拖入、选择全量包，或从官网版本列表下载一个。": "Please first drag in or select a full package, or download one from the official website version list.",
 "请先点“自动查找 VODKA 目录”或“浏览”选择 VODKA 所在目录。": "Click \"Find VODKA Folder Automatically\" first, or use \"Browse\" to select the folder where VODKA is located.",
 "请先点“自动查找 VODKA 目录”或“浏览”选择有效的 VODKA 目录，再点“一键修复”。": "Please click \"Auto-Find VODKA Folder\" or \"Browse\" to select a valid VODKA folder first, then click \"One-Click Repair\".",
 "请先点“获取官网版本”，再从列表中选择要下载的版本。": "Please click \"Get Official Versions\" first, then select the version to download from the list.",
 "请先退出 VODKA": "Please exit VODKA first",
 "请先选择修改器压缩包（ZIP / 7Z / RAR），或直接把压缩包拖进本页面。": "Please select a mod menu archive (ZIP / 7Z / RAR) first, or drop the archive onto this page.",
 "请先选择要下载的版本。": "Please select a version to download first.",
 "请填写": "Please enter",
 "请填写初始大小和最大值，或点击上方常用档位快速填入。": "Please enter the initial size and maximum size, or click a common preset above to fill them in quickly.",
 "请填写安装目标目录。": "Please enter the install target folder.",
 "请拖入 VODKA 全量 ZIP、7Z 或 RAR 安装包。": "Please drop in a VODKA full package in ZIP, 7Z, or RAR format.",
 "请检查网络与 UAC 授权": "Please check your network connection and UAC approval",
 "请确认已授予管理员权限。": "Please make sure administrator permission has been granted.",
 "请联网后重试一键修复；或打开“总览与部署”重新解压/覆盖更新全量包补齐，再点“开始检查”。": "Connect to the internet and retry One-Click Repair; or open \"Overview & Deployment\" to re-extract/overwrite-update the full package to fill in the missing files, then click \"Start Check\".",
 "请选择 VODKA 安装目录（包含主程序与启动器，如 vodka.exe + vodka-launcher.exe 或 vodka-continued.exe + vodka-continued-launcher.exe）。": "Please select the VODKA installation folder (containing the main executable and launcher, e.g. vodka.exe + vodka-launcher.exe or vodka-continued.exe + vodka-continued-launcher.exe).",
 "请选择原有的 VODKA 启动器目录。": "Please select the existing VODKA launcher folder.",
 "读取 ": "Reading ",
 "读取 Shader Cache ": "Reading Shader Cache ",
 "读取待修改的 Shader Cache 设置": "Read Shader Cache settings to modify",
 "读取或修改 Windows 高级系统设置中的分页文件，修改后重启生效。": "Read or modify the page file in Windows Advanced System Settings; a restart is required for changes to take effect.",
 "读取虚拟内存设置失败：": "Failed to read virtual memory settings: ",
 "谢谢老板": "Thank you!",
 "资源缺失": "Missing Resources",
 "赞赏作者": "Support the Author",
 "路径无效": "Invalid path",
 "跳过": "Skipped",
 "软件更新报告-v": "软件更新报告-v",
 "软件更新报告（本软件 v": "Software Update Report (this app v",
 "过程提示：": "Progress notes: ",
 "运行后自动在桌面生成“VODKA 一键部署助手.lnk”快捷方式（指向当前程序，带版本号描述）。": "After running, it automatically creates the \"VODKA 一键部署助手.lnk\" shortcut on the desktop (pointing to the current program, with the version in the description).",
 "运行库": "Runtime Libraries",
 "运行库一键修复-": "运行库一键修复-",
 "运行库安装脚本执行完成。": "Runtime library install script finished.",
 "运行库工具": "Runtime Libraries Tool",
 "运行库检查": "Runtime check",
 "运行库检查-": "运行库检查-",
 "运行库检查与修复": "Runtime Libraries Check and Repair",
 "运行库检查失败同样弹窗提示原因，不再静默。": "Runtime library check failures now also show a dialog with the reason instead of failing silently.",
 "运行库检查失败：": "Runtime library check failed: ",
 "运行库检查未完成": "Runtime library check incomplete",
 "运行库检查识别并显示分支名称（[Vodka Continued] 检查通过/未通过），主程序与启动器按当前分支成对文件核验；缺失/校验不符条目给出可修复标记。": "The runtime libraries check identifies and displays the branch name ([Vodka Continued] check passed/failed), and verifies the main executable and launcher as a paired set for the current branch; missing or mismatched entries are marked as repairable.",
 "运行库检查：已自动定位 ": "Runtime libraries check: automatically located ",
 "运行库检查：按一键部署同一流程自动检索 VODKA 启动器目录……": "Runtime check: automatically searching for the VODKA launcher folder using the same process as one-click deployment...",
 "运行库检查：未自动找到 VODKA 目录。": "Runtime library check: could not automatically find the VODKA folder.",
 "运行库检查：自动查找目录失败：": "Runtime library check: auto-find folder failed: ",
 "运行库脚本缺少 $Components 默认组件数组。": "The runtime libraries script is missing the $Components default component array.",
 "运行库脚本缺少 $runtimes 清单：": "The runtime script is missing the $runtimes list: ",
 "运行新版时自动刷新本软件快捷方式，并修复桌面已有的“VODKA 启动器.lnk”空白文档图标/失效目标（仅当桌面已有该快捷方式且能找到 VODKA 目录时重写，并通知资源管理器刷新图标）。": "When running the new version, automatically refreshes this app's shortcut and repairs the blank document icon / broken target of an existing \"VODKA 启动器.lnk\" on the desktop (only rewritten when that shortcut already exists on the desktop and the VODKA folder can be found, and Explorer is notified to refresh icons).",
 "返回格式不是版本列表": "Response is not a version list",
 "还没有可用的 VODKA 目录：请先单独执行第 1 步“解压全量包”，或在上方选择已安装的 VODKA 目录。": "No usable VODKA folder yet: run Step 1, \"Extract Full Package\", separately first, or select an installed VODKA folder above.",
 "这不是可用的 VODKA 全量包": "This is not a usable VODKA full package",
 "进入本页后自动扫描所有磁盘，与一键部署寻找文件夹同一流程（最新全量包 → 已解压的 VODKA 目录 → 启动器配置 / 快捷方式 / 非系统盘）": "When you open this page, all disks are scanned automatically, using the same flow as the one-click deployment folder search (latest full package → extracted VODKA folder → launcher config / shortcut / non-system drives)",
 "进行中": "In progress",
 "选择 Menyoo DX12、Kerosene，或直接部署别人给的修改器压缩包（ZIP/7Z/RAR）；官方 VODKA 与 Vodka Continued 等分支通用，不改游戏本体，旧文件先备份，重复部署自动跳过。": "Choose Menyoo DX12 or Kerosene, or deploy a mod menu archive someone gave you (ZIP/7Z/RAR); works with official VODKA, Vodka Continued, and other branches, doesn't modify the game itself, backs up old files first, and automatically skips repeat deployments.",
 "选择 VODKA 全量包": "Select VODKA full package",
 "选择全量安装包": "Select full installation package",
 "选择或把别人的修改器压缩包（ZIP / 7Z / RAR）拖进本页面": "Select or drag someone else's mod menu archive (ZIP / 7Z / RAR) into this page",
 "选择文件": "Select file",
 "选择文件夹": "Select Folder",
 "逐文件校验 SHA256": "Verify SHA256 file by file",
 "通过 NVIDIA 官方 NVAPI 设置着色器缓存": "Set the shader cache via NVIDIA's official NVAPI",
 "部署 Kerosene": "Deploy Kerosene",
 "部署 Menyoo DX12": "Deploy Menyoo DX12",
 "部署-": "Deployment-",
 "部署、更新或检查尚未结束。为避免文件损坏，请等待任务完成后再关闭软件。": "Deployment, update, or check is still in progress. To avoid file corruption, please wait for the task to finish before closing the app.",
 "部署与检查完成": "Deployment and Check Complete",
 "部署前的必要准备与自动化边界。": "Essential preparation and automation boundaries before deployment.",
 "部署助手": "Deployment Assistant",
 "部署后：回到 VODKA / Vodka Continued 启动器刷新 Mods 列表并启用 MenyooDX12": "After deploying: go back to the VODKA / Vodka Continued launcher, refresh the Mods list, and enable MenyooDX12",
 "部署完成": "Deployment Complete",
 "部署完成，但有缺失项": "Deployment complete, but some items are missing",
 "部署完成，运行库检查报告已生成": "Deployment complete; runtime library check report generated",
 "部署完成：共 ": "Deployment complete: ",
 "部署报告：": "Deployment report: ",
 "部署日志": "Deployment Log",
 "部署日志：": "Deployment Log:",
 "部署未完成：": "Deployment did not complete: ",
 "部署自定义压缩包": "Deploy Custom Archive",
 "部署设置": "Deployment Settings",
 "部署路径": "Deployment path",
 "部署过程、驱动状态和缺失项会显示在这里。": "Deployment progress, driver status, and missing items will appear here.",
 "部署进行中，请勿关闭软件": "Deployment in progress; please do not close the app",
 "释放并安装内置离线运行库": "Extract and Install Built-in Offline Runtime Libraries",
 "重新检查修复结果": "Re-check repair results",
 "重新读取当前值": "Re-read current values",
 "重新读取环境": "Reload Environment",
 "错误：": "Error: ",
 "附带 Chaos & Fun Pack 混沌插件（可选，装入 mods\\menyooStuff\\plugins\\）": "Includes the Chaos & Fun Pack plugin (optional, installs into mods\\menyooStuff\\plugins\\)",
 "需确认": "Confirmation Required",
 "需要填写数值": "Value Required",
 "需要处理": "Action needed",
 "预发布": "Pre-release",
 "驱动": "Driver",
 "高级系统设置": "Advanced System Settings",
 "默认组件未出现在清单中：": "Default component not found in the manifest: ",
 "（F3 纯净录制，F2 幽灵视角，F11 穿墙，F12 第一人称，F1 Spooner）": "(F3 clean recording, F2 ghost view, F11 noclip, F12 first person, F1 Spooner)",
 "（F6 传送路点，Ctrl+F7 热重载）": "(F6 teleports to waypoint, Ctrl+F7 hot-reloads)",
 "（SHA256 校验通过）": "(SHA256 verification passed)",
 "（VODKA 启动器 v": " (VODKA Launcher v",
 "（VODKA 启动器版本 v": "(VODKA launcher version v",
 "（与全量包文件夹为同一个目录）": "(the same folder as the full package folder)",
 "（也可能是 ": "(or possibly ",
 "（会弹出管理员授权 UAC，请点“是”）……": "(an administrator UAC prompt will appear; click \"Yes\")...",
 "（共找到 ": "(found ",
 "（只打开启动器，不自动启动游戏）": "(only opens the launcher; does not start the game automatically)",
 "（启动器版本 v": "(launcher version v",
 "（备注：": " (Note: ",
 "（最新版）": " (latest version)",
 "（最新稳定版）": "(latest stable)",
 "（约需 1–2 分钟，请稍候）……": "(takes about 1–2 minutes, please wait)...",
 "（该文件夹共 ": " (folder total: ",
 "（退出码 ": " (exit code ",
 "（需要 ": " (requires ",
 "（预发布）": "(pre-release)",
 "）\n位置：": ")\nLocation: ",
 "）\n放置：": ")\nPlacement: ",
 "）\n自定义压缩包模式 · ": ")\nCustom archive mode · ",
 "）。可点“打开官网”手动下载，或把已有全量包拖到上方。": "). Click \"Open Official Website\" to download manually, or drag an existing full package to the area above.",
 "）。接下来可点第 2 步“单独执行”安装运行库，或直接点“开始一键部署”。": "). Next, you can click \"Run This Step Only\" in Step 2 to install the runtime libraries, or click \"Start One-Click Deployment\" directly.",
 "）。选择版本后点“下载并选中”。": "). Select a version, then click \"Download and Select\".",
 "）到 ": ") to ",
 "）部署到：": ") deploying to: ",
 "）部署到：\n": ") deploy to:\n",
 "），不早于最新全量包，跳过第 1 步解压": "), not older than the latest full package, so Step 1 extraction will be skipped",
 "），共 ": "), total ",
 "），已拒绝部署。": "), deployment refused.",
 "），放置：": "), placement: ",
 "），跳过第 1 步解压": "), skipping Step 1 extraction",
 "）：修改器将部署到 ": "): the mod menu will be deployed to ",
 "，2 秒后进行第 ": ", in 2 seconds, attempt ",
 "，共 ": ", total ",
 "，含 Chaos 插件": ", including Chaos plugin",
 "，已一致跳过 ": ", already identical, skipped ",
 "，已预检包含启动器文件": ", pre-checked to contain the launcher files",
 "，应为 ": ", expected ",
 "，新增 ": ", new: ",
 "，模式 ": ", mode ",
 "，移走重复/错位 ": ", moved duplicate/misplaced ",
 "，覆盖 ": ", overwritten ",
 "，跳过 ": ", skipped ",
 "，需移走 ": ", need to move ",
 "，需覆盖 ": ", files to overwrite: ",
 "：全部 ": ": all ",
 "：共 ": ": ",
 "：读取中": ": loading",
 "；修复前：": "; before repair: ",
 "；修复未完成：": "; repair incomplete: ",
 "；可联网重试，或手动安装官方包。": "; retry while online, or install the official package manually.",
 "；回到 ": "; return to ",
 "；旧文件已备份到 ": "; old files backed up to ",
 "；请在“驱动程序”里查看": "; see \"Drivers\"",
 "；请确认选择的是 VODKA 安装目录，官方 vodka.exe + vodka-launcher.exe 或分支如 vodka-continued.exe + vodka-continued-launcher.exe 所在目录）": "; make sure you selected the VODKA installation folder, where the official vodka.exe + vodka-launcher.exe or branch files such as vodka-continued.exe + vodka-continued-launcher.exe are located)",
 "；进程内 ShellLink 失败：": "; in-process ShellLink failed: "
}

EXTRA.update({
    '把别人给的 Mod 压缩包（ZIP / 7Z / RAR / OIV）拖到软件任意位置，或拖到这里，软件会自动识别类型并部署到 VODKA 目录。': 'Drag a Mod archive someone gave you (ZIP / 7Z / RAR / OIV) anywhere onto this app, or drop it here. The app detects the type and deploys it to your VODKA folder automatically.',
    '选择启动器版本': 'Choose Launcher Version',
    '（扫描后在这里选择要部署的版本）': '(Scan first, then choose the version to deploy)',
    '扫描到的所有启动器版本与分支，选哪个就部署哪个': 'All scanned launcher versions and branches; the one you pick is the one deployed',
    '历史版本': 'History',
    '（点“检查 GitHub 更新”后列出历史版本）': '(Click Check GitHub for Updates to list history)',
    '部署所选历史版本': 'Deploy Selected Version',
    '先检查更新': 'Check for Updates First',
    '先点“检查 GitHub 更新”，历史版本列出来后再选。': 'Click Check GitHub for Updates first, then pick a version from the list.',
    'Mod 部署': 'Mod Deployment',
    '全部 Mod（': 'All Mods (',
    '打开下载': 'Open Download',
    '打开原 Mod 文档': 'Open Original Mod Doc',
    'Mod 文档原作者：重生游戏（抖音）· 点「打开下载」跳转网盘，下载后把压缩包拖到软件任意位置即可自动部署': 'Mod documentation by Chongsheng Youxi (Douyin). Click Open Download to jump to the drive; after downloading, drop the archive anywhere on this app to deploy automatically.',
    'AMD 显卡驱动提醒': 'AMD GPU Driver Reminder',
    '打开 AMD 官网驱动页': 'Open AMD Driver Page',
    '继续部署': 'Continue Deploying',
    '检测到 AMD 显卡。\n\n第 3 步 NVIDIA 优化会自动跳过。AMD 驱动需要你自己检查版本并手动更新：请去 AMD 官网下载最新驱动，更新后再部署更稳。\n不想更新也可以直接继续部署。': "AMD GPU detected.\n\nStep 3 (NVIDIA optimization) will be skipped. AMD drivers must be checked and updated manually: download the latest driver from AMD's official site for a more stable deployment.\nYou can also continue without updating.",
    '缓存设为无限制\n核验官方驱动状态\nAMD 显卡自动跳过': 'Set shader cache to unlimited\nVerify official driver status\nSkipped automatically on AMD GPUs',
    'AMD 显卡，跳过第 3 步': 'AMD GPU, skipping step 3',
    '第 3 步已跳过（AMD 显卡）': 'Step 3 skipped (AMD GPU)',
    '提交申请': 'Submit Request',
    '请先填写想要的功能。': 'Please describe the feature you want first.',
    '申请已发送到作者邮箱，感谢反馈！': 'Request sent to the author. Thanks for the feedback!',
    '发现新版': 'New Version Available',
    '已是最新版 v': 'Already on the latest version v',
    '当前已是最新版 v': 'You are on the latest version v',
    '部署目录与启动器不一致': 'Deploy Folder Differs from Launcher',
    '本次将部署到：': 'This will deploy to: ',
    '选择部署：': 'Selected: ',
    '按所选版本部署：': 'Deploying selected version: ',
    '已选择已安装版本：': 'Selected installed version: ',
    '已列出': 'Listed ',
    '个启动器版本供选择（分支+版本见下拉框）。': ' launcher versions to choose from (branch + version in the dropdown).',
    '（未扫描到启动器）': '(No launcher scanned)',
    '无残留进程': 'No leftover processes',
    '已清理：结束进程': 'Cleaned: ended processes',
    '；删除锁文件': '; deleted lock files',
    '部分失败：': 'Partial failures: ',
    '现在重新打开 VODKA 启动器试试；还打不开就重启电脑。': "Try reopening the VODKA launcher now; if it still won't open, restart your PC.",
    '这会结束残留的 VODKA 游戏和启动器进程，并清理启动器会话锁文件。\n如果游戏还开着，请先存档退出。继续吗？': 'This ends leftover VODKA game and launcher processes and clears the launcher session lock files.\nIf the game is still running, save and exit first. Continue?',
    '关游戏后再开启动器提示“会话正在使用中 / could not open the launcher window”时点这里：结束残留的 VODKA 进程并清理启动器会话锁文件': 'Click here if reopening the launcher says the session is in use: ends leftover VODKA processes and clears session lock files',
    '作者 / 抖音：凌霜镜\n您的支持，是这个工具持续更新的动力': 'Author / Douyin: Ling Shuangjing\nYour support keeps this tool updated',
    '你会在什么情况下用它…': 'When would you use it...',
    '例如：希望支持一键备份存档': 'e.g. one-click save backup',
    '详细描述你想要的功能…': 'Describe the feature you want in detail...',
    '填写后点「提交申请」，会直接发送到作者邮箱，不需要任何账号。': "Fill this in and click Submit; it goes straight to the author's inbox, no account needed.",
    '改用 GitHub Issues 提交吗？（需要 GitHub 账号）': 'Submit via GitHub Issues instead? (GitHub account required)',
    '新版已准备好，软件将自动重启完成更新。': 'The new version is ready; the app will restart to finish updating.',
    '并自动替换当前软件后重启。\n下载包会先按 SHA256SUMS.txt 校验，校验不通过不会安装。继续吗？': "and replace the current app, then restart.\nThe package is verified against SHA256SUMS.txt first; it won't install if verification fails. Continue?",
    '内置离线安装包\n自动安装全部组件': 'Built-in offline installers\nInstalls all components automatically',
    '自动定位最新版本\n验证启动器文件': 'Automatically locate the latest version\nVerify launcher files',
    '桌面创建快捷方式\n打开 VODKA 启动器': 'Create desktop shortcut\nOpen the VODKA launcher',
    '支持 ZIP / 7Z / RAR / OIV，也可以点击下方按钮选择': 'Supports ZIP / 7Z / RAR / OIV, or click the button below to choose',
    '别人给你的 Mod 压缩包（ZIP / 7Z / RAR / OIV）；拖进来会自动识别并部署。': 'A Mod archive someone gave you (ZIP / 7Z / RAR / OIV); drop it in to auto-detect and deploy.',
    'Mod 压缩包 (*.zip *.7z *.rar *.oiv)': 'Mod Archives (*.zip *.7z *.rar *.oiv)',
    'Mod 部署工具只支持 ZIP / 7Z / RAR / OIV 压缩包。': 'The Mod tool only supports ZIP / 7Z / RAR / OIV archives.',
    '请先把 Mod 压缩包（ZIP / 7Z / RAR / OIV）拖到软件任意位置，或点“浏览”选择。': 'Drop a Mod archive (ZIP / 7Z / RAR / OIV) anywhere on this app first, or click Browse.',
    '已选择 Mod 压缩包部署工具：把 ZIP / 7Z / RAR / OIV 拖到软件任意位置即可自动部署；重复的修改器包会自动跳过。': 'Mod archive tool selected: drop ZIP / 7Z / RAR / OIV anywhere to deploy automatically; duplicate mod menus are skipped.',
    '选择或把别人的 Mod 压缩包（ZIP / 7Z / RAR / OIV）拖到软件任意位置': "Choose or drop someone else's Mod archive (ZIP / 7Z / RAR / OIV) anywhere on this app",
    '把 ZIP / 7Z / RAR / OIV 拖进页面或点“浏览”选择；部署时自动判断放置位置，旧文件先备份到 mods.bak-custom-<时间>。': 'Drop ZIP / 7Z / RAR / OIV onto the page or click Browse; placement is automatic and old files are backed up first.',
    '用途：别人丢来一个 Mod 压缩包（ZIP / 7Z / RAR / OIV），拖到软件任意位置即可自动部署进 VODKA，可一次拖多个。': 'Use: drop Mod archives (ZIP / 7Z / RAR / OIV) anywhere on this app to deploy into VODKA automatically; multiple at once supported.',
    '自动判断：有 mods\\ 文件夹按原结构；散文件放进 mods\\<压缩包名>\\': 'Auto: mods\\ folder keeps its structure; loose files go to mods\\<archive name>\\',
    '放进 mods\\<压缩包名>\\ 专用文件夹': 'Placed in mods\\<archive name>\\ dedicated folder',
    '附带 Chaos & Fun Pack 混沌插件（可选，装入 mods\\menyooStuff\\plugins\\）': 'Includes Chaos & Fun Pack plugin (optional, into mods\\menyooStuff\\plugins\\)',
    '位置：mods\\MenyooDX12.dll + mods\\menyooStuff\\': 'Location: mods\\MenyooDX12.dll + mods\\menyooStuff\\',
    '位置：xinput1_4.dll（根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\': 'Location: xinput1_4.dll (root) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\',
    '卸载：删除 mods\\MenyooDX12.dll 和 mods\\menyooStuff\\': 'Uninstall: delete mods\\MenyooDX12.dll and mods\\menyooStuff\\',
    '卸载：删 xinput1_4.dll、mods\\ViceHook.dll、mods\\Kerosene.asi、mods\\Kerosene\\': 'Uninstall: delete xinput1_4.dll, mods\\ViceHook.dll, mods\\Kerosene.asi, mods\\Kerosene\\',
    '只写入 mods\\ 目录；被覆盖的旧文件先备份到 mods.bak-menyoo-<时间>，不删除其他文件。\n建议先关闭 VODKA。是否继续？': 'Writes only to mods\\; overwritten files are backed up first, nothing else is deleted.\nClose VODKA first. Continue?',
    '被覆盖的旧文件先备份到 Kerosene-backup\\<时间>\\；不动 Menyoo 的文件。建议先关闭 VODKA。是否继续？': 'Overwritten files are backed up to Kerosene-backup\\<time>\\ first; Menyoo files untouched. Close VODKA first. Continue?',
    '如果平时是用启动器那个目录进游戏，装到这里游戏里是呼不出菜单的。\n确定要部署到上面这个目录吗？': "If you normally launch from the launcher's folder, installing here means the menu won't open in game.\nDeploy to the folder above anyway?",
    '注意：你选的部署目录和 VODKA 启动器当前使用的安装不一致。\n\n启动器当前使用（': 'Note: the deploy folder differs from the install the VODKA launcher currently uses.\n\nLauncher currently uses (',
    '回到 VODKA 启动器刷新 Mods 列表并启用需要的 Mod。\nMod 文档原作者：': 'Go back to the VODKA launcher, refresh the Mods list and enable the Mods you need.\nMod documentation by: ',
    '。\n部署报告：': '.\nDeployment report: ',
    '呼出。\n部署报告：': 'to open.\nDeployment report: ',
    '个文件与部署包一致，未改动任何文件。\n\n呼出键：': ' files already match the package; nothing changed.\n\nOpen key: ',
    '虚拟内存设置已写入并回读确认，重启计算机后生效。\n\n原设置备份：': 'Virtual memory settings written and verified; restart your PC to apply.\n\nPrevious settings backup: ',
    'MB\n\n设置错误可能影响系统稳定性。原设置会先保存，重启后生效。是否继续？': 'MB\n\nWrong settings can affect system stability. Current settings are saved first and apply after restart. Continue?',
    '已扫描所有本地磁盘，仍未找到 VODKA 全量包。\n请确认已下载官方 vodka-win64 ZIP/7Z/RAR（文件名或所在文件夹带版本号），或手动选择全量包所在文件夹。': 'Scanned all local drives; no VODKA full package found.\nMake sure the official vodka-win64 ZIP/7Z/RAR is downloaded (version in file or folder name), or choose the folder manually.',
    '没有自动找到 VODKA 目录。\n请确认已放入官方或第三方分支（如 vodka-continued）全量包并完成解压，或点“浏览”手动选择含主程序与启动器的文件夹。': 'VODKA folder not found automatically.\nMake sure a full package (official or branch like vodka-continued) is extracted, or click Browse to pick the folder with the main program and launcher.',
    'Mod 压缩包已收到，但还没有有效的 VODKA 目录。\n请先点“自动查找 VODKA 目录”或“浏览”选择包含主程序与启动器的文件夹，再点“自动部署 Mod 压缩包”。': 'Mod archive received, but no valid VODKA folder yet.\nClick Auto-Find VODKA Folder or Browse first, then deploy the Mod archive.',
    '将直接把新版程序覆盖到原目录，保留 mods、配置等额外文件。\n最后一步只打开 VODKA 启动器并在桌面创建快捷方式，不会自动启动游戏。建议先关闭 VODKA。是否继续？': "The new program will overwrite the original folder, keeping mods and configs.\nThe last step only opens the launcher and creates a desktop shortcut; the game won't auto-start. Close VODKA first. Continue?",
    '写入：xinput1_4.dll（VODKA 根目录）+ mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\（共 245 个文件）': 'Writes: xinput1_4.dll (VODKA root) + mods\\ViceHook.dll + mods\\Kerosene.asi + mods\\Kerosene\\ (245 files)',
})

EXTRA.update({
    "打开部署目录": "Open Deploy Folder",
    "打开启动器目录": "Open Launcher Folder",
    "打开 Mod 文档": "Open Mod Document",
    "复制诊断信息": "Copy Diagnostics",
    "部署流程 // PIPELINE": "Pipeline",
    "当前环境 // ENV": "Environment",
    "部署日志 // LOG": "Deploy Log",
    "快捷 // TOOLS": "Tools",
    "主题": "Theme",
    "经典": "Classic",
    "科技": "Tech",
    "切换界面主题（经典紫蓝 / 科技石墨青），立即生效并自动保存": "Switch UI theme (Classic / Tech), applies instantly and is saved",
})

EXTRA.update({
    "桌面快捷方式": "Desktop Shortcuts",
    "一键在桌面放置启动器与部署助手快捷方式（启动器带分支+版本名，旧快捷方式自动清理）": "Place launcher and deployment assistant shortcuts on the desktop in one click (launcher named by branch + version; old shortcuts are cleaned up)",
    "桌面快捷方式已放置": "Desktop shortcuts placed",
    "桌面快捷方式部分未放置": "Some desktop shortcuts were not placed",
    "桌面快捷方式放置失败：": "Failed to place desktop shortcuts: ",
    "放置失败：": "Failed: ",
    "启动器快捷方式：": "Launcher shortcut: ",
    "启动器快捷方式未放置：": "Launcher shortcut not placed: ",
    "部署助手快捷方式：": "Deployment assistant shortcut: ",
    "部署助手快捷方式未放置：": "Deployment assistant shortcut not placed: ",
    "桌面快捷方式：启动器已放置：": "Desktop shortcuts: launcher placed: ",
    "桌面快捷方式：启动器未放置：": "Desktop shortcuts: launcher not placed: ",
    "桌面快捷方式：部署助手已放置：": "Desktop shortcuts: deployment assistant placed: ",
    "桌面快捷方式：部署助手未放置：": "Desktop shortcuts: deployment assistant not placed: ",
    "未知原因": "unknown reason",
    "未找到可用的 VODKA 启动器目录，请先完成一键部署，或到「运行库检查」页定位 VODKA 目录后再试。": "No usable VODKA launcher folder found. Finish a one-click deployment first, or locate the VODKA folder on the Runtime Check page and try again.",
    "当前是源码运行（非打包版），已跳过部署助手快捷方式，避免生成指向 Python 的快捷方式。": "Running from source (not the packaged build), so the deployment assistant shortcut was skipped to avoid creating a shortcut pointing at Python.",
    "【桌面快捷方式按钮】一键部署页底部快捷条新增「桌面快捷方式」按钮：点一下同时在桌面放置/刷新启动器（带分支+版本名，如「VODKA 启动器 v0.7.1」）与部署助手两个快捷方式，旧版本/旧分支的快捷方式自动清理；找不到 VODKA 目录时只放部署助手那个并弹窗说明原因。": "[Desktop Shortcuts button] A new \u201cDesktop Shortcuts\u201d button on the tools bar at the bottom of the One-Click Deployment page: one click places/refreshes both the launcher shortcut (named by branch + version, e.g. \u201cVODKA \u542f\u52a8\u5668 v0.7.1\u201d) and the deployment assistant shortcut on the desktop, cleaning up old-version/old-branch shortcuts automatically. If no VODKA folder is found, only the deployment assistant shortcut is placed and a dialog explains why.",
    "一键部署页底部快捷条有「桌面快捷方式」按钮，点一下同时在桌面放置/刷新启动器（带分支+版本名）与部署助手两个快捷方式，旧快捷方式自动清理；找不到 VODKA 目录时只放部署助手那个并弹窗说明。": "The tools bar at the bottom of the One-Click Deployment page has a \u201cDesktop Shortcuts\u201d button: one click places/refreshes both the launcher shortcut (named by branch + version) and the deployment assistant shortcut on the desktop, cleaning up old shortcuts automatically. If no VODKA folder is found, only the deployment assistant shortcut is placed and a dialog explains why.",
})

EXTRA.update({
    "目录不一致：可能装错地方": "Folder mismatch: may install to the wrong place",
    "改用启动器目录": "Use launcher folder",
    "仍用当前目录": "Keep current folder",
    "取消": "Cancel",
})

EXTRA.update({
"智能检测：点「自动查找」后汇总全部安装、显卡推荐与修复建议。": "Smart check: run Auto-find to summarize all installs, GPU advice and fix suggestions.",
})
EXTRA.update({
    "【桌面快捷方式】更新/回退与一键部署之后，桌面自动放对应分支+版本的启动器快捷方式（如从 Vodka Continued 1.1.3 回退官方 0.7.1，桌面就是「VODKA 启动器 v0.7.1」；Continued 是「Vodka Continued 启动器 v1.1.3」，RDNA 同理），旧版本/旧分支的启动器快捷方式自动清理，不再留一堆指错版本的快捷方式。": "[Desktop shortcut] After an update/rollback or one-click deployment, a launcher shortcut for the matching branch + version is placed on the desktop automatically (e.g. rolling back from Vodka Continued 1.1.3 to official 0.7.1 puts \u201cVODKA \u542f\u52a8\u5668 v0.7.1\u201d on the desktop; Continued is \u201cVodka Continued \u542f\u52a8\u5668 v1.1.3\u201d, RDNA likewise). Old-version/old-branch launcher shortcuts are cleaned up automatically, so no pile of shortcuts pointing at the wrong version is left behind.",
    "【启动器配置同步】真正部署/更新了全量包时，启动器配置同步指向刚部署版本的主程序（写前自动备份原配置），避免回退后启动器还指着旧分支 exe、着色器版本对不上崩溃；跳过解压、智能检测、运行库修复不会改配置，不冲掉 DLSS5+MFG 兼容补丁的设置。": "[Launcher config sync] When a full package is actually deployed/updated, the launcher config is synced to point at the just-deployed version's main executable (the original config is backed up first), so after a rollback the launcher no longer points at the old branch exe and crashes on shader version mismatch. Skipping extraction, smart detection and runtime repair do not change the config, so the DLSS5+MFG compat patch settings are not overwritten.",
    "已在桌面创建对应版本启动器快捷方式：": "Created the matching-version launcher shortcut on the desktop: ",
    "桌面快捷方式已创建：": "Desktop shortcut created: ",
    "桌面快捷方式：": "Desktop shortcut: ",
    "\n\n桌面快捷方式：\n": "\n\nDesktop shortcut:\n",
    "\n\n桌面快捷方式：创建失败，请查看更新日志手动创建": "\n\nDesktop shortcut: creation failed; check the update log to create it manually",
    "桌面快捷方式创建失败，请查看更新日志手动创建。": "Desktop shortcut creation failed; check the update log to create it manually.",
    "桌面快捷方式创建失败（更新本身已完成，可手动创建）：": "Desktop shortcut creation failed (the update itself is complete; create it manually): ",
    "启动器配置已同步指向刚部署的主程序：": "Launcher config synced to the just-deployed main executable: ",
    "（原配置备份：": " (original config backup: ",
    "启动器配置不存在（": "Launcher config does not exist (",
    "），跳过同步；首次打开启动器时会自己生成。": "); skipping sync; the launcher will create it on first open.",
    "启动器配置同步跳过：": "Launcher config sync skipped: ",
    "启动器配置同步失败（不影响已部署文件，请手动确认启动器指向 ": "Launcher config sync failed (deployed files are unaffected; please manually confirm the launcher points to ",
    "主程序不存在：": "Main executable does not exist: ",
    "启动器配置格式异常": "Launcher config format is invalid",
    "指定的启动器 ": "The specified launcher ",
    " 与同名前缀主程序不在目录里：": " and its same-prefix main executable are not in the folder: ",
    "新包里没找到成对的主程序与启动器，跳过启动器配置同步与桌面快捷方式。": "No matching main executable + launcher pair found in the new package; skipping launcher config sync and desktop shortcut.",
    "解压并安装运行库后，软件在桌面创建对应分支+版本的启动器快捷方式（如官方“VODKA 启动器 v0.7.1”、Vodka Continued“Vodka Continued 启动器 v1.1.3”、RDNA 同理），旧版本/旧分支的启动器快捷方式自动清理，启动器配置同步指向刚部署版本的主程序（写前备份原配置），并只打开对应启动器（不会自动启动游戏）；": "After extraction and runtime installation, the software creates a launcher shortcut for the matching branch + version on the Desktop (e.g. official \u201cVODKA \u542f\u52a8\u5668 v0.7.1\u201d, Vodka Continued \u201cVodka Continued \u542f\u52a8\u5668 v1.1.3\u201d, RDNA likewise), cleans up old-version/old-branch launcher shortcuts automatically, syncs the launcher config to the just-deployed version's main executable (backing up the original config first), and opens only the matching launcher (it does not start the game automatically); ",
    "更新/回退完成后桌面自动放对应分支+版本的启动器快捷方式（如从 Vodka Continued 1.1.3 回退官方 0.7.1，桌面就是“VODKA 启动器 v0.7.1”），旧版本/旧分支快捷方式自动清理，启动器配置同步指向刚更新版本的主程序（写前备份原配置）。": "After an update/rollback, a launcher shortcut for the matching branch + version is placed on the desktop automatically (e.g. rolling back from Vodka Continued 1.1.3 to official 0.7.1 puts \u201cVODKA \u542f\u52a8\u5668 v0.7.1\u201d on the desktop), old-version/old-branch shortcuts are cleaned up automatically, and the launcher config is synced to the just-updated version's main executable (original config backed up first). ",
})
_ALL = {**TRANSLATIONS, **EXTRA}
_HAN = re.compile(r"[\u4e00-\u9fff\ufffd]")
_SHIELD_PATTERNS = (
    re.compile(r"https?://[^\s\"'<>，。；、）)]+"),
    re.compile(r"[A-Za-z]:\\[^\s\"'<>|，。；、）)]+"),
    re.compile(r"%[A-Za-z_]+%\\[^\s\"'<>|，。；、）)]+"),
    re.compile(r"[^\s\"'<>|，。；、（）]*[\u4e00-\u9fff][^\s\"'<>|，。；、（）]*\.(?:lnk|txt|zip|7z|rar|dll|exe|asi|ini|json|log)", re.I),
)
_PUNCTUATION = (
    ("：", ": "), ("，", ", "), ("。", ". "), ("；", "; "), ("、", ", "),
    ("（", " ("), ("）", ")"), ("“", '"'), ("”", '"'), ("‘", "'"), ("’", "'"),
    ("《", '"'), ("》", '"'), ("！", "! "), ("？", "? "),
)


def set_language(language: str) -> str:
    global _language
    _language = language if language in LANGUAGES else "zh"
    return _language


def get_language() -> str:
    return _language


def _compiled():
    global _pattern
    if _pattern is None:
        keys = sorted((k for k in _ALL if len(k) >= 2), key=len, reverse=True)
        _pattern = re.compile("|".join(re.escape(k) for k in keys))
    return _pattern


def tr(text):
    """把一段中文界面文本翻成当前语言；中文模式原样返回。"""
    if _language != "en" or not isinstance(text, str) or not text or not _HAN.search(text):
        return text
    exact = _ALL.get(text)
    if exact is not None:
        return exact
    shielded = []

    def shield(match):
        shielded.append(match.group(0))
        return f"\ue000{len(shielded) - 1}\ue001"

    work = text
    for pattern in _SHIELD_PATTERNS:
        work = pattern.sub(shield, work)
    work = re.sub(r"第\s*(\d+)\s*步", r"Step \1", work)
    work = _compiled().sub(lambda m: _ALL.get(m.group(0), m.group(0)), work)
    for zh, en in _PUNCTUATION:
        work = work.replace(zh, en)
    work = re.sub(r" +([,.:;!?%)])", r"\1", work)
    work = re.sub(r"\( +", "(", work)
    work = re.sub(r": +\n", ":\n", work)
    work = re.sub(r"\. +\n", ".\n", work)
    for index, original in enumerate(shielded):
        work = work.replace(f"\ue000{index}\ue001", original)
    return work


# --------------------------------------------------------------------------- Qt 显示层

_patched = False


def install_qt_patches() -> None:
    """给 Qt 控件的文本设置方法加翻译层，动态文本（日志/状态/弹窗）也走 tr()。

    原始中文保存在控件属性里，切回中文时可完整恢复；逻辑读回的文本
    （路径输入框、驱动下拉框）不做翻译。
    """
    global _patched
    if _patched:
        return
    _patched = True
    _capture_raw_methods()
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QAbstractButton, QComboBox, QFileDialog, QLabel, QLineEdit,
        QMessageBox, QPlainTextEdit, QTextEdit, QTreeWidget, QWidget, QWidget,
    )

    def remember(widget, prop, original):
        try:
            widget.setProperty(prop, original)
        except Exception:
            pass

    orig_label_set_text = QLabel.setText

    def label_set_text(self, text):
        if isinstance(text, str):
            remember(self, "_i18n_text", text)
            text = tr(text)
        return orig_label_set_text(self, text)

    QLabel.setText = label_set_text

    orig_button_set_text = QAbstractButton.setText

    def button_set_text(self, text):
        if isinstance(text, str) and not self.property("_i18n_skip"):
            remember(self, "_i18n_text", text)
            text = tr(text)
        return orig_button_set_text(self, text)

    QAbstractButton.setText = button_set_text

    orig_set_tooltip = QWidget.setToolTip

    def set_tooltip(self, text):
        if isinstance(text, str) and text:
            remember(self, "_i18n_tip", text)
            text = tr(text)
        return orig_set_tooltip(self, text)

    QWidget.setToolTip = set_tooltip

    orig_set_title = QWidget.setWindowTitle

    def set_window_title(self, text):
        if isinstance(text, str) and text:
            remember(self, "_i18n_title", text)
            text = tr(text)
        return orig_set_title(self, text)

    QWidget.setWindowTitle = set_window_title

    for cls in (QLineEdit, QPlainTextEdit, QTextEdit):
        orig_placeholder = cls.setPlaceholderText

        def set_placeholder(self, text, _orig=orig_placeholder):
            if isinstance(text, str) and text:
                remember(self, "_i18n_placeholder", text)
                text = tr(text)
            return _orig(self, text)

        cls.setPlaceholderText = set_placeholder

    orig_append = QPlainTextEdit.appendPlainText

    def append_plain_text(self, text):
        return orig_append(self, tr(text) if isinstance(text, str) else text)

    QPlainTextEdit.appendPlainText = append_plain_text

    orig_add_item = QComboBox.addItem

    def combo_add_item(self, *args):
        if args and isinstance(args[0], str) and not self.property("_i18n_skip"):
            originals = list(self.property("_i18n_items") or [])
            originals.append(args[0])
            remember(self, "_i18n_items", originals)
            args = (tr(args[0]),) + args[1:]
        return orig_add_item(self, *args)

    QComboBox.addItem = combo_add_item

    orig_set_item_text = QComboBox.setItemText

    def combo_set_item_text(self, index, text):
        if isinstance(text, str) and not self.property("_i18n_skip"):
            originals = list(self.property("_i18n_items") or [])
            while len(originals) <= index:
                originals.append("")
            originals[index] = text
            remember(self, "_i18n_items", originals)
            text = tr(text)
        return orig_set_item_text(self, index, text)

    QComboBox.setItemText = combo_set_item_text

    orig_header_labels = QTreeWidget.setHeaderLabels

    def set_header_labels(self, labels):
        labels = list(labels)
        remember(self, "_i18n_header", labels)
        return orig_header_labels(self, [tr(str(label)) for label in labels])

    QTreeWidget.setHeaderLabels = set_header_labels

    orig_add_top = QTreeWidget.addTopLevelItem

    def add_top_level_item(self, item):
        _translate_tree_item(item, Qt)
        return orig_add_top(self, item)

    QTreeWidget.addTopLevelItem = add_top_level_item

    def message_box(icon, parent, title, text, buttons, default_button):
        box = QMessageBox(parent)
        box.setIcon(icon)
        if title:
            orig_set_title(box, tr(str(title)))
        if text:
            box.setText(tr(str(text)))
        box.setStandardButtons(buttons)
        if default_button:
            box.setDefaultButton(default_button)
        for standard, label in (
            (QMessageBox.Yes, "Yes"), (QMessageBox.No, "No"),
            (QMessageBox.Ok, "OK"), (QMessageBox.Cancel, "Cancel"),
            (QMessageBox.Close, "Close"), (QMessageBox.Save, "Save"),
            (QMessageBox.Open, "Open"),
        ):
            button = box.button(standard)
            if button is not None and _language == "en":
                orig_button_set_text(button, label)
        box.exec()
        clicked = box.clickedButton()
        for standard in (QMessageBox.Yes, QMessageBox.No, QMessageBox.Ok,
                         QMessageBox.Cancel, QMessageBox.Close,
                         QMessageBox.Save, QMessageBox.Open):
            if clicked is not None and box.button(standard) is clicked:
                return standard
        return QMessageBox.NoButton

    def _static(icon):
        def run(parent, title, text, buttons=QMessageBox.Ok, default_button=QMessageBox.NoButton):
            return message_box(icon, parent, title, text, buttons, default_button)
        return staticmethod(run)

    QMessageBox.information = _static(QMessageBox.Information)
    QMessageBox.warning = _static(QMessageBox.Warning)
    QMessageBox.critical = _static(QMessageBox.Critical)
    QMessageBox.question = _static(QMessageBox.Question)

    def patch_file_dialog(name):
        original = getattr(QFileDialog, name)

        def run(*args, **kwargs):
            args = list(args)
            if len(args) >= 2 and isinstance(args[1], str):
                args[1] = tr(args[1])
            if "caption" in kwargs:
                kwargs["caption"] = tr(str(kwargs["caption"]))
            if len(args) >= 4 and isinstance(args[3], str):
                args[3] = tr(args[3])
            if "filter" in kwargs:
                kwargs["filter"] = tr(str(kwargs["filter"]))
            return original(*args, **kwargs)

        setattr(QFileDialog, name, staticmethod(run))

    for name in ("getExistingDirectory", "getOpenFileName", "getOpenFileNames", "getSaveFileName"):
        patch_file_dialog(name)


def _translate_tree_item(item, qt=None) -> None:
    if qt is None:
        from PySide6.QtCore import Qt as qt
    role = qt.UserRole + 77
    for column in range(item.columnCount()):
        original = item.data(column, role)
        if not isinstance(original, str):
            original = item.text(column)
            item.setData(column, role, original)
        item.setText(column, tr(original))
    for index in range(item.childCount()):
        _translate_tree_item(item.child(index), qt)


def apply_to_widget(root) -> None:
    """把 root 及其子控件的现有文本按当前语言重刷一遍（语言切换 / 新弹窗时调用）。"""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import (
        QAbstractButton, QComboBox, QLabel, QLineEdit, QPlainTextEdit,
        QTextEdit, QTreeWidget, QWidget,
    )

    _capture_raw_methods()
    widgets = [root] + root.findChildren(QWidget)
    for widget in widgets:
        if widget.property("_i18n_skip"):
            continue
        title = widget.property("_i18n_title")
        if isinstance(title, str) and title:
            _raw_window_title(widget, tr(title))
        elif widget is root and widget.windowTitle():
            original = widget.windowTitle()
            widget.setProperty("_i18n_title", original)
            _raw_window_title(widget, tr(original))
        tip = widget.property("_i18n_tip")
        if isinstance(tip, str) and tip:
            _raw_tooltip(widget, tr(tip))
        elif widget.toolTip():
            original = widget.toolTip()
            widget.setProperty("_i18n_tip", original)
            _raw_tooltip(widget, tr(original))
        if isinstance(widget, (QLabel, QAbstractButton)):
            original = widget.property("_i18n_text")
            if not isinstance(original, str):
                original = widget.text()
                widget.setProperty("_i18n_text", original)
            if original:
                # 直接调基类方法，避免补丁层把译文记成原文
                if isinstance(widget, QLabel):
                    _raw_label_set_text(widget, tr(original))
                else:
                    _raw_button_set_text(widget, tr(original))
            # 英文更长：固定宽度的字段标题/进度文本适当放宽
            width = widget.property("_i18n_width")
            if not isinstance(width, int):
                width = widget.minimumWidth() if widget.minimumWidth() == widget.maximumWidth() else 0
                widget.setProperty("_i18n_width", width)
            if width in (112, 180, 200):
                widget.setFixedWidth(int(width * 1.45) if _language == "en" else width)
        if isinstance(widget, (QLineEdit, QPlainTextEdit, QTextEdit)):
            original = widget.property("_i18n_placeholder")
            if not isinstance(original, str):
                original = widget.placeholderText()
                widget.setProperty("_i18n_placeholder", original)
            if original:
                for cls in type(widget).__mro__:
                    raw = _raw_placeholder_by_class.get(cls)
                    if raw is not None:
                        raw(widget, tr(original))
                        break
        if isinstance(widget, QComboBox):
            originals = widget.property("_i18n_items")
            if not isinstance(originals, (list, tuple)):
                originals = [widget.itemText(i) for i in range(widget.count())]
                widget.setProperty("_i18n_items", list(originals))
            current = widget.currentIndex()
            widget.blockSignals(True)
            for index, original in enumerate(originals):
                if index < widget.count():
                    _raw_combo_set_item_text(widget, index, tr(str(original)))
            if current >= 0:
                widget.setCurrentIndex(current)
            widget.blockSignals(False)
        if isinstance(widget, QTreeWidget):
            header = widget.property("_i18n_header")
            if isinstance(header, (list, tuple)) and header:
                _raw_header_labels(widget, [tr(str(label)) for label in header])
            for index in range(widget.topLevelItemCount()):
                _translate_tree_item(widget.topLevelItem(index), Qt)


# 补丁前的原始方法（apply_to_widget 用，避免把译文当原文记下来）
_raw_label_set_text = None
_raw_button_set_text = None
_raw_placeholder_by_class = {}
_raw_combo_set_item_text = None
_raw_header_labels = None
_raw_window_title = None
_raw_tooltip = None


def _capture_raw_methods() -> None:
    global _raw_label_set_text, _raw_button_set_text
    global _raw_combo_set_item_text, _raw_header_labels, _raw_window_title, _raw_tooltip
    if _raw_label_set_text is not None:
        return
    from PySide6.QtWidgets import QAbstractButton, QComboBox, QLabel, QLineEdit, QPlainTextEdit, QTextEdit, QTreeWidget, QWidget
    _raw_label_set_text = QLabel.setText
    _raw_button_set_text = QAbstractButton.setText
    for cls in (QLineEdit, QPlainTextEdit, QTextEdit):
        _raw_placeholder_by_class[cls] = cls.setPlaceholderText
    _raw_combo_set_item_text = QComboBox.setItemText
    _raw_header_labels = QTreeWidget.setHeaderLabels
    _raw_window_title = QWidget.setWindowTitle
    _raw_tooltip = QWidget.setToolTip


