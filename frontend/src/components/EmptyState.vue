<script setup lang="ts">
/** 空结果：说明“当前条件下没有数据”，不显示为 0 */
withDefaults(defineProps<{ title?: string; hint?: string }>(), {
  title: '当前条件下没有数据',
  hint: '请放宽条件或清除筛选。',
})
</script>

<template>
  <div class="empty">
    <svg class="empty__icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.3" aria-hidden="true">
      <rect x="3.5" y="5.5" width="17" height="13" rx="1.5" />
      <path d="M3.5 10.5h17M8 15h3" stroke-linecap="round" />
    </svg>
    <div class="empty__text">
      <strong class="empty__title">{{ title }}</strong>
      <span v-if="hint" class="empty__hint">{{ hint }}</span>
    </div>
    <slot />
  </div>
</template>

<style scoped>
.empty {
  display: flex;
  align-items: flex-start;
  gap: var(--space-3);
  padding: var(--space-4) 0;
  color: var(--color-text-secondary);
}
.empty__icon { flex: none; margin-top: 1px; color: var(--color-text-muted); }
.empty__text { display: flex; flex-direction: column; gap: 2px; }
.empty__title { font-weight: var(--weight-medium); color: var(--color-text); }
.empty__hint { font-size: var(--text-sm); }
</style>
