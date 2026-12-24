<script setup lang="ts">
import type { OverviewResponse } from '@/api/types'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber, formatPercent } from '@/utils/format'
import MetricCard from './MetricCard.vue'

defineProps<{ overview: OverviewResponse }>()
const store = useFilterStore()
</script>

<template>
  <div class="overview" aria-label="当前筛选统计">
    <MetricCard label="发布记录" :value="formatCount(overview.total_records)" caption="保留重复记录" />
    <MetricCard label="企业数" :value="formatCount(overview.company_count)" caption="按企业代码去重" />
    <MetricCard label="职位数" :value="formatCount(overview.job_count)" caption="按职位代码去重" />
    <MetricCard
      label="有效报价样本"
      :value="formatCount(overview.salary_valid_count)"
      :caption="overview.total_records ? `占发布记录 ${formatPercent(overview.salary_valid_count / overview.total_records)}` : '暂无记录'"
    />
    <MetricCard
      label="报价中位数"
      :value="overview.salary_median === null ? '—' : formatNumber(overview.salary_median)"
      :unit="overview.salary_median === null ? undefined : store.salaryUnit"
      :caption="!overview.total_records ? '暂无记录' : overview.salary_median === null ? '无有效报价' :
        overview.salary_valid_count < store.sampleThreshold ? `小样本 · 少于 ${store.sampleThreshold} 条` : '按报价区间中点统计'"
      :tone="overview.total_records && overview.salary_valid_count < store.sampleThreshold ? 'warning' : 'default'"
      :title="overview.salary_median?.toString()"
    />
  </div>
</template>

<style scoped>
.overview {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: var(--space-2);
}

.overview :deep(.metric__value) {
  font-size: var(--text-xl);
  color: var(--color-brand-strong);
}

.overview :deep(.metric__value--warning) {
  color: var(--color-warning);
}

.overview :deep(.metric__caption) {
  color: var(--color-text-secondary);
  white-space: normal;
}

@media (max-width: 720px) {
  .overview {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .overview > :first-child {
    grid-column: 1 / -1;
  }
}
</style>
