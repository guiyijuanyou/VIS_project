<script setup lang="ts">
/** 图表容器：统一标题、口径说明、右上角元信息与内容留白 */
defineProps<{ title: string; hint?: string; meta?: string }>()
</script>

<template>
  <section class="chart">
    <header class="chart__head">
      <div class="chart__titles">
        <h2 class="chart__title">{{ title }}</h2>
        <p v-if="hint" class="chart__hint">{{ hint }}</p>
      </div>
      <div class="chart__meta">
        <slot name="meta">
          <span v-if="meta" class="chart__meta-text">{{ meta }}</span>
        </slot>
      </div>
    </header>
    <div class="chart__body">
      <slot />
    </div>
  </section>
</template>

<style scoped>
.chart {
  min-width: 0;
  padding-top: var(--space-5);
  border-top: 1px solid var(--color-border);
}
.chart__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2) var(--space-4);
  margin-bottom: var(--space-4);
}
.chart__titles, .chart__body { min-width: 0; }
.chart__title { font-size: var(--text-lg); }
.chart__hint, .chart__meta-text {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}
.chart__hint { margin-top: var(--space-1); }
.chart__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  flex: none;
  max-width: 100%;
}
.chart__meta:empty { display: none; }
@media (max-width: 620px) {
  .chart { padding-top: var(--space-4); }
  .chart__head { flex-wrap: wrap; }
}
</style>
