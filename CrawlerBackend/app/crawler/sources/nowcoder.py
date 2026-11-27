"""
牛客网（nowcoder.com）：requests 型

走搜索页 SSR（window.__INITIAL_STATE__）+ 详情页 SSR 补职位描述，免登录

实测结论（2026-11）
- 搜索页 https://www.nowcoder.com/search/job?query=关键词&type=job 返回 SSR 数据
- 需先访问首页拿 cookie，否则搜索页返回空壳（约 5KB），连续高频请求也会返回空壳
- 列表字段在 jobList 数组里，字段（已实测核对）
    jobName 岗位名（带「社招 | /实习 | 」前缀）/ salaryText 薪资文本（现成格式化）
    jobCity 城市 / companyNameText 公司名 / jobKeys 技能标签（逗号分隔）
    id 职位 id / refreshTime 毫秒时间戳 / eduLevel 学历编码 / workYearType 经验编码
- 详情页 https://www.nowcoder.com/jobs/detail/{id} 的 SSR 里
    store.jobDetail.detail.ext 是 JSON 字符串，含
    infos = 岗位职责 / requirements = 任职要求
- 学历编码 0=不限 5000=本科 7000=硕士，经验编码 0=不限 1=1-3年 3=3-5年 5=5-10年
"""
import json
import time

from app.config import REQUEST_TIMEOUT
from app.crawler.base import BaseCrawler
from app.utils.logger import get_logger

logger = get_logger("crawler.nowcoder")

SEARCH_URL = "https://www.nowcoder.com/search/job"
HOME_URL = "https://www.nowcoder.com/"
DETAIL_URL = "https://www.nowcoder.com/jobs/detail/{job_id}"

EDU_LEVEL_MAP = {
    0: "不限",
    2000: "中专",
    3000: "大专",
    5000: "本科",
    7000: "硕士",
    9000: "博士",
}

WORK_YEAR_MAP = {
    0: "不限",
    1: "1-3年",
    2: "1-3年",
    3: "3-5年",
    5: "5-10年",
    7: "10年以上",
}


def _ms_to_date(raw) -> str | None:
    """毫秒时间戳转日期字符串 2026-11-23"""
    if not raw:
        return None
    try:
        return time.strftime("%Y-%m-%d", time.localtime(int(raw) / 1000))
    except (ValueError, OSError, TypeError):
        return None


def _clean_title(raw) -> str:
    """去掉牛客 jobName 自带的「社招 | / 校招 | / 实习 | 」前缀"""
    if not raw:
        return ""
    text = str(raw)
    for prefix in ("社招 | ", "校招 | ", "实习 | "):
        if text.startswith(prefix):
            text = text[len(prefix):]
            break
    return text.strip()


class NowcoderCrawler(BaseCrawler):
    source_key = "nowcoder"
    source_name = "牛客网"
    base_url = "https://www.nowcoder.com"
    login_required = False
    # 牛客高频请求会返回空壳，配合已有 sleep 再加一层最小间隔保险
    request_interval = 1.5
    request_jitter = 0.4

    def __init__(self, timeout=REQUEST_TIMEOUT):
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }
        super().__init__(timeout=timeout, headers=headers)

    def _extract_initial_state(self, html):
        """从 HTML 提取 window.__INITIAL_STATE__ 后的 JSON 对象"""
        start = html.find("window.__INITIAL_STATE__=")
        if start < 0:
            return None
        brace = html.find("{", start)
        if brace < 0:
            return None
        try:
            return json.JSONDecoder().raw_decode(html[brace:])[0]
        except ValueError:
            return None

    def _find_job_list(self, obj):
        """递归查找 jobList 数组"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "jobList" and isinstance(value, list) and value:
                    return value
                found = self._find_job_list(value)
                if found:
                    return found
        elif isinstance(obj, list):
            for value in obj[:12]:
                found = self._find_job_list(value)
                if found:
                    return found
        return None

    def crawl(self, keyword, city=None, page=1, limit=20):
        # 1. 先访问首页拿 cookie，否则搜索页返回空壳
        try:
            self.get(HOME_URL)
        except Exception as exc:  # noqa: BLE001
            logger.warning("牛客首页访问失败（可能被风控）: %s", exc)
        time.sleep(2)

        # 2. 搜索页拿列表 SSR，返回空壳时冷却后重试一次
        data = None
        for attempt in range(2):
            try:
                resp = self.get(SEARCH_URL, params={"query": keyword, "type": "job"})
            except Exception as exc:  # noqa: BLE001
                logger.error("牛客搜索页请求失败: %s", exc)
                return []
            data = self._extract_initial_state(resp.text)
            if data:
                break
            logger.warning("牛客搜索页未返回 SSR 数据（第 %d 次），冷却后重试", attempt + 1)
            time.sleep(4)

        if not data:
            logger.warning("牛客搜索页多次未返回 SSR 数据（可能被风控，请稍后重试）")
            return []

        job_list = self._find_job_list(data)
        if not job_list:
            logger.warning("牛客搜索页未解析到 jobList")
            return []

        # 按 newestOrderScore 降序（最新发布优先），SSR 默认按综合排序，需手动重排保证每次抓到新岗位
        job_list = sorted(job_list, key=lambda j: j.get("newestOrderScore") or 0, reverse=True)

        items = []
        for job in job_list[:limit]:
            jd = self._parse_list_item(job)
            # 3. 详情页补职位描述，串行控制节奏避免风控
            job_id = job.get("id")
            if job_id:
                desc, requirements = self._fetch_detail(job_id)
                jd["job_desc"] = desc
                jd["job_requirements"] = requirements
                time.sleep(0.8)
            items.append(jd)
        return items

    def _parse_list_item(self, job):
        """把 jobList 单条转成标准 JD（不含职位描述，描述由详情页补）"""
        comp = job.get("recommendInternCompany") or {}
        company = job.get("companyNameText") or comp.get("companyName")

        job_keys = job.get("jobKeys") or ""
        tags = [t.strip() for t in job_keys.split(",") if t and t.strip()]

        return self._make_jd(
            source_url=DETAIL_URL.format(job_id=job.get("id")) if job.get("id") else None,
            company_name=company,
            job_title=_clean_title(job.get("jobName")),
            salary=job.get("salaryText"),
            city=job.get("jobCity"),
            experience=WORK_YEAR_MAP.get(job.get("workYearType")),
            education=EDU_LEVEL_MAP.get(job.get("eduLevel")),
            job_tags=tags,
            published_at=_ms_to_date(job.get("refreshTime")),
        )

    def _fetch_detail(self, job_id):
        """请求详情页，返回 (job_desc, job_requirements)，失败返回 (None, None)"""
        url = DETAIL_URL.format(job_id=job_id)
        try:
            resp = self.get(url)
        except Exception as exc:  # noqa: BLE001
            logger.warning("牛客详情页抓取失败 %s: %s", url, exc)
            return None, None

        data = self._extract_initial_state(resp.text)
        if not data:
            return None, None

        try:
            detail = data.get("store", {}).get("jobDetail", {}).get("detail", {})
        except AttributeError:
            return None, None

        ext_raw = detail.get("ext")
        if not ext_raw:
            return None, None

        try:
            ext = json.loads(ext_raw) if isinstance(ext_raw, str) else ext_raw
        except (ValueError, TypeError):
            return None, None

        if not isinstance(ext, dict):
            return None, None

        desc = ext.get("infos") or None
        requirements = ext.get("requirements") or None
        return desc, requirements
