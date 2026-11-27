"""
测试公共配置与 fixture

提供
- sys.path 注入项目根目录，保证 app 包可 import
- temp_dir：临时目录 fixture，测试结束自动清理
- FakeEl / FakePage：playwright 元素与页面的轻量替身，用于离线测试 parse_page / parse_detail
"""
import os
import shutil
import sys
import tempfile

import pytest

# 把项目根目录加入 sys.path，保证 test/ 下也能 import app 包
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def temp_dir():
    """创建临时目录（str 路径），测试结束自动清理"""
    path = tempfile.mkdtemp(prefix="pathpivot_test_")
    yield path
    shutil.rmtree(path, ignore_errors=True)


class FakeEl:
    """模拟 playwright 元素：支持 inner_text / get_attribute"""

    def __init__(self, text="", href=None):
        self._text = text
        self._href = href

    def inner_text(self):
        return self._text

    def get_attribute(self, name):
        if name == "href":
            return self._href
        return None


class FakeCard:
    """模拟列表卡片：按 selector 返回对应 FakeEl，query_selector_all 返回标签列表"""

    def __init__(self, elements=None, tag_elements=None):
        self._elements = elements or {}
        self._tag_elements = tag_elements or []

    def query_selector(self, selector):
        return self._elements.get(selector)

    def query_selector_all(self, selector):
        return self._tag_elements


class FakePage:
    """模拟 playwright 页面：query_selector_all / query_selector / evaluate / title"""

    def __init__(self, cards=None, url="https://example.com", evaluate_result=None):
        self._cards = cards or []
        self.url = url
        self._evaluate_result = evaluate_result or []

    def query_selector_all(self, selector):
        return self._cards

    def query_selector(self, selector):
        return self._cards[0] if self._cards else None

    def evaluate(self, script):
        return self._evaluate_result

    def title(self):
        return ""
