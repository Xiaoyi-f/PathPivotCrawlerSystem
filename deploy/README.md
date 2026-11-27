# PathPivot 爬虫系统 · Docker 部署说明

本目录包含生产部署三件套：`nginx.conf`（前端静态托管 + 后端反代）、`docker-compose.yml`（编排）、`Dockerfile`（后端镜像，位于 `../CrawlerBackend/Dockerfile`）。

## 一、架构

```
浏览器 ──80──> nginx ──/api──> backend(FastAPI + Playwright)
                  │                │
                  └── 静态 dist    ├── mysql（结构化 JD 落库）
                                   └── mongo（原始数据，可选）
```

- 前端 Vue3 构建产物由 nginx 托管，`/api` 反向代理到后端（同域，不触发 CORS）
- 后端含 Playwright + Chromium，处理智联/前程无忧等需浏览器渲染的平台
- 数据目录 `../CrawlerBackend/data`（定时任务、登录态、原始/清洗数据、日志）持久化挂载

## 二、前置条件

- Docker 20.10+、Docker Compose v2
- 首次部署需本机有 Node 18+ / pnpm 用于构建前端

## 三、部署步骤

### 1. 构建前端产物

在项目根目录（`PathPivotCrawlerSystem/`）执行：

```bash
pnpm install
pnpm build:pro
```

生成 `dist/` 目录，nginx 会挂载它。

### 2. 配置密码

```bash
cd deploy
cp .env.example .env
# 编辑 .env，把 MYSQL_PASSWORD 改成强密码
```

### 3. 启动

```bash
cd deploy
docker compose up -d --build
```

首次会拉取镜像并构建后端（Playwright 官方镜像较大，耐心等待）。

### 4. 验证

```bash
# 后端健康检查
curl http://localhost/api/health
# 调度任务列表（应为 61 个默认定时任务）
curl "http://localhost/api/schedules?pageNum=1&pageSize=100"
```

浏览器打开 `http://localhost` 即为系统首页。

### 5. 常用命令

```bash
docker compose logs -f backend   # 看后端日志
docker compose restart backend   # 重启后端
docker compose down              # 停止（数据卷保留）
```

## 四、注意事项（重要）

1. **BOSS 一键抓取在容器内不可用**：BOSS 走 CDP 连接宿主机 `localhost:9222` 的调试浏览器，容器内访问不到宿主机浏览器。BOSS 采集请在宿主机本地运行时使用，或在宿主机以 `--network host` 等特殊方式打通（不推荐）。

2. **智联/前程无忧需重新登录**：现有登录态是 Windows 上保存的，与 Linux 容器内的 Chromium 不兼容，且容器出口 IP 变化。部署后首次使用，请到「数据源管理」重新登录这两个平台。

3. **数据库密码**：`deploy/.env` 里的 `MYSQL_PASSWORD` 必须改成强密码，且不要提交到 Git（项目根 `.gitignore` 已忽略 `.env`）。

4. **端口冲突**：默认占用 `80` 端口，被占用时改 `deploy/.env` 里的 `HTTP_PORT`。

5. **数据持久化**：`../CrawlerBackend/data` 挂载进容器，定时任务、登录态、抓取数据都在宿主机上，重建容器不丢失。备份该目录即可整体备份。

6. **已修正的安全项**：后端 MySQL 密码不再硬编码，通过 `MYSQL_PASSWORD` 环境变量注入（见 `../CrawlerBackend/app/config.py`）。
