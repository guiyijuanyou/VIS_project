<script setup lang="ts">
import { computed, ref } from 'vue'
import type { JobProfileResponse } from '@/api/types'
import { formatCount, formatNumber } from '@/utils/format'
import EmptyState from './EmptyState.vue'
import Tag from './Tag.vue'

const props = defineProps<{ salary: JobProfileResponse['salary']; threshold: number }>()
const full = ref(false)
const labels = ['最小值', 'Q1', '中位数', 'Q3', '最大值']

// 五个数同值时所有标记重合于中心，不扩展成虚假的区间。
const box = computed(() => {
  const s = props.salary
  if (!s?.valid_count || s.min == null || s.max == null || s.q1 == null || s.q3 == null || s.median == null) return null
  const { min, q1, median, q3, max } = s
  const focus = !full.value && q3>q1
  const low = focus ? Math.max(min,q1-(q3-q1)*0.5) : min
  const high = focus ? Math.min(max,q3+(q3-q1)*0.5) : max
  const position = (v: number) => high === low ? 50 : (v-low)/(high-low)*100
  return {
    focus,
    values: [min, q1, median, q3, max],
    ticks: (min === max ? [50] : [0, 50, 100]).map(x => ({ x, value: low + x / 100 * (high - low) })),
    start: position(min), end: position(max),
    left: position(q1), right: position(q3), center: position(median),
  }
})
</script>

<template>
  <div class="salary">
    <div class="salary__head num">
      <h3>报价中点五数概括（K）</h3>
      <span>有效样本 {{ formatCount(salary?.valid_count ?? 0) }} 条</span>
      <Tag v-if="salary?.valid_count && salary.valid_count < threshold" tone="warning">
        小样本 · 少于 {{ threshold }} 条，仅供参考
      </Tag>
    </div>
    <template v-if="box">
      <button v-if="box.values[3]>box.values[1]" class="btn" @click="full=!full">{{full?'聚焦四分位':'显示完整范围'}}</button>
      <svg class="salary__box" width="100%" height="110" aria-hidden="true">
        <g v-for="tick in box.ticks" :key="tick.x" class="salary__tick">
          <line :x1="tick.x + '%'" :x2="tick.x + '%'" y1="8" y2="76" />
          <text :x="tick.x + '%'" y="96" :text-anchor="tick.x === 0 ? 'start' : tick.x === 100 ? 'end' : 'middle'">
            {{ formatNumber(tick.value) }}
          </text>
        </g>
        <line v-if="!box.focus" :x1="box.start + '%'" :x2="box.end + '%'" y1="42" y2="42" />
        <line v-for="(end, index) in (box.focus ? [] : [box.start, box.end])" :key="index" :x1="end + '%'" :x2="end + '%'" y1="30" y2="54" />
        <rect :x="box.left + '%'" :width="box.right - box.left + '%'" y="21" height="42" />
        <line :x1="box.center + '%'" :x2="box.center + '%'" y1="20" y2="64" stroke-width="3" class="salary__median" />
      </svg>
      <dl class="salary__values num">
        <div v-for="(value, i) in box.values" :key="labels[i]">
          <dt>{{ labels[i] }}</dt>
          <dd :title="String(value)">{{ formatNumber(value) }}</dd>
        </div>
      </dl>
      <p class="chart-note">中间 50% 的报价在 {{box.values[1]}}～{{box.values[3]}} K，粗线为中位数。{{box.focus?"图中聚焦四分位，极值见上表。":"两端为最小值与最大值。"}}</p>
    </template>
    <EmptyState v-else-if="!salary?.valid_count" title="无有效报价" hint="当前职位有发布记录，但没有可用于统计的 K 报价区间。" />
    <EmptyState v-else title="报价统计不完整" hint="缺少五数概括所需的数值。" />
  </div>
</template>

<style scoped>
.salary {
  min-width: 0;
}

.salary__head {
  display: flex;
  gap: var(--space-1) var(--space-2);
  justify-content: space-between;
  flex-wrap: wrap;
  align-items: center;
  min-height: var(--control-height);
  margin-bottom: var(--space-3);
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
}

.salary__head h3 {
  font-size: var(--text-base);
  color: var(--color-text);
}

.salary__box {
  display: block;
  overflow: visible;
  stroke: var(--color-text);
  fill: var(--color-surface-alt);
  font-variant-numeric: tabular-nums;
}

.salary__median { stroke: var(--color-brand); }
.salary__tick { stroke: var(--color-border); }
.salary__tick text {
  font-size: var(--text-xs);
  fill: var(--color-text-secondary);
  stroke: none;
}

.salary__values {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  margin: var(--space-3) 0;
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  text-align: center;
}

.salary__values > div + div {
  border-left: var(--border-width) solid var(--color-border);
}

.salary__values dd {
  margin: var(--space-1) 0 0;
  color: var(--color-text);
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  overflow-wrap: anywhere;
}
</style>
