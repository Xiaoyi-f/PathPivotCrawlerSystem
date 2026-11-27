<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :request-api="getScheduleListApi">
      <template #tableHeader>
        <el-button type="primary" :icon="CirclePlus" @click="openDrawer('新增')">新建定时抓取</el-button>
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
      <template #cron_expr="scope">
        <div class="cron-cell">
          <code>{{ scope.row.cron_expr }}</code>
          <span>{{ describeCron(scope.row.cron_expr) }}</span>
        </div>
      </template>
      <template #last_status="scope">
        <el-tag :type="statusTag[scope.row.last_status]">{{ statusLabel[scope.row.last_status] }}</el-tag>
      </template>
      <template #operation="scope">
        <el-button type="primary" link @click="trigger(scope.row)">立即执行</el-button>
        <el-button type="primary" link :icon="EditPen" @click="openDrawer('编辑', scope.row)">编辑</el-button>
        <el-button type="danger" link :icon="Delete" @click="remove(scope.row)">删除</el-button>
      </template>
    </ProTable>

    <el-drawer v-model="visible" :title="`${drawerTitle}定时抓取`" size="500px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="调度名称" prop="name">
          <el-input v-model="form.name" placeholder="例如：每日早间 Java 岗位" />
        </el-form-item>
        <el-form-item label="数据源" prop="source_key">
          <el-select v-model="form.source_key" style="width: 100%" filterable placeholder="选择招聘平台">
            <el-option v-for="opt in sourceOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键词" prop="keyword">
          <el-input v-model="form.keyword" placeholder="例如：Java / Python / 数据分析" />
        </el-form-item>
        <el-form-item label="城市">
          <el-input v-model="form.city" placeholder="可选，例如：北京 / 上海" />
        </el-form-item>
        <el-form-item label="条数">
          <el-input-number v-model="form.limit" :min="1" :max="200" />
          <span class="field-tip">单页通常 20~40 条，抓取量以此为准</span>
        </el-form-item>
        <el-form-item label="Cron" prop="cron_expr">
          <CronField v-model="form.cron_expr" />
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
  getBackendSourcesApi,
  getScheduleListApi,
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
const sourceOptions = ref<{ label: string; value: string }[]>([]);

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
  source_key: "",
  keyword: "",
  city: "",
  page: 1,
  limit: 20,
  cron_expr: "0 0 8 * * *",
  enabled: true
});

const rules: FormRules = {
  name: [{ required: true, message: "请输入调度名称", trigger: "blur" }],
  source_key: [{ required: true, message: "请选择数据源", trigger: "change" }],
  cron_expr: [{ required: true, message: "请输入 Cron 表达式", trigger: "blur" }]
};

const columns = reactive<ColumnProps<CrawlerSchedule.Item>[]>([
  { type: "index", label: "#", width: 55 },
  { prop: "name", label: "调度名称", search: { el: "input" }, minWidth: 150 },
  { prop: "source_name", label: "数据源", width: 100 },
  { prop: "keyword", label: "关键词", minWidth: 110 },
  { prop: "cron_expr", label: "Cron", minWidth: 180 },
  { prop: "enabled", label: "启用", width: 90 },
  { prop: "last_status", label: "上次状态", width: 100 },
  { prop: "last_run_at", label: "上次执行", width: 170 },
  { prop: "next_run_at", label: "下次执行", width: 170 },
  { prop: "operation", label: "操作", fixed: "right", width: 220 }
]);

onMounted(async () => {
  const { data } = await getBackendSourcesApi();
  // BOSS 走 CDP 一键启动，需手动开调试浏览器，不适合定时任务，排除
  sourceOptions.value = data.filter(s => !s.cdp_only).map(s => ({ label: s.name, value: s.key }));
});

const openDrawer = (title: string, row?: CrawlerSchedule.Item) => {
  drawerTitle.value = title;
  Object.assign(form, {
    id: undefined,
    name: "",
    source_key: "",
    keyword: "",
    city: "",
    page: 1,
    limit: 20,
    cron_expr: "0 0 8 * * *",
    enabled: true,
    ...row
  });
  visible.value = true;
};

const submit = async () => {
  await formRef.value?.validate();
  const payload = { ...form, city: (form.city || "").trim() || null };
  await saveScheduleApi(payload as any);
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
  ElMessage.success(`已触发「${row.name}」`);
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

.field-tip {
  margin-left: 8px;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
</style>
