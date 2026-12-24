<script setup lang="ts">
import type { SimilarRegionsResponse } from '@/api/types'
import { useFilterStore } from '@/stores/filter'
import { formatCount } from '@/utils/format'
import EmptyState from './EmptyState.vue'

defineProps<{ result: SimilarRegionsResponse }>()
const emit = defineEmits<{ pick: [city: string] }>()
const store = useFilterStore()
</script>

<template>
  <div class="similar">
    <div class="similar__head">
      <strong>{{ result.city }} 的相似地区</strong>
      <span>算法版本 {{ result.analysis_version }}</span>
    </div>
    <template v-if="result.items.length">
      <p class="chart-note">
        按相似度从高到低排列，最多显示 5 个地区。点击地区代码即可加入比较。
        <span v-if="store.compareRegions.length === 4">再加入将移除首位 {{ result.city }}，参照地区也会改变。</span>
      </p>
      <ol class="similar__list">
        <li v-for="item in result.items" :key="item.city">
          <button
            type="button"
            class="btn mono"
            :disabled="store.compareRegions.includes(item.city)"
            :title="store.compareRegions.includes(item.city) ? '已加入比较' : `将 ${item.city} 加入比较`"
            @click="emit('pick', item.city)"
          >
            {{ item.city }}
          </button>
          <div class="similar__bar" aria-hidden="true">
            <div class="similar__fill" :style="{ width: `${item.similarity * 100}%` }"></div>
          </div>
          <strong class="num" :title="`相似度 ${item.similarity}`">{{ item.similarity.toFixed(4) }}</strong>
          <span class="similar__count num">全局 {{ formatCount(item.total_records) }} 条</span>
        </li>
      </ol>
    </template>
    <EmptyState v-else title="没有可比较的地区" hint="可以换一个参照地区查看。" />
    <p class="chart-note">{{ result.method }}</p>
  </div>
</template>

<style scoped>
.similar__head {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-bottom: var(--space-2);
}

.similar__head span,
.similar__count {
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}

.similar__list {
  list-style: none;
  margin: var(--space-3) 0;
  padding: 0;
}

.similar__list li {
  display: grid;
  grid-template-columns: 72px minmax(0, 1fr) 56px 124px;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-1) 0;
  text-align: right;
}

.similar__bar {
  height: var(--space-2);
  border-radius: var(--radius-sm);
  background: var(--color-surface-alt);
  overflow: hidden;
}

.similar__fill {
  height: 100%;
  background: var(--color-brand);
}

@media (max-width: 540px) {
  .similar__list li {
    grid-template-columns: 68px minmax(0, 1fr) 56px;
    gap: var(--space-1) var(--space-2);
  }

  .similar__count {
    grid-column: 2 / 4;
  }
}
</style>
