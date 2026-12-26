"""GitHub 原仓库更新 / Mod 压缩包自动部署的离线测试（不联网）。"""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import modifier_updates as mu


def make_zip(path, entries):
    with zipfile.ZipFile(path, "w") as z:
        for name, data in entries.items():
            z.writestr(name, data)
    return path


def make_vodka_dir(path):
    path.mkdir(parents=True, exist_ok=True)
    (path / "vodka.exe").write_bytes(b"MZ")
    (path / "vodka-launcher.exe").write_bytes(b"MZ")
    return path


def test_normalize_release_picks_right_assets():
    raw = {
        "tag_name": "v4.3.2", "name": "Menyoo DX12 v4.3.2",
        "published_at": "2026-12-18T00:00:00Z", "html_url": "https://example.invalid/r",
        "body": "notes",
        "assets": [
            {"name": "Menyoo-Online-v4.3.2-Windows-x64.zip", "browser_download_url": "https://example.invalid/online", "size": 1},
            {"name": "Menyoo-DX12-v4.3.2-Windows-x64.zip", "browser_download_url": "https://example.invalid/full", "size": 2},
            {"name": "SHA256SUMS.txt", "browser_download_url": "https://example.invalid/sums", "size": 3},
        ],
    }
    rel = mu.normalize_release("menyoo", raw)
    assert rel["author"] == "joeplenty"
    assert rel["repo_url"] == "https://github.com/joeplenty/menyoo-dx12"
    assert rel["version"] == "4.3.2"
    assert rel["asset"]["name"] == "Menyoo-DX12-v4.3.2-Windows-x64.zip"
    assert rel["sums"]["name"] == "SHA256SUMS.txt"

    raw2 = {
        "tag_name": "v0.15.0-alpha", "name": "Kerosene 0.15.0-alpha", "body": "",
        "assets": [
            {"name": "Kerosene-0.15.0-alpha-victory-darner.zip", "browser_download_url": "https://example.invalid/vd", "size": 1},
            {"name": "Kerosene-0.15.0-alpha-larp.zip", "browser_download_url": "https://example.invalid/larp", "size": 2},
            {"name": "Kerosene-0.15.0-alpha-SHA256SUMS.txt", "browser_download_url": "https://example.invalid/sums", "size": 3},
        ],
    }
    rel2 = mu.normalize_release("kerosene", raw2)
    assert rel2["author"] == "ACDevkit"
    assert rel2["asset"]["name"].endswith("-larp.zip")
    assert rel2["sums"]["name"].endswith("-SHA256SUMS.txt")


def test_detect_and_deploy_menyoo_upstream(tmp_path):
    pkg = make_zip(tmp_path / "Menyoo-DX12-v9.9.9-Windows-x64.zip", {
        "Menyoo-DX12-v9.9.9-Windows-x64/bins/both/MenyooDX12.dll": b"both",
        "Menyoo-DX12-v9.9.9-Windows-x64/bins/trainer/dxgi.dll": b"trainer",
        "Menyoo-DX12-v9.9.9-Windows-x64/bins/online/dxgi.dll": b"online",
        "Menyoo-DX12-v9.9.9-Windows-x64/menyooStuff/version.txt": "v9.9.9\r\n",
        "Menyoo-DX12-v9.9.9-Windows-x64/menyooStuff/languages/zh-CN.json": "{}",
        "Menyoo-DX12-v9.9.9-Windows-x64/addons/menyoo_chaos_pack.dll": b"chaos",
        "Menyoo-DX12-v9.9.9-Windows-x64/LICENSE": "MIT",
    })
    assert mu.detect_archive_kind(pkg)["kind"] == "menyoo"
    target = make_vodka_dir(tmp_path / "vodka")
    result = mu.deploy_archive(pkg, target, mode="both", with_chaos=True, log=lambda *_: None)
    assert result["status"] == "installed"
    assert result["version"] == "9.9.9"
    assert (target / "mods" / "MenyooDX12.dll").read_bytes() == b"both"
    assert (target / "mods" / "menyooStuff" / "plugins" / "menyoo_chaos_pack.dll").is_file()
    # 重复的修改器包：同版本再拖一次直接跳过
    again = mu.deploy_archive(pkg, target, mode="both", with_chaos=True, log=lambda *_: None)
    assert again["status"] == "latest"
    assert again.get("duplicate_skipped") is True


