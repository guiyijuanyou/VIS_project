<script setup lang="ts">
import { computed } from 'vue'
import type { JobProfileResponse } from '@/api/types'
import { formatCount, formatNumber, formatPercent } from '@/utils/format'
import MetricCard from './MetricCard.vue'
import Tabs from './Tabs.vue'
import EmptyState from './EmptyState.vue'
import SalaryBox from './SalaryBox.vue'

const props = defineProps<{ profile: JobProfileResponse; threshold: number }>()
type Dimension = keyof JobProfileResponse['distributions']
const dimension = defineModel<Dimension>({ required: true })
const dimensions = [
  { key: 'company_type', label: '行业' },
  { key: 'city', label: '地区' },
  { key: 'education', label: '学历' },
  { key: 'experience', label: '经验' },
]

const distribution = computed(() => props.profile.distributions[dimension.value])
const valid = computed(() => props.profile.salary?.valid_count ?? 0)
const median = computed(() => valid.value ? props.profile.salary?.median : null)
</script>

<template>
  <div class="profile__stats">
    <MetricCard label="发布记录数" :value="formatCount(profile.total_records)" unit="条" />
    <MetricCard label="有效报价样本" :value="formatCount(valid)" unit="条" />
    <MetricCard label="报价中点中位数" :value="median == null ? '无有效报价' : formatNumber(median)" :unit="median == null ? undefined : 'K'" />
  </div>

  <div class="profile__controls">
    <Tabs :items="dimensions" :model-value="dimension" @update:model-value="dimension = $event as Dimension" />
    <span class="num">{{ distribution.items.length }} 类 · 分母 {{ formatCount(distribution.denominator) }} 条，含未知类别</span>
  </div>
  <ul v-if="distribution.items.length" :key="dimension" class="profile__bars scroll-area">
    <li v-for="item in distribution.items" :key="item.value ?? 0" class="profile__row num">
      <span class="mono">{{ item.value ?? '未知' }}</span>
      <div class="profile__bar">
        <div class="profile__fill" :style="{ width: `${item.share * 100}%` }"></div>
      </div>
      <span :title="String(item.share)">{{ item.share > 0 && item.share < 0.001 ? '<0.1%' : formatPercent(item.share) }}</span>
      <span>{{ formatCount(item.count) }} 条</span>
    </li>
  </ul>
  <EmptyState v-else title="没有类别分布数据" hint="当前维度未返回类别明细。" />
  <SalaryBox :salary="profile.salary" :threshold="threshold" />
</template>

<style scoped>
.profile__stats {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(132px, 1fr));
  gap: var(--space-2);
}

.profile__controls {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: var(--space-3) 0 var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.profile__bars {
  max-height: calc(8 * var(--control-height));
  list-style: none;
  margin: 0;
  padding: 0;
}

.profile__row {
  display: grid;
  grid-template-columns: min(28%, 128px) 1fr 4.5em 6.5em;
  gap: var(--space-2);
  align-items: center;
  min-height: var(--control-height);
  font-size: var(--text-sm);
  text-align: right;
}

.profile__row:hover {
  background: var(--color-bg);
}

.profile__row .mono {
  text-align: left;
  overflow-wrap: anywhere;
}

.profile__bar {
  height: 9px;
  background: var(--color-surface-alt);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.profile__fill {
  height: 100%;
  background: var(--color-brand);
}
</style>
