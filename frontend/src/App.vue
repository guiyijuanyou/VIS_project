<script setup lang="ts">
import { computed, watch } from 'vue'
import { API_MODE } from '@/api/client'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import Topbar from '@/components/Topbar.vue'
import FilterPanel from '@/components/FilterPanel.vue'
import StateBlock from '@/components/StateBlock.vue'

const store = useFilterStore()
const metadata = useAsyncQuery(api.meta)
watch(metadata.data, result => { store.metadata = result })
void metadata.run()

const source = computed(() => {
  if (API_MODE === 'mock') return '前端模拟'
  if (!store.dataVersion) return '后端接口'
  return store.dataVersion.startsWith('mock') ? '后端模拟' : '后端数据'
})
</script>

<template>
  <Topbar :source="$route.name === 'insights' ? '固定案例' : source"
    :data-version="$route.name === 'insights' ? 'clean-v1' : store.dataVersion" />
  <main class="layout">
    <p v-if="$route.name !== 'insights' && source === '后端模拟'" class="notice" role="status">
      后端仅返回固定样例，筛选后的数值不能用于验收。
    </p>
    <router-view v-if="$route.name === 'insights'" />
    <StateBlock v-else :status="metadata.status.value" :error="metadata.error.value" loading-text="正在读取数据版本和筛选选项…" @retry="metadata.run">
      <div v-if="store.meta" class="workspace">
        <div class="workspace__content">
          <router-view />
        </div>
        <FilterPanel />
      </div>
    </StateBlock>
  </main>
  <footer class="layout">
    <span>ChinaVis 2024 · 虚拟招聘数据</span>
    <span>地区、行业为匿名编码，部分职位使用 J 编号。K 为报价原单位，不折算月收入。数据不含技能、时间或人才供给信息。</span>
  </footer>
</template>

<style scoped>
.layout {
  max-width: var(--content-max);
  margin: 0 auto;
  padding-inline: var(--gutter);
}
main {
  padding-block: var(--space-7) var(--space-8);
  min-height: calc(100vh - var(--topbar-height) - 80px);
}
.notice {
  color: var(--color-warning-text);
  margin-bottom: var(--space-4);
  font-size: var(--text-sm);
}
.workspace {
  display: grid;
  grid-template-columns: minmax(0, 1fr) var(--rail-width);
  align-items: start;
  gap: var(--column-gap);
}
.workspace__content {
  display: flex;
  flex-direction: column;
  min-width: 0;
  gap: var(--space-6);
}
footer {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: var(--space-2) var(--space-6);
  border-top: 1px solid var(--color-border);
  padding-block: var(--space-5);
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}
footer span:first-child { white-space: nowrap; }
@media (max-width: 960px) {
  main { padding-block: var(--space-3) var(--space-6); }
  .workspace { grid-template-columns: minmax(0, 1fr); gap: var(--space-5); }
  .workspace__content { gap: var(--space-5); }
  footer { flex-direction: column; }
}
</style>
