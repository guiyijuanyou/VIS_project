<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import { formatCount, shortLabel } from '@/utils/format'
import PageHeader from '@/components/PageHeader.vue'
import ChartContainer from '@/components/ChartContainer.vue'
import SearchInput from '@/components/SearchInput.vue'
import Pagination from '@/components/Pagination.vue'
import Tag from '@/components/Tag.vue'
import JobProfile from '@/components/JobProfile.vue'
import DistanceMatrix from '@/components/DistanceMatrix.vue'
import StateBlock from '@/components/StateBlock.vue'
import EmptyState from '@/components/EmptyState.vue'

import { useJobCodes } from '@/utils/baseline'

const router = useRouter()
const { label, resolve } = useJobCodes()
const store = useFilterStore()
const recent = ref<string[]>([])
watch(() => store.focusJob, code => {
  if (code) recent.value = [code, ...recent.value.filter(x => x !== code)].slice(0, 4)
}, { immediate: true })
const keyword = ref('')
const search = ref('')
const page = ref(1)
const comparison = ref<HTMLElement | null>(null)

const optionsQuery = useAsyncQuery(signal => api.jobOptions(resolve(search.value.trim()), page.value, 10, signal))
const options = optionsQuery.data

function loadOptions(nextPage?: number) {
  if (!nextPage) search.value = keyword.value.trim()
  page.value = nextPage ?? 1
  void optionsQuery.run()
}

// 搜索仅改变候选列表。已选择的画像保持可见，翻页不会改变当前焦点。
if (store.filters.job_title.length) store.setFocusJob(store.filters.job_title[0])
watch(options, result => {
  if (!store.focusJob && result?.items.length) store.setFocusJob(result.items[0].job_title)
})
loadOptions()

const profileQuery = useAsyncQuery(async signal => {
  const job = store.focusJob
  if (!job) return null
  const result = await api.jobProfile(store.filters, job, signal)
  if (result.job_title !== job) throw new Error('画像返回的职位代码与当前选择不一致。')
  return result
})
const profile = profileQuery.data
watch([() => store.queryKey, () => store.focusJob], () => void profileQuery.run(), { immediate: true })

function openEvidence() {
  store.applyFocusJob()
  void router.push({ name: 'evidence' })
}

// 比较集合独立于画像与普通筛选。只提交基线候选，保留用户选择的顺序。
const candidates = computed(() => (store.meta?.distance_candidates ?? []).map(c => ({ ...c, label: label(c.value, c.label) })))
const distanceQuery = useAsyncQuery(async signal => {
  const jobs = [...store.compareJobs]
  if (jobs.length < 2) return null
  const result = await api.jobDistance(jobs, signal)
  if (result.job_titles.length !== jobs.length || result.matrix.length !== jobs.length ||
      jobs.some((job, index) => result.job_titles[index] !== job || result.matrix[index]?.length !== jobs.length)) {
    throw new Error('矩阵维度或职位顺序与本次选择不一致。')
  }
  return result
})
const distance = distanceQuery.data
watch(() => [...store.compareJobs], () => void distanceQuery.run(), { immediate: true })
</script>

