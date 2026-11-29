<template>
  <div class="log-realtime">
    <div class="log-toolbar">
      <div class="log-status">
        <el-tag :type="statusType" effect="dark" size="small">{{ statusText }}</el-tag>
        <span class="log-count">已显示 {{ logs.length }} 条</span>
      </div>
      <div class="log-actions">
        <el-checkbox v-model="autoScroll">自动滚动</el-checkbox>
        <el-button size="small" :icon="Delete" @click="clearLogs">清空</el-button>
        <el-button size="small" type="primary" :icon="Refresh" @click="reconnect">重连</el-button>
      </div>
    </div>
    <div ref="logBody" class="log-body">
      <div v-for="(log, index) in logs" :key="index" class="log-line" :class="levelClass(log)">
        <span class="log-no">{{ index + 1 }}</span>
        <span class="log-text">{{ log }}</span>
      </div>
      <div v-if="!logs.length" class="log-empty">暂无日志，等待后端推送…</div>
    </div>
  </div>
</template>

<script setup lang="ts" name="logRealtime">
import { Delete, Refresh } from "@element-plus/icons-vue";
import { computed, nextTick, onMounted, onUnmounted, ref } from "vue";

const logs = ref<string[]>([]);
const autoScroll = ref(true);
const connected = ref(false);
const logBody = ref<HTMLElement>();

// 最多保留的日志行数，超出丢弃最旧的行，避免内存无限增长
const MAX_LINES = 2000;

let ws: WebSocket | null = null;
let reconnectTimer: number | null = null;
let manualClose = false;

const statusText = computed(() => (connected.value ? "已连接" : "已断开"));
const statusType = computed<"success" | "danger">(() => (connected.value ? "success" : "danger"));

// 解析日志级别用于着色，日志格式：时间 - 级别 - [模块] - 内容
function levelClass(line: string): string {
  const parts = line.split(" - ");
  const level = (parts[1] || "").toUpperCase();
  if (level === "ERROR" || level === "CRITICAL") return "level-error";
  if (level === "WARN" || level === "WARNING") return "level-warn";
  if (level === "DEBUG") return "level-debug";
  return "level-info";
}

function buildWsUrl(): string {
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${location.host}/api/logs/ws`;
}

function scrollToBottom() {
  if (!autoScroll.value) return;
  nextTick(() => {
    if (logBody.value) {
      logBody.value.scrollTop = logBody.value.scrollHeight;
    }
  });
}

function connect() {
  if (ws) {
    ws.close();
    ws = null;
  }
  ws = new WebSocket(buildWsUrl());
  ws.onopen = () => {
    connected.value = true;
  };
  ws.onmessage = event => {
    if (typeof event.data === "string" && event.data) {
      logs.value.push(event.data);
      if (logs.value.length > MAX_LINES) {
        logs.value.splice(0, logs.value.length - MAX_LINES);
      }
      scrollToBottom();
    }
  };
  ws.onclose = () => {
    connected.value = false;
    if (!manualClose) {
      scheduleReconnect();
    }
  };
  ws.onerror = () => {
    connected.value = false;
  };
}

function scheduleReconnect() {
  if (reconnectTimer !== null) return;
  reconnectTimer = window.setTimeout(() => {
    reconnectTimer = null;
    connect();
  }, 3000);
}

function clearLogs() {
  logs.value = [];
}

function reconnect() {
  connect();
}

onMounted(() => {
  connect();
});

onUnmounted(() => {
  manualClose = true;
  if (reconnectTimer !== null) {
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
  }
  if (ws) {
    ws.close();
    ws = null;
  }
});
</script>

<style scoped lang="scss">
.log-realtime {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 0;
  padding: 12px;
  box-sizing: border-box;
}

.log-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.log-status {
  display: flex;
  align-items: center;
  gap: 10px;
}

.log-count {
  color: #909399;
  font-size: 13px;
}

.log-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.log-body {
  flex: 1;
  min-height: 0;
  padding: 12px;
  overflow-y: auto;
  background: #1e1e1e;
  border-radius: 6px;
  box-sizing: border-box;
  font-family: "Consolas", "Monaco", "Courier New", monospace;
  font-size: 13px;
  line-height: 1.7;
}

.log-line {
  display: flex;
  color: #d4d4d4;
  word-break: break-all;
}

.log-no {
  flex-shrink: 0;
  width: 48px;
  color: #6a9955;
  user-select: none;
}

.log-text {
  white-space: pre-wrap;
}

.level-info {
  color: #d4d4d4;
}

.level-debug {
  color: #808080;
}

.level-warn {
  color: #e6c07b;
}

.level-error {
  color: #f07178;
}

.log-empty {
  padding: 40px 0;
  color: #6a737d;
  text-align: center;
}
</style>
