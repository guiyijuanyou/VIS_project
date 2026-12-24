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
    <MetricCard label="招聘企业" :value="formatCount(overview.company_count)" caption="按企业代码去重" />
    <MetricCard label="职位类别" :value="formatCount(overview.job_count)" caption="按职位代码去重" />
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
        overview.salary_valid_count < store.sampleThreshold ? `小样本 · 少于 ${store.sampleThreshold} 条` : '按区间中点统计'"
      :tone="overview.total_records && overview.salary_valid_count < store.sampleThreshold ? 'warning' : 'default'"
      :title="overview.salary_median?.toString()"
    />
  </div>
</template>

<style scoped>
.overview {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  align-items: start;
  gap: var(--space-5) var(--space-3);
}

.overview > * {
  min-width: 0;
}

.overview :deep(.metric__value) {
  font-size: clamp(23px, 2.1vw, 32px);
  letter-spacing: -0.025em;
  line-height: 1.2;
}

.overview :deep(.metric__caption) {
  white-space: normal;
}

@media (max-width: 670px) {
  .overview {
    grid-template-columns: repeat(6, minmax(0, 1fr));
  }

  .overview > * {
    grid-column: span 2;
  }

  .overview > :nth-last-child(-n + 2) {
    grid-column: span 3;
  }
}
</style>
