<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { API_MODE } from '@/api/client'
import { api } from '@/api/endpoints'
import { useAsyncQuery } from '@/composables/useAsyncQuery'
import { useFilterStore } from '@/stores/filter'
import Sidebar from '@/components/Sidebar.vue'
import Topbar from '@/components/Topbar.vue'
import FilterPanel from '@/components/FilterPanel.vue'
import StateBlock from '@/components/StateBlock.vue'

const store = useFilterStore()
const route = useRoute()
const metadata = useAsyncQuery(api.meta)
watch(metadata.data, result => { store.metadata = result })
void metadata.run()

const moduleTitle = computed(() => String(route.meta.title ?? '分析工作区'))
const source = computed(() => {
  if (!store.dataVersion) return API_MODE === 'mock' ? '前端模拟' : '后端接口'
  if (API_MODE === 'mock') return '前端模拟'
  return store.dataVersion.startsWith('mock') ? '后端模拟' : '后端数据'
})
</script>

<template>
  <div class="app-shell">
    <Sidebar :mode="API_MODE" :data-version="store.dataVersion" />
    <div class="app-body">
      <Topbar
        :title="moduleTitle" :summary="store.summary" :active-count="store.activeCount"
        :source="source" :data-version="store.dataVersion" @reset="store.resetFilters()"
      />
      <div v-if="source === '后端模拟'" class="notice notice--warning" role="status">
        <strong>后端模拟数据</strong>接口仅返回固定样例，筛选后的数值不能用于验收。
      </div>
      <main class="workspace">
        <StateBlock :status="metadata.status.value" :error="metadata.error.value" loading-text="正在读取数据版本和筛选选项…" @retry="metadata.run">
          <template v-if="store.meta">
            <div class="workspace__content">
              <router-view />
            </div>
            <FilterPanel class="workspace__rail" />
          </template>
        </StateBlock>
      </main>
      <footer class="app-footer">
        地区与职位均用原代码标识。报价按有效 K 区间的中点统计，未折算月收入。虚拟招聘数据不含技能、时间或人才供给信息。
      </footer>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
}
.app-body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 100vh;
}
.workspace {
  flex: 1;
  display: grid;
  grid-template-columns: minmax(0, 1fr) var(--rail-width);
  gap: var(--space-4);
  align-items: start;
  width: 100%;
  max-width: var(--content-max);
  margin: 0 auto;
  padding: var(--space-5) var(--space-6);
}
.workspace__content {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.workspace__rail { min-width: 0; }
.app-footer {
  padding: var(--space-3) var(--space-6);
  border-top: var(--border-width) solid var(--color-border);
  color: var(--color-text-secondary);
  font-size: var(--text-xs);
}
@media (max-width: 1200px) {
  .app-shell { grid-template-columns: minmax(0, 1fr); }
  .app-body { min-height: 0; }
}
@media (max-width: 960px) {
  .workspace { grid-template-columns: minmax(0, 1fr); padding: var(--space-3); gap: var(--space-3); }
  .workspace__rail { order: -1; }
}
</style>
