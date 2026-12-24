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
  ['salary', '报价中位数差（归一化）'],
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
    background: `color-mix(in srgb, var(--color-brand-strong) ${value * 100}%, var(--color-surface))`,
    color: value > 0.6 ? 'var(--color-surface)' : 'var(--color-text)',
  }
}
</script>

<template>
  <div class="matrix">
    <div>
      <h3>职位对差异度</h3>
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
      <p class="chart-note">颜色越深，差异越大。点击数值查看各维度的差异。</p>
    </div>

    <div class="matrix__detail">
      <h3 class="num">
        <span>{{ labels[pair[0]] }} ↔ {{ labels[pair[1]] }}</span>
        <span :title="String(score ?? '不可比')">总差异度 {{ score === null ? '不可比' : formatNumber(score, 4) }}</span>
      </h3>
      <template v-if="component">
        <div class="matrix__axis num">
          <span>维度</span>
          <svg width="100%" height="24" aria-hidden="true">
            <text v-for="x in [0, 50, 100]" :key="x" :x="x + '%'" y="17" text-anchor="middle">{{ x / 100 }}</text>
          </svg>
          <span>差异度</span>
          <span>权重</span>
        </div>
        <ul class="matrix__components num">
          <li v-for="[key, label] in dimensions" :key="key">
            <span>{{ label }}</span>
            <svg width="100%" height="100%" aria-hidden="true">
              <line v-for="x in [0, 25, 50, 75, 100]" :key="x" :x1="x + '%'" :x2="x + '%'" y1="0%" y2="100%" />
              <circle v-if="component[key] != null" :cx="component[key]! * 100 + '%'" cy="50%" r="4.5" />
            </svg>
            <span :title="String(component[key] ?? '不可用')">{{ formatNumber(component[key], 4) }}</span>
            <span class="text-secondary">{{ formatPercent(data.method.weights[key], 0) }}</span>
          </li>
        </ul>
      </template>
      <EmptyState v-else title="该职位对缺少分量" hint="暂时无法解释各维差异。" />
    </div>
  </div>
  <p class="chart-note method">
    行业、地区、学历和经验各用总变差距离衡量。报价分量为两职位中位数差的绝对值除以全局 P95 与 P05 之差，最高为 1。
    总差异度为五项分量的加权和<span v-if="dimensions.every(([key]) => data.method.weights[key] === 0.2)">，每项占 20%</span>。
    <br />
    算法版本 {{ data.analysis_version }} · {{ data.method.name }} v{{ data.method.version }}
    · 有效报价门槛 {{ data.method.min_salary_samples }} 条
    <template v-if="reference.lower != null && reference.upper != null">
      · 全局有效报价 P05 为 {{ reference.lower }} K，P95 为 {{ reference.upper }} K，跨度 {{ formatNumber(reference.upper - reference.lower) }} K
    </template>
  </p>
</template>

<style scoped>
.matrix {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr));
  gap: var(--space-7);
  margin-top: var(--space-5);
}

.matrix > div {
  min-width: 0;
}

table {
  width: 100%;
  border-spacing: 3px;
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
  color: var(--color-text-secondary);
  padding: 0;
  min-width: 52px;
}

.matrix__cell {
  width: 100%;
  min-height: calc(var(--row-height) + var(--space-1));
  font: inherit;
  border: 0;
  padding: var(--space-1);
  font-variant-numeric: tabular-nums;
}

.matrix__cell:hover, .matrix__cell[aria-pressed="true"] {
  outline: 2px solid var(--color-brand-strong);
  outline-offset: -2px;
}

.matrix h3 {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: var(--space-2);
  font-size: var(--text-base);
  margin: 0 0 var(--space-2);
}

.matrix__components {
  padding: 0;
  margin: 0;
  list-style: none;
  font-size: var(--text-sm);
}

.matrix__components li, .matrix__axis {
  display: grid;
  grid-template-columns: 5.4rem minmax(0, 1fr) 4rem 3rem;
  gap: var(--space-2);
  align-items: center;
  text-align: right;
}

.matrix__components li {
  fill: var(--color-brand);
}

.matrix__components svg { height: 32px; }
.matrix__axis {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  fill: currentColor;
}

.matrix__components li > :first-child, .matrix__axis > :first-child {
  text-align: left;
}

.matrix__detail svg {
  min-width: 0;
  align-self: stretch;
  overflow: visible;
}

.matrix__components line { stroke: var(--color-border); }

.method {
  border-top: var(--border-width) solid var(--color-border);
  padding-top: var(--space-3);
  overflow-wrap: anywhere;
}

@media (max-width: 420px) {
  .matrix__components li, .matrix__axis {
    grid-template-columns: 4.8rem 1fr 3.5rem 2.4rem;
    gap: var(--space-1);
  }
}
</style>
