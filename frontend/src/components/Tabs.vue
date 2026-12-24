<script setup lang="ts">
/** 页内视图切换：下划线式，低饱和选中态 */
defineProps<{ items: { key: string; label: string }[]; modelValue: string }>()
const emit = defineEmits<{ (e: 'update:modelValue', value: string): void }>()
</script>

<template>
  <div class="tabs" role="tablist">
    <button
      v-for="item in items"
      :key="item.key"
      type="button"
      role="tab"
      class="tabs__item"
      :class="{ 'tabs__item--active': item.key === modelValue }"
      :aria-selected="item.key === modelValue"
      @click="emit('update:modelValue', item.key)"
    >
      {{ item.label }}
    </button>
  </div>
</template>

<style scoped>
.tabs { display: flex; gap: var(--space-5); }
.tabs__item {
  padding: var(--space-2) 0;
  border: none;
  background: transparent;
  color: var(--color-text-secondary);
  font-size: var(--text-base);
}
.tabs__item:hover { color: var(--color-brand); }
.tabs__item--active {
  color: var(--color-text);
  font-weight: var(--weight-semibold);
  text-decoration: underline;
  text-underline-offset: 5px;
}
</style>
