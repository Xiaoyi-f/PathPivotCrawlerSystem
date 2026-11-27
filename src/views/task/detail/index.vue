<template>
  <div v-if="detail" class="task-detail">
    <div class="head card">
      <div>
        <h2>{{ detail.name }}</h2>
        <p>{{ detail.sourceName }} · {{ detail.mode === "auto" ? "自动调度" : "手动触发" }}</p>
      </div>
      <div class="actions">
        <el-button type="primary" @click="run">立即执行</el-button>
        <el-button @click="router.back()">返回</el-button>
      </div>
    </div>

    <el-row :gutter="16">
      <el-col :span="8">
        <div class="card meta">
          <div class="item">
            <span>状态</span><el-tag>{{ detail.status }}</el-tag>
          </div>
          <div class="item">
            <span>并发</span><b>{{ detail.concurrency }}</b>
          </div>
          <div class="item">
            <span>优先级</span><b>{{ detail.priority }}</b>
          </div>
          <div class="item">
            <span>Cron</span>
            <div v-if="detail.cron" class="cron-val">
              <b>{{ detail.cron }}</b>
              <em>{{ describeCron(detail.cron) }}</em>
            </div>
            <b v-else>-</b>
          </div>
          <div class="item">
            <span>Mongo 产出</span><b>{{ detail.mongoCount.toLocaleString() }}</b>
          </div>
          <div class="item">
            <span>成功率</span><b>{{ detail.successRate }}%</b>
          </div>
          <div class="item">
            <span>最近执行</span><b>{{ detail.lastRunAt || "-" }}</b>
          </div>
          <div class="item">
            <span>下次执行</span><b>{{ detail.nextRunAt || "-" }}</b>
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card">
          <h3>运行参数</h3>
          <pre>{{ JSON.stringify(detail.params, null, 2) }}</pre>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card">
          <h3>执行时间线</h3>
          <el-timeline>
            <el-timeline-item
              v-for="runItem in detail.recentRuns"
              :key="runItem.id"
              :type="runItem.status === 'failed' ? 'danger' : 'primary'"
              :timestamp="runItem.startedAt"
            >
              {{ runItem.status }} · 写入 Mongo {{ runItem.mongoWritten }} · {{ runItem.message }}
            </el-timeline-item>
          </el-timeline>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts" name="taskDetail">
import { ElMessage } from "element-plus";
import { onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";

import { CrawlerTask } from "@/api/interface/crawler";
import { getTaskDetailApi, runTaskApi } from "@/api/modules/crawler";
import { describeCron } from "@/utils/cron";

const route = useRoute();
const router = useRouter();
const detail = ref<CrawlerTask.Detail>();

const load = async () => {
  const { data } = await getTaskDetailApi(String(route.params.id));
  detail.value = data;
};

const run = async () => {
  await runTaskApi(String(route.params.id));
  ElMessage.success("已触发执行");
  await load();
};

onMounted(load);
</script>

<style scoped lang="scss">
.task-detail {
  .head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 16px;

    h2 {
      margin: 0 0 6px;
    }

    p {
      margin: 0;
      color: var(--el-text-color-secondary);
    }
  }

  .card {
    padding: 18px;
    margin-bottom: 16px;
    background: var(--el-bg-color);
    border-radius: 12px;
  }

  .meta .item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 10px 0;
    border-bottom: 1px dashed var(--el-border-color-lighter);

    span {
      color: var(--el-text-color-secondary);
    }

    .cron-val {
      display: flex;
      flex-direction: column;
      gap: 2px;
      align-items: flex-end;
      text-align: right;

      b {
        font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
        font-size: 13px;
      }

      em {
        font-size: 12px;
        font-style: normal;
        color: var(--el-text-color-secondary);
      }
    }
  }

  pre {
    margin: 0;
    font-size: 12px;
    line-height: 1.6;
    white-space: pre-wrap;
  }

  h3 {
    margin: 0 0 12px;
  }
}
</style>
