"""
智联招聘（zhaopin.com）：Playwright 型

实测结论（2026-11）
- 未登录可访问搜索结果页，职位数据为服务端渲染，可直接从 DOM 抓取
- 但薪资未登录时被脱敏显示为 **-**元（需登录才能拿到真实薪资）
- 搜索页会 302 到 https://www.zhaopin.com/jobs/?kw=关键词
- 职位详情 URL 内嵌在 window.__INITIAL_STATE__.positionList[].positionURL
- 详情正文在 .describtion-card__detail-content，含「岗位职责」「任职要求」两段
- 列表真实选择器：
    .job-card                        职位卡片
    .job-card__title-main            岗位名称
    .job-card__salary                薪资
    .job-card__company-name          公司名称
    .job-card__location              工作地点
    .job-card__skill-tag             标签（第一个通常为学历，第二个为经验，其余为技能）
"""
from urllib.parse import quote

from playwright.sync_api import Page

from app.crawler.browser import BrowserCrawler
from app.crawler.city import normalize_city_name
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.zhilian")

EDU_KEYWORDS = ("本科", "硕士", "博士", "大专", "中专", "高中", "学历不限", "MBA")
EXP_KEYWORDS = ("年", "应届", "经验不限", "在校")

# 详情正文选择器（含岗位职责 + 任职要求）
DETAIL_CONTENT_SELECTOR = ".describtion-card__detail-content"


class ZhilianCrawler(BrowserCrawler):
    source_key = "zhilian"
    source_name = "智联招聘"
    base_url = "https://www.zhaopin.com"
    # 未登录可爬，但登录后薪资才显示真实值，故支持弹窗登录（非强制）
    login_required = False
    login_url = "https://passport.zhaopin.com/login"

    def build_url(self, keyword: str, city: str | None, page: int) -> str:
        query = quote(keyword)
        city_name = normalize_city_name(city)
        return f"https://sou.zhaopin.com/?kw={query}&city={quote(city_name)}&p={page}"

    def parse_page(self, page: Page, keyword: str, city: str | None, limit: int) -> list[dict]:
        items: list[dict] = []
        # 详情 URL 与发布时间内嵌在 INITIAL_STATE，与卡片按索引对齐
        detail_urls = self._extract_detail_urls(page)
        publish_times = self._extract_publish_times(page)
        cards = page.query_selector_all(".job-card")
        # 按发布时间降序重排索引（空值排最后），优先抓最新发布岗位
        idxs = list(range(min(len(cards), len(detail_urls))))
        idxs.sort(
            key=lambda i: (publish_times[i] if i < len(publish_times) and publish_times[i] else ""),
            reverse=True,
        )
        for idx in idxs[:limit]:
            card = cards[idx]
            title_el = card.query_selector(".job-card__title-main")
            salary_el = card.query_selector(".job-card__salary")
            company_el = card.query_selector(".job-card__company-name")
            location_el = card.query_selector(".job-card__location")
            tag_els = card.query_selector_all(".job-card__skill-tag")
            if not title_el:
                continue

            tags = [t.inner_text().strip() for t in tag_els]
            tags = [t for t in tags if t]
            education = None
            experience = None
            skills = []
            for t in tags:
                if any(k in t for k in EDU_KEYWORDS):
                    education = t
                elif any(k in t for k in EXP_KEYWORDS):
                    experience = t
                else:
                    skills.append(t)

            items.append(
                self._make_jd(
                    source_url=detail_urls[idx] if idx < len(detail_urls) else None,
                    company_name=self._text(company_el),
                    job_title=self._text(title_el),
                    salary=self._text(salary_el),
                    city=self._text(location_el) or city,
                    experience=experience,
                    education=education,
                    job_tags=skills,
                    skills=skills,
                )
            )
        return items

    def parse_detail(self, page: Page, keyword: str | None = None) -> tuple[str | None, str | None]:
        """详情页正文 -> 拆分 (job_desc, job_requirements)"""
        el = page.query_selector(DETAIL_CONTENT_SELECTOR)
        if not el:
            return None, None
        return split_jd(el.inner_text())

    @staticmethod
    def _extract_detail_urls(page: Page) -> list[str]:
        """从 window.__INITIAL_STATE__.positionList 提取详情 URL"""
        urls = page.evaluate(
            """() => {
                const s = (window.__INITIAL_STATE__ || {});
                const list = s.positionList || [];
                return list.map(function (it) {
                    return it.positionURL || it.positionUrl || null;
                });
            }"""
        )
        return [u for u in urls if u]

    @staticmethod
    def _extract_publish_times(page: Page) -> list[str]:
        """从 window.__INITIAL_STATE__.positionList 提取发布时间（与卡片按索引对齐）"""
        return page.evaluate(
            """() => {
                const s = (window.__INITIAL_STATE__ || {});
                const list = s.positionList || [];
                return list.map(function (it) {
                    return it.publishTime || null;
                });
            }"""
        )

    @staticmethod
    def _text(el) -> str | None:
        return el.inner_text().strip() if el else None
