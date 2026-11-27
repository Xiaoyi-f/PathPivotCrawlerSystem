"""
消息存储

用本地 JSON 文件持久化站内消息（告警 / 调度 / 系统），
不依赖 MongoDB / MySQL，保证数据库未启动时消息中心仍可用
"""
import json
import os
import threading

from app.config import MESSAGE_FILE
from app.utils.logger import get_logger
from app.utils.time import now_str

logger = get_logger("storage.message")

# 写文件互斥锁，防止并发读-改-写竞态
_lock = threading.Lock()


def build_default_messages() -> list[dict]:
    """
    构建预置消息

    首条为抓取建议（系统消息），引导用户按平台特点配置采集参数
    """
    return [
        {
            "id": "msg_system_crawl_advice",
            "type": "system",
            "title": "抓取建议：频次宜少而稳，先公共站练手",
            "content": (
                "1、抓取频次总览：每天建议 1~3 轮，轮次之间至少间隔 2 小时，避免集中在同一时段触发风控；每月建议 8~15 轮即可，数据新鲜度足够，无需每日高频\n"
                "2、商业站点（BOSS 直聘、猎聘、智联、前程无忧）：每天不超过 1 轮、每月不超过 5 轮，单轮页数 1~2 页、条数 20~40；BOSS 需先导入登录 Cookie 且接口有 30~60 秒冷却，连续高频会报 code=37；猎聘有频率风控；前程无忧详情页会弹滑动验证\n"
                "3、普通站点（国聘、求职在线、牛客、职友集等公共站）：每天 1~3 轮、每月 10~20 轮，免登录且风控较松，可适当放宽；但单轮条数仍建议 20~40、页数 1~3 页，别一上来就拉满\n"
                "4、通用注意：智联、前程无忧未登录时薪资与描述会脱敏或缺失，建议先登录再采集"
            ),
            "time": now_str(),
            "read": False,
        }
    ]


class MessageStore:
    """
    站内消息读写

    首次访问时若文件不存在，自动写入预置消息
    """

    def __init__(self, file_path: str | None = None):
        self.file_path = file_path or MESSAGE_FILE
        parent = os.path.dirname(os.path.abspath(self.file_path))
        os.makedirs(parent, exist_ok=True)

    def _ensure_seed(self):
        if os.path.exists(self.file_path):
            return
        self._save(build_default_messages())

    def _load(self) -> list[dict]:
        self._ensure_seed()
        try:
            with open(self.file_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            return []
        return data if isinstance(data, list) else []

    def _save(self, messages: list[dict]):
        tmp_path = self.file_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as handle:
            json.dump(messages, handle, ensure_ascii=False, indent=2)
        os.replace(tmp_path, self.file_path)

    def list_all(self) -> list[dict]:
        with _lock:
            return self._load()

    def unread_count(self) -> int:
        with _lock:
            return sum(1 for m in self._load() if not m.get("read"))

    def mark_read(self, msg_id: str) -> bool:
        with _lock:
            messages = self._load()
            changed = False
            for m in messages:
                if m.get("id") == msg_id and not m.get("read"):
                    m["read"] = True
                    changed = True
            if changed:
                self._save(messages)
            return changed

    def mark_all_read(self) -> bool:
        with _lock:
            messages = self._load()
            changed = False
            for m in messages:
                if not m.get("read"):
                    m["read"] = True
                    changed = True
            if changed:
                self._save(messages)
            return changed
