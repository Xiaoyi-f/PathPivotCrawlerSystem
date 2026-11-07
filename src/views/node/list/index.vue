<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :request-api="getNodeListApi">
      <template #status="scope">
        <el-tag :type="statusTag[scope.row.status]">{{ statusLabel[scope.row.status] }}</el-tag>
      </template>
      <template #cpu="scope">
        <el-progress :percentage="scope.row.cpu" :status="scope.row.cpu > 80 ? 'exception' : undefined" />
      </template>
      <template #memory="scope">
        <el-progress :percentage="scope.row.memory" :color="scope.row.memory > 80 ? '#ef4444' : '#00C2B8'" />
      </template>
    </ProTable>
  </div>
</template>

<script setup lang="tsx" name="nodeList">
import { reactive, ref } from "vue";

import { CrawlerNode } from "@/api/interface/crawler";
import { getNodeListApi } from "@/api/modules/crawler";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";

const proTable = ref<ProTableInstance>();
const statusLabel: Record<string, string> = { online: "在线", offline: "离线", busy: "繁忙" };
const statusTag: Record<string, any> = { online: "success", offline: "info", busy: "warning" };

const columns = reactive<ColumnProps<CrawlerNode.Item>[]>([
  { type: "index", label: "#", width: 55 },
  { prop: "name", label: "节点", search: { el: "input" }, minWidth: 160 },
  { prop: "host", label: "主机", width: 130 },
  {
    prop: "status",
    label: "状态",
    width: 100,
    enum: Object.entries(statusLabel).map(([value, label]) => ({ label, value })),
    search: { el: "select" }
  },
  { prop: "cpu", label: "CPU", minWidth: 140 },
  { prop: "memory", label: "内存", minWidth: 140 },
  { prop: "activeTasks", label: "活跃任务", width: 100 },
  { prop: "version", label: "版本", width: 100 },
  { prop: "lastHeartbeat", label: "最近心跳", width: 170 }
]);
</script>
