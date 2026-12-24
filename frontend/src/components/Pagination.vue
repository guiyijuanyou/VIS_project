<script setup lang="ts">
import { ref, watch } from 'vue'
import { formatCount } from '@/utils/format'

const props = defineProps<{ page: number; pageSize: number; total: number; maxPage: number }>()
const emit = defineEmits<{ change: [page: number] }>()
const target = ref(props.page)
watch(() => props.page, value => { target.value = value })
function go(next: number) {
  if (Number.isInteger(next) && next >= 1 && next <= props.maxPage && next !== props.page) emit('change', next)
}
</script>

<template>
  <div class="pagination">
    <span class="num" role="status">共 {{ formatCount(total) }} 条 · 每页 {{ pageSize }} 条 · 第 {{ page }} / {{ maxPage }} 页</span>
    <div class="controls">
      <button class="btn" type="button" :disabled="page <= 1" @click="go(page - 1)">上一页</button>
      <button class="btn" type="button" :disabled="page >= maxPage" @click="go(page + 1)">下一页</button>
      <form v-if="maxPage > 2" @submit.prevent="go(target)">
        <input v-model.number="target" class="field" type="number" required min="1" :max="maxPage" aria-label="目标页码" />
        <button type="submit" class="btn">跳转</button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.pagination, .controls, form { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-2); }
.pagination { justify-content: space-between; font-size: var(--text-sm); color: var(--color-text-secondary); }
.field { width: 86px; }
@media (max-width: 520px) {
  .controls, form { gap: var(--space-1); }
  .btn { padding: 0 var(--space-2); }
  .field { width: 76px; }
}
</style>
