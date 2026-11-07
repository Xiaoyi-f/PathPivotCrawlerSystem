<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :request-api="getSchemaListApi" :init-param="initParam">
      <template #tableHeader>
        <el-alert
          title="字段字典：源字段 → Mongo Path → 清洗规则 → MySQL 表/列，贯穿多源采集到结构化入库全链路"
          type="info"
          :closable="false"
          show-icon
        />
      </template>
      <template #required="scope">
        <el-tag :type="scope.row.required ? 'danger' : 'info'" effect="plain">
          {{ scope.row.required ? "必填" : "可选" }}
        </el-tag>
      </template>
      <template #cleanRule="scope">
        <el-tag effect="dark" type="success">{{ scope.row.cleanRule }}</el-tag>
      </template>
    </ProTable>
  </div>
</template>

<script setup lang="tsx" name="dataSchema">
import { onMounted, reactive, ref } from "vue";

import { CrawlerSchema } from "@/api/interface/crawler";
import { getSchemaListApi, getSourceOptionsApi } from "@/api/modules/crawler";
import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";

const proTable = ref<ProTableInstance>();
const initParam = reactive({ sourceId: "" });
const sourceEnum = ref<{ label: string; value: string }[]>([]);

const columns = reactive<ColumnProps<CrawlerSchema.Item>[]>([
  { type: "index", label: "#", width: 55 },
  {
    prop: "sourceId",
    label: "数据源",
    width: 160,
    enum: sourceEnum,
    search: { el: "select", props: { filterable: true } },
    render: scope => sourceEnum.value.find(s => s.value === scope.row.sourceId)?.label || scope.row.sourceName
  },
  { prop: "sourceField", label: "源字段", minWidth: 120, search: { el: "input", key: "keyword" } },
  { prop: "mongoPath", label: "Mongo Path", minWidth: 140 },
  { prop: "cleanRule", label: "清洗规则", minWidth: 150 },
  { prop: "mysqlTable", label: "MySQL 表", width: 140 },
  { prop: "mysqlColumn", label: "MySQL 列", width: 140 },
  { prop: "mysqlType", label: "列类型", width: 130 },
  { prop: "required", label: "必填", width: 90 },
  { prop: "description", label: "说明", minWidth: 140 }
]);

onMounted(async () => {
  const { data } = await getSourceOptionsApi();
  sourceEnum.value = data;
});
</script>
