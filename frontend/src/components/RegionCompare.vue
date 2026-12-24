<script setup lang="ts">
import { computed } from 'vue'
import type { RegionStats } from '@/api/types'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber } from '@/utils/format'
import DataTable from './DataTable.vue'
import type { DataTableColumn } from './table-types'

const props = withDefaults(defineProps<{
  items: RegionStats[]
  selected: string[]
  removable?: boolean
}>(), { removable: true })
const emit = defineEmits<{ remove: [city: string] }>()
const store = useFilterStore()

// 以选择顺序为准。筛选掉的地区仍可移除，不能被其他地区自动替换。
const rows = computed(() => props.selected.map(city => ({
  city,
  stats: props.items.find(row => row.city === city),
})))

const columns: DataTableColumn[] = [
  { key: 'city', label: '地区' },
  { key: 'total_records', label: '发布量', align: 'right' },
  { key: 'company_count', label: '企业数', align: 'right' },
  { key: 'salary_valid_count', label: '有效报价', align: 'right' },
  { key: 'median', label: '报价中位数', align: 'right' },
  { key: 'quartiles', label: 'Q1 ～ Q3', align: 'right' },
  { key: 'range', label: '最小 ～ 最大', align: 'right' },
]
</script>

<template>
  <DataTable v-if="rows.length" class="region-table" :columns="columns" :rows="rows" :row-key="row => row.city">
    <template #cell="{ row, column }">
      <template v-if="column.key === 'city'">
        <strong class="mono">{{ row.city }}</strong>
        <button
          v-if="removable"
          type="button"
          class="remove"
          :aria-label="`移除 ${row.city}`"
          :title="`移除 ${row.city}`"
          @click="emit('remove', row.city)"
        >×</button>
      </template>
      <template v-else-if="!row.stats">
        {{ column.key === 'total_records' ? '无匹配记录' : '—' }}
      </template>
      <template v-else-if="column.key === 'salary_valid_count'">
        <span v-if="row.stats.small_sample && row.stats.salary_valid_count" class="small">小样本</span>
        {{ formatCount(row.stats.salary_valid_count) }}
      </template>
      <template v-else-if="column.key === 'median'">
        <strong v-if="row.stats.salary?.median != null" :title="String(row.stats.salary.median)">{{ formatNumber(row.stats.salary.median) }}</strong>
        <span v-else class="text-secondary">无有效报价</span>
      </template>
      <template v-else-if="column.key === 'quartiles'">
        <span v-if="row.stats.salary?.q1 != null && row.stats.salary.q3 != null" :title="`${row.stats.salary.q1} ～ ${row.stats.salary.q3}`">
          {{ formatNumber(row.stats.salary.q1) }} ～ {{ formatNumber(row.stats.salary.q3) }}
        </span>
        <template v-else>—</template>
      </template>
      <template v-else-if="column.key === 'range'">
        <span v-if="row.stats.salary?.min != null && row.stats.salary.max != null" :title="`${row.stats.salary.min} ～ ${row.stats.salary.max}`">
          {{ formatNumber(row.stats.salary.min) }} ～ {{ formatNumber(row.stats.salary.max) }}
        </span>
        <template v-else>—</template>
      </template>
      <template v-else>{{ formatCount(row.stats[column.key]) }}</template>
    </template>
  </DataTable>
  <p class="chart-note">
    <template v-if="rows.length">
      报价取区间中点（{{ store.salaryUnit }}），Q1 和 Q3 为第 25 和第 75 百分位数。少于 {{ store.sampleThreshold }} 条有效报价时仅供参考。
    </template>
    <template v-else>选择地区比较发布量和报价，不改变筛选条件。</template>
    仅按地区筛选时，可在条件比较页查看匹配版本的行业结构。
  </p>
</template>

<style scoped>
.remove {
  width: var(--space-6);
  height: var(--space-6);
  border: 0;
  background: none;
  color: var(--color-text-secondary);
  vertical-align: middle;
  font-size: var(--text-lg);
  line-height: 1;
}

.remove:hover {
  color: var(--color-brand);
}

.small {
  color: var(--color-warning-text);
  font-size: var(--text-xs);
  margin-right: var(--space-2);
}

@media (max-width: 700px) {
  .region-table :deep(.dt),
  .region-table :deep(tbody) { display: block; }
  .region-table :deep(colgroup) { display: none; }
  .region-table :deep(thead) {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
  .region-table :deep(tbody tr) {
    display: grid;
    grid-template-columns: .9fr 1fr 1.1fr;
    gap: var(--space-2);
    padding: var(--space-3) 0;
    border-bottom: 1px solid var(--color-border);
  }
  .region-table :deep(.dt tbody td) {
    min-width: 0;
    height: auto;
    padding: 0;
    border: none;
    text-align: left;
    white-space: normal;
    overflow-wrap: anywhere;
  }
  .region-table :deep(td:first-child) {
    grid-column: 1 / -1;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: var(--text-md);
  }
  .region-table :deep(td:not(:first-child)::before) {
    display: block;
    content: attr(data-label);
    font-size: var(--text-xs);
    color: var(--color-text-secondary);
  }
  .remove { width: 32px; height: 32px; }
}
</style>
