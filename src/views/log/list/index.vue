<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :request-api="getLogListApi">
      <template #level="scope">
        <el-tag :type="levelTag[scope.row.level]">{{ scope.row.level.toUpperCase() }}</el-tag>
      </template>
      <template #module="scope">
        <el-tag effect="plain">{{ moduleLabel[scope.row.module] }}</el-tag>
      </template>
    </ProTable>
  </div>
</template>

<script setup lang="tsx" name="logList">
import { reactive, ref } from "vue";

import { CrawlerLog } from "@/api/interface/crawler";
import { getLogListApi } from "@/api/modules/crawler";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";

const proTable = ref<ProTableInstance>();
const levelTag: Record<string, any> = { info: "info", warn: "warning", error: "danger" };
const moduleLabel: Record<string, string> = {
  task: "任务",
  schedule: "调度",
  clean: "清洗",
  mongo: "Mongo",
  mysql: "MySQL",
  node: "节点"
};

const columns = reactive<ColumnProps<CrawlerLog.Item>[]>([
  { type: "index", label: "#", width: 55 },
  {
    prop: "level",
    label: "级别",
    width: 100,
    enum: [
      { label: "INFO", value: "info" },
      { label: "WARN", value: "warn" },
      { label: "ERROR", value: "error" }
    ],
    search: { el: "select" }
  },
  {
    prop: "module",
    label: "模块",
    width: 110,
    enum: Object.entries(moduleLabel).map(([value, label]) => ({ label, value })),
    search: { el: "select" }
  },
  { prop: "message", label: "内容", minWidth: 320, search: { el: "input", key: "keyword" } },
  { prop: "refId", label: "关联 ID", width: 160 },
  { prop: "createdAt", label: "时间", width: 180 }
]);
</script>
