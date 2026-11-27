"""
7 个数据源爬虫测试

requests 型（国聘/求职在线/BOSS/猎聘/牛客）测解析与 crawl
playwright 型（智联/前程无忧）测 build_url、parse_detail、parse_page、_parse_sensors
全程离线，用 FakeEl / FakePage / FakeCard 替身
"""
import json
from unittest.mock import MagicMock

from app.crawler.sources.boss import BossCrawler
from app.crawler.sources.guopin import GuopinCrawler
from app.crawler.sources.job51 import Job51Crawler
from app.crawler.sources.liepin import LiepinCrawler
from app.crawler.sources.nowcoder import NowcoderCrawler
from app.crawler.sources.nowcoder import _clean_title as nowcoder_clean_title
from app.crawler.sources.nowcoder import _ms_to_date as nowcoder_ms_to_date
from app.crawler.sources.public_job import PublicJobCrawler
from app.crawler.sources.zhilian import ZhilianCrawler

from conftest import FakeCard, FakeEl, FakePage


# ---------------------------------------------------------------------------
# 国聘（requests 型）
# ---------------------------------------------------------------------------
def _guopin_item():
    return {
        "min_wage": 10000,
        "max_wage": 20000,
        "wage_unit_cn": "元/月",
        "is_negotiable": False,
        "district_list": [{"area_cn": "北京"}],
        "recruitment_type_cn": "社招",
        "nature_cn": "国企",
        "category_cn": "技术",
        "contents": "岗位职责：负责 Java 开发\n任职要求：熟悉 Java",
        "job_name": "Java 工程师",
        "company_name": "某国企",
        "job_id": "123",
        "experience_cn": "1-3年",
        "education_cn": "本科",
        "refresh_time": "2026-11-01",
    }


def test_guopin_parse_item():
    g = GuopinCrawler()
    jd = g._parse_item(_guopin_item())
    assert jd["job_title"] == "Java 工程师"
    assert jd["company_name"] == "某国企"
    assert jd["salary"] == "10000-20000元/月"
    assert jd["city"] == "北京"
    assert jd["experience"] == "1-3年"
    assert jd["education"] == "本科"
    assert jd["job_tags"] == ["社招", "国企", "技术"]
    assert "Java 开发" in jd["job_desc"]
    assert "熟悉 Java" in jd["job_requirements"]
    assert jd["source_url"] == "https://www.iguopin.com/job/detail?job_id=123"


def test_guopin_parse_item_negotiable_salary():
    g = GuopinCrawler()
    item = _guopin_item()
    item["is_negotiable"] = True
    jd = g._parse_item(item)
    assert jd["salary"] == "面议"


def test_guopin_detail_url():
    assert GuopinCrawler._detail_url("1") == "https://www.iguopin.com/job/detail?job_id=1"
    assert GuopinCrawler._detail_url(None) is None


def test_guopin_crawl(monkeypatch):
    g = GuopinCrawler()
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"data": {"list": [_guopin_item()]}}
    monkeypatch.setattr(g, "post", lambda url, **kw: fake_resp)
    items = g.crawl(keyword="Java", page=1, limit=1)
    assert len(items) == 1
    assert items[0]["job_title"] == "Java 工程师"


# ---------------------------------------------------------------------------
# 求职在线（requests 型）
# ---------------------------------------------------------------------------
def _public_job_item():
    return {
        "acb241": 8000,
        "acb242": 15000,
        "area_": "广东",
        "aab302": "深圳",
        "aca111_": "计算机",
        "acb22a": "岗位职责：负责开发",
        "aab004": "某单位",
        "aca112": "开发工程师",
        "acb200": "80726539",
        "s_aae395": "2026-11-01",
    }


def test_public_job_parse_item():
    p = PublicJobCrawler()
    jd = p._parse_item(_public_job_item())
    assert jd["job_title"] == "开发工程师"
    assert jd["company_name"] == "某单位"
    assert jd["salary"] == "8000-15000"
    assert jd["city"] == "广东深圳"
    assert jd["job_tags"] == ["计算机"]
    assert "负责开发" in jd["job_desc"]
    assert jd["source_url"] == "http://job.mohrss.gov.cn/cjobs/jobinfolist/cb21/showgw?id=80726539"


