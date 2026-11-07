<template>
  <div class="message">
    <el-popover placement="bottom" :width="360" trigger="click">
      <template #reference>
        <el-badge :value="unreadCount || undefined" :hidden="unreadCount === 0" :max="99" class="message-badge">
          <i class="iconfont icon-xiaoxi toolBar-icon"></i>
        </el-badge>
      </template>

      <div class="message-panel">
        <div class="message-toolbar">
          <span class="toolbar-title">消息中心</span>
          <el-button type="primary" link :disabled="!unreadCount" @click="markAllRead">一键已读</el-button>
        </div>

        <el-tabs v-model="activeName">
          <el-tab-pane :label="`告警(${alarmList.length})`" name="alarm">
            <div v-if="alarmList.length" class="message-list">
              <div v-for="item in alarmList" :key="item.id" class="message-item" :class="{ unread: !item.read }">
                <span v-if="!item.read" class="unread-dot" />
                <img :src="item.icon" alt="" class="message-icon" />
                <div class="message-content">
                  <span class="message-title">{{ item.title }}</span>
                  <span class="message-date">{{ item.time }}</span>
                </div>
              </div>
            </div>
            <div v-else class="message-empty">
              <img src="@/assets/images/notData.png" alt="notData" />
              <div>暂无告警消息</div>
            </div>
          </el-tab-pane>

          <el-tab-pane :label="`调度(${scheduleList.length})`" name="schedule">
            <div v-if="scheduleList.length" class="message-list">
              <div v-for="item in scheduleList" :key="item.id" class="message-item" :class="{ unread: !item.read }">
                <span v-if="!item.read" class="unread-dot" />
                <img :src="item.icon" alt="" class="message-icon" />
                <div class="message-content">
                  <span class="message-title">{{ item.title }}</span>
                  <span class="message-date">{{ item.time }}</span>
                </div>
              </div>
            </div>
            <div v-else class="message-empty">
              <img src="@/assets/images/notData.png" alt="notData" />
              <div>暂无调度消息</div>
            </div>
          </el-tab-pane>

          <el-tab-pane :label="`系统(${systemList.length})`" name="system">
            <div v-if="systemList.length" class="message-list">
              <div v-for="item in systemList" :key="item.id" class="message-item" :class="{ unread: !item.read }">
                <span v-if="!item.read" class="unread-dot" />
                <img :src="item.icon" alt="" class="message-icon" />
                <div class="message-content">
                  <span class="message-title">{{ item.title }}</span>
                  <span class="message-date">{{ item.time }}</span>
                </div>
              </div>
            </div>
            <div v-else class="message-empty">
              <img src="@/assets/images/notData.png" alt="notData" />
              <div>暂无系统消息</div>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </el-popover>
  </div>
</template>

<script setup lang="ts">
import { ElMessage } from "element-plus";
import { computed, reactive, ref } from "vue";

import msg01 from "@/assets/images/msg01.png";
import msg02 from "@/assets/images/msg02.png";
import msg03 from "@/assets/images/msg03.png";

interface MsgItem {
  id: string;
  title: string;
  time: string;
  icon: string;
  read: boolean;
  type: "alarm" | "schedule" | "system";
}

const activeName = ref("alarm");

const messages = reactive<MsgItem[]>([
  {
    id: "1",
    type: "alarm",
    title: "行情 Tick 抓取失败：目标站 403",
    time: "3 分钟前",
    icon: msg01,
    read: false
  },
  {
    id: "2",
    type: "alarm",
    title: "Mongo 积压超过 5000，请关注清洗作业",
    time: "12 分钟前",
    icon: msg02,
    read: false
  },
  {
    id: "3",
    type: "alarm",
    title: "节点 worker-hangzhou-01 心跳超时",
    time: "40 分钟前",
    icon: msg03,
    read: false
  }
]);

const alarmList = computed(() => messages.filter(i => i.type === "alarm"));
const scheduleList = computed(() => messages.filter(i => i.type === "schedule"));
const systemList = computed(() => messages.filter(i => i.type === "system"));
const unreadCount = computed(() => messages.filter(i => !i.read).length);

const markAllRead = () => {
  messages.forEach(item => {
    item.read = true;
  });
  ElMessage.success("已全部标为已读");
};
</script>

<style scoped lang="scss">
.message {
  overflow: visible;
}

.message-badge {
  display: inline-flex;
  padding-right: 4px;
  overflow: visible;
  :deep(.el-badge__content) {
    top: 2px;
    right: 2px;
    z-index: 10;
    height: 16px;
    padding: 0 5px;
    font-size: 11px;
    line-height: 16px;
    background-color: #f56c6c;
    border: none;
  }
}

.message-panel {
  .message-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 4px;
    .toolbar-title {
      font-size: 14px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }
  }
}

.message-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 240px;
  line-height: 45px;
  color: var(--el-text-color-secondary);
}

.message-list {
  display: flex;
  flex-direction: column;
  max-height: 320px;
  overflow: auto;

  .message-item {
    position: relative;
    display: flex;
    align-items: center;
    padding: 14px 0 14px 8px;
    border-bottom: 1px solid var(--el-border-color-light);

    &:last-child {
      border: none;
    }

    &.unread .message-title {
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    .unread-dot {
      position: absolute;
      top: 28px;
      left: 0;
      width: 6px;
      height: 6px;
      background: #f56c6c;
      border-radius: 50%;
    }

    .message-icon {
      width: 40px;
      height: 40px;
      margin: 0 14px 0 8px;
    }

    .message-content {
      display: flex;
      flex: 1;
      flex-direction: column;
      min-width: 0;

      .message-title {
        margin-bottom: 5px;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .message-date {
        font-size: 12px;
        color: var(--el-text-color-secondary);
      }
    }
  }
}
</style>
