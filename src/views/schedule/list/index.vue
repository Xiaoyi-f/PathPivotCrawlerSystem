<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :request-api="getScheduleListApi">
      <template #tableHeader>
        <el-button type="primary" :icon="CirclePlus" @click="openDrawer('新增')">新建调度</el-button>
      </template>
      <template #enabled="scope">
        <el-switch
          :model-value="scope.row.enabled"
          inline-prompt
          active-text="开"
          inactive-text="关"
          @change="(val: string | number | boolean) => onToggle(scope.row, Boolean(val))"
        />
      </template>
      <template #cronExpr="scope">
        <div class="cron-cell">
          <code>{{ scope.row.cronExpr }}</code>
          <span>{{ describeCron(scope.row.cronExpr) }}</span>
        </div>
      </template>
      <template #lastStatus="scope">
        <el-tag :type="statusTag[scope.row.lastStatus]">{{ statusLabel[scope.row.lastStatus] }}</el-tag>
      </template>
      <template #operation="scope">
        <el-button type="primary" link @click="trigger(scope.row)">立即执行</el-button>
        <el-button type="primary" link :icon="EditPen" @click="openDrawer('编辑', scope.row)">编辑</el-button>
        <el-button type="danger" link :icon="Delete" @click="remove(scope.row)">删除</el-button>
      </template>
    </ProTable>

    <el-drawer v-model="visible" :title="`${drawerTitle}定时调度`" size="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="调度名称" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="关联任务" prop="taskId">
          <el-select v-model="form.taskId" style="width: 100%" filterable>
            <el-option v-for="opt in taskOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="Cron" prop="cronExpr">
          <CronField v-model="form.cronExpr" />
        </el-form-item>
        <el-form-item label="时区">
          <el-input v-model="form.timezone" />
        </el-form-item>
        <el-form-item label="启用">
          <el-switch v-model="form.enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="tsx" name="scheduleList">
import { CirclePlus, Delete, EditPen } from "@element-plus/icons-vue";
import { ElMessage, FormInstance, FormRules } from "element-plus";
import { onMounted, reactive, ref } from "vue";

import { CrawlerSchedule } from "@/api/interface/crawler";
import {
  deleteScheduleApi,
  getScheduleListApi,
  getTaskOptionsApi,
  saveScheduleApi,
  toggleScheduleApi,
  triggerScheduleApi
} from "@/api/modules/crawler";
import CronField from "@/components/CronField/index.vue";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";
import { useHandleData } from "@/hooks/useHandleData";
import { describeCron } from "@/utils/cron";

const proTable = ref<ProTableInstance>();
const visible = ref(false);
const drawerTitle = ref("新增");
const formRef = ref<FormInstance>();
const taskOptions = ref<{ label: string; value: string }[]>([]);

const statusLabel: Record<string, string> = {
  success: "成功",
  failed: "失败",
  pending: "待执行",
  skipped: "跳过"
};
const statusTag: Record<string, any> = {
  success: "success",
  failed: "danger",
  pending: "info",
  skipped: "warning"
};

const form = reactive<Partial<CrawlerSchedule.Item>>({
  name: "",
  taskId: "",
  cronExpr: "0 0 * * * *",
  timezone: "Asia/Shanghai",
  enabled: true
});

const rules: FormRules = {
  name: [{ required: true, message: "请输入名称", trigger: "blur" }],
  taskId: [{ required: true, message: "请选择任务", trigger: "change" }],
  cronExpr: [{ required: true, message: "请输入 Cron", trigger: "blur" }]
};

const columns = reactive<ColumnProps<CrawlerSchedule.Item>[]>([
  { type: "index", label: "#", width: 55 },
  { prop: "name", label: "调度名称", search: { el: "input" }, minWidth: 140 },
  { prop: "taskName", label: "关联任务", minWidth: 140 },
  { prop: "cronExpr", label: "Cron", minWidth: 200 },
  { prop: "timezone", label: "时区", width: 130 },
  { prop: "enabled", label: "启用", width: 100 },
  { prop: "lastStatus", label: "上次状态", width: 100 },
  { prop: "lastRunAt", label: "上次执行", width: 170 },
  { prop: "nextRunAt", label: "下次执行", width: 170 },
  { prop: "operation", label: "操作", fixed: "right", width: 220 }
]);

onMounted(async () => {
  const { data } = await getTaskOptionsApi();
  taskOptions.value = data;
});

const openDrawer = (title: string, row?: CrawlerSchedule.Item) => {
  drawerTitle.value = title;
  Object.assign(form, {
    id: undefined,
    name: "",
    taskId: "",
    cronExpr: "0 0 * * * *",
    timezone: "Asia/Shanghai",
    enabled: true,
    ...row
  });
  visible.value = true;
};

const submit = async () => {
  await formRef.value?.validate();
  await saveScheduleApi(form as any);
  ElMessage.success("保存成功");
  visible.value = false;
  proTable.value?.getTableList();
};

const remove = async (row: CrawlerSchedule.Item) => {
  await useHandleData(deleteScheduleApi, row.id, `删除调度【${row.name}】`);
  proTable.value?.getTableList();
};

const onToggle = async (row: CrawlerSchedule.Item, enabled: boolean) => {
  await toggleScheduleApi(row.id, enabled);
  ElMessage.success(enabled ? "已启用" : "已停用");
  proTable.value?.getTableList();
};

const trigger = async (row: CrawlerSchedule.Item) => {
  await triggerScheduleApi(row.id);
  ElMessage.success(`已立即执行「${row.name}」`);
  proTable.value?.getTableList();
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
</style>
