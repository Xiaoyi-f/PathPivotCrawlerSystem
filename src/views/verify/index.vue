<template>
  <div class="verify-panel">
    <div class="card filter-card">
      <div class="filter-row">
        <el-select v-model="source" clearable placeholder="全部数据源" style="width: 180px" @change="onSearch">
          <el-option v-for="opt in sourceOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
        </el-select>
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索职位 / 公司 / 技能等"
          style="width: 260px"
          @keyup.enter="onSearch"
        />
        <el-button type="primary" :icon="Search" @click="onSearch">查询</el-button>
        <el-button :icon="Refresh" @click="reset">重置</el-button>
        <span class="tip">点击「打开原文」在浏览器新标签页打开对应 JD 页面，用于数据溯源核验</span>
      </div>
    </div>

    <div class="card">
      <el-table v-loading="loading" :data="rows" border stripe>
        <el-table-column type="index" label="#" width="55" />
        <el-table-column prop="job_title" label="职位" min-width="180" show-overflow-tooltip />
        <el-table-column prop="company_name" label="公司" min-width="150" show-overflow-tooltip />
        <el-table-column prop="city" label="城市" width="90" />
        <el-table-column prop="salary" label="薪资" width="130" show-overflow-tooltip />
        <el-table-column prop="source_name" label="数据源" width="100" />
        <el-table-column label="原文链接" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">
            <a v-if="row.source_url" :href="row.source_url" target="_blank" rel="noopener noreferrer" class="url-link">
              {{ row.source_url }}
            </a>
            <span v-else class="empty">—</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="110" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link :icon="Link" :disabled="!row.source_url" @click="openSource(row)">
              打开原文
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pager">
        <el-pagination
          v-model:current-page="pageNum"
          v-model:page-size="pageSize"
          layout="total, sizes, prev, pager, next"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          @current-change="loadRows"
          @size-change="onSizeChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" name="verify">
import { Link, Refresh, Search } from "@element-plus/icons-vue";
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";

import { getBackendSourcesApi, getMysqlRowsApi } from "@/api/modules/crawler";

const sourceOptions = ref<{ label: string; value: string }[]>([]);
const source = ref("");
const keyword = ref("");
const rows = ref<Record<string, any>[]>([]);
const total = ref(0);
const pageNum = ref(1);
const pageSize = ref(20);
const loading = ref(false);

const loadSources = async () => {
  const { data } = await getBackendSourcesApi();
  sourceOptions.value = data.map(s => ({ label: s.name, value: s.key }));
};

const loadRows = async () => {
  loading.value = true;
  try {
    const { data } = await getMysqlRowsApi({
      table: "captured_jd",
      keyword: keyword.value || undefined,
      source: source.value || undefined,
      pageNum: pageNum.value,
      pageSize: pageSize.value
    });
    rows.value = data.list;
    total.value = data.total;
  } finally {
    loading.value = false;
  }
};

const onSearch = () => {
  pageNum.value = 1;
  loadRows();
};

const reset = () => {
  source.value = "";
  keyword.value = "";
  pageNum.value = 1;
  loadRows();
};

const onSizeChange = () => {
  pageNum.value = 1;
  loadRows();
};

const openSource = (row: Record<string, any>) => {
  if (!row.source_url) {
    ElMessage.warning("该条数据暂无原文链接");
    return;
  }
  window.open(row.source_url, "_blank", "noopener,noreferrer");
};

onMounted(async () => {
  await loadSources();
  await loadRows();
});
</script>

<style scoped lang="scss">
.verify-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.card {
  padding: 14px;
  background: var(--el-bg-color);
  border-radius: 12px;
}

.filter-card {
  .filter-row {
    display: flex;
    gap: 10px;
    align-items: center;
  }

  .tip {
    margin-left: auto;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.url-link {
  color: var(--el-color-primary);
  text-decoration: none;

  &:hover {
    text-decoration: underline;
  }
}

.empty {
  color: var(--el-text-color-placeholder);
}

.pager {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}
</style>
