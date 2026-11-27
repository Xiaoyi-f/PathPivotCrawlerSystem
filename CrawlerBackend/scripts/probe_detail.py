"""
真实探测智联 / 前程无忧的详情页，校准详情正文选择器
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright

from app.utils.anti_detect import INIT_SCRIPT, USER_AGENTS


def zhilian_detail(pw, browser):
    """从智联列表页拿第一条详情 URL，访问详情页"""
    context = browser.new_context(user_agent=USER_AGENTS[0], locale="zh-CN")
    page = context.new_page()
    page.add_init_script(INIT_SCRIPT)
    page.goto("https://sou.zhaopin.com/?kw=Java&city=%E5%8C%97%E4%BA%AC&p=1", wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(3000)
    urls = page.evaluate(
        """() => {
            const s = (window.__INITIAL_STATE__ || {});
            const list = s.positionList || [];
            return list.map(function (it) { return it.positionURL || it.positionUrl || null; });
        }"""
    )
    urls = [u for u in urls if u]
    print(f"[zhilian] 详情 URL 数量: {len(urls)}, 第一条: {urls[0] if urls else '无'}")
    if not urls:
        context.close()
        return
    page.goto(urls[0], wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(3000)
    print(f"[zhilian] 详情 title: {page.title()}")
    el = page.query_selector(".describtion-card__detail-content")
    if el:
        text = el.inner_text().strip()
        print(f"[zhilian] 详情正文命中 (.describtion-card__detail-content)，长度 {len(text)}:")
        print("   ", text[:600].replace("\n", " "))
    else:
        body = page.inner_text("body")
        print("[zhilian] 详情正文选择器未命中，body 片段:")
        print("   ", body.strip().replace("\n", " ")[:600])
    context.close()


def job51_detail(pw, browser):
    """从前程无忧列表页拿第一条 jobId，访问详情页"""
    context = browser.new_context(user_agent=USER_AGENTS[0], locale="zh-CN")
    page = context.new_page()
    page.add_init_script(INIT_SCRIPT)
    page.goto("https://we.51job.com/pc/search?keyword=Java&pageNum=1", wait_until="domcontentloaded", timeout=25000)
    try:
        page.wait_for_selector(".joblist-item", timeout=10000)
    except Exception as exc:
        print(f"[job51] 等待列表超时: {exc}")
    page.wait_for_timeout(2000)
    first = page.query_selector(".joblist-item")
    job_id = None
    if first:
        job_el = first.query_selector(".joblist-item-job")
        raw = job_el.get_attribute("sensorsdata") if job_el else ""
        import json
        try:
            job_id = json.loads(raw).get("jobId")
        except Exception:
            job_id = None
    print(f"[job51] 第一条 jobId: {job_id}")
    if not job_id:
        context.close()
        return
    detail_url = f"https://jobs.51job.com/all/{job_id}.html"
    page.goto(detail_url, wait_until="domcontentloaded", timeout=25000)
    page.wait_for_timeout(3000)
    print(f"[job51] 详情 title: {page.title()}")
    for sel in (".job-detail", ".bmsg", ".job_msg", "[class*=job-description]", ".job-description"):
        el = page.query_selector(sel)
        if el:
            text = el.inner_text().strip()
            if len(text) > 30:
                print(f"[job51] 详情正文命中 ({sel})，长度 {len(text)}:")
                print("   ", text[:600].replace("\n", " "))
                break
    else:
        body = page.inner_text("body")
        print("[job51] 详情正文选择器未命中，body 片段:")
        print("   ", body.strip().replace("\n", " ")[:600])
    context.close()


if __name__ == "__main__":
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
    try:
        zhilian_detail(pw, browser)
    except Exception as exc:
        print(f"[zhilian] 详情探测异常: {exc}")
    try:
        job51_detail(pw, browser)
    except Exception as exc:
        print(f"[job51] 详情探测异常: {exc}")
    browser.close()
    pw.stop()
