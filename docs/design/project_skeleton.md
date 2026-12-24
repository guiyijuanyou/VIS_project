# 项目骨架与文件所有权（v1）

此页只记录 C 维护的模块。分工和依赖以 [V5](../可视化技术项目分工_V5_四人版.md) 及[项目说明](../../README.md)为准。

## 前端（C）结构

```text
frontend/
  package.json tsconfig.json vite.config.ts index.html .env.example
  scripts/demo.mjs                    离线模拟试用页打包
  tests/ui.mjs                        浏览器回归与模拟截图
  src/main.ts App.vue                App = Sidebar + Topbar + 主内容 + 分析条件栏
  src/router/index.ts                三个页签（hash 路由，切页保留条件）
  src/api/{client,endpoints,types,error}.ts   统一请求层 + mock/real 切换
  src/mock/{dataset,handlers}.ts     模拟数据与模拟响应（文件头标注 SIMULATED）
  src/stores/filter.ts               全站唯一筛选状态
  src/composables/{useAsyncQuery,useECharts}.ts
  src/styles/{tokens,main}.css       Design Tokens + 全局原子类（唯一视觉来源）
  src/charts/theme.ts                图表色板与坐标轴/提示框默认样式
  src/components/
    Sidebar Topbar PageHeader ChartContainer MetricCard
    FilterPanel DataTable(table-types.ts) Pagination SearchInput Select Tabs Tag Tooltip
    EmptyState LoadingState ErrorState StateBlock
    OverviewCards RegionScatter RegionCompare SimilarRegions
    JobProfile SalaryBox DistanceMatrix RecordTable
  src/views/                         三个页签视图（PageHeader + ChartContainer）
  src/utils/format.ts                计数/占比/薪资/状态的展示规则
```

视觉规范落地说明见 `ui_style_guide.md`。


## 模块边界

C 维护 `frontend/` 与 `docs/design/`。真实模式只展示接口返回的分位数、距离与相似度。前端模拟统计仅在 `src/mock/` 中生成，供试用和交互回归。联调步骤见 [交接记录](c_handoff.md)。
