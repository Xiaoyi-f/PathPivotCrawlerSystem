"""Pydantic 数据模型：标准 JD、数据源、爬取任务、接口请求/响应"""
from pydantic import BaseModel, Field

from app.config import CRAWL_MAX_LIMIT, CRAWL_MAX_PAGE


# ---------------------------------------------------------------------------
# 标准 JD（所有数据源抓取后统一 normalize 成这个结构）
# ---------------------------------------------------------------------------
class JD(BaseModel):
    source: str = Field(default="", description="数据源标识，如 guopin / boss / zhilian")
    source_name: str = Field(default="", description="数据源中文名，如 国聘 / BOSS直聘")
    source_url: str | None = Field(default=None, description="原始岗位链接")
    company_name: str | None = Field(default=None, description="公司名称")
    job_title: str = Field(default="", description="岗位名称")
    salary: str | None = Field(default=None, description="薪资范围文本")
    city: str | None = Field(default=None, description="工作城市")
    experience: str | None = Field(default=None, description="经验要求")
    education: str | None = Field(default=None, description="学历要求")
    job_tags: list[str] = Field(default_factory=list, description="岗位标签")
    job_desc: str | None = Field(default=None, description="职位描述 / 岗位职责")
    job_requirements: str | None = Field(default=None, description="任职要求")
    skills: list[str] = Field(default_factory=list, description="技能标签，清洗阶段提取")
    published_at: str | None = Field(default=None, description="发布时间")
    crawled_at: str = Field(default="", description="抓取时间")

    def to_dict(self) -> dict:
        return self.model_dump()


# ---------------------------------------------------------------------------
# 数据源
# ---------------------------------------------------------------------------
class DataSource(BaseModel):
    key: str = Field(description="数据源标识")
    name: str = Field(description="数据源名称")
    type: str = Field(default="requests", description="爬取方式：requests / playwright")
    site_type: str = Field(default="", description="站点类型：公共/商业平台")
    base_url: str | None = Field(default=None, description="根 URL")
    description: str = Field(default="", description="描述")
    status: str = Field(default="ACTIVE", description="ACTIVE / PAUSED / DISABLED")


# ---------------------------------------------------------------------------
# 爬取任务（对齐 crawler_task 表）
# ---------------------------------------------------------------------------
class CrawlTask(BaseModel):
    source_key: str = Field(description="数据源标识")
    keyword: str = Field(default="", description="搜索关键词，如 Python / Java")
    city: str | None = Field(default=None, description="搜索城市")
    page: int = Field(default=1, ge=1, le=CRAWL_MAX_PAGE, description="抓取页数（上限 10）")
    limit: int = Field(default=20, ge=1, le=CRAWL_MAX_LIMIT, description="每页条数（上限 200）")


# ---------------------------------------------------------------------------
# 通用响应结构（对齐 Java 端 BaseResponse 风格）
# ---------------------------------------------------------------------------
class ApiResponse(BaseModel):
    code: int = Field(default=0, description="0 成功，非 0 失败")
    message: str = Field(default="ok", description="提示信息")
    data: object = Field(default=None, description="业务数据")
