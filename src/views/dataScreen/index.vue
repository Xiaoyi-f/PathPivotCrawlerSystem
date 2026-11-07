<template>
  <div class="dataScreen-container crawler-screen">
    <div ref="dataScreenRef" class="dataScreen-content">
      <div class="dataScreen-header">
        <div class="header-lf">
          <button class="exit-chip" type="button" @click="router.push(HOME_URL)">
            <i class="exit-arrow" />
            <span>返回总览</span>
          </button>
        </div>
        <div class="header-ct">
          <div class="header-ct-title">
            <span>{{ metrics?.title || "JobsTrack 实时作战大屏" }}</span>
          </div>
        </div>
        <div class="header-ri">
          <span class="header-time">当前时间：{{ time }}</span>
        </div>
      </div>

      <div class="dataScreen-main">
        <!-- 左栏 -->
        <div class="dataScreen-lf">
          <div class="dataScreen-top panel-box">
            <div class="dataScreen-main-title">
              <span>源响应延迟</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="latencyOption" />
            </div>
          </div>
          <div class="dataScreen-center panel-box">
            <div class="dataScreen-main-title">
              <span>调度触发热度</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="scheduleOption" />
            </div>
          </div>
          <div class="dataScreen-bottom panel-box">
            <div class="dataScreen-main-title">
              <span>待清洗积压</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="queueOption" />
            </div>
          </div>
        </div>

        <!-- 中栏 -->
        <div class="dataScreen-ct">
          <div class="dataScreen-map panel-box center-panel">
            <div class="dataScreen-main-title">
              <span>JOBS TRACK SPEED</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="speedOption" />
            </div>
          </div>
          <div class="dataScreen-cb panel-box">
            <div class="dataScreen-main-title">
              <span>写入对照 · Mongo / MySQL</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="writeOption" />
            </div>
          </div>
        </div>

        <!-- 右栏 -->
        <div class="dataScreen-rg">
          <div class="dataScreen-top panel-box">
            <div class="dataScreen-main-title">
              <span>Worker 负载</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="nodeOption" />
            </div>
          </div>
          <div class="dataScreen-center panel-box">
            <div class="dataScreen-main-title">
              <span>清洗漏斗</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="funnelOption" />
            </div>
          </div>
          <div class="dataScreen-bottom panel-box">
            <div class="dataScreen-main-title">
              <span>抓取失败原因</span>
              <i />
            </div>
            <div class="dataScreen-main-chart">
              <ECharts :option="errorOption" />
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts" name="dataScreen">
import dayjs from "dayjs";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import { CrawlerDashboard } from "@/api/interface/crawler";
import { getScreenMetricsApi } from "@/api/modules/crawler";
import { ECOption } from "@/components/ECharts/config";
import ECharts from "@/components/ECharts/index.vue";
import { HOME_URL } from "@/config";

const router = useRouter();
const dataScreenRef = ref<HTMLElement | null>(null);
const metrics = ref<CrawlerDashboard.ScreenMetrics>();

const parseSpeed = (speed?: string) => {
  const n = Number.parseFloat(String(speed || "").replace(/[^\d.]/g, ""));
  return Number.isFinite(n) ? n : 0;
};

const speedOption = computed<ECOption>(() => {
  const list = metrics.value?.jobTracks || [];
  return {
    grid: { left: 110, right: 40, top: 28, bottom: 28 },
    tooltip: { trigger: "axis" },
    xAxis: {
      type: "value",
      name: "k/min",
      nameTextStyle: { color: "#7ec8ff" },
      axisLabel: { color: "#7ec8ff", fontSize: 11 },
      splitLine: { lineStyle: { color: "rgba(30,100,160,0.2)" } }
    },
    yAxis: {
      type: "category",
      data: list.map(i => i.name),
      axisLabel: { color: "#cceeff", fontSize: 12 }
    },
    series: [
      {
        type: "bar",
        data: list.map(i => parseSpeed(i.speed)),
        barWidth: 14,
        itemStyle: {
          borderRadius: [0, 8, 8, 0],
          color: {
            type: "linear",
            x: 0,
            y: 0,
            x2: 1,
            y2: 0,
            colorStops: [
              { offset: 0, color: "rgba(0,194,184,0.25)" },
              { offset: 1, color: "#05e8fe" }
            ]
          }
        },
        label: {
          show: true,
          position: "right",
          color: "#9ad7ff",
          formatter: "{c} k/min"
        }
      }
    ]
  };
});

