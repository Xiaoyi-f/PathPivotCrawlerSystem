"""全局配置：路径、请求头、内置数据源、MongoDB 连接"""
import os

from dotenv import load_dotenv

# 项目根目录（CrawlerBackend/）
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 加载 CrawlerBackend/.env（若存在），敏感凭据走环境变量，禁止硬编码提交
load_dotenv(os.path.join(BASE_DIR, ".env"))

# 数据目录
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")        # 爬虫原始数据（JSON）
CLEAN_DIR = os.path.join(DATA_DIR, "clean")    # 清洗后数据（CSV / JSON）
LOG_DIR = os.path.join(DATA_DIR, "logs")       # 运行日志
MESSAGE_FILE = os.path.join(DATA_DIR, "messages.json")  # 站内消息（本地 JSON 持久化）
SCHEDULE_FILE = os.path.join(DATA_DIR, "schedules.json")  # 定时抓取任务（本地 JSON 持久化）

for _d in (RAW_DIR, CLEAN_DIR, LOG_DIR):
    os.makedirs(_d, exist_ok=True) # 存在则不操作 

# ============================== 常量配置 ==============================

# 通用请求头（模拟真实浏览器，降低被拦截概率）
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

# 请求超时（秒）
REQUEST_TIMEOUT = 15

# ---------------------------------------------------------------------------
# 并发参数
# requests 型爬虫轻量（纯网络 IO），并发可调大；playwright 型每实例约 200MB 内存，宜保守
# ---------------------------------------------------------------------------
CRAWL_MAX_WORKERS = 4           # 多任务并发（多数据源 / 多关键词 / 多页）默认线程数
REQUESTS_DETAIL_MAX_WORKERS = 8  # requests 型详情页并发线程数
BROWSER_DETAIL_MAX_WORKERS = 3   # playwright 型详情页并发线程数（吃内存，不宜过大）

# ---------------------------------------------------------------------------
# 采集规模上限（保护账号安全、降低反爬风险）
# 单次采集最多翻页数 / 单页最多条数，超出部分在 schema 与服务层双重钳制
# ---------------------------------------------------------------------------
CRAWL_MAX_PAGE = 10             # 单次采集最大页数
CRAWL_MAX_LIMIT = 200           # 单页最大条数

# ---------------------------------------------------------------------------
# 内置数据源注册表
# 每个数据源定义：标识 key、中文名、爬取方式（requests / playwright）、站点类型、入口
# ---------------------------------------------------------------------------
DATA_SOURCES = [
    {
        "key": "guopin",
        "name": "国聘",
        "type": "requests",
        "site_type": "公共/国企央企",
        "base_url": "https://www.iguopin.com",
        "description": "国企、央企、事业单位公开招聘平台",
    },
    {
        "key": "public_job",
        "name": "求职在线",
        "type": "requests",
        "site_type": "公共/政府",
        "base_url": "http://job.mohrss.gov.cn",
        "description": "中国公共招聘网（人社部公共就业服务），仅 HTTP 协议",
    },
    {
        "key": "boss",
        "name": "BOSS直聘",
        "type": "requests",
        "site_type": "商业平台",
        "base_url": "https://www.zhipin.com",
        "description": "直聊式招聘，已改为 CDP 真浏览器一键抓取（采集页 BOSS 一键启动）",
        # 已单独走 CDP 真浏览器通道，不参与普通数据源下拉框与定时抓取
        "cdp_only": True,
    },
    {
        "key": "zhilian",
        "name": "智联招聘",
        "type": "playwright",
        "site_type": "商业平台",
        "base_url": "https://www.zhaopin.com",
        "description": "综合招聘平台，需登录",
    },
    {
        "key": "liepin",
        "name": "猎聘",
        "type": "requests",
        "site_type": "商业平台",
        "base_url": "https://www.liepin.com",
        "description": "中高端人才招聘，免登录接口抓取",
    },
    {
        "key": "job51",
        "name": "前程无忧",
        "type": "playwright",
        "site_type": "商业平台",
        "base_url": "https://www.51job.com",
        "description": "综合招聘平台，需登录",
    },
    {
        "key": "nowcoder",
        "name": "牛客网",
        "type": "requests",
        "site_type": "商业平台",
        "base_url": "https://www.nowcoder.com",
        "description": "校招/社招/实习招聘社区，免登录接口抓取",
    },
]

# ---------------------------------------------------------------------------
# MongoDB 连接（可选） 留空则默认使用本地 JSON 文件存储
# 格式：mongodb://[用户名:密码@]主机:端口/
# 通过环境变量覆盖，敏感凭据禁止硬编码
# ---------------------------------------------------------------------------
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
MONGO_DB = os.getenv("MONGO_DB", "pathpivot_raw")
MONGO_COLLECTION = os.getenv("MONGO_COLLECTION", "jd_raw")

# ---------------------------------------------------------------------------
# MySQL 连接（可选） 清洗后的结构化 JD 落库到 captured_jd 表
# 留空 MYSQL_PASSWORD 则视为未配置，清洗时跳过 MySQL 落库
# 敏感凭据（密码）一律通过环境变量 MYSQL_PASSWORD 注入，禁止硬编码提交
# ---------------------------------------------------------------------------
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DB = os.getenv("MYSQL_DB", "maindb")
MYSQL_TABLE = os.getenv("MYSQL_TABLE", "captured_jd")

# 标准 JD 字段（所有数据源抓取后统一 normalize 成这些字段）
STANDARD_JD_FIELDS = [
    "source",            # 数据源标识（guopin / boss / zhilian / ...）
    "source_name",       # 数据源中文名
    "source_url",        # 原始岗位链接
    "company_name",      # 公司名称
    "job_title",         # 岗位名称
    "salary",            # 薪资
    "city",              # 城市
    "experience",        # 经验要求
    "education",         # 学历要求
    "job_tags",          # 岗位标签（list）
    "job_desc",          # 职位描述 / 岗位职责
    "job_requirements",  # 任职要求
    "skills",            # 技能标签（list，清洗阶段提取）
    "published_at",      # 发布时间
    "crawled_at",        # 抓取时间
]
