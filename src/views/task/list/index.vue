<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :request-api="getTaskListApi">
      <template #tableHeader>
        <el-button type="primary" :icon="CirclePlus" @click="openDrawer('新增')">新建任务</el-button>
      </template>
      <template #mode="scope">
        <el-tag :type="scope.row.mode === 'auto' ? 'success' : 'info'" effect="plain">
          {{ scope.row.mode === "auto" ? "自动" : "手动" }}
        </el-tag>
      </template>
      <template #cron="scope">
        <div v-if="scope.row.cron" class="cron-cell">
          <code>{{ scope.row.cron }}</code>
          <span>{{ describeCron(scope.row.cron) }}</span>
        </div>
        <span v-else class="cron-empty">—</span>
      </template>
      <template #status="scope">
        <el-tag :type="statusTag[scope.row.status]">{{ statusLabel[scope.row.status] }}</el-tag>
      </template>
      <template #operation="scope">
        <el-button type="primary" link @click="goDetail(scope.row)">详情</el-button>
        <el-button type="primary" link @click="run(scope.row)">执行</el-button>
        <el-button type="warning" link @click="stop(scope.row)">暂停</el-button>
        <el-button type="primary" link :icon="EditPen" @click="openDrawer('编辑', scope.row)">编辑</el-button>
        <el-button type="danger" link :icon="Delete" @click="remove(scope.row)">删除</el-button>
      </template>
    </ProTable>

    <el-drawer v-model="visible" :title="`${drawerTitle}任务`" size="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="数据源" prop="sourceId">
          <el-select v-model="form.sourceId" style="width: 100%" filterable>
            <el-option v-for="opt in sourceOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="模式" prop="mode">
          <el-radio-group v-model="form.mode">
            <el-radio value="auto">自动</el-radio>
            <el-radio value="manual">手动</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="form.mode === 'auto'" label="Cron">
          <CronField v-model="form.cron" />
        </el-form-item>
        <el-form-item label="并发数">
          <el-input-number v-model="form.concurrency" :min="1" :max="32" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-input-number v-model="form.priority" :min="1" :max="10" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="tsx" name="taskList">
import { CirclePlus, Delete, EditPen } from "@element-plus/icons-vue";
import { ElMessage, FormInstance, FormRules } from "element-plus";
import { onMounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { CrawlerTask } from "@/api/interface/crawler";
import {
  deleteTaskApi,
  getSourceOptionsApi,
  getTaskListApi,
  runTaskApi,
  saveTaskApi,
  stopTaskApi
} from "@/api/modules/crawler";
import CronField from "@/components/CronField/index.vue";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";
import { useHandleData } from "@/hooks/useHandleData";
import { describeCron } from "@/utils/cron";

const router = useRouter();
const proTable = ref<ProTableInstance>();
const visible = ref(false);
const drawerTitle = ref("新增");
const formRef = ref<FormInstance>();
const sourceOptions = ref<{ label: string; value: string }[]>([]);

const statusLabel: Record<string, string> = {
  idle: "空闲",
  running: "运行中",
  paused: "暂停",
  failed: "失败",
  success: "成功"
};
const statusTag: Record<string, any> = {
  idle: "info",
  running: "success",
  paused: "warning",
  failed: "danger",
  success: "primary"
};

const form = reactive<Partial<CrawlerTask.Item>>({
  name: "",
  sourceId: "",
  mode: "auto",
  cron: "0 0 * * * *",
  concurrency: 2,
  priority: 5
});

const rules: FormRules = {
  name: [{ required: true, message: "请输入任务名称", trigger: "blur" }],
  sourceId: [{ required: true, message: "请选择数据源", trigger: "change" }],
  mode: [{ required: true, message: "请选择模式", trigger: "change" }]
};

const columns = reactive<ColumnProps<CrawlerTask.Item>[]>([
  { type: "index", label: "#", width: 55 },
  { prop: "name", label: "任务", search: { el: "input" }, minWidth: 140 },
  { prop: "sourceName", label: "数据源", minWidth: 120 },
  {
    prop: "mode",
    label: "模式",
    width: 90,
    enum: [
      { label: "自动", value: "auto" },
      { label: "手动", value: "manual" }
    ],
    search: { el: "select" }
  },
  { prop: "cron", label: "Cron", minWidth: 180 },
  { prop: "concurrency", label: "并发", width: 80 },
  { prop: "priority", label: "优先级", width: 80 },
  {
    prop: "status",
    label: "状态",
    width: 100,
    enum: Object.entries(statusLabel).map(([value, label]) => ({ label, value })),
    search: { el: "select" }
  },
  { prop: "mongoCount", label: "Mongo 产出", width: 110 },
  { prop: "successRate", label: "成功率%", width: 100 },
  { prop: "lastRunAt", label: "最近执行", width: 170 },
  { prop: "nextRunAt", label: "下次执行", width: 170 },
  { prop: "operation", label: "操作", fixed: "right", width: 280 }
]);

onMounted(async () => {
  const { data } = await getSourceOptionsApi();
  sourceOptions.value = data;
});

const openDrawer = (title: string, row?: CrawlerTask.Item) => {
  drawerTitle.value = title;
  Object.assign(form, {
    id: undefined,
    name: "",
    sourceId: "",
    mode: "auto",
    cron: "0 0 * * * *",
    concurrency: 2,
    priority: 5,
    ...row
  });
  visible.value = true;
};

const submit = async () => {
  await formRef.value?.validate();
  await saveTaskApi(form as any);
  ElMessage.success("保存成功");
  visible.value = false;
  proTable.value?.getTableList();
};

const remove = async (row: CrawlerTask.Item) => {
  await useHandleData(deleteTaskApi, row.id, `删除任务【${row.name}】`);
  proTable.value?.getTableList();
};

const run = async (row: CrawlerTask.Item) => {
  await runTaskApi(row.id);
  ElMessage.success(`已触发「${row.name}」`);
  proTable.value?.getTableList();
};

const stop = async (row: CrawlerTask.Item) => {
  await stopTaskApi(row.id);
  ElMessage.success(`已暂停「${row.name}」`);
  proTable.value?.getTableList();
};

const goDetail = (row: CrawlerTask.Item) => {
  router.push(`/task/detail/${row.id}`);
};
</script>

<style scoped lang="scss">
.cron-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1.35;

  code {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 13px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }

  span {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.cron-empty {
  color: var(--el-text-color-placeholder);
}
</style>
