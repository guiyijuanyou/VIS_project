<script setup lang="ts">
/** 相邻指标共用一套标签、数值和口径排版。 */
defineProps<{ label: string; value: string; unit?: string; caption?: string; tone?: 'default' | 'positive' | 'negative' | 'warning' }>()
</script>

<template>
  <div class="metric">
    <span class="metric__label">{{ label }}</span>
    <span class="metric__value num" :class="tone && tone !== 'default' ? `metric__value--${tone}` : undefined">
      {{ value }}
      <span v-if="unit" class="metric__unit">{{ unit }}</span>
    </span>
    <span v-if="caption" class="metric__caption">{{ caption }}</span>
  </div>
</template>

<style scoped>
.metric {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}
.metric__label, .metric__unit { font-size: var(--text-sm); color: var(--color-text-secondary); }
.metric__value {
  font-size: var(--text-2xl);
  line-height: 1.25;
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: -.025em;
}
.metric__value--positive { color: var(--color-positive); }
.metric__value--negative { color: var(--color-negative); }
.metric__value--warning { color: var(--color-warning-text); }
.metric__unit { font-weight: var(--weight-normal); }
.metric__caption { font-size: var(--text-xs); color: var(--color-text-muted); }
</style>
