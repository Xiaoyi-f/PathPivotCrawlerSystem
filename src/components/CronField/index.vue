<template>
  <div class="cron-field">
    <el-input
      :model-value="modelValue"
      class="cron-input"
      clearable
      :placeholder="placeholder"
      @update:model-value="emit('update:modelValue', $event)"
    />
    <div class="cron-hint">
      <span class="desc">{{ hintText }}</span>
      <span class="format">格式：秒 分 时 日 月 周</span>
    </div>
    <div v-if="showTemplates" class="cron-templates">
      <el-tag
        v-for="t in CRON_TEMPLATES"
        :key="t.expr"
        class="cron-tag"
        :effect="modelValue === t.expr ? 'dark' : 'plain'"
        :type="modelValue === t.expr ? 'primary' : 'info'"
        @click="emit('update:modelValue', t.expr)"
      >
        {{ t.label }}
      </el-tag>
    </div>
  </div>
</template>

<script setup lang="ts" name="CronField">
import { computed } from "vue";

import { CRON_TEMPLATES, describeCron } from "@/utils/cron";

const props = withDefaults(
  defineProps<{
    modelValue?: string;
    placeholder?: string;
    showTemplates?: boolean;
  }>(),
  {
    modelValue: "",
    placeholder: "例如 0 0 8 * * *",
    showTemplates: true
  }
);

const emit = defineEmits<{
  "update:modelValue": [value: string];
}>();

const hintText = computed(() => {
  if (!props.modelValue?.trim()) return "选择模板或手动填写 Cron";
  const desc = describeCron(props.modelValue);
  return desc || "当前表达式";
});
</script>

<style scoped lang="scss">
.cron-field {
  width: 100%;
}

.cron-input {
  :deep(.el-input__inner) {
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 14px;
    letter-spacing: 0.04em;
  }
}

.cron-hint {
  display: flex;
  gap: 12px;
  align-items: center;
  justify-content: space-between;
  margin-top: 6px;
  font-size: 12px;
  line-height: 1.4;
  color: var(--el-text-color-secondary);

  .desc {
    font-weight: 600;
    color: var(--el-color-primary);
  }
}

.cron-templates {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.cron-tag {
  cursor: pointer;
  user-select: none;
}
</style>
