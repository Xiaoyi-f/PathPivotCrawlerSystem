# CrawlerBackend 项目长期记忆

## 必须永久遵循的 Skill 规范（每次会话先读）
1. `PATH_PIVOT_SKILL.md`（项目根目录）—— 景枢知途·PathPivot 项目上下文与品牌规范，回应风格「欧克nice」（先结论、友好、肯定、直接给结果），术语/模块名以 references/project-context.md 为准。
2. `ROBOT_TECHSTACK_SKILL.md`（项目根目录）—— 技术栈与编码规范，含硬性红线：
   - 禁用 `from __future__ import annotations`、`typing` 模块、`pathlib`、`lxml`（用 `os.path` + `BeautifulSoup("html.parser")`）。
   - 代码与注释语句不使用句号、问号、感叹号等句末标点。
   - 文档注释起始符号（`"""` 等）独占一行，内容另起一行。
   - 技术栈：requests+retrying+BeautifulSoup / playwright 爬虫，pandas 清洗，FastAPI 接口。

## 项目结构
- `main.py` FastAPI 入口；`app/api/routes.py` 路由；`app/schemas.py` 标准 JD 模型；`app/services.py` 服务编排。
- `app/crawler/` 爬虫（base.py requests 基类、browser.py playwright 基类、sources/ 各平台、registry.py 注册表、city.py 城市字典）。
- `app/clean/pipeline.py` pandas 清洗；`app/storage/` 本地 JSON + Mongo。
- 数据链路：Source -> Crawl -> Mongo(原始) -> Clean -> 结构化(MySQL captured_jd)。

## 标准 JD 字段（schemas.py / config.py STANDARD_JD_FIELDS）
source, source_name, source_url, company_name, job_title, salary, city, experience, education, job_tags, job_desc, job_requirements, skills, published_at, crawled_at

## 运行环境与启动命令（重要，避免反复踩坑）
- 后端必须用 `.venv` 解释器启动，**不能用 D:\Python**：
  - 启动：`.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000`
  - 测试：`.venv/Scripts/python.exe -m pytest`
  - 原因：`.venv` 的 playwright 期望 chromium-1255，与 `C:\Users\XiaoYi\AppData\Local\ms-playwright` 缓存匹配；`D:\Python` 的 playwright 期望 chromium-1234（缓存里没有），`BrowserType.launch` 会报 "Executable doesn't exist ... chromium-1234"，导致登录/爬取弹窗静默失败。
- 改后端代码后必须重启进程（或启动加 `--reload`），否则旧代码一直在内存里跑、新改动不生效。
- **判断后端是否真用了 .venv 的可靠判据**：看 playwright 版本（`.venv`=1.65.2 / `D:\Python`=1.62.0，用 `pip show playwright` 查）或进程 `sys.prefix`。**不要看进程 CommandLine/ExecutablePath**——Windows venv 的 `python.exe` 是 redirector，会复用 base 解释器，导致 `Get-CimInstance`/`wmic` 查到的 CommandLine 永远显示 `D:\Python\python.exe`，即使实际是 .venv 环境（sys.prefix 仍是 .venv）。曾多次因此误判"后端违反红线"而误杀正确进程。
