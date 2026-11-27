"""
请求限流器测试
"""
from app.utils import throttle as throttle_mod


def test_throttle_first_call_no_wait(monkeypatch):
    throttle_mod.reset()
    fake_now = [100.0]
    sleeps = []

    monkeypatch.setattr(throttle_mod.time, "monotonic", lambda: fake_now[0])
    monkeypatch.setattr(throttle_mod.time, "sleep", lambda s: sleeps.append(s))

    throttle_mod.throttle("test", base_interval=1.0, jitter=0.0)
    assert sleeps == []


def test_throttle_second_call_waits(monkeypatch):
    throttle_mod.reset()
    fake_now = [1000.0]
    sleeps = []

    monkeypatch.setattr(throttle_mod.time, "monotonic", lambda: fake_now[0])
    monkeypatch.setattr(throttle_mod.time, "sleep", lambda s: sleeps.append(s))

    throttle_mod.throttle("test", base_interval=1.0, jitter=0.0)
    fake_now[0] = 1000.1
    throttle_mod.throttle("test", base_interval=1.0, jitter=0.0)
    assert sleeps and abs(sleeps[-1] - 0.9) < 1e-6


def test_throttle_respects_per_key(monkeypatch):
    throttle_mod.reset()
    fake_now = [100.0]
    sleeps = []

    monkeypatch.setattr(throttle_mod.time, "monotonic", lambda: fake_now[0])
    monkeypatch.setattr(throttle_mod.time, "sleep", lambda s: sleeps.append(s))

    throttle_mod.throttle("a", base_interval=1.0, jitter=0.0)
    throttle_mod.throttle("b", base_interval=1.0, jitter=0.0)
    assert sleeps == []


def test_throttle_zero_interval_no_wait(monkeypatch):
    throttle_mod.reset()
    called = []
    monkeypatch.setattr(throttle_mod.time, "sleep", lambda s: called.append(s))
    throttle_mod.throttle("test", base_interval=0.0, jitter=0.0)
    assert called == []