def test_public_job_extract_items():
    # value 属性内 JSON 双引号被 HTML 实体编码为 &quot;，与真实网页一致
    html_text = '<input name="findjoblist" value="[{&quot;aca112&quot;: &quot;测试岗&quot;}]">'
    items = PublicJobCrawler._extract_items(html_text)
    assert len(items) == 1
    assert items[0]["aca112"] == "测试岗"


def test_public_job_extract_items_no_match():
    assert PublicJobCrawler._extract_items("<html></html>") == []


def test_public_job_detail_url():
    assert PublicJobCrawler._detail_url("1") == "http://job.mohrss.gov.cn/cjobs/jobinfolist/cb21/showgw?id=1"
    assert PublicJobCrawler._detail_url(None) is None


# ---------------------------------------------------------------------------
# BOSS（requests 型，走 wapi 接口 + 导入 Cookie）
# ---------------------------------------------------------------------------
def _boss_job():
    return {
        "encryptJobId": "abc123",
        "lid": "lid123",
        "jobName": "Java 工程师",
        "salaryDesc": "20-40K·14薪",
        "cityName": "北京",
        "jobExperience": "3-5年",
        "jobDegree": "本科",
        "brandName": "某公司",
        "jobLabels": ["技术", "后端"],
        "skills": ["Java", "Spring"],
        "publishTime": "3天前",
    }


def test_boss_build_form():
    b = BossCrawler()
    form = b._build_form("Java", "北京", 1)
    assert form["query"] == "Java"
    assert form["city"] == "101010100"
    assert form["page"] == "1"
    assert form["pageSize"] == "30"


def test_boss_parse_jobs():
    b = BossCrawler()
    payload = {"code": 0, "zpData": {"jobList": [_boss_job()]}}
    items, metas = b._parse_jobs(payload, 10)
    assert len(items) == 1
    assert items[0]["job_title"] == "Java 工程师"
    assert items[0]["company_name"] == "某公司"
    assert items[0]["salary"] == "20-40K·14薪"
    assert items[0]["city"] == "北京"
    assert items[0]["experience"] == "3-5年"
    assert items[0]["education"] == "本科"
    assert items[0]["source_url"] == "https://www.zhipin.com/job_detail/abc123.html"
    assert "Java" in items[0]["job_tags"]
    assert metas == [("abc123", "lid123")]


def test_boss_parse_jobs_nonzero_code():
    b = BossCrawler()
    items, metas = b._parse_jobs({"code": 62, "message": "need verify"}, 10)
    assert items == []
    assert metas == []


def test_boss_crawl_without_cookie(monkeypatch):
    b = BossCrawler()
    monkeypatch.setattr("app.crawler.sources.boss.cookie_store.load_cookie_jar", lambda path: None)
    assert b.crawl(keyword="Java", page=1, limit=5) == []


def test_boss_crawl_with_cookie(monkeypatch):
    b = BossCrawler()
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"code": 0, "zpData": {"jobList": [_boss_job()]}}
    monkeypatch.setattr("app.crawler.sources.boss.cookie_store.load_cookie_jar", lambda path: MagicMock())
    monkeypatch.setattr(b, "post", lambda url, **kw: fake_resp)
    monkeypatch.setattr(b, "_fetch_detail", lambda eid, lid, jar: ("负责开发", "熟悉 Java"))
    items = b.crawl(keyword="Java", page=1, limit=5)
    assert len(items) == 1
    assert items[0]["job_title"] == "Java 工程师"
    assert items[0]["job_desc"] == "负责开发"
    assert items[0]["job_requirements"] == "熟悉 Java"


