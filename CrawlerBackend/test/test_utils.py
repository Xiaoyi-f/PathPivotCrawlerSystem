"""
时间与反检测工具测试
"""
import re

from app.utils.anti_detect import INIT_SCRIPT, USER_AGENTS
from app.utils.time import now_str


def test_now_str_format():
    value = now_str()
    assert re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$", value)


def test_init_script_non_empty():
    assert isinstance(INIT_SCRIPT, str)
    assert "webdriver" in INIT_SCRIPT


def test_user_agents_non_empty():
    assert isinstance(USER_AGENTS, list)
    assert len(USER_AGENTS) > 0
    assert all("Mozilla" in ua for ua in USER_AGENTS)
