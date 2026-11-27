"""
FastAPI 接口：数据源 / 爬取任务 / 清洗 / 查询

统一响应结构 ApiResponse{code, message, data}
注意：爬取 / 登录等阻塞操作使用同步 def，让 FastAPI 自动放入线程池，
避免 Playwright 阻塞事件循环。
"""
import os
import re

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.config import CLEAN_DIR, CRAWL_MAX_LIMIT, CRAWL_MAX_PAGE, DATA_DIR, DATA_SOURCES
from app.crawler import login_manager
from app.crawler.browser import BrowserCrawler
from app.crawler.registry import get_crawler, get_login_info, list_sources
from app.schemas import ApiResponse, CrawlTask
from app.state import scheduler, schedule_store, service
from app.storage.message import MessageStore
from app.utils import cookie_store
from app.utils.cron import cron_next
from app.utils.logger import get_logger

logger = get_logger("api.routes")

router = APIRouter(prefix="/api", tags=["爬虫后台"])
message_store = MessageStore()


def _state_path(source_key: str) -> str:
    """数据源登录态文件路径"""
    return os.path.join(DATA_DIR, "browser_state", source_key + ".json")


def _has_login_state(source_key: str) -> bool:
    """数据源是否已保存登录态"""
    return os.path.exists(_state_path(source_key))


def _safe_filename(name: str) -> str:
    """清洗导出文件名：去除路径分隔符与危险字符，保留中文等可读字符，防路径穿越"""
    name = (name or "").strip()
    name = name.replace("\\", "").replace("/", "")
    name = name.replace("..", "")
    name = re.sub(r"[\\/:*?\"<>|\x00-\x1f]", "", name)
    return name or "cleaned"


def _source_name(source_key: str) -> str:
    """数据源 key 转中文名，未知则原样返回"""
    for src in DATA_SOURCES:
        if src["key"] == source_key:
            return src["name"]
    return source_key


def _is_cdp_only(source_key: str) -> bool:
    """数据源是否已单独走 CDP 真浏览器通道（如 BOSS），不参与普通采集与定时抓取"""
    for src in DATA_SOURCES:
        if src["key"] == source_key:
            return bool(src.get("cdp_only"))
    return False


def _fmt_dt(dt) -> str | None:
    """datetime 转 'YYYY-MM-DD HH:MM:SS' 字符串"""
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else None


class BatchRequest(BaseModel):
    tasks: list[CrawlTask] = Field(description="并发爬取的任务列表")
    max_workers: int = Field(default=4, ge=1, le=16, description="并发线程数")


class LoginRequest(BaseModel):
    source_key: str = Field(description="数据源标识")
    login_url: str | None = Field(default=None, description="登录页地址，默认用数据源 base_url")
    check_selector: str | None = Field(default=None, description="登录成功后才会出现的元素选择器")
    timeout: int = Field(default=300, ge=10, le=1800, description="等待登录超时秒数")


class LoginConfirmRequest(BaseModel):
    session_id: str = Field(description="登录会话标识")


class CookieImportRequest(BaseModel):
    source_key: str = Field(description="数据源标识")
    cookies: list[dict] = Field(description="浏览器扩展导出的 Cookie 数组（JSON）")


class BossCdpRequest(BaseModel):
    keyword: str = Field(description="搜索关键词")
    city: str | None = Field(default=None, description="搜索城市")
    limit: int = Field(default=20, ge=1, le=200, description="条数上限（CDP 通道内部为保账号安全钳制到 20 条）")


class MessageReadRequest(BaseModel):
    msg_id: str = Field(description="消息标识")


class ScheduleRequest(BaseModel):
    id: str | None = Field(default=None, description="任务 id，传则更新，留空新建")
    name: str = Field(description="调度名称")
    source_key: str = Field(description="数据源标识")
    keyword: str = Field(default="", description="搜索关键词")
    city: str | None = Field(default=None, description="搜索城市")
    page: int = Field(default=1, ge=1, le=CRAWL_MAX_PAGE, description="页数")
    limit: int = Field(default=20, ge=1, le=CRAWL_MAX_LIMIT, description="每页条数")
    cron_expr: str = Field(description="cron 表达式，5 位或 6 位")
    enabled: bool = Field(default=True, description="是否启用")


