"""
清洗流水线测试

覆盖 clean 的去重、空值填充、字段标准化、skills 向量化提取，以及 run_and_export 导出、薪资提取
"""
import os

from app.clean.pipeline import CleaningPipeline, extract_salary_min
from app.storage.local import LocalStorage


def _sample_items():
    return [
        {
            "source": "guopin",
            "source_name": "国聘",
            "source_url": "https://example.com/1",
            "company_name": "某公司",
            "job_title": "Java 工程师",
            "salary": "1-2万",
            "city": "北京",
            "education": "本科",
            "experience": "1-3年",
            "job_tags": ["社招"],
            "job_desc": "岗位职责：负责 Java 后端开发，使用 SpringBoot、Redis、MySQL",
            "job_requirements": "任职要求：熟悉 Java、Spring、分布式、微服务",
            "skills": [],
            "published_at": "2026-11-01",
        }
    ]


def test_clean_empty_returns_empty_df():
    p = CleaningPipeline()
    df = p.clean([])
    assert len(df) == 0


def test_clean_returns_standard_columns():
    p = CleaningPipeline()
    df = p.clean(_sample_items())
    assert list(df.columns) == [
        "source", "source_name", "source_url", "company_name", "job_title",
        "salary", "city", "experience", "education", "job_tags",
        "job_desc", "job_requirements", "skills", "published_at", "crawled_at",
    ]


def test_clean_extracts_skills_from_desc_and_req():
    p = CleaningPipeline()
    df = p.clean(_sample_items())
    skills = df.iloc[0]["skills"]
    for s in ("Java", "SpringBoot", "Redis", "MySQL", "Spring", "微服务", "分布式"):
        assert s in skills


def test_clean_dedup_by_title_company_url():
    p = CleaningPipeline()
    items = _sample_items() + _sample_items()
    df = p.clean(items)
    assert len(df) == 1


def test_clean_fills_default_for_missing():
    p = CleaningPipeline()
    items = _sample_items()
    items[0]["company_name"] = None
    items[0]["salary"] = None
    items[0]["city"] = None
    df = p.clean(items)
    assert df.iloc[0]["company_name"] == "未知"
    assert df.iloc[0]["salary"] == "面议"
    assert df.iloc[0]["city"] == "未知"


def test_clean_skill_only_in_requirements():
    p = CleaningPipeline()
    items = _sample_items()
    items[0]["job_desc"] = None
    items[0]["job_requirements"] = "熟悉 Go、Kubernetes、Docker"
    df = p.clean(items)
    skills = df.iloc[0]["skills"]
    assert "Go" in skills
    assert "Kubernetes" in skills


def test_run_and_export_writes_files(temp_dir):
    p = CleaningPipeline(LocalStorage(raw_dir=temp_dir, clean_dir=temp_dir))
    result = p.run_and_export(_sample_items(), filename="test_clean")
    assert os.path.exists(result["csv"])
    assert os.path.exists(result["json"])


def test_extract_salary_min():
    assert extract_salary_min("1-2万") == 1.0
    assert extract_salary_min("15-20K") == 15.0
    assert extract_salary_min(None) is None
    assert extract_salary_min("") is None
    assert extract_salary_min("面议") is None
