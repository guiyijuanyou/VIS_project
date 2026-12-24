<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api/endpoints'
import type { JobProfileResponse } from '@/api/types'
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

const router = useRouter()
const store = useFilterStore()
const keyword = ref('')
const search = ref('')
const page = ref(1)
const activeDimension = ref<keyof JobProfileResponse['distributions']>('company_type')
const comparison = ref<HTMLElement | null>(null)

const optionsQuery = useAsyncQuery(signal => api.jobOptions(search.value, page.value, 10, signal))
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
const candidates = computed(() => store.meta?.distance_candidates ?? [])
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
  <PageHeader title="职位画像与差异" subtitle="先查看单个职位的发布结构与报价，再比较候选职位的全局差异。">
    <template #actions>
      <button class="btn" type="button" @click="comparison?.scrollIntoView()">比较职位 ↓</button>
    </template>
  </PageHeader>

  <ChartContainer title="选择职位" hint="按原代码搜索，区分大小写。下方数字为全局记录数，点击代码查看画像。">
    <div class="picker">
      <SearchInput v-model="keyword" placeholder="输入完整或部分职位代码" width="min(100%, 360px)" @submit="loadOptions()" />
      <button v-if="search" class="btn btn--ghost" type="button" @click="keyword = ''; loadOptions()">查看全部</button>
    </div>
    <StateBlock
      :status="optionsQuery.status.value" :error="optionsQuery.error.value"
      :empty="!options?.items.length" empty-title="没有匹配的职位"
      empty-text="请核对原代码及大小写，或清空搜索词。"
      @retry="optionsQuery.run()"
    >
      <div class="choices">
        <button
          v-for="item in options?.items" :key="item.job_title" type="button" class="btn num"
          :aria-pressed="store.focusJob === item.job_title"
          :title="item.job_title" :aria-label="`查看 ${item.job_title} 画像，全局 ${item.total_records} 条`"
          @click="store.setFocusJob(item.job_title)"
        >
          <span class="mono">{{ shortLabel(item.label, 14) }}</span> · {{ formatCount(item.total_records) }}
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

  <ChartContainer title="职位画像" :hint="store.focusJob ? '仅将职位条件设为当前代码，保留其余筛选。' : undefined">
    <template #meta>
      <button v-if="profile?.total_records && profileQuery.status.value === 'success'" type="button"
        class="btn btn--primary" title="将职位筛选改为当前代码，查看对应来源行" @click="openEvidence">
        按此职位查明细
      </button>
    </template>
    <p v-if="store.focusJob" class="focus">当前职位 <strong class="mono">{{ store.focusJob }}</strong></p>
    <StateBlock
      :status="profileQuery.status.value" :error="profileQuery.error.value" :empty="!profile?.total_records"
      :empty-title="profile ? '当前职位没有匹配记录' : '尚未选择职位'"
      :empty-text="profile ? '请放宽筛选条件或切换职位。' : '请从上方搜索结果中选择职位代码。'"
      @retry="profileQuery.run()"
    >
      <JobProfile v-if="profile" v-model="activeDimension" :profile="profile" :threshold="store.sampleThreshold" />
    </StateBlock>
  </ChartContainer>

  <div ref="comparison" class="comparison">
    <ChartContainer title="职位差异度矩阵" hint="从下方候选中选择 2～4 个职位。全局基线不随筛选重算。">
      <template #meta><Tag tone="brand">全局基线 · {{ store.compareJobs.length }} / 4</Tag></template>
      <EmptyState
        v-if="candidates.length < 2" title="暂时无法比较职位"
        :hint="store.meta?.analysis_version ? '基线候选不足两个。' : '算法尚未就绪，仍可查看上方职位画像。'"
      />
      <template v-else>
        <div class="choices">
          <button
            v-for="candidate in candidates" :key="candidate.value" type="button" class="btn mono"
            :title="candidate.value" :aria-label="`比较 ${candidate.value}`"
            :aria-pressed="store.compareJobs.includes(candidate.value)"
            @click="store.toggleCompareJob(candidate.value)"
          >
            <strong v-if="store.compareJobs.includes(candidate.value)">{{ store.compareJobs.indexOf(candidate.value) + 1 }} ·</strong>
            {{ shortLabel(candidate.label, 14) }}
          </button>
        </div>
        <div v-if="store.compareJobs.length" class="order">
          <span>已选顺序　<span class="mono">{{ store.compareJobs.join(' → ') }}</span></span>
          <button v-if="store.compareJobs.length > 1" class="btn" type="button" @click="store.compareJobs.reverse()">反转顺序</button>
          <button class="btn btn--ghost" type="button" @click="store.compareJobs = []">清空比较</button>
        </div>
        <p v-if="store.compareJobs.length === 4" class="chart-note">继续选择将替换列表首项。</p>
        <p v-if="store.compareJobs.length === 1" class="chart-note">再选一个候选职位即可查看差异。</p>
        <StateBlock v-if="store.compareJobs.length >= 2"
          :status="distanceQuery.status.value" :error="distanceQuery.error.value" @retry="distanceQuery.run()"
        >
          <DistanceMatrix v-if="distance" :data="distance" :candidates="candidates" />
        </StateBlock>
      </template>
    </ChartContainer>
  </div>
</template>

<style scoped>
.picker, .choices, .order, .focus {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.choices:last-child {
  margin-bottom: 0;
}

.choices button[aria-pressed="true"] {
  border-color: var(--color-brand);
  background: var(--color-brand-soft);
  color: var(--color-brand-strong);
}

.focus, .order {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  overflow-wrap: anywhere;
}

.focus strong, .order .mono {
  color: var(--color-brand-strong);
}

.order > span:first-child {
  flex: 1 1 200px;
}

.comparison {
  scroll-margin-top: calc(var(--topbar-height) + var(--space-3));
}
</style>
