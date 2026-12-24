<script setup lang="ts">
import {computed, ref} from 'vue'
import type { JobProfileResponse } from '@/api/types'
import {formatCount,formatPercent,formatNumber} from '@/utils/format'
import {useFilterStore} from '@/stores/filter'
import {useSource} from '@/utils/baseline'
import MetricCard from './MetricCard.vue'
import SalaryBox from './SalaryBox.vue'
import QuoteHistogram from './QuoteHistogram.vue'

const props=defineProps<{profile:JobProfileResponse;threshold:number}>()
const store=useFilterStore()
const source=useSource()
const valid=computed(()=>props.profile.salary?.valid_count??0)
const expanded = ref<string[]>([])
const colors = ['#106f68','#467bb0','#8b77ad','#d39844','#71bbb0','#a2b7cc','#63728c']
const axes=[['company_type','行业'],['city','地区'],['education','学历'],['experience','经验']] as const
const groups=computed(()=>axes.map(([key,title])=>{
  const d=props.profile.distributions[key]
  return {key,title,...d, stacked: key === 'education' || key === 'experience',
    max: Math.max(0.1, Math.ceil(Math.max(...d.items.map(i => i.share)) * 10) / 10)}
}))
const baseline=computed(()=>{
  const f=store.filters
  if(f.city.length||f.experience.length||f.education.length||f.company_type.length||f.salary_min!=null||f.salary_max!=null) return
  return source.value?.jobs[props.profile.job_title]
})
</script>
<template>
  <div class="profile__stats">
    <MetricCard label="发布记录数" :value="formatCount(profile.total_records)" unit="条"/>
    <MetricCard label="覆盖地区" :value="formatCount(groups[1].items.filter(i=>i.value!=null).length)"/>
    <MetricCard v-if="baseline" label="企业数" :value="formatCount(baseline.companies)"/>
    <MetricCard label="有效报价率" :value="formatPercent(valid/profile.total_records)"/>
    <MetricCard label="报价中位数" :value="valid ? formatNumber(profile.salary?.median) : '无有效报价'" :unit="valid?'K':undefined"/>
  </div>
  <p class="insight" v-if="groups[0].items.length && groups[1].items.length">
    发布最多的行业为 <b>{{groups[0].items[0].value??'未知'}}</b>（{{formatPercent(groups[0].items[0].share)}}），
    地区为 <b>{{groups[1].items[0].value??'未知'}}</b>（{{formatPercent(groups[1].items[0].share)}}）。
  </p>
  <p class="chart-note">分母 {{formatCount(profile.total_records)}} 条，含未知类别。点击类别添加或移除筛选。行业与地区使用独立百分比刻度。</p>
  <div class="panels">
    <section v-for="g in groups" :key="g.key" :data-dimension="g.key">
      <h3>{{g.title}}分布 <small>{{g.items.length}} 类 · 0–{{formatPercent(g.stacked ? 1 : g.max,0)}}</small></h3>
      <div class="stack" v-if="g.stacked">
        <i v-for="(item,j) in g.items" :key="j" :style="{width:item.share*100+'%',background:colors[j%colors.length]}"
          :title="(item.value??'未知')+' '+formatPercent(item.share)"/>
      </div>
      <div class="scroll-area dist" tabindex="0" :aria-label="g.title+'分布'">
        <button class="profile__row num" v-for="(item,j) in g.items" :key="item.value??0"
          v-show="g.stacked || j<6 || expanded.includes(g.key)"
          :disabled="!item.value" :aria-pressed="!!item.value && store.filters[g.key].includes(item.value)"
          @click="item.value && store.toggle(g.key,item.value)">
          <span>{{item.value??'未知'}}</span>
          <i v-if="g.stacked" class="dot" :style="{background:colors[j%colors.length]}"/>
          <i v-else><b :style="{width:item.share/g.max*100+'%'}"/></i>
          <span :title="String(item.share)">{{item.share>0 && item.share<0.001?'&lt;0.1%':formatPercent(item.share)}}</span>
          <span>{{formatCount(item.count)}} 条</span>
        </button>
      </div>
      <button class="more" v-if="!g.stacked && g.items.length>6"
        @click="expanded=expanded.includes(g.key)?expanded.filter(x=>x!==g.key):[...expanded,g.key]">
        {{expanded.includes(g.key)?'收起':'查看全部 '+g.items.length+' 类'}}
      </button>
    </section>
  </div>
  <div :class="{duo:baseline && valid}">
    <SalaryBox :salary="profile.salary" :threshold="threshold"/>
    <section v-if="baseline && valid">
      <h3>报价中点分布</h3>
      <QuoteHistogram :counts="baseline.hist" :median="profile.salary?.median"/>
    </section>
  </div>
</template>
<style scoped>
.stack{display:flex;margin-bottom:10px}
.stack i{height:16px;border-radius:0}
.profile__row:has(.dot){grid-template-columns:12px 1fr 54px 66px}
.dot{width:10px;grid-column:1;grid-row:1}
.profile__row:has(.dot) span:first-child{grid-column:2}
.more{border:0;background:none;color:var(--color-brand);font-size:13px;margin-top:6px}
button.profile__row{width:100%;background:white;border:0;padding:0}
button.profile__row[aria-pressed=true]{background:#e6f4f1}

.profile__stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(120px,100%),1fr));gap:12px;margin-bottom:16px}
.profile__stats :deep(.metric__value){font-size:22px}
.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 32px;margin:18px 0 24px;padding-bottom:22px;border-bottom:1px solid var(--color-border)}
h3{display:flex;align-items:center;justify-content:space-between;font-size:15px;margin-bottom:8px}
small{color:var(--color-text-secondary);font-weight:400}
.dist{max-height:210px;padding-right:6px}
.profile__row{display:grid;align-items:center;grid-template-columns:100px 1fr 54px 66px;gap:6px;min-height:28px;font-size:12px;text-align:right}
.profile__row span:first-child{text-align:left;overflow-wrap:anywhere;font-family:var(--font-mono)}
i{background:#f0f4f7;height:8px;border-radius:3px}
i b{display:block;height:100%;background:#14877f;border-radius:3px}
section:nth-child(even) i b{background:#4983b4}
.profile__row:hover{background:#f2f8fa}
@container jobs (max-width:710px){.panels{grid-template-columns:1fr}}
@container jobs (max-width:345px){.profile__row{grid-template-columns:74px 1fr 46px 48px;gap:3px}.profile__stats{grid-template-columns:1fr 1fr}}
</style>
