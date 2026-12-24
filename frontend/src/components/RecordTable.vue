<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { api } from '@/api/endpoints'
import type { RecordItem } from '@/api/types'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import { salaryStatusLabel, shortLabel } from '@/utils/format'
import StateBlock from './StateBlock.vue'
import EmptyState from './EmptyState.vue'
import DataTable from './DataTable.vue'
import type { DataTableColumn } from './table-types'
import Pagination from './Pagination.vue'
import Tag from './Tag.vue'

import { useJobCodes } from '@/utils/baseline'
const { label: jobLabel, summary } = useJobCodes()
const technical = ref(false)
const store = useFilterStore()
const page = ref(1)
const pageSize = 20
const query = useAsyncQuery(signal => api.records(store.filters, page.value, pageSize, signal))
const response = query.data
const details = ref<HTMLDialogElement>()
const selected = ref<RecordItem>()
const maxPage = computed(() => Math.max(1, Math.ceil((response.value?.total ?? 0) / pageSize)))

function go(next: number) {
  selected.value = undefined
  details.value?.close()
  page.value = next
  void query.run()
}
watch(() => store.queryKey, () => go(1), { immediate: true })

const columns: DataTableColumn[] = [
  { key: 'source_row', label: '来源行号', align: 'right' },
  { key: 'job_title', label: '职位' },
  { key: 'city', label: '地区' },
  { key: 'salary_raw', label: '报价原串' },
  { key: 'salary_mid', label: '中点', align: 'right' },
  { key: 'salary_status', label: '解析状态' },
  { key: 'company_type', label: '行业' },
  { key: 'education', label: '学历' },
  { key: 'experience', label: '经验' },
  { key: 'is_extra_duplicate', label: '额外重复' },
]
const labels = {
  record_id: '记录 ID', source_row: '来源行号', city: '地区', job_title: '职位',
  company: '企业', company_type: '行业', education: '学历', experience: '经验',
  salary_raw: '报价原串', salary_status: '解析状态', salary_unit: '单位',
  salary_lower: '下界', salary_upper: '上界', salary_mid: '中点', pay_months: '计薪月数',
  is_extra_duplicate: '额外重复',
} satisfies Record<keyof RecordItem, string>
function download() {
  if (!response.value) return
  const keys = Object.keys(labels) as (keyof RecordItem)[]
  const csvCell = (v: unknown) => {
    const s = String(v ?? '')
    const safe = /^[\s]*[=+\-@]/.test(s) ? "'" + s : s
    return '"' + safe.replaceAll('"','""') + '"'
  }
  const lines = [keys.join(','), ...response.value.items.map(row => keys.map(k => csvCell(row[k])).join(','))]
  const url = URL.createObjectURL(new Blob(['\ufeff'+lines.join('\r\n')], {type:'text/csv;charset=utf-8'}))
  const a = document.createElement('a')
  a.href = url
  a.download = 'records-'+store.dataVersion+'-'+page.value+'.csv'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url),1000)
}
function inspect(row: RecordItem) {
  selected.value = row
  details.value?.showModal()
}
</script>

