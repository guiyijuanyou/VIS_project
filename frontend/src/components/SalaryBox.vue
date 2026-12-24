<script setup lang="ts">
import { computed } from 'vue'
import type { JobProfileResponse } from '@/api/types'
import { formatCount, formatNumber } from '@/utils/format'
import EmptyState from './EmptyState.vue'
import Tag from './Tag.vue'

const props = defineProps<{ salary: JobProfileResponse['salary']; threshold: number }>()
const labels = ['最小值', 'Q1', '中位数', 'Q3', '最大值']

// 五个数同值时所有标记重合于中心，不扩展成虚假的区间。
const box = computed(() => {
  const s = props.salary
  if (!s?.valid_count || s.min == null || s.max == null || s.q1 == null || s.q3 == null || s.median == null) return null
  const { min, q1, median, q3, max } = s
  const position = (v: number) => max === min ? 50 : (v - min) / (max - min) * 100
  return {
    values: [min, q1, median, q3, max],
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
      <svg class="salary__box" width="100%" height="40" aria-hidden="true">
        <line :x1="`${box.start}%`" :x2="`${box.end}%`" y1="20" y2="20" />
        <line v-for="(end, index) in [box.start, box.end]" :key="index" :x1="`${end}%`" :x2="`${end}%`" y1="12" y2="28" />
        <rect :x="`${box.left}%`" :width="`${box.right - box.left}%`" y="7" height="26" />
        <line :x1="`${box.center}%`" :x2="`${box.center}%`" y1="6" y2="34" stroke-width="3" />
      </svg>
      <dl class="salary__values num">
        <div v-for="(value, i) in box.values" :key="labels[i]">
          <dt>{{ labels[i] }}</dt>
          <dd :title="String(value)">{{ formatNumber(value) }}</dd>
        </div>
      </dl>
      <p class="chart-note">箱体从 Q1 到 Q3，粗线表示中位数，两端为最小值和最大值。</p>
    </template>
    <EmptyState v-else-if="!salary?.valid_count" title="无有效报价" hint="当前职位有发布记录，但没有可用于统计的 K 报价区间。" />
    <EmptyState v-else title="报价统计不完整" hint="缺少五数概括所需的数值。" />
  </div>
</template>

<style scoped>
.salary {
  margin-top: var(--space-4);
  padding-top: var(--space-3);
  border-top: var(--border-width) solid var(--color-border);
}

.salary__head {
  display: flex;
  gap: var(--space-2);
  flex-wrap: wrap;
  align-items: center;
  margin-bottom: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.salary__head h3 {
  font-size: var(--text-base);
  color: var(--color-text);
}

.salary__box {
  display: block;
  overflow: visible;
  stroke: var(--color-brand);
  fill: var(--color-brand-soft);
}

.salary__values {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  margin: var(--space-1) 0 0;
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  text-align: center;
}

.salary__values > div + div {
  border-left: var(--border-width) solid var(--color-border);
}

.salary__values dd {
  margin: 0;
  color: var(--color-text);
  font-weight: var(--weight-semibold);
  overflow-wrap: anywhere;
}
</style>
