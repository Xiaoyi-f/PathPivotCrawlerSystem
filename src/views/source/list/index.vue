<template>
  <div class="table-box source-page">
    <ProTable ref="proTable" :columns="columns" :request-api="getSourceListApi">
      <template #tableHeader>
        <el-button type="primary" :icon="CirclePlus" @click="openDrawer('新增')">新增数据源</el-button>
      </template>
      <template #type="scope">
        <el-tag :type="typeTag[scope.row.type]" effect="dark" round>{{ typeLabel[scope.row.type] }}</el-tag>
      </template>
      <template #status="scope">
        <el-tag :type="statusTag[scope.row.status]" effect="plain">{{ statusLabel[scope.row.status] }}</el-tag>
      </template>
      <template #url="scope">
        <span class="url-cell" :title="scope.row.url">{{ scope.row.url }}</span>
      </template>
      <template #cronHint="scope">
        <div v-if="scope.row.cronHint" class="cron-cell">
          <code>{{ scope.row.cronHint }}</code>
          <span>{{ describeCron(scope.row.cronHint) }}</span>
        </div>
        <span v-else class="cron-empty">—</span>
      </template>
      <template #operation="scope">
        <el-button type="primary" link @click="probe(scope.row)">探测</el-button>
        <el-button type="primary" link @click="openDrawer('编辑', scope.row)">编辑</el-button>
        <el-button type="danger" link @click="remove(scope.row)">删除</el-button>
      </template>
    </ProTable>

    <el-drawer v-model="visible" :title="`${drawerTitle}数据源`" size="460px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="数据源名称" />
        </el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="form.type" placeholder="选择类型" style="width: 100%">
            <el-option label="Web 站点" value="web" />
            <el-option label="API 源" value="api" />
            <el-option label="文件源" value="file" />
          </el-select>
        </el-form-item>
        <el-form-item label="地址" prop="url">
          <el-input v-model="form.url" placeholder="URL / S3 路径" />
        </el-form-item>
        <el-form-item label="建议 Cron">
          <CronField v-model="form.cronHint" placeholder="建议调度，如 0 0 8 * * *" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width: 100%">
            <el-option label="启用" value="active" />
            <el-option label="停用" value="inactive" />
            <el-option label="异常" value="error" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" @click="submit">保存</el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="tsx" name="sourceList">
import { CirclePlus } from "@element-plus/icons-vue";
import { ElMessage, FormInstance, FormRules } from "element-plus";
import { reactive, ref } from "vue";

import { CrawlerSource } from "@/api/interface/crawler";
import { deleteSourceApi, getSourceListApi, probeSourceApi, saveSourceApi } from "@/api/modules/crawler";
import CronField from "@/components/CronField/index.vue";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";
import { useHandleData } from "@/hooks/useHandleData";
import { describeCron } from "@/utils/cron";

const proTable = ref<ProTableInstance>();
const visible = ref(false);
const drawerTitle = ref("新增");
const formRef = ref<FormInstance>();

const typeLabel: Record<string, string> = { web: "Web", api: "API", file: "文件" };
const typeTag: Record<string, "primary" | "success" | "warning"> = {
  web: "primary",
  api: "success",
  file: "warning"
};
const statusLabel: Record<string, string> = { active: "启用", inactive: "停用", error: "异常" };
const statusTag: Record<string, "success" | "info" | "danger"> = {
  active: "success",
  inactive: "info",
  error: "danger"
};

const form = reactive<Partial<CrawlerSource.Item>>({
  name: "",
  type: "web",
  url: "",
  status: "active",
  cronHint: "",
  description: ""
});

const rules: FormRules = {
  name: [{ required: true, message: "请输入名称", trigger: "blur" }],
  type: [{ required: true, message: "请选择类型", trigger: "change" }],
  url: [{ required: true, message: "请输入地址", trigger: "blur" }]
};

const columns = reactive<ColumnProps<CrawlerSource.Item>[]>([
  { type: "index", label: "#", width: 58 },
  { prop: "name", label: "名称", minWidth: 140, search: { el: "input", props: { placeholder: "搜索名称" } } },
  {
    prop: "type",
    label: "类型",
    width: 100,
    enum: [
      { label: "Web", value: "web" },
      { label: "API", value: "api" },
      { label: "文件", value: "file" }
    ],
    search: { el: "select" }
  },
  { prop: "url", label: "地址", minWidth: 220 },
  { prop: "cronHint", label: "建议 Cron", minWidth: 170 },
  {
    prop: "status",
    label: "状态",
    width: 96,
    enum: [
      { label: "启用", value: "active" },
      { label: "停用", value: "inactive" },
      { label: "异常", value: "error" }
    ],
    search: { el: "select" }
  },
  { prop: "lastProbeAt", label: "最近探测", width: 170 },
  { prop: "operation", label: "操作", fixed: "right", width: 180 }
]);

const openDrawer = (title: string, row?: CrawlerSource.Item) => {
  drawerTitle.value = title;
  Object.assign(form, {
    id: undefined,
    name: "",
    type: "web",
    url: "",
    status: "active",
    cronHint: "",
    description: "",
    ...row
  });
  visible.value = true;
};

const submit = async () => {
  await formRef.value?.validate();
  await saveSourceApi(form as any);
  ElMessage.success("保存成功");
  visible.value = false;
  proTable.value?.getTableList();
};

const remove = async (row: CrawlerSource.Item) => {
  await useHandleData(deleteSourceApi, row.id, `删除数据源【${row.name}】`);
  proTable.value?.getTableList();
};

const probe = async (row: CrawlerSource.Item) => {
  await probeSourceApi(row.id);
  ElMessage.success(`探测「${row.name}」成功`);
  proTable.value?.getTableList();
};
</script>

<style scoped lang="scss">
.source-page {
  :deep(.table-search) {
    margin-bottom: 12px;
  }

  .url-cell {
    display: inline-block;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    vertical-align: bottom;
  }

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
}
</style>
