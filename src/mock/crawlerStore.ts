import dayjs from "dayjs";

import {
  CrawlerClean,
  CrawlerDashboard,
  CrawlerLog,
  CrawlerMongo,
  CrawlerMysql,
  CrawlerNode,
  CrawlerSchedule,
  CrawlerSchema,
  CrawlerSource,
  CrawlerTask
} from "@/api/interface/crawler";
import { ReqPage, ResPage } from "@/api/interface";

const now = () => dayjs().format("YYYY-MM-DD HH:mm:ss");
const ago = (m: number) => dayjs().subtract(m, "minute").format("YYYY-MM-DD HH:mm:ss");
const later = (m: number) => dayjs().add(m, "minute").format("YYYY-MM-DD HH:mm:ss");

const paginate = <T>(list: T[], params: ReqPage): ResPage<T> => {
  const pageNum = Number(params.pageNum) || 1;
  const pageSize = Number(params.pageSize) || 10;
  const start = (pageNum - 1) * pageSize;
  return {
    list: list.slice(start, start + pageSize),
    pageNum,
    pageSize,
    total: list.length
  };
};

const sources: CrawlerSource.Item[] = [
  {
    id: "src_web_jobs",
    name: "智联职位站",
    type: "web",
    url: "https://jobs.example.com/list",
    headers: { "User-Agent": "PathPivotBot/1.0" },
    status: "active",
    cronHint: "0 0 8 * * *",
    description: "职位列表页 HTML 解析",
    lastProbeAt: ago(12),
    createdAt: ago(60 * 24 * 30)
  },
  {
    id: "src_api_news",
    name: "行业资讯 API",
    type: "api",
    url: "https://api.news.example.com/v1/feeds",
    headers: { Authorization: "Bearer ***" },
    status: "active",
    cronHint: "0 0 * * * *",
    description: "JSON REST 多源聚合",
    lastProbeAt: ago(5),
    createdAt: ago(60 * 24 * 20)
  },
  {
    id: "src_file_csv",
    name: "合作方 CSV 投递",
    type: "file",
    url: "s3://pathpivot/inbox/*.csv",
    status: "inactive",
    description: "对象存储批量文件",
    lastProbeAt: ago(180),
    createdAt: ago(60 * 24 * 10)
  },
  {
    id: "src_web_market",
    name: "行情门户",
    type: "web",
    url: "https://market.example.com/quotes",
    status: "error",
    cronHint: "0 30 * * * *",
    description: "行情快照页面",
    lastProbeAt: ago(2),
    createdAt: ago(60 * 24 * 7)
  }
];

const tasks: CrawlerTask.Item[] = [
  {
    id: "task_jobs_list",
    name: "职位列表采集",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    mode: "auto",
    cron: "0 0 8 * * *",
    concurrency: 4,
    priority: 8,
    status: "running",
    lastRunAt: ago(8),
    nextRunAt: later(112),
    mongoCount: 128430,
    successRate: 97.2,
    createdAt: ago(60 * 24 * 28)
  },
  {
    id: "task_news_feed",
    name: "资讯 Feed 拉取",
    sourceId: "src_api_news",
    sourceName: "行业资讯 API",
    mode: "auto",
    cron: "0 0 * * * *",
    concurrency: 2,
    priority: 6,
    status: "idle",
    lastRunAt: ago(22),
    nextRunAt: later(8),
    mongoCount: 45210,
    successRate: 99.1,
    createdAt: ago(60 * 24 * 18)
  },
  {
    id: "task_csv_import",
    name: "CSV 文件导入",
    sourceId: "src_file_csv",
    sourceName: "合作方 CSV 投递",
    mode: "manual",
    concurrency: 1,
    priority: 3,
    status: "paused",
    lastRunAt: ago(400),
    mongoCount: 8200,
    successRate: 100,
    createdAt: ago(60 * 24 * 9)
  },
  {
    id: "task_market_tick",
    name: "行情 Tick 抓取",
    sourceId: "src_web_market",
    sourceName: "行情门户",
    mode: "auto",
    cron: "0 30 * * * *",
    concurrency: 6,
    priority: 9,
    status: "failed",
    lastRunAt: ago(3),
    nextRunAt: later(2),
    mongoCount: 210045,
    successRate: 88.4,
    createdAt: ago(60 * 24 * 6)
  }
];

