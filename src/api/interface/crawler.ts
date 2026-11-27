import { ReqPage } from "./index";

/** 数据源 */
export namespace CrawlerSource {
  export type SourceType = "web" | "api" | "file";
  export type SourceStatus = "active" | "inactive" | "error";

  export interface Item {
    id: string;
    name: string;
    type: SourceType;
    url: string;
    headers?: Record<string, string>;
    status: SourceStatus;
    cronHint?: string;
    description?: string;
    lastProbeAt?: string;
    createdAt: string;
  }

  export interface ReqParams extends ReqPage {
    name?: string;
    type?: SourceType | "";
    status?: SourceStatus | "";
  }
}

/** 爬虫任务 */
export namespace CrawlerTask {
  export type TaskMode = "manual" | "auto";
  export type TaskStatus = "idle" | "running" | "paused" | "failed" | "success";

  export interface Item {
    id: string;
    name: string;
    sourceId: string;
    sourceName: string;
    mode: TaskMode;
    cron?: string;
    concurrency: number;
    priority: number;
    status: TaskStatus;
    lastRunAt?: string;
    nextRunAt?: string;
    mongoCount: number;
    successRate: number;
    createdAt: string;
  }

  export interface RunRecord {
    id: string;
    taskId: string;
    startedAt: string;
    finishedAt?: string;
    status: "running" | "success" | "failed";
    mongoWritten: number;
    message?: string;
  }

  export interface Detail extends Item {
    params: Record<string, any>;
    recentRuns: RunRecord[];
  }

  export interface ReqParams extends ReqPage {
    name?: string;
    status?: TaskStatus | "";
    mode?: TaskMode | "";
  }
}

/** 定时抓取任务 */
export namespace CrawlerSchedule {
  export type LastStatus = "success" | "failed" | "pending" | "skipped";

  export interface Item {
    id: string;
    name: string;
    source_key: string;
    source_name: string;
    keyword: string;
    city?: string | null;
    page: number;
    limit: number;
    cron_expr: string;
    enabled: boolean;
    last_status: LastStatus;
    last_run_at?: string | null;
    next_run_at?: string | null;
    last_error?: string | null;
    last_count?: number;
    created_at: string;
  }

  export interface ReqParams extends ReqPage {
    name?: string;
    source_key?: string;
    enabled?: boolean | "";
  }
}

/** Mongo 原始文档 */
export namespace CrawlerMongo {
  export interface FieldNode {
    path: string;
    type: string;
    sample?: string;
    children?: FieldNode[];
  }

  export interface Doc {
    id: string;
    sourceId: string;
    sourceName: string;
    taskId: string;
    taskName: string;
    crawledAt: string;
    rawJson: Record<string, any>;
    fields: FieldNode[];
  }

  export interface ReqParams extends ReqPage {
    sourceId?: string;
    keyword?: string;
  }
}

/** 清洗作业 */
export namespace CrawlerClean {
  export type CleanStatus = "idle" | "running" | "success" | "failed";

  export interface Mapping {
    sourceField: string;
    mongoPath: string;
    cleanRule: string;
    mysqlTable: string;
    mysqlColumn: string;
    mysqlType: string;
  }

  export interface Item {
    id: string;
    name: string;
    sourceId: string;
    sourceName: string;
    status: CleanStatus;
    progress: number;
    successRate: number;
    mongoPending: number;
    mysqlWritten: number;
    mappings: Mapping[];
    lastRunAt?: string;
    createdAt: string;
  }

  export interface ReqParams extends ReqPage {
    name?: string;
    status?: CleanStatus | "";
  }
}

/** 字段字典 */
export namespace CrawlerSchema {
  export interface Item {
    id: string;
    sourceId: string;
    sourceName: string;
    sourceField: string;
    mongoPath: string;
    cleanRule: string;
    mysqlTable: string;
    mysqlColumn: string;
    mysqlType: string;
    required: boolean;
    description?: string;
  }

