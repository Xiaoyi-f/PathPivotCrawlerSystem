"""服务编排层：把 爬虫 -> 存储 -> 清洗 串起来"""
import glob
import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.clean.pipeline import CleaningPipeline
from app.config import CRAWL_MAX_LIMIT, CRAWL_MAX_PAGE, CRAWL_MAX_WORKERS
from app.crawler.registry import get_crawler
from app.schemas import CrawlTask
from app.storage.local import LocalStorage
from app.storage.mongo import MongoStorage
from app.storage.mysql import MySQLStorage
from app.utils.logger import get_logger

logger = get_logger("services")


class CrawlService:
    def __init__(self):
        self.local = LocalStorage()
        self.mongo = MongoStorage()
        self.mysql = MySQLStorage()
        self.pipeline = CleaningPipeline(self.local)

    def crawl(self, task: CrawlTask) -> dict:
        """执行一次爬取：抓取 -> 落原始数据(Mongo/本地) -> 返回统计"""
        crawler = get_crawler(task.source_key)
        if crawler is None:
            raise ValueError(f"未知数据源: {task.source_key}")

        # 采集规模兜底钳制：即使绕过 schema 校验，也在服务层强制限制页数与条数
        page = min(max(task.page, 1), CRAWL_MAX_PAGE)
        limit = min(max(task.limit, 1), CRAWL_MAX_LIMIT)

        logger.info("开始抓取 %s，关键词=%s，第 %d 页", task.source_key, task.keyword, page)
        items = crawler.crawl(
            keyword=task.keyword,
            city=task.city,
            page=page,
            limit=limit,
        )

        # 落本地原始 JSON（始终保留一份）
        raw_path = self.local.save_raw(task.source_key, items)
        # 可选落 MongoDB（未配置则跳过）
        mongo_count = self.mongo.insert_many(items)

        # 采集结果状态：有数据 ok，有明确失败原因 failed，其余 empty（无匹配）
        error = getattr(crawler, "last_error", None)
        if items:
            status = "ok"
        elif error:
            status = "failed"
        else:
            status = "empty"
            error = {"code": "no_result", "reason": "关键词无匹配结果，可尝试更换关键词", "recoverable": False}

        return {
            "source": task.source_key,
            "keyword": task.keyword,
            "count": len(items),
            "status": status,
            "error": error,
            "raw_file": raw_path,
            "mongo_inserted": mongo_count,
            "items": items,
        }

    def crawl_boss_cdp(self, keyword: str, city: str | None = None, limit: int = 20) -> dict:
        """BOSS 一键抓取（CDP 真浏览器通道）：绕过 requests 直连的 code=37 风控，复用真实浏览器登录态"""
        from app.crawler.cdp_boss import BossCdpCrawler

        crawler = BossCdpCrawler()
        logger.info("开始 BOSS CDP 抓取，关键词=%s", keyword)
        items = crawler.crawl(keyword=keyword, city=city, page=1, limit=limit)

        # 落本地原始 JSON + 可选落 MongoDB（与常规 crawl 一致）
        raw_path = self.local.save_raw("boss", items)
        mongo_count = self.mongo.insert_many(items)

        error = getattr(crawler, "last_error", None)
        if items:
            status = "ok"
        elif error:
            status = "failed"
        else:
            status = "empty"
            error = {"code": "no_result", "reason": "关键词无匹配结果，可尝试更换关键词", "recoverable": False}

        return {
            "source": "boss",
            "keyword": keyword,
            "count": len(items),
            "status": status,
            "error": error,
            "raw_file": raw_path,
            "mongo_inserted": mongo_count,
            "items": items,
        }

    def crawl_multi(self, tasks: list[CrawlTask], max_workers: int | None = None) -> list[dict]:
        """
        并发执行多个爬取任务（多数据源 / 多关键词 / 多页）。

        Playwright 型爬虫较吃内存（每实例约 200MB），建议 max_workers 控制在 3~5；
        requests 型可适当调大。单个任务失败不影响其余任务，结果按完成顺序返回。
        """
        max_workers = max_workers or CRAWL_MAX_WORKERS
        results: list[dict] = []
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {pool.submit(self.crawl, task): task for task in tasks}
            for fut in as_completed(future_map):
                task = future_map[fut]
                try:
                    results.append(fut.result())
                except Exception as exc:  # noqa: BLE001
                    logger.error("任务 %s 失败: %s", task.source_key, exc)
                    results.append(
                        {
                            "source": task.source_key,
                            "keyword": task.keyword,
                            "count": 0,
                            "status": "failed",
                            "error": {"code": "exception", "reason": str(exc), "recoverable": False},
                        }
                    )
        return results

    def crawl_source_multi_page(
        self,
        source_key: str,
        keyword: str,
        city: str | None = None,
        pages: int = 1,
        limit: int = 20,
        max_workers: int = 3,
    ) -> list[dict]:
        """
        单个数据源多页并发抓取（同一平台翻页并行）。
        合并所有页结果后统一落盘，返回统计。
        """
        # 采集规模钳制：页数与条数不得超过全局上限
        pages = min(max(pages, 1), CRAWL_MAX_PAGE)
        limit = min(max(limit, 1), CRAWL_MAX_LIMIT)
        tasks = [
            CrawlTask(source_key=source_key, keyword=keyword, city=city, page=p, limit=limit)
            for p in range(1, pages + 1)
        ]
        return self.crawl_multi(tasks, max_workers=max_workers)

    def clean(self, source_key: str | None = None, filename: str = "cleaned") -> dict:
        """
        对已抓取的原始数据执行清洗并导出，清洗后落 MySQL（未配置则跳过）

        数据源优先级：MongoDB（权威）-> 本地 raw JSON（MongoDB 不可用时兜底），
        保证导出的 CSV/JSON 与前端「MongoDB 数据」同源一致
        """
        items = self._load_authoritative(source_key)
        source_kind = "mongodb" if self.mongo.available and items else "local_raw"
        result = self.pipeline.run_and_export(items, filename=filename)
        # 清洗后落 MySQL captured_jd 表（额外取一次清洗结果，数据量小开销可忽略）
        df = self.pipeline.clean(items)
        mysql_stat = self.mysql.insert_many(df.to_dict(orient="records"))
        result["mysql"] = mysql_stat
        # 兼容旧字段：mysql_inserted 保留为本次新插入条数
        result["mysql_inserted"] = mysql_stat["inserted"]
        result["data_source"] = source_kind
        result["raw_total"] = len(items)
        return result

    def _load_authoritative(self, source_key: str | None = None) -> list[dict]:
        """清洗权威数据源：优先 MongoDB，不可用或为空时降级本地 raw"""
        if self.mongo.available:
            items = self.mongo.find_all(source_key)
            if items:
                return items
        return self._load_raw(source_key)

    def _load_raw(self, source_key: str | None = None) -> list[dict]:
        """从本地 raw 目录读取原始 JD，可按数据源过滤"""
        pattern = os.path.join(self.local.raw_dir, "*.json")
        files = sorted(glob.glob(pattern), reverse=True)
        result: list[dict] = []
        for f in files:
            name = os.path.basename(f)
            if source_key and not name.startswith(f"{source_key}_"):
                continue
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                if isinstance(data, list):
                    result.extend(data)
            except (json.JSONDecodeError, OSError):
                continue
        return result
