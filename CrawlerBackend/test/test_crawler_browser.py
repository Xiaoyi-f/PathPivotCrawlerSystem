"""
playwright 型爬虫基类测试

覆盖 _make_jd、parse_detail 默认、_enrich_details 回填、_fetch_detail_one 无 url
"""
from app.crawler.browser import BrowserCrawler


class DummyBrowserCrawler(BrowserCrawler):
    source_key = "dummy_browser"
    source_name = "测试浏览器源"

    def build_url(self, keyword, city, page):
        return "http://example.com/search"

    def parse_page(self, page, keyword, city, limit):
        return []


def test_make_jd_defaults():
    c = DummyBrowserCrawler()
    jd = c._make_jd(job_title="Java")
    assert jd["source"] == "dummy_browser"
    assert jd["job_title"] == "Java"
    assert jd["crawled_at"]


def test_parse_detail_default_none():
    c = DummyBrowserCrawler()
    assert c.parse_detail(None) == (None, None)


def test_enrich_details_backfills(monkeypatch):
    c = DummyBrowserCrawler()
    items = [{"job_title": "a", "source_url": "http://x"}]
    monkeypatch.setattr(c, "_fetch_detail_one", lambda it: ("职责", "要求"))
    c._enrich_details(items, max_workers=2)
    assert items[0]["job_desc"] == "职责"
    assert items[0]["job_requirements"] == "要求"


def test_enrich_details_skip_when_no_pending():
    c = DummyBrowserCrawler()
    items = [{"job_title": "a", "job_desc": "已有", "source_url": "http://x"}]
    result = c._enrich_details(items)
    assert result is items


def test_fetch_detail_one_no_url():
    c = DummyBrowserCrawler()
    assert c._fetch_detail_one({"job_title": "a"}) == (None, None)
