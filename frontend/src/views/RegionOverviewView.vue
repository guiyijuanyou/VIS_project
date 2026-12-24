<script setup lang="ts">
import { useRoute } from 'vue-router'
import { computed, ref, watch, nextTick } from 'vue'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber } from '@/utils/format'
import PageHeader from '@/components/PageHeader.vue'
import ChartContainer from '@/components/ChartContainer.vue'
import OverviewCards from '@/components/OverviewCards.vue'
import RegionDensity from '@/components/RegionDensity.vue'
import RegionCompare from '@/components/RegionCompare.vue'
import SimilarRegions from '@/components/SimilarRegions.vue'
import StateBlock from '@/components/StateBlock.vue'
import EmptyState from '@/components/EmptyState.vue'

import RegionRanking from '@/components/RegionRanking.vue'
import MarketCharts from '@/components/MarketCharts.vue'
import { useSource } from '@/utils/baseline'

const density = ref(useRoute().query.view === 'density')
function showDensity() {
  density.value = true
  void nextTick(() => document.querySelector('#density')?.closest('section.chart')?.scrollIntoView({block:'start'}))
}
const source = useSource()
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
watch(rows, items => {
  if (density.value && items.length) showDensity()
}, { once:true })
const leader = computed(() => rows.value.reduce<(typeof rows.value)[number] | null>(
  (best,r) => !best || r.total_records > best.total_records ? r : best, null))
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
  <PageHeader title="招聘总览" class="visually-hidden" />
  <StateBlock :status="overview.status.value" :error="overview.error.value" @retry="overview.run">
    <OverviewCards v-if="overview.data.value" :overview="overview.data.value" />
  </StateBlock>

  <div v-if="leader && overview.data.value" class="insight summary-line">
    <span><b>{{leader.city}}</b> 发布量居首，共 <b>{{formatCount(leader.total_records)}}</b> 条。
      <template v-if="leader.salary?.median != null">报价中位数为 <b>{{formatNumber(leader.salary.median)}} K</b>{{leader.small_sample?'（小样本）':''}}。</template>
    </span>
    <span>当前覆盖 {{rows.length}} 个地区</span>
  </div>

  <ChartContainer
    :title="density ? '发布量与报价分布' : '地区对照表'"
    :hint="density ? '点击色块查看地区，点击名单中的行加入比较。默认展开地区最多的格子。' : '点击行加入或移出比较，最多选择四个地区。'"
  >
    <template #meta>
      <div class="switcher">
        <button :aria-pressed="!density" @click="density=false">地区对照表</button>
        <button :aria-pressed="density" @click="showDensity">分布热力图</button>
      </div>
    </template>
    <div v-if="store.compareRegions.length" class="selection">
      <button v-for="c in store.compareRegions" :key="c" class="btn" :aria-label="'移出比较 '+c" @click="store.toggleCompareRegion(c)">{{c}} ×</button>
      <span v-if="store.compareRegions.length===4">再选将替换首位</span>
      <router-link class="btn btn--primary" to="/evidence">查看对比 →</router-link>
    </div>
    <StateBlock :status="regions.status.value" :error="regions.error.value" @retry="regions.run">
      <RegionRanking v-if="!density && rows.length" :rows="rows" :median="overview.data.value?.salary_median" />
      <RegionDensity v-else-if="rows.length" :items="rows" />
      <EmptyState v-else title="没有匹配的地区记录" hint="请放宽条件或清除筛选。" />
    </StateBlock>
  </ChartContainer>
  <MarketCharts :median="overview.data.value?.salary_median" v-if="source && store.onlyCities && rows.length" />
  <p v-else-if="source && rows.length" class="chart-note">仅按地区筛选时可查看行业结构和报价直方图。</p>

  <ChartContainer v-if="regions.status.value === 'success'" title="地区比较">
    <template #meta>
      <div class="comparison">
        <span v-if="store.compareRegions.length === 4" role="status">再选将替换首位 {{ reference }}</span>
        <span v-else-if="!store.compareRegions.length">可选 2～4 个地区</span>
        <span v-else class="num">已选 {{ store.compareRegions.length }} / 4</span>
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
      </div>
    </template>
    <RegionCompare :items="rows" :selected="store.compareRegions" @remove="store.toggleCompareRegion" />
  </ChartContainer>

  <ChartContainer
    :title="similar.data.value ? `${similar.data.value.city} 的相似地区` : '相似地区'"
    hint="全局基线按行业发布结构比较，不随筛选重算。相似度不表示地理距离。"
  >
    <template #meta>
      <label v-if="store.compareRegions.length > 1" class="reference">
        参照地区
        <select class="field" aria-label="参照地区" title="切换后移至地区比较首位" :value="reference" @change="changeReference">
          <option v-for="city in store.compareRegions" :key="city" :value="city">{{ city }}</option>
        </select>
      </label>
    </template>
    <StateBlock
      :status="similar.status.value"
      :error="similar.error.value" algorithm="相似地区"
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
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}

.comparison,
.reference {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-3);
}

.comparison .field {
  width: 156px;
  max-width: 100%;
}

.summary-line,.selection { display:flex; align-items:center; flex-wrap:wrap; gap:8px; }
.summary-line { justify-content:space-between; margin:-6px 0 0; }
.selection { margin-bottom:14px; font-size:13px; }
.selection a { margin-left:auto; }
</style>
