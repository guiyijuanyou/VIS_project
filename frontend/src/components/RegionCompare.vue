<script setup lang="ts">
import { computed } from 'vue'
import type { RegionStats } from '@/api/types'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber } from '@/utils/format'
import DataTable from './DataTable.vue'
import type { DataTableColumn } from './table-types'
import Tag from './Tag.vue'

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
  { key: 'median', label: '中位数', align: 'right' },
  { key: 'quartiles', label: 'Q1 ～ Q3', align: 'right' },
  { key: 'range', label: '最小 ～ 最大', align: 'right' },
]
</script>

<template>
  <DataTable v-if="rows.length" :columns="columns" :rows="rows" :row-key="row => row.city">
    <template #cell="{ row, column }">
      <template v-if="column.key === 'city'">
        <Tag v-if="removable" tone="brand" :title="`移除 ${row.city}`" removable @remove="emit('remove', row.city)">
          {{ row.city }}
        </Tag>
        <span v-else class="mono">{{ row.city }}</span>
      </template>
      <template v-else-if="!row.stats">
        {{ column.key === 'total_records' ? '无匹配记录' : '—' }}
      </template>
      <template v-else-if="column.key === 'salary_valid_count'">
        <Tag v-if="row.stats.small_sample && row.stats.salary_valid_count" tone="warning">小样本</Tag>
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
      <span class="scroll-hint">左右滑动表格可查看全部列。</span>
      报价按区间中点统计（{{ store.salaryUnit }}），Q1 和 Q3 分别为第 25 和第 75 百分位数。有效报价少于 {{ store.sampleThreshold }} 条时仅供参考。
    </template>
    接口未提供地区行业占比。
  </p>
</template>

<style scoped>
@media (min-width: 600px) {
  .scroll-hint { display: none; }
}
</style>
