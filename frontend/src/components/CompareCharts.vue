<script setup lang="ts">
import { computed,ref } from 'vue'
import type {RegionStats} from '@/api/types'
import {formatCount,formatNumber,formatPercent} from '@/utils/format'
import {useSource} from '@/utils/baseline'
import {useFilterStore} from '@/stores/filter'
const props=defineProps<{items:RegionStats[],selected:string[]}>()
const store=useFilterStore()
const source=useSource()
const rows=computed(()=>props.selected.flatMap(c=>props.items.filter(r=>r.city===c)))
const most=computed(()=>Math.max(1,...rows.value.map(r=>r.total_records)))
const full=ref(false)
const high=computed(()=>Math.max(1,...rows.value.map(r=>(full.value?r.salary?.max:r.salary?.q3)??0)))
const pos=(n:number|null)=>100*(n??0)/high.value+'%'
const difference = ref(false)
const counts = ref(false)
const spread = (values:number[]) => Math.max(...values)-Math.min(...values)
const delta = (a:number,b:number) => a===b ? '相同' : (a>b?'多 ':'少 ')+formatCount(Math.abs(a-b))+' 条'
const heat=computed(()=>{
  const s=source.value
  if(!s||!store.onlyCities||!rows.value.length||rows.value.some(r=>!s.cities[r.city])) return []
  return s.industries.map((name,i)=>{
    const cells=rows.value.map(r=>s.cities[r.city].industry[i])
    return {name,cells,total:cells.reduce((a,b)=>a+b,0),shares:cells.map((v,j)=>v/rows.value[j].total_records)}
  }).filter(x=>x.total).sort((a,b)=>difference.value ? spread(b.shares)-spread(a.shares) : b.total-a.total).slice(0,6)
})
const peak=computed(()=>Math.max(0.001,...heat.value.flatMap(r=>counts.value?r.cells:r.shares)))
</script>
<template>
  <div v-if="rows.length" class="compare-plots num">
    <div class="insight" v-if="rows.length>1">
      <div v-for="other in rows.slice(1)" :key="other.city">
        与 {{other.city}} 相比，<b>{{rows[0].city}}</b> 发布量{{delta(rows[0].total_records,other.total_records)}}。
        <template v-if="rows[0].salary?.median!=null && other.salary?.median!=null">
          报价中位数{{rows[0].salary.median===other.salary.median?'相同':(rows[0].salary.median>other.salary.median?'高 ':'低 ')+formatNumber(Math.abs(rows[0].salary.median-other.salary.median))+' K'}}。
        </template>
      </div>
    </div>
    <div class="duo">
      <section>
        <h3>发布量与企业覆盖</h3>
        <p class="key"><span>发布记录</span><span>企业数</span></p>
        <div v-for="r in rows" :key="r.city" class="line">
          <b>{{r.city}}</b>
          <div><div class="bar" :style="{width:100*r.total_records/most+'%'}"/><div class="bar" :style="{width:100*r.company_count/most+'%'}"/></div>
          <div class="values">{{formatCount(r.total_records)}}<br>{{formatCount(r.company_count)}}</div>
        </div>
      </section>
      <section>
        <h3>报价中点分布（K）<button class="btn" @click="full=!full">{{full?'聚焦四分位':'显示全距'}}</button></h3>
        <p class="chart-note">色块为 Q1～Q3，竖线及右侧数字为中位数。{{full?'细线为最小至最大值。':''}}</p>
        <div v-for="r in rows" :key="r.city" class="line">
          <b>{{r.city}}</b>
          <template v-if="r.salary?.median != null">
            <div class="track" :title="[r.salary.min,r.salary.q1,r.salary.median,r.salary.q3,r.salary.max].join(' / ')">
              <i v-if="full" :style="{left:pos(r.salary.min),right:'calc(100% - '+pos(r.salary.max)+')'}"/>
              <span :style="{left:pos(r.salary.q1),right:'calc(100% - '+pos(r.salary.q3)+')'}"/>
              <em :style="{left:pos(r.salary.median)}"/>
            </div>
            <strong :title="r.small_sample?'有效报价少于 '+store.sampleThreshold+' 条':''">{{formatNumber(r.salary.median)}}{{r.small_sample?'*':''}}</strong>
          </template>
          <span v-else>无有效报价</span>
        </div>
        <div class="scale"><span>0</span><span>{{formatNumber(high/2)}}</span><span>{{formatNumber(high)}} K</span></div>
        <small v-if="rows.some(r=>r.small_sample&&r.salary)">* 有效报价少于 {{store.sampleThreshold}} 条</small>
      </section>
    </div>
    <section v-if="heat.length" class="industry">
      <h3>行业结构对比
        <button class="btn" @click="difference=!difference">{{difference?'按发布量排序':'按占比差排序'}}</button>
        <button class="btn" @click="counts=!counts">{{counts?'显示占比':'显示发布量'}}</button>
      </h3>
      <p class="chart-note">{{difference?'按地区间占比极差':'按合计发布量'}}取前六。粗体为行内最高值。浅 → 深　0 ～ {{counts?formatCount(peak)+' 条':formatPercent(peak)}}</p>
      <div class="scroll-area">
        <div class="grid" :style="{gridTemplateColumns:'110px repeat('+rows.length+', minmax(72px,1fr))'}">
          <b>行业代码</b><b v-for="r in rows" :key="r.city">{{r.city}}</b>
          <template v-for="h in heat" :key="h.name"><span>{{h.name}}</span>
            <span v-for="(v,i) in (counts?h.cells:h.shares)" :key="i" :title="String(v)" :style="{fontWeight:v===Math.max(...(counts?h.cells:h.shares))?700:400,background:'rgba(6,102,102,'+(.05+.93*v/peak)+')',color:v/peak>.62?'white':'#10283b'}">{{counts?formatCount(v):v>0&&v<.001?'&lt;0.1%':formatPercent(v)}}</span>
          </template>
        </div>
      </div>
    </section>
  </div>
</template>
<style scoped>
.compare-plots{margin-bottom:20px}
h3,.scale,.key{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}
h3{font-size:15px;min-height:36px}
.key,.chart-note,.scale,small{color:var(--color-text-secondary);font-size:12px}
.key,.chart-note{margin:6px 0 12px}
.key{justify-content:flex-start;gap:18px}
.key span:before{content:'';display:inline-block;width:9px;height:9px;background:#13877e;margin-right:6px;border-radius:2px}
.key span+span:before,.bar+.bar{background:#8973b3}
.line{display:grid;grid-template-columns:48px minmax(0,1fr) 58px;gap:8px;align-items:center;min-height:52px;font-size:13px}
.values,strong{text-align:right}
.values{font-size:12px}
.bar{height:10px;margin:5px 0;background:#13877e;border-radius:2px}
.track{height:20px;position:relative;background:#f1f5f8}
.track>*{position:absolute}
.track i{top:9px;height:2px;background:#7690a3}
.track span{inset-block:0;background:#8bcec7;border:1px solid #13877e}
.track em{height:26px;top:-3px;width:3px;background:#12384b}
.scale{margin:0 66px 0 56px}
.industry{border-top:1px solid var(--color-border);margin-top:16px;padding-top:12px}
.grid{display:grid;gap:3px;font-size:13px}
.grid>*{padding:6px 4px;text-align:center;border-radius:4px}
.grid>*:first-child,.grid>span:not([title]){text-align:left}
</style>
