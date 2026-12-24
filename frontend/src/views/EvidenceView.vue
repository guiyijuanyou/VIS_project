<script setup lang="ts">
import { computed, watch } from 'vue'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import PageHeader from '@/components/PageHeader.vue'
import ChartContainer from '@/components/ChartContainer.vue'
import CompareCharts from '@/components/CompareCharts.vue'
import RegionCompare from '@/components/RegionCompare.vue'
import RecordTable from '@/components/RecordTable.vue'
import StateBlock from '@/components/StateBlock.vue'

const store = useFilterStore()
const regions = useAsyncQuery(signal => api.regions(store.filters, signal))
watch(() => store.queryKey, () => void regions.run(), { immediate: true })
const rows = computed(() => regions.data.value?.items ?? [])
const manual = computed(() => !!store.compareRegions.length)
const compared = computed(() => manual.value ? store.compareRegions : rows.value.slice(0, 3).map(row => row.city))
</script>

<template>
  <PageHeader title="条件比较与证据" subtitle="核对当前条件下的地区差异，按来源行号回查招聘记录。" />
  <dl class="snapshot" aria-label="统计口径">
    <div><dt>生效条件</dt><dd>{{ store.summary }}</dd></div>
    <div><dt>记录与报价</dt><dd>保留重复记录，报价取有效区间中点（{{ store.salaryUnit }}），分位数采用线性插值。</dd></div>
    <div><dt>版本</dt><dd class="num">数据 {{ store.dataVersion }}　接口 {{ store.metadata?.schema_version }}　算法 {{ store.meta?.analysis_version ?? '未就绪' }}</dd></div>
  </dl>
  <ChartContainer title="地区比较" :hint="manual ? '沿用总览中选定的地区，明细范围以生效条件为准。' : '按当前发布量列出前三个地区。'">
    <template #meta><router-link class="btn" to="/regions">选择地区</router-link></template>
    <StateBlock :status="regions.status.value" :error="regions.error.value" :empty="!compared.length"
      empty-text="没有地区记录，请放宽筛选条件。" @retry="regions.run">
      <CompareCharts :items="rows" :selected="compared" />
      <RegionCompare :items="rows" :selected="compared" :removable="manual" @remove="store.toggleCompareRegion" />
    </StateBlock>
  </ChartContainer>
  <ChartContainer title="来源记录明细" hint="来源行号从小到大排列。点击行号查看原始报价与解析详情。">
    <RecordTable />
  </ChartContainer>
</template>

<style scoped>
.snapshot {
  display: grid;
  margin: 0;
  gap: 6px;
  font-size: var(--text-sm);
}
.snapshot div { display: grid; grid-template-columns: 6em 1fr; gap: var(--space-3); }
dt { color: var(--color-text-muted); }
dd { margin: 0; overflow-wrap: anywhere; }
.snapshot div:first-child dd { font-weight: var(--weight-semibold); }
@media (max-width: 720px) {
  .snapshot div { grid-template-columns: 5em 1fr; }
}
</style>
