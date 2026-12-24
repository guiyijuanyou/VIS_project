import * as echarts from 'echarts/core'
import { GridComponent, MarkLineComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { LabelLayout } from 'echarts/features'
import type { EChartsOption } from 'echarts'
import { watch, shallowRef, type Ref } from 'vue'
import { applyChartTheme } from '@/charts/theme'

echarts.use([GridComponent, MarkLineComponent, TooltipComponent, LabelLayout, CanvasRenderer])

/** 图表容器生命周期统一封装：初始化、尺寸监听、销毁，避免每个组件重复处理 */
export function useECharts(
  container: Ref<HTMLElement | null>,
  option: () => EChartsOption | null,
  onInit?: (chart: echarts.ECharts) => void,
) {
  const chart = shallowRef<echarts.ECharts | null>(null)
  let observer: ResizeObserver | null = null

  function render() {
    const next = option()
    if (!next || !chart.value) return
    chart.value.setOption(applyChartTheme(next), true)
  }

  watch(container, (element, _, onCleanup) => {
    if (!element) return
    chart.value = echarts.init(element, undefined, { renderer: 'canvas' })
    if (onInit) onInit(chart.value)
    render()
    observer = new ResizeObserver(() => chart.value?.resize())
    observer.observe(element)
    onCleanup(() => {
      observer?.disconnect()
      observer = null
      chart.value?.dispose()
      chart.value = null
    })
  }, { flush: 'post' })

  watch(option, render)

  return { chart, render }
}
