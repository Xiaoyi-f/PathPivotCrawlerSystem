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
              <div
                v-for="item in alarmList"
                :key="item.id"
                class="message-item"
                :class="{ unread: !item.read }"
                @click="onClickItem(item)"
              >
                <span v-if="!item.read" class="unread-dot" />
                <img :src="iconMap[item.type]" alt="" class="message-icon" />
                <div class="message-content">
                  <span class="message-title">{{ item.title }}</span>
                  <span v-if="item.content" class="message-preview">{{ item.content }}</span>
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
              <div
                v-for="item in scheduleList"
                :key="item.id"
                class="message-item"
                :class="{ unread: !item.read }"
                @click="onClickItem(item)"
              >
                <span v-if="!item.read" class="unread-dot" />
                <img :src="iconMap[item.type]" alt="" class="message-icon" />
                <div class="message-content">
                  <span class="message-title">{{ item.title }}</span>
                  <span v-if="item.content" class="message-preview">{{ item.content }}</span>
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
              <div
                v-for="item in systemList"
                :key="item.id"
                class="message-item"
                :class="{ unread: !item.read }"
                @click="onClickItem(item)"
              >
                <span v-if="!item.read" class="unread-dot" />
                <img :src="iconMap[item.type]" alt="" class="message-icon" />
                <div class="message-content">
                  <span class="message-title">{{ item.title }}</span>
                  <span v-if="item.content" class="message-preview">{{ item.content }}</span>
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
import { ElMessage, ElMessageBox } from "element-plus";
import { computed, onMounted, ref } from "vue";

import { CrawlerMessage } from "@/api/interface/crawler";
import { getMessagesApi, readAllMessagesApi, readMessageApi } from "@/api/modules/crawler";
import msg01 from "@/assets/images/msg01.png";
import msg02 from "@/assets/images/msg02.png";
import msg03 from "@/assets/images/msg03.png";

type MsgItem = CrawlerMessage.Item;

const activeName = ref("alarm");

const messages = ref<MsgItem[]>([]);

// 内置常驻说明：各平台定时抓取建议、登录维护周期与 IT 岗位关键词
const BUILTIN_SCHEDULE_MESSAGE: MsgItem = {
  id: "builtin-schedule-guide",
  type: "schedule",
  title: "定时抓取与登录维护指南（IT 岗位）",
  content: [
    "【各平台定时抓取建议】",
    "国聘、求职在线、猎聘、牛客（免登录接口）：风控宽松，建议每天 1 次、条数 30~50 条，可错峰分散在不同时段",
    "智联、前程无忧（需登录，浏览器渲染）：风控最严且耗资源，建议每天最多 1 次、条数 20~30 条，避开整点高峰，多个任务间隔 30 分钟以上",
    "BOSS直聘：走 CDP 一键启动，需保持调试浏览器登录，不建议纳入定时任务",
    "",
    "【重新登录建议】",
    "智联、前程无忧登录态通常 3~7 天失效，建议每 3~5 天重新登录一次",
    "若定时任务出现大量空结果或需登录提示，应立即到数据源管理重新登录后再触发",
    "",
    "【IT 岗位关键词建议】",
    "后端：Java、Python、Go、C++、Node.js、Golang",
    "前端：前端开发、Vue、React、Web 前端、小程序",
    "数据算法：算法工程师、数据分析、大数据、机器学习、AI、NLP",
    "运维基础：运维、DevOps、SRE、云原生、K8s、DBA",
    "测试安全：测试开发、自动化测试、信息安全、网络安全",
    "其他：客户端、iOS、Android、游戏开发、嵌入式",
    "建议每个关键词单独建一条调度，避免混用导致结果过泛"
  ].join("\n"),
  time: "",
  read: true
};

// 内置常驻说明：系统已开启最新发布排序，自动追随最新岗位
const BUILTIN_SYSTEM_MESSAGE: MsgItem = {
  id: "builtin-system-latest",
  type: "system",
  title: "已自动追随最新岗位发布",
  content: [
    "【最新岗位自动追随】",
    "系统已为各平台开启「最新发布」排序，每次抓取自动优先获取当天或最近更新的岗位，保证定时抓取持续有新数据",
    "",
    "【已覆盖平台】",
    "国聘：天然按最新刷新推荐",
    "前程无忧：按发布时间排序",
    "猎聘：最新发布排序",
    "牛客：最新发布排序",
    "智联：按发布时间排序",
    "",
    "【去重保障】",
    "同源同链接的岗位会自动跳过、不重复入库，定时抓取可持续累积新岗位",
    "",
    "BOSS直聘走 CDP 手动抓取，排序由你在浏览器中手动选择"
  ].join("\n"),
  time: "",
  read: true
};

const iconMap: Record<string, string> = {
  alarm: msg01,
  schedule: msg02,
  system: msg03
};

const alarmList = computed(() => messages.value.filter(i => i.type === "alarm"));
const scheduleList = computed(() => [BUILTIN_SCHEDULE_MESSAGE, ...messages.value.filter(i => i.type === "schedule")]);
const systemList = computed(() => [BUILTIN_SYSTEM_MESSAGE, ...messages.value.filter(i => i.type === "system")]);
const unreadCount = computed(() => messages.value.filter(i => !i.read).length);

const loadMessages = async () => {
  try {
    const res = await getMessagesApi();
    messages.value = res.data.list || [];
  } catch {
    // 静默失败，消息中心保持空态
  }
};

const onClickItem = async (item: MsgItem) => {
  if (!item.read) {
    try {
      await readMessageApi(item.id);
      item.read = true;
    } catch {
      // 标记失败不阻塞查看
    }
  }
  if (item.content) {
    ElMessageBox.alert(item.content.split("\n").join("<br/>"), item.title, {
      confirmButtonText: "知道了",
      dangerouslyUseHTMLString: true
    });
  }
};

const markAllRead = async () => {
  if (!unreadCount.value) return;
  try {
    await readAllMessagesApi();
    messages.value.forEach(m => (m.read = true));
    ElMessage.success("已全部标为已读");
  } catch {
    ElMessage.error("操作失败，请稍后重试");
  }
};

onMounted(loadMessages);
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
    cursor: pointer;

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

      .message-preview {
        margin-bottom: 5px;
        overflow: hidden;
        font-size: 12px;
        color: var(--el-text-color-regular);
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
