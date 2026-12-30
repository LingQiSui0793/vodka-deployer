"""Build Vodka一键部署助手 v1.9.5 portable package (run on the desktop PC, D:\\gta\\VodkaDeployer-dev)."""
import hashlib
import json
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

# 按脚本位置推导路径：Blake 把源码挪到了桌面「文件」文件夹里，写死旧路径会打错地方。
# zip + SHA256SUMS.txt 输出到源码目录的上两级（台式机 D:\\gta）。
PROJECT = Path(__file__).resolve().parent
WORKSPACE = PROJECT.parent
DESKTOP = WORKSPACE.parent
VERSION = "1.9.5"
APP_DIR_NAME = "Vodka一键部署助手"
DIST = WORKSPACE / "dist-v1.9.5"
BUILD = WORKSPACE / "build-v1.9.5"
PORTABLE_ROOT = WORKSPACE / f"portable-staging-v{VERSION}"
PORTABLE_APP = PORTABLE_ROOT / f"Vodka一键部署助手-v{VERSION}"
ZIP_PATH = DESKTOP / f"VodkaDeployer-portable-v{VERSION}.zip"
OLD_PORTABLE = DESKTOP / "Vodka一键部署助手-便携版-v1.7.0" / "Vodka一键部署助手-v1.7.0"
LOG = PROJECT / "build-v1.9.5.log"


def log(msg):
    print(msg, flush=True)
    with LOG.open("a", encoding="utf-8") as fh:
        fh.write(str(msg) + "\n")


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    LOG.write_text("", encoding="utf-8")
    log(f"python: {sys.executable} {sys.version.split()[0]}")
    if PORTABLE_ROOT.exists():
        shutil.rmtree(PORTABLE_ROOT)

    log("== PyInstaller build ==")
    cmd = [sys.executable, "-m", "PyInstaller", str(PROJECT / "VodkaDeployer.spec"),
           "--noconfirm", "--distpath", str(DIST), "--workpath", str(BUILD)]
    log(" ".join(cmd))
    proc = subprocess.run(cmd, cwd=str(WORKSPACE))
    if proc.returncode != 0:
        log(f"ABORT: PyInstaller failed rc={proc.returncode}")
        return proc.returncode

    built = DIST / APP_DIR_NAME
    exe = built / f"{APP_DIR_NAME}.exe"
    if not exe.exists():
        log(f"ABORT: exe not found: {exe}")
        return 3
    log(f"built exe: {exe} ({exe.stat().st_size} bytes)")

    log("== assemble portable folder ==")
    PORTABLE_APP.mkdir(parents=True)
    shutil.copytree(built, PORTABLE_APP, dirs_exist_ok=True)
    shutil.copy2(PROJECT / "使用说明.txt", PORTABLE_APP / "Vodka一键部署助手-使用说明.txt")
    if OLD_PORTABLE.exists():
        for png in OLD_PORTABLE.glob("*.png"):
            shutil.copy2(png, PORTABLE_APP / png.name)
            log(f"preview copied: {png.name}")

    log("== smoke: exe --self-check ==")
    check_json = PROJECT / "artifacts" / "final-exe-smoke-v1.9.5.json"
    proc = subprocess.run([str(PORTABLE_APP / f"{APP_DIR_NAME}.exe"), "--self-check", str(check_json)],
                          timeout=300)
    log(f"self-check rc={proc.returncode}")
    if check_json.exists():
        data = json.loads(check_json.read_text(encoding="utf-8"))
        log("self-check: " + json.dumps(data, ensure_ascii=False)[:2000])

    log("== SHA256 list ==")
    lines = [f"Vodka一键部署助手 v{VERSION} SHA256", ""]
    for path in sorted(PORTABLE_APP.iterdir()):
        if path.is_file():
            lines.append(f"{sha256(path)}  {path.name}")
    (PORTABLE_APP / f"Vodka一键部署助手-v{VERSION}-SHA256.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8")

    log("== zip portable package ==")
    with zipfile.ZipFile(ZIP_PATH, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for path in sorted(PORTABLE_APP.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(PORTABLE_ROOT))
    log(f"zip: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")
    zip_sha = sha256(ZIP_PATH)
    log(f"zip sha256: {zip_sha}")
    sums = DESKTOP / "SHA256SUMS.txt"
    sums.write_text(f"{zip_sha}  {ZIP_PATH.name}\n", encoding="utf-8")
    log(f"release zip (ascii name): {ZIP_PATH}")
    shutil.rmtree(PORTABLE_ROOT)
    log("staging folder removed; desktop keeps only the english zip + SHA256SUMS.txt")
    log(f"release sums: {sums} (upload together with the zip to GitHub Releases)")
    log("DONE")
    return 0


if __name__ == "__main__":
    try:
        rc = main()
    except Exception as exc:  # noqa: BLE001
        log(f"FAILED: {exc!r}")
        rc = 1
    print(f"Build finished rc={rc}")
    raise SystemExit(rc)
