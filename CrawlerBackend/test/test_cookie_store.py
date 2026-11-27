"""
cookie_store 工具测试

覆盖 normalize_cookie / save_state / load_state / load_cookie_dict / load_cookie_jar
"""
from app.utils import cookie_store


def test_normalize_cookie_basic():
    cookie = {
        "name": "token",
        "value": "abc",
        "domain": ".zhipin.com",
        "path": "/",
        "expirationDate": 1234567890,
        "secure": True,
        "httpOnly": True,
        "sameSite": "no_restriction",
    }
    result = cookie_store.normalize_cookie(cookie)
    assert result["name"] == "token"
    assert result["value"] == "abc"
    assert result["domain"] == ".zhipin.com"
    assert result["path"] == "/"
    assert result["expires"] == 1234567890
    assert result["secure"] is True
    assert result["httpOnly"] is True
    assert result["sameSite"] == "None"


def test_normalize_cookie_missing_name():
    assert cookie_store.normalize_cookie({"value": "x"}) is None


def test_normalize_cookie_session_cookie_expires_minus_one():
    result = cookie_store.normalize_cookie({"name": "a", "value": "b"})
    assert result["expires"] == -1


def test_normalize_cookie_same_site_lax():
    result = cookie_store.normalize_cookie({"name": "a", "value": "b", "sameSite": "lax"})
    assert result["sameSite"] == "Lax"


def test_normalize_cookie_invalid_expires():
    result = cookie_store.normalize_cookie({"name": "a", "value": "b", "expirationDate": "not-a-number"})
    assert result["expires"] == -1


def test_save_and_load_state(tmp_path):
    state_path = str(tmp_path / "boss.json")
    cookies = [
        {"name": "a", "value": "1", "domain": ".zhipin.com"},
        {"name": "b", "value": "2", "domain": ".zhipin.com"},
        {"no_name": "x"},
    ]
    count = cookie_store.save_state(state_path, cookies)
    assert count == 2
    loaded = cookie_store.load_state(state_path)
    assert len(loaded) == 2
    assert loaded[0]["name"] == "a"


def test_load_state_missing_file():
    assert cookie_store.load_state("/no/such/file.json") == []


def test_load_cookie_dict(tmp_path):
    state_path = str(tmp_path / "boss.json")
    cookie_store.save_state(state_path, [
        {"name": "token", "value": "abc", "domain": ".zhipin.com"},
        {"name": "uid", "value": "42", "domain": ".zhipin.com"},
    ])
    cookie_dict = cookie_store.load_cookie_dict(state_path)
    assert cookie_dict["token"] == "abc"
    assert cookie_dict["uid"] == "42"


def test_load_cookie_jar(tmp_path):
    state_path = str(tmp_path / "boss.json")
    cookie_store.save_state(state_path, [
        {"name": "token", "value": "abc", "domain": ".zhipin.com", "path": "/"},
    ])
    jar = cookie_store.load_cookie_jar(state_path)
    assert jar.get("token") == "abc"


def test_load_cookie_jar_empty_for_missing_file():
    jar = cookie_store.load_cookie_jar("/no/such/file.json")
    assert len(jar) == 0
