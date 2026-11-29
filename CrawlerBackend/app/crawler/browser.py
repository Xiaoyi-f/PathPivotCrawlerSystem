"""
浏览器封装：Playwright 同步 API

封装成可复用的 BrowserCrawler，子类实现 parse_page()
"""
import os
import random
import threading
from abc import ABC, abstractmethod
from concurrent.futures import ThreadPoolExecutor, as_completed

from playwright.sync_api import Page, sync_playwright

from app.config import BROWSER_DETAIL_MAX_WORKERS
from app.utils.anti_detect import INIT_SCRIPT, USER_AGENTS
from app.utils.logger import get_logger

logger = get_logger("crawler.browser")

# 浏览器启动参数
# Docker 容器内以 root 运行 Chromium 需追加 --no-sandbox，通过环境变量 PW_NO_SANDBOX=1 开启
# 本地开发不设该变量，保持原启动参数
_LAUNCH_ARGS = ["--disable-blink-features=AutomationControlled"]
if os.getenv("PW_NO_SANDBOX") == "1":
    _LAUNCH_ARGS = _LAUNCH_ARGS + ["--no-sandbox", "--disable-dev-shm-usage"]

# 线程本地存储：每个 worker 线程缓存独立的 playwright 实例
# sync_playwright 对象绑定创建线程的 greenlet，不能跨线程共享，故每线程独立
_thread_local = threading.local()