# ---------------------------------------------------------------------------
# 猎聘（requests 型，走 api-c.liepin.com 搜索接口，免登录）
# ---------------------------------------------------------------------------
def _liepin_card():
    return {
        "job": {
            "title": "Java 工程师",
            "salary": "30-50k",
            "dq": "北京-朝阳区",
            "requireWorkYears": "5-10年",
            "requireEduLevel": "本科",
            "link": "https://www.liepin.com/job/1985438883.shtml",
            "refreshTime": "20261117101352",
            "labels": ["后端"],
        },
        "comp": {"compName": "某公司"},
    }


def test_liepin_build_body():
    l = LiepinCrawler()
    body = l._build_body("Java", "北京", 1)
    assert body["data"]["mainSearchPcConditionForm"]["key"] == "Java"
    assert body["data"]["mainSearchPcConditionForm"]["currentPage"] == 0
    assert body["data"]["mainSearchPcConditionForm"]["pubTime"] == "0"
    assert body["data"]["passThroughForm"]["scene"] == "init"


def test_liepin_crawl_success(monkeypatch):
    l = LiepinCrawler()
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"flag": 1, "data": {"data": {"jobCardList": [_liepin_card()]}}}
    monkeypatch.setattr(l, "post", lambda url, **kw: fake_resp)
    monkeypatch.setattr(l, "_fetch_detail", lambda link: ("负责开发", "熟悉 Java"))
    items = l.crawl(keyword="Java", page=1, limit=5)
    assert len(items) == 1
    assert items[0]["job_title"] == "Java 工程师"
    assert items[0]["company_name"] == "某公司"
    assert items[0]["salary"] == "30-50k"
    assert items[0]["city"] == "北京-朝阳区"
    assert items[0]["experience"] == "5-10年"
    assert items[0]["education"] == "本科"
    assert items[0]["published_at"] == "2026-11-17"
    assert items[0]["job_desc"] == "负责开发"
    assert items[0]["job_requirements"] == "熟悉 Java"


def test_liepin_crawl_flag_zero(monkeypatch):
    l = LiepinCrawler()
    fake_resp = MagicMock()
    fake_resp.json.return_value = {"flag": 0}
    monkeypatch.setattr(l, "post", lambda url, **kw: fake_resp)
    assert l.crawl(keyword="Java", page=1, limit=5) == []


def test_liepin_crawl_non_json(monkeypatch):
    l = LiepinCrawler()
    fake_resp = MagicMock()
    fake_resp.json.side_effect = ValueError("not json")
    monkeypatch.setattr(l, "post", lambda url, **kw: fake_resp)
    assert l.crawl(keyword="Java", page=1, limit=5) == []


# ---------------------------------------------------------------------------
# 牛客（requests 型，走搜索页 SSR + 详情页 SSR，免登录）
# ---------------------------------------------------------------------------
def _nowcoder_job():
    return {
        "id": 466870,
        "jobName": "社招 | Java",
        "salaryText": "20-40K·13薪",
        "jobCity": "北京",
        "companyNameText": "阿里巴巴集团",
        "jobKeys": "架构,搜索推荐,智能风控",
        "refreshTime": 1789012082000,
        "eduLevel": 5000,
        "workYearType": 3,
        "recommendInternCompany": {"companyName": "阿里巴巴集团"},
    }


def test_nowcoder_clean_title():
    assert nowcoder_clean_title("社招 | Java") == "Java"
    assert nowcoder_clean_title("实习 | Java后端") == "Java后端"
    assert nowcoder_clean_title("校招 | 前端") == "前端"
    assert nowcoder_clean_title("普通岗位") == "普通岗位"


def test_nowcoder_ms_to_date():
    assert nowcoder_ms_to_date(1789012082000) == "2026-09-10"
    assert nowcoder_ms_to_date(None) is None


def test_nowcoder_parse_list_item():
    n = NowcoderCrawler()
    jd = n._parse_list_item(_nowcoder_job())
    assert jd["job_title"] == "Java"
    assert jd["company_name"] == "阿里巴巴集团"
    assert jd["salary"] == "20-40K·13薪"
    assert jd["city"] == "北京"
    assert jd["education"] == "本科"
    assert jd["experience"] == "3-5年"
    assert jd["job_tags"] == ["架构", "搜索推荐", "智能风控"]
    assert jd["source_url"] == "https://www.nowcoder.com/jobs/detail/466870"
    assert jd["published_at"] == "2026-09-10"


