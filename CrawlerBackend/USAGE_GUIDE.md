# PathPivot CrawlerBackend 使用指南与建议

> 景枢知途 · 求职者端（PathPivot）的 JD 爬虫后台。
> 本文档面向**实际使用与维护**，包含环境启动、登录/Cookie 配置、采集清洗流程，以及**防封号与稳定性建议**。
> 阅读前建议先看 `README.md`（架构与技术栈）与 `ROBOT_TECHSTACK_SKILL.md`（编码规范）。

---

## 一、数据链路

```
数据源 Source  →  爬取 Crawl  →  Mongo/本地原始 JSON  →  清洗 Clean  →  结构化(MySQL captured_jd)
```

- 原始数据落 `data/raw/`（本地 JSON），可选落 MongoDB（`app/config.py` 里 `MONGO_URI` 留空则跳过）。
- 清洗结果落 `data/clean/`，生成 `cleaned.csv`（utf-8-sig，Excel 可直接打开）与 `cleaned.json`。
- 登录态保存于 `data/browser_state/{source_key}.json`。

---

## 二、环境准备与启动（务必用 `.venv`）

> ⚠️ **关键教训**：后端必须用项目自带 `.venv` 启动，不能用系统 `D:\Python`。
> 因为 `.venv` 里的 playwright 匹配的浏览器缓存是 `chromium-1255`，而系统 Python 的 playwright 匹配 `chromium-1234`，版本不符会导致「点登录无窗口弹出」这类问题。

```bash
cd CrawlerBackend

# 1. 依赖（一般已装好，重复安装会重写锁定版本，建议用 .venv 已有的环境）
#    如需全新安装：
#    .venv/Scripts/python.exe -m pip install -r requirements.txt

# 2. Playwright 浏览器（首次，商业平台浏览器登录需要）
.venv/Scripts/python.exe -m playwright install chromium

# 3. 启动（推荐带 --reload，改代码自动热重载）
.venv/Scripts/python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

验证：

```bash
curl http://127.0.0.1:8000/api/health
# 期望返回 {"code":0,"message":"ok","data":{"status":"up"}}
```

接口文档（自动生成，可在线调试）：<http://localhost:8000/docs>

> 注意：修改后端代码后，务必确认运行中的进程**带 `--reload`** 或已手动重启，否则旧代码一直在跑，前端新行为会对不上（此前多次故障都源于此）。

---

## 三、7 大平台能力一览

| 平台 | 抓取方式 | 登录要求 | 操作方式 |
| ---- | -------- | -------- | -------- |
| 国聘 | requests（接口） | 免登录 | 无需任何操作 |
| 求职在线（公共招聘网） | requests（接口） | 免登录 | 无需任何操作 |
| 牛客网 | requests（接口） | 免登录 | 无需任何操作 |
| 猎聘 | requests（接口） | 免登录（有频率风控） | 无需任何操作，注意控频 |
| BOSS直聘 | requests（接口） | 需登录 | **导入 Cookie** |
| 智联招聘 | playwright（浏览器） | 可选（登录后薪资真实） | 浏览器登录 |
| 前程无忧 | playwright（浏览器） | 可选 | 浏览器登录 |

---

## 四、使用流程

### 4.1 浏览器登录（智联 / 前程无忧）

采用「两段式」登录，避免误判、避免自动关闭：

1. 前端「数据源管理」页点对应平台的「登录」按钮（或在 `/api/sources` 里 `login_supported=true` 的平台）。
2. 后端会在**本机弹出浏览器窗口**，你在窗口里正常扫码/账号登录。
3. 登录成功后回到前端点「**我已完成登录**」，系统才会抓取并保存登录态、关闭窗口。
4. 若不想登录，点「**取消登录**」关闭窗口。

对应接口：

```bash
# 1. 发起登录，返回 session_id（非阻塞，窗口在后台打开）
curl -X POST http://127.0.0.1:8000/api/login -H "Content-Type: application/json" \
  -d '{"source_key":"zhilian"}'

