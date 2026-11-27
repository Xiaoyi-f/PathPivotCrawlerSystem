"""本地存储：原始数据落 JSON，清洗结果落 CSV/JSON（不依赖数据库也能跑）"""
import json
import os
import threading
import time
from datetime import datetime

from app.config import CLEAN_DIR, RAW_DIR
from app.utils.logger import get_logger

logger = get_logger("storage.local")

# 写文件互斥锁：并发抓取时多线程同秒写盘，防止文件名冲突与读-改-写竞态
_write_lock = threading.Lock()


class LocalStorage:
    """把抓取到的 JD 以 JSON 行 / 列表形式落到本地 data 目录"""

    def __init__(self, raw_dir: str | None = None, clean_dir: str | None = None):
        self.raw_dir = raw_dir or RAW_DIR
        self.clean_dir = clean_dir or CLEAN_DIR
        os.makedirs(self.raw_dir, exist_ok=True)
        os.makedirs(self.clean_dir, exist_ok=True)

    def save_raw(self, source_key: str, items: list[dict]) -> str:
        """原始数据按数据源分文件保存，文件名带微秒时间戳避免并发覆盖"""
        if not items:
            logger.warning("save_raw: 空列表，跳过写入")
            return os.path.join(self.raw_dir, "empty.json")
        with _write_lock:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            path = os.path.join(self.raw_dir, f"{source_key}_{timestamp}.json")
            tmp_path = path + ".tmp"
            # 先写临时文件再原子替换，避免并发下读到写一半的文件
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(items, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        logger.info("原始数据已写入 %s，共 %d 条", os.path.basename(path), len(items))
        return path

    def append_raw(self, source_key: str, items: list[dict]) -> str:
        """追加到当天的原始数据文件（同一天多次抓取合并）"""
        date_str = time.strftime("%Y%m%d")
        path = os.path.join(self.raw_dir, f"{source_key}_{date_str}.json")
        # 读-改-写需整体加锁，避免并发下互相覆盖丢失追加的数据
        with _write_lock:
            existing: list[dict] = []
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        existing = json.load(f)
                except json.JSONDecodeError:
                    existing = []
            existing.extend(items)
            tmp_path = path + ".tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(existing, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, path)
        logger.info("原始数据已追加 %s，累计 %d 条", os.path.basename(path), len(existing))
        return path

    def save_clean_csv(self, filename: str, df) -> str:
        """清洗后的 DataFrame 导出为 CSV（utf-8-sig 兼容 Excel 打开）"""
        path = os.path.join(self.clean_dir, filename)
        df.to_csv(path, index=False, encoding="utf-8-sig")
        logger.info("清洗结果已导出 %s，共 %d 行", os.path.basename(path), len(df))
        return path

    def save_clean_json(self, filename: str, items: list[dict]) -> str:
        path = os.path.join(self.clean_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=4)
        logger.info("清洗结果已导出 %s，共 %d 条", os.path.basename(path), len(items))
        return path
