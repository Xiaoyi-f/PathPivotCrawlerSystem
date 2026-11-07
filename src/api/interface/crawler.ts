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

/** 定时调度 */
export namespace CrawlerSchedule {
  export type LastStatus = "success" | "failed" | "pending" | "skipped";

  export interface Item {
    id: string;
    name: string;
    taskId: string;
    taskName: string;
    cronExpr: string;
    enabled: boolean;
    timezone: string;
    lastStatus: LastStatus;
    lastRunAt?: string;
    nextRunAt?: string;
    createdAt: string;
  }

  export interface ReqParams extends ReqPage {
    name?: string;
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

  export interface ReqParams extends ReqPage {
    table?: string;
    keyword?: string;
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
