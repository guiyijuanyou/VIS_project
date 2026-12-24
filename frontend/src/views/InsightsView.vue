<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useFilterStore } from '@/stores/filter'
import snapshot from '@/snapshot.json'
import cases from '../../../data/processed/analysis-v1/case_checks.json'

const store = useFilterStore()
const router = useRouter()
const active = ref(0)
const { industry, strata, concentration } = cases
const gap = (v: number[]) => v[0] - v[1]
const reduction = 1 - gap(industry.adjusted) / gap(industry.common_means)
const jobs: Record<string, {label: string}> = snapshot.jobs
const stages = [
  { name: '全部有效报价', values: industry.all_means },
  { name: '限定共同行业', values: industry.common_means },
  { name: '统一行业权重', values: industry.adjusted },
]
const pct = (v: number) => (100*v).toFixed(1) + '%'
function inspect(job?: string) {
  store.resetFilters()
  const f = store.filters
  if (active.value === 0) f.city = [...industry.cities]
  if (active.value === 1) {
    f.city = strata.map(s => s.city)
    f.education = [strata[0].education]
    f.experience = [strata[0].experience]
  }
  if (job) store.toggle('job_title', job)
  store.setCompareRegions(f.city)
  void router.push('/evidence')
}
</script>
<template>
  <div class="cases num">
    <h1>分析发现</h1>
    <p>固定案例 · {{ cases.data_version }} / analysis-v1 · 独立于前三页的筛选条件。报价均为有效 K 区间的中点。</p>
    <div class="tabs">
      <button v-for="(title,i) in ['行业结构与报价','同职位分层','企业集中度']" :key="title"
        :aria-pressed="active===i" @click="active=i"><small>0{{i+1}}</small>{{title}}</button>
    </div>
    <article v-if="active===0">
      <header>
        <h2>统一行业权重后，两地平均报价差缩小 {{pct(reduction)}}</h2>
        <p>{{industry.cities.join(' 与 ')}} 在 {{industry.industries.length}} 个共同行业内的均值差从
          {{gap(industry.common_means).toFixed(3)}} K 降至 {{gap(industry.adjusted).toFixed(3)}} K。</p>
      </header>
      <div class="plot">
        <h3>平均报价中点（K）</h3>
        <div v-for="s in stages" :key="s.name" class="pair">
          <h4>{{s.name}} <strong>差 {{gap(s.values).toFixed(3)}} K</strong></h4>
          <div v-for="(n,i) in s.values" :key="i" class="bar">
            {{industry.cities[i]}}<i><b :style="{width:n/16*100+'%'}"/></i>{{n.toFixed(3)}}
          </div>
        </div>
        <p>共同行业有效样本分别为 {{industry.common_n.join('、')}} 条。差值按未舍入的均值计算。行业结构只能解释部分差异，无法推断因果关系。</p>
      </div>
    </article>
    <article v-else-if="active===1">
      <header>
        <h2>限定学历与经验后，两地报价中位数均为 {{strata[0].quartiles[1]}} K</h2>
        <p :title="strata[0].job_title">职位 {{jobs[strata[0].job_title].label}} · 学历 {{strata[0].education}} · 经验 {{strata[0].experience}}</p>
      </header>
      <div class="plot duo">
        <section v-for="s in strata" :key="s.city">
          <h3>{{s.city}} · {{s.total}} 条发布</h3>
          <div class="bar">{{s.education}}<i><b :style="{width:pct(s.gi)}"/></i>{{pct(s.gi)}}</div>
          <div class="bar">{{s.experience}}<i><b :style="{width:pct(s.eas)}"/></i>{{pct(s.eas)}}</div>
          <p>两项同时满足且报价有效的记录有 {{s.valid}} 条</p>
          <h4 v-for="(v,j) in s.quartiles" :key="j">{{['下四分位','中位数','上四分位'][j]}}<strong>{{v}} K</strong></h4>
        </section>
        <p class="wide">两项占比分别以当地该职位全部发布为分母。分层后的三个分位数相同，仍可能存在其他分布差异。</p>
      </div>
    </article>
    <article v-else>
      <header><h2>两个高频职位中，前十家企业的发布占比均低于 1%</h2>
        <p>按每个职位的发布量独立排列企业，观察发布是否集中在少数企业。</p></header>
      <div class="plot">
        <h3>前十家企业合计占比 · 刻度 0 至 1%</h3>
        <div v-for="s in concentration" :key="s.job_title" class="pair">
          <h4 :title="s.job_title">{{jobs[s.job_title].label}} · {{s.companies}} 家企业</h4>
          <div class="bar">前十家<i><b :style="{width:s.top10_share*10000+'%'}"/></i>{{(s.top10_share*100).toFixed(3)}}%</div>
          <p>前十家共发布 {{Math.round(s.top10_share*s.n)}} 条，全部发布 {{s.n}} 条。</p>
        </div>
        <p>统计单位为发布记录，无法据此推算实际招聘人数。</p>
      </div>
    </article>
    <footer v-if="store.dataVersion===cases.data_version">
      <span>查看明细将替换现有筛选，保留无效报价供核对。</span>
      <button v-if="active!==2" class="btn btn--primary" @click="inspect(active===1?strata[0].job_title:undefined)">查看两地原始记录</button>
      <template v-else><button v-for="s in concentration" :key="s.job_title" class="btn" @click="inspect(s.job_title)">查看 {{jobs[s.job_title].label}} 明细</button></template>
    </footer>
    <p v-else>接入 {{cases.data_version}} 后可从案例跳转至原始记录。</p>
  </div>
</template>
<style scoped>
.cases{max-width:1060px;margin:auto}
p,footer{color:var(--color-text-secondary);font-size:14px}
.tabs{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:24px 0 16px}
.tabs button,article{background:white;border:1px solid var(--color-border);border-radius:14px;overflow:hidden}
.tabs button{padding:16px 6px;font-size:16px;font-weight:600}
small{margin-right:10px;opacity:.8}
.tabs button[aria-pressed=true]{background:#0a706a;color:white}
header{background:linear-gradient(110deg,#123949,#125e60);padding:clamp(18px,3vw,36px);color:white}
header p{color:#d5f1ef;margin-top:8px}
h2{font-size:clamp(19px,2vw,26px)}
.plot{padding:clamp(14px,3vw,36px)}
h3{font-size:16px;margin-bottom:14px}
.pair{padding:10px 0 14px;border-bottom:1px solid var(--color-border);margin-bottom:14px}
.bar,h4,footer{display:flex;align-items:center;gap:10px;margin:10px 0}
h4{justify-content:space-between}
strong{color:var(--color-brand)}
.bar{display:grid;grid-template-columns:52px 1fr 62px;font-size:13px}
i,b{display:block;background:#edf2f5;border-radius:4px;height:16px}
b{background:#10847b}
.bar+.bar b,.pair:nth-child(3) .bar:only-of-type b{background:#4983b4}
.wide{grid-column:1/-1}
footer{flex-wrap:wrap;margin-top:18px}
footer span{margin-right:auto}
@media(max-width:600px){small{display:block;margin:0}.tabs button{font-size:13px}.tabs{gap:4px}}
</style>
