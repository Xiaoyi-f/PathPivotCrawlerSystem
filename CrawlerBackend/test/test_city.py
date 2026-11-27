"""
城市字典测试

覆盖 normalize_city_name 与 resolve_boss_city 的所有分支：后缀去除、港澳台规范化、编码命中、回退全国
"""
from app.crawler.city import normalize_city_name, resolve_boss_city


def test_normalize_strips_city_suffix():
    assert normalize_city_name("北京市") == "北京"
    assert normalize_city_name("上海市") == "上海"


def test_normalize_keeps_short_name():
    assert normalize_city_name("深圳") == "深圳"
    assert normalize_city_name("广州") == "广州"


def test_normalize_hk_mo_tw():
    assert normalize_city_name("香港") == "中国香港"
    assert normalize_city_name("澳门") == "中国澳门"
    assert normalize_city_name("台湾") == "中国台湾"


def test_normalize_empty():
    assert normalize_city_name(None) == ""
    assert normalize_city_name("") == ""


def test_resolve_direct_city_code():
    assert resolve_boss_city("北京") == "101010100"
    assert resolve_boss_city("上海") == "101020100"
    assert resolve_boss_city("深圳") == "101280600"
    assert resolve_boss_city("广州") == "101280100"


def test_resolve_normalizes_suffix_first():
    assert resolve_boss_city("北京市") == "101010100"


def test_resolve_hk_mo_tw_fallback_country():
    assert resolve_boss_city("香港") == "100010000"
    assert resolve_boss_city("台湾") == "100010000"


def test_resolve_unknown_city_fallback_country():
    assert resolve_boss_city("不存在的城市") == "100010000"


def test_resolve_none_fallback_country():
    assert resolve_boss_city(None) == "100010000"
