"""
MongoDB 存储测试

覆盖未配置 MONGO_URI 时的降级行为（不连接、不报错、返回空），以及 _strip_id
"""
from app.storage.mongo import MongoStorage


def test_available_false_without_uri():
    st = MongoStorage(uri="")
    assert st.available is False


def test_insert_many_no_uri_returns_zero():
    st = MongoStorage(uri="")
    assert st.insert_many([{"job_title": "x"}]) == 0


def test_insert_many_empty_items_returns_zero():
    st = MongoStorage(uri="")
    assert st.insert_many([]) == 0


def test_find_no_uri_returns_empty():
    st = MongoStorage(uri="")
    assert st.find({}) == []


def test_strip_id_removes_mongo_id():
    doc = {"_id": "abc", "job_title": "测试"}
    assert MongoStorage._strip_id(doc) == {"job_title": "测试"}