const schedules: CrawlerSchedule.Item[] = [
  {
    id: "sch_jobs",
    name: "职位双小时调度",
    taskId: "task_jobs_list",
    taskName: "职位列表采集",
    cronExpr: "0 0 8 * * *",
    enabled: true,
    timezone: "Asia/Shanghai",
    lastStatus: "success",
    lastRunAt: ago(8),
    nextRunAt: later(112),
    createdAt: ago(60 * 24 * 27)
  },
  {
    id: "sch_news",
    name: "资讯半小时调度",
    taskId: "task_news_feed",
    taskName: "资讯 Feed 拉取",
    cronExpr: "0 0 * * * *",
    enabled: true,
    timezone: "Asia/Shanghai",
    lastStatus: "success",
    lastRunAt: ago(22),
    nextRunAt: later(8),
    createdAt: ago(60 * 24 * 17)
  },
  {
    id: "sch_market",
    name: "行情五分钟调度",
    taskId: "task_market_tick",
    taskName: "行情 Tick 抓取",
    cronExpr: "0 30 * * * *",
    enabled: false,
    timezone: "Asia/Shanghai",
    lastStatus: "failed",
    lastRunAt: ago(3),
    nextRunAt: later(2),
    createdAt: ago(60 * 24 * 5)
  }
];

const buildFields = (raw: Record<string, any>, prefix = ""): CrawlerMongo.FieldNode[] => {
  return Object.keys(raw).map(key => {
    const path = prefix ? `${prefix}.${key}` : key;
    const val = raw[key];
    if (val && typeof val === "object" && !Array.isArray(val)) {
      return { path, type: "object", children: buildFields(val, path) };
    }
    if (Array.isArray(val)) {
      return { path, type: "array", sample: `len=${val.length}` };
    }
    return { path, type: typeof val, sample: String(val).slice(0, 80) };
  });
};

const mongoDocs: CrawlerMongo.Doc[] = [
  {
    id: "mongo_001",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    taskId: "task_jobs_list",
    taskName: "职位列表采集",
    crawledAt: ago(7),
    rawJson: {
      jobId: "J10086",
      title: "高级前端工程师",
      company: { name: "PathPivot", city: "上海" },
      salary: "25k-40k",
      tags: ["Vue3", "TypeScript"],
      publishedAt: "2026-11-06"
    },
    fields: []
  },
  {
    id: "mongo_002",
    sourceId: "src_api_news",
    sourceName: "行业资讯 API",
    taskId: "task_news_feed",
    taskName: "资讯 Feed 拉取",
    crawledAt: ago(20),
    rawJson: {
      articleId: "A8821",
      headline: "多源数据采集平台趋势",
      author: "Analyst",
      content: { summary: "MongoDB 落库后清洗入 MySQL", keywords: ["ETL", "Crawler"] },
      publishedAt: "2026-11-07T01:00:00Z"
    },
    fields: []
  },
  {
    id: "mongo_003",
    sourceId: "src_web_market",
    sourceName: "行情门户",
    taskId: "task_market_tick",
    taskName: "行情 Tick 抓取",
    crawledAt: ago(4),
    rawJson: {
      symbol: "PP01",
      price: 128.56,
      volume: 93210,
      meta: { exchange: "SIM", ts: Date.now() }
    },
    fields: []
  },
  {
    id: "mongo_004",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    taskId: "task_jobs_list",
    taskName: "职位列表采集",
    crawledAt: ago(15),
    rawJson: {
      jobId: "J10087",
      title: "数据工程师",
      company: { name: "NorthWind", city: "杭州" },
      salary: "30k-45k",
      tags: ["Spark", "MongoDB", "MySQL"],
      publishedAt: "2026-11-05"
    },
    fields: []
  }
];
mongoDocs.forEach(d => (d.fields = buildFields(d.rawJson)));

