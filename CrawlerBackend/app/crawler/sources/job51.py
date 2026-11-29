"""
前程无忧（51job.com）：Playwright 型

实测结论（2026-11）
- 未登录可访问搜索结果页，薪资为真实值（不脱敏，优于智联）
- 职位数据内嵌在每个列表项的 sensorsdata 属性中（JSON，URL 已解码）
  字段：jobId / jobTitle / jobSalary / jobArea / jobYear / jobDegree / jobTime / companyId
- 真实选择器（已实测核对）：
    .joblist-item            职位条目
    .jname                   岗位名称
    .sal                     薪资
    .area                    工作地点
    .joblist-item-tags .tag  标签
    公司名需从 .cname / [class*=company-name] 等候选选择器抓取
- 列表为异步渲染，parse 前需 wait_for_selector(".joblist-item")
- 详情页 jobs.51job.com/.../{jobId}.html 未登录 headless 会触发「滑动验证」
  需登录态或 headless=False 人工过验证后，正文在 .job-detail / .bmsg 等节点
"""
import json

from playwright.sync_api import Page

from app.crawler.browser import BrowserCrawler
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.job51")

# 详情正文候选选择器（按优先级，取第一个命中且文本足够长的节点）
DETAIL_SELECTORS = (
    ".job-detail",
    ".bmsg",
    ".job_msg",
    "[class*=job-description]",
    ".job-description",
)


class Job51Crawler(BrowserCrawler):
    source_key = "job51"
    source_name = "前程无忧"
    base_url = "https://www.51job.com"
    # 未登录可爬且薪资真实，登录可选，支持弹窗登录（非强制）
    login_required = False
    login_url = "https://login.51job.com/"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 前程无忧免登录即可抓列表且薪资真实；匿名不补详情正文（详情页 headless 必触发滑动验证）
        self.enrich_detail = False

    def _locate_state(self) -> str | None:
        # 前程无忧不自动复用历史登录态：
        # 51job 网站会把「上次选择的工作地点」（如宜春）写进 cookie/localStorage，
        # 复用登录态后所有搜索都被按该城市过滤，IT 关键词大多返回「暂无相关职位」。
        # 故始终走匿名抓取（全国搜索，列表字段齐全、薪资真实）。
        return None

    def build_url(self, keyword: str, city: str | None, page: int) -> str:
        query = keyword.replace(" ", "%20")
        # sortType=1 按发布时间（最新）排序，保证定时抓取每次优先拿到新发布岗位
        return f"https://we.51job.com/pc/search?keyword={query}&pageNum={page}&sortType=1"

    def parse_page(self, page: Page, keyword: str, city: str | None, limit: int) -> list[dict]:
        # 前程无忧为异步渲染，需等待职位条目出现
        try:
            page.wait_for_selector(".joblist-item", timeout=10000)
        except Exception as exc:  # noqa: BLE001
            logger.warning("等待职位列表超时: %s", exc)

        items: list[dict] = []
        cards = page.query_selector_all(".joblist-item")
        for card in cards[:limit]:
            job_el = card.query_selector(".joblist-item-job")
            raw = job_el.get_attribute("sensorsdata") if job_el else ""
            info = self._parse_sensors(raw)
            company_el = (
                card.query_selector(".cname")
                or card.query_selector("[class*=company-name]")
                or card.query_selector("[class*=company]")
            )
            items.append(
                self._make_jd(
                    source_url=self._detail_url(info.get("jobId")),
                    company_name=self._text(company_el),
                    job_title=info.get("jobTitle") or self._text(card.query_selector(".jname")),
                    salary=info.get("jobSalary"),
                    city=info.get("jobArea"),
                    experience=info.get("jobYear"),
                    education=info.get("jobDegree"),
                    published_at=info.get("jobTime"),
                )
            )
        return items

    def parse_detail(self, page: Page, keyword: str | None = None) -> tuple[str | None, str | None]:
        """详情页正文 -> 拆分 (job_desc, job_requirements)"""
        # 滑动验证页无正文，直接返回空
        if "滑动验证" in page.title() or "验证" in page.title():
            logger.warning("前程无忧详情页触发滑动验证，需登录态或人工过验证")
            return None, None
        for sel in DETAIL_SELECTORS:
            el = page.query_selector(sel)
            if not el:
                continue
            text = el.inner_text().strip()
            if len(text) > 30:
                return split_jd(text)
        return None, None

    @staticmethod
    def _detail_url(job_id) -> str | None:
        if not job_id:
            return None
        return f"https://jobs.51job.com/all/{job_id}.html"

    @staticmethod
    def _parse_sensors(raw: str) -> dict:
        if not raw:
            return {}
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            return {}
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _text(el) -> str | None:
        return el.inner_text().strip() if el else None
