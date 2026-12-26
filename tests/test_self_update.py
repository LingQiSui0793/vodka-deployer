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
