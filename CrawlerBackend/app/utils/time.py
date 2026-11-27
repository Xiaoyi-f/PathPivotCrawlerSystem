"""时间工具"""
from datetime import datetime


def now_str() -> str:
    """当前时间字符串，格式 2026-01-01 12:00:00"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
