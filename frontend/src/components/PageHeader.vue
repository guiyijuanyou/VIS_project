<script setup lang="ts">
/** 页面标题区：标题层级 + 统计口径说明 + 页面级操作 */
defineProps<{ title: string; subtitle?: string }>()
</script>

<template>
  <div class="page-header">
    <div class="page-header__text">
      <h1 class="page-header__title">{{ title }}</h1>
      <p v-if="subtitle" class="page-header__subtitle">{{ subtitle }}</p>
    </div>
    <div class="page-header__actions">
      <slot name="actions" />
    </div>
  </div>
</template>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
}
.page-header__text { min-width: 0; }
.page-header__title { font-size: var(--text-xl); letter-spacing: .01em; }
.page-header__subtitle {
  margin-top: 6px;
  color: var(--color-text-secondary);
  font-size: var(--text-base);
}
.page-header__actions { display: flex; align-items: center; gap: var(--space-2); }
.page-header__actions:empty { display: none; }
@media (max-width: 720px) {
  .page-header__subtitle { font-size: var(--text-sm); }
}
</style>
