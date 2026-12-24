<script setup lang="ts">
import { computed, watch } from 'vue'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import PageHeader from '@/components/PageHeader.vue'
import ChartContainer from '@/components/ChartContainer.vue'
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
  <PageHeader title="条件比较与证据" subtitle="按相同条件核对地区统计和来源记录。地区比较与职位画像的选择不会自动限定明细。" />
  <section class="panel snapshot" aria-label="统计口径">
    <strong>生效条件</strong><span>{{ store.summary }}</span>
    <strong>统计口径</strong><span>保留重复记录 · 有效报价取区间中点（{{ store.salaryUnit }}） · 分位数采用线性插值</span>
    <strong>版本</strong><span>数据 {{ store.dataVersion }} · 接口 {{ store.metadata?.schema_version }} · 算法 {{ store.meta?.analysis_version ?? '未就绪' }}</span>
  </section>
  <ChartContainer title="同一条件下的地区比较" :hint="manual ? '沿用地区总览中的选择。移除全部后恢复默认列表。' : '默认展示发布量最多的三个地区，可在地区总览中指定比较对象。'">
    <template #meta><router-link class="btn" to="/regions">选择地区</router-link></template>
    <StateBlock :status="regions.status.value" :error="regions.error.value" :empty="!compared.length"
      empty-text="没有地区记录，请放宽筛选条件。" @retry="regions.run">
      <RegionCompare :items="rows" :selected="compared" :removable="manual" @remove="store.toggleCompareRegion" />
    </StateBlock>
  </ChartContainer>
  <ChartContainer title="来源记录明细" hint="按来源行号升序排列。点击行号查看完整代码、报价原串和解析字段。">
    <RecordTable />
  </ChartContainer>
</template>

<style scoped>
.snapshot {
  display: grid;
  grid-template-columns: auto 1fr;
  gap: var(--space-2) var(--space-5);
  padding: var(--space-4);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  overflow-wrap: anywhere;
}
.snapshot strong { color: var(--color-text); }
.snapshot span:first-of-type { color: var(--color-brand); }
</style>
