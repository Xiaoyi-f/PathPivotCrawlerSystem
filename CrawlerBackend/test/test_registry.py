"""
爬虫注册表测试

覆盖 list_sources / get_crawler / get_login_info
"""
from app.crawler.base import BaseCrawler
from app.crawler.browser import BrowserCrawler
from app.crawler.registry import get_crawler, get_login_info, list_sources

EXPECTED_KEYS = ["guopin", "public_job", "boss", "zhilian", "liepin", "job51", "nowcoder"]


def test_list_sources_returns_all():
    keys = list_sources()
    assert set(keys) == set(EXPECTED_KEYS)
    assert len(keys) == 7


def test_get_crawler_each_key():
    browser_keys = {"zhilian", "job51"}
    for key in EXPECTED_KEYS:
        crawler = get_crawler(key)
        assert crawler is not None
        assert crawler.source_key == key
        if key in browser_keys:
            assert isinstance(crawler, BrowserCrawler)
        else:
            assert isinstance(crawler, BaseCrawler)


def test_get_crawler_unknown_returns_none():
    assert get_crawler("not_exist") is None


def test_get_login_info_for_browser_source():
    info = get_login_info("zhilian")
    assert info["login_supported"] is True


def test_get_login_info_boss_cookie_import():
    info = get_login_info("boss")
    assert info["login_supported"] is False
    assert info["login_required"] is True
    assert info["cookie_import_supported"] is True


def test_get_login_info_liepin_no_login():
    info = get_login_info("liepin")
    assert info["login_supported"] is False
    assert info["login_required"] is False
    assert info["cookie_import_supported"] is False


def test_get_login_info_for_requests_source():
    info = get_login_info("guopin")
    assert info["login_supported"] is False


def test_get_login_info_nowcoder_no_login():
    info = get_login_info("nowcoder")
    assert info["login_supported"] is False
    assert info["login_required"] is False
    assert info["cookie_import_supported"] is False


def test_get_login_info_unknown_returns_none():
    assert get_login_info("not_exist") is None