const schemaFields: CrawlerSchema.Item[] = [
  {
    id: "fld_1",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    sourceField: "jobId",
    mongoPath: "jobId",
    cleanRule: "trim|uppercase",
    mysqlTable: "job_posting",
    mysqlColumn: "job_id",
    mysqlType: "VARCHAR(64)",
    required: true,
    description: "职位唯一 ID"
  },
  {
    id: "fld_2",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    sourceField: "title",
    mongoPath: "title",
    cleanRule: "trim|normalize_space",
    mysqlTable: "job_posting",
    mysqlColumn: "title",
    mysqlType: "VARCHAR(255)",
    required: true
  },
  {
    id: "fld_3",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    sourceField: "company.name",
    mongoPath: "company.name",
    cleanRule: "trim",
    mysqlTable: "job_posting",
    mysqlColumn: "company_name",
    mysqlType: "VARCHAR(128)",
    required: true
  },
  {
    id: "fld_4",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    sourceField: "company.city",
    mongoPath: "company.city",
    cleanRule: "city_alias_map",
    mysqlTable: "job_posting",
    mysqlColumn: "city",
    mysqlType: "VARCHAR(64)",
    required: false
  },
  {
    id: "fld_5",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    sourceField: "salary",
    mongoPath: "salary",
    cleanRule: "parse_salary_range",
    mysqlTable: "job_posting",
    mysqlColumn: "salary_text",
    mysqlType: "VARCHAR(64)",
    required: false
  },
  {
    id: "fld_6",
    sourceId: "src_api_news",
    sourceName: "行业资讯 API",
    sourceField: "articleId",
    mongoPath: "articleId",
    cleanRule: "trim",
    mysqlTable: "news_article",
    mysqlColumn: "article_id",
    mysqlType: "VARCHAR(64)",
    required: true
  },
  {
    id: "fld_7",
    sourceId: "src_api_news",
    sourceName: "行业资讯 API",
    sourceField: "headline",
    mongoPath: "headline",
    cleanRule: "trim|html_unescape",
    mysqlTable: "news_article",
    mysqlColumn: "title",
    mysqlType: "VARCHAR(512)",
    required: true
  },
  {
    id: "fld_8",
    sourceId: "src_api_news",
    sourceName: "行业资讯 API",
    sourceField: "content.summary",
    mongoPath: "content.summary",
    cleanRule: "trim|max_len:500",
    mysqlTable: "news_article",
    mysqlColumn: "summary",
    mysqlType: "TEXT",
    required: false
  },
  {
    id: "fld_9",
    sourceId: "src_web_market",
    sourceName: "行情门户",
    sourceField: "symbol",
    mongoPath: "symbol",
    cleanRule: "trim|uppercase",
    mysqlTable: "market_tick",
    mysqlColumn: "symbol",
    mysqlType: "VARCHAR(32)",
    required: true
  },
  {
    id: "fld_10",
    sourceId: "src_web_market",
    sourceName: "行情门户",
    sourceField: "price",
    mongoPath: "price",
    cleanRule: "to_decimal:2",
    mysqlTable: "market_tick",
    mysqlColumn: "price",
    mysqlType: "DECIMAL(18,4)",
    required: true
  }
];

const cleanJobs: CrawlerClean.Item[] = [
  {
    id: "clean_jobs",
    name: "职位清洗入库",
    sourceId: "src_web_jobs",
    sourceName: "智联职位站",
    status: "running",
    progress: 68,
    successRate: 96.5,
    mongoPending: 1240,
    mysqlWritten: 118200,
    mappings: schemaFields.filter(f => f.sourceId === "src_web_jobs").map(f => ({
      sourceField: f.sourceField,
      mongoPath: f.mongoPath,
      cleanRule: f.cleanRule,
      mysqlTable: f.mysqlTable,
      mysqlColumn: f.mysqlColumn,
      mysqlType: f.mysqlType
    })),
    lastRunAt: ago(1),
    createdAt: ago(60 * 24 * 25)
  },
  {
    id: "clean_news",
    name: "资讯清洗入库",
    sourceId: "src_api_news",
    sourceName: "行业资讯 API",
    status: "idle",
    progress: 0,
    successRate: 98.8,
    mongoPending: 320,
    mysqlWritten: 44100,
    mappings: schemaFields.filter(f => f.sourceId === "src_api_news").map(f => ({
      sourceField: f.sourceField,
      mongoPath: f.mongoPath,
      cleanRule: f.cleanRule,
      mysqlTable: f.mysqlTable,
      mysqlColumn: f.mysqlColumn,
      mysqlType: f.mysqlType
    })),
    lastRunAt: ago(40),
    createdAt: ago(60 * 24 * 16)
  },
  {
    id: "clean_market",
    name: "行情清洗入库",
    sourceId: "src_web_market",
    sourceName: "行情门户",
    status: "failed",
    progress: 12,
    successRate: 81.2,
    mongoPending: 5600,
    mysqlWritten: 198000,
    mappings: schemaFields.filter(f => f.sourceId === "src_web_market").map(f => ({
      sourceField: f.sourceField,
      mongoPath: f.mongoPath,
      cleanRule: f.cleanRule,
      mysqlTable: f.mysqlTable,
      mysqlColumn: f.mysqlColumn,
      mysqlType: f.mysqlType
    })),
    lastRunAt: ago(6),
    createdAt: ago(60 * 24 * 5)
  }
];

