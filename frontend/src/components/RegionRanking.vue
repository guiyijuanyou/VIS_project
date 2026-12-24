<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useFilterStore } from '@/stores/filter'
import type { RegionStats } from '@/api/types'
import { formatCount, formatNumber } from '@/utils/format'

const props = defineProps<{ rows: RegionStats[]; median?: number | null }>()
const store = useFilterStore()
const price = ref(false)
const page = ref(0)
const size = 10
const ranked = computed(() => {
  const items = props.rows.filter(r => !price.value || (!r.small_sample && r.salary?.median != null))
  return items.sort((a,b) => (price.value
    ? (b.salary?.median ?? 0) - (a.salary?.median ?? 0)
    : b.total_records - a.total_records) || a.city.localeCompare(b.city))
})
watch(ranked, () => { page.value = 0 })
const pages = computed(() => Math.ceil(ranked.value.length / size))
const visible = computed(() => ranked.value.slice(page.value * size, (page.value + 1) * size))
const volumeMax = computed(() => Math.max(1, ...props.rows.map(r => r.total_records)))
const quoteMax = computed(() => Math.max(1, props.median ?? 0, ...props.rows.map(r => r.salary?.median ?? 0)))
const scale = (v: number, max: number) => 100 * v / max + '%'
</script>

<template>
  <div class="ranking num">
    <div class="tools">
      <div class="switcher">
        <button :aria-pressed="!price" @click="price=false">按发布量</button>
        <button :aria-pressed="price" @click="price=true">按中位数</button>
      </div>
      <span v-if="median != null" class="mark">当前报价中位数 {{ formatNumber(median) }} K</span>
      <span v-else-if="!rows.some(r => r.salary?.median != null)">这些地区均无有效报价</span>
    </div>
    <div class="columns headings">
      <span>排名</span><span>地区</span><span>发布量（条）</span><span>报价中位数（K）</span><span>有效报价（条）</span>
    </div>
    <button v-for="(r,i) in visible" :key="r.city" class="columns rank"
      :aria-pressed="store.compareRegions.includes(r.city)" @click="store.toggleCompareRegion(r.city)">
      <small>{{ page * size + i + 1 }}</small>
      <b>{{ r.city }}<span v-if="store.compareRegions.includes(r.city)"> ✓</span></b>
      <span class="measure">
        <i><em :style="{ width: scale(r.total_records, volumeMax) }"/></i>
        {{ formatCount(r.total_records) }}
      </span>
      <strong v-if="r.salary?.median != null" class="measure" :title="String(r.salary.median)">
        <i>
          <em :style="{ width: scale(r.salary.median, quoteMax) }"/>
          <u v-if="median != null" :style="{ left: scale(median, quoteMax) }"/>
        </i>
        {{ formatNumber(r.salary.median) }}{{ r.small_sample ? '*' : '' }}
      </strong>
      <strong v-else class="missing">无有效报价</strong>
      <span>{{ formatCount(r.salary_valid_count) }}</span>
    </button>
    <p v-if="!visible.length" class="chart-note">没有满足样本量要求的地区，可切换至按发布量排序。</p>
    <div class="tools bottom">
      <span>{{ price ? '按中位数排序仅纳入有效报价至少 ' : '* 小样本，指有效报价少于 ' }}{{ store.sampleThreshold }} 条{{ price ? '的地区' : '' }}</span>
      <div v-if="pages > 1" class="pager">
        <button class="btn" :disabled="!page" @click="page--">上一组</button>
        {{ page + 1 }} / {{ pages }}
        <button class="btn" :disabled="page+1 >= pages" @click="page++">下一组</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ranking { container-type: inline-size; font-size: 13px; }
.tools, .pager { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.tools { justify-content: space-between; color: var(--color-text-secondary); margin-bottom: 14px; }
.bottom { margin: 12px 0 0; font-size: 12px; }
.mark::before { content: ''; border-left: 2px dashed #254359; margin-right: 7px; }
.columns {
  display: grid;
  grid-template-columns: 38px 72px 1fr 1fr 104px;
  align-items: center;
  column-gap: 3%;
  text-align: right;
  padding: 0 12px;
  min-height: 37px;
}
.headings { border-radius: 7px; background: #eff4f7; color: #465f72; font-size: 12px; }
.columns > :first-child { text-align: center; }
.columns > :nth-child(2) { text-align: left; }
.rank { width: 100%; background: white; border: 0; border-bottom: 1px solid #edf2f4; }
.rank:hover, .rank[aria-pressed=true] { background: #eaf6f4; color: #00675f; }
small { color: #637a8c; font-size: 12px; }
.measure { display: grid; grid-template-columns: 1fr 62px; align-items: center; font-weight: 500; }
i, em { display: block; height: 10px; border-radius: 3px; }
i { background: #eef3f6; position: relative; }
em { background: #12857c; }
strong em { background: #598ebc; }
u { position: absolute; inset-block: -4px; border-left: 2px dashed #254359; }
.missing { color: #657585; font-size: 12px; font-weight: 400; }
@container (max-width: 710px) {
  .columns { grid-template-columns: 28px 58px 1fr 1fr; gap: 2%; padding: 0 4px; }
  .columns > :last-child { display: none; }
}
@container (max-width: 480px) {
  .columns { grid-template-columns: 54px 1fr 1fr; min-height: 46px; }
  .columns > :first-child { display: none; }
  .measure { display: flex; flex-direction: column-reverse; align-items: stretch; gap: 5px; }
  i, em { height: 6px; }
}
</style>
