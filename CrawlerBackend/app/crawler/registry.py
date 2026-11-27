"""爬虫注册表：数据源 key -> 爬虫类，供 API 层按 key 动态调用"""
from app.crawler.base import BaseCrawler
from app.crawler.browser import BrowserCrawler
from app.crawler.sources.boss import BossCrawler
from app.crawler.sources.guopin import GuopinCrawler
from app.crawler.sources.job51 import Job51Crawler
from app.crawler.sources.liepin import LiepinCrawler
from app.crawler.sources.nowcoder import NowcoderCrawler
from app.crawler.sources.public_job import PublicJobCrawler
from app.crawler.sources.zhilian import ZhilianCrawler
from app.utils.logger import get_logger

logger = get_logger("crawler.registry")

# key -> 爬虫类
_REGISTRY: dict[str, type] = {
    "guopin": GuopinCrawler,
    "public_job": PublicJobCrawler,
    "boss": BossCrawler,
    "zhilian": ZhilianCrawler,
    "liepin": LiepinCrawler,
    "job51": Job51Crawler,
    "nowcoder": NowcoderCrawler,
}


def get_crawler(source_key: str) -> BaseCrawler | None:
    """按数据源标识实例化爬虫，未知 key 返回 None"""
    cls = _REGISTRY.get(source_key)
    if cls is None:
        logger.error("未注册的数据源: %s", source_key) # f字符串写法会自动拼接, 占位符写法则调用才拼接, 节省性能 
        return None
    return cls()


def list_sources() -> list[str]:
    """返回所有已注册数据源 key"""
    return list(_REGISTRY.keys())


def get_login_info(source_key: str) -> dict | None:
    """返回数据源登录能力配置，供前端决定是否展示登录入口 / 是否强制登录"""
    cls = _REGISTRY.get(source_key)
    if cls is None:
        return None
    return {
        "login_supported": issubclass(cls, BrowserCrawler),
        "login_required": bool(getattr(cls, "login_required", False)),
        "login_url": getattr(cls, "login_url", None),
        "cookie_import_supported": bool(getattr(cls, "cookie_import_supported", False)),
    }
