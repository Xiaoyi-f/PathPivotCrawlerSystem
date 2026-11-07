# PathPivot JobsTrack

PathPivot 爬虫管理控制台（JobsTrack）。面向招聘/岗位数据采集场景，提供从数据源接入、任务调度、原始入库、清洗入业务库到节点与日志监控的一体化管理界面。

当前前端基于 **Vue 3 + TypeScript + Vite 6 + Pinia + Element Plus + ECharts**，开发阶段使用本地 Mock 数据，可独立联调 UI 与业务流程。

## 业务定位

典型数据链路：

```text
数据源 → 爬虫任务 / 定时调度 → MongoDB 原始库 → 清洗流水线 → MySQL 业务库
```

控制台负责配置、触发、观察与排查，而不是替代爬虫 Worker 本身。

## 功能模块

| 模块 | 说明 |
| --- | --- |
| 运行总览 | KPI、队列与异常概览，快速判断系统健康度 |
| 运营大屏 | JobsTrack 可视化大屏，展示吞吐与运行态势 |
| 数据源管理 | Web / API / File 等源的接入、探测与启停 |
| 爬虫任务 | 任务创建、启停、并发与优先级；查看运行记录与详情 |
| 定时调度 | Cron 调度绑定任务，查看最近执行状态 |
| 数据面板 | MongoDB 原始库、MySQL 业务库浏览；字段字典 |
| 清洗流水线 | Mongo → 清洗 → MySQL 作业管理与进度跟踪 |
| 节点监控 | Worker 节点在线状态与负载 |
| 运行日志 | 任务与流水线运行日志检索 |
| 系统管理 | 管理员账号管理（单管理员登录） |

## 技术栈

- Vue 3（`<script setup>`）+ TypeScript
- Vite 6（多环境构建、代理、压缩等）
- Pinia（状态与持久化）
- Element Plus + 业务表格 / 布局组件
- ECharts（总览图表、运营大屏）
- Axios 封装（拦截、取消、统一错误处理）
- 动态路由与菜单权限（本地 Mock 菜单）
- ESLint / Prettier / Stylelint + Husky / lint-staged / commitlint

## 快速开始

**环境要求：** Node.js 18+，推荐使用 [pnpm](https://pnpm.io/)。

```bash
# 安装依赖
pnpm install

# 本地开发（默认 http://localhost:8848）
pnpm dev

# 类型检查
pnpm type:check

# 构建
pnpm build:dev    # 开发环境
pnpm build:test   # 测试环境
pnpm build:pro    # 生产环境

# 代码规范
pnpm lint:eslint
pnpm lint:prettier
pnpm lint:stylelint
```

应用标题与端口见根目录 `.env`（`VITE_GLOB_APP_TITLE = JobsTrack`，`VITE_PORT = 8848`）。

默认使用本地 Mock / 代理接口（见 `.env.development` 中 `VITE_API_URL`、`VITE_PROXY`），后续可替换为真实爬虫后端。

## 目录结构

```text
PathPivotCrawlerSystem
├─ build                   # Vite 构建相关配置
├─ public                  # 静态资源（不参与打包处理）
├─ src
│  ├─ api                  # 接口定义与请求封装（含 crawler 模块）
│  ├─ assets               # 静态资源、菜单 Mock 等
│  ├─ components           # 通用组件（ProTable、ECharts 等）
│  ├─ config               # 全局配置
│  ├─ directives           # 自定义指令
│  ├─ enums                # 枚举
│  ├─ hooks                # 组合式函数
│  ├─ layouts              # 布局与顶栏 / 菜单
│  ├─ routers              # 路由
│  ├─ stores               # Pinia（含爬虫本地 Mock store）
│  ├─ styles               # 全局样式与主题
│  ├─ typings              # 全局类型声明
│  ├─ utils                # 工具方法
│  └─ views                # 业务页面
│     ├─ home              # 运行总览
│     ├─ dataScreen        # 运营大屏
│     ├─ source            # 数据源
│     ├─ task              # 爬虫任务
│     ├─ schedule          # 定时调度
│     ├─ data              # Mongo / MySQL / 字段字典
│     ├─ pipeline          # 清洗流水线
│     ├─ node              # Worker 节点
│     ├─ log               # 运行日志
│     ├─ system            # 系统管理
│     └─ login             # 登录
├─ .env*                   # 多环境变量
├─ package.json
├─ tsconfig.json
└─ vite.config.ts
```

## 浏览器支持

本地开发推荐使用最新版 Chrome。生产环境支持现代浏览器（ES Module），不支持 IE。

## License

MIT