const mysqlTables: CrawlerMysql.TableMeta[] = [
  {
    name: "job_posting",
    comment: "职位结构化表",
    rowCount: 118200,
    columns: [
      { name: "id", type: "BIGINT", comment: "主键" },
      { name: "job_id", type: "VARCHAR(64)", comment: "职位 ID" },
      { name: "title", type: "VARCHAR(255)", comment: "职位名称" },
      { name: "company_name", type: "VARCHAR(128)", comment: "公司" },
      { name: "city", type: "VARCHAR(64)", comment: "城市" },
      { name: "salary_text", type: "VARCHAR(64)", comment: "薪资原文" },
      { name: "ingested_at", type: "DATETIME", comment: "入库时间" }
    ]
  },
  {
    name: "news_article",
    comment: "资讯结构化表",
    rowCount: 44100,
    columns: [
      { name: "id", type: "BIGINT", comment: "主键" },
      { name: "article_id", type: "VARCHAR(64)", comment: "文章 ID" },
      { name: "title", type: "VARCHAR(512)", comment: "标题" },
      { name: "summary", type: "TEXT", comment: "摘要" },
      { name: "ingested_at", type: "DATETIME", comment: "入库时间" }
    ]
  },
  {
    name: "market_tick",
    comment: "行情 Tick 表",
    rowCount: 198000,
    columns: [
      { name: "id", type: "BIGINT", comment: "主键" },
      { name: "symbol", type: "VARCHAR(32)", comment: "标的" },
      { name: "price", type: "DECIMAL(18,4)", comment: "价格" },
      { name: "volume", type: "BIGINT", comment: "成交量" },
      { name: "ingested_at", type: "DATETIME", comment: "入库时间" }
    ]
  }
];

const mysqlRows: Record<string, Record<string, any>[]> = {
  job_posting: [
    {
      id: 1,
      job_id: "J10086",
      title: "高级前端工程师",
      company_name: "PathPivot",
      city: "上海",
      salary_text: "25k-40k",
      ingested_at: ago(6)
    },
    {
      id: 2,
      job_id: "J10087",
      title: "数据工程师",
      company_name: "NorthWind",
      city: "杭州",
      salary_text: "30k-45k",
      ingested_at: ago(14)
    },
    {
      id: 3,
      job_id: "J10088",
      title: "爬虫架构师",
      company_name: "DataForge",
      city: "北京",
      salary_text: "40k-60k",
      ingested_at: ago(30)
    }
  ],
  news_article: [
    {
      id: 1,
      article_id: "A8821",
      title: "多源数据采集平台趋势",
      summary: "MongoDB 落库后清洗入 MySQL",
      ingested_at: ago(19)
    },
    {
      id: 2,
      article_id: "A8822",
      title: "定时调度在采集系统中的实践",
      summary: "Cron 与分布式锁结合保证幂等",
      ingested_at: ago(50)
    }
  ],
  market_tick: [
    { id: 1, symbol: "PP01", price: 128.56, volume: 93210, ingested_at: ago(5) },
    { id: 2, symbol: "PP02", price: 86.12, volume: 44120, ingested_at: ago(5) },
    { id: 3, symbol: "PP03", price: 201.4, volume: 12044, ingested_at: ago(10) }
  ]
};

const nodes: CrawlerNode.Item[] = [
  {
    id: "node_01",
    name: "worker-shanghai-01",
    host: "10.0.1.11",
    status: "busy",
    cpu: 72,
    memory: 68,
    activeTasks: 3,
    lastHeartbeat: ago(0),
    version: "1.4.2"
  },
  {
    id: "node_02",
    name: "worker-shanghai-02",
    host: "10.0.1.12",
    status: "online",
    cpu: 31,
    memory: 44,
    activeTasks: 1,
    lastHeartbeat: ago(0),
    version: "1.4.2"
  },
  {
    id: "node_03",
    name: "worker-hangzhou-01",
    host: "10.0.2.21",
    status: "offline",
    cpu: 0,
    memory: 0,
    activeTasks: 0,
    lastHeartbeat: ago(45),
    version: "1.3.9"
  }
];

