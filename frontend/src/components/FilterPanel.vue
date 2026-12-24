<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { dimensionNames, dimensions, useFilterStore, type FilterDimension } from '@/stores/filter'
import { shortLabel } from '@/utils/format'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import Tag from './Tag.vue'

import { useJobCodes } from '@/utils/baseline'
const { label, resolve, summary } = useJobCodes()
const store = useFilterStore()
const expanded = ref(window.innerWidth > 960 && window.innerHeight >= 850)
const jobText = ref('')
const jobs = useAsyncQuery(signal => api.jobOptions(resolve(jobText.value.trim()), 1, 20, signal))
const jobChoices = computed(() => jobs.data.value?.items ?? [])
watch(jobText, () => { void jobs.run() }, { immediate: true })

function add(key: FilterDimension, code: string) {
  if (code && !store.filters[key].includes(code)) store.toggle(key, code)
}
function selectCode(key: FilterDimension, event: Event) {
  const target = event.target as HTMLSelectElement
  add(key, target.value)
  target.value = ''
}
function addJob() {
  add('job_title', resolve(jobText.value.trim()))
  jobText.value = ''
}

const low = ref<number | ''>('')
const high = ref<number | ''>('')
const rangeError = computed(() => {
  if (low.value !== '' && high.value !== '' && low.value > high.value) return '最低报价不能大于最高报价'
  return ''
})
const dirty = computed(() => low.value !== (store.filters.salary_min ?? '') || high.value !== (store.filters.salary_max ?? ''))
watch(() => store.filters, () => {
  low.value = store.filters.salary_min ?? ''
  high.value = store.filters.salary_max ?? ''
  jobText.value = ''
}, { immediate: true })
function applyRange() {
  if (rangeError.value) return
  store.filters.salary_min = low.value === '' ? null : low.value
  store.filters.salary_max = high.value === '' ? null : high.value
}
function clearRange() {
  low.value = high.value = ''
  applyRange()
}
</script>

<template>
  <aside class="filter scroll-area" aria-label="分析条件">
    <header class="filter__head">
      <h2>
        <svg width="18" height="18" viewBox="0 0 20 20" stroke="currentColor" fill="none" stroke-width="1.5" stroke-linecap="round" aria-hidden="true">
          <path d="M2 6h4m4 0h8M2 14h8m4 0h4"/><circle cx="8" cy="6" r="2"/><circle cx="12" cy="14" r="2"/>
        </svg>
        分析条件 <small>多选 · 区分大小写</small> <span v-if="store.activeCount" class="num">{{ store.activeCount }} 项</span></h2>
      <button class="btn btn--ghost expand" type="button" :aria-expanded="expanded" @click="expanded = !expanded">
        {{ expanded ? '收起' : '展开筛选' }}
      </button>
      <button class="btn btn--ghost" type="button" :disabled="!store.activeCount && !dirty && !jobText" @click="store.resetFilters()">清除筛选</button>
    </header>
    <p v-if="store.activeCount && !expanded" class="summary" :title="summary">{{ summary }}</p>
    <div v-show="expanded" class="groups" :class="{ expanded }">

      <section v-for="key in dimensions" :key="key" class="group">
        <label :for="'filter-' + key">{{ dimensionNames[key] }}<span class="visually-hidden">代码</span></label>
        <div v-if="store.filters[key].length" class="selected">
          <Tag v-for="code in store.filters[key]" :key="code" tone="brand" removable :title="code" @remove="store.toggle(key, code)">
            {{ shortLabel(key === 'job_title' ? label(code) : code, 19) }}
          </Tag>
        </div>
        <span v-if="store.filters[key].length >= 50" class="note">已选满 50 项，请先移除部分代码。</span>
        <template v-else-if="key === 'job_title'">
          <form @submit.prevent="addJob">
            <input id="filter-job_title" v-model="jobText" class="field" list="job-choices" placeholder="原码或编号" autocomplete="off" />
            <datalist id="job-choices">
              <option v-for="job in jobChoices" :key="job.job_title" :value="job.job_title">{{ label(job.job_title, job.label) }}</option>
            </datalist>
            <button class="btn" type="submit" :disabled="!jobText.trim()" aria-label="添加职位">添加</button>
          </form>
          <button v-if="jobs.error.value" type="button" class="note" :title="jobs.error.value" @click="jobs.run()">选项加载失败，点击重试</button>
        </template>
        <select v-else :id="'filter-' + key" class="field" :class="{ chosen: store.filters[key].length }" @change="selectCode(key, $event)">
          <option value="">{{ store.filters[key].length ? '继续添加' : '全部' }}{{ dimensionNames[key] }}</option>
          <option v-for="item in store.meta?.filter_options[key]" :key="item.value" :value="item.value" :disabled="store.filters[key].includes(item.value)">
            {{ item.value }}{{ item.label && item.label !== item.value ? ' · ' + item.label : '' }}
          </option>
        </select>
      </section>
      <section class="group salary">
        <div class="filter__head">
          <strong>报价中点（K）</strong>
          <button v-if="dirty || low !== '' || high !== ''" class="clear" type="button" @click="clearRange">清空范围</button>
        </div>
        <form @submit.prevent="applyRange">
          <input v-model.number="low" class="field" type="number" min="0" step="any" placeholder="最低" aria-label="最低报价" />
          <span>–</span>
          <input v-model.number="high" class="field" type="number" min="0" step="any" placeholder="最高" aria-label="最高报价" />
          <button class="btn" type="submit" :disabled="!dirty || !!rangeError">应用</button>
        </form>
        <p v-if="rangeError" role="alert">{{ rangeError }}，未应用。</p>
        <p v-else class="note">{{ dirty ? '范围尚未应用。' : '含上下限。设置后仅保留有效报价。' }}</p>
      </section>
    </div>
  </aside>
