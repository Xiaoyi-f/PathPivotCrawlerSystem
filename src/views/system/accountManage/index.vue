<template>
  <div class="table-box">
    <ProTable ref="proTable" :columns="columns" :data="tableData" :pagination="false">
      <template #status="scope">
        <el-tag :type="scope.row.status === 1 ? 'success' : 'info'">
          {{ scope.row.status === 1 ? "启用" : "停用" }}
        </el-tag>
      </template>
    </ProTable>
  </div>
</template>

<script setup lang="tsx" name="accountManage">
import { reactive, ref } from "vue";

import ProTable from "@/components/ProTable/index.vue";
import { ColumnProps, ProTableInstance } from "@/components/ProTable/interface";

interface AccountRow {
  id: string;
  username: string;
  role: string;
  email: string;
  status: number;
  lastLogin: string;
}

const proTable = ref<ProTableInstance>();
const tableData = ref<AccountRow[]>([
  {
    id: "1",
    username: "admin",
    role: "超级管理员",
    email: "admin@pathpivot.io",
    status: 1,
    lastLogin: "2026-11-07 10:20:00"
  },
  {
    id: "2",
    username: "ops",
    role: "运维",
    email: "ops@pathpivot.io",
    status: 1,
    lastLogin: "2026-11-06 18:02:11"
  },
  {
    id: "3",
    username: "analyst",
    role: "数据分析",
    email: "analyst@pathpivot.io",
    status: 0,
    lastLogin: "2026-10-28 09:11:45"
  }
]);

const columns = reactive<ColumnProps<AccountRow>[]>([
  { type: "index", label: "#", width: 55 },
  { prop: "username", label: "账号", minWidth: 120 },
  { prop: "role", label: "角色", minWidth: 120 },
  { prop: "email", label: "邮箱", minWidth: 180 },
  { prop: "status", label: "状态", width: 100 },
  { prop: "lastLogin", label: "最近登录", width: 180 }
]);
</script>
