"""
BOSS直聘 CDP 一键抓取：Playwright connect_over_cdp 连用户手动开启的调试浏览器

原理
- 复用真实浏览器（Edge/Chrome 调试端口）的登录态与真实指纹，绕过 requests 直连触发的 code=37 环境风控
- 打开搜索页监听 joblist.json 响应拿列表 JSON（真实浏览器发出的请求，指纹真实）
- 逐条打开详情页监听 detail.json 响应 + DOM 兜底拿职位描述
- 账号安全：仅抓一页、条数上限 20、详情间隔随机 2~4 秒、复用登录态不重复登录

用户侧用法
1. 手动启动带调试端口的浏览器并登录 BOSS，如:
   msedge --remote-debugging-port=9222 --user-data-dir="<临时目录>"
2. 前端点「BOSS 一键启动」按钮，后端自动连 9222 端口抓取
"""
import random
import time

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from app.config import REQUEST_TIMEOUT
from app.crawler.base import BaseCrawler
from app.crawler.city import resolve_boss_city
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.boss_cdp")

# 调试浏览器 CDP 地址（用户手动开启的 Edge/Chrome 调试端口）
CDP_URL = "http://127.0.0.1:9222"

# 账号安全：CDP 通道条数上限，避免单次抓取过多触发风控
CDP_MAX_LIMIT = 20
# 详情抓取间隔区间（秒），温和抓取保护账号
DETAIL_DELAY_RANGE = (2.0, 4.0)

# 搜索页列表接口关键字（真实浏览器发出的 joblist.json 请求）
LIST_API_KEY = "joblist.json"
DETAIL_API_KEY = "detail.json"

# 职位描述正文可能出现的 DOM 选择器（BOSS 详情页），按优先级排列
DESC_SELECTORS = [
    ".job-sec-text",
    "div.job-sec-text",
    "div[class*='job-sec-text']",
    ".job-detail .job-sec-text",
    "div.job-detail-section",
    "div[class*='job-detail'] div[class*='text']",
]


