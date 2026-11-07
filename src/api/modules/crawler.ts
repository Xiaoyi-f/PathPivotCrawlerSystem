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
import { crawlerStore } from "@/mock/crawlerStore";

export const getDashboardOverviewApi = () => crawlerStore.getOverview();
export const getScreenMetricsApi = () => crawlerStore.getScreenMetrics();

export const getSourceListApi = (params: CrawlerSource.ReqParams) => crawlerStore.getSources(params);
export const saveSourceApi = (params: Partial<CrawlerSource.Item> & { name: string; type: CrawlerSource.SourceType; url: string }) =>
  crawlerStore.saveSource(params);
export const deleteSourceApi = (id: string) => crawlerStore.deleteSource(id);
export const probeSourceApi = (id: string) => crawlerStore.probeSource(id);

export const getTaskListApi = (params: CrawlerTask.ReqParams) => crawlerStore.getTasks(params);
export const getTaskDetailApi = (id: string) => crawlerStore.getTaskDetail(id);
export const saveTaskApi = (params: Partial<CrawlerTask.Item> & { name: string; sourceId: string }) => crawlerStore.saveTask(params);
export const deleteTaskApi = (id: string) => crawlerStore.deleteTask(id);
export const runTaskApi = (id: string) => crawlerStore.runTask(id);
export const stopTaskApi = (id: string) => crawlerStore.stopTask(id);

export const getScheduleListApi = (params: CrawlerSchedule.ReqParams) => crawlerStore.getSchedules(params);
export const saveScheduleApi = (
  params: Partial<CrawlerSchedule.Item> & { name: string; taskId: string; cronExpr: string }
) => crawlerStore.saveSchedule(params);
export const deleteScheduleApi = (id: string) => crawlerStore.deleteSchedule(id);
export const toggleScheduleApi = (id: string, enabled: boolean) => crawlerStore.toggleSchedule(id, enabled);
export const triggerScheduleApi = (id: string) => crawlerStore.triggerSchedule(id);

export const getMongoDocListApi = (params: CrawlerMongo.ReqParams) => crawlerStore.getMongoDocs(params);
export const getCleanJobListApi = (params: CrawlerClean.ReqParams) => crawlerStore.getCleanJobs(params);
export const runCleanJobApi = (id: string) => crawlerStore.runCleanJob(id);
export const getSchemaListApi = (params: CrawlerSchema.ReqParams) => crawlerStore.getSchemas(params);
export const getMysqlTablesApi = () => crawlerStore.getMysqlTables();
export const getMysqlRowsApi = (params: CrawlerMysql.ReqParams) => crawlerStore.getMysqlRows(params);
export const getNodeListApi = (params: CrawlerNode.ReqParams) => crawlerStore.getNodes(params);
export const getLogListApi = (params: CrawlerLog.ReqParams) => crawlerStore.getLogs(params);

export const getSourceOptionsApi = () =>
  Promise.resolve({ code: 200, data: crawlerStore.getSourceOptions(), msg: "成功" });
export const getTaskOptionsApi = () => Promise.resolve({ code: 200, data: crawlerStore.getTaskOptions(), msg: "成功" });

export type { CrawlerDashboard };
