"""
牛客网（nowcoder.com）数据探测脚本

确认：搜索页 SSR 数据结构、字段映射、详情链接、分页参数
结论用于实现 NowcoderCrawler
"""
import json

import requests

requests.packages.urllib3.disable_warnings()

H = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def extract_initial_state(html):
    """从 HTML 提取 window.__INITIAL_STATE__ 后的 JSON 对象"""
    start = html.find("window.__INITIAL_STATE__=")
    if start < 0:
        return None
    brace = html.find("{", start)
    if brace < 0:
        return None
    decoder = json.JSONDecoder()
    try:
        obj, _ = decoder.raw_decode(html[brace:])
        return obj
    except ValueError:
        return None


def find_job_list(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "jobList" and isinstance(v, list) and v:
                return v
            r2 = find_job_list(v)
            if r2:
                return r2
    elif isinstance(obj, list):
        for v in obj[:12]:
            r2 = find_job_list(v)
            if r2:
                return r2
    return None


def main():
    s = requests.Session()
    s.headers.update(H)
    # 先访问首页拿 cookie，否则搜索页返回空壳
    try:
        s.get("https://www.nowcoder.com/", timeout=15, verify=False)
    except Exception as exc:
        print("首页访问异常:", str(exc)[:80])
    import time

    time.sleep(3)

    r = s.get(
        "https://www.nowcoder.com/search/job",
        params={"query": "Java", "type": "job"},
        timeout=15,
        verify=False,
    )
    data = extract_initial_state(r.text)
    print("SSR 提取:", "成功" if data else "失败", "| html len", len(r.text))
    if not data:
        print(r.text[:500])
        return

    job_list = find_job_list(data)
    print("jobList 条数:", len(job_list))
    j = job_list[0]
    print("\n=== job 顶层 keys ===")
    print(list(j.keys()))
    print("\n=== 关键字段 ===")
    for key in [
        "jobName", "companyName", "company", "salaryMin", "salaryMax",
        "salaryMonth", "salaryType", "eduLevel", "workYearType", "jobKeys",
        "jobContent", "jobDesc", "description", "duty", "require",
        "requirement", "cityList", "city", "address", "recruitType",
        "jobId", "id", "postTime", "publishTime", "createTime",
        "jobKind", "jobKindName", "positionName", "workAddress",
    ]:
        if key in j:
            v = j[key]
            if isinstance(v, (dict, list)):
                v = json.dumps(v, ensure_ascii=False)[:300]
            elif isinstance(v, str) and len(v) > 150:
                v = v[:150] + "..."
            print("  %s = %r" % (key, v))

    # 看公司信息在哪个字段
    comp = j.get("recommendInternCompany") or {}
    print("\n=== recommendInternCompany ===")
    for key in ["companyName", "companyId", "address", "scaleTagName", "personScales"]:
        if key in comp:
            print("  %s = %r" % (key, comp[key]))

    # 看有没有职位描述相关字段
    print("\n=== 可能的职位描述字段（值非空）===")
    for key, v in j.items():
        if isinstance(v, str) and len(v) > 30 and any(
            kw in key.lower() for kw in ["desc", "content", "duty", "requir", "detail", "job"]
        ):
            print("  %s = %r ..." % (key, v[:120]))


if __name__ == "__main__":
    main()