def _html_to_text(html):
    """HTML 富文本转纯文本，保留段落与换行结构"""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(["p", "div", "li"]):
        block.append("\n")
    text = soup.get_text("\n")
    lines = [ln.strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


class BossCdpCrawler(BaseCrawler):
    """BOSS CDP 抓取器：复用 BaseCrawler 的标准 JD 构建与失败原因结构化，crawl 走真浏览器"""

    source_key = "boss"
    source_name = "BOSS直聘"
    base_url = "https://www.zhipin.com"
    login_required = True

    def __init__(self, timeout=REQUEST_TIMEOUT):
        super().__init__(timeout=timeout, headers={})

    def crawl(self, keyword, city=None, page=1, limit=20):
        """CDP 抓取：列表 -> 详情，返回标准 JD 列表"""
        limit = min(max(limit, 1), CDP_MAX_LIMIT)
        city_code = resolve_boss_city(city)

        with sync_playwright() as pw:
            try:
                browser = pw.chromium.connect_over_cdp(CDP_URL)
            except Exception as exc:  # noqa: BLE001
                logger.warning("BOSS CDP 连接失败（调试浏览器未启动或端口不符）: %s", exc)
                self._set_error(
                    "cdp_not_running",
                    "未检测到调试浏览器，请先启动 Edge/Chrome 调试模式并登录 BOSS（端口 9222）",
                    recoverable=True,
                )
                return []

            contexts = browser.contexts
            if not contexts:
                logger.warning("BOSS CDP 未找到浏览器上下文")
                self._set_error(
                    "cdp_not_running",
                    "未检测到浏览器登录上下文，请确认调试浏览器已打开 BOSS 并登录",
                    recoverable=True,
                )
                return []

            context = contexts[0]

            # 1. 打开搜索页，监听 joblist.json 响应拿列表
            list_payload = self._fetch_list(context, keyword, city_code)
            if list_payload is None:
                return []

            jobs = self._parse_jobs(list_payload, limit)
            if not jobs:
                logger.warning("BOSS CDP 列表为空，关键词可能无匹配或列表结构变化")
                self._set_error("no_result", "BOSS 未返回岗位，请确认搜索页已登录且关键词有结果", recoverable=True)
                return []

            # 2. 逐条抓详情（温和间隔，保护账号）
            for idx, item in enumerate(jobs):
                encrypt_job_id = item.pop("_encrypt_job_id", None)
                if not encrypt_job_id:
                    continue
                desc, req = self._fetch_detail(context, encrypt_job_id)
                item["job_desc"] = desc
                item["job_requirements"] = req
                # 账号安全：详情间隔随机 2~4 秒，避免高频触发风控
                if idx < len(jobs) - 1:
                    time.sleep(random.uniform(*DETAIL_DELAY_RANGE))

            return jobs

    def _fetch_list(self, context, keyword, city_code):
        """打开搜索页并监听 joblist.json 响应，返回列表 payload（失败返回 None）"""
        try:
            page = context.new_page()
        except Exception as exc:  # noqa: BLE001
            logger.warning("BOSS CDP 打开新页面失败（调试浏览器可能已关闭）: %s", exc)
            self._set_error("cdp_browser_closed", "调试浏览器已关闭，请重新启动调试浏览器并登录 BOSS 后再试", recoverable=True)
            return None
        captured = {}

        def on_response(resp):
            try:
                if LIST_API_KEY in resp.url:
                    payload = resp.json()
                    if isinstance(payload, dict) and payload.get("code") == 0:
                        captured["payload"] = payload
            except Exception:  # noqa: BLE001
                pass

        page.on("response", on_response)
        url = "https://www.zhipin.com/web/geek/job?query=%s&city=%s" % (keyword, city_code)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            # 等待列表接口返回（真实浏览器异步加载）
            page.wait_for_timeout(4500)
        except Exception as exc:  # noqa: BLE001
            logger.warning("BOSS CDP 打开搜索页失败: %s", exc)
            self._set_error("cdp_page_failed", "BOSS 搜索页打开失败，请确认浏览器网络正常", recoverable=False)
            page.close()
            return None
        page.remove_listener("response", on_response)
        page.close()

        payload = captured.get("payload")
        if payload is None:
            # 未捕获到 joblist.json，可能登录态失效或页面异常
            logger.warning("BOSS CDP 未捕获到列表接口响应，可能登录态失效")
            self._set_error("login_expired", "未获取到 BOSS 列表数据，登录态可能已失效，请重新登录调试浏览器", recoverable=True)
            return None
        return payload

    def _parse_jobs(self, payload, limit):
        """把 joblist.json payload 转成标准 JD 列表（复用 requests 版字段映射）"""
        items = []
        zp_data = payload.get("zpData") or {}
        job_list = zp_data.get("jobList") or []
        for job in job_list[:limit]:
            encrypt_job_id = job.get("encryptJobId") or ""
            detail_url = ""
            if encrypt_job_id:
                detail_url = "https://www.zhipin.com/job_detail/%s.html" % encrypt_job_id
            tags = []
            for key in ("jobLabels", "skills"):
                for tag in job.get(key) or []:
                    if tag and tag not in tags:
                        tags.append(tag)
            item = self._make_jd(
                source_url=detail_url or None,
                company_name=job.get("brandName"),
                job_title=job.get("jobName") or "",
                salary=job.get("salaryDesc"),
                city=job.get("cityName"),
                experience=job.get("jobExperience"),
                education=job.get("jobDegree"),
                job_tags=tags,
                published_at=job.get("publishTime"),
            )
            item["_encrypt_job_id"] = encrypt_job_id
            items.append(item)
        return items

    def _fetch_detail(self, context, encrypt_job_id):
        """打开详情页，优先监听 detail.json 响应，DOM 兜底，返回 (job_desc, job_requirements)"""
        url = "https://www.zhipin.com/job_detail/%s.html" % encrypt_job_id
        try:
            page = context.new_page()
        except Exception as exc:  # noqa: BLE001
            logger.warning("BOSS CDP 打开详情页失败（浏览器可能已关闭）%s: %s", encrypt_job_id, exc)
            return None, None
        detail_json_desc = {}

        def on_response(resp):
            try:
                if DETAIL_API_KEY in resp.url:
                    payload = resp.json()
                    if isinstance(payload, dict) and payload.get("code") == 0:
                        job_info = (payload.get("zpData") or {}).get("jobInfo") or {}
                        detail_json_desc["desc"] = job_info.get("jobDesc") or ""
            except Exception:  # noqa: BLE001
                pass

        page.on("response", on_response)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3500)
        except Exception as exc:  # noqa: BLE001
            logger.warning("BOSS CDP 打开详情页失败 %s: %s", encrypt_job_id, exc)
        page.remove_listener("response", on_response)

        dom_html, _ = self._extract_desc_from_dom(page)
        page.close()

        raw = dom_html or detail_json_desc.get("desc", "")
        if not raw:
            return None, None
        desc_text = _html_to_text(raw)
        return split_jd(desc_text)

    @staticmethod
    def _extract_desc_from_dom(page):
        """从详情页 DOM 提取职位描述正文，返回 (html 文本, 来源说明)"""
        for sel in DESC_SELECTORS:
            try:
                loc = page.locator(sel)
                if loc.count() > 0:
                    html = loc.first.inner_html()
                    if html and len(html.strip()) > 30:
                        return html, sel
            except Exception:  # noqa: BLE001
                continue
        try:
            text = page.evaluate(
                """() => {
                    const kw = ['岗位职责','任职要求','职位描述','工作职责','岗位要求','职责描述'];
                    let best = '';
                    const blocks = document.querySelectorAll('div, section, article');
                    for (const b of blocks) {
                        const t = (b.innerText || '').trim();
                        if (t.length > best.length && kw.some(k => t.includes(k))) {
                            best = t;
                        }
                    }
                    return best;
                }"""
            )
            if text and len(text) > 30:
                return text, "js-keyword"
        except Exception:  # noqa: BLE001
            pass
        return None, None