</template>

<style scoped>
.filter {
  position: static;
  order:-1;
  top: calc(var(--topbar-height) + var(--space-6));
  padding: 0 2px 2px var(--column-gap);
  margin: 0 -2px -2px 0;
  max-height: none;
  border-left: 1px solid var(--color-border);
  min-width: 0;
}
.filter__head, form, h2 { display: flex; align-items: center; gap: var(--space-2); }
.filter__head { justify-content: space-between; }
h2 { font-size: var(--text-lg); }
small {font-size:12px;font-weight:400;color:#526777}
@media(max-width:650px){small{display:none}}
h2 span { font-size: var(--text-xs); color: var(--color-brand); }
.filter__head .btn { padding: 0; background: transparent; }
.filter__head .btn:not(:disabled):hover { text-decoration: underline; text-underline-offset: 4px; }
.groups { display: grid; gap: 17px; margin-top: var(--space-2); }
.note, .summary { color: var(--color-text-secondary); font-size: var(--text-sm); }
.group { display: grid; min-width: 0; gap: 6px; }
.group label, strong { font-size: var(--text-sm); font-weight: var(--weight-semibold); }
.salary { margin-top: var(--space-1); padding-top: var(--space-4); border-top: 1px solid var(--color-border); }
.salary .note { font-size: var(--text-xs); }
.selected { display: flex; flex-wrap: wrap; gap: var(--space-1) var(--space-3); }
.field { width: 100%; }
select.field { color: var(--color-text-secondary); }
select.chosen { color: var(--color-brand); }
.btn { flex: none; padding: 0 10px; }
.clear, button.note { border: 0; background: none; font-size: var(--text-xs); color: var(--color-brand); }
[role="alert"] { color: var(--color-negative); font-size: var(--text-sm); }
.expand { display:inline-flex; margin-left:auto; }
.summary { overflow-wrap:anywhere }
@media (min-width:961px) {
  .workspace .filter { margin:0; padding:8px 16px 10px; overflow:visible; }
  .filter__head .btn { min-height:28px; }
  h2 { font-size:15px; }
  .groups { grid-template-columns:1fr 1fr 1.45fr 1fr 1fr minmax(230px,1.7fr); gap:12px; align-items:start; margin-top:4px; }
  .groups > .note { display:none; }
  .salary { padding:0; margin:0; border:0; }
  .selected { order:3; }
  .salary .note { line-height:1.15; }
}
@media (min-width:961px) and (max-width:1130px) { .groups { grid-template-columns:1fr 1fr 1.5fr; } }

@media (max-width: 960px) {
  .filter {
    position: static;
    order: -1;
    margin: 0;
    padding: 0 0 var(--space-3);
    max-height: none;
    overflow: visible;
    border: 0;
    border-bottom: 1px solid var(--color-border);
  }
  .groups {
    display: none;
    grid-template-columns: repeat(auto-fit, minmax(min(100%, 218px), 1fr));
    align-items: start;
    gap: var(--space-4);
    padding-bottom: var(--space-2);
  }
  .groups.expanded { display: grid; }
  .groups > .note { grid-column: 1 / -1; }
  .salary { padding: 0; margin: 0; border: none; }
  .expand { display: inline-flex; margin-left: auto; }
  .summary { display: block; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
  h2 { font-size: var(--text-md); }
}
</style>
