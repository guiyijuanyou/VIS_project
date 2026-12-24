<script setup lang="ts">
withDefaults(defineProps<{ label?: string }>(), { label: '加载中…' })
</script>

<template>
  <div class="loading" role="status" aria-live="polite">{{ label }}</div>
</template>

<style scoped>
.loading { padding-block: var(--space-5); font-size: var(--text-sm); color: var(--color-text-secondary); }
</style>
