import {
  Backend,
  CrawlerClean,
  CrawlerDashboard,
  CrawlerLog,
  CrawlerMessage,
  CrawlerMongo,
  CrawlerMysql,
  CrawlerNode,
  CrawlerSchedule,
  CrawlerSchema,
  CrawlerSource,
  CrawlerTask
} from "@/api/interface/crawler";
import http from "@/api/index";
import { crawlerStore } from "@/mock/crawlerStore";

export const getDashboardOverviewApi = () => crawlerStore.getOverview();
export const getScreenMetricsApi = () => crawlerStore.getScreenMetrics();

export const getSourceListApi = (params: CrawlerSource.ReqParams) => crawlerStore.getSources(params);
export const saveSourceApi = (
  params: Partial<CrawlerSource.Item> & { name: string; type: CrawlerSource.SourceType; url: string }
) => crawlerStore.saveSource(params);
export const deleteSourceApi = (id: string) => crawlerStore.deleteSource(id);
export const probeSourceApi = (id: string) => crawlerStore.probeSource(id);

export const getTaskListApi = (params: CrawlerTask.ReqParams) => crawlerStore.getTasks(params);
export const getTaskDetailApi = (id: string) => crawlerStore.getTaskDetail(id);
export const saveTaskApi = (params: Partial<CrawlerTask.Item> & { name: string; sourceId: string }) =>
  crawlerStore.saveTask(params);
export const deleteTaskApi = (id: string) => crawlerStore.deleteTask(id);
export const runTaskApi = (id: string) => crawlerStore.runTask(id);
export const stopTaskApi = (id: string) => crawlerStore.stopTask(id);

export const getScheduleListApi = (params: CrawlerSchedule.ReqParams) =>
  http.get<{ list: CrawlerSchedule.Item[]; total: number }>("/schedules", params);
export const saveScheduleApi = (params: Partial<CrawlerSchedule.Item>) =>
  http.post<{ item: CrawlerSchedule.Item }>("/schedules", params);
export const deleteScheduleApi = (id: string) => http.delete(`/schedules/${id}`);
export const toggleScheduleApi = (id: string, enabled: boolean) =>
  http.post<{ item: CrawlerSchedule.Item }>(`/schedules/${id}/toggle`, { enabled });
export const triggerScheduleApi = (id: string) => http.post<{ triggered: boolean }>(`/schedules/${id}/trigger`);

export const getMongoDocListApi = (params: CrawlerMongo.ReqParams) => crawlerStore.getMongoDocs(params);
export const getCleanJobListApi = (params: CrawlerClean.ReqParams) => crawlerStore.getCleanJobs(params);
export const runCleanJobApi = (id: string) => crawlerStore.runCleanJob(id);
export const getSchemaListApi = (params: CrawlerSchema.ReqParams) => crawlerStore.getSchemas(params);
export const getNodeListApi = (params: CrawlerNode.ReqParams) => crawlerStore.getNodes(params);
export const getLogListApi = (params: CrawlerLog.ReqParams) => crawlerStore.getLogs(params);

export const getSourceOptionsApi = () => Promise.resolve({ code: 200, data: crawlerStore.getSourceOptions(), msg: "成功" });
export const getTaskOptionsApi = () => Promise.resolve({ code: 200, data: crawlerStore.getTaskOptions(), msg: "成功" });

export type { CrawlerDashboard };

// ---------------------------------------------------------------------------
// 真实后端接口（PathPivot CrawlerBackend，最小闭环联调）
// 前端 http 封装 baseURL = /api，代理指向本地 8000，后端路由 prefix = /api
// ---------------------------------------------------------------------------

/** 列出 7 个内置招聘平台数据源 */
export const getBackendSourcesApi = () => http.get<Backend.Source[]>("/sources");

/** 触发一次 JD 爬取（关闭全屏 loading，页面用自身 crawling 状态展示加载）
 *  单独放宽超时：Playwright 型平台（智联/前程无忧）需并发补抓详情，单次约 40~60s，默认 30s 会误报超时 */
export const crawlJdApi = (params: Backend.CrawlParams) =>
  http.post<Backend.CrawlResult>("/crawl", params, { loading: false, timeout: 180000 });

/** BOSS 一键启动（CDP 真浏览器通道）：连真实浏览器复用登录态，绕过 code=37 风控 */
export const bossCdpApi = (params: Backend.BossCdpParams) =>
  http.post<Backend.CrawlResult>("/crawl/boss-cdp", params, { loading: false, timeout: 180000 });

/** 执行清洗并导出 CSV/JSON（关闭全屏 loading，页面用自身 cleaning 状态展示加载） */
export const cleanJdApi = (params: Backend.CleanParams) =>
  http.post<Backend.CleanResult>("/clean", undefined, { params, loading: false });

/** 健康检查（关闭全屏 loading，供首页心跳轮询静默调用） */
export const healthApi = () => http.get<{ status: string }>("/health", undefined, { loading: false });

/**
 * 数据源登录（两段式第一步）：后端弹出一个有头浏览器窗口让用户手动登录，
 * 立即返回 session_id，随后由 confirmLoginApi / cancelLoginApi 决定保存还是取消
 */
export const loginSourceApi = (params: Backend.LoginParams) =>
  http.post<Backend.LoginStartResult>("/login", params, { loading: false });

/** 确认登录完成：后端抓取并保存登录态，关闭浏览器窗口 */
export const confirmLoginApi = (params: Backend.LoginConfirmParams) =>
  http.post<Backend.LoginResult>("/login/confirm", params, { loading: false });

/** 取消登录：关闭浏览器窗口，不保存登录态 */
export const cancelLoginApi = (params: Backend.LoginConfirmParams) =>
  http.post<null>("/login/cancel", params, { loading: false });

/** 查询各数据源登录态保存情况 */
export const getLoginStatusApi = () => http.get<Backend.LoginStatus>("/login/status");

/** 导入浏览器扩展导出的 Cookie，保存为登录态（绕开需弹窗登录的反爬平台） */
export const importCookieApi = (params: Backend.CookieImportParams) =>
  http.post<Backend.CookieImportResult>("/login/import-cookie", params, { loading: false });

/** 列出 MySQL 中清洗后的结构化数据表（含字段信息与行数） */
export const getMysqlTablesApi = () => http.get<CrawlerMysql.TableMeta[]>("/mysql/tables");

/** 分页查询清洗后表数据，支持关键字与数据源筛选 */
export const getMysqlRowsApi = (params: CrawlerMysql.ReqParams) => http.get<CrawlerMysql.RowsResult>("/mysql/rows", params);

/** 获取站内消息列表（含未读数） */
export const getMessagesApi = () => http.get<CrawlerMessage.ListResult>("/messages", undefined, { loading: false });

/** 标记单条消息已读 */
export const readMessageApi = (msgId: string) =>
  http.post<CrawlerMessage.ReadResult>("/messages/read", { msg_id: msgId }, { loading: false });

/** 一键标记全部消息已读 */
export const readAllMessagesApi = () => http.post<CrawlerMessage.ReadResult>("/messages/read-all", undefined, { loading: false });
