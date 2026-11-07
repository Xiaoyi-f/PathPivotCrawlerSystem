<template>
  <div class="mongo-panel">
    <div class="filter card">
      <el-form :inline="true" :model="query">
        <el-form-item label="数据源">
          <el-select v-model="query.sourceId" clearable placeholder="全部" style="width: 200px" @change="load">
            <el-option v-for="opt in sourceOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
          </el-select>
        </el-form-item>
        <el-form-item label="关键字">
          <el-input v-model="query.keyword" clearable placeholder="搜索 JSON / 任务" @keyup.enter="load" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="load">查询</el-button>
        </el-form-item>
      </el-form>
    </div>

    <div class="body">
      <div class="list card">
        <div
          v-for="doc in docs"
          :key="doc.id"
          class="doc-item"
          :class="{ active: current?.id === doc.id }"
          @click="current = doc"
        >
          <div class="title">{{ doc.taskName }}</div>
          <div class="sub">{{ doc.sourceName }} · {{ doc.crawledAt }}</div>
          <div class="id">{{ doc.id }}</div>
        </div>
        <el-pagination
          v-model:current-page="query.pageNum"
          v-model:page-size="query.pageSize"
          layout="total, prev, pager, next"
          :total="total"
          small
          @current-change="load"
        />
      </div>

      <div class="preview card">
        <template v-if="current">
          <div class="preview-head">
            <h3>原始文档 · 字段信息</h3>
            <el-tag type="success" effect="plain">MongoDB</el-tag>
          </div>
          <el-row :gutter="16">
            <el-col :span="10">
              <div class="sub-title">字段树</div>
              <el-tree :data="treeData" :props="{ label: 'label', children: 'children' }" default-expand-all>
                <template #default="{ data }">
                  <span class="tree-node">
                    <b>{{ data.label }}</b>
                    <em>{{ data.type }}</em>
                    <i v-if="data.sample">{{ data.sample }}</i>
                  </span>
                </template>
              </el-tree>
            </el-col>
            <el-col :span="14">
              <div class="sub-title">rawJson</div>
              <pre>{{ JSON.stringify(current.rawJson, null, 2) }}</pre>
            </el-col>
          </el-row>
        </template>
        <el-empty v-else description="选择左侧文档查看字段" />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" name="dataMongo">
import { computed, onMounted, reactive, ref } from "vue";

import { CrawlerMongo } from "@/api/interface/crawler";
import { getMongoDocListApi, getSourceOptionsApi } from "@/api/modules/crawler";

const sourceOptions = ref<{ label: string; value: string }[]>([]);
const docs = ref<CrawlerMongo.Doc[]>([]);
const current = ref<CrawlerMongo.Doc>();
const total = ref(0);
const query = reactive({ pageNum: 1, pageSize: 8, sourceId: "", keyword: "" });

const mapFields = (fields: CrawlerMongo.FieldNode[] = []): any[] =>
  fields.map(f => ({
    label: f.path.split(".").pop(),
    type: f.type,
    sample: f.sample,
    children: f.children ? mapFields(f.children) : undefined
  }));

const treeData = computed(() => mapFields(current.value?.fields));

const load = async () => {
  const { data } = await getMongoDocListApi(query as any);
  docs.value = data.list;
  total.value = data.total;
  current.value = data.list[0];
};

onMounted(async () => {
  const { data } = await getSourceOptionsApi();
  sourceOptions.value = data;
  await load();
});
</script>

<style scoped lang="scss">
.mongo-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  height: 100%;
}

.card {
  padding: 14px 16px;
  background: var(--el-bg-color);
  border-radius: 12px;
}

.body {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 12px;
  min-height: 620px;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow: auto;
}

.doc-item {
  padding: 10px 12px;
  cursor: pointer;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 10px;
  transition: 0.2s;

  &:hover,
  &.active {
    background: rgba(0, 194, 184, 0.08);
    border-color: rgba(0, 194, 184, 0.45);
  }

  .title {
    font-weight: 600;
  }

  .sub,
  .id {
    margin-top: 4px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }
}

.preview-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 12px;
  margin-bottom: 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);

  h3 {
    margin: 0;
    font-weight: 650;
  }
}

.sub-title {
  margin-bottom: 8px;
  font-weight: 600;
}

.tree-node {
  display: flex;
  gap: 8px;
  align-items: center;

  em,
  i {
    font-size: 12px;
    font-style: normal;
    color: var(--el-text-color-secondary);
  }
}

pre {
  max-height: 520px;
  padding: 12px;
  overflow: auto;
  font-size: 12px;
  line-height: 1.55;
  background: rgba(15, 23, 42, 0.04);
  border-radius: 8px;
}
</style>
