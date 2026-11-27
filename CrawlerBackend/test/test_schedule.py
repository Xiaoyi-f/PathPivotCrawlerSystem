"""
定时抓取存储与调度引擎单元测试
"""
import os
import time

from app.scheduler import CrawlScheduler
from app.storage.schedule import ScheduleStore


def _job(**overrides):
    base = {
        "name": "每日 Java 抓取",
        "source_key": "guopin",
        "keyword": "Java",
        "city": None,
        "page": 1,
        "limit": 20,
        "cron_expr": "0 0 8 * * *",
        "enabled": True,
        "last_status": "pending",
        "last_run_at": None,
        "last_error": None,
        "last_count": 0,
    }
    base.update(overrides)
    return base


def test_store_upsert_generates_id(temp_dir):
    store = ScheduleStore(file_path=os.path.join(temp_dir, "schedules.json"), seed_defaults=False)
    job = store.upsert(_job())
    assert job["id"].startswith("sch_")
    assert job["created_at"]
    assert store.get(job["id"])["name"] == "每日 Java 抓取"


def test_store_upsert_updates_existing(temp_dir):
    store = ScheduleStore(file_path=os.path.join(temp_dir, "schedules.json"), seed_defaults=False)
    job = store.upsert(_job())
    store.upsert(_job(id=job["id"], keyword="Python"))
    assert store.get(job["id"])["keyword"] == "Python"
    assert len(store.list_all()) == 1


def test_store_delete_and_patch(temp_dir):
    store = ScheduleStore(file_path=os.path.join(temp_dir, "schedules.json"), seed_defaults=False)
    job = store.upsert(_job())
    assert store.patch(job["id"], enabled=False)["enabled"] is False
    assert store.delete(job["id"]) is True
    assert store.delete(job["id"]) is False
    assert store.get(job["id"]) is None


def test_scheduler_trigger_runs_crawl(temp_dir):
    store = ScheduleStore(file_path=os.path.join(temp_dir, "schedules.json"), seed_defaults=False)
    called = {"n": 0}

    class FakeService:
        def crawl(self, task):
            called["n"] += 1
            return {"count": 3, "items": []}

    sch = CrawlScheduler(FakeService(), store)
    job = store.upsert(_job())
    assert sch.trigger(job["id"]) is True

    for _ in range(200):
        latest = store.get(job["id"])
        if latest["last_status"] == "success":
            break
        time.sleep(0.05)

    assert called["n"] == 1
    latest = store.get(job["id"])
    assert latest["last_status"] == "success"
    assert latest["last_count"] == 3
    assert latest["last_run_at"]
    assert latest["next_run_at"]


def test_scheduler_trigger_marks_failed(temp_dir):
    store = ScheduleStore(file_path=os.path.join(temp_dir, "schedules.json"), seed_defaults=False)

    class BoomService:
        def crawl(self, task):
            raise RuntimeError("boom")

    sch = CrawlScheduler(BoomService(), store)
    job = store.upsert(_job())
    sch.trigger(job["id"])

    for _ in range(200):
        latest = store.get(job["id"])
        if latest["last_status"] == "failed":
            break
        time.sleep(0.05)

    latest = store.get(job["id"])
    assert latest["last_status"] == "failed"
    assert "boom" in latest["last_error"]
