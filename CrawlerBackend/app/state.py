"""
全局单例：服务 / 调度存储 / 调度引擎

集中实例化，避免路由与调度器各自 new 一套导致连接或状态不一致
"""
from app.scheduler import CrawlScheduler
from app.services import CrawlService
from app.storage.schedule import ScheduleStore

service = CrawlService()
schedule_store = ScheduleStore()
scheduler = CrawlScheduler(service, schedule_store)
