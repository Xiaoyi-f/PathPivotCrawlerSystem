"""
定时抓取调度引擎

后台守护线程按固定间隔扫描到期任务，命中则异步触发抓取
不依赖第三方调度库，任务配置由 ScheduleStore 持久化
"""
import threading
from datetime import datetime

from app.schemas import CrawlTask
from app.utils.cron import cron_next
from app.utils.logger import get_logger
from app.utils.time import now_str

logger = get_logger("scheduler")


def _parse_dt(text):
    """把 'YYYY-MM-DD HH:MM:SS' 字符串解析为 datetime，空值返回 None"""
    if not text:
        return None
    try:
        return datetime.strptime(text, "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


class CrawlScheduler:
    """
    调度循环：tick -> 找到期任务 -> 异步执行 -> 更新下次时间
    """

    def __init__(self, service, store, tick_interval=10):
        self.service = service
        self.store = store
        self.tick_interval = tick_interval
        self._thread = None
        self._stop = threading.Event()
        self._running = set()
        self._lock = threading.Lock()

    def start(self):
        """启动后台调度线程（幂等）"""
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, name="crawl-scheduler", daemon=True)
        self._thread.start()
        logger.info("定时调度引擎已启动，tick 间隔 %d 秒", self.tick_interval)

    def stop(self):
        """停止后台调度线程"""
        self._stop.set()

    def is_running(self):
        return bool(self._thread and self._thread.is_alive())

    def _loop(self):
        while not self._stop.is_set():
            try:
                self._tick()
            except Exception:  # noqa: BLE001
                logger.exception("调度 tick 异常")
            self._stop.wait(self.tick_interval)

    def _tick(self):
        now = datetime.now()
        for job in self.store.list_all():
            if not job.get("enabled"):
                continue
            job_id = job.get("id")
            next_run = _parse_dt(job.get("next_run_at"))
            if next_run is None:
                self._refresh_next(job_id)
                continue
            if now >= next_run:
                self.trigger(job_id)

    def trigger(self, job_id):
        """立即触发某个任务（含手动触发），已在执行中的任务跳过"""
        job = self.store.get(job_id)
        if not job:
            return False
        with self._lock:
            if job_id in self._running:
                return False
            self._running.add(job_id)
        threading.Thread(target=self._run, args=(job_id,), daemon=True).start()
        return True

    def _run(self, job_id):
        job = self.store.get(job_id)
        if not job:
            with self._lock:
                self._running.discard(job_id)
            return
        name = job.get("name") or job_id
        try:
            task = CrawlTask(
                source_key=job.get("source_key"),
                keyword=job.get("keyword", ""),
                city=job.get("city"),
                page=int(job.get("page", 1)),
                limit=int(job.get("limit", 20)),
            )
            result = self.service.crawl(task)
            self.store.patch(
                job_id,
                last_status="success",
                last_run_at=now_str(),
                last_error=None,
                last_count=result.get("count", 0),
            )
            logger.info("定时任务「%s」执行成功，抓到 %d 条", name, result.get("count", 0))
        except Exception as exc:  # noqa: BLE001
            self.store.patch(
                job_id,
                last_status="failed",
                last_run_at=now_str(),
                last_error=str(exc),
                last_count=0,
            )
            logger.error("定时任务「%s」执行失败: %s", name, exc)
        finally:
            with self._lock:
                self._running.discard(job_id)
            self._refresh_next(job_id)

    def _refresh_next(self, job_id):
        """根据 cron 表达式重算并落库下次执行时间"""
        job = self.store.get(job_id)
        if not job:
            return
        try:
            nxt = cron_next(job.get("cron_expr", ""))
        except ValueError:
            nxt = None
        self.store.patch(
            job_id,
            next_run_at=nxt.strftime("%Y-%m-%d %H:%M:%S") if nxt else None,
        )