class BrowserCrawler(ABC):
    """Playwright 型爬虫基类，针对需要登录/反爬的商业平台"""

    # 类变量 -> self.xxx 优先访问实例变量，找不到直接找类变量调用，不要出现实例变量和类变量同名情况
    source_key: str = "browser"
    source_name: str = "browser"
    base_url: str = ""
    # 是否必须登录才能抓取（True 时 crawl 会自动弹窗登录，登录成功后保存并复用）
    login_required: bool = False
    # 登录页地址（弹窗登录时打开，子类按平台覆盖）
    login_url: str | None = None
    # 登录成功后才会出现的元素选择器（可选，用于辅助判断是否已登录）
    login_check_selector: str | None = None
    # 等待手动登录的超时秒数
    login_timeout: int = 300
    # 登录态文件（可选），首次登录后 context.storage_state 保存，之后复用
    storage_state_path: str | None = None
    # 登录页 URL 关键词：登录态检测时，URL 含这些词说明仍停留在登录页
    login_url_keywords: tuple = ("login", "passport", "signin", "sign-in")

    def __init__(
        self,
        headless: bool = True,
        slow_mo: int = 0,
        storage_state: str | None = None,
    ):
        self.headless = headless
        self.slow_mo = slow_mo
        # 未显式传入登录态时，自动定位并复用已保存的登录态文件
        self.storage_state = storage_state or self._locate_state()
        # 采集失败原因，供服务层回传前端做精准提示（与 requests 基类 last_error 对齐）
        self.last_error = None
        # 是否补抓详情页正文；子类可据登录态关闭（如 job51 未登录时详情必触发滑动验证）
        self.enrich_detail = True

    def _set_error(self, code: str, reason: str, recoverable: bool = False):
        """记录采集失败原因，供服务层回传前端做精准提示与登录引导"""
        self.last_error = {"code": code, "reason": reason, "recoverable": recoverable}

    def _new_page(self) -> tuple:
        """启动浏览器并返回 (playwright, browser, page)"""
        pw = sync_playwright().start() # 启动自动化浏览器引擎
        user_agent = random.choice(USER_AGENTS)
        browser = pw.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
            args=_LAUNCH_ARGS,
        )
        context = browser.new_context(
            user_agent=user_agent,
            storage_state=self.storage_state,
            locale="zh-CN" # 现场 
        )
        page = context.new_page()
        page.add_init_script(INIT_SCRIPT)
        return pw, browser, page

    def crawl(self, keyword: str, city: str | None = None, page: int = 1, limit: int = 20) -> list[dict]:
        """打开列表页 -> 子类解析 -> 详情页补抓 job_desc / job_requirements -> 关闭浏览器"""
        # 需要登录但还没有登录态时，直接返回空并提示先去数据源管理登录，不在此处自动弹窗
        if self.login_required and not self.storage_state:
            logger.error("%s 需要登录态，请先在数据源管理中完成登录", self.source_name)
            return []
        pw = browser = None
        try:
            pw, browser, page_obj = self._new_page()
            url = self.build_url(keyword, city, page)
            logger.info("Playwright 打开 %s", url)
            page_obj.goto(url, wait_until="domcontentloaded", timeout=30000)
            page_obj.wait_for_timeout(random.randint(1500, 3000))
            items = self.parse_page(page_obj, keyword, city, limit)
            # 详情页补抓：并发抓详情（每线程独立 playwright 实例 + 复用登录态）
            if self.enrich_detail:
                items = self._enrich_details(items, max_workers=BROWSER_DETAIL_MAX_WORKERS)
            return items
        finally:
            if browser is not None:
                browser.close()
            if pw is not None:
                pw.stop()

    def _default_state_path(self) -> str:
        """默认登录态文件路径：DATA_DIR/browser_state/{source_key}.json"""
        from app.config import DATA_DIR

        return os.path.join(DATA_DIR, "browser_state", self.source_key + ".json")

    def _locate_state(self) -> str | None:
        """自动定位已保存的登录态文件（存在才返回路径，否则 None）"""
        path = self.storage_state_path or self._default_state_path()
        if path and os.path.exists(path):
            logger.info("检测到已保存的登录态，自动复用：%s", path)
            return path
        return None

    @abstractmethod
    def build_url(self, keyword: str, city: str | None, page: int) -> str:
        """构造搜索 URL（子类必须实现）"""
        raise NotImplementedError

    @abstractmethod
    def parse_page(self, page: Page, keyword: str, city: str | None, limit: int) -> list[dict]:
        """解析当前页面返回标准 JD 列表（子类必须实现）"""
        raise NotImplementedError

    def parse_detail(self, page: Page, keyword: str | None = None) -> tuple[str | None, str | None]:
        """
        解析详情页，返回 (job_desc, job_requirements)

        子类按平台覆盖；默认返回空，表示该平台列表页已含正文无需补抓
        """
        return None, None

    def _enrich_details(self, items: list[dict], max_workers: int | None = None) -> list[dict]:
        """对列表阶段缺 job_desc / job_requirements 的记录，并发抓详情页补齐"""
        pending = [it for it in items if not it.get("job_desc") and not it.get("job_requirements")]
        if not pending:
            return items

        max_workers = max_workers or BROWSER_DETAIL_MAX_WORKERS
        logger.info("%s 需补抓详情 %d 条", self.source_name, len(pending))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {pool.submit(self._fetch_detail_one, it): it for it in pending}
            for fut in as_completed(future_map):
                it = future_map[fut]
                try:
                    desc, req = fut.result()
                    if desc:
                        it["job_desc"] = desc
                    if req:
                        it["job_requirements"] = req
                except Exception as exc:  # noqa: BLE001
                    logger.warning("%s 详情补抓失败: %s", self.source_name, exc)
        return items

    def _thread_context(self):
        """获取当前线程独立的 playwright context（复用登录态）"""
        ctx = getattr(_thread_local, "context", None)
        if ctx is not None:
            return ctx
        pw = sync_playwright().start()
        browser = pw.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
            args=_LAUNCH_ARGS,
        )
        context = browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            storage_state=self.storage_state,
            locale="zh-CN",
        )
        _thread_local.pw = pw
        _thread_local.browser = browser
        _thread_local.context = context
        return context

    def _fetch_detail_one(self, item: dict) -> tuple[str | None, str | None]:
        """单条详情抓取：线程独立 context 跳详情页 -> parse_detail"""
        url = item.get("source_url")
        if not url:
            return None, None
        context = self._thread_context()
        page = context.new_page()
        page.add_init_script(INIT_SCRIPT)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(random.randint(800, 1600))
            return self.parse_detail(page, item.get("job_title"))
        finally:
            page.close()

    def _make_jd(self, **kwargs) -> dict:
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
        jd.update(kwargs) # 原地可覆盖更新
        return jd