def test_nowcoder_extract_initial_state():
    n = NowcoderCrawler()
    html = "<html><script>window.__INITIAL_STATE__=" + json.dumps({"a": {"jobList": [{"id": 1}]}}) + "</script></html>"
    data = n._extract_initial_state(html)
    assert data is not None
    assert n._find_job_list(data)[0]["id"] == 1


def test_nowcoder_extract_initial_state_empty():
    n = NowcoderCrawler()
    assert n._extract_initial_state("<html>no data</html>") is None


def test_nowcoder_crawl(monkeypatch):
    n = NowcoderCrawler()
    state = {"store": {"app": {"194": {"jobList": [_nowcoder_job()]}}}}
    fake_search = MagicMock()
    fake_search.text = "<html><script>window.__INITIAL_STATE__=" + json.dumps(state) + "</script></html>"
    monkeypatch.setattr(n, "get", lambda url, **kw: fake_search)
    monkeypatch.setattr(n, "_fetch_detail", lambda job_id: ("负责开发", "熟悉 Java"))
    monkeypatch.setattr("app.crawler.sources.nowcoder.time.sleep", lambda s: None)
    items = n.crawl(keyword="Java", page=1, limit=1)
    assert len(items) == 1
    assert items[0]["job_title"] == "Java"
    assert items[0]["job_desc"] == "负责开发"
    assert items[0]["job_requirements"] == "熟悉 Java"


def test_nowcoder_crawl_no_ssr(monkeypatch):
    n = NowcoderCrawler()
    fake = MagicMock()
    fake.text = "<html>empty shell</html>"
    monkeypatch.setattr(n, "get", lambda url, **kw: fake)
    monkeypatch.setattr("app.crawler.sources.nowcoder.time.sleep", lambda s: None)
    assert n.crawl(keyword="Java", page=1, limit=1) == []


def test_nowcoder_crawl_sorts_by_newest(monkeypatch):
    n = NowcoderCrawler()
    old_job = _nowcoder_job()
    old_job["id"] = 1
    old_job["newestOrderScore"] = 70
    old_job["jobName"] = "社招 | 旧岗位"
    new_job = _nowcoder_job()
    new_job["id"] = 2
    new_job["newestOrderScore"] = 500
    new_job["jobName"] = "社招 | 新岗位"
    state = {"store": {"app": {"194": {"jobList": [old_job, new_job]}}}}
    fake_search = MagicMock()
    fake_search.text = "<html><script>window.__INITIAL_STATE__=" + json.dumps(state) + "</script></html>"
    monkeypatch.setattr(n, "get", lambda url, **kw: fake_search)
    monkeypatch.setattr(n, "_fetch_detail", lambda job_id: ("负责开发", "熟悉 Java"))
    monkeypatch.setattr("app.crawler.sources.nowcoder.time.sleep", lambda s: None)
    items = n.crawl(keyword="Java", page=1, limit=2)
    # newestOrderScore 高的（最新发布）排前面
    assert items[0]["job_title"] == "新岗位"
    assert items[1]["job_title"] == "旧岗位"


# ---------------------------------------------------------------------------
# 智联（playwright 型）
# ---------------------------------------------------------------------------
def test_zhilian_build_url():
    z = ZhilianCrawler()
    url = z.build_url("Java", "北京", 1)
    assert "kw=Java" in url
    assert "p=1" in url


def test_zhilian_parse_detail():
    z = ZhilianCrawler()
    el = FakeEl("岗位职责：负责测试\n任职要求：熟悉 Python")
    page = FakePage(cards=[el])
    desc, req = z.parse_detail(page)
    assert "负责测试" in desc
    assert "熟悉 Python" in req


