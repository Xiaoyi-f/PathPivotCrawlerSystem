"""
requests 型爬虫基类测试

覆盖 _make_jd、parse_html、_session 连接池、get/post、fetch_detail、fetch_details_concurrent
"""
from unittest.mock import MagicMock

import requests
from bs4 import BeautifulSoup

from app.crawler.base import BaseCrawler


class DummyCrawler(BaseCrawler):
    source_key = "dummy"
    source_name = "测试源"

    def crawl(self, keyword, city=None, page=1, limit=20):
        return []


def test_make_jd_defaults():
    c = DummyCrawler()
    jd = c._make_jd()
    assert jd["source"] == "dummy"
    assert jd["source_name"] == "测试源"
    assert jd["job_title"] == ""
    assert jd["job_tags"] == []
    assert jd["skills"] == []
    assert jd["crawled_at"]


def test_make_jd_override_fields():
    c = DummyCrawler()
    jd = c._make_jd(job_title="Java", city="北京", job_desc="职责")
    assert jd["job_title"] == "Java"
    assert jd["city"] == "北京"
    assert jd["job_desc"] == "职责"


def test_parse_html_returns_soup():
    soup = BaseCrawler.parse_html("<html><body><p>hi</p></body></html>")
    assert isinstance(soup, BeautifulSoup)
    assert soup.find("p").text == "hi"


def test_session_returns_requests_session():
    c = DummyCrawler()
    s = c._session()
    assert isinstance(s, requests.Session)


def test_get_uses_session(monkeypatch):
    c = DummyCrawler()
    fake_session = MagicMock()
    resp = MagicMock()
    fake_session.get.return_value = resp
    monkeypatch.setattr(c, "_session", lambda: fake_session)
    result = c.get("http://example.com")
    assert result is resp
    fake_session.get.assert_called_once()
    resp.raise_for_status.assert_called_once()


def test_post_uses_session(monkeypatch):
    c = DummyCrawler()
    fake_session = MagicMock()
    resp = MagicMock()
    fake_session.post.return_value = resp
    monkeypatch.setattr(c, "_session", lambda: fake_session)
    result = c.post("http://example.com", json={"k": "v"})
    assert result is resp
    fake_session.post.assert_called_once()


def test_fetch_detail_returns_text(monkeypatch):
    c = DummyCrawler()
    fake_resp = MagicMock()
    fake_resp.text = "<html>详情</html>"
    monkeypatch.setattr(c, "get", lambda url, **kw: fake_resp)
    assert c.fetch_detail("http://detail") == "<html>详情</html>"


def test_fetch_detail_failure_returns_none(monkeypatch):
    c = DummyCrawler()

    def boom(url, **kw):
        raise RuntimeError("network down")

    monkeypatch.setattr(c, "get", boom)
    assert c.fetch_detail("http://detail") is None


def test_fetch_details_concurrent_empty():
    c = DummyCrawler()
    assert c.fetch_details_concurrent([]) == []


def test_fetch_details_concurrent_aligns_results(monkeypatch):
    c = DummyCrawler()
    urls = ["http://a", "http://b", "http://c"]

    def fake_fetch(url):
        return "html_" + url

    monkeypatch.setattr(c, "fetch_detail", fake_fetch)
    results = c.fetch_details_concurrent(urls, max_workers=3)
    assert results == ["html_http://a", "html_http://b", "html_http://c"]
