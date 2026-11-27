"""
爬虫基类：requests + retry + BeautifulSoup

子类只需实现 parse() 返回标准 JD 列表
"""
import threading
from abc import ABC, abstractmethod

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from requests.exceptions import ConnectionError, Timeout
from retrying import retry

from app.config import DEFAULT_HEADERS, REQUEST_TIMEOUT, REQUESTS_DETAIL_MAX_WORKERS
from app.utils.logger import get_logger
from app.utils.throttle import throttle

logger = get_logger("crawler.base")

# 线程本地 Session：并发抓详情页时每个线程持有独立连接池，实现 keep-alive 复用
_thread_local = threading.local()


def _is_retryable(exc):
    """超时/连接错误通常是风控挂起连接，重试只会拉长卡死时间并加重风控，直接抛出不再重试"""
    return not isinstance(exc, (Timeout, ConnectionError))


class BaseCrawler(ABC):
    """requests 型爬虫基类"""

    # 子类覆盖：数据源标识 / 中文名 / 根地址
    source_key: str = "base"
    source_name: str = "base"
    base_url: str = ""
    # 最小请求间隔（秒），带 request_jitter 比例随机抖动，降低反爬/风控风险
    # 登录型平台（BOSS）与强风控平台（猎聘）应在子类调大
    request_interval: float = 1.0
    request_jitter: float = 0.5

    def __init__(self, timeout: int = REQUEST_TIMEOUT, headers: dict | None = None):
        """实例属性"""
        self.timeout = timeout
        self.headers = headers or DEFAULT_HEADERS
        self.last_error = None

    def _set_error(self, code: str, reason: str, recoverable: bool = False):
        """记录采集失败原因，供服务层回传前端做精准提示与登录引导"""
        self.last_error = {"code": code, "reason": reason, "recoverable": recoverable}

    def _session(self) -> requests.Session:
        """取线程本地 Session，复用连接池（keep-alive），并发抓取时避免反复建连"""
        session = getattr(_thread_local, "session", None)
        if session is None:
            session = requests.Session()
            adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            session.headers.update(self.headers)
            _thread_local.session = session
        return session

    @retry(stop_max_attempt_number=3, wait_exponential_multiplier=1000, wait_exponential_max=8000, retry_on_exception=_is_retryable)
    def get(self, url: str, params: dict | None = None, **kwargs) -> requests.Response:
        """带重试的 GET，失败自动重试 3 次（指数退避）"""
        throttle(self.source_key, self.request_interval, self.request_jitter)
        headers = kwargs.pop("headers", self.headers)
        resp = self._session().get(
            url,
            params=params,
            headers=headers,
            timeout=self.timeout,
            allow_redirects=True,
            verify=False,
            **kwargs
        )
        resp.raise_for_status()
        resp.encoding = "utf-8"
        return resp

    @retry(stop_max_attempt_number=3, wait_exponential_multiplier=1000, wait_exponential_max=8000, retry_on_exception=_is_retryable)
    def post(self, url: str, data: dict | None = None, json: dict | None = None, **kwargs) -> requests.Response:
        """带重试的 POST，返回响应（子类可调 .json() 或 .text）"""
        throttle(self.source_key, self.request_interval, self.request_jitter)
        headers = kwargs.pop("headers", self.headers)
        resp = self._session().post(
            url,
            data=data,
            json=json,
            headers=headers,
            timeout=self.timeout,
            allow_redirects=True,
            verify=False,
            **kwargs,
        )
        resp.raise_for_status()
        resp.encoding = "utf-8"
        return resp

    @staticmethod
    def parse_html(html_text: str) -> BeautifulSoup:
        """HTML 文本转 BeautifulSoup 对象"""
        return BeautifulSoup(html_text, "html.parser")

    def fetch_detail(self, url: str) -> str | None:
        """请求详情页并返回 HTML 文本，失败返回 None（详情抓取容错，不阻断主流程）"""
        try:
            resp = self.get(url)
            return resp.text
        except Exception as exc:  # noqa: BLE001
            logger.warning("详情页抓取失败 %s: %s", url, exc)
            return None

    def fetch_details_concurrent(self, urls: list[str], max_workers: int | None = None) -> list[str | None]:
        """并发抓取多个详情页，返回与 urls 对齐的 HTML 文本列表"""
        if not urls:
            return []
        max_workers = max_workers or REQUESTS_DETAIL_MAX_WORKERS
        from concurrent.futures import ThreadPoolExecutor, as_completed

        results: list[str | None] = [None] * len(urls)
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {pool.submit(self.fetch_detail, url): idx for idx, url in enumerate(urls)}
            for fut in as_completed(future_map):
                idx = future_map[fut]
                try:
                    results[idx] = fut.result()
                except Exception as exc:  # noqa: BLE001
                    logger.warning("详情并发任务失败: %s", exc)
        return results

    @abstractmethod
    def crawl(self, keyword: str, city: str | None = None, page: int = 1, limit: int = 20) -> list[dict]:
        """抓取并返回标准 JD 列表（子类实现）"""
        raise NotImplementedError # 子类必须实现 

    def _make_jd(self, **kwargs) -> dict:
        """构建标准 JD，自动补齐 source / source_name / crawled_at"""
        from app.utils.time import now_str

        jd = {
            "source": self.source_key,
            "source_name": self.source_name,
            "source_url": None,
            "company_name": None,
            "job_title": "",
            "salary": None,
            "city": None,
            "experience": None,
            "education": None,
            "job_tags": [],
            "job_desc": None,
            "job_requirements": None,
            "skills": [],
            "published_at": None,
            "crawled_at": now_str(),
        }
        jd.update(kwargs)
        return jd