  export interface ReqParams extends ReqPage {
    sourceId?: string;
    keyword?: string;
  }
}

/** MySQL 结构化数据 */
export namespace CrawlerMysql {
  export interface Column {
    name: string;
    type: string;
    comment?: string;
  }

  export interface TableMeta {
    name: string;
    comment: string;
    rowCount: number;
    columns: Column[];
  }

  /** 表数据分页查询结果（后端 /api/mysql/rows 返回） */
  export interface RowsResult {
    list: Record<string, any>[];
    total: number;
    columns: Column[];
  }

  export interface ReqParams extends ReqPage {
    table?: string;
    keyword?: string;
    source?: string;
  }
}

/** Worker 节点 */
export namespace CrawlerNode {
  export type NodeStatus = "online" | "offline" | "busy";

  export interface Item {
    id: string;
    name: string;
    host: string;
    status: NodeStatus;
    cpu: number;
    memory: number;
    activeTasks: number;
    lastHeartbeat: string;
    version: string;
  }

  export interface ReqParams extends ReqPage {
    status?: NodeStatus | "";
    name?: string;
  }
}

/** 运行日志 */
export namespace CrawlerLog {
  export type LogLevel = "info" | "warn" | "error";
  export type LogModule = "task" | "schedule" | "clean" | "mongo" | "mysql" | "node";

  export interface Item {
    id: string;
    level: LogLevel;
    module: LogModule;
    message: string;
    refId?: string;
    createdAt: string;
  }

  export interface ReqParams extends ReqPage {
    level?: LogLevel | "";
    module?: LogModule | "";
    keyword?: string;
  }
}

/** 站内消息 */
export namespace CrawlerMessage {
  export type MsgType = "alarm" | "schedule" | "system";

  export interface Item {
    id: string;
    type: MsgType;
    title: string;
    content?: string;
    time: string;
    read: boolean;
  }

  export interface ListResult {
    list: Item[];
    unread: number;
  }

  export interface ReadResult {
    changed: boolean;
    unread: number;
  }
}

/** 总览仪表盘 */
export namespace CrawlerDashboard {
  export interface Kpi {
    todayCrawl: number;
    runningTasks: number;
    mongoBacklog: number;
    cleanSuccessRate: number;
    mysqlIngest: number;
    onlineNodes: number;
  }

  export interface PipelineNode {
    key: string;
    label: string;
    status: "ok" | "warn" | "error";
    value: string;
  }

  export interface TrendPoint {
    time: string;
    crawl: number;
    clean: number;
    mysql: number;
  }

  export interface FailedTask {
    id: string;
    name: string;
    sourceName: string;
    failedAt: string;
    reason: string;
  }

  export interface Overview {
    kpi: Kpi;
    pipeline: PipelineNode[];
    trend: TrendPoint[];
    failedTasks: FailedTask[];
  }

  export interface ScreenMetrics {
    title: string;
    /** 源响应延迟 ms（大屏专属，不与总览 KPI 重复） */
    latency: { name: string; value: number }[];
    /** 调度触发次数 */
    scheduleHits: { time: string; hits: number }[];
    /** 队列深度 */
    queueDepth: { time: string; depth: number }[];
    /** 实时作业轨道 */
    jobTracks: { id: string; name: string; stage: string; progress: number; speed: string }[];
    /** Mongo 写入 vs MySQL 入库 */
    writeCompare: { time: string; mongo: number; mysql: number }[];
    /** Worker 负载 */
    nodeLoad: { name: string; cpu: number }[];
    /** 清洗漏斗 */
    cleanFunnel: { name: string; value: number }[];
    /** 错误类型 Top */
    errorTop: { name: string; value: number }[];
  }
}

/** 后端真实接口类型（FastAPI PathPivot CrawlerBackend） */
export namespace Backend {
  /** 统一响应结构 ApiResponse{code, message, data}，code=0 成功 */
  export interface ApiResponse<T = any> {
    code: number;
    message: string;
    data: T;
  }

