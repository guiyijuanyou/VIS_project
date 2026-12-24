<script setup lang="ts">
import type { SimilarRegionsResponse } from '@/api/types'
import { useFilterStore } from '@/stores/filter'
import { formatCount } from '@/utils/format'
import EmptyState from './EmptyState.vue'

defineProps<{ result: SimilarRegionsResponse }>()
const emit = defineEmits<{ pick: [city: string] }>()
const store = useFilterStore()
const ticks = [0, 0.25, 0.5, 0.75, 1]
</script>

<template>
  <template v-if="result.items.length">
    <div class="ranking">
      <div class="ranking__head">
        <span>地区</span>
        <div class="ranking__axis" aria-hidden="true">
          <span v-for="tick in ticks" :key="tick" :style="{ left: `${tick * 100}%` }">{{ tick }}</span>
        </div>
        <span>相似度</span>
        <span>全局发布量</span>
      </div>
      <ol class="similar__list" aria-label="相似度由高到低">
        <li v-for="item in result.items" :key="item.city">
          <button
            type="button"
            class="mono"
            :disabled="store.compareRegions.includes(item.city)"
            :title="store.compareRegions.includes(item.city) ? '已加入比较' : `将 ${item.city} 加入比较`"
            @click="emit('pick', item.city)"
          >
            {{ item.city }}
          </button>
          <div class="ranking__plot" aria-hidden="true">
            <i v-for="tick in ticks" :key="tick" :style="{ left: `${tick * 100}%` }"></i>
            <span class="ranking__point" :style="{ left: `${item.similarity * 100}%` }"></span>
          </div>
          <strong class="num" :title="`相似度 ${item.similarity}`">{{ item.similarity.toFixed(4) }}</strong>
          <span class="num">{{ formatCount(item.total_records) }}</span>
        </li>
      </ol>
    </div>
    <p class="chart-note">
      点击地区代码加入比较。
      <span v-if="store.compareRegions.length === 4">再选将移除首位 {{ result.city }} 并更换参照地区。</span>
    </p>
  </template>
  <EmptyState v-else title="没有可比较的地区" hint="请更换参照地区。" />
  <p class="chart-note">算法 {{ result.analysis_version }} · {{ result.method }}</p>
</template>

<style scoped>
.ranking__head,
.similar__list li {
  display: grid;
  grid-template-columns: 92px minmax(0, 1fr) 88px 132px;
  align-items: center;
  gap: var(--space-4);
  min-height: var(--row-height);
  font-size: var(--text-sm);
  text-align: right;
}

.ranking__head {
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
  border-bottom: var(--border-width) solid var(--color-border);
}

.ranking__head > :first-child {
  text-align: left;
}

.similar__list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.similar__list li {
  border-bottom: var(--border-width) solid var(--color-border);
}

.similar__list li:hover {
  background: var(--color-surface-alt);
}

.ranking__axis,
.ranking__plot {
  position: relative;
  align-self: stretch;
}

.ranking__axis > span,
.ranking__point {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
}

.ranking__plot i {
  position: absolute;
  top: 0;
  bottom: 0;
  border-left: var(--border-width) dashed var(--color-border);
}

.ranking__point {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--color-brand);
}

.similar__list button {
  justify-self: start;
  min-height: var(--control-height);
  padding: 0;
  border: 0;
  background: none;
  color: var(--color-brand);
  font-weight: var(--weight-semibold);
}

.similar__list button:hover:enabled {
  text-decoration: underline;
  text-underline-offset: var(--space-1);
}

.similar__list button:disabled {
  color: var(--color-text-secondary);
  cursor: default;
}

@media (max-width: 680px) {
  .ranking__head,
  .similar__list li {
    grid-template-columns: 56px minmax(0, 1fr) 64px 78px;
    gap: var(--space-2);
  }

  .ranking__axis > :nth-child(even),
  .ranking__plot i:nth-child(even) {
    display: none;
  }
}

@media (max-width: 340px) {
  .ranking__head,
  .similar__list li {
    grid-template-columns: 1fr 1fr 1fr;
  }

  .ranking__axis,
  .ranking__plot {
    display: none;
  }
}
</style>
