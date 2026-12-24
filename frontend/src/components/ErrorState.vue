<script setup lang="ts">
defineEmits<{ retry: [] }>()

/** 错误态：说明失败原因与后果，不引导用户以模拟数据顶替 */
withDefaults(defineProps<{ title?: string; message?: string; hint?: string }>(), {
  title: '数据加载失败',
  message: '',
  hint: '',
})
</script>

<template>
  <div class="error" role="alert">
    <svg class="error__icon" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true">
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 8v5M12 15.6v.6" stroke-linecap="round" />
    </svg>
    <div class="error__text">
      <strong class="error__title">{{ title }}</strong>
      <span v-if="message" class="error__message mono">{{ message }}</span>
      <span v-if="hint" class="error__hint">{{ hint }}</span>
    </div>
    <button type="button" class="btn" style="margin-left:auto; flex:none" @click="$emit('retry')">重试</button>
  </div>
</template>

<style scoped>
.error {
  display: flex;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: var(--space-2);
  padding: var(--space-4) 0;
  color: var(--color-negative);
}
.error__icon { flex: none; margin-top: 2px; }
.error__text { flex: 1 1 180px; min-width: 0; display: grid; gap: var(--space-1); }
.error__message, .error__hint {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  overflow-wrap: anywhere;
}
</style>
