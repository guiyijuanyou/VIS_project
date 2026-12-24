<script setup lang="ts">
import { computed, watch } from 'vue'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import { formatCount } from '@/utils/format'
import PageHeader from '@/components/PageHeader.vue'
import ChartContainer from '@/components/ChartContainer.vue'
import OverviewCards from '@/components/OverviewCards.vue'
import RegionScatter from '@/components/RegionScatter.vue'
import RegionCompare from '@/components/RegionCompare.vue'
import SimilarRegions from '@/components/SimilarRegions.vue'
import StateBlock from '@/components/StateBlock.vue'
import EmptyState from '@/components/EmptyState.vue'
import Tag from '@/components/Tag.vue'

const store = useFilterStore()
const overview = useAsyncQuery(signal => api.overview(store.filters, signal))
const regions = useAsyncQuery(signal => api.regions(store.filters, signal))
const reference = computed(() => store.compareRegions[0])
const similar = useAsyncQuery(signal => reference.value ? api.similarRegions(reference.value, signal) : Promise.resolve(null))

watch(() => store.queryKey, () => {
  void overview.run()
  void regions.run()
}, { immediate: true })

// 全局基线仅依赖参照地区，筛选或增减其他比较对象均不触发请求。
watch(reference, () => { void similar.run() }, { immediate: true })

const rows = computed(() => regions.data.value?.items ?? [])
const otherCities = computed(() => {
  const matched = new Set(rows.value.map(row => row.city))
  return store.meta?.filter_options.city.filter(item => !matched.has(item.value)) ?? []
})

function chooseCity(event: Event) {
  const select = event.target as HTMLSelectElement
  if (select.value) store.toggleCompareRegion(select.value)
  select.value = ''
}

function changeReference(event: Event) {
  const city = (event.target as HTMLSelectElement).value
  store.setCompareRegions([city, ...store.compareRegions.filter(item => item !== city)])
}
</script>

<template>
  <PageHeader title="地区发布与报价总览" subtitle="按当前条件统计发布量。选中地区可比较报价，并查看行业结构相近的地区。" />

  <StateBlock :status="overview.status.value" :error="overview.error.value" @retry="overview.run">
    <OverviewCards v-if="overview.data.value" :overview="overview.data.value" />
  </StateBlock>

  <ChartContainer
    title="发布量与报价中位数"
    hint="每个点代表一个地区。点击圆点可加入或移出比较。"
    :meta="regions.status.value === 'success' ? `共 ${rows.length} 个地区` : ''"
  >
    <StateBlock :status="regions.status.value" :error="regions.error.value" @retry="regions.run">
      <RegionScatter v-if="rows.length" :items="rows" :selected="store.compareRegions" @toggle="store.toggleCompareRegion" />
      <EmptyState v-else title="没有匹配的地区记录" hint="请放宽条件或清除筛选。" />

      <div class="comparison">
        <h2>地区比较 <span class="num">{{ store.compareRegions.length }} / 4</span></h2>
        <select class="field" aria-label="选择比较地区" @change="chooseCity">
          <option value="" selected>选择比较地区</option>
          <option v-for="row in rows" :key="row.city" :value="row.city" :disabled="store.compareRegions.includes(row.city)">
            {{ row.city }} · {{ formatCount(row.total_records) }} 条{{ row.salary?.median == null ? ' · 无有效报价' : row.small_sample ? ' · 小样本' : '' }}
          </option>
          <optgroup v-if="otherCities.length" label="当前筛选下无匹配记录">
            <option v-for="city in otherCities" :key="city.value" :value="city.value" :disabled="store.compareRegions.includes(city.value)">
              {{ city.value }}
            </option>
          </optgroup>
        </select>
        <button v-if="store.compareRegions.length" type="button" class="btn btn--ghost" @click="store.setCompareRegions([])">清空比较</button>
        <span v-if="store.compareRegions.length === 4" role="status">再选将替换首位 {{ reference }}</span>
        <span v-else-if="store.compareRegions.length < 2">选择 2～4 个地区，比较不改变筛选条件。</span>
      </div>
      <RegionCompare :items="rows" :selected="store.compareRegions" @remove="store.toggleCompareRegion" />
    </StateBlock>
  </ChartContainer>

  <ChartContainer title="相似地区" hint="按全局行业发布结构比较，不随筛选重算。相似度不表示地理距离。">
    <template #meta><Tag tone="brand">全局基线</Tag></template>
    <label v-if="store.compareRegions.length > 1" class="reference">
      参照地区
      <select class="field" aria-label="参照地区" :value="reference" @change="changeReference">
        <option v-for="city in store.compareRegions" :key="city" :value="city">{{ city }}</option>
      </select>
      <span>切换后移至比较首位</span>
    </label>
    <StateBlock
      :status="similar.status.value"
      :error="similar.error.value"
      :empty="!similar.data.value"
      empty-title="请选择参照地区"
      empty-text="在上方点选一个地区，即可查看与它相似的地区。"
      @retry="similar.run"
    >
      <SimilarRegions v-if="similar.data.value" :result="similar.data.value" @pick="store.toggleCompareRegion" />
    </StateBlock>
  </ChartContainer>
</template>

<style scoped>
.comparison,
.reference {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-3);
  margin-bottom: var(--space-3);
  font-size: var(--text-sm);
}

.comparison {
  margin-top: var(--space-4);
  padding-top: var(--space-4);
  border-top: var(--border-width) solid var(--color-border);
}

.comparison h2 {
  font-size: var(--text-md);
}

.comparison .field {
  width: 172px;
  max-width: 100%;
}

.comparison span,
.reference span {
  font-size: var(--text-sm);
  font-weight: var(--weight-normal);
  color: var(--color-text-secondary);
}
</style>
