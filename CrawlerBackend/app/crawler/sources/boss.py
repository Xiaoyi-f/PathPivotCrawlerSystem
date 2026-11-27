"""
BOSS直聘（zhipin.com）：requests 型

走 wapi 接口 + 导入的 Cookie 登录态，绕开 Playwright 打开页面被反爬清空（about:blank）的问题
"""
import os

from requests.exceptions import ConnectionError, Timeout

from app.config import DATA_DIR, REQUEST_TIMEOUT
from app.crawler.base import BaseCrawler
from app.crawler.city import resolve_boss_city
from app.utils import cookie_store
from app.utils.jd_parse import split_jd
from app.utils.logger import get_logger

logger = get_logger("crawler.boss")

SEARCH_API = "https://www.zhipin.com/wapi/zpgeek/search/joblist.json"
DETAIL_API = "https://www.zhipin.com/wapi/zpgeek/job/detail.json"


class BossCrawler(BaseCrawler):
    source_key = "boss"
    source_name = "BOSS直聘"
    base_url = "https://www.zhipin.com"
    login_required = True
    login_url = "https://www.zhipin.com/web/user/?ka=header-login"
    cookie_import_supported = True
    # 请求间隔：过长会超过前端 30s 超时上限导致"假超时"，过短会加剧 code=37 风控
    # 8s + 0.3 抖动（约 5.6~10.4s）在可控区间内，失败能快速返回清晰提示
    request_interval = 8
    request_jitter = 0.3

    def __init__(self, timeout=REQUEST_TIMEOUT):
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.zhipin.com/web/geek/job",
            "Origin": "https://www.zhipin.com",
            "X-Requested-With": "XMLHttpRequest",
        }
        super().__init__(timeout=timeout, headers=headers)

    def _state_path(self):
        return os.path.join(DATA_DIR, "browser_state", self.source_key + ".json")

    def _build_form(self, keyword, city, page):
        city_code = resolve_boss_city(city)
        return {
            "scene": "1",
            "query": keyword,
            "city": str(city_code),
            "page": str(page),
            "pageSize": "30",
        }

    def crawl(self, keyword, city=None, page=1, limit=20):
        cookie_jar = cookie_store.load_cookie_jar(self._state_path())
        if not cookie_jar:
            logger.warning("BOSS 未导入登录 Cookie，请先在数据源管理导入 Cookie")
            self._set_error("login_required", "BOSS 尚未导入登录 Cookie，请到「数据源管理」导入 Cookie", recoverable=True)
            return []
        form = self._build_form(keyword, city, page)
        try:
            resp = self.post(SEARCH_API, data=form, cookies=cookie_jar)
        except (Timeout, ConnectionError) as exc:
            logger.warning("BOSS 列表接口超时/连接被挂起: %s", exc)
            self._set_error("timeout", "BOSS 接口请求超时，连接可能被风控挂起，请冷却后重试或更换网络环境", recoverable=False)
            return []
        except Exception as exc:  # noqa: BLE001
            logger.warning("BOSS 列表接口请求异常: %s", exc)
            self._set_error("risk_control", "BOSS 接口请求异常，可能触发风控，请稍后重试", recoverable=False)
            return []
        try:
            payload = resp.json()
        except ValueError:
            logger.warning("BOSS 列表接口返回非 JSON")
            self._set_error("risk_control", "BOSS 列表接口返回异常，可能触发风控", recoverable=False)
            return []
        jobs, metas = self._parse_jobs(payload, limit)
        self._fill_details(jobs, metas, cookie_jar)
        return jobs

    def _parse_jobs(self, payload, limit):
        items = []
        metas = []
        if not isinstance(payload, dict):
            return items, metas
        code = payload.get("code")
        if code != 0:
            msg = payload.get("message") or ""
            if code == 1:
                logger.warning("BOSS 登录态失效（code=1），请重新登录并导入 Cookie")
                self._set_error("login_expired", "BOSS 登录态已失效，请重新登录并导入 Cookie", recoverable=True)
            elif code == 37:
                logger.warning("BOSS 触发环境/频率风控（code=37），请降低频率、冷却一段时间后再试，勿反复重试")
                self._set_error("risk_control", "BOSS 触发环境/频率风控（code=37），重新登录无法解决，请降低频率并冷却后再试", recoverable=False)
            else:
                logger.warning("BOSS 列表接口 code=%s message=%s", code, msg)
                self._set_error("risk_control", msg or "BOSS 接口返回异常，可能触发风控", recoverable=False)
            return items, metas
        zp_data = payload.get("zpData") or {}
        job_list = zp_data.get("jobList") or []
        for job in job_list[:limit]:
            encrypt_job_id = job.get("encryptJobId") or ""
            lid = job.get("lid") or ""
            detail_url = ""
            if encrypt_job_id:
                detail_url = "https://www.zhipin.com/job_detail/%s.html" % encrypt_job_id
            tags = []
            for key in ("jobLabels", "skills"):
                for tag in job.get(key) or []:
                    if tag and tag not in tags:
                        tags.append(tag)
            items.append(
                self._make_jd(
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
            )
            metas.append((encrypt_job_id, lid))
        return items, metas

    def _fill_details(self, items, metas, cookie_jar):
        for item, (encrypt_job_id, lid) in zip(items, metas):
            if not encrypt_job_id:
                continue
            desc, req = self._fetch_detail(encrypt_job_id, lid, cookie_jar)
            item["job_desc"] = desc
            item["job_requirements"] = req

    def _fetch_detail(self, encrypt_job_id, lid, cookie_jar):
        params = {"jobId": encrypt_job_id}
        if lid:
            params["lid"] = lid
        try:
            resp = self.get(DETAIL_API, params=params, cookies=cookie_jar)
            payload = resp.json()
        except Exception as exc:  # noqa: BLE001
            logger.warning("BOSS 详情接口失败 %s: %s", encrypt_job_id, exc)
            return None, None
        if not isinstance(payload, dict) or payload.get("code") != 0:
            return None, None
        job_info = (payload.get("zpData") or {}).get("jobInfo") or {}
        desc_text = job_info.get("jobDesc") or ""
        if len(desc_text) < 30:
            return desc_text or None, None
        return split_jd(desc_text)
