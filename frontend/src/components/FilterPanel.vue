<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { dimensionNames, dimensions, useFilterStore, type FilterDimension } from '@/stores/filter'
import { shortLabel } from '@/utils/format'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import Tag from './Tag.vue'

const store = useFilterStore()
const expanded = ref(false)
const jobText = ref('')
const jobs = useAsyncQuery(signal => api.jobOptions(jobText.value.trim(), 1, 20, signal))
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
  add('job_title', jobText.value.trim())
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
  <aside class="panel filter" aria-label="分析条件">
    <header class="filter__head">
      <h2>分析条件 <span v-if="store.activeCount" class="num">{{ store.activeCount }} 项</span></h2>
      <button class="btn btn--ghost expand" type="button" :aria-expanded="expanded" @click="expanded = !expanded">
        {{ expanded ? '收起' : '展开筛选' }}
      </button>
      <button class="btn btn--ghost" type="button" :disabled="!store.activeCount && !dirty && !jobText" @click="store.resetFilters()">重置</button>
    </header>
    <div class="groups" :class="{ expanded }">
      <p class="note">同一项可多选，满足其中之一即可。不同项须同时满足。代码区分大小写。</p>
      <section v-for="key in dimensions" :key="key" class="group">
        <label :for="'filter-' + key">{{ dimensionNames[key] }}代码</label>
        <div v-if="store.filters[key].length" class="selected">
          <Tag v-for="code in store.filters[key]" :key="code" tone="brand" removable :title="code" @remove="store.toggle(key, code)">
            {{ shortLabel(code, 19) }}
          </Tag>
        </div>
        <span v-if="store.filters[key].length >= 50" class="note">已选满 50 项，请先移除部分代码。</span>
        <template v-else-if="key === 'job_title'">
          <form @submit.prevent="addJob">
            <input id="filter-job_title" v-model="jobText" class="field" list="job-choices" placeholder="输入或选择原代码" autocomplete="off" />
            <datalist id="job-choices">
              <option v-for="job in jobChoices" :key="job.job_title" :value="job.job_title">{{ job.label }}</option>
            </datalist>
            <button class="btn" type="submit" :disabled="!jobText.trim()" aria-label="添加职位">添加</button>
          </form>
          <button v-if="jobs.error.value" type="button" class="note" :title="jobs.error.value" @click="jobs.run()">选项加载失败，点击重试</button>
        </template>
        <select v-else :id="'filter-' + key" class="field" @change="selectCode(key, $event)">
          <option value="">选择{{ dimensionNames[key] }}</option>
          <option v-for="item in store.meta?.filter_options[key]" :key="item.value" :value="item.value" :disabled="store.filters[key].includes(item.value)">
            {{ item.value }}{{ item.label && item.label !== item.value ? ' · ' + item.label : '' }}
          </option>
        </select>
      </section>
      <section class="group">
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
        <p v-else class="note">{{ dirty ? '范围尚未应用。' : '包含边界，设置后仅保留有效报价。' }}</p>
      </section>
    </div>
  </aside>
</template>

<style scoped>
.filter {
  position: sticky;
  top: calc(var(--topbar-height) + var(--space-4));
  padding: var(--space-4);
  max-height: calc(100vh - var(--topbar-height) - var(--space-6));
  overflow-y: auto;
  font-size: var(--text-sm);
}
.filter__head, form { display: flex; align-items: center; gap: var(--space-1); }
.filter__head { justify-content: space-between; }
h2 { font-size: var(--text-md); }
h2 span { font-size: var(--text-xs); color: var(--color-brand); }
.groups { display: grid; gap: var(--space-3); margin-top: var(--space-2); }
.note { color: var(--color-text-secondary); font-size: var(--text-xs); }
.group { display: grid; min-width: 0; gap: 6px; }
.group label { font-weight: var(--weight-semibold); }
.group:last-child { padding-top: var(--space-3); border-top: 1px solid var(--color-border); }
.selected { display: flex; flex-wrap: wrap; gap: var(--space-1); }
.field { width: 100%; }
.btn { flex: none; padding: 0 var(--space-2); }
.clear, button.note { border: 0; background: none; font-size: var(--text-xs); color: var(--color-brand); }
[role="alert"] { color: var(--color-negative); }
.expand { display: none; }
@media (max-width: 960px) {
  .filter { position: static; max-height: none; padding: var(--space-2) var(--space-3); }
  .groups { display: none; grid-template-columns: repeat(auto-fit, minmax(min(100%, 215px), 1fr)); align-items: start; }
  .groups.expanded { display: grid; }
  .groups > .note { grid-column: 1 / -1; }
  .expand { display: inline-flex; margin-left: auto; }
}
</style>
