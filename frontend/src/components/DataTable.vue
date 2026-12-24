<script setup lang="ts">
import type { DataTableColumn } from './table-types'

/**
 * 数据表：统一表头、行高、数值右对齐与悬停高亮。
 * 单元格内容由 #cell 插槽渲染，列定义决定对齐方式与列宽。
 */
const props = withDefaults(
  defineProps<{ columns: DataTableColumn[]; rows: any[]; rowKey: (row: any) => string; dense?: boolean }>(),
  { dense: false },
)
</script>

<template>
  <div class="dt-wrap scroll-area">
    <table class="dt" :class="{ 'dt--dense': props.dense }">
      <colgroup>
        <col v-for="column in props.columns" :key="column.key" :style="{ width: column.width }" />
      </colgroup>
      <thead>
        <tr>
          <th
            v-for="column in props.columns"
            :key="column.key"
            :class="column.align === 'right' ? 'dt__cell--right' : undefined"
            scope="col"
          >
            {{ column.label }}
          </th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="row in props.rows" :key="props.rowKey(row)">
          <td
            v-for="column in props.columns"
            :key="column.key"
            :data-label="column.label"
            :class="column.align === 'right' ? 'dt__cell--right' : undefined"
          >
            <slot name="cell" :row="row" :column="column">{{ row[column.key] }}</slot>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.dt-wrap { max-width: 100%; overflow-x: auto; }
.dt {
  width: 100%;
  border-spacing: 0;
  font-size: var(--text-sm);
  font-variant-numeric: tabular-nums;
}
.dt th, .dt td {
  padding: 0 var(--space-3);
  height: var(--row-height);
  border-bottom: 1px solid var(--color-border);
  text-align: left;
  white-space: nowrap;
}
.dt th {
  position: sticky;
  top: 0;
  z-index: 1;
  border-bottom-color: var(--color-border-strong);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  font-weight: var(--weight-medium);
}
.dt :is(th, td):first-child { padding-left: 2px; }
.dt :is(th, td):last-child { padding-right: 2px; }
.dt tbody tr:is(:hover, :focus-within) td { background: var(--color-surface-alt); }
.dt--dense :is(th, td) { height: 32px; }
.dt .dt__cell--right { text-align: right; }
@media (max-width: 1200px) {
  .dt :is(th, td) { padding: 0 var(--space-2); }
}
</style>
