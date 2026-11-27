"""
服务编排层测试

覆盖 crawl、crawl_multi 并发与容错、crawl_source_multi_page、clean、_load_raw
"""
from unittest.mock import MagicMock

import pytest

from app.schemas import CrawlTask
from app.services import CrawlService
from app.storage.local import LocalStorage
from app.storage.mongo import MongoStorage


def _service(temp_dir):
    svc = CrawlService()
    svc.local = LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir)
    svc.mongo = MongoStorage(uri="")
    svc.mysql = MagicMock()
    return svc


def test_crawl_orchestrates(monkeypatch, temp_dir):
    svc = _service(temp_dir)
    fake_crawler = MagicMock()
    fake_crawler.crawl.return_value = [{"job_title": "x"}]
    monkeypatch.setattr("app.services.get_crawler", lambda key: fake_crawler)

    result = svc.crawl(CrawlTask(source_key="guopin", keyword="Java"))
    assert result["count"] == 1
    assert result["mongo_inserted"] == 0
    fake_crawler.crawl.assert_called_once()


def test_crawl_status_ok(monkeypatch, temp_dir):
    """有数据时 status=ok 且 error 为空"""
    svc = _service(temp_dir)
    fake_crawler = MagicMock()
    fake_crawler.crawl.return_value = [{"job_title": "x"}]
    fake_crawler.last_error = None
    monkeypatch.setattr("app.services.get_crawler", lambda key: fake_crawler)

    result = svc.crawl(CrawlTask(source_key="guopin", keyword="Java"))
    assert result["status"] == "ok"
    assert result["error"] is None


def test_crawl_status_failed_with_error(monkeypatch, temp_dir):
    """爬虫带失败原因时 status=failed 且回传结构化 error"""
    svc = _service(temp_dir)
    fake_crawler = MagicMock()
    fake_crawler.crawl.return_value = []
    fake_crawler.last_error = {"code": "risk_control", "reason": "触发风控", "recoverable": False}
    monkeypatch.setattr("app.services.get_crawler", lambda key: fake_crawler)

    result = svc.crawl(CrawlTask(source_key="boss", keyword="Java"))
    assert result["status"] == "failed"
    assert result["error"]["code"] == "risk_control"
    assert result["error"]["recoverable"] is False


def test_crawl_status_empty_no_result(monkeypatch, temp_dir):
    """无数据且无失败原因时 status=empty 并兜底 no_result"""
    svc = _service(temp_dir)
    fake_crawler = MagicMock()
    fake_crawler.crawl.return_value = []
    fake_crawler.last_error = None
    monkeypatch.setattr("app.services.get_crawler", lambda key: fake_crawler)

    result = svc.crawl(CrawlTask(source_key="guopin", keyword="不存在"))
    assert result["status"] == "empty"
    assert result["error"]["code"] == "no_result"


def test_crawl_unknown_source_raises(monkeypatch, temp_dir):
    svc = _service(temp_dir)
    monkeypatch.setattr("app.services.get_crawler", lambda key: None)
    with pytest.raises(ValueError):
        svc.crawl(CrawlTask(source_key="not_exist", keyword="x"))


def test_crawl_multi_concurrent(monkeypatch, temp_dir):
    svc = _service(temp_dir)
    tasks = [CrawlTask(source_key="guopin", keyword="Java", page=p) for p in (1, 2, 3)]

    def fake_crawl(task):
        return {"source": task.source_key, "count": task.page}

    monkeypatch.setattr(svc, "crawl", fake_crawl)
    results = svc.crawl_multi(tasks, max_workers=3)
    assert len(results) == 3
    assert sorted(r["count"] for r in results) == [1, 2, 3]


def test_crawl_multi_single_failure_isolated(monkeypatch, temp_dir):
    svc = _service(temp_dir)
    tasks = [
        CrawlTask(source_key="guopin", keyword="a"),
        CrawlTask(source_key="boss", keyword="b"),
    ]

    def fake_crawl(task):
        if task.source_key == "boss":
            raise RuntimeError("boom")
        return {"source": task.source_key, "count": 1}

    monkeypatch.setattr(svc, "crawl", fake_crawl)
    results = svc.crawl_multi(tasks, max_workers=2)
    assert len(results) == 2
    errors = [r for r in results if "error" in r]
    assert len(errors) == 1
    assert errors[0]["source"] == "boss"


def test_crawl_source_multi_page(monkeypatch, temp_dir):
    svc = _service(temp_dir)

    def fake_crawl_multi(tasks, max_workers=None):
        return [{"count": t.page} for t in tasks]

    monkeypatch.setattr(svc, "crawl_multi", fake_crawl_multi)
    results = svc.crawl_source_multi_page("guopin", "Java", pages=3)
    assert len(results) == 3


def test_crawl_source_multi_page_clamps_pages(monkeypatch, temp_dir):
    """多页抓取页数超过上限时，应被钳制到 CRAWL_MAX_PAGE"""
    svc = _service(temp_dir)
    from app.config import CRAWL_MAX_PAGE

    captured = {}

    def fake_crawl_multi(tasks, max_workers=None):
        captured["pages"] = [t.page for t in tasks]
        return [{"count": t.page} for t in tasks]

    monkeypatch.setattr(svc, "crawl_multi", fake_crawl_multi)
    svc.crawl_source_multi_page("guopin", "Java", pages=999)
    assert captured["pages"] == list(range(1, CRAWL_MAX_PAGE + 1))


def test_crawl_clamps_page_and_limit(monkeypatch, temp_dir):
    """服务层对 page/limit 做兜底钳制，即使绕过 schema 校验也不超上限"""
    svc = _service(temp_dir)
    from app.config import CRAWL_MAX_LIMIT, CRAWL_MAX_PAGE

    fake_crawler = MagicMock()
    fake_crawler.crawl.return_value = [{"job_title": "x"}]
    monkeypatch.setattr("app.services.get_crawler", lambda key: fake_crawler)

    from types import SimpleNamespace

    task = SimpleNamespace(source_key="guopin", keyword="Java", city=None, page=999, limit=9999)
    svc.crawl(task)
    _, kwargs = fake_crawler.crawl.call_args
    assert kwargs["page"] == CRAWL_MAX_PAGE
    assert kwargs["limit"] == CRAWL_MAX_LIMIT


def test_clean(monkeypatch, temp_dir):
    svc = _service(temp_dir)
    monkeypatch.setattr(svc, "_load_raw", lambda key: [{"job_title": "x"}])
    svc.pipeline = MagicMock()
    svc.pipeline.run_and_export.return_value = {"total": 1}
    result = svc.clean(source_key="guopin")
    assert result["total"] == 1


def test_load_raw_all_and_filter(temp_dir):
    svc = _service(temp_dir)
    svc.local.save_raw("guopin", [{"job_title": "a"}])
    svc.local.save_raw("zhilian", [{"job_title": "b"}])
    assert len(svc._load_raw()) == 2
    assert len(svc._load_raw("guopin")) == 1
