<template>
  <div class="pp-home">
    <div class="kpi-row">
      <div v-for="item in kpiCards" :key="item.key" class="kpi-card" :style="{ '--accent': item.color }">
        <div class="kpi-label">{{ item.label }}</div>
        <div class="kpi-value">{{ item.display }}</div>
        <div class="kpi-hint">{{ item.hint }}</div>
      </div>
    </div>

    <div class="pipeline-card">
      <div class="section-title">
        <span>采集链路</span>
        <em>多源 → 任务 → MongoDB → 清洗 → MySQL</em>
      </div>
      <div class="pipeline">
        <div v-for="(node, idx) in overview?.pipeline || []" :key="node.key" class="pipe-wrap">
          <div class="pipe-node" :class="node.status">
            <div class="pulse" />
            <div class="pipe-label">{{ node.label }}</div>
            <div class="pipe-value">{{ node.value }}</div>
          </div>
          <div v-if="idx < (overview?.pipeline.length || 0) - 1" class="pipe-arrow">
            <span />
          </div>
        </div>
      </div>
    </div>

    <div class="bottom-grid">
      <div class="chart-card">
        <div class="section-title">
          <span>近 12 小时吞吐</span>
          <em>爬取 / 清洗 / MySQL 入库</em>
        </div>
        <div class="chart-box">
          <ECharts :option="chartOption" />
        </div>
      </div>
      <div class="fail-card">
        <div class="section-title">
          <span>最近失败任务</span>
        </div>
        <el-table :data="overview?.failedTasks || []" height="300" empty-text="暂无失败任务">
          <el-table-column prop="name" label="任务" min-width="120" />
          <el-table-column prop="sourceName" label="数据源" min-width="100" />
          <el-table-column prop="failedAt" label="时间" width="160" />
          <el-table-column prop="reason" label="原因" min-width="140" show-overflow-tooltip />
        </el-table>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" name="home">
import { storeToRefs } from "pinia";
import { computed, onMounted, ref } from "vue";

import { CrawlerDashboard } from "@/api/interface/crawler";
import { getDashboardOverviewApi } from "@/api/modules/crawler";
import { ECOption } from "@/components/ECharts/config";
import ECharts from "@/components/ECharts/index.vue";
import { useGlobalStore } from "@/stores/modules/global";

const overview = ref<CrawlerDashboard.Overview>();
const { isDark } = storeToRefs(useGlobalStore());

const kpiCards = computed(() => {
  const k = overview.value?.kpi;
  return [
    { key: "crawl", label: "今日采集", display: k ? k.todayCrawl.toLocaleString() : "--", hint: "写入 MongoDB", color: "#00C2B8" },
    { key: "run", label: "运行中任务", display: k ? String(k.runningTasks) : "--", hint: "实时并发", color: "#3B82F6" },
    { key: "backlog", label: "Mongo 积压", display: k ? k.mongoBacklog.toLocaleString() : "--", hint: "待清洗文档", color: "#F59E0B" },
    { key: "clean", label: "清洗成功率", display: k ? `${k.cleanSuccessRate}%` : "--", hint: "近 24h", color: "#10B981" },
    { key: "mysql", label: "MySQL 入库", display: k ? k.mysqlIngest.toLocaleString() : "--", hint: "今日新增行", color: "#06B6D4" },
    { key: "nodes", label: "在线节点", display: k ? String(k.onlineNodes) : "--", hint: "Worker 心跳", color: "#6366F1" }
  ];
});

const chartOption = computed<ECOption>(() => {
  const trend = overview.value?.trend || [];
  const axis = isDark.value ? "#94a3b8" : "#64748b";
  const split = isDark.value ? "rgba(148,163,184,0.15)" : "rgba(100,116,139,0.18)";
  const line = isDark.value ? "#334155" : "#cbd5e1";
  return {
    tooltip: { trigger: "axis" },
    legend: { data: ["爬取", "清洗", "MySQL"], top: 0, textStyle: { color: axis } },
    grid: { left: 40, right: 20, top: 40, bottom: 30 },
    xAxis: {
      type: "category",
      data: trend.map(t => t.time),
      axisLabel: { color: axis },
      axisLine: { lineStyle: { color: line } }
    },
    yAxis: {
      type: "value",
      axisLabel: { color: axis },
      splitLine: { lineStyle: { color: split } }
    },
    series: [
      {
        name: "爬取",
        type: "line",
        smooth: true,
        data: trend.map(t => t.crawl),
        areaStyle: { opacity: 0.12 },
        itemStyle: { color: "#00C2B8" }
      },
      {
        name: "清洗",
        type: "line",
        smooth: true,
        data: trend.map(t => t.clean),
        areaStyle: { opacity: 0.1 },
        itemStyle: { color: "#3B82F6" }
      },
      {
        name: "MySQL",
        type: "line",
        smooth: true,
        data: trend.map(t => t.mysql),
        areaStyle: { opacity: 0.08 },
        itemStyle: { color: "#F59E0B" }
      }
    ]
  };
});

onMounted(async () => {
  const { data } = await getDashboardOverviewApi();
  overview.value = data;
});
</script>

<style scoped lang="scss">
@use "./index";
</style>