const latencyOption = computed<ECOption>(() => ({
  grid: { left: 70, right: 16, top: 16, bottom: 24 },
  xAxis: { type: "value", axisLabel: { color: "#7ec8ff", fontSize: 10 }, splitLine: { show: false } },
  yAxis: {
    type: "category",
    data: (metrics.value?.latency || []).map(i => i.name),
    axisLabel: { color: "#cceeff", fontSize: 11 }
  },
  series: [
    {
      type: "bar",
      data: (metrics.value?.latency || []).map(i => i.value),
      itemStyle: {
        color: {
          type: "linear",
          x: 0,
          y: 0,
          x2: 1,
          y2: 0,
          colorStops: [
            { offset: 0, color: "rgba(0,194,184,0.2)" },
            { offset: 1, color: "#00e5d0" }
          ]
        }
      },
      barWidth: 10
    }
  ]
}));

const scheduleOption = computed<ECOption>(() => ({
  grid: { left: 36, right: 12, top: 18, bottom: 24 },
  xAxis: {
    type: "category",
    data: (metrics.value?.scheduleHits || []).map(i => i.time),
    axisLabel: { color: "#7ec8ff", fontSize: 9 }
  },
  yAxis: {
    type: "value",
    axisLabel: { color: "#7ec8ff", fontSize: 10 },
    splitLine: { lineStyle: { color: "rgba(30,100,160,0.2)" } }
  },
  series: [
    {
      type: "line",
      smooth: true,
      symbol: "none",
      data: (metrics.value?.scheduleHits || []).map(i => i.hits),
      areaStyle: { opacity: 0.18 },
      itemStyle: { color: "#3B82F6" }
    }
  ]
}));

const queueOption = computed<ECOption>(() => ({
  grid: { left: 40, right: 12, top: 18, bottom: 24 },
  xAxis: {
    type: "category",
    data: (metrics.value?.queueDepth || []).map(i => i.time),
    axisLabel: { color: "#7ec8ff", fontSize: 9 }
  },
  yAxis: {
    type: "value",
    axisLabel: { color: "#7ec8ff", fontSize: 10 },
    splitLine: { lineStyle: { color: "rgba(30,100,160,0.2)" } }
  },
  series: [
    {
      type: "bar",
      data: (metrics.value?.queueDepth || []).map(i => i.depth),
      itemStyle: { color: "rgba(245,158,11,0.75)" }
    }
  ]
}));

const writeOption = computed<ECOption>(() => ({
  legend: { data: ["Mongo 写入", "MySQL 入库"], textStyle: { color: "#9ad7ff" }, top: 0 },
  grid: { left: 42, right: 18, top: 32, bottom: 26 },
  xAxis: {
    type: "category",
    data: (metrics.value?.writeCompare || []).map(i => i.time),
    axisLabel: { color: "#7ec8ff", fontSize: 10 }
  },
  yAxis: {
    type: "value",
    axisLabel: { color: "#7ec8ff", fontSize: 10 },
    splitLine: { lineStyle: { color: "rgba(30,100,160,0.22)" } }
  },
  series: [
    {
      name: "Mongo 写入",
      type: "line",
      smooth: true,
      data: (metrics.value?.writeCompare || []).map(i => i.mongo),
      itemStyle: { color: "#00C2B8" }
    },
    {
      name: "MySQL 入库",
      type: "line",
      smooth: true,
      data: (metrics.value?.writeCompare || []).map(i => i.mysql),
      itemStyle: { color: "#F59E0B" }
    }
  ]
}));

