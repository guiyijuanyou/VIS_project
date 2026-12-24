<script setup lang="ts">
import { computed, ref } from 'vue'
import { TreemapChart } from 'echarts/charts'
import { use } from 'echarts/core'
import type { EChartsOption } from 'echarts'
import { useECharts } from '@/composables/useECharts'
import { useSource } from '@/utils/baseline'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatPercent } from '@/utils/format'
import ChartContainer from './ChartContainer.vue'
import QuoteHistogram from './QuoteHistogram.vue'
use([TreemapChart])
const store=useFilterStore()
const source=useSource()
const canvas=ref<HTMLElement|null>(null)
const summary=computed(()=>{
  const s=source.value
  if (!s) return
  const cities=store.filters.city.length ? store.filters.city : Object.keys(s.cities)
  const rows=cities.map(c=>s.cities[c]).filter(Boolean)
  const counts=s.industries.map((name,i)=>({name,value:rows.reduce((a,r)=>a+r.industry[i],0)}))
    .filter(r=>r.value).sort((a,b)=>b.value-a.value)
  const hist=Array.from({length:9},(_,i)=>rows.reduce((a,r)=>a+r.hist[i],0))
  return {hist,counts,total:counts.reduce((a,b)=>a+b.value,0)}
})
const scope=computed(()=>store.filters.city.length ? '所选 '+store.filters.city.length+' 个地区' : '全部地区')
function option():EChartsOption|null {
  const m=summary.value
  if(!m?.total) return null
  return {
    animation:false,
    color:['#126967','#315b83','#337d96','#17887f','#486d99','#466298','#216975','#3f7281','#218579','#436681'],
    tooltip:{renderMode:'richText',confine:true,formatter:p=>{
      const v=Array.isArray(p)?p[0]:p
      return v.name+'  '+formatCount(Number(v.value))+' 条  '+formatPercent(Number(v.value)/m.total)
    }},
    series:[{type:'treemap',roam:false,nodeClick:false,breadcrumb:{show:false},left:0,right:0,top:0,bottom:0,
      data:m.counts.slice(0,10), visibleMin:0,
      itemStyle:{borderWidth:1,gapWidth:2,borderColor:'#fff'},
      label:{show:true,color:'#fff',fontSize:12,lineHeight:19,formatter:p=>p.name.replace(/^type_/,'')+'\n'+formatPercent(Number(p.value)/m.total)}
    }]
  }
}
useECharts(canvas,option)
</script>
<template>
  <div v-if="summary?.total" class="duo">
    <ChartContainer title="行业发布量前十" :hint="scope+' · 面积按发布量，百分比以全部行业为分母'">
      <div ref="canvas" class="tree" role="img" :aria-label="summary.counts.slice(0,10).map(i=>i.name+' '+i.value+' 条').join('，')"/>
      <p class="chart-note">省略代码前缀 type_。{{summary.counts[0].name}} 居首，共 {{formatCount(summary.counts[0].value)}} 条。</p>
    </ChartContainer>
    <ChartContainer title="报价中点分布" :hint="scope+' · 各区间占有效报价的比例'">
      <QuoteHistogram v-if="summary.hist.some(Boolean)" :counts="summary.hist"/>
      <p v-else>当前地区无有效报价。</p>
    </ChartContainer>
  </div>
</template>
<style scoped>.tree{height:210px}</style>
