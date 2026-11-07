<template>
  <div class="clean-page">
    <ProTable ref="proTable" :columns="columns" :request-api="getCleanJobListApi">
      <template #status="scope">
        <el-tag :type="statusTag[scope.row.status]">{{ statusLabel[scope.row.status] }}</el-tag>
      </template>
      <template #progress="scope">
        <el-progress :percentage="scope.row.progress" :status="scope.row.status === 'failed' ? 'exception' : undefined" />
      </template>
      <template #operation="scope">
        <el-button type="primary" link @click="openMapping(scope.row)">字段映射</el-button>
        <el-button type="success" link @click="run(scope.row)">执行清洗</el-button>
      </template>
    </ProTable>

    <el-drawer v-model="visible" title="清洗字段映射 · Mongo → MySQL" size="720px">
      <el-alert
        class="mb12"
        :title="current ? `${current.name}（${current.sourceName}）` : ''"
        type="success"
        :closable="false"
      />
      <el-table :data="current?.mappings || []" border>
        <el-table-column prop="sourceField" label="源字段" min-width="120" />
        <el-table-column prop="mongoPath" label="Mongo Path" min-width="130" />
        <el-table-column prop="cleanRule" label="清洗规则" min-width="140" />
        <el-table-column prop="mysqlTable" label="MySQL 表" width="130" />
        <el-table-column prop="mysqlColumn" label="列" width="120" />
        <el-table-column prop="mysqlType" label="类型" width="120" />
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup lang="tsx" name="pipelineClean">
import { ElMessage } from "element-plus";
import { reactive, ref } from "vue";

import { CrawlerClean } from "@/api/interface/crawler";
import { getCleanJobListApi, runCleanJobApi } from "@/api/modules/crawler";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";

const proTable = ref<ProTableInstance>();
const visible = ref(false);
const current = ref<CrawlerClean.Item>();

const statusLabel: Record<string, string> = {
  idle: "空闲",
  running: "运行中",
  success: "成功",
  failed: "失败"
};
const statusTag: Record<string, any> = {
  idle: "info",
  running: "warning",
  success: "success",
  failed: "danger"
};

const columns = reactive<ColumnProps<CrawlerClean.Item>[]>([
  { type: "index", label: "#", width: 55 },
  { prop: "name", label: "作业", search: { el: "input" }, minWidth: 140 },
  { prop: "sourceName", label: "数据源", minWidth: 120 },
  {
    prop: "status",
    label: "状态",
    width: 100,
    enum: Object.entries(statusLabel).map(([value, label]) => ({ label, value })),
    search: { el: "select" }
  },
  { prop: "progress", label: "进度", minWidth: 160 },
  { prop: "successRate", label: "成功率%", width: 100 },
  { prop: "mongoPending", label: "Mongo 待清洗", width: 120 },
  { prop: "mysqlWritten", label: "MySQL 已写入", width: 120 },
  { prop: "lastRunAt", label: "最近执行", width: 170 },
  { prop: "operation", label: "操作", fixed: "right", width: 180 }
]);

const openMapping = (row: CrawlerClean.Item) => {
  current.value = row;
  visible.value = true;
};

const run = async (row: CrawlerClean.Item) => {
  await runCleanJobApi(row.id);
  ElMessage.success(`已触发清洗「${row.name}」`);
  proTable.value?.getTableList();
};
</script>

<style scoped lang="scss">
.mb12 {
  margin-bottom: 12px;
}
</style>
