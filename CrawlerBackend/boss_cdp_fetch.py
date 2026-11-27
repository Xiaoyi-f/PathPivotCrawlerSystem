"""
BOSS 详情 CDP 抓取脚本（一次性运维工具）

通过 Playwright connect_over_cdp 连接已登录 BOSS 的真实浏览器（Edge/Chrome 调试端口），
复用浏览器真实环境指纹，绕过 requests 直连触发的 code=37 风控，
从详情页 DOM 提取职位描述正文（BOSS 详情页为服务端渲染），HTML 转纯文本后 split_jd 拆分，更新 MySQL

用法
1. 手动启动带调试端口的浏览器并登录 BOSS（手动启动的进程才能持久存活）
2. 运行:
   .venv/Scripts/python.exe boss_cdp_fetch.py
"""
import sys
import time

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from app.config import MYSQL_DB, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_PORT, MYSQL_TABLE, MYSQL_USER
from app.utils.jd_parse import split_jd

CDP_URL = "http://127.0.0.1:9222"

JOB_IDS = [
    "47345819407d4ffa0nNy2NW5EltR",
    "615081ee9196bfb70nN439i6EFBQ",
    "7e1515ff73bb53b00n160ti1F1ZX",
]

# 职位描述正文可能出现的 DOM 选择器（BOSS 详情页），按优先级排列
DESC_SELECTORS = [
    ".job-sec-text",
    "div.job-sec-text",
    "div[class*='job-sec-text']",
    ".job-detail .job-sec-text",
    "div.job-detail-section",
    "div[class*='job-detail'] div[class*='text']",
]


def html_to_text(html):
    """HTML 富文本转纯文本，保留段落与换行结构"""
    if not html:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(["p", "div", "li"]):
        block.append("\n")
    text = soup.get_text("\n")
    lines = [ln.strip() for ln in text.split("\n")]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines)


def extract_desc_from_dom(page):
    """从详情页 DOM 提取职位描述正文，返回 (html 文本, 来源说明)"""
    # 策略 1：已知选择器
    for sel in DESC_SELECTORS:
        try:
            loc = page.locator(sel)
            if loc.count() > 0:
                html = loc.first.inner_html()
                if html and len(html.strip()) > 30:
                    return html, sel
        except Exception:
            continue

    # 策略 2：JS 遍历找含职责/要求关键词的最长文本块
    try:
        text = page.evaluate(
            """() => {
                const kw = ['岗位职责','任职要求','职位描述','工作职责','岗位要求','职责描述'];
                let best = '';
                const blocks = document.querySelectorAll('div, section, article');
                for (const b of blocks) {
                    const t = (b.innerText || '').trim();
                    if (t.length > best.length && kw.some(k => t.includes(k))) {
                        best = t;
                    }
                }
                return best;
            }"""
        )
        if text and len(text) > 30:
            return text, "js-keyword"
    except Exception:
        pass
    return None, None


def connect_mysql():
    """直连 MySQL 返回连接对象"""
    import pymysql

    return pymysql.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DB,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def main():
    if not MYSQL_PASSWORD:
        print("未配置 MySQL，无法落库")
        sys.exit(1)

    conn = connect_mysql()

    with sync_playwright() as pw:
        browser = pw.chromium.connect_over_cdp(CDP_URL)
        contexts = browser.contexts
        if not contexts:
            print("未找到浏览器上下文")
            sys.exit(1)
        context = contexts[0]

        for job_id in JOB_IDS:
            url = "https://www.zhipin.com/job_detail/%s.html" % job_id
            page = context.new_page()
            detail_json_desc = {}

            def on_response(resp):
                try:
                    if "detail.json" in resp.url:
                        payload = resp.json()
                        if payload.get("code") == 0:
                            job_info = (payload.get("zpData") or {}).get("jobInfo") or {}
                            detail_json_desc["desc"] = job_info.get("jobDesc") or ""
                except Exception:
                    pass

            page.on("response", on_response)
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(4000)
            except Exception as exc:
                print("打开详情页失败 %s: %s" % (job_id, exc))
            page.remove_listener("response", on_response)

            # 优先从 DOM 提取，detail.json 响应兜底
            dom_html, source = extract_desc_from_dom(page)
            page.close()

            raw = dom_html or detail_json_desc.get("desc", "")
            if not raw:
                print("未提取到正文: %s" % job_id)
                continue

            desc_text = html_to_text(raw)
            job_desc, job_requirements = split_jd(desc_text)

            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE %s SET job_desc=%%s, job_requirements=%%s WHERE source='boss' AND source_url LIKE %%s"
                    % MYSQL_TABLE,
                    (job_desc, job_requirements, "%" + job_id + "%"),
                )
                affected = cur.rowcount
            conn.commit()

            print("已更新 %s: 命中 %d 行 | 来源=%s | desc=%d字 req=%d字" % (
                job_id, affected, source, len(job_desc or ""), len(job_requirements or ""),
            ))
            time.sleep(2)

    conn.close()
    print("完成")


if __name__ == "__main__":
    main()