def test_zhilian_extract_detail_urls():
    z = ZhilianCrawler()
    # evaluate 返回脚本执行后的结果：positionURL 已映射为字符串或 None
    page = FakePage(evaluate_result=["https://a.com/1", None, "https://a.com/2"])
    urls = z._extract_detail_urls(page)
    assert urls == ["https://a.com/1", "https://a.com/2"]


def test_zhilian_parse_page_classifies_tags():
    z = ZhilianCrawler()
    card = FakeCard(
        elements={
            ".job-card__title-main": FakeEl("测试工程师"),
            ".job-card__salary": FakeEl("10-15K"),
            ".job-card__company-name": FakeEl("某公司"),
            ".job-card__location": FakeEl("北京"),
        },
        tag_elements=[FakeEl("本科"), FakeEl("1-3年"), FakeEl("Python"), FakeEl("自动化测试")],
    )
    page = FakePage(cards=[card], evaluate_result=["https://a.com/detail/1"])
    items = z.parse_page(page, "测试", "北京", 1)
    assert items[0]["education"] == "本科"
    assert items[0]["experience"] == "1-3年"
    assert "Python" in items[0]["skills"]
    assert items[0]["source_url"] == "https://a.com/detail/1"


def test_zhilian_parse_page_sorts_by_publish_time(monkeypatch):
    z = ZhilianCrawler()
    card_old = FakeCard(
        elements={
            ".job-card__title-main": FakeEl("旧岗位"),
            ".job-card__salary": FakeEl("10-15K"),
            ".job-card__company-name": FakeEl("某公司"),
            ".job-card__location": FakeEl("北京"),
        },
        tag_elements=[FakeEl("本科")],
    )
    card_new = FakeCard(
        elements={
            ".job-card__title-main": FakeEl("新岗位"),
            ".job-card__salary": FakeEl("10-15K"),
            ".job-card__company-name": FakeEl("某公司"),
            ".job-card__location": FakeEl("北京"),
        },
        tag_elements=[FakeEl("本科")],
    )
    page = FakePage(cards=[card_old, card_new])
    monkeypatch.setattr(z, "_extract_detail_urls", lambda p: ["url_old", "url_new"])
    monkeypatch.setattr(z, "_extract_publish_times", lambda p: ["2026-11-01", "2026-11-27"])
    items = z.parse_page(page, "测试", "北京", 10)
    # 发布时间最新的（2026-11-27）排前面
    assert items[0]["job_title"] == "新岗位"
    assert items[1]["job_title"] == "旧岗位"


# ---------------------------------------------------------------------------
# 前程无忧（playwright 型）
# ---------------------------------------------------------------------------
def test_job51_build_url():
    j = Job51Crawler()
    url = j.build_url("Java", None, 1)
    assert "keyword=Java" in url
    assert "pageNum=1" in url


def test_job51_parse_sensors():
    raw = '{"jobId": "123", "jobTitle": "开发", "jobSalary": "1-2万"}'
    info = Job51Crawler._parse_sensors(raw)
    assert info["jobId"] == "123"
    assert info["jobTitle"] == "开发"


def test_job51_parse_sensors_invalid():
    assert Job51Crawler._parse_sensors("not json") == {}
    assert Job51Crawler._parse_sensors("") == {}


def test_job51_detail_url():
    assert Job51Crawler._detail_url("174286219") == "https://jobs.51job.com/all/174286219.html"
    assert Job51Crawler._detail_url(None) is None


def test_job51_parse_detail():
    j = Job51Crawler()
    el = FakeEl("岗位职责：负责运维\n任职要求：熟悉 Linux\n熟悉 Docker")
    page = FakePage(cards=[el], url="https://jobs.51job.com/all/1.html")
    desc, req = j.parse_detail(page)
    assert "负责运维" in desc
    assert "熟悉 Linux" in req


def test_job51_parse_detail_captcha_returns_none():
    j = Job51Crawler()
    page = FakePage(cards=[], url="https://jobs.51job.com/all/1.html")
    # 通过 title 无法在 FakePage 表达，改用 monkeypatch 模拟 title
    page.title = lambda: "滑动验证"
    assert j.parse_detail(page) == (None, None)


