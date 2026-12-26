from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

project = Path(SPEC).resolve().parent
hidden = []
for package in ("py7zr", "requests"):
    hidden += collect_submodules(package)

a = Analysis(
    [str(project / "app.py")],
    pathex=[str(project)],
    binaries=[],
    datas=[(str(project / "assets"), "assets")],
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
        "PySide6.Qt3DCore", "PySide6.QtMultimedia", "tkinter"
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
# 目录版（onedir）：启动时不再把 ~800MB 资源解压到临时目录，窗口可秒开
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Vodka一键部署助手",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project / "assets" / "icon.ico"),
    version=str(project / "version_info.txt"),
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Vodka一键部署助手",
)
