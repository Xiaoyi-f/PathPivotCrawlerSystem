"""
Pydantic 模型测试

覆盖 JD / DataSource / CrawlTask / ApiResponse 的默认值与校验
"""
import pytest
from pydantic import ValidationError

from app.schemas import ApiResponse, CrawlTask, DataSource, JD


def test_jd_defaults():
    jd = JD(job_title="Java 工程师")
    assert jd.job_title == "Java 工程师"
    assert jd.source == ""
    assert jd.job_tags == []
    assert jd.skills == []
    assert jd.job_desc is None


def test_jd_to_dict():
    jd = JD(job_title="测试", company_name="某公司")
    d = jd.to_dict()
    assert d["job_title"] == "测试"
    assert d["company_name"] == "某公司"


def test_crawl_task_defaults():
    task = CrawlTask(source_key="guopin")
    assert task.keyword == ""
    assert task.page == 1
    assert task.limit == 20


def test_crawl_task_page_lower_bound():
    with pytest.raises(ValidationError):
        CrawlTask(source_key="guopin", page=0)


def test_crawl_task_page_upper_bound():
    with pytest.raises(ValidationError):
        CrawlTask(source_key="guopin", page=11)


def test_crawl_task_limit_upper_bound():
    with pytest.raises(ValidationError):
        CrawlTask(source_key="guopin", limit=201)


def test_api_response_defaults():
    resp = ApiResponse()
    assert resp.code == 0
    assert resp.message == "ok"
    assert resp.data is None


def test_data_source_defaults():
    ds = DataSource(key="guopin", name="国聘")
    assert ds.type == "requests"
    assert ds.status == "ACTIVE"
    assert ds.base_url is None
