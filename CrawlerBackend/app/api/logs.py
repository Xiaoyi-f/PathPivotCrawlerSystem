"""
日志实时推送：WebSocket 端点，tail 后端日志文件并实时推送给前端

连接：
  ws://host/api/logs/ws
"""
import asyncio
import os

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.config import LOG_DIR
from app.utils.logger import get_logger

logger = get_logger("api.logs")

router = APIRouter(prefix="/api", tags=["日志"])

# 日志文件路径，与 app/utils/logger.py 的文件输出保持一致
LOG_FILE = os.path.join(LOG_DIR, "crawler.log")

# 首次连接回推的历史日志行数，用于给前端建立上下文
_HISTORY_LINES = 200

# tail 轮询间隔（秒）
_POLL_INTERVAL = 0.5


def _read_tail(path: str, lines: int) -> list[str]:
    """读取日志文件末尾若干行，文件不存在或读取失败返回空列表"""
    if not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            content = handle.readlines()
    except OSError:
        return []
    return content[-lines:]


@router.websocket("/logs/ws")
async def logs_ws(websocket: WebSocket):
    """WebSocket 日志流：先回推最近历史 N 行，再实时 tail 增量"""
    await websocket.accept()
    # 回推最近历史日志，建立上下文
    for line in _read_tail(LOG_FILE, _HISTORY_LINES):
        await websocket.send_text(line.rstrip("\n"))
    # 记录当前文件末尾偏移，之后只推送增量
    offset = os.path.getsize(LOG_FILE) if os.path.isfile(LOG_FILE) else 0
    try:
        while True:
            await asyncio.sleep(_POLL_INTERVAL)
            if not os.path.isfile(LOG_FILE):
                continue
            size = os.path.getsize(LOG_FILE)
            if size < offset:
                # 文件被清空或重建，从头开始
                offset = 0
            if size > offset:
                with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as handle:
                    handle.seek(offset)
                    new_content = handle.read()
                offset = size
                for line in new_content.splitlines():
                    await websocket.send_text(line)
    except WebSocketDisconnect:
        logger.info("日志 WebSocket 客户端断开")
    except Exception as exc:
        logger.warning("日志 WebSocket 推送异常: %s", exc)
