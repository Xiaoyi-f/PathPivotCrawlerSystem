# PathPivot CrawlerBackend

景枢知途 · 求职者端（PathPivot）的 **JD 爬虫后台**。

数据链路对齐数据库设计（建表脚本见 `sql/platform_admin.sql`）：

```
数据源 Source  ->  爬取 Crawl  ->  Mongo(原始)  ->  清洗 Clean  ->  结构化(MySQL captured_jd)
```

## 技术栈（对齐项目 TechStack）

- 爬虫：`requests` + `retrying` + `beautifulsoup4`（静态站点）、`playwright`（需登录/反爬的商业平台）
- 清洗：`pandas`
- 接口：`fastapi` + `pydantic`
- 存储：本地 JSON/CSV（默认）、`pymongo`（可选，原始数据落 Mongo）

## 目录结构

```
CrawlerBackend/
├── main.py                    # FastAPI 入口
├── requirements.txt
└── app/
    ├── config.py              # 全局配置 + 内置数据源注册表
    ├── schemas.py             # Pydantic 模型（JD / 数据源 / 任务 / 响应）
    ├── services.py            # 服务编排：爬虫 -> 存储 -> 清洗
    ├── api/routes.py          # 接口路由
    ├── crawler/
    │   ├── base.py            # requests 型基类
    │   ├── browser.py         # Playwright 型基类
    │   ├── city.py            # 城市字典（中文名 -> 各平台城市编码）
    │   ├── registry.py        # 数据源 key -> 爬虫类 注册表
    │   └── sources/           # 各平台爬虫
    │       ├── guopin.py      # 国聘（requests）
    │       ├── public_job.py  # 求职在线/中国公共招聘网（requests）
    │       ├── boss.py        # BOSS直聘（playwright）
    │       ├── zhilian.py     # 智联（playwright）
    │       ├── liepin.py      # 猎聘（playwright）
    │       └── job51.py       # 前程无忧（playwright）
    ├── clean/pipeline.py      # pandas 清洗流水线
    ├── storage/
    │   ├── local.py           # 本地 JSON/CSV 存储
    │   └── mongo.py           # MongoDB 存储（可选）
    └── utils/
        ├── logger.py          # 日志
        ├── anti_detect.py     # Playwright 反检测脚本
        └── time.py            # 时间工具
```

## 快速开始

```bash
cd CrawlerBackend

# 1. 安装依赖
pip install -r requirements.txt

# 2. 安装 Playwright 浏览器（商业平台爬虫需要）
playwright install chromium

# 3. 启动服务
uvicorn main:app --reload --port 8000
# 或
python main.py
```

访问接口文档：<http://localhost:8000/docs>

## 接口一览

| 方法 | 路径                      | 说明                       |
| ---- | ------------------------- | -------------------------- |
| GET  | `/api/sources`            | 列出所有内置数据源（含登录能力/登录态状态） |
| GET  | `/api/sources/registered` | 列出已注册可用的数据源 key |
| POST | `/api/crawl`              | 触发一次爬取任务           |
| POST | `/api/crawl/batch`        | 批量并发爬取多个任务（多线程） |
| POST | `/api/login`              | 弹窗手动登录并保存登录态   |
| GET  | `/api/login/status`       | 查询各数据源登录态保存情况 |
| POST | `/api/clean`              | 执行清洗并导出 CSV/JSON    |
| GET  | `/api/health`             | 健康检查                   |

### 触发爬取示例

```bash
curl -X POST http://localhost:8000/api/crawl \
  -H "Content-Type: application/json" \
  -d '{"source_key":"guopin","keyword":"Java","city":"北京","page":1,"limit":20}'
```

## 关键说明

### 数据源实测状态（2026-11 实抓验证）

