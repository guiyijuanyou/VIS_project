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
// 以 10 个百分点为刻度上界的步长，散点与坐标轴共用同一个比例尺。
const axisMax = computed(() => {
  const maximum = Math.max(0.1, ...distribution.value.items.map(item => item.share))
  return Math.ceil(maximum * 10) / 10
})
</script>

<template>
  <div class="profile__stats">
    <MetricCard label="发布记录数" :value="formatCount(profile.total_records)" unit="条" />
    <MetricCard label="有效报价样本" :value="formatCount(valid)" unit="条" />
    <MetricCard label="报价中点中位数" :value="median == null ? '无有效报价' : formatNumber(median)" :unit="median == null ? undefined : 'K'" />
  </div>

  <div class="profile__figures">
    <div class="distribution">
      <div class="distribution__head">
        <Tabs :items="dimensions" :model-value="dimension" @update:model-value="dimension = $event as Dimension" />
        <span class="num">{{ distribution.items.length }} 类 · 分母 {{ formatCount(distribution.denominator) }} 条，含未知类别</span>
      </div>
      <div v-if="distribution.items.length" :key="dimension" class="profile__plot scroll-area num">
        <div class="profile__axis">
          <span>代码</span>
          <svg width="100%" height="24" aria-hidden="true">
            <text x="0%" y="17" text-anchor="middle">0</text>
            <text x="50%" y="17" text-anchor="middle">{{ formatPercent(axisMax / 2, 0) }}</text>
            <text x="100%" y="17" text-anchor="middle">{{ formatPercent(axisMax, 0) }}</text>
          </svg>
          <span>占比</span>
          <span>记录数</span>
        </div>
        <ul>
          <li v-for="item in distribution.items" :key="item.value ?? 0" class="profile__row">
            <span class="mono">{{ item.value ?? '未知' }}</span>
            <svg width="100%" height="100%" aria-hidden="true">
              <line v-for="x in [0, 25, 50, 75, 100]" :key="x" :x1="x + '%'" :x2="x + '%'" y1="0%" y2="100%" />
              <circle :cx="item.share / axisMax * 100 + '%'" cy="50%" r="4.5" />
            </svg>
            <span :title="String(item.share)">{{ item.share > 0 && item.share < 0.001 ? '<0.1%' : formatPercent(item.share) }}</span>
            <span>{{ formatCount(item.count) }} 条</span>
          </li>
        </ul>
      </div>
      <EmptyState v-else title="没有类别分布数据" hint="当前维度未返回类别明细。" />
    </div>
    <SalaryBox :salary="profile.salary" :threshold="threshold" />
  </div>
</template>

<style scoped>
.profile__stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-2);
  margin-bottom: var(--space-5);
}

.profile__figures {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
  gap: var(--space-7);
}

.distribution__head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-bottom: var(--space-2);
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
}

.profile__plot {
  --dot-height: 28px;
  max-height: calc(8 * var(--dot-height) + 24px);
  container-type: inline-size;
}

.profile__plot ul {
  list-style: none;
  margin: 0;
  padding: 0;
}

.profile__row, .profile__axis {
  display: grid;
  grid-template-columns: min(24%, 116px) minmax(0, 1fr) 4.6rem 4.6rem;
  gap: var(--space-2);
  align-items: center;
  text-align: right;
  font-size: var(--text-sm);
}

.profile__axis {
  position: sticky;
  top: 0;
  background: var(--color-surface);
  color: var(--color-text-secondary);
  fill: currentColor;
  font-size: var(--text-xs);
}

.profile__row {
  min-height: var(--dot-height);
}

.profile__row:hover {
  background: var(--color-surface-alt);
}

.profile__row > :first-child, .profile__axis > :first-child {
  text-align: left;
  overflow-wrap: anywhere;
}

.profile__plot svg {
  overflow: visible;
  min-width: 0;
}

.profile__row svg {
  height: var(--dot-height);
  fill: var(--color-brand);
}

.profile__row line { stroke: var(--color-border); }

@container (max-width: 410px) {
  .profile__row, .profile__axis {
    grid-template-columns: 23% minmax(0, 1fr) 4rem 3.8rem;
    gap: var(--space-1);
    font-size: var(--text-xs);
  }
}

@container (max-width: 295px) {
  .profile__axis text:nth-child(2) { display: none; }
}

@container jobs (max-width: 760px) {
  .profile__figures { grid-template-columns: minmax(0, 1fr); gap: var(--space-5); }
}

@media (max-width: 460px) {
  .profile__stats { grid-template-columns: 1fr 1.12fr 1.3fr; gap: var(--space-1); }
  .profile__stats :deep(.metric__value) { font-size: var(--text-lg); }
  .profile__stats :deep(.metric__label) { white-space: normal; }
}
</style>