class ScheduleToggleRequest(BaseModel):
    enabled: bool = Field(description="是否启用")


@router.get("/sources", response_model=ApiResponse)
async def sources():
    """列出所有内置数据源（含登录能力与登录态状态）"""
    data = []
    for src in DATA_SOURCES:
        item = dict(src)
        info = get_login_info(src["key"]) or {}
        item["login_supported"] = info.get("login_supported", False)
        item["login_required"] = info.get("login_required", False)
        item["login_url"] = info.get("login_url")
        item["cookie_import_supported"] = info.get("cookie_import_supported", False)
        item["has_login_state"] = _has_login_state(src["key"])
        data.append(item)
    return ApiResponse(code=0, message="ok", data=data)


@router.get("/sources/registered", response_model=ApiResponse)
async def registered_sources():
    """列出已注册可用的数据源 key"""
    return ApiResponse(code=0, message="ok", data=list_sources())


@router.post("/crawl", response_model=ApiResponse)
def crawl(task: CrawlTask):
    """触发一次爬取任务（同步阻塞，FastAPI 自动放入线程池）"""
    try:
        result = service.crawl(task)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        logger.error("爬取失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"爬取失败: {exc}")
    return ApiResponse(code=0, message="ok", data=result)


@router.post("/crawl/boss-cdp", response_model=ApiResponse)
def crawl_boss_cdp(req: BossCdpRequest):
    """BOSS 一键抓取（CDP 真浏览器通道）：复用真实浏览器登录态，绕过 requests 直连的 code=37 风控"""
    try:
        result = service.crawl_boss_cdp(req.keyword, req.city, req.limit)
    except Exception as exc:  # noqa: BLE001
        logger.error("BOSS CDP 抓取失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"BOSS CDP 抓取失败: {exc}")
    return ApiResponse(code=0, message="ok", data=result)


@router.post("/crawl/batch", response_model=ApiResponse)
def crawl_batch(req: BatchRequest):
    """批量并发爬取多个任务（多数据源 / 多关键词 / 多页）"""
    try:
        results = service.crawl_multi(req.tasks, max_workers=req.max_workers)
    except Exception as exc:  # noqa: BLE001
        logger.error("批量爬取失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"批量爬取失败: {exc}")
    return ApiResponse(code=0, message="ok", data=results)


@router.post("/login", response_model=ApiResponse)
def login(req: LoginRequest):
    """发起登录：后端弹浏览器窗口等待用户手动登录，返回 session_id 供前端确认/取消"""
    crawler = get_crawler(req.source_key)
    if crawler is None:
        raise HTTPException(status_code=400, detail=f"未知数据源: {req.source_key}")
    if not isinstance(crawler, BrowserCrawler):
        raise HTTPException(status_code=400, detail="该数据源为 requests 型，无需登录态")

    save_path = _state_path(req.source_key)
    session_id = login_manager.start_login(
        crawler=crawler,
        save_path=save_path,
        login_url=req.login_url,
        check_selector=req.check_selector,
        timeout=req.timeout,
    )
    return ApiResponse(
        code=0,
        message="登录窗口已启动，请在浏览器中完成登录",
        data={"session_id": session_id, "source_key": req.source_key},
    )


@router.post("/login/confirm", response_model=ApiResponse)
def login_confirm(req: LoginConfirmRequest):
    """确认登录完成，保存登录态并关闭浏览器窗口"""
    path, error = login_manager.confirm_login(req.session_id)
    if error:
        return ApiResponse(code=1, message=error, data=None)
    return ApiResponse(code=0, message="登录态已保存", data={"storage_state": path})


@router.post("/login/cancel", response_model=ApiResponse)
def login_cancel(req: LoginConfirmRequest):
    """取消登录，关闭浏览器窗口"""
    login_manager.cancel_login(req.session_id)
    return ApiResponse(code=0, message="已取消登录", data=None)


@router.post("/login/import-cookie", response_model=ApiResponse)
def import_cookie(req: CookieImportRequest):
    """导入浏览器扩展导出的 Cookie 并保存为登录态（绕开需弹窗登录的反爬平台）"""
    if not req.cookies:
        return ApiResponse(code=1, message="Cookie 列表为空", data=None)
    save_path = _state_path(req.source_key)
    count = cookie_store.save_state(save_path, req.cookies)
    if count == 0:
        return ApiResponse(code=1, message="未解析到有效 Cookie（缺少 name 字段）", data=None)
    return ApiResponse(code=0, message=f"已导入 {count} 个 Cookie", data={"count": count, "storage_state": save_path})


@router.get("/login/status", response_model=ApiResponse)
async def login_status():
    """查询各数据源的登录态保存情况（key -> 是否已登录）"""
    data = {key: _has_login_state(key) for key in list_sources()}
    return ApiResponse(code=0, message="ok", data=data)


@router.post("/clean", response_model=ApiResponse)
async def clean(
    source_key: str | None = Query(default=None, description="按数据源过滤，留空清洗全部"),
    filename: str = Query(default="cleaned", description="导出文件名"),
):
    """执行清洗并导出 CSV/JSON"""
    try:
        filename = _safe_filename(filename)
        result = service.clean(source_key=source_key, filename=filename)
    except Exception as exc:  # noqa: BLE001
        logger.error("清洗失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"清洗失败: {exc}")
    result["filename"] = filename
    return ApiResponse(code=0, message="ok", data=result)


@router.get("/clean/download")
async def clean_download(
    filename: str = Query(default="cleaned", description="导出文件名（不含扩展名）"),
    format: str = Query(default="csv", description="导出格式 csv/json"),
):
    """下载清洗导出的 CSV/JSON 文件（浏览器触发下载）"""
    if format not in ("csv", "json"):
        raise HTTPException(status_code=400, detail="格式仅支持 csv / json")
    safe = _safe_filename(filename)
    path = os.path.join(CLEAN_DIR, f"{safe}.{format}")
    if not os.path.isfile(path):
        raise HTTPException(status_code=404, detail=f"文件不存在: {safe}.{format}")
    media_type = "text/csv" if format == "csv" else "application/json"
    return FileResponse(path, media_type=media_type, filename=f"{safe}.{format}")


@router.get("/health", response_model=ApiResponse)
async def health():
    """健康检查"""
    return ApiResponse(code=0, message="ok", data={"status": "up"})


@router.get("/mysql/tables", response_model=ApiResponse)
async def mysql_tables():
    """列出 MySQL 中的表（含字段信息与行数），供前端查看清洗后结构化数据"""
    try:
        data = service.mysql.list_tables()
    except Exception as exc:  # noqa: BLE001
        logger.error("查询 MySQL 表失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"查询 MySQL 失败: {exc}")
    return ApiResponse(code=0, message="ok", data=data)


@router.get("/mysql/rows", response_model=ApiResponse)
async def mysql_rows(
    table: str = Query(default="captured_jd", description="表名"),
    keyword: str | None = Query(default=None, description="关键字搜索"),
    source: str | None = Query(default=None, description="按数据源筛选"),
    pageNum: int = Query(default=1, ge=1, description="页码"),
    pageSize: int = Query(default=10, ge=1, le=100, description="每页条数"),
):
    """分页查询表数据，支持关键字搜索与数据源筛选"""
    try:
        data = service.mysql.query_rows(table, keyword=keyword, source=source, page_num=pageNum, page_size=pageSize)
    except Exception as exc:  # noqa: BLE001
        logger.error("查询 MySQL 数据失败: %s", exc)
        raise HTTPException(status_code=500, detail=f"查询 MySQL 数据失败: {exc}")
    return ApiResponse(code=0, message="ok", data=data)


@router.get("/messages", response_model=ApiResponse)
def messages():
    """
    列出全部站内消息（含未读数）
    """
    items = message_store.list_all()
    unread = message_store.unread_count()
    return ApiResponse(code=0, message="ok", data={"list": items, "unread": unread})


@router.post("/messages/read", response_model=ApiResponse)
def message_read(req: MessageReadRequest):
    """
    标记单条消息为已读
    """
    changed = message_store.mark_read(req.msg_id)
    return ApiResponse(code=0, message="ok", data={"changed": changed, "unread": message_store.unread_count()})


@router.post("/messages/read-all", response_model=ApiResponse)
def message_read_all():
    """
    一键标记全部消息为已读
    """
    changed = message_store.mark_all_read()
    return ApiResponse(code=0, message="ok", data={"changed": changed, "unread": message_store.unread_count()})


@router.get("/schedules", response_model=ApiResponse)
def schedules(
    name: str | None = Query(default=None, description="按名称模糊筛选"),
    source_key: str | None = Query(default=None, description="按数据源筛选"),
    enabled: bool | None = Query(default=None, description="按启用状态筛选"),
    pageNum: int = Query(default=1, ge=1, description="页码"),
    pageSize: int = Query(default=10, ge=1, le=100, description="每页条数"),
):
    """分页列出定时抓取任务"""
    jobs = []
    for j in schedule_store.list_all():
        if name and name not in j.get("name", ""):
            continue
        if source_key and j.get("source_key") != source_key:
            continue
        if enabled is not None and bool(j.get("enabled")) != enabled:
            continue
        jobs.append(j)
    total = len(jobs)
    start = (pageNum - 1) * pageSize
    page = jobs[start:start + pageSize]
    for j in page:
        j["source_name"] = _source_name(j.get("source_key"))
    return ApiResponse(code=0, message="ok", data={"list": page, "total": total})


@router.post("/schedules", response_model=ApiResponse)
def schedule_save(req: ScheduleRequest):
    """新建或更新定时抓取任务"""
    if req.source_key not in list_sources():
        raise HTTPException(status_code=400, detail=f"未知数据源: {req.source_key}")
    if _is_cdp_only(req.source_key):
        raise HTTPException(status_code=400, detail="该数据源走 CDP 真浏览器一键抓取（需手动开调试浏览器），不支持定时任务")
    try:
        next_dt = cron_next(req.cron_expr) if req.enabled else None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"cron 表达式非法: {exc}")

    existing = schedule_store.get(req.id) if req.id else None
    job = {
        "id": req.id,
        "name": req.name,
        "source_key": req.source_key,
        "keyword": req.keyword,
        "city": req.city,
        "page": req.page,
        "limit": req.limit,
        "cron_expr": req.cron_expr,
        "enabled": req.enabled,
        "next_run_at": _fmt_dt(next_dt),
    }
    if existing:
        job["last_status"] = existing.get("last_status", "pending")
        job["last_run_at"] = existing.get("last_run_at")
        job["last_error"] = existing.get("last_error")
        job["last_count"] = existing.get("last_count", 0)
    else:
        job["last_status"] = "pending"
        job["last_run_at"] = None
        job["last_error"] = None
        job["last_count"] = 0
    saved = schedule_store.upsert(job)
    return ApiResponse(code=0, message="ok", data={"item": saved})


@router.delete("/schedules/{schedule_id}", response_model=ApiResponse)
def schedule_delete(schedule_id: str):
    """删除定时抓取任务"""
    if not schedule_store.delete(schedule_id):
        raise HTTPException(status_code=404, detail="定时任务不存在")
    return ApiResponse(code=0, message="ok", data={"deleted": True})


@router.post("/schedules/{schedule_id}/toggle", response_model=ApiResponse)
def schedule_toggle(schedule_id: str, req: ScheduleToggleRequest):
    """启用或停用定时抓取任务"""
    job = schedule_store.get(schedule_id)
    if not job:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    fields = {"enabled": req.enabled}
    if req.enabled:
        try:
            next_dt = cron_next(job.get("cron_expr", ""))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"cron 表达式非法: {exc}")
        fields["next_run_at"] = _fmt_dt(next_dt)
    else:
        fields["next_run_at"] = None
    updated = schedule_store.patch(schedule_id, **fields)
    return ApiResponse(code=0, message="ok", data={"item": updated})


@router.post("/schedules/{schedule_id}/trigger", response_model=ApiResponse)
def schedule_trigger(schedule_id: str):
    """立即执行一次定时抓取任务"""
    job = schedule_store.get(schedule_id)
    if not job:
        raise HTTPException(status_code=404, detail="定时任务不存在")
    fired = scheduler.trigger(schedule_id)
    if not fired:
        return ApiResponse(code=0, message="任务正在执行中，请稍后再试", data={"triggered": False})
    return ApiResponse(code=0, message="ok", data={"triggered": True})
