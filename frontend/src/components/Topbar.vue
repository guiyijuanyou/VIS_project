<script setup lang="ts">
defineProps<{ source: string; dataVersion?: string }>()
const views = [
  { to: '/regions', title: '地区总览' },
  { to: '/jobs', title: '职位画像与差异' },
  { to: '/evidence', title: '条件比较与证据' },
  { to: '/insights', title: '分析发现' },
]
</script>

<template>
  <header class="masthead">
    <div class="topbar">
      <div class="identity">
        <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true" fill="currentColor">
          <circle cx="13" cy="13" r="10.5" fill="none" stroke="currentColor" stroke-width="2.3" />
          <path d="m21 21 8 8" stroke="currentColor" stroke-width="3" stroke-linecap="round" />
          <circle cx="8.8" cy="15.2" r="2" />
          <circle cx="13.7" cy="17.5" r="1.5" />
          <circle cx="12.3" cy="10" r="1.3" />
          <circle cx="17.9" cy="10.7" r="2.5" />
        </svg>
        <strong>职数洞见</strong>
        <span>招聘数据分析</span>
      </div>
      <nav aria-label="主导航">
        <router-link v-for="view in views" :key="view.to" :to="view.to" :aria-label="view.title">
          <span>{{ view.title.slice(0,4) }}</span><span class="tail">{{ view.title.slice(4) }}</span>
        </router-link>
      </nav>
      <div class="source" :title="source.includes('模拟') ? '当前仅供模拟试用' : '数据来源和版本'">
        <svg width="16" height="16" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true">
          <ellipse cx="10" cy="4.5" rx="6.8" ry="2.8" />
          <path d="M3.2 4.5v11c0 3.8 13.6 3.8 13.6 0v-11M3.2 10c0 3.8 13.6 3.8 13.6 0" />
        </svg>
        {{ source }} · {{ dataVersion ?? '—' }}
      </div>
    </div>
  </header>
</template>

<style scoped>
.masthead {
  position: sticky;
  top: 0;
  z-index: 10;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}
.topbar {
  max-width: var(--content-max);
  margin: 0 auto;
  padding-inline: var(--gutter);
  height: var(--topbar-height);
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  gap: var(--space-5);
  white-space: nowrap;
}
.identity, .source, nav, a { display: flex; align-items: center; }
.identity { gap: 10px; }
.identity svg { color: var(--color-brand); }
.identity strong { font-size: 21px; letter-spacing: .04em; }
.identity span { margin-left: 3px; }
.identity span, .source {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}
.source { justify-self: end; gap: var(--space-2); font-variant-numeric: tabular-nums; }
nav { gap: clamp(24px, 3vw, 52px); }
a {
  min-height: 40px;
  font-size: var(--text-md);
  color: var(--color-text-secondary);
}
a:hover { color: var(--color-brand); }
a[aria-current] {
  font-weight: var(--weight-semibold);
  color: var(--color-brand);
  text-decoration: underline;
  text-underline-offset: 9px;
  text-decoration-thickness: 1.5px;
}
@media (max-width: 960px) {
  .identity span { display: none; }
  .identity strong { font-size: 18px; }
  .identity svg { width: 25px; }
  a { font-size: var(--text-base); }
  .source { font-size: var(--text-xs); }
}
@media (max-width: 850px) { .tail { display:none } }
@media (max-width: 720px) {
  .topbar { grid-template-columns: 1fr auto; grid-template-rows: 50px 1fr; gap: 0; }
  nav { grid-area: 2 / 1 / 3 / -1; justify-content: space-between; gap: var(--space-1); }
  a { font-size: clamp(12px, 3.6vw, 14px); }
  a[aria-current] { text-underline-offset: 6px; }
  .source { gap: var(--space-1); }
  .identity { gap: 6px; }
}
</style>
