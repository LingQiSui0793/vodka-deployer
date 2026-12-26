# VODKA 一键部署助手 / VODKA One-Click Deployment Assistant

GTA V 增强版 VODKA 启动器的一键部署工具：全量包部署、运行库检查修复、虚拟内存设置、
修改器部署与 GitHub 更新、拖拽 Mod 压缩包自动部署，中英文界面。

- 下载：见 [Releases](../../releases) 的便携版 ZIP
- 功能申请：点工具右上角「功能申请」，或直接在 [Issues](../../issues) 提交
- 云端更新：工具内「检查软件更新」从本仓库 Releases 自动更新（SHA256 校验）

## 修改器与文档致谢
- Menyoo DX12：原作者 [joeplenty](https://github.com/joeplenty/menyoo-dx12)
- Kerosene：原作者 [ACDevkit](https://github.com/ACDevkit/Kerosene)
- Mod 文档：重生游戏（抖音） https://www.kdocs.cn/l/caDJjXJjKZMO

## 从源码构建
需要 Python 3.12 与 `requirements.txt` 依赖。内嵌资源（运行库离线包、修改器载荷、
教程视频、字体图片）体积过大未放入源码仓库，构建前需把 `assets/` 补齐，
再运行 `pyinstaller VodkaDeployer.spec`。
