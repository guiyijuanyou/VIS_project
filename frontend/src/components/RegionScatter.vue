<script setup lang="ts">
import { computed, ref } from 'vue'
import type { EChartsOption } from 'echarts'
import type { RegionStats } from '@/api/types'
import { axisStyle, BRAND, TEXT_COLOR, WARNING_POINT } from '@/charts/theme'
import { useECharts } from '@/composables/useECharts'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber } from '@/utils/format'
import EmptyState from './EmptyState.vue'

const props = defineProps<{ items: RegionStats[]; selected: string[] }>()
const emit = defineEmits<{ toggle: [city: string] }>()
const store = useFilterStore()
const container = ref<HTMLElement | null>(null)
const points = computed(() => props.items.flatMap(row =>
  row.salary?.median == null ? [] : [{ row, median: row.salary.median }],
))
const unavailable = computed(() => props.items.filter(row => row.salary?.median == null))

function option(): EChartsOption | null {
  if (!points.value.length) return null
  const maxCount = Math.max(1, ...points.value.map(({ row }) => row.salary_valid_count))
  const highlighted = points.value.some(({ row }) => props.selected.includes(row.city))
  return {
    animation: false,
    grid: { left: 0, top: 34, right: 24, bottom: 30 },
    tooltip: {
      trigger: 'item',
      renderMode: 'richText',
      confine: true,
      formatter: (params) => {
        const { row, median } = points.value[(Array.isArray(params) ? params[0] : params).dataIndex]
        return [
          `${row.city}${row.small_sample ? ' · 小样本' : ''}`,
          `发布记录  ${formatCount(row.total_records)}`,
          `企业数  ${formatCount(row.company_count)}`,
          `有效报价  ${formatCount(row.salary_valid_count)}`,
          `报价中位数  ${formatNumber(median)} ${store.salaryUnit}`,
        ].join('\n')
      },
    },
    xAxis: {
      ...axisStyle(), type: 'value', name: '发布记录（条）', nameLocation: 'middle', nameGap: 28,
      minInterval: 1, splitNumber: 5,
      axisLabel: { ...axisStyle().axisLabel, formatter: (n: number) => formatCount(n), hideOverlap: true },
    },
    yAxis: {
      ...axisStyle(), type: 'value', name: `报价中位数（${store.salaryUnit}）`, nameGap: 14,
      nameTextStyle: { ...axisStyle().nameTextStyle, align: 'left' },
      scale: true, boundaryGap: ['8%', '8%'],
    },
    series: [{
      type: 'scatter',
      labelLayout: { hideOverlap: true },
      data: points.value.map(({ row, median }, index) => {
        const selected = props.selected.includes(row.city)
        return {
          name: row.city,
          value: [row.total_records, median],
          symbolSize: 8 + 18 * Math.sqrt(row.salary_valid_count / maxCount),
          itemStyle: {
            color: row.small_sample ? WARNING_POINT : BRAND,
            opacity: selected ? 1 : highlighted ? 0.35 : 0.82,
            borderWidth: selected ? 3 : 1,
            borderColor: selected ? TEXT_COLOR : '#fff',
          },
          label: {
            show: selected || (!highlighted && index < 2),
            position: 'top' as const,
            formatter: '{b}',
            fontSize: 12,
            color: TEXT_COLOR,
          },
        }
      }),
    }],
  }
}

const { chart } = useECharts(container, option)

// 允许在小点附近点击。重叠点也可通过比较区下拉框精确选择。
function selectNearest(event: MouseEvent) {
  const instance = chart.value
  if (!instance || !container.value) return
  const bounds = container.value.getBoundingClientRect()
  let closest = ''
  let radius = 18
  for (const { row, median } of points.value) {
    const position = instance.convertToPixel({ gridIndex: 0 }, [row.total_records, median])
    if (!Array.isArray(position)) continue
    const distance = Math.hypot(event.clientX - bounds.left - position[0], event.clientY - bounds.top - position[1])
    if (distance <= radius) {
      radius = distance
      closest = row.city
    }
  }
  if (closest) emit('toggle', closest)
}
</script>

<template>
  <template v-if="points.length">
    <div class="legend">
      <span>有效报价 ≥ {{ store.sampleThreshold }} 条</span>
      <span>小样本（少于 {{ store.sampleThreshold }} 条）</span>
      <span>圆点越大，有效报价越多</span>
    </div>
    <div
      ref="container"
      class="scatter-canvas"
      role="img"
      :aria-label="`${points.length} 个地区的发布量与报价中位数。可在下方按地区代码选择比较对象。`"
      @click="selectNearest"
    />
  </template>
  <EmptyState v-else title="这些地区均无有效报价" hint="仍可按地区比较发布记录和企业数。" />
  <div v-if="unavailable.length" class="unavailable">
    <span>无有效报价 · {{ unavailable.length }} 个地区未绘入散点图</span>
    <div class="unavailable__list scroll-area">
      <button
        v-for="row in unavailable"
        :key="row.city"
        type="button"
        class="btn num"
        :class="{ 'btn--primary': selected.includes(row.city) }"
        :aria-pressed="selected.includes(row.city)"
        @click="emit('toggle', row.city)"
      >
        {{ row.city }} · {{ formatCount(row.total_records) }} 条
      </button>
    </div>
  </div>
</template>

<style scoped>
.scatter-canvas {
  width: 100%;
  height: clamp(250px, 34vh, 380px);
}

.legend,
.unavailable,
.unavailable__list {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.legend span:not(:last-child)::before {
  content: '';
  display: inline-block;
  width: 9px;
  height: 9px;
  margin-right: var(--space-1);
  border-radius: 50%;
  background: var(--color-brand);
}

.legend span:nth-child(2)::before {
  background: var(--color-warning);
}

.unavailable {
  margin-top: var(--space-2);
  padding-top: var(--space-2);
  border-top: var(--border-width) solid var(--color-border);
}

.unavailable__list {
  gap: var(--space-1);
  max-height: 96px;
}
</style>
