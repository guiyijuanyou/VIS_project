<script setup lang="ts">
import { computed, ref } from 'vue'
import type { EChartsOption } from 'echarts'
import type { RegionStats } from '@/api/types'
import { axisStyle, AXIS_COLOR, BRAND, TEXT_COLOR, WARNING_POINT } from '@/charts/theme'
import { useECharts } from '@/composables/useECharts'
import { useFilterStore } from '@/stores/filter'
import { formatCount, formatNumber } from '@/utils/format'
import EmptyState from './EmptyState.vue'

const props = defineProps<{ items: RegionStats[]; selected: string[]; median?: number | null }>()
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
  // 只在未选中时标注发布量居前、报价较高的地区，避免把小样本纳入排名。
  const eligible = points.value.filter(({ row }) => !row.small_sample)
  const highlighted = points.value.some(({ row }) => props.selected.includes(row.city))
  const labels = new Set(highlighted ? props.selected : eligible.slice(0, 2).map(({ row }) => row.city))
  if (!highlighted && eligible.length) {
    const highest = eligible.reduce((best, point) => point.median > best.median ? point : best)
    labels.add(highest.row.city)
  }
  const baseline = props.median
  return {
    animation: false,
    grid: { left: 2, top: 32, right: 25, bottom: 34 },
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
      ...axisStyle(), type: 'value', name: '发布记录（条）', nameLocation: 'middle', nameGap: 38,
      minInterval: 1, splitNumber: 6, boundaryGap: [0, '5%'],
      splitLine: { show: false },
      axisLabel: { ...axisStyle().axisLabel, formatter: (n: number) => formatCount(n), hideOverlap: true },
    },
    yAxis: {
      ...axisStyle(), type: 'value', name: `报价中位数（${store.salaryUnit}）`, nameGap: 14,
      nameTextStyle: { ...axisStyle().nameTextStyle, align: 'left' },
      scale: true, boundaryGap: ['9%', '12%'],
      splitLine: { lineStyle: { ...axisStyle().splitLine.lineStyle, type: 'solid' } },
    },
    series: [{
      type: 'scatter',
      labelLayout: { hideOverlap: true },
      // 使用概览返回的全部有效样本中位数，不对各地区的中位数取平均。
      markLine: baseline == null || points.value.length < 2 ? undefined : {
        silent: true,
        symbol: 'none',
        lineStyle: { color: AXIS_COLOR, type: [5, 5], width: 1 },
        label: { show: false },
        data: [{ yAxis: baseline }],
      },
      data: points.value.map(({ row, median }) => {
        const selected = props.selected.includes(row.city)
        return {
          name: row.city,
          value: [row.total_records, median],
          symbolSize: 7 + 17 * Math.sqrt(row.salary_valid_count / maxCount),
          itemStyle: {
            color: row.small_sample ? WARNING_POINT : BRAND,
            opacity: selected ? 1 : highlighted ? 0.42 : 0.76,
            borderWidth: selected ? 2 : 1,
            borderColor: selected ? TEXT_COLOR : '#fff',
          },
          label: {
            show: labels.has(row.city),
            position: 'top' as const,
            formatter: '{b}',
            fontSize: 13,
            fontWeight: 600,
            color: TEXT_COLOR,
            textBorderWidth: 3,
            textBorderColor: '#fff',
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
  <div v-if="points.length" class="plot">
    <span v-if="median != null && points.length > 1" class="plot__reference num">
      当前中位数 {{ formatNumber(median) }} {{ store.salaryUnit }}
    </span>
    <div
      ref="container"
      class="scatter-canvas"
      role="img"
      :aria-label="`${points.length} 个地区的发布量与报价中位数。可在下方按地区代码选择比较对象。`"
      @click="selectNearest"
    />
  </div>
  <EmptyState v-else title="这些地区均无有效报价" hint="仍可按地区比较发布记录和企业数。" />
  <div v-if="unavailable.length" class="unavailable">
    <span>无有效报价（{{ unavailable.length }} 个地区）</span>
    <div class="unavailable__list scroll-area">
      <button
        v-for="row in unavailable"
        :key="row.city"
        type="button"
        class="num"
        :aria-pressed="selected.includes(row.city)"
        @click="emit('toggle', row.city)"
      >
        {{ row.city }}（{{ formatCount(row.total_records) }} 条）
      </button>
    </div>
  </div>
</template>

<style scoped>
.plot {
  position: relative;
}

.plot__reference {
  position: absolute;
  right: 25px;
  top: 1px;
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
}

.plot__reference::before {
  display: inline-block;
  content: '';
  width: var(--space-6);
  margin-right: var(--space-1);
  border-top: 1px dashed currentColor;
  vertical-align: middle;
}

.scatter-canvas {
  width: 100%;
  height: clamp(285px, 38vh, 410px);
}

.unavailable,
.unavailable__list {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
}

.unavailable {
  margin-top: var(--space-2);
}

.unavailable__list {
  gap: var(--space-1) var(--space-2);
  max-height: 96px;
}

.unavailable button {
  border: 0;
  background: none;
  color: var(--color-brand);
  font-size: var(--text-sm);
  padding: var(--space-1) 0;
}

.unavailable button:is(:hover, [aria-pressed="true"]) {
  text-decoration: underline;
  text-underline-offset: 4px;
}
</style>
