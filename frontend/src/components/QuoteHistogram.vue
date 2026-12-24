<script setup lang="ts">
import { computed } from 'vue'
import { formatCount, formatPercent } from '@/utils/format'
const props = defineProps<{ counts: number[]; median?: number | null }>()
const total = computed(() => props.counts.reduce((a,b) => a+b,0))
const max = computed(() => Math.max(...props.counts))
const interval = (i: number) => i === 8 ? '≥ 24 K' : i*3 + ' ≤ 报价 < ' + (i+1)*3 + ' K'
</script>
<template>
  <div v-if="total" class="hist num" aria-label="有效报价中点分布">
    <div v-for="(n,i) in counts" :key="i" class="bin" tabindex="0"
      :title="interval(i) + '，' + formatCount(n) + ' 条'" :aria-label="interval(i) + '，' + formatCount(n) + ' 条'">
      <div class="column" :class="{ peak: n===max }" :style="{height: (n/max*78)+'%'}">
        <span>{{ n && n/total < 0.001 ? '&lt;0.1%' : formatPercent(n/total) }}</span>
      </div>
      <small :class="{middle:median!=null && Math.min(8,Math.floor(median/3))===i}">{{ i===8 ? '24+' : i*3+'–'+(i+1)*3 }}</small>
      <strong>{{ interval(i) }}　{{ formatCount(n) }} 条</strong>
    </div>
  </div>
  <p v-if="total" class="insight"><template v-if="median!=null">中位数 {{median}} K。​</template>峰值区间为 {{interval(counts.indexOf(max))}}，占 {{formatPercent(max/total)}}。</p>
  <p class="chart-note">{{ formatCount(total) }} 条有效报价，单位 K。各组含下限、不含上限，最后一组为 24 K 及以上。</p>
</template>
<style scoped>
.middle{font-weight:700;color:#124e89;text-decoration:underline;text-underline-offset:3px}
.hist { display:flex; height:190px; gap:4px; margin:12px 0 34px; border-bottom:1px solid #cddde1; background:repeating-linear-gradient(to top,#eaf0f5 0 1px,transparent 1px 25%); container-type:inline-size }
.bin { position:relative; flex:1; display:flex; align-items:flex-end; min-width:0; color:#335571; font-size:12px; }
.column { width:100%; background:#a0c4e2; border-radius:4px 4px 0 0; position:relative }
.peak,.bin:hover .column,.bin:focus .column { background:#316eaa }
span,small { position:absolute; white-space:nowrap; text-align:center; left:50%; transform:translateX(-50%); font-size:inherit }
span { top:-23px } small { bottom:-25px }
strong { display:none; position:absolute; z-index:1; top:0; background:#153750; padding:6px; border-radius:5px; color:white; white-space:nowrap }
.bin:nth-child(n+5) strong { right:0 }
.bin:is(:hover,:focus) strong { display:block }
@container (max-width:440px) { .bin {font-size:10px} span,small {letter-spacing:-.5px} }
@container (max-width:340px) { .bin:nth-child(even) span {top:-37px} .bin:nth-child(even) small {bottom:-34px} }
</style>
