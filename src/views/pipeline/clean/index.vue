<template>
  <div class="clean-page">
    <el-card shadow="never">
      <template #header>
        <span class="card-title">数据清洗导出</span>
      </template>

      <el-form :inline="true" class="clean-form">
        <el-form-item label="数据源">
          <el-select v-model="sourceKey" clearable placeholder="全部数据源" style="width: 200px">
            <el-option v-for="s in sources" :key="s.key" :label="s.name" :value="s.key" />
          </el-select>
        </el-form-item>
        <el-form-item label="文件名">
          <el-input v-model="filename" placeholder="cleaned" style="width: 160px" />
        </el-form-item>
        <el-form-item label="导出格式">
          <el-radio-group v-model="exportFormat">
            <el-radio-button label="csv">CSV</el-radio-button>
            <el-radio-button label="json">JSON</el-radio-button>
            <el-radio-button label="both">两者</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="cleaning" @click="runClean">执行清洗并导出</el-button>
        </el-form-item>
      </el-form>

      <div v-if="result" class="result-panel">
        <div class="result-meta">
          <el-tag size="small" :type="result.data_source === 'mongodb' ? 'success' : 'warning'" effect="plain">
            数据源：{{ result.data_source === "mongodb" ? "MongoDB" : "本地 raw" }}
          </el-tag>
          <span class="meta-text">原始 {{ result.raw_total }} 条 → 清洗 {{ result.total }} 条</span>
        </div>

        <div class="result-stats">
          <div class="stat">
            <div class="stat-value">{{ result.total }}</div>
            <div class="stat-label">清洗条数</div>
          </div>
          <div class="stat">
            <div class="stat-value" :class="{ zero: result.mysql.inserted === 0 }">
              {{ result.mysql.inserted }}
            </div>
            <div class="stat-label">MySQL 新增</div>
          </div>
          <div class="stat">
            <div class="stat-value">{{ result.mysql.skipped }}</div>
            <div class="stat-label">已存在（跳过）</div>
          </div>
          <div class="stat">
            <div class="stat-value">{{ result.mysql.total >= 0 ? result.mysql.total : "—" }}</div>
            <div class="stat-label">库内总数</div>
          </div>
        </div>

        <div class="result-tip">
          <el-icon><InfoFilled /></el-icon>
          <span v-if="result.mysql.total < 0">MySQL 未配置，已跳过落库</span>
          <span v-else-if="result.mysql.inserted === 0 && result.mysql.skipped > 0">
            数据已全部落库，本次无新增，库内共 {{ result.mysql.total }} 条
          </span>
          <span v-else>本次新增 {{ result.mysql.inserted }} 条，库内共 {{ result.mysql.total }} 条</span>
        </div>

        <div class="result-actions">
          <el-button v-if="showCsv" type="primary" @click="downloadFile('csv')">
            <el-icon><Download /></el-icon>&nbsp;下载 CSV
          </el-button>
          <el-button v-if="showJson" type="success" @click="downloadFile('json')">
            <el-icon><Download /></el-icon>&nbsp;下载 JSON
          </el-button>
        </div>

        <div class="result-files">
          <div v-if="showCsv" class="file-line">CSV 文件：{{ result.csv }}</div>
          <div v-if="showJson" class="file-line">JSON 文件：{{ result.json }}</div>
        </div>
      </div>

      <el-empty v-else description="选择数据源与导出格式，点击「执行清洗并导出」生成 CSV / JSON 文件" :image-size="72" />
    </el-card>

    <el-card shadow="never" class="viewer-card">
      <template #header>
        <div class="viewer-header">
          <span class="card-title">清洗后数据查看（MySQL）</span>
          <el-button :loading="loadingRows" @click="loadRows">刷新</el-button>
        </div>
      </template>

      <div v-if="tables.length" class="viewer">
        <div class="table-list">
          <div
            v-for="t in tables"
            :key="t.name"
            class="table-item"
            :class="{ active: activeTable === t.name }"
            @click="selectTable(t.name)"
          >
            <div class="name">{{ t.name }}</div>
            <div class="meta">{{ t.comment }} · {{ t.rowCount.toLocaleString() }} 行</div>
          </div>
        </div>

        <div class="rows">
          <div class="toolbar">
            <el-select v-model="viewSource" clearable placeholder="全部数据源" style="width: 200px">
              <el-option v-for="s in sources" :key="s.key" :label="s.name" :value="s.key" />
            </el-select>
            <el-input v-model="keyword" clearable placeholder="关键字搜索" style="width: 220px" @keyup.enter="search" />
            <el-button type="primary" @click="search">查询</el-button>
          </div>

          <el-table :data="rows" v-loading="loadingRows" border stripe height="420">
            <el-table-column
              v-for="col in columns"
              :key="col.name"
              :prop="col.name"
              :label="col.name"
              min-width="130"
              show-overflow-tooltip
              :formatter="formatCell"
            />
          </el-table>

          <div class="pager">
            <el-pagination
              v-model:current-page="pageNum"
              v-model:page-size="pageSize"
              layout="total, sizes, prev, pager, next"
              :total="total"
              :page-sizes="[10, 20, 50]"
              @current-change="loadRows"
              @size-change="search"
            />
          </div>
        </div>
      </div>

      <el-empty v-else description="MySQL 暂无数据，请先执行清洗入库" />
    </el-card>
  </div>
