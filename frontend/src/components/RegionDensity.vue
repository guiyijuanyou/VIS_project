<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { RegionStats } from '@/api/types'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber } from '@/utils/format'

const props = defineProps<{ items: RegionStats[] }>()
const store = useFilterStore()
const key = ref('')
const search = ref('')
const panel = ref<HTMLElement>()
const palette = ['#eff4f6','#d5eeeb','#a8dfd7','#6fc3ba','#247a78','#126861','#0b434b']
const cuts = [4.5, 5, 5.5, 6, 7.5, 10, 12]
const bands = ['< 4.5', '4.5–5', '5–5.5', '5.5–6', '6–7.5', '7.5–10', '10–12', '≥ 12', '无报价']
function band(row: RegionStats) {
  const m = row.salary?.median
  if (m == null) return cuts.length + 1
  return cuts.filter(c => m >= c).length
}

// Split dense ranges by quantile, never split ties. Use observed endpoints for the labels.
const grid = computed(() => {
  const rows = [...props.items].sort((a,b) => a.total_records - b.total_records)
  const starts = [...new Set([0,.1,.25,.4,.55,.7,.85,.95].map(p =>
    rows[Math.floor(rows.length * p)].total_records))]
  // Keep a separate column across the largest order-of-magnitude gap.
  const split = rows.slice(1).reduce((best, r, index) => {
    const ratio = r.total_records / Math.max(1, rows[index].total_records)
    return ratio > best.ratio ? { ratio, start: r.total_records } : best
  }, { ratio: 10, start: 0 })
  if (split.start && !starts.includes(split.start)) {
    starts.push(split.start)
    starts.sort((a,b) => a-b)
  }
  const columns = starts.map((start,i) => {
    const group = rows.filter(r => r.total_records >= start && r.total_records < (starts[i+1] ?? Infinity))
    const end = group[group.length-1].total_records
    return { group, label: start === end ? formatCount(start) : formatCount(start)+'–'+formatCount(end) }
  })
  const lines = [7,6,5,4,3,2,1,0,8].filter(y => rows.some(r => band(r) === y)).map(y => ({
    title: bands[y],
    cells: columns.map(({ group,label },i) => ({
      id: y+'-'+i, title: label+' 条 · '+bands[y]+(y===8?'':' K'),
      rows: group.filter(r => band(r) === y).reverse()
    }))
  }))
  const cells = lines.flatMap(line => line.cells)
  const peak = cells.reduce((a,b) => a.rows.length >= b.rows.length ? a : b)
  return { columns, lines, cells, peak }
})
const current = computed(() => grid.value.cells.find(c => c.id === key.value) ?? grid.value.peak)
const matches = computed(() => search.value.trim()
  ? props.items.filter(r => r.city.toLowerCase().includes(search.value.trim().toLowerCase()))
  : current.value.rows)
function select(id: string) {
  search.value = ''
  key.value = id
  if (panel.value) panel.value.scrollTop = 0
}
watch(search, () => { if (panel.value) panel.value.scrollTop = 0 })
watch(() => props.items, () => select(''))
function tone(n: number) {
  return n ? Math.ceil(6 * Math.log1p(n) / Math.log1p(grid.value.peak.rows.length)) : 0
}
</script>

<template>
  <div class="density num" id="density">
    <section>
      <div class="caption">
        <b>报价中位数（K）</b>
        <span>地区数　0 <i v-for="c in palette" :key="c" :style="{background:c}"/> {{grid.peak.rows.length}}</span>
      </div>
      <div class="matrix-scroll" tabindex="0" aria-label="发布量区间，可横向滚动">
        <div class="tiles" :style="{gridTemplateColumns:'58px repeat('+grid.columns.length+', minmax(64px,1fr))'}">
          <template v-for="line in grid.lines" :key="line.title">
            <span>{{line.title}}</span>
            <button v-for="c in line.cells" :key="c.id" class="tile"
              :disabled="!c.rows.length" :aria-pressed="!search.trim() && current.id === c.id"
              :title="c.title+' · '+c.rows.length+' 个地区'" :aria-label="c.title+' · '+c.rows.length+' 个地区'"
              :style="{background:palette[tone(c.rows.length)],color:tone(c.rows.length)>=4?'white':'#123e4a'}"
              @click="select(c.id)">{{c.rows.length || ''}}</button>
          </template>
          <span/>
          <small v-for="col in grid.columns" :key="col.label">{{col.label.replace('–','–​')}}</small>
        </div>
      </div>
      <h4>发布量（条）</h4>
      <p class="chart-note">每格数字为地区数，颜色按对数深浅区分。列按发布量分位数分组，跨数量级的最大断层另分列。报价区间含下限、不含上限。</p>
    </section>
    <section class="side">
      <input class="field" type="search" v-model="search" aria-label="搜索全部地区" placeholder="搜索全部地区，例如 F047" />
      <h4 aria-live="polite">{{search.trim() ? '搜索结果' : current.title}} · {{matches.length}} 个地区</h4>
      <div class="list">
        <span>地区</span><span>发布量</span><span>中位数 K</span><span>有效报价</span>
      </div>
      <div ref="panel" class="members scroll-area">
        <button v-for="r in matches" :key="r.city" class="list member"
          :aria-pressed="store.compareRegions.includes(r.city)" @click="store.toggleCompareRegion(r.city)">
          <b>{{r.city}}{{store.compareRegions.includes(r.city)?' ✓':''}}</b>
          <span>{{formatCount(r.total_records)}}</span>
          <span>{{r.salary?.median == null ? '—' : formatNumber(r.salary.median)}}</span>
          <span>{{formatCount(r.salary_valid_count)}}{{r.small_sample && r.salary_valid_count?'*':''}}</span>
        </button>
        <p v-if="!matches.length">当前筛选范围内无匹配地区。</p>
      </div>
      <p class="chart-note">* 有效报价少于 {{store.sampleThreshold}} 条　— 无有效报价</p>
    </section>
  </div>
</template>

<style scoped>
.density { display:grid; grid-template-columns:minmax(0,1fr) minmax(320px,31%); gap:24px; font-size:13px }
section { min-width:0 }
.caption { display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:8px; margin-bottom:12px }
.caption span { display:flex; gap:3px; align-items:center; font-size:12px }
i { height:10px; width:16px; border-radius:2px }
.matrix-scroll { overflow:auto; padding:4px }
.tiles { display:grid; gap:5px; text-align:center; align-items:center; font-size:12px }
.tiles span { text-align:right; padding-right:4px }
.tile { border:none; border-radius:6px; min-height:38px; font-weight:600; font-size:14px }
.tile:not(:disabled):hover,.tile[aria-pressed=true] { outline:2px solid #123e4a; outline-offset:1px; box-shadow:inset 0 0 0 2px white }
small { font-size:12px; line-height:1.2 }
h4 { text-align:center; margin:8px 0 }
.side { padding:14px; border-radius:12px; background:#f4f8fa }
.side h4 { text-align:left; margin:14px 0 }
input { width:100% }
.list { display:grid; grid-template-columns:1fr 1fr 1.1fr 1.1fr; align-items:center; gap:3px; padding:6px; text-align:right; font-size:12px; color:#4d6171 }
.list > :first-child { text-align:left }
.members { max-height:280px; overflow:auto; scrollbar-width:thin }
.member { width:100%; background:white; border:0; border-bottom:1px solid #e5edf1; min-height:39px; color:#163849; font-size:13px }
.member:hover,.member[aria-pressed=true] { background:#cdece6; color:#05453f }
@media(max-width:1100px){.density{grid-template-columns:100%;gap:14px}.side{padding:9px}}
</style>