const nodeOption = computed<ECOption>(() => ({
  grid: { left: 90, right: 18, top: 12, bottom: 20 },
  xAxis: { type: "value", max: 100, axisLabel: { color: "#7ec8ff", fontSize: 10 }, splitLine: { show: false } },
  yAxis: {
    type: "category",
    data: (metrics.value?.nodeLoad || []).map(i => i.name),
    axisLabel: { color: "#cceeff", fontSize: 11 }
  },
  series: [
    {
      type: "bar",
      data: (metrics.value?.nodeLoad || []).map(i => i.cpu),
      itemStyle: { color: "#05e8fe" },
      barWidth: 12
    }
  ]
}));

const funnelOption = computed<ECOption>(() => ({
  series: [
    {
      type: "funnel",
      left: "10%",
      width: "80%",
      top: 6,
      bottom: 6,
      minSize: "28%",
      maxSize: "100%",
      gap: 4,
      label: {
        position: "inside",
        color: "#041018",
        fontSize: 12,
        fontWeight: 600,
        formatter: (params: any) => `${params.name}\n${params.value}`
      },
      labelLine: { show: false },
      itemStyle: { borderColor: "transparent", borderWidth: 0 },
      data: metrics.value?.cleanFunnel || [],
      color: ["#38bdf8", "#2dd4bf", "#4ade80", "#fbbf24"]
    }
  ]
}));

const errorOption = computed<ECOption>(() => ({
  grid: { left: 78, right: 18, top: 10, bottom: 20 },
  xAxis: { type: "value", axisLabel: { color: "#7ec8ff", fontSize: 10 }, splitLine: { show: false } },
  yAxis: {
    type: "category",
    data: (metrics.value?.errorTop || []).map(i => i.name).reverse(),
    axisLabel: { color: "#cceeff", fontSize: 11 }
  },
  series: [
    {
      type: "bar",
      data: (metrics.value?.errorTop || []).map(i => i.value).reverse(),
      itemStyle: { color: "#f87171" },
      barWidth: 10
    }
  ]
}));

const getScale = (width = 1920, height = 1080) => {
  const ww = window.innerWidth / width;
  const wh = window.innerHeight / height;
  return ww < wh ? ww : wh;
};

const resize = () => {
  if (dataScreenRef.value) {
    dataScreenRef.value.style.transform = `scale(${getScale()}) translate(-50%, -50%)`;
  }
};

const time = ref(dayjs().format("YYYY年MM月DD日 HH:mm:ss"));
let timer: ReturnType<typeof setInterval> | null = null;

onMounted(async () => {
  if (dataScreenRef.value) {
    dataScreenRef.value.style.transform = `scale(${getScale()}) translate(-50%, -50%)`;
    dataScreenRef.value.style.width = `1920px`;
    dataScreenRef.value.style.height = `1080px`;
  }
  window.addEventListener("resize", resize);
  timer = setInterval(() => {
    time.value = dayjs().format("YYYY年MM月DD日 HH:mm:ss");
  }, 1000);
  const { data } = await getScreenMetricsApi();
  metrics.value = data;
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", resize);
  if (timer) clearInterval(timer);
});
</script>

<style lang="scss" scoped>
@use "./index";

.exit-chip {
  position: absolute;
  top: 2px;
  right: 10px;
  z-index: 20;
  display: inline-flex;
  gap: 8px;
  align-items: center;
  height: 36px;
  padding: 0 14px 0 12px;
  font-family:
    "Segoe UI",
    "PingFang SC",
    "Microsoft YaHei",
    sans-serif;
  font-size: 13px;
  font-weight: 500;
  color: #e9fffc;
  cursor: pointer;
  background: rgba(0, 40, 56, 0.72);
  border: 1px solid rgba(5, 232, 254, 0.55);
  border-radius: 8px;
  box-shadow: 0 0 12px rgba(5, 232, 254, 0.2);
  transition: 0.2s ease;

  &:hover {
    color: #041018;
    background: linear-gradient(90deg, #00e5d0, #05e8fe);
    border-color: transparent;
  }

  .exit-arrow {
    width: 7px;
    height: 7px;
    border-bottom: 2px solid currentcolor;
    border-left: 2px solid currentcolor;
    transform: rotate(45deg);
  }
}

.center-panel {
  min-height: 0;
}
</style>
