"""
cron 解析器单元测试
"""
from datetime import datetime

import pytest

from app.utils.cron import cron_next, parse_cron


def test_parse_cron_daily_six_field():
    f = parse_cron("0 0 8 * * *")
    assert 8 in f["hour"]
    assert 0 in f["minute"]
    assert 1 in f["day"]


def test_parse_cron_weekday_mapping():
    # 工作日 1-5 应映射为 Python weekday 0-4（周一到周五）
    f = parse_cron("0 0 9 * * 1-5")
    assert f["week"] == {0, 1, 2, 3, 4}


def test_cron_next_daily():
    nxt = cron_next("0 0 8 * * *", datetime(2026, 11, 25, 2, 30))
    assert nxt == datetime(2026, 11, 25, 8, 0)


def test_cron_next_hourly():
    nxt = cron_next("0 0 * * * *", datetime(2026, 11, 25, 2, 30))
    assert nxt == datetime(2026, 11, 25, 3, 0)


def test_cron_next_weekday():
    nxt = cron_next("0 0 9 * * 1-5", datetime(2026, 11, 25, 2, 30))
    assert nxt.weekday() < 5
    assert nxt.hour == 9


def test_cron_next_five_field():
    nxt = cron_next("0 12 * * *", datetime(2026, 11, 25, 2, 30))
    assert nxt == datetime(2026, 11, 25, 12, 0)


def test_cron_invalid_value():
    with pytest.raises(ValueError):
        cron_next("99 * * * *")


def test_cron_invalid_field_count():
    with pytest.raises(ValueError):
        cron_next("0 0 * *")
