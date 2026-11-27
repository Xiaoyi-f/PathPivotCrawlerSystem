<template>
  <div class="source-page">
    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>内置招聘平台数据源（{{ sources.length }} 个）</span>
          <el-button link type="primary" @click="load">刷新</el-button>
        </div>
      </template>

      <el-alert type="warning" :closable="false" show-icon class="risk-tip">
        <template #title> 为保护账号安全，请低频使用、控制单次抓取规模，避免短时间高频批量抓取 </template>
      </el-alert>

      <el-table v-loading="loading" :data="sources" border stripe empty-text="暂无数据源，请确认后端已启动">
        <el-table-column prop="name" label="平台" min-width="120" fixed="left" />
        <el-table-column label="抓取方式" width="120">
          <template #default="{ row }">
            <el-tag :type="row.cdp_only ? 'danger' : row.type === 'playwright' ? 'warning' : 'success'" effect="plain">
              {{ row.cdp_only ? "CDP浏览器" : row.type === "playwright" ? "浏览器" : "接口" }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="site_type" label="站点类型" width="140" />
        <el-table-column prop="description" label="说明" min-width="220" show-overflow-tooltip />
        <el-table-column label="登录要求" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.cdp_only" type="danger" size="small">一键启动</el-tag>
            <el-tag v-else-if="row.login_required" type="danger" size="small">需登录</el-tag>
            <el-tag v-else type="info" size="small">免登录</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="登录态" width="100">
          <template #default="{ row }">
            <el-tag v-if="row.cdp_only" type="info" size="small">浏览器登录</el-tag>
            <el-tag v-else-if="row.has_login_state" type="success" size="small">已登录</el-tag>
            <el-tag v-else type="info" size="small">未登录</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="base_url" label="站点地址" min-width="220" show-overflow-tooltip />
      </el-table>

      <!-- 登录 / Cookie 操作统一放到表格下方，按平台一行排列 -->
      <div v-if="actionableSources.length" class="login-actions">
        <span class="login-actions__label">登录 / Cookie：</span>
        <el-button
          v-for="row in actionableSources"
          :key="row.key"
          :type="row.cookie_import_supported ? 'primary' : 'warning'"
          size="small"
          :loading="loggingKey === row.key"
          @click="doAction(row)"
        >
          {{ row.name }} · {{ actionLabel(row) }}
        </el-button>
      </div>
    </el-card>

    <!-- 数据源登录对话框：后端弹窗后，用户登录完回来确认 -->
    <el-dialog
      v-model="loginDialog.visible"
      :title="`登录 ${loginDialog.name}`"
      width="520px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="false"
    >
      <el-alert type="info" :closable="false" show-icon>
        <template #title> 后端已在本机弹出浏览器窗口，请在窗口中完成「{{ loginDialog.name }}」的登录 </template>
        <template #default> 登录成功后回到这里点击「我已完成登录」，系统会自动抓取并保存登录态，然后关闭窗口 </template>
      </el-alert>
      <template #footer>
        <el-button @click="cancelLogin">取消登录</el-button>
        <el-button type="primary" :loading="confirming" @click="confirmLogin">我已完成登录</el-button>
      </template>
    </el-dialog>

    <!-- 导入 Cookie 对话框：用于反爬无法弹窗登录的平台 -->
    <el-dialog
      v-model="cookieDialog.visible"
      :title="`导入 Cookie - ${cookieDialog.name}`"
      width="640px"
      :close-on-click-modal="false"
    >
      <el-alert type="warning" :closable="false" show-icon>
        <template #title>如何获取 Cookie</template>
        <template #default>
          1. 在浏览器正常登录「{{ cookieDialog.name }}」； 2. 用 Cookie-Editor / EditThisCookie 等扩展导出该站点的 Cookie； 3.
          把导出的 JSON 数组完整粘贴到下方文本框，点击导入
        </template>
      </el-alert>
      <el-input
        v-model="cookieDialog.text"
        type="textarea"
        :rows="10"
        class="cookie-textarea"
        placeholder='[{"name":"__zp_stoken__","value":"...","domain":".zhipin.com","path":"/","expirationDate":...,"secure":true,"httpOnly":true}]'
      />
      <template #footer>
        <el-button @click="cookieDialog.visible = false">取消</el-button>
        <el-button type="primary" :loading="importing" @click="submitCookieImport">导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts" name="sourceList">
import { ElMessage } from "element-plus";
import { computed, onMounted, reactive, ref } from "vue";

import { Backend } from "@/api/interface/crawler";
import { cancelLoginApi, confirmLoginApi, getBackendSourcesApi, importCookieApi, loginSourceApi } from "@/api/modules/crawler";

const sources = ref<Backend.Source[]>([]);
const loading = ref(false);
const loggingKey = ref("");
const confirming = ref(false);

const loginDialog = reactive({
  visible: false,
  name: "",
  sessionId: ""
});

const load = async () => {
  loading.value = true;
  try {
    const res = await getBackendSourcesApi();
    sources.value = res.data || [];
  } finally {
    loading.value = false;
  }
};

const doLogin = async (row: Backend.Source) => {
  if (loggingKey.value) return;
  loggingKey.value = row.key;
  try {
    const res = await loginSourceApi({ source_key: row.key });
    const sessionId = res.data?.session_id;
    if (!sessionId) {
      ElMessage.error("登录会话启动失败，请确认后端已重启到最新代码");
      return;
    }
    loginDialog.sessionId = sessionId;
    loginDialog.name = row.name;
    loginDialog.visible = true;
  } catch {
    ElMessage.error("登录窗口启动失败，请确认后端服务正常");
  } finally {
    loggingKey.value = "";
  }
};

const confirmLogin = async () => {
  if (!loginDialog.sessionId) {
    ElMessage.warning("登录会话未建立，请关闭对话框后重新点击登录");
    return;
  }
  confirming.value = true;
  try {
    await confirmLoginApi({ session_id: loginDialog.sessionId });
    ElMessage.success(`「${loginDialog.name}」登录态已保存`);
    loginDialog.visible = false;
    loginDialog.sessionId = "";
    await load();
  } catch {
    // 保存失败（会话失效/浏览器已关闭等），拦截器已给出提示，保留对话框让用户决定是否重试
  } finally {
    confirming.value = false;
  }
};

const cancelLogin = async () => {
  if (loginDialog.sessionId) {
    try {
      await cancelLoginApi({ session_id: loginDialog.sessionId });
    } catch {
      // 忽略取消接口异常，窗口关闭即可
    }
  }
  loginDialog.visible = false;
  loginDialog.sessionId = "";
};

const cookieDialog = reactive({
  visible: false,
  key: "",
  name: "",
  text: ""
});
const importing = ref(false);

const openCookieImport = (row: Backend.Source) => {
  cookieDialog.key = row.key;
  cookieDialog.name = row.name;
  cookieDialog.text = "";
  cookieDialog.visible = true;
};

const submitCookieImport = async () => {
  const text = cookieDialog.text.trim();
  if (!text) {
    ElMessage.warning("请先粘贴 Cookie JSON");
    return;
  }
  let cookies: Array<Record<string, any>>;
  try {
    cookies = JSON.parse(text);
  } catch {
    ElMessage.error("Cookie 内容不是合法 JSON，请粘贴 JSON 数组");
    return;
  }
  if (!Array.isArray(cookies)) {
    ElMessage.error("Cookie 内容应为 JSON 数组，例如 [{name, value, domain, ...}]");
    return;
  }
  importing.value = true;
  try {
    const res = await importCookieApi({ source_key: cookieDialog.key, cookies });
    ElMessage.success(`已导入 ${res.data.count} 个 Cookie`);
    cookieDialog.visible = false;
    await load();
  } catch {
    // 导入失败，拦截器已给出提示
  } finally {
    importing.value = false;
  }
};

// 需要登录或导入 Cookie 的平台，统一在表格下方操作（BOSS 走 CDP 一键启动，无需在此管理）
const actionableSources = computed(() =>
  sources.value.filter(row => !row.cdp_only && (row.login_supported || row.cookie_import_supported))
);

const actionLabel = (row: Backend.Source) => {
  if (row.cookie_import_supported) {
    return row.has_login_state ? "更新Cookie" : "导入Cookie";
  }
  return row.has_login_state ? "重新登录" : "登录";
};

const doAction = (row: Backend.Source) => {
  if (row.cookie_import_supported) {
    openCookieImport(row);
  } else if (row.login_supported) {
    doLogin(row);
  }
};

onMounted(load);
</script>

<style scoped lang="scss">
.source-page {
  .card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 15px;
    font-weight: 600;
  }

  .no-login {
    color: var(--el-text-color-placeholder);
  }

  .risk-tip {
    margin-bottom: 14px;
  }

  .login-actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 10px;
    margin-top: 16px;
    padding-top: 14px;
    border-top: 1px solid var(--el-border-color-lighter);

    &__label {
      font-size: 13px;
      color: var(--el-text-color-secondary);
    }
  }
}
</style>
