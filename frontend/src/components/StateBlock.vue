<script setup lang="ts">
import type { QueryStatus } from '@/composables/useAsyncQuery'
import EmptyState from './EmptyState.vue'
import LoadingState from './LoadingState.vue'
import ErrorState from './ErrorState.vue'

defineEmits<{ retry: [] }>()

/** 三态组合：加载 / 错误 / 空结果 / 正常内容。所有数据区块都经由它呈现状态。 */
withDefaults(
  defineProps<{
    status: QueryStatus
    error?: string
    algorithm?: string
    empty?: boolean
    emptyText?: string
    emptyTitle?: string
    loadingText?: string
  }>(),
  {
    error: '',
    empty: false,
    emptyText: '请放宽条件或清除筛选。',
    emptyTitle: '当前条件下没有数据',
    loadingText: '加载中…',
  },
)
</script>

<template>
  <LoadingState v-if="status === 'loading'" :label="loadingText" />
  <div v-else-if="status === 'error' && algorithm && error.includes('DATA_NOT_READY')" class="insight" role="status">
    {{algorithm}}暂不可用。其他图表与明细可正常查看。
    <button class="btn" @click="$emit('retry')">重试</button>
  </div>
  <ErrorState v-else-if="status === 'error'" :message="error" @retry="$emit('retry')" />
  <EmptyState v-else-if="status === 'success' && empty" :title="emptyTitle" :hint="emptyText" />
  <slot v-else />
</template>