const logs: CrawlerLog.Item[] = [
  {
    id: "log_1",
    level: "info",
    module: "task",
    message: "任务「职位列表采集」写入 MongoDB 420 条",
    refId: "task_jobs_list",
    createdAt: ago(7)
  },
  {
    id: "log_2",
    level: "warn",
    module: "schedule",
    message: "调度「行情五分钟调度」已停用，跳过触发",
    refId: "sch_market",
    createdAt: ago(5)
  },
  {
    id: "log_3",
    level: "error",
    module: "task",
    message: "行情 Tick 抓取失败：目标站返回 403",
    refId: "task_market_tick",
    createdAt: ago(3)
  },
  {
    id: "log_4",
    level: "info",
    module: "clean",
    message: "职位清洗入库进度 68%，MySQL 新增 860 行",
    refId: "clean_jobs",
    createdAt: ago(1)
  },
  {
    id: "log_5",
    level: "info",
    module: "mongo",
    message: "集合 crawl_raw.jobs 当前文档数 128430",
    createdAt: ago(10)
  },
  {
    id: "log_6",
    level: "error",
    module: "clean",
    message: "行情清洗失败：price 字段无法 to_decimal",
    refId: "clean_market",
    createdAt: ago(6)
  },
  {
    id: "log_7",
    level: "info",
    module: "mysql",
    message: "job_posting 表今日入库 3260 行",
    createdAt: ago(12)
  },
  {
    id: "log_8",
    level: "warn",
    module: "node",
    message: "节点 worker-hangzhou-01 心跳超时",
    refId: "node_03",
    createdAt: ago(40)
  }
];

const pushLog = (item: Omit<CrawlerLog.Item, "id" | "createdAt"> & { createdAt?: string }) => {
  logs.unshift({
    id: `log_${Date.now()}`,
    createdAt: item.createdAt || now(),
    level: item.level,
    module: item.module,
    message: item.message,
    refId: item.refId
  });
};

const delay = <T>(data: T, ms = 180): Promise<{ code: number; data: T; msg: string }> =>
  new Promise(resolve => setTimeout(() => resolve({ code: 200, data, msg: "成功" }), ms));

