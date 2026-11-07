<template>
  <div class="mysql-panel">
    <div class="tables card">
      <div
        v-for="t in tables"
        :key="t.name"
        class="table-item"
        :class="{ active: activeTable === t.name }"
        @click="switchTable(t.name)"
      >
        <div class="name">{{ t.name }}</div>
        <div class="meta">{{ t.comment }} · {{ t.rowCount.toLocaleString() }} 行</div>
      </div>
    </div>

    <div class="main">
      <div class="card columns-card">
        <div class="title">字段信息（清洗后 MySQL）</div>
        <el-table :data="columns" size="small" max-height="220">
          <el-table-column prop="name" label="列名" />
          <el-table-column prop="type" label="类型" width="140" />
          <el-table-column prop="comment" label="说明" />
        </el-table>
      </div>

      <div class="card">
        <div class="toolbar">
          <div class="title">表数据 · {{ activeTable }}</div>
          <el-input v-model="keyword" clearable placeholder="关键字" style="width: 220px" @keyup.enter="loadRows" />
          <el-button type="primary" @click="loadRows">查询</el-button>
        </div>
        <el-table :data="rows" border stripe>
          <el-table-column v-for="col in columns" :key="col.name" :prop="col.name" :label="col.name" min-width="120" />
        </el-table>
        <div class="pager">
          <el-pagination
            v-model:current-page="pageNum"
            v-model:page-size="pageSize"
            layout="total, prev, pager, next"
            :total="total"
            @current-change="loadRows"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" name="dataMysql">
import { onMounted, ref } from "vue";

import { CrawlerMysql } from "@/api/interface/crawler";
import { getMysqlRowsApi, getMysqlTablesApi } from "@/api/modules/crawler";

const tables = ref<CrawlerMysql.TableMeta[]>([]);
const activeTable = ref("");
const columns = ref<CrawlerMysql.Column[]>([]);
const rows = ref<Record<string, any>[]>([]);
const keyword = ref("");
const pageNum = ref(1);
const pageSize = ref(10);
const total = ref(0);

const loadTables = async () => {
  const { data } = await getMysqlTablesApi();
  tables.value = data;
  activeTable.value = data[0]?.name || "";
  await loadRows();
};

const loadRows = async () => {
  if (!activeTable.value) return;
  const { data } = await getMysqlRowsApi({
    table: activeTable.value,
    keyword: keyword.value,
    pageNum: pageNum.value,
    pageSize: pageSize.value
  });
  rows.value = data.list;
  total.value = data.total;
  columns.value = data.columns;
};

const switchTable = async (name: string) => {
  activeTable.value = name;
  pageNum.value = 1;
  await loadRows();
};

onMounted(loadTables);
</script>

<style scoped lang="scss">
.mysql-panel {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 12px;
}

.card {
  padding: 14px;
  background: var(--el-bg-color);
  border-radius: 12px;
}

.tables {
  display: flex;
  flex-direction: column;
  gap: 8px;
  height: fit-content;
}

.table-item {
  padding: 12px;
  cursor: pointer;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;

  &.active,
  &:hover {
    background: rgba(0, 194, 184, 0.08);
    border-color: rgba(0, 194, 184, 0.4);
  }

  .name {
    font-weight: 650;
  }

  .meta {
    margin-top: 4px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.main {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.title {
  padding-bottom: 10px;
  margin-bottom: 12px;
  font-weight: 650;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.toolbar {
  display: flex;
  gap: 10px;
  align-items: center;
  margin-bottom: 12px;

  .title {
    flex: 1;
    margin: 0;
  }
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>