def test_detect_and_deploy_kerosene_upstream(tmp_path):
    pkg = make_zip(tmp_path / "Kerosene-9.9.9-alpha-larp.zip", {
        "bin/xinput1_4.dll": b"loader",
        "sdl3/SDL3.dll": b"sdl",
        "mods/ViceHook.dll": b"vice",
        "mods/Kerosene.asi": b"asi",
        "mods/Kerosene/locales/zh-CN.ini": "x",
        "licenses/Kerosene-LICENSE.txt": "MIT",
    })
    detected = mu.detect_archive_kind(pkg)
    assert detected["kind"] == "kerosene"
    assert detected["version"] == "9.9.9-alpha"
    target = make_vodka_dir(tmp_path / "vodka")
    result = mu.deploy_archive(pkg, target, log=lambda *_: None)
    assert result["status"] == "installed"
    assert result["version"] == "9.9.9-alpha"
    assert (target / "xinput1_4.dll").read_bytes() == b"loader"
    assert (target / "mods" / "Kerosene" / "version.txt").read_text().strip() == "9.9.9-alpha"
    # SDL3 不应被无条件部署（会关掉 DualSense 等效果）
    assert not (target / "SDL3.dll").exists()
    again = mu.deploy_archive(pkg, target, log=lambda *_: None)
    assert again.get("duplicate_skipped") is True


def test_generic_mod_archive(tmp_path):
    pkg = make_zip(tmp_path / "cool-mod.zip", {
        "cool.dll": b"dll",
        "data/config.ini": "x",
    })
    assert mu.detect_archive_kind(pkg)["kind"] == "custom"
    target = make_vodka_dir(tmp_path / "vodka")
    result = mu.deploy_archive(pkg, target, log=lambda *_: None)
    assert result["status"] == "installed"
    assert (target / "mods" / "cool-mod" / "cool.dll").is_file()


def _fake_vodka(tmp_path):
    root = tmp_path / "vodka"
    root.mkdir()
    (root / "vodka.exe").write_bytes(b"x")
    (root / "vodka-launcher.exe").write_bytes(b"x")
    return root


def test_scripts_and_update_structure_land_at_root(tmp_path):
    import custom_mod
    root = _fake_vodka(tmp_path)
    pkg = tmp_path / "scriptmod.zip"
    with zipfile.ZipFile(pkg, "w") as z:
        z.writestr("scripts/MyMod.cs", "code")
        z.writestr("update/x64/dlcpacks/mymod/dlc.rpf", "rpf")
    result = custom_mod.deploy(pkg, root, log=lambda *_: None)
    assert (root / "scripts/MyMod.cs").exists()
    assert (root / "update/x64/dlcpacks/mymod/dlc.rpf").exists()
    assert result["status"] in ("deployed", "ok", "done") or result["new"] == 2


def test_loose_asi_lands_in_mods_root(tmp_path):
    import custom_mod
    root = _fake_vodka(tmp_path)
    pkg = tmp_path / "TrainerX.zip"
    with zipfile.ZipFile(pkg, "w") as z:
        z.writestr("TrainerX.asi", "asi")
        z.writestr("TrainerX.ini", "ini")
    custom_mod.deploy(pkg, root, log=lambda *_: None)
    assert (root / "mods/TrainerX.asi").exists()
    assert (root / "mods/TrainerX.ini").exists()


def test_oiv_package_uses_assembly_targets(tmp_path):
    import custom_mod
    root = _fake_vodka(tmp_path)
    pkg = tmp_path / "CarMod.oiv"
    assembly = """<?xml version="1.0"?>
<package><metadata><name>CarMod</name></metadata><content>
<add source="content/car.yft" target="mods/update/x64/dlcpacks/carmod/car.yft"/>
</content></package>"""
    with zipfile.ZipFile(pkg, "w") as z:
        z.writestr("assembly.xml", assembly)
        z.writestr("content/car.yft", "yft")
    custom_mod.deploy(pkg, root, log=lambda *_: None)
    assert (root / "mods/update/x64/dlcpacks/carmod/car.yft").exists()


def test_7z_menyoo_detected_and_deployed(tmp_path):
    import py7zr
    import modifier_updates
    root = _fake_vodka(tmp_path)
    src = tmp_path / "src"
    (src / "bins/both").mkdir(parents=True)
    (src / "menyooStuff").mkdir(parents=True)
    (src / "bins/both/MenyooDX12.dll").write_bytes(b"dll")
    (src / "menyooStuff/version.txt").write_text("v9.9.9")
    pkg = tmp_path / "Menyoo-DX12-v9.9.9.7z"
    with py7zr.SevenZipFile(pkg, "w") as z:
        z.write(src / "bins/both/MenyooDX12.dll", "bins/both/MenyooDX12.dll")
        z.write(src / "menyooStuff/version.txt", "menyooStuff/version.txt")
    detected = modifier_updates.detect_archive_kind(pkg)
    assert detected["kind"] == "menyoo"
    result = modifier_updates.deploy_archive(pkg, root, log=lambda *_: None)
    assert (root / "mods/MenyooDX12.dll").exists()
    assert result["version"] == "9.9.9"
