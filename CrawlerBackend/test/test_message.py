"""
消息存储单元测试
"""
import os

from app.storage.message import MessageStore, build_default_messages


def test_build_default_messages():
    msgs = build_default_messages()
    assert len(msgs) == 1
    assert msgs[0]["type"] == "system"
    assert msgs[0]["read"] is False
    assert "抓取建议" in msgs[0]["title"]
    assert msgs[0]["content"]


def test_seed_on_first_load(temp_dir):
    path = os.path.join(temp_dir, "messages.json")
    store = MessageStore(file_path=path)
    assert not os.path.exists(path)
    items = store.list_all()
    assert os.path.exists(path)
    assert len(items) == 1
    assert items[0]["read"] is False


def test_unread_count_and_mark_read(temp_dir):
    path = os.path.join(temp_dir, "messages.json")
    store = MessageStore(file_path=path)
    assert store.unread_count() == 1
    msg_id = store.list_all()[0]["id"]
    assert store.mark_read(msg_id) is True
    assert store.unread_count() == 0
    assert store.mark_read(msg_id) is False


def test_mark_all_read(temp_dir):
    path = os.path.join(temp_dir, "messages.json")
    store = MessageStore(file_path=path)
    assert store.mark_all_read() is True
    assert store.unread_count() == 0
    assert store.mark_all_read() is False


def test_corrupted_file_fallback(temp_dir):
    path = os.path.join(temp_dir, "messages.json")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("{broken json")
    store = MessageStore(file_path=path)
    assert store.list_all() == []
