<script setup lang="ts">
import {computed} from 'vue'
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
const axes=[['company_type','行业'],['city','地区'],['education','学历'],['experience','经验']] as const
const groups=computed(()=>axes.map(([key,title])=>{
  const d=props.profile.distributions[key]
  return {key,title,...d,max:Math.max(.01,...d.items.map(i=>i.share))}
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
  <p class="chart-note">分母 {{formatCount(profile.total_records)}} 条，含未知类别。各图以本维度最高占比为满格，可滚动查看全部类别。</p>
  <div class="panels">
    <section v-for="g in groups" :key="g.key" :data-dimension="g.key">
      <h3>{{g.title}}分布 <small>{{g.items.length}} 类</small></h3>
      <div class="scroll-area dist" tabindex="0" :aria-label="g.title+'分布'">
        <div class="profile__row num" v-for="item in g.items" :key="item.value??0">
          <span>{{item.value??'未知'}}</span>
          <i><b :style="{width:item.share/g.max*100+'%'}"/></i>
          <span :title="String(item.share)">{{item.share>0 && item.share<0.001?'&lt;0.1%':formatPercent(item.share)}}</span>
          <span>{{formatCount(item.count)}} 条</span>
        </div>
      </div>
    </section>
  </div>
  <div :class="{duo:baseline && valid}">
    <SalaryBox :salary="profile.salary" :threshold="threshold"/>
    <section v-if="baseline && valid">
      <h3>报价中点分布</h3>
      <QuoteHistogram :counts="baseline.hist"/>
    </section>
  </div>
</template>
<style scoped>
.profile__stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(120px,100%),1fr));gap:12px;margin-bottom:16px}
.profile__stats :deep(.metric__value){font-size:22px}
.panels{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 32px;margin:18px 0 24px;padding-bottom:22px;border-bottom:1px solid var(--color-border)}
h3{display:flex;align-items:center;justify-content:space-between;font-size:15px;margin-bottom:8px}
small{color:var(--color-text-secondary);font-weight:400}
.dist{max-height:196px;padding-right:6px}
.profile__row{display:grid;align-items:center;grid-template-columns:100px 1fr 54px 66px;gap:6px;min-height:28px;font-size:12px;text-align:right}
.profile__row span:first-child{text-align:left;overflow-wrap:anywhere;font-family:var(--font-mono)}
i{background:#f0f4f7;height:8px;border-radius:3px}
i b{display:block;height:100%;background:#14877f;border-radius:3px}
section:nth-child(even) i b{background:#4983b4}
.profile__row:hover{background:#f2f8fa}
@container jobs (max-width:710px){.panels{grid-template-columns:1fr}}
@container jobs (max-width:345px){.profile__row{grid-template-columns:74px 1fr 46px 48px;gap:3px}.profile__stats{grid-template-columns:1fr 1fr}}
</style>
