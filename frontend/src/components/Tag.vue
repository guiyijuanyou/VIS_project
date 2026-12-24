<script setup lang="ts">
/** 保持状态可读，选中的代码可以单独移除。 */
withDefaults(
  defineProps<{ tone?: 'neutral' | 'brand' | 'positive' | 'negative' | 'warning'; removable?: boolean; title?: string; active?: boolean }>(),
  { tone: 'neutral', removable: false, active: false },
)
const emit = defineEmits<{ (e: 'remove'): void }>()
</script>

<template>
  <span class="tag" :class="[`tag--${tone}`, { 'tag--active': active }]" :title="title">
    <slot />
    <button v-if="removable" class="tag__remove" type="button" :aria-label="title ? '移除 ' + title.replace(/^移除 /, '') : '移除'" @click.stop="emit('remove')">×</button>
  </span>
</template>

<style scoped>
.tag {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  line-height: 1.4;
  white-space: nowrap;
}
.tag--brand, .tag--active { color: var(--color-brand); font-weight: var(--weight-semibold); }
.tag--negative { color: var(--color-negative); }
.tag--warning { color: var(--color-warning-text); }
.tag--positive { color: var(--color-text-secondary); }
.tag__remove {
  display: inline-grid;
  place-items: center;
  min-width: 21px;
  min-height: 23px;
  color: var(--color-text-secondary);
  border: none;
  padding: 0;
  background: transparent;
  font: 17px/1 var(--font-sans);
}
.tag__remove:hover { color: var(--color-text); background: var(--color-surface-alt); }
</style>
