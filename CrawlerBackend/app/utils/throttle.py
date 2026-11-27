"""
请求限流器 -- 节流
按数据源控制最小请求间隔，降低触发平台反爬与账号风控的概率
"""
import random
import threading
import time

_last_request = {}
_lock = threading.Lock()


def throttle(source_key, base_interval=1.0, jitter=0.5):
    """
    确保距该数据源上次请求至少间隔 base_interval 秒（带随机抖动）

    线程安全，跨线程共享最近一次请求时间，间隔不足则阻塞等待
    """
    if base_interval <= 0:
        return
    interval = base_interval * random.uniform(1.0 - jitter, 1.0 + jitter)
    wait = 0.0
    with _lock:
        last = _last_request.get(source_key, 0.0)
        now = time.monotonic()
        wait = interval - (now - last)
        if wait > 0:
            _last_request[source_key] = last + interval
        else:
            _last_request[source_key] = now
    if wait > 0:
        time.sleep(wait)


def reset(source_key=None):
    """
    清空限流记录，测试或调试时使用
    """
    global _last_request
    with _lock:
        if source_key is None:
            _last_request = {}
        else:
            _last_request.pop(source_key, None)