  /** 内置数据源（7 个招聘平台） */
  export interface Source {
    key: string;
    name: string;
    type: string;
    site_type: string;
    base_url: string | null;
    description: string;
    login_supported: boolean;
    login_required: boolean;
    login_url: string | null;
    cookie_import_supported: boolean;
    has_login_state: boolean;
    /** 已单独走 CDP 真浏览器通道（如 BOSS），不参与普通采集下拉框 */
    cdp_only?: boolean;
  }

  /** 触发爬取的请求参数 */
  export interface CrawlParams {
    source_key: string;
    keyword: string;
    city?: string;
    page?: number;
    limit?: number;
  }

  /** BOSS 一键启动（CDP 真浏览器通道）请求参数 */
  export interface BossCdpParams {
    keyword: string;
    city?: string;
    limit?: number;
  }

  /** 标准 JD（后端清洗/归一化后的结构） */
  export interface Jd {
    source: string;
    source_name: string;
    source_url: string | null;
    company_name: string | null;
    job_title: string;
    salary: string | null;
    city: string | null;
    experience: string | null;
    education: string | null;
    job_tags: string[];
    job_desc: string | null;
    job_requirements: string | null;
    skills: string[];
    published_at: string | null;
    crawled_at: string;
  }

  /** 清洗导出请求参数 */
  export interface CleanParams {
    source_key?: string;
    filename?: string;
  }

  /** 采集失败原因（后端结构化回传，供精准提示与登录引导） */
  export interface CrawlError {
    code: string;
    reason: string;
    /** 是否可通过重新登录 / 导入 Cookie 解决 */
    recoverable: boolean;
  }

  /** 单次爬取的返回结果（统计 + JD 列表） */
  export interface CrawlResult {
    source: string;
    keyword: string;
    count: number;
    /** 采集状态：ok 有数据 / failed 失败 / empty 无匹配 */
    status: "ok" | "failed" | "empty";
    /** 失败原因，status 为 failed / empty 时有值 */
    error?: CrawlError | null;
    raw_file: string;
    mongo_inserted: number;
    items: Jd[];
  }

  /** 清洗导出的返回结果 */
  export interface CleanResult {
    total: number;
    csv: string;
    json: string;
    /** 清洗后写入 MySQL 的落库统计 */
    mysql: {
      inserted: number;
      skipped: number;
      total: number;
    };
    /** 兼容字段：本次新插入条数（= mysql.inserted） */
    mysql_inserted: number;
    /** 清洗数据来源：mongodb（权威）或 local_raw（MongoDB 不可用时兜底） */
    data_source: "mongodb" | "local_raw";
    /** 清洗前读到的原始数据条数 */
    raw_total: number;
    /** 后端净化后的文件名（不含扩展名），下载时以此为准 */
    filename?: string;
  }

  /** 数据源登录请求参数（后端弹浏览器窗口让用户现场手动登录） */
  export interface LoginParams {
    source_key: string;
    login_url?: string;
    check_selector?: string;
    timeout?: number;
  }

  /** 发起登录后返回的会话标识（两段式：登录 -> 确认/取消） */
  export interface LoginStartResult {
    session_id: string;
    source_key: string;
  }

  /** 确认/取消登录请求参数 */
  export interface LoginConfirmParams {
    session_id: string;
  }

  /** 确认登录结果 */
  export interface LoginResult {
    storage_state: string;
  }

  /** 导入 Cookie 请求参数（浏览器扩展导出的 Cookie JSON 数组） */
  export interface CookieImportParams {
    source_key: string;
    cookies: Array<Record<string, any>>;
  }

  /** 导入 Cookie 结果 */
  export interface CookieImportResult {
    count: number;
    storage_state: string;
  }

  /** 登录态查询结果（key -> 是否已保存登录态） */
  export type LoginStatus = Record<string, boolean>;
}