# 2. 人工登录完成后，确认并保存登录态
curl -X POST http://127.0.0.1:8000/api/login/confirm -H "Content-Type: application/json" \
  -d '{"session_id":"<上一步返回的 session_id>"}'

# 3. 或取消登录
curl -X POST http://127.0.0.1:8000/api/login/cancel -H "Content-Type: application/json" \
  -d '{"session_id":"<session_id>"}'
```

> 弹窗登录需要**本地 GUI 环境**；远程/无头服务器不适用，请改用 Cookie 导入方案。

### 4.2 导入 Cookie（BOSS直聘）

BOSS 会检测自动化浏览器特征，无法可靠弹窗登录，改用手动导出 Cookie：

1. 在**你自己的真实浏览器**里正常登录 BOSS。
2. 用浏览器扩展（Cookie-Editor / EditThisCookie 等）导出该站点的 Cookie，得到 JSON 数组。
3. 前端「数据源管理」页点「导入Cookie」，把 JSON 数组**完整粘贴**进文本框，点「导入」。

对应接口：

```bash
curl -X POST http://127.0.0.1:8000/api/login/import-cookie \
  -H "Content-Type: application/json" \
  -d '{"source_key":"boss","cookies":[{"name":"__zp_stoken__","value":"...","domain":".zhipin.com","path":"/","expirationDate":1730000000,"secure":true,"httpOnly":true}]}'
```

> Cookie 过期/失效后重新导入一次即可，**不要反复高频触发登录**。

### 4.3 采集

单次爬取：

```bash
curl -X POST http://127.0.0.1:8000/api/crawl -H "Content-Type: application/json" \
  -d '{"source_key":"guopin","keyword":"Java","city":"北京","page":1,"limit":20}'
```

批量并发（多数据源/多关键词/多页）：

```bash
curl -X POST http://127.0.0.1:8000/api/crawl/batch -H "Content-Type: application/json" \
  -d '{"max_workers":4,"tasks":[{"source_key":"guopin","keyword":"Java","page":1},{"source_key":"nowcoder","keyword":"前端","page":1}]}'
```

字段说明：`source_key` 见第三节平台 key；`keyword` 必填；`city` 传中文城市名（如「北京」）；`page` 从 1 起；`limit` 单次返回条数。

### 4.4 清洗导出

```bash
# 清洗全部
curl -X POST "http://127.0.0.1:8000/api/clean"

# 只清洗某个数据源
curl -X POST "http://127.0.0.1:8000/api/clean?source_key=guopin"
```

结果在 `data/clean/cleaned.csv` 与 `cleaned.json`。

---

## 五、接口一览

| 方法 | 路径 | 说明 |
| ---- | ---- | ---- |
| GET | `/api/sources` | 列出所有内置数据源（含登录能力/登录态） |
| GET | `/api/sources/registered` | 列出已注册的数据源 key |
| POST | `/api/crawl` | 触发一次爬取 |
| POST | `/api/crawl/batch` | 批量并发爬取 |
| POST | `/api/login` | 发起登录（非阻塞，返回 session_id） |
| POST | `/api/login/confirm` | 确认登录，保存登录态并关窗 |
| POST | `/api/login/cancel` | 取消登录，关窗 |
| POST | `/api/login/import-cookie` | 导入 Cookie 保存为登录态 |
| GET | `/api/login/status` | 查询各平台登录态 |
| POST | `/api/clean` | 清洗并导出 CSV/JSON |
| GET | `/api/health` | 健康检查 |

---

## 六、防封号与稳定性建议（重点）

### 6.1 先说结论

**没有任何爬虫能保证 100% 不封号。** 封不封取决于平台反爬策略 + 你的使用频率。做到下面几点，风险可压到很低；反之，高频批量硬抓，任何代码都会翻车。

### 6.2 系统已内置的加固

1. **按平台限流**：`app/utils/throttle.py` 对每个数据源做最小请求间隔 + 随机抖动控制（跨线程、跨多次采集全局生效）。

   | 平台 | 最小间隔 | 说明 |
   | ---- | -------- | ---- |
   | 猎聘 | ~3.0s | 频率风控最敏感（短时连发会 flag=0） |
   | BOSS直聘 | ~30s | 接口频率风控极严，直连几发即 code=37，实测安全阈值 30-60s |
   | 牛客网 | ~1.5s | 高频返回空壳 |
   | 国聘/求职在线 | ~1.0s | 公共平台，温和 |

   如需调整，改各平台爬虫类里的 `request_interval` / `request_jitter` 两个类属性即可。

2. **重试指数退避**：失败自动重试 3 次，间隔 1s→2s→4s 递增，避免失败后立刻猛打。

3. **随机延迟与拟人化**：playwright 型平台带随机等待（1.5~3s）与随机 UA、反检测脚本注入。

### 6.3 使用者注意事项（比代码更重要）

- **BOSS 务必用小号**：它是 Cookie 导入直接打接口，风控最狠，**别用你的主力账号**（尤其挂着简历、在聊天的号）。
- **别高频批量**：一次抓 1~2 页、1~2 个关键词就够，抓完歇一歇；别开定时任务几分钟一轮狂扫。
- **看到风控信号就停手**：某平台连续返回空、`code≠0`、提示验证码或空白页，说明被盯上了，**立刻停手**，过几小时甚至隔天再试。
- **登录态失效别反复重登**：Cookie 过期了重新导入一次即可，反复触发登录页会被记为异常行为。
- **控制并发**：`/api/crawl/batch` 的 `max_workers` 建议 3~5；playwright 型每实例约 200MB 内存，不宜过大。

---

## 七、常见问题（FAQ）

**Q1：点「登录」没弹浏览器窗口？**
A：确认后端是用 `.venv` 启动的（见第二节），且本机是 GUI 环境；查看后端日志有没有 `Executable doesn't exist ... chromium-1234` 之类的报错。

