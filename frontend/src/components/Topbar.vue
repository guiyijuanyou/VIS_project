<script setup lang="ts">
defineProps<{ title: string; summary: string; activeCount: number; source: string; dataVersion?: string }>()
defineEmits<{ reset: [] }>()
</script>

<template>
  <header class="topbar">
    <strong class="topbar__title">{{ title }}</strong>
    <span class="source" :class="{ simulated: source.includes('模拟') }">{{ source }} · {{ dataVersion ?? '—' }}</span>
    <span class="summary" :title="summary">{{ summary }}</span>
    <button class="btn" type="button" :disabled="activeCount === 0" @click="$emit('reset')">清除筛选</button>
  </header>
</template>

<style scoped>
.topbar {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  min-height: var(--topbar-height);
  padding: var(--space-2) var(--space-6);
  background: var(--color-surface);
  border-bottom: var(--border-width) solid var(--color-border);
  position: sticky;
  top: 0;
  z-index: 10;
  white-space: nowrap;
}
.source {
  padding: 3px var(--space-2);
  font-size: var(--text-xs);
  color: var(--color-brand);
  background: var(--color-brand-soft);
  border-radius: var(--radius-sm);
}
.simulated { color: var(--color-warning-text); background: var(--color-warning-soft); }
.summary {
  margin-left: auto;
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
}
@media (max-width: 720px) {
  .topbar { gap: var(--space-2); padding: var(--space-2) var(--space-3); }
  .topbar__title { display: none; }
  .btn { padding: 0 var(--space-1); }
}
</style>
