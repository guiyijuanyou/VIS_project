<script setup lang="ts">
import { computed, ref } from 'vue'
import type { CodeOption, JobDistanceResponse } from '@/api/types'
import { formatNumber, formatPercent, shortLabel } from '@/utils/format'
import EmptyState from './EmptyState.vue'

const props = defineProps<{ data: JobDistanceResponse; candidates: CodeOption[] }>()
const dimensions = [
  ['industry', '行业结构'],
  ['region', '地区结构'],
  ['education', '学历结构'],
  ['experience', '经验结构'],
  ['salary', '报价中位数'],
] as const

const labels = computed(() => props.data.job_titles.map(code =>
  shortLabel(props.candidates.find(item => item.value === code)?.label ?? code, 11)))

const pair = ref([0, 1])
const score = computed(() => props.data.matrix[pair.value[0]][pair.value[1]])
// API 只提供无序对，两侧的单元格对应同一组分量。
const component = computed(() => {
  const [a, b] = pair.value.map(index => props.data.job_titles[index])
  return props.data.components.find(c => (c.left === a && c.right === b) || (c.left === b && c.right === a))
})
const reference = computed(() => props.data.method.salary_reference)

function cellStyle(value: number | null) {
  if (value === null) return { background: 'var(--color-surface-alt)' }
  return {
    background: `color-mix(in srgb, var(--color-brand) ${value * 100}%, var(--color-surface))`,
    color: value > 0.63 ? 'var(--color-surface)' : 'var(--color-text)',
  }
}
</script>

<template>
  <div class="matrix">
    <div>
      <div class="scroll-area">
        <table aria-label="职位差异度矩阵">
          <thead>
            <tr>
              <th scope="col">职位</th>
              <th v-for="(job, i) in data.job_titles" :key="job" :title="job" class="mono" scope="col">{{ labels[i] }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, i) in data.matrix" :key="data.job_titles[i]">
              <th class="mono" scope="row" :title="data.job_titles[i]">{{ labels[i] }}</th>
              <td v-for="(value, j) in row" :key="data.job_titles[j]" class="num">
                <span v-if="i === j" title="自身距离">{{ formatNumber(value, 4) }}</span>
                <button v-else type="button" class="matrix__cell"
                  :aria-label="`${data.job_titles[i]} 与 ${data.job_titles[j]} 的距离 ${value ?? '不可比'}`"
                  :aria-pressed="pair[0] === i && pair[1] === j"
                  :style="cellStyle(value)" :title="String(value ?? '不可比')"
                  @click="pair = [i, j]"
                >
                  {{ value === null ? '不可比' : formatNumber(value, 4) }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="chart-note">颜色越深，差异越大。点击非对角单元格可切换职位对。</p>
    </div>

    <div class="matrix__detail">
      <h3 class="num">
        <span>{{ labels[pair[0]] }} ↔ {{ labels[pair[1]] }}</span>
        <span :title="String(score ?? '不可比')">总差异度 {{ score === null ? '不可比' : formatNumber(score, 4) }}</span>
      </h3>
      <ul v-if="component" class="matrix__components num">
        <li v-for="[key, label] in dimensions" :key="key">
          <span>{{ label }}</span>
          <div class="matrix__bar">
            <div v-if="component[key] != null" class="matrix__fill" :style="{ width: `${component[key]! * 100}%` }"></div>
          </div>
          <span :title="String(component[key] ?? '不可用')">{{ formatNumber(component[key], 4) }}</span>
          <span class="text-secondary">权重 {{ formatPercent(data.method.weights[key], 0) }}</span>
        </li>
      </ul>
      <EmptyState v-else title="该职位对缺少分量" hint="暂时无法解释各维差异。" />
    </div>
  </div>
  <p class="chart-note method">
    算法版本 {{ data.analysis_version }} · {{ data.method.name }} v{{ data.method.version }}
    · 有效报价门槛 {{ data.method.min_salary_samples }} 条
    <template v-if="reference.lower != null && reference.upper != null">
      · 全局报价参考范围 {{ reference.lower }}～{{ reference.upper }} K
    </template>
  </p>
</template>

<style scoped>
.matrix {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr));
  gap: var(--space-5);
  margin-top: var(--space-3);
}

.matrix > div {
  min-width: 0;
}

table {
  width: 100%;
  border-spacing: 2px;
  font-size: var(--text-sm);
  text-align: center;
}

th {
  padding: var(--space-1);
  font-weight: var(--weight-medium);
  color: var(--color-text-secondary);
}

td {
  background: var(--color-surface-alt);
  padding: 0;
  min-width: 52px;
}

.matrix__cell {
  width: 100%;
  min-height: var(--row-height);
  font: inherit;
  border: 0;
  padding: var(--space-1);
  font-variant-numeric: tabular-nums;
}

.matrix__cell:hover, .matrix__cell[aria-pressed="true"] {
  outline: 2px solid var(--color-brand-strong);
  outline-offset: -2px;
}

.matrix__detail h3 {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: var(--space-2);
  font-size: var(--text-base);
  margin: var(--space-1) 0 var(--space-3);
}

.matrix__components {
  padding: 0;
  margin: 0;
  list-style: none;
  font-size: var(--text-sm);
}

.matrix__components li {
  display: grid;
  grid-template-columns: 5em 1fr 4em 5.5em;
  gap: var(--space-2);
  align-items: center;
  min-height: var(--control-height);
}

.matrix__components li span:nth-last-child(-n+2) {
  text-align: right;
}

.matrix__bar {
  height: 8px;
  background: var(--color-surface-alt);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.matrix__fill {
  height: 100%;
  background: var(--color-brand);
}

.method {
  border-top: var(--border-width) solid var(--color-border);
  padding-top: var(--space-3);
  overflow-wrap: anywhere;
}
</style>