export const crawlerStore = {
  async getOverview() {
    const overview: CrawlerDashboard.Overview = {
      kpi: {
        todayCrawl: 18642,
        runningTasks: tasks.filter(t => t.status === "running").length,
        mongoBacklog: cleanJobs.reduce((s, j) => s + j.mongoPending, 0),
        cleanSuccessRate: 94.6,
        mysqlIngest: 5120,
        onlineNodes: nodes.filter(n => n.status !== "offline").length
      },
      pipeline: [
        { key: "source", label: "多源接入", status: "ok", value: `${sources.filter(s => s.status === "active").length} 活跃` },
        { key: "task", label: "爬虫任务", status: "ok", value: `${tasks.filter(t => t.status === "running").length} 运行中` },
        { key: "mongo", label: "MongoDB", status: "warn", value: `${cleanJobs.reduce((s, j) => s + j.mongoPending, 0)} 待清洗` },
        {
          key: "clean",
          label: "清洗作业",
          status: cleanJobs.some(j => j.status === "failed") ? "error" : "ok",
          value: `${cleanJobs.filter(j => j.status === "running").length} 进行中`
        },
        { key: "mysql", label: "MySQL", status: "ok", value: "今日 +5120" }
      ],
      trend: Array.from({ length: 12 }).map((_, i) => {
        const t = dayjs().subtract(11 - i, "hour").format("HH:00");
        return {
          time: t,
          crawl: 800 + Math.round(Math.random() * 900),
          clean: 700 + Math.round(Math.random() * 800),
          mysql: 650 + Math.round(Math.random() * 750)
        };
      }),
      failedTasks: tasks
        .filter(t => t.status === "failed")
        .map(t => ({
          id: t.id,
          name: t.name,
          sourceName: t.sourceName,
          failedAt: t.lastRunAt || now(),
          reason: "目标站点拒绝或字段解析异常"
        }))
    };
    return delay(overview);
  },

  async getScreenMetrics() {
    const labels = Array.from({ length: 12 }).map((_, i) => dayjs().subtract(11 - i, "minute").format("HH:mm"));
    const metrics: CrawlerDashboard.ScreenMetrics = {
      title: "JobsTrack 实时作战大屏",
      latency: sources.map(s => ({
        name: s.name.slice(0, 6),
        value: 80 + Math.round(Math.random() * 420)
      })),
      scheduleHits: labels.map(time => ({ time, hits: 2 + Math.round(Math.random() * 12) })),
      queueDepth: labels.map(time => ({ time, depth: 120 + Math.round(Math.random() * 680) })),
      jobTracks: tasks.slice(0, 5).map((t, idx) => ({
        id: t.id,
        name: t.name,
        stage: ["抓取", "解析", "落 Mongo", "清洗", "入 MySQL"][idx % 5],
        progress: 35 + Math.round(Math.random() * 60),
        speed: `${(1.2 + Math.random() * 4).toFixed(1)}k/min`
      })),
      writeCompare: labels.map(time => ({
        time,
        mongo: 300 + Math.round(Math.random() * 500),
        mysql: 220 + Math.round(Math.random() * 420)
      })),
      nodeLoad: nodes.map(n => ({ name: n.name.replace("worker-", ""), cpu: n.cpu })),
      cleanFunnel: [
        { name: "采集", value: 12800 },
        { name: "校验", value: 11240 },
        { name: "清洗", value: 10480 },
        { name: "入库", value: 9860 }
      ],
      errorTop: [
        { name: "403拒绝", value: 36 },
        { name: "字段缺失", value: 22 },
        { name: "请求超时", value: 18 },
        { name: "类型错误", value: 11 },
        { name: "代理失效", value: 7 }
      ]
    };
    return delay(metrics);
  },

  async getSources(params: CrawlerSource.ReqParams) {
    let list = [...sources];
    if (params.name) list = list.filter(i => i.name.includes(params.name!));
    if (params.type) list = list.filter(i => i.type === params.type);
    if (params.status) list = list.filter(i => i.status === params.status);
    return delay(paginate(list, params));
  },

  async saveSource(payload: Partial<CrawlerSource.Item> & { name: string; type: CrawlerSource.SourceType; url: string }) {
    if (payload.id) {
      const idx = sources.findIndex(s => s.id === payload.id);
      if (idx >= 0) sources[idx] = { ...sources[idx], ...payload } as CrawlerSource.Item;
      return delay(sources[idx]);
    }
    const item: CrawlerSource.Item = {
      id: `src_${Date.now()}`,
      name: payload.name,
      type: payload.type,
      url: payload.url,
      headers: payload.headers,
      status: payload.status || "inactive",
      cronHint: payload.cronHint,
      description: payload.description,
      createdAt: now()
    };
    sources.unshift(item);
    pushLog({ level: "info", module: "task", message: `新增数据源「${item.name}」` });
    return delay(item);
  },

  async deleteSource(id: string) {
    const idx = sources.findIndex(s => s.id === id);
    if (idx >= 0) sources.splice(idx, 1);
    return delay(true);
  },

  async probeSource(id: string) {
    const item = sources.find(s => s.id === id);
    if (item) {
      item.lastProbeAt = now();
      item.status = item.status === "error" ? "active" : item.status;
      pushLog({ level: "info", module: "task", message: `探测数据源「${item.name}」成功`, refId: id });
    }
    return delay(item);
  },

  async getTasks(params: CrawlerTask.ReqParams) {
    let list = [...tasks];
    if (params.name) list = list.filter(i => i.name.includes(params.name!));
    if (params.status) list = list.filter(i => i.status === params.status);
    if (params.mode) list = list.filter(i => i.mode === params.mode);
    return delay(paginate(list, params));
  },

  async getTaskDetail(id: string) {
    const task = tasks.find(t => t.id === id);
    if (!task) return Promise.reject({ code: 404, msg: "任务不存在", data: null });
    const detail: CrawlerTask.Detail = {
      ...task,
      params: {
        timeoutMs: 15000,
        retry: 3,
        proxyPool: "default",
        writeCollection: `crawl_raw.${task.sourceId.replace("src_", "")}`
      },
      recentRuns: [
        {
          id: "run_1",
          taskId: id,
          startedAt: ago(8),
          finishedAt: ago(7),
          status: task.status === "failed" ? "failed" : "success",
          mongoWritten: 420,
          message: task.status === "failed" ? "HTTP 403" : "OK"
        },
        {
          id: "run_2",
          taskId: id,
          startedAt: ago(130),
          finishedAt: ago(128),
          status: "success",
          mongoWritten: 510,
          message: "OK"
        },
        {
          id: "run_3",
          taskId: id,
          startedAt: ago(260),
          finishedAt: ago(257),
          status: "success",
          mongoWritten: 388,
          message: "OK"
        }
      ]
    };
    return delay(detail);
  },

  async saveTask(payload: Partial<CrawlerTask.Item> & { name: string; sourceId: string }) {
    const source = sources.find(s => s.id === payload.sourceId);
    if (payload.id) {
      const idx = tasks.findIndex(t => t.id === payload.id);
      if (idx >= 0) {
        tasks[idx] = {
          ...tasks[idx],
          ...payload,
          sourceName: source?.name || tasks[idx].sourceName
        } as CrawlerTask.Item;
        return delay(tasks[idx]);
      }
    }
    const item: CrawlerTask.Item = {
      id: `task_${Date.now()}`,
      name: payload.name,
      sourceId: payload.sourceId,
      sourceName: source?.name || "",
      mode: payload.mode || "manual",
      cron: payload.cron,
      concurrency: payload.concurrency ?? 2,
      priority: payload.priority ?? 5,
      status: "idle",
      mongoCount: 0,
      successRate: 100,
      createdAt: now()
    };
    tasks.unshift(item);
    pushLog({ level: "info", module: "task", message: `创建任务「${item.name}」`, refId: item.id });
    return delay(item);
  },

  async deleteTask(id: string) {
    const idx = tasks.findIndex(t => t.id === id);
    if (idx >= 0) tasks.splice(idx, 1);
    return delay(true);
  },

  async runTask(id: string) {
    const task = tasks.find(t => t.id === id);
    if (!task) return Promise.reject({ code: 404, msg: "任务不存在", data: null });
    task.status = "running";
    task.lastRunAt = now();
    task.mongoCount += 120;
    pushLog({ level: "info", module: "task", message: `手动触发任务「${task.name}」`, refId: id });
    setTimeout(() => {
      if (task.status === "running") {
        task.status = "success";
        pushLog({
          level: "info",
          module: "mongo",
          message: `任务「${task.name}」完成，写入 MongoDB 120 条`,
          refId: id
        });
      }
    }, 2500);
    return delay(task);
  },

  async stopTask(id: string) {
    const task = tasks.find(t => t.id === id);
    if (task) {
      task.status = "paused";
      pushLog({ level: "warn", module: "task", message: `暂停任务「${task.name}」`, refId: id });
    }
    return delay(task);
  },

  async getSchedules(params: CrawlerSchedule.ReqParams) {
    let list = [...schedules];
    if (params.name) list = list.filter(i => i.name.includes(params.name!));
    if (params.enabled !== "" && params.enabled !== undefined && params.enabled !== null) {
      list = list.filter(i => i.enabled === Boolean(params.enabled));
    }
    return delay(paginate(list, params));
  },

  async saveSchedule(
    payload: Partial<CrawlerSchedule.Item> & { name: string; taskId: string; cronExpr: string }
  ) {
    const task = tasks.find(t => t.id === payload.taskId);
    if (payload.id) {
      const idx = schedules.findIndex(s => s.id === payload.id);
      if (idx >= 0) {
        schedules[idx] = {
          ...schedules[idx],
          ...payload,
          taskName: task?.name || schedules[idx].taskName
        } as CrawlerSchedule.Item;
        return delay(schedules[idx]);
      }
    }
    const item: CrawlerSchedule.Item = {
      id: `sch_${Date.now()}`,
      name: payload.name,
      taskId: payload.taskId,
      taskName: task?.name || "",
      cronExpr: payload.cronExpr,
      enabled: payload.enabled ?? true,
      timezone: payload.timezone || "Asia/Shanghai",
      lastStatus: "pending",
      nextRunAt: later(30),
      createdAt: now()
    };
    schedules.unshift(item);
    pushLog({ level: "info", module: "schedule", message: `创建调度「${item.name}」`, refId: item.id });
    return delay(item);
  },

  async deleteSchedule(id: string) {
    const idx = schedules.findIndex(s => s.id === id);
    if (idx >= 0) schedules.splice(idx, 1);
    return delay(true);
  },

  async toggleSchedule(id: string, enabled: boolean) {
    const item = schedules.find(s => s.id === id);
    if (item) {
      item.enabled = enabled;
      pushLog({
        level: "info",
        module: "schedule",
        message: `${enabled ? "启用" : "停用"}调度「${item.name}」`,
        refId: id
      });
    }
    return delay(item);
  },

  async triggerSchedule(id: string) {
    const item = schedules.find(s => s.id === id);
    if (!item) return Promise.reject({ code: 404, msg: "调度不存在", data: null });
    item.lastRunAt = now();
    item.lastStatus = "success";
    item.nextRunAt = later(30);
    const task = tasks.find(t => t.id === item.taskId);
    if (task) {
      task.status = "running";
      task.lastRunAt = now();
      task.mongoCount += 80;
    }
    pushLog({ level: "info", module: "schedule", message: `立即执行调度「${item.name}」`, refId: id });
    return delay(item);
  },

  async getMongoDocs(params: CrawlerMongo.ReqParams) {
    let list = [...mongoDocs];
    if (params.sourceId) list = list.filter(i => i.sourceId === params.sourceId);
    if (params.keyword) {
      const kw = params.keyword.toLowerCase();
      list = list.filter(i => JSON.stringify(i.rawJson).toLowerCase().includes(kw) || i.taskName.includes(params.keyword!));
    }
    return delay(paginate(list, params));
  },

  async getCleanJobs(params: CrawlerClean.ReqParams) {
    let list = [...cleanJobs];
    if (params.name) list = list.filter(i => i.name.includes(params.name!));
    if (params.status) list = list.filter(i => i.status === params.status);
    return delay(paginate(list, params));
  },

  async runCleanJob(id: string) {
    const job = cleanJobs.find(j => j.id === id);
    if (!job) return Promise.reject({ code: 404, msg: "作业不存在", data: null });
    job.status = "running";
    job.progress = Math.min(100, job.progress + 20);
    job.lastRunAt = now();
    if (job.progress >= 100) {
      job.status = "success";
      job.mongoPending = Math.max(0, job.mongoPending - 200);
      job.mysqlWritten += 200;
    }
    pushLog({ level: "info", module: "clean", message: `触发清洗作业「${job.name}」`, refId: id });
    return delay(job);
  },

  async getSchemas(params: CrawlerSchema.ReqParams) {
    let list = [...schemaFields];
    if (params.sourceId) list = list.filter(i => i.sourceId === params.sourceId);
    if (params.keyword) {
      const kw = params.keyword;
      list = list.filter(
        i =>
          i.sourceField.includes(kw) ||
          i.mongoPath.includes(kw) ||
          i.mysqlColumn.includes(kw) ||
          i.mysqlTable.includes(kw)
      );
    }
    return delay(paginate(list, params));
  },

  async getMysqlTables() {
    return delay(mysqlTables);
  },

  async getMysqlRows(params: CrawlerMysql.ReqParams) {
    const table = params.table || mysqlTables[0]?.name;
    let list = [...(mysqlRows[table] || [])];
    if (params.keyword) {
      const kw = params.keyword.toLowerCase();
      list = list.filter(row => JSON.stringify(row).toLowerCase().includes(kw));
    }
    return delay({ ...paginate(list, params), table, columns: mysqlTables.find(t => t.name === table)?.columns || [] });
  },

  async getNodes(params: CrawlerNode.ReqParams) {
    let list = [...nodes];
    if (params.name) list = list.filter(i => i.name.includes(params.name!));
    if (params.status) list = list.filter(i => i.status === params.status);
    return delay(paginate(list, params));
  },

  async getLogs(params: CrawlerLog.ReqParams) {
    let list = [...logs];
    if (params.level) list = list.filter(i => i.level === params.level);
    if (params.module) list = list.filter(i => i.module === params.module);
    if (params.keyword) list = list.filter(i => i.message.includes(params.keyword!));
    return delay(paginate(list, params));
  },

  getSourceOptions() {
    return sources.map(s => ({ label: s.name, value: s.id }));
  },

  getTaskOptions() {
    return tasks.map(t => ({ label: t.name, value: t.id }));
  }
};
