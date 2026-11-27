"""
MySQL 存储测试

覆盖未配置密码时的降级行为，以及 _to_row 的 JSON 序列化、insert_many 正常路径、
list_tables / query_rows 查询路径与 _decode_rows 的 JSON/日期解码
"""
import datetime
from unittest.mock import MagicMock

from app.storage.mysql import MySQLStorage


def test_available_false_without_password():
    st = MySQLStorage(password="")
    assert st.available is False


def test_available_true_with_password():
    st = MySQLStorage(password="secret")
    assert st.available is True


def test_insert_many_no_password_returns_zero():
    st = MySQLStorage(password="")
    assert st.insert_many([{"job_title": "x"}]) == {"inserted": 0, "skipped": 0, "total": -1}


def test_insert_many_empty_items_returns_zero():
    st = MySQLStorage(password="secret")
    assert st.insert_many([]) == {"inserted": 0, "skipped": 0, "total": 0}


def test_list_tables_no_password_returns_empty():
    st = MySQLStorage(password="")
    assert st.list_tables() == []


def test_query_rows_no_password_returns_empty():
    st = MySQLStorage(password="")
    assert st.query_rows("captured_jd") == {"list": [], "total": 0, "columns": []}


def test_query_rows_invalid_table_returns_empty(monkeypatch):
    st = MySQLStorage(password="secret")
    fake_conn = MagicMock()
    fake_cursor = MagicMock()
    fake_cursor.fetchone.return_value = None  # information_schema 查不到表 -> 视为不存在
    fake_conn.cursor.return_value.__enter__ = lambda self: fake_cursor
    fake_conn.cursor.return_value.__exit__ = lambda *a: False
    monkeypatch.setattr(st, "_connect", lambda: fake_conn)
    assert st.query_rows("no_such_table") == {"list": [], "total": 0, "columns": []}


def test_to_row_serializes_list_to_json():
    st = MySQLStorage(password="secret")
    item = {
        "source": "guopin",
        "source_name": "国聘",
        "source_url": "https://example.com/1",
        "company_name": "某公司",
        "job_title": "Java 工程师",
        "salary": "1-2万",
        "city": "北京",
        "experience": "1-3年",
        "education": "本科",
        "job_tags": ["社招", "国企"],
        "job_desc": "岗位职责：负责后端开发",
        "job_requirements": "任职要求：熟悉 Java",
        "skills": ["Java", "Spring"],
        "published_at": "2026-11-01",
        "crawled_at": "2026-11-23 08:00:00",
    }
    row = st._to_row(item)
    # job_tags / skills 应为 JSON 字符串，其余字段原样保留
    assert row[9] == '["社招", "国企"]'
    assert row[12] == '["Java", "Spring"]'
    assert row[3] == "某公司"
    assert row[4] == "Java 工程师"


def test_to_row_none_list_stays_none():
    st = MySQLStorage(password="secret")
    row = st._to_row({"job_tags": None, "skills": None})
    assert row[9] is None
    assert row[12] is None


def test_insert_many_executes(monkeypatch):
    st = MySQLStorage(password="secret")
    fake_conn = MagicMock()
    fake_cursor = MagicMock()
    fake_cursor.executemany.return_value = 3
    fake_cursor.fetchone.return_value = {"c": 50}
    fake_conn.cursor.return_value.__enter__ = lambda self: fake_cursor
    fake_conn.cursor.return_value.__exit__ = lambda *a: False
    monkeypatch.setattr(st, "_connect", lambda: fake_conn)

    result = st.insert_many([{"job_title": "a"}, {"job_title": "b"}, {"job_title": "c"}])
    assert result == {"inserted": 3, "skipped": 0, "total": 50}
    fake_conn.commit.assert_called_once()


def test_decode_rows_parses_json_and_datetime():
    rows = [
        {
            "source": "guopin",
            "job_title": "Java",
            "job_tags": '["社招", "国企"]',
            "skills": '["Java", "Spring"]',
            "crawled_at": datetime.datetime(2026, 11, 23, 8, 0, 0),
        },
        {"job_title": "x", "job_tags": "[]", "skills": "[]"},
        {"job_title": "y", "job_tags": "not-json", "skills": "not-json"},
    ]
    decoded = MySQLStorage._decode_rows(rows)
    assert decoded[0]["job_tags"] == ["社招", "国企"]
    assert decoded[0]["skills"] == ["Java", "Spring"]
    assert decoded[0]["crawled_at"] == "2026-11-23T08:00:00"
    assert decoded[1]["job_tags"] == []
    # 非法 JSON 保持原字符串，不抛异常
    assert decoded[2]["job_tags"] == "not-json"
