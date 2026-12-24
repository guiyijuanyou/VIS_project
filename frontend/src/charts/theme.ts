import type { EChartsOption } from 'echarts'

// ECharts 画布与 styles/tokens.css 共享配色。金棕色只标识有效报价小样本。
export const BRAND = '#08665f'
export const WARNING_POINT = '#ac7026'
export const AXIS_COLOR = '#50605f'
export const GRID_COLOR = '#dfe5e3'
export const TEXT_COLOR = '#172322'

export function applyChartTheme(option: EChartsOption): EChartsOption {
  const tooltip = Array.isArray(option.tooltip) ? option.tooltip[0] : option.tooltip
  return {
    color: [BRAND, WARNING_POINT],
    textStyle: { color: TEXT_COLOR, fontFamily: '"Segoe UI", "Microsoft YaHei", sans-serif', fontSize: 12 },
    ...option,
    grid: { containLabel: true, ...option.grid },
    tooltip: {
      backgroundColor: '#fff',
      borderColor: GRID_COLOR,
      borderWidth: 1,
      padding: 12,
      textStyle: { color: TEXT_COLOR, fontSize: 13, lineHeight: 22 },
      ...tooltip,
    },
  }
}

export function axisStyle() {
  return {
    nameTextStyle: { color: AXIS_COLOR, fontSize: 12 },
    axisLine: { lineStyle: { color: GRID_COLOR } },
    axisTick: { show: false },
    axisLabel: { color: AXIS_COLOR, fontSize: 12, margin: 12 },
    splitLine: { lineStyle: { color: GRID_COLOR, type: 'dashed' as const } },
  }
}