**Q2：BOSS 导入 Cookie 后还是抓不到数据？**
A：分两种情况。若日志提示 `code=1`，是登录态失效，重新登录导出 Cookie 再导入。若提示 `code=37 环境/频率风控`，说明接口已被风控盯上，正确恢复步骤：① 先在浏览器里**重新打开/刷新 BOSS 页面**（让页面 JS 重新生成 `__zp_stoken__`）；② 重新导出 Cookie 导入；③ 之后务必低频（≥30s 间隔），且不要反复重试加重风控。若仍 code=37，说明出口 IP 已被标记，换时段（隔几小时/隔天）再试。

**Q3：猎聘频繁返回 flag=0？**
A：触发了猎聘的频率风控，等一段时间再试，且控制请求间隔（系统已内置 ~3s 限流）。

**Q4：登录态保存在哪、怎么清？**
A：`data/browser_state/{source_key}.json`，删掉对应文件即清除该平台登录态。

**Q5：改了后端代码，前端行为还是不对？**
A：确认后端进程是否带 `--reload` 或已重启，否则跑的是旧代码。

---

## 八、目录结构（精简）

```
CrawlerBackend/
├── main.py                     # FastAPI 入口（端口 8000）
├── requirements.txt
├── app/
│   ├── config.py               # 全局配置 + 内置数据源注册表
│   ├── schemas.py              # Pydantic 模型
│   ├── services.py             # 服务编排：爬虫 → 存储 → 清洗
│   ├── api/routes.py           # 接口路由
│   ├── crawler/
│   │   ├── base.py             # requests 型基类（含限流）
│   │   ├── browser.py          # Playwright 型基类
│   │   ├── login_manager.py    # 两段式登录会话管理
│   │   ├── city.py             # 城市字典
│   │   ├── registry.py         # 数据源 key → 爬虫类 注册表
│   │   └── sources/            # 各平台爬虫
│   ├── clean/pipeline.py       # pandas 清洗流水线
│   ├── storage/                # 本地 JSON / MongoDB
│   └── utils/
│       ├── throttle.py         # 请求限流器（防封号核心）
│       ├── cookie_store.py     # Cookie 数组转 storage_state
│       ├── anti_detect.py      # Playwright 反检测
│       └── logger.py
├── test/                       # 单元测试（pytest）
└── data/                       # 运行时数据（raw/clean/logs/browser_state）
```