<template>
  <StateBlock :status="query.status.value" :error="query.error.value" @retry="query.run">
    <template v-if="response">
      <div class="actions">
        <button class="btn" @click="technical=!technical">{{technical?'精简列':'显示技术字段'}}</button>
        <button class="btn" @click="download">导出本页 CSV</button>
      </div>
      <Pagination :page="response.page" :page-size="response.page_size" :total="response.total" :max-page="maxPage" @change="go" />
      <DataTable v-if="response.items.length" class="records" :columns="technical ? columns : columns.filter(c=>c.key!=='is_extra_duplicate')" :rows="response.items" :row-key="row => row.record_id">
        <template #cell="{ row, column }">
          <button v-if="column.key === 'source_row'" class="row-link num" type="button"
            :aria-label="'查看来源行 ' + row.source_row" @click="inspect(row)">{{ row.source_row }}</button>
          <span v-else-if="column.key === 'job_title'" class="mono" :title="row.job_title">{{ row.job_title ? shortLabel(jobLabel(row.job_title), 12) : '—' }}</span>
          <template v-else-if="column.key === 'salary_mid'">
            {{ row.salary_mid == null ? '—' : row.salary_mid + ' ' + row.salary_unit }}
          </template>
          <Tag v-else-if="column.key === 'salary_status'" :tone="row.salary_status === 'valid_range' ? 'positive' : 'warning'" :title="row.salary_status">
            {{ salaryStatusLabel(row.salary_status) }}
          </Tag>
          <template v-else-if="column.key === 'is_extra_duplicate'">{{ row.is_extra_duplicate ? '是' : '否' }}</template>
          <template v-else>{{ row[column.key] ?? '—' }}</template>
        </template>
      </DataTable>
      <EmptyState v-else-if="response.total" title="本页没有明细" hint="可跳转到其他页，符合条件的记录总数不变。" />
      <EmptyState v-else title="没有匹配的来源记录" hint="请放宽条件或清除筛选。" />
    </template>
  </StateBlock>

  <dialog ref="details" aria-labelledby="record-heading" @close="selected = undefined">
    <header>
      <h2 id="record-heading">来源行 {{ selected?.source_row }} <small>{{ store.dataVersion }}</small></h2>
      <button class="btn" type="button" autofocus @click="details?.close()">关闭</button>
    </header>
    <p class="chart-note">{{ summary }} · 空值以 — 表示</p>
    <dl v-if="selected">
      <div v-for="(label, key) in labels" :key="key" :class="{ wide: ['record_id', 'job_title', 'salary_status', 'salary_raw'].includes(key) }">
        <dt>{{ label }}</dt>
        <dd class="mono">
          <template v-if="key === 'is_extra_duplicate'">{{ selected[key] ? '是' : '否' }}</template>
          <template v-else-if="key === 'salary_status'">{{ salaryStatusLabel(selected[key]) }} · {{ selected[key] }}</template>
          <template v-else>{{ selected[key] ?? '—' }}</template>
        </dd>
      </div>
    </dl>
  </dialog>
</template>

<style scoped>
.actions{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:10px}
.records :deep(tbody tr:nth-child(even) td){background:#f6f9fb}
.records { margin-top: var(--space-3); max-height: calc(13 * var(--row-height) + 1px); }
.records :deep(.dt tr > :first-child) {
  position: sticky;
  left: 0;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
}
.records :deep(.dt th:first-child) { z-index: 2; }
.row-link {
  border: none;
  color: var(--color-brand);
  background: transparent;
  font-weight: var(--weight-semibold);
  min-width: 42px;
  padding: 8px 0;
  text-align: right;
  text-decoration: underline;
  text-decoration-color: var(--color-border-strong);
  text-underline-offset: 4px;
}
.row-link:hover { text-decoration-color: currentColor; }
dialog {
  padding: 0 var(--space-6) var(--space-4);
  width: min(94vw, 660px);
  max-height: 88dvh;
  border: 0;
  border-radius: var(--radius-lg);
  background: var(--color-surface);
  color: var(--color-text);
  overflow-wrap: anywhere;
}
dialog::backdrop { background: rgba(23, 35, 34, .32); }
header {
  position: sticky;
  top: 0;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-block: var(--space-5) var(--space-2);
  gap: var(--space-2);
  background: var(--color-surface);
}
h2 { font-size: 21px; font-variant-numeric: tabular-nums; }
small { margin-left: var(--space-2); color: var(--color-text-muted); font-size: var(--text-sm); font-weight: normal; }
.chart-note { margin-top: 0; }
dl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: var(--space-6);
  margin: var(--space-5) 0 0;
}
dl > div {
  display: grid;
  grid-template-columns: 6em 1fr;
  align-items: baseline;
  padding: 10px 0;
  border-top: 1px solid var(--color-border);
}
.wide { grid-column: 1 / -1; }
dt { font-size: var(--text-sm); color: var(--color-text-secondary); }
dd { margin: 0; white-space: pre-wrap; }
@media (max-width: 600px) {
  dialog { padding-inline: var(--space-4); }
  dl { grid-template-columns: 1fr; }
  dl > div { padding: var(--space-2) 0; }
}
</style>
