"""
真实探测 5 个 playwright 型平台的搜索页

目的：拿真实 DOM 校准选择器，判断哪些能无登录抓、哪些必须登录
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from playwright.sync_api import sync_playwright

from app.crawler.registry import _REGISTRY
from app.utils.anti_detect import INIT_SCRIPT, USER_AGENTS

KEYWORD = "Java"
CITY = "北京"


def probe(source_key):
    cls = _REGISTRY[source_key]
    c = cls()
    url = c.build_url(KEYWORD, CITY, 1)
    print("=" * 70)
    print(f"[{source_key}] {c.source_name} -> {url}")

    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
    context = browser.new_context(user_agent=USER_AGENTS[0], locale="zh-CN")
    page = context.new_page()
    page.add_init_script(INIT_SCRIPT)
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(3000)
        final_url = page.url
        title = page.title()
        print(f"最终 URL: {final_url}")
        print(f"title: {title}")

        body = page.inner_text("body")
        for kw in ("登录", "验证", "滑块", "安全", "注册", "扫码"):
            if kw in body:
                print(f"  [提示] body 含关键词「{kw}」")

        # 用当前代码里的选择器试抓
        try:
            cards = page.query_selector_all(".job-card-wrapper") or page.query_selector_all(".job-card") or page.query_selector_all(".joblist-item") or page.query_selector_all(".job-card-pc-container")
            print(f"  候选卡片命中: {len(cards)} 个")
        except Exception as exc:
            print(f"  卡片抓取异常: {exc}")

        # 打印 body 前 800 字，看真实文本
        print("  body 片段:")
        snippet = body.strip().replace("\n", " ")[:800]
        print("   ", snippet)
    except Exception as exc:
        print(f"  访问异常: {exc}")
    finally:
        browser.close()
        pw.stop()


if __name__ == "__main__":
    for key in sys.argv[1:]:
        try:
            probe(key)
        except Exception as exc:
            print(f"[{key}] 探测失败: {exc}")
