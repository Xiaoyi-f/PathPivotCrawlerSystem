"""
登录会话管理器：两段式登录

流程
1 start_login 启动 worker 线程，弹出有头浏览器并返回 session_id
2 用户在浏览器窗口里手动登录
3 前端调 confirm_login 保存登录态并关闭窗口，或 cancel_login 取消
4 若用户手动关闭浏览器窗口，视为取消，不保存登录态

注意
playwright 同步 API 的对象绑定创建线程，不能跨线程操作，
故浏览器相关动作全部收敛到 worker 线程内执行，
confirm / cancel 只通过 threading.Event 发信号，不直接碰 playwright 对象
"""
import os
import random
import threading
import time
import uuid

from playwright.sync_api import sync_playwright

from app.utils.anti_detect import INIT_SCRIPT, USER_AGENTS
from app.utils.logger import get_logger

logger = get_logger("crawler.login")


class LoginSession:
    """一次登录会话，playwright 对象仅在 worker 线程内持有，其他线程只发信号"""

    def __init__(self, session_id, crawler, save_path, login_url, check_selector, timeout):
        self.session_id = session_id
        self.crawler = crawler
        self.save_path = save_path
        self.login_url = login_url
        self.check_selector = check_selector
        self.timeout = timeout
        self.confirm_event = threading.Event()
        self.cancel_event = threading.Event()
        self.status = "waiting"  # waiting / saved / cancelled / closed / timeout / error
        self.result_path = None
        self.message = ""


_sessions: dict[str, LoginSession] = {}
_lock = threading.Lock()


def start_login(crawler, save_path, login_url=None, check_selector=None, timeout=300) -> str:
    """启动一次登录会话，返回 session_id，浏览器窗口在后台线程打开"""
    _cleanup()
    session_id = uuid.uuid4().hex
    session = LoginSession(session_id, crawler, save_path, login_url, check_selector, timeout)
    with _lock:
        _sessions[session_id] = session
    worker = threading.Thread(target=_worker, args=(session,), daemon=True)
    worker.start()
    return session_id


def confirm_login(session_id) -> tuple[str | None, str | None]:
    """确认登录：保存 storage_state 并关闭浏览器，返回 (保存路径, 错误信息)"""
    session = _get(session_id)
    if session is None:
        return None, "登录会话不存在或已失效，请重新发起登录"
    session.confirm_event.set()
    _wait_until_done(session)
    result = session.result_path
    message = session.message
    _pop(session_id)
    if session.status == "saved" and result:
        return result, None
    return None, message or "登录未完成，未保存登录态"


def cancel_login(session_id) -> bool:
    """取消登录：关闭浏览器但不保存登录态"""
    session = _get(session_id)
    if session is None:
        return False
    session.cancel_event.set()
    _pop(session_id)
    return True


def _worker(session: LoginSession) -> None:
    """worker 线程：持有 playwright 对象，等待确认 / 取消 / 关闭 / 超时信号"""
    pw = sync_playwright().start()
    browser = None
    try:
        browser = pw.chromium.launch(
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent=random.choice(USER_AGENTS),
            locale="zh-CN",
        )
        page = context.new_page()
        page.add_init_script(INIT_SCRIPT)

        target = session.login_url or session.crawler.base_url
        logger.info("已打开浏览器窗口，请在窗口中完成登录：%s -> %s", session.crawler.source_name, target)
        try:
            page.goto(target, wait_until="domcontentloaded", timeout=30000)
        except Exception as exc:  # noqa: BLE001
            logger.warning("打开登录页失败: %s", exc)

        disconnected = threading.Event()
        browser.on("disconnected", lambda _b: disconnected.set())

        deadline = time.time() + session.timeout
        while time.time() < deadline:
            if session.cancel_event.is_set():
                session.status = "cancelled"
                session.message = "已取消登录"
                break
            if session.confirm_event.is_set():
                if _save_state(context, session.save_path):
                    session.status = "saved"
                    session.result_path = session.save_path
                    session.message = "登录态已保存"
                else:
                    session.status = "error"
                    session.message = "登录态保存失败"
                break
            if disconnected.is_set():
                session.status = "closed"
                session.message = "浏览器窗口已关闭，未保存登录态"
                break
            if session.check_selector:
                try:
                    if page.query_selector(session.check_selector):
                        if _save_state(context, session.save_path):
                            session.status = "saved"
                            session.result_path = session.save_path
                            session.message = "检测到登录成功，登录态已保存"
                            break
                except Exception:  # noqa: BLE001
                    pass
            time.sleep(1)
        else:
            session.status = "timeout"
            session.message = "登录超时，未保存登录态"
    except Exception as exc:  # noqa: BLE001
        session.status = "error"
        session.message = str(exc)
        logger.error("登录会话异常: %s", exc)
    finally:
        try:
            if browser is not None:
                browser.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            pw.stop()
        except Exception:  # noqa: BLE001
            pass


def _save_state(context, save_path) -> bool:
    """保存 storage_state 到文件，成功返回 True"""
    try:
        parent = os.path.dirname(os.path.abspath(save_path))
        os.makedirs(parent, exist_ok=True)
        context.storage_state(path=save_path)
        logger.info("登录态已保存到 %s", save_path)
        return True
    except Exception as exc:  # noqa: BLE001
        logger.error("保存登录态失败: %s", exc)
        return False


def _get(session_id) -> LoginSession | None:
    with _lock:
        return _sessions.get(session_id)


def _pop(session_id) -> None:
    with _lock:
        _sessions.pop(session_id, None)


def _cleanup() -> None:
    """清理已结束（status != waiting）的残留会话"""
    with _lock:
        for key in [k for k, s in _sessions.items() if s.status != "waiting"]:
            _sessions.pop(key, None)


def _wait_until_done(session: LoginSession, wait: float = 10.0) -> None:
    """等待 worker 处理完确认信号（最多 wait 秒）"""
    deadline = time.time() + wait
    while session.status == "waiting" and time.time() < deadline:
        time.sleep(0.1)
