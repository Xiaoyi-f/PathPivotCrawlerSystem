<template>
  <div class="pp-collect">
    <!-- 采集表单 -->
    <el-card class="collect-card" shadow="never">
      <div class="health-bar">
        <span class="health-dot" :class="healthy ? 'ok' : 'down'" />
        <span class="health-text">后端服务{{ healthy ? "已连接" : "未连接" }}</span>
        <el-button v-if="!healthy" link type="primary" @click="checkHealth">重试连接</el-button>
      </div>

      <el-form :inline="true" class="collect-form">
        <el-form-item label="数据源">
          <el-select v-model="form.source_key" placeholder="选择招聘平台" style="width: 190px" @change="onSourceChange">
            <el-option v-for="s in sources" :key="s.key" :label="s.name" :value="s.key">
              <div class="source-option">
                <span>{{ s.name }}</span>
                <el-tag v-if="s.login_required" size="small" type="warning" class="ml6">
                  {{ s.cookie_import_supported ? "需Cookie" : "需登录" }}
                </el-tag>
              </div>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="关键词">
          <el-input v-model="form.keyword" placeholder="如 Java / Python" style="width: 170px" clearable />
        </el-form-item>
        <el-form-item label="城市">
          <el-input v-model="form.city" placeholder="如 北京（可空）" style="width: 150px" clearable />
        </el-form-item>
        <el-form-item label="条数">
          <el-input-number v-model="form.limit" :min="1" :max="200" style="width: 110px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="crawling" @click="doCrawl">
            <el-icon class="mr4"><Search /></el-icon>开始采集
          </el-button>
          <el-button :disabled="!results.length" :loading="cleaning" @click="doClean">清洗导出</el-button>
          <el-button type="success" plain :loading="bossCdpLoading" @click="doBossCdp">
            <el-icon class="mr4"><Lightning /></el-icon>BOSS 一键启动
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 采集结果 -->
    <el-card class="result-card" shadow="never">
      <template #header>
        <div class="result-header">
          <span class="result-title">采集结果</span>
          <span v-if="resultMeta" class="result-meta">
            本次「{{ resultMeta.source }} · {{ resultMeta.keyword }}」共 {{ resultMeta.count }} 条
            <span v-if="resultMeta.raw_file">｜ 原始数据：{{ resultMeta.raw_file }}</span>
          </span>
        </div>
      </template>

      <el-table
        v-loading="crawling"
        :data="results"
        border
        stripe
        height="520"
        empty-text="选择平台并输入关键词，点击「开始采集」"
      >
        <el-table-column type="index" label="#" width="50" fixed="left" />
        <el-table-column prop="job_title" label="职位" min-width="170" fixed="left" show-overflow-tooltip />
        <el-table-column prop="company_name" label="公司" min-width="140" show-overflow-tooltip />
        <el-table-column prop="salary" label="薪资" width="110" />
        <el-table-column prop="city" label="城市" width="90" />
        <el-table-column prop="experience" label="经验" width="90" />
        <el-table-column prop="education" label="学历" width="90" />
        <el-table-column label="技能" min-width="170">
          <template #default="{ row }">
            <el-tag v-for="s in row.skills || []" :key="s" size="small" effect="plain" class="skill-tag">{{ s }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="职位描述" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">{{ row.job_desc }}</template>
        </el-table-column>
        <el-table-column label="任职要求" min-width="220" show-overflow-tooltip>
          <template #default="{ row }">{{ row.job_requirements }}</template>
        </el-table-column>
        <el-table-column prop="published_at" label="发布" width="110" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts" name="home">
import { Lightning, Search } from "@element-plus/icons-vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { onMounted, onUnmounted, reactive, ref } from "vue";
import { useRouter } from "vue-router";

import { Backend } from "@/api/interface/crawler";
import { bossCdpApi, cleanJdApi, crawlJdApi, getBackendSourcesApi, healthApi } from "@/api/modules/crawler";

const sources = ref<Backend.Source[]>([]);
const results = ref<Backend.Jd[]>([]);
const resultMeta = ref<{ source: string; keyword: string; count: number; raw_file: string }>();
const crawling = ref(false);
const cleaning = ref(false);
const bossCdpLoading = ref(false);
const healthy = ref(false);
const router = useRouter();

const form = reactive<Backend.CrawlParams>({
  source_key: "",
  keyword: "",
  city: "",
  page: 1,
  limit: 20
});

// 当前选中数据源的登录提示
const currentSource = () => sources.value.find(s => s.key === form.source_key);

const loadSources = async () => {
  try {
    const res = await getBackendSourcesApi();
    // BOSS 已单独走 CDP 一键启动，不进入普通采集下拉框
    sources.value = (res.data || []).filter(s => !s.cdp_only);
    if (sources.value.length) form.source_key = sources.value[0].key;
  } catch {
    ElMessage.error("数据源加载失败，请确认后端已启动");
  }
};

const healthTimer = ref<number>();

const checkHealth = async () => {
  const wasHealthy = healthy.value;
  try {
    await healthApi();
    healthy.value = true;
  } catch {
    healthy.value = false;
  }
  // 仅在后端由“已连接”翻转为“未连接”时提示一次，避免每次轮询都打扰
  if (wasHealthy && !healthy.value) ElMessage.warning("后端服务连接已断开，请检查后端是否仍在运行");
};

const onSourceChange = () => {
  const src = currentSource();
  if (!src || src.has_login_state) return;
  if (src.cookie_import_supported) {
    ElMessage.warning(`「${src.name}」需要登录 Cookie，请先到「数据源管理」导入 Cookie`);
  } else if (src.login_required) {
    ElMessage.warning(`「${src.name}」需要登录态，请先到「数据源管理」完成登录`);
  }
};

const doCrawl = async () => {
  if (!form.source_key) return ElMessage.warning("请选择数据源");
  if (!form.keyword) return ElMessage.warning("请输入关键词");

  const src = currentSource();
  if (src && !src.has_login_state) {
    if (src.cookie_import_supported) {
      return ElMessage.warning(`「${src.name}」需要登录 Cookie，请先到「数据源管理」导入 Cookie`);
    }
    if (src.login_required) {
      return ElMessage.warning(`「${src.name}」需要登录态，请先到「数据源管理」完成登录`);
    }
  }

  crawling.value = true;
  try {
    const res = await crawlJdApi({
      source_key: form.source_key,
      keyword: form.keyword,
      city: form.city || undefined,
      page: form.page,
      limit: form.limit
    });
    const data = res.data;
    results.value = data.items || [];
    resultMeta.value = {
      source: data.source,
      keyword: data.keyword,
      count: data.count,
      raw_file: data.raw_file
    };
    if (data.status === "ok") {
      ElMessage.success(`采集完成，共 ${data.count} 条`);
      return;
    }
    const err = data.error;
    if (err && err.recoverable && (err.code === "login_required" || err.code === "login_expired")) {
      ElMessageBox.confirm(`${err.reason}，是否前往「数据源管理」重新登录？`, "采集失败", {
        confirmButtonText: "去重新登录",
        cancelButtonText: "取消",
        type: "warning"
      })
        .then(() => router.push("/source/list"))
        .catch(() => void 0);
    } else if (err) {
      ElMessage.error(`采集失败：${err.reason}`);
    } else {
      ElMessage.warning("采集到 0 条：关键词可能无匹配结果，试试更换关键词");
    }
  } catch {
    ElMessage.error("采集失败，请查看后端日志（可能触发反爬或需登录）");
  } finally {
    crawling.value = false;
  }
};

// BOSS 一键启动引导文案（账号安全 + 两步准备）
const bossGuideHtml = `
  <div style="line-height:1.9;font-size:14px">
    <p style="margin:0 0 8px;font-weight:600">抓取前请完成下面 2 步（为保护你的 BOSS 账号安全）</p>
    <p style="margin:0 0 4px">1. 关闭现有 Edge/Chrome，用「调试模式」启动浏览器，在命令行执行：</p>
    <p style="margin:0 0 8px;background:#f5f7fa;padding:8px 10px;border-radius:6px;font-family:monospace;font-size:12px;word-break:break-all;color:#409eff">
      msedge --remote-debugging-port=9222 --user-data-dir="C:\\boss-cdp-profile"
    </p>
    <p style="margin:0 0 8px">2. 在弹出的浏览器里登录 <b>BOSS直聘</b>，进入职位搜索页即可。</p>
    <p style="margin:0;color:#e6a23c;font-size:13px">账号安全：单次最多抓 20 条，详情间隔 2~4 秒，请勿短时间反复启动，避免触发风控。</p>
  </div>
`;

const doBossCdp = async () => {
  if (!form.keyword) return ElMessage.warning("请输入关键词");

  try {
    await ElMessageBox.confirm(bossGuideHtml, "BOSS 一键启动（CDP 真浏览器）", {
      dangerouslyUseHTMLString: true,
      confirmButtonText: "已开好，开始抓取",
      cancelButtonText: "取消",
      type: "info"
    });
  } catch {
    return;
  }

  bossCdpLoading.value = true;
  try {
    const res = await bossCdpApi({
      keyword: form.keyword,
      city: form.city || undefined,
      limit: Math.min(form.limit ?? 20, 20)
    });
    const data = res.data;
    results.value = data.items || [];
    resultMeta.value = {
      source: data.source,
      keyword: data.keyword,
      count: data.count,
      raw_file: data.raw_file
    };
    if (data.status === "ok") {
      ElMessage.success(`BOSS 采集完成，共 ${data.count} 条（含职位描述）`);
      return;
    }
    const err = data.error;
    if (err && err.recoverable && err.code === "cdp_not_running") {
      ElMessageBox.alert(bossGuideHtml, "未检测到调试浏览器", {
        dangerouslyUseHTMLString: true,
        confirmButtonText: "我知道了",
        type: "warning"
      });
    } else if (err && err.recoverable && err.code === "login_expired") {
      ElMessage.warning(`${err.reason}，请回到调试浏览器重新登录 BOSS 后再试`);
    } else if (err) {
      ElMessage.error(`BOSS 采集失败：${err.reason}`);
    } else {
      ElMessage.warning("BOSS 采集到 0 条：关键词可能无匹配结果，试试更换关键词");
    }
  } catch {
    ElMessage.error("BOSS 采集失败，请确认调试浏览器已启动并登录（端口 9222）");
  } finally {
    bossCdpLoading.value = false;
  }
};

const doClean = async () => {
  cleaning.value = true;
  try {
    const res = await cleanJdApi({ source_key: form.source_key, filename: "cleaned" });
    const data = res.data;
    ElMessage.success(`清洗完成，共 ${data.total} 条，已导出 CSV / JSON`);
  } catch {
    ElMessage.error("清洗失败，请确认已采集到数据");
  } finally {
    cleaning.value = false;
  }
};

onMounted(() => {
  checkHealth();
  loadSources();
  // 每 10 秒心跳探测后端存活，宕机后自动置灰，避免状态停留在“已连接”
  healthTimer.value = window.setInterval(checkHealth, 10000);
});

onUnmounted(() => {
  if (healthTimer.value) window.clearInterval(healthTimer.value);
});
</script>

<style scoped lang="scss">
.pp-collect {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.collect-card {
  border: 1px solid var(--el-border-color-light);
  border-radius: 12px;
}

.health-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
  padding: 8px 12px;
  border-radius: 8px;
  background: var(--el-fill-color-light);

  .health-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;

    &.ok {
      background: #10b981;
      box-shadow: 0 0 6px #10b981;
    }

    &.down {
      background: #ef4444;
    }
  }

  .health-text {
    font-size: 13px;
    color: var(--el-text-color-secondary);
  }
}

.collect-form {
  :deep(.el-form-item) {
    margin-bottom: 8px;
  }
}

.source-option {
  display: flex;
  align-items: center;
}

.result-card {
  border: 1px solid var(--el-border-color-light);
  border-radius: 12px;
}

.result-header {
  display: flex;
  align-items: baseline;
  gap: 12px;

  .result-title {
    font-size: 15px;
    font-weight: 600;
  }

  .result-meta {
    font-size: 13px;
    color: var(--el-text-color-secondary);
  }
}

.skill-tag {
  margin: 2px 4px 2px 0;
}

.mr4 {
  margin-right: 4px;
}

.ml6 {
  margin-left: 6px;
}
</style>