<template>
  <PageHeader title="职位画像" subtitle="查看单个职位的发布结构和报价分布，比较不同职位的差异。">
    <template #actions>
      <button class="btn btn--ghost" type="button" @click="comparison?.scrollIntoView()">比较职位 ↓</button>
    </template>
  </PageHeader>

  <ChartContainer class="picker" title="选择职位" hint="按原代码或完整候选编号搜索，区分大小写。每个职位旁列出全局记录数。">
    <template #meta>
      <SearchInput v-model="keyword" placeholder="输入完整或部分职位代码" width="100%" @submit="loadOptions()" />
      <button v-if="search" class="btn btn--ghost" type="button" @click="keyword = ''; loadOptions()">查看全部</button>
    </template>
    <div class="shortcuts" v-if="store.dataVersion==='clean-v1'">
      案例职位
      <button v-for="id in ['J071361','J126964','J133523']" :key="id" @click="store.setFocusJob(resolve(id))">{{id}}</button>
      <template v-if="recent.length>1">最近查看
        <button v-for="code in recent.slice(1)" :key="code" :title="code" @click="store.setFocusJob(code)">{{shortLabel(label(code),12)}}</button>
      </template>
    </div>
    <StateBlock
      :status="optionsQuery.status.value" :error="optionsQuery.error.value"
      :empty="!options?.items.length" empty-title="没有匹配的职位"
      empty-text="请核对原代码及大小写，或清空搜索词。"
      @retry="optionsQuery.run()"
    >
      <div class="choices choices--jobs">
        <button
          v-for="item in options?.items" :key="item.job_title" type="button" class="choice num"
          :aria-pressed="store.focusJob === item.job_title"
          :title="item.job_title" :aria-label="`查看 ${item.job_title} 画像，全局 ${item.total_records} 条`"
          @click="store.setFocusJob(item.job_title)"
        >
          <span class="mono">{{ shortLabel(label(item.job_title, item.label), 14) }}</span>
          <span class="choice__count">{{ formatCount(item.total_records) }}</span>
        </button>
      </div>
      <Pagination
        v-if="options && options.total > options.page_size"
        :page="options.page" :page-size="options.page_size" :total="options.total"
        :max-page="Math.ceil(options.total / options.page_size)"
        @change="loadOptions"
      />
    </StateBlock>
  </ChartContainer>

  <ChartContainer class="portrait" :title="store.focusJob ? '职位画像 · ' + label(store.focusJob) : '职位画像'"
    :hint="store.focusJob ? '以当前职位替换职位筛选，保留其余条件。' : undefined">
    <template #meta>
      <button v-if="profile?.total_records && profileQuery.status.value === 'success'" type="button"
        class="btn" title="将职位筛选改为当前代码，查看对应来源行" @click="openEvidence">
        按此职位查明细
      </button>
    </template>
    <StateBlock
      :status="profileQuery.status.value" :error="profileQuery.error.value" :empty="!profile?.total_records"
      :empty-title="profile ? '当前职位没有匹配记录' : '尚未选择职位'"
      :empty-text="profile ? '请放宽筛选条件或切换职位。' : '请从上方搜索结果中选择职位代码。'"
      @retry="profileQuery.run()"
    >
      <JobProfile v-if="profile" :profile="profile" :threshold="store.sampleThreshold" />
    </StateBlock>
  </ChartContainer>

  <div ref="comparison" class="comparison">
    <ChartContainer title="职位差异度矩阵" hint="选择 2～4 个候选职位比较。全局基线不随筛选重算。">
      <template #meta><Tag>已选 {{ store.compareJobs.length }} / 4</Tag></template>
      <EmptyState
        v-if="candidates.length < 2" title="暂时无法比较职位"
        :hint="store.meta?.analysis_version ? '基线候选不足两个。' : '算法尚未就绪，仍可查看上方职位画像。'"
      />
      <template v-else>
        <div class="choices choices--compare">
          <button
            v-for="candidate in candidates" :key="candidate.value" type="button" class="choice mono"
            :title="candidate.value" :aria-label="`比较 ${candidate.value}`"
            :aria-pressed="store.compareJobs.includes(candidate.value)"
            @click="store.toggleCompareJob(candidate.value)"
          >
            <span aria-hidden="true">{{ store.compareJobs.includes(candidate.value) ? '✓' : '+' }}</span>
            <span>{{ shortLabel(candidate.label, 14) }}</span>
          </button>
        </div>
        <div v-if="store.compareJobs.length" class="order">
          <span>已选顺序　<span class="mono">{{ store.compareJobs.map(code => label(code)).join(' → ') }}</span></span>
          <button v-if="store.compareJobs.length > 1" class="btn" type="button" @click="store.compareJobs.reverse()">反转顺序</button>
          <button class="btn btn--ghost" type="button" @click="store.compareJobs = []">清空比较</button>
        </div>
        <p v-if="store.compareJobs.length === 4" class="chart-note">继续选择将替换列表首项。</p>
        <p v-if="store.compareJobs.length === 1" class="chart-note">再选一个候选职位即可查看差异。</p>
        <StateBlock v-if="store.compareJobs.length >= 2"
          :status="distanceQuery.status.value" :error="distanceQuery.error.value" algorithm="职位差异度矩阵" @retry="distanceQuery.run()"
        >
          <DistanceMatrix v-if="distance" :data="distance" :candidates="candidates" />
        </StateBlock>
      </template>
    </ChartContainer>
  </div>
</template>

<style scoped>
.shortcuts { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:10px; color:#526776; font-size:13px }
.shortcuts button { border:0; border-radius:6px; padding:5px 10px; color:#125a55; background:#eaf6f3 }
.shortcuts button:hover { background:#cce7e4 }
.picker, .portrait {
  container-type: inline-size;
  container-name: jobs;
}

.portrait :deep(.chart__title) {
  overflow-wrap: anywhere;
}

.picker :deep(.chart__head) {
  flex-wrap: wrap;
  align-items: center;
}

.picker :deep(.chart__meta) {
  width: min(100%, 340px);
  flex-wrap: nowrap;
}

.picker :deep(.btn) {
  flex-shrink: 0;
}

.choices {
  display: grid;
  column-gap: var(--space-6);
}

.choices--jobs {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

.choices--compare {
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 128px), 1fr));
}

.choices:not(:last-child) {
  margin-bottom: var(--space-3);
}

.choice {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  text-align: left;
  min-width: 0;
  min-height: var(--row-height);
  padding: var(--space-1) 0;
  border: 0;
  background: none;
  color: var(--color-text);
  overflow-wrap: anywhere;
}

.choices--jobs .choice {
  justify-content: space-between;
  border-bottom: var(--border-width) solid var(--color-border);
}

.choice__count {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  flex: none;
}

.choice:hover, .choice[aria-pressed="true"] {
  color: var(--color-brand);
}

.choice[aria-pressed="true"] {
  font-weight: var(--weight-semibold);
}

.choice:hover .mono, .choice[aria-pressed="true"] .mono,
.choices--compare .choice:hover span:last-child {
  text-decoration: underline;
  text-underline-offset: 3px;
}

.order {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  overflow-wrap: anywhere;
}

.order .mono {
  color: var(--color-brand-strong);
}

.order > span:first-child {
  flex: 1 1 200px;
}

.comparison {
  scroll-margin-top: calc(var(--topbar-height) + var(--space-3));
}

@container jobs (max-width: 710px) {
  .choices--jobs { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 600px) {
  .picker :deep(.chart__meta) { width: 100%; }
  .choices { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 var(--space-4); }
}
</style>
