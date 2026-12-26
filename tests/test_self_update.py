import self_update


def test_normalize_release_picks_portable_zip_and_sums():
    raw = {"tag_name": "v1.9.0", "name": "v1.9.0", "body": "notes",
           "published_at": "2026-12-28T00:00:00Z", "html_url": "https://example/r",
           "assets": [
               {"name": "source.zip", "browser_download_url": "u1", "size": 1},
               {"name": "Vodka一键部署助手-便携版-v1.9.0.zip", "browser_download_url": "u2", "size": 2},
               {"name": "SHA256SUMS.txt", "browser_download_url": "u3", "size": 3}]}
    rel = self_update.normalize_release(raw)
    assert rel["version"] == "1.9.0"
    assert rel["asset"]["browser_download_url"] == "u2"
    assert rel["sums"]["browser_download_url"] == "u3"
    assert rel["author"] == "LingQiSui0793"


def test_is_newer():
    assert self_update.is_newer("1.8.1", "1.8.0")
    assert not self_update.is_newer("1.8.1", "1.8.1")
    assert not self_update.is_newer("1.8.0", "1.8.1")


def test_feature_request_url_prefills_issue():
    url = self_update.feature_request_url("备份存档", "一键备份", "换电脑", "QQ123", "1.8.1")
    assert url.startswith("https://github.com/LingQiSui0793/vodka-deployer/issues/new?")
    assert "template=feature_request.yml" in url


def test_fallback_latest_builds_asset_urls(monkeypatch):
    import modifier_updates
    monkeypatch.setattr(modifier_updates, "latest_tag_via_redirect", lambda url, timeout=20.0: "v9.9.9")
    rel = self_update._fallback_latest(403)
    assert rel["version"] == "9.9.9"
    assert rel["asset"]["name"] == "VodkaDeployer-portable-v9.9.9.zip"
    assert rel["asset"]["browser_download_url"].endswith("/releases/download/v9.9.9/VodkaDeployer-portable-v9.9.9.zip")
    assert rel["sums"]["name"] == "SHA256SUMS.txt"


def test_modifier_fallback_release_names(monkeypatch):
    import modifier_updates
    monkeypatch.setattr(modifier_updates, "latest_tag_via_redirect", lambda url, timeout=20.0: "v4.3.2")
    rel = modifier_updates._fallback_release("menyoo", 5)
    assert rel["asset"]["name"] == "Menyoo-DX12-v4.3.2-Windows-x64.zip"
    monkeypatch.setattr(modifier_updates, "latest_tag_via_redirect", lambda url, timeout=20.0: "v0.15.0-alpha")
    rel = modifier_updates._fallback_release("kerosene", 5)
    assert rel["asset"]["name"] == "Kerosene-0.15.0-alpha-larp.zip"
    assert rel["sums"]["name"] == "Kerosene-0.15.0-alpha-SHA256SUMS.txt"
