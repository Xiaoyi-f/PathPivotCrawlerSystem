"""
Cookie 存储工具

提供「浏览器扩展导出 Cookie -> Playwright storage_state 文件 -> requests CookieJar」的转换链
"""
import json
import os

from requests.cookies import RequestsCookieJar


# 浏览器扩展 sameSite 取值 -> Playwright storage_state 取值
_SAME_SITE_MAP = {
    "no_restriction": "None",
    "none": "None",
    "lax": "Lax",
    "strict": "Strict",
    "unspecified": "Lax",
}


# 标准化 cookie
def normalize_cookie(cookie):
    """单个 cookie 字典转 Playwright storage_state 格式，缺 name 返回 None"""
    name = cookie.get("name")
    if not name:
        return None
    same_site_raw = str(cookie.get("sameSite", "")).lower()
    same_site = _SAME_SITE_MAP.get(same_site_raw, "Lax")
    # 扩展导出的过期字段名是 expirationDate，Playwright 用 expires（秒级时间戳）
    expires = cookie.get("expirationDate", cookie.get("expires", -1))
    try:
        expires = int(float(expires))
    except (TypeError, ValueError):
        expires = -1
    if expires <= 0:
        expires = -1
    return {
        "name": name,
        "value": str(cookie.get("value", "")),
        "domain": str(cookie.get("domain", "")),
        "path": str(cookie.get("path", "/")) or "/",
        "expires": expires,
        "httpOnly": bool(cookie.get("httpOnly", False)),
        "secure": bool(cookie.get("secure", False)),
        "sameSite": same_site,
    }


# 批量标准化 cookie
def normalize_cookies(cookies):
    """批量归一化 cookie 数组，过滤缺 name 的条目"""
    result = []
    for cookie in cookies:
        normalized = normalize_cookie(cookie)
        if normalized:
            result.append(normalized)
    return result


def save_state(save_path, cookies):
    """把 cookie 数组写成 storage_state 文件，返回写入的 cookie 数量"""
    normalized = normalize_cookies(cookies)
    state = {"cookies": normalized, "origins": []}
    parent = os.path.dirname(os.path.abspath(save_path))
    os.makedirs(parent, exist_ok=True)
    with open(save_path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, ensure_ascii=False, indent=2)
    return len(normalized)


def load_state(state_path):
    """读取 storage_state 文件返回 cookie 列表，文件不存在或损坏返回空列表"""
    if not state_path or not os.path.exists(state_path):
        return []
    try:
        with open(state_path, "r", encoding="utf-8") as handle:
            state = json.load(handle)
        return state.get("cookies", [])
    except (OSError, ValueError):
        return []


def load_cookie_dict(state_path):
    """从 storage_state 文件提取 {name: value}，供 requests 简单场景使用"""
    cookies = load_state(state_path)
    return {cookie["name"]: cookie["value"] for cookie in cookies if cookie.get("name")}


def load_cookie_jar(state_path):
    """从 storage_state 文件构建 RequestsCookieJar，保留 domain/path 等完整信息"""
    jar = RequestsCookieJar()
    for cookie in load_state(state_path):
        name = cookie.get("name")
        if not name:
            continue
        expires = cookie.get("expires", -1)
        if expires is None or expires <= 0:
            expires = None
        jar.set(
            name,
            cookie.get("value", ""),
            domain=cookie.get("domain", ""),
            path=cookie.get("path", "/") or "/",
            secure=bool(cookie.get("secure", False)),
            expires=expires,
        )
    return jar
