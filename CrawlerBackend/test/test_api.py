"""
API 层测试

覆盖 health / sources / registered / crawl / batch / login / login_status / clean
crawl 类接口 mock service，避免真实联网
"""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["code"] == 0


def test_root():
    resp = client.get("/")
    assert resp.status_code == 200
    assert "docs" in resp.json()


def test_sources():
    resp = client.get("/api/sources")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert len(data) >= 7


def test_registered_sources():
    resp = client.get("/api/sources/registered")
    assert resp.status_code == 200
    keys = resp.json()["data"]
    assert "guopin" in keys
    assert "boss" in keys


def test_crawl_ok(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.service.crawl",
        lambda task: {"source": task.source_key, "count": 1},
    )
    resp = client.post("/api/crawl", json={"source_key": "guopin", "keyword": "Java"})
    assert resp.status_code == 200
    assert resp.json()["data"]["count"] == 1


def test_crawl_unknown_source_returns_400(monkeypatch):
    def boom(task):
        raise ValueError("未知数据源")

    monkeypatch.setattr("app.api.routes.service.crawl", boom)
    resp = client.post("/api/crawl", json={"source_key": "bad", "keyword": "x"})
    assert resp.status_code == 400


def test_crawl_internal_error_returns_500(monkeypatch):
    def boom(task):
        raise RuntimeError("internal")

    monkeypatch.setattr("app.api.routes.service.crawl", boom)
    resp = client.post("/api/crawl", json={"source_key": "guopin", "keyword": "x"})
    assert resp.status_code == 500


def test_crawl_batch(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.service.crawl_multi",
        lambda tasks, max_workers=None: [{"count": 0} for _ in tasks],
    )
    resp = client.post(
        "/api/crawl/batch",
        json={"tasks": [{"source_key": "guopin", "keyword": "Java"}], "max_workers": 2},
    )
    assert resp.status_code == 200
    assert resp.json()["data"] == [{"count": 0}]


def test_login_status():
    resp = client.get("/api/login/status")
    assert resp.status_code == 200
    assert isinstance(resp.json()["data"], dict)


def test_login_unknown_source_returns_400():
    resp = client.post("/api/login", json={"source_key": "bad"})
    assert resp.status_code == 400


def test_login_requests_source_returns_400():
    resp = client.post("/api/login", json={"source_key": "guopin"})
    assert resp.status_code == 400


def test_login_ok(monkeypatch):
    monkeypatch.setattr("app.api.routes.login_manager.start_login", lambda **kw: "sess123")
    resp = client.post("/api/login", json={"source_key": "zhilian"})
    assert resp.status_code == 200
    assert resp.json()["data"]["session_id"] == "sess123"


def test_login_confirm_ok(monkeypatch):
    monkeypatch.setattr("app.api.routes.login_manager.confirm_login", lambda sid: ("/tmp/state.json", None))
    resp = client.post("/api/login/confirm", json={"session_id": "sess123"})
    assert resp.status_code == 200
    assert resp.json()["data"]["storage_state"] == "/tmp/state.json"


def test_login_confirm_failed(monkeypatch):
    monkeypatch.setattr("app.api.routes.login_manager.confirm_login", lambda sid: (None, "会话已失效"))
    resp = client.post("/api/login/confirm", json={"session_id": "bad"})
    assert resp.status_code == 200
    assert resp.json()["code"] == 1


def test_login_cancel(monkeypatch):
    monkeypatch.setattr("app.api.routes.login_manager.cancel_login", lambda sid: True)
    resp = client.post("/api/login/cancel", json={"session_id": "sess123"})
    assert resp.status_code == 200
    assert resp.json()["code"] == 0


def test_import_cookie_ok(monkeypatch):
    monkeypatch.setattr("app.api.routes.cookie_store.save_state", lambda path, cookies: 2)
    resp = client.post(
        "/api/login/import-cookie",
        json={"source_key": "boss", "cookies": [{"name": "a", "value": "1"}, {"name": "b", "value": "2"}]},
    )
    assert resp.status_code == 200
    assert resp.json()["code"] == 0
    assert resp.json()["data"]["count"] == 2


def test_import_cookie_empty_returns_code_1():
    resp = client.post("/api/login/import-cookie", json={"source_key": "boss", "cookies": []})
    assert resp.status_code == 200
    assert resp.json()["code"] == 1


def test_import_cookie_no_valid_name(monkeypatch):
    monkeypatch.setattr("app.api.routes.cookie_store.save_state", lambda path, cookies: 0)
    resp = client.post(
        "/api/login/import-cookie",
        json={"source_key": "boss", "cookies": [{"value": "1"}]},
    )
    assert resp.status_code == 200
    assert resp.json()["code"] == 1


def test_clean(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.service.clean",
        lambda source_key=None, filename="cleaned": {"total": 0},
    )
    resp = client.post("/api/clean", params={"source_key": "guopin"})
    assert resp.status_code == 200
    assert resp.json()["data"]["total"] == 0