</template>

<script setup lang="ts" name="pipelineClean">
import { Download, InfoFilled } from "@element-plus/icons-vue";
import { computed, onMounted, ref } from "vue";

import { Backend, CrawlerMysql } from "@/api/interface/crawler";
import { cleanJdApi, getBackendSourcesApi, getMysqlRowsApi, getMysqlTablesApi } from "@/api/modules/crawler";

type ExportFormat = "csv" | "json" | "both";

const sources = ref<Backend.Source[]>([]);
const sourceKey = ref<string>("");
const filename = ref<string>("cleaned");
const exportFormat = ref<ExportFormat>("both");
const cleaning = ref(false);
const result = ref<Backend.CleanResult>();

const tables = ref<CrawlerMysql.TableMeta[]>([]);
const activeTable = ref("");
const columns = ref<CrawlerMysql.Column[]>([]);
const rows = ref<Record<string, any>[]>([]);
const keyword = ref("");
const viewSource = ref<string>("");
const pageNum = ref(1);
const pageSize = ref(10);
const total = ref(0);
const loadingRows = ref(false);

const showCsv = computed(() => exportFormat.value === "csv" || exportFormat.value === "both");
const showJson = computed(() => exportFormat.value === "json" || exportFormat.value === "both");

const loadSources = async () => {
  try {
    const res = await getBackendSourcesApi();
    sources.value = res.data || [];
  } catch {
    /* 忽略加载失败，清洗不依赖数据源列表 */
  }
};

const loadTables = async () => {
  try {
    const res = await getMysqlTablesApi();
    tables.value = res.data || [];
    activeTable.value = tables.value[0]?.name || "";
    if (activeTable.value) await loadRows();
  } catch {
    /* 后端未启动或 MySQL 未配置时静默降级 */
  }
};

const loadRows = async () => {
  if (!activeTable.value) return;
  loadingRows.value = true;
  try {
    const res = await getMysqlRowsApi({
      table: activeTable.value,
      keyword: keyword.value || undefined,
      source: viewSource.value || undefined,
      pageNum: pageNum.value,
      pageSize: pageSize.value
    });
    rows.value = res.data?.list || [];
    total.value = res.data?.total || 0;
    columns.value = res.data?.columns || [];
  } finally {
    loadingRows.value = false;
  }
};

const selectTable = async (name: string) => {
  activeTable.value = name;
  pageNum.value = 1;
  await loadRows();
};

const search = () => {
  pageNum.value = 1;
  loadRows();
};

const runClean = async () => {
  cleaning.value = true;
  try {
    const res = await cleanJdApi({
      source_key: sourceKey.value || undefined,
      filename: filename.value || "cleaned"
    });
    result.value = res.data;
    await loadTables();
  } finally {
    cleaning.value = false;
  }
};

const downloadFile = (format: "csv" | "json") => {
  const name = result.value?.filename || filename.value || "cleaned";
  const url = `/api/clean/download?filename=${encodeURIComponent(name)}&format=${format}`;
  const a = document.createElement("a");
  a.href = url;
  a.download = `${name}.${format}`;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
};

const formatCell = (row: Record<string, any>, column: { property: string }) => {
  const val = row[column.property];
  if (Array.isArray(val)) return val.join("、");
  if (val === null || val === undefined || val === "") return "-";
  return val;
};

onMounted(() => {
  loadSources();
  loadTables();
});
</script>

<style scoped lang="scss">
.clean-page {
  display: flex;
  flex-direction: column;
  gap: 14px;

  .card-title {
    font-size: 15px;
    font-weight: 600;
  }

  .clean-form {
    margin-bottom: 8px;
  }

  .result-panel {
    padding: 16px;
    background: var(--el-fill-color-lighter);
    border: 1px solid var(--el-border-color-lighter);
    border-radius: 10px;
  }

  .result-meta {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 12px;

    .meta-text {
      font-size: 13px;
      color: var(--el-text-color-secondary);
    }
  }

  .result-stats {
    display: flex;
    gap: 32px;
    margin-bottom: 12px;

    .stat {
      .stat-value {
        font-size: 26px;
        font-weight: 700;
        color: var(--el-color-primary);
        line-height: 1.2;

        &.zero {
          color: var(--el-text-color-secondary);
        }
      }

      .stat-label {
        margin-top: 2px;
        font-size: 12px;
        color: var(--el-text-color-secondary);
      }
    }
  }

  .result-tip {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 12px;
    padding: 8px 12px;
    font-size: 13px;
    color: var(--el-text-color-regular);
    background: var(--el-bg-color);
    border-radius: 8px;
  }

  .result-actions {
    display: flex;
    gap: 12px;
    margin-bottom: 10px;
  }

  .result-files {
    .file-line {
      font-size: 12px;
      color: var(--el-text-color-secondary);
      word-break: break-all;
    }
  }

  .viewer-card {
    .viewer-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
  }

  .viewer {
    display: grid;
    grid-template-columns: 240px 1fr;
    gap: 14px;
  }

  .table-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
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

  .rows {
    min-width: 0;
  }

  .toolbar {
    display: flex;
    gap: 10px;
    margin-bottom: 12px;
  }

  .pager {
    display: flex;
    justify-content: flex-end;
    margin-top: 12px;
  }
}
</style>