| 数据源 | 方式 | 未登录可爬 | 备注 |
| ------ | ---- | ---------- | ---- |
| 国聘 | requests | ✅ | 真实接口 `gp-api.iguopin.com/api/jobs/v1/recom-job`，无需登录/签名 |
| 求职在线 | requests | ✅ | 真实接口 `listJobinfolist`，数据内嵌 `findjoblist` JSON 字段 |
| 智联 | playwright | ✅ | 未登录可爬，但薪资脱敏显示 `**-**元` |
| 前程无忧 | playwright | ✅ | 未登录可爬，薪资为真实值，数据在 `sensorsdata` 属性 |
| BOSS直聘 | playwright | ❌ | 未登录强制跳登录页（扫码/验证码） |
| 猎聘 | playwright | ❌ | 未登录被反爬拦截（空白页） |

### 登录态方案（尽量「能登录就弹登录」）

商业平台采用统一的「弹窗现场登录 + 登录态自动复用」机制：

| 数据源 | login_required | 说明 |
| ------ | -------------- | ---- |
| BOSS直聘 | ✅ 强制 | 未登录强制跳登录页，爬取时自动弹窗登录 |
| 猎聘 | ✅ 强制 | 未登录空白页，爬取时自动弹窗登录 |
| 智联 | 可选 | 未登录可爬但薪资脱敏，登录后薪资真实 |
| 前程无忧 | 可选 | 未登录即可爬且薪资真实，登录可选 |
| 国聘 / 求职在线 | 无需 | requests 型，接口本身免登录 |

**机制说明：**

1. **自动弹窗**：`login_required=True` 的平台，`/api/crawl` 若发现本地无登录态，会自动弹出有头浏览器窗口，等待人工完成登录（扫码 / 验证码 / 滑块人工过）。
2. **自动复用**：登录成功后 `storage_state` 保存到 `data/browser_state/{source_key}.json`；之后爬取**无需手动传登录态**，构造爬虫时自动检测并复用已保存的登录态。
3. **可选登录**：`login_required=False` 的平台也可手动调 `POST /api/login` 弹窗登录，登录后自动复用（如智联拿真实薪资）。
4. **状态查询**：`GET /api/sources` 返回每个数据源的 `login_supported` / `login_required` / `has_login_state` 字段；`GET /api/login/status` 一次性返回各平台登录态。

```bash
# 手动弹窗登录（可选登录平台，或提前为强制登录平台预登录）
curl -X POST http://localhost:8000/api/login \
  -H "Content-Type: application/json" \
  -d '{"source_key":"boss"}'

# 查询登录态
curl http://localhost:8000/api/login/status
```

> 注意：弹窗登录需在**本地 GUI 环境**运行；服务器部署需改用 CDP 连接本地浏览器或上传 cookie 方案。

### 并发爬取

`/api/crawl/batch` 用 `ThreadPoolExecutor` 并发执行多任务（多数据源 / 多关键词 / 多页）。
Playwright 型较吃内存（每实例约 200MB），建议 `max_workers` 控制在 3~5。

### 城市字典

`app/crawler/city.py` 维护「中文城市名 -> 各平台城市编码」的映射：

- **BOSS 直聘**：9 位数字编码。直辖市 `1010X0100`、省会/首府 `101XX0100`、全国 `100010000`、非省会后三位非 `00`（如深圳 `101280600`、苏州 `101190400`、厦门 `101230200`）。
- **猎聘 / 智联**：直接传中文城市名，`normalize_city_name()` 会自动去掉「市」后缀（`北京市` → `北京`）。
- **前程无忧**：城市为 `jobArea` 数字编码（另一套映射），暂未接入，搜索默认全国。

已收录全部直辖市 + 省会/首府 + 港澳台 + 深圳/苏州/厦门等热门城市；未收录的城市会回退「全国」并打印告警。其余非省会城市编码可在真实页面用城市切换器选一次，取 URL 里的 `city=` 值补充。

1. **MongoDB 可选**：`app/config.py` 里 `MONGO_URI` 留空则只落本地 JSON，不依赖数据库也能跑通全流程。

2. **清洗输出**：`data/clean/` 下生成 `cleaned.csv`（utf-8-sig，Excel 可直接打开）与 `cleaned.json`。

3. **上线注意**：`main.py` 的 CORS `allow_origins=["*"]` 需收敛为前端正式域名。
