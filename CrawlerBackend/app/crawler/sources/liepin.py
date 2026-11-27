"""
猎聘（liepin.com）：requests 型

走 api-c.liepin.com 搜索接口（免登录），绕开 Playwright 打开页面被反爬清空（blank）的问题

实测结论（2026-11）
- 搜索接口 api-c.liepin.com/api/com.liepin.searchfront4c.pc-search-job 免登录可访问
- 固定 header（X-Fscp-Std-Info 等）+ passThroughForm.scene=init 即可拿到 jobCardList
- 有频率风控，连续高频请求会返回 flag=0，需控制请求节奏
- 职位描述在详情页 .shtml 的 section.job-intro-container 节点（服务端渲染，免登录可抓），
  无需逆向签名，串行请求详情页即可补齐 job_desc/job_requirements
- 城市编码未完整收录，暂按全国抓取，城市信息靠结果 dq 字段还原
"""
import re
import uuid

from app.config import REQUEST_TIMEOUT
from app.crawler.base import BaseCrawler
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.liepin")

SEARCH_API = "https://api-c.liepin.com/api/com.liepin.searchfront4c.pc-search-job"


def _fmt_time(raw):
    """把猎聘 refreshTime（如 20261117101352）格式化为 2026-11-17"""
    if not raw:
        return None
    text = str(raw)
    if len(text) >= 8:
        return "%s-%s-%s" % (text[0:4], text[4:6], text[6:8])
    return text


class LiepinCrawler(BaseCrawler):
    source_key = "liepin"
    source_name = "猎聘"
    base_url = "https://www.liepin.com"
    login_required = False
    login_url = "https://www.liepin.com/login"
    cookie_import_supported = False
    # 猎聘频率风控敏感（短时间连续请求会 flag=0），最小间隔调得更大
    request_interval = 3.0
    request_jitter = 0.4

    def __init__(self, timeout=REQUEST_TIMEOUT):
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Origin": "https://www.liepin.com",
            "Referer": "https://www.liepin.com/zhaopin/",
            "X-Client-Type": "web",
            "X-Fscp-Fe-Version": "",
            "X-Fscp-Std-Info": '{"client_id": "40108"}',
            "X-Fscp-Version": "1.1",
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/json",
        }
        super().__init__(timeout=timeout, headers=headers)

    def _request_headers(self):
        """每次请求生成新 headers，X-Fscp-Trace-Id 需唯一"""
        headers = dict(self.headers)
        headers["X-Fscp-Trace-Id"] = str(uuid.uuid4())
        return headers

    def _build_body(self, keyword, city, page):
        """构造搜索请求体，currentPage 从 0 开始"""
        return {
            "data": {
                "mainSearchPcConditionForm": {
                    "city": "",
                    "dq": "",
                    # pubTime=0 表示「最新发布」排序（实测返回当天最新岗位，默认空串为综合排序会返回多年老岗位）
                    "pubTime": "0",
                    "currentPage": page - 1,
                    "pageSize": 40,
                    "key": keyword,
                    "suggestTag": "",
                    "workYearCode": "0",
                    "compId": "",
                    "compName": "",
                    "compTag": "",
                    "industry": "",
                    "salary": "",
                    "jobKind": "",
                    "compScale": "",
                    "compKind": "",
                    "compStage": "",
                    "eduLevel": "",
                },
                "passThroughForm": {"scene": "init", "skeyword": keyword, "sfrom": "search_job_pc"},
            }
        }

    def crawl(self, keyword, city=None, page=1, limit=20):
        body = self._build_body(keyword, city, page)
        resp = self.post(SEARCH_API, json=body, headers=self._request_headers())
        try:
            payload = resp.json()
        except ValueError:
            logger.warning("猎聘列表接口返回非 JSON")
            return []
        if not isinstance(payload, dict) or payload.get("flag") != 1:
            logger.warning(
                "猎聘列表接口返回异常 flag=%s（可能触发频率风控）",
                payload.get("flag") if isinstance(payload, dict) else None,
            )
            return []
        cards = ((payload.get("data") or {}).get("data") or {}).get("jobCardList") or []
        items = []
        for card in cards[:limit]:
            job = card.get("job") or {}
            comp = card.get("comp") or {}
            item = self._make_jd(
                source_url=job.get("link"),
                company_name=comp.get("compName"),
                job_title=job.get("title") or "",
                salary=job.get("salary"),
                city=job.get("dq"),
                experience=job.get("requireWorkYears"),
                education=job.get("requireEduLevel"),
                job_tags=job.get("labels") or [],
                published_at=_fmt_time(job.get("refreshTime")),
            )
            # 串行请求详情页补职位描述（依赖 throttle 的 3s 间隔，避免触发风控）
            link = job.get("link")
            if link:
                desc, req = self._fetch_detail(link)
                item["job_desc"] = desc
                item["job_requirements"] = req
            items.append(item)
        return items

    def _fetch_detail(self, link: str) -> tuple[str | None, str | None]:
        """请求详情页，解析 section.job-intro-container 正文，拆分为 (job_desc, job_requirements)"""
        try:
            resp = self.get(link, headers=self._request_headers())
        except Exception as exc:  # noqa: BLE001
            logger.warning("猎聘详情页抓取失败 %s: %s", link, exc)
            return None, None
        soup = self.parse_html(resp.text)
        sec = soup.select_one("section.job-intro-container")
        if not sec:
            return None, None
        text = sec.get_text(" ", strip=True)
        # 去掉前缀「职位介绍」与尾部「其他信息 / 猎聘温馨提示」等噪声
        text = re.sub(r"^职位介绍\s*", "", text)
        text = re.split(r"\s*其他信息\s*|猎聘温馨提示", text, maxsplit=1)[0]
        return split_jd(text)
