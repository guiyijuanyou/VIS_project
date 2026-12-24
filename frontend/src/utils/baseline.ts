import { computed, shallowRef } from 'vue'
import { useFilterStore } from '@/stores/filter'
import snapshot from '@/snapshot.json'
import { API_MODE } from '@/api/client'

interface Stats { industry: number[]; hist: number[] }
interface Job { label: string; companies: number; hist: number[] }
interface Source { version: string; industries: string[]; cities: Record<string, Stats>; jobs: Record<string, Job> }

const demo = shallowRef<Source>()
export function useSource() {
  const store = useFilterStore()
  return computed<Source | undefined>(() => store.dataVersion === snapshot.version ? snapshot :
    store.dataVersion === 'mock-v1' && API_MODE === 'mock' ? demo.value : undefined)
}

// The real build never loads the frontend simulation. The fixed backend mock has no offline aggregates.
if (API_MODE === 'mock') {
  void import('@/mock/dataset').then(({ records }) => {
    const industries = [...new Set(records.map(r => r.company_type ?? '未知'))]
    const cities: Source['cities'] = {}
    const jobs: Source['jobs'] = {}
    const companies = new Map<string, Set<string>>()
    for (const r of records) {
      if (!r.city || !r.job_title) continue
      const city = cities[r.city] ??= { industry: Array(industries.length).fill(0), hist: Array(9).fill(0) }
      const job = jobs[r.job_title] ??= { label: r.job_title, companies: 0, hist: Array(9).fill(0) }
      const set = companies.get(r.job_title) ?? new Set<string>()
      if (r.company) set.add(r.company)
      companies.set(r.job_title, set)
      job.companies = set.size
      city.industry[industries.indexOf(r.company_type ?? '未知')]++
      if (r.salary_status === 'valid_range' && r.salary_unit === 'K' && r.salary_mid != null) {
        const bin = Math.min(8, Math.floor(r.salary_mid / 3))
        city.hist[bin]++
        job.hist[bin]++
      }
    }
    demo.value = { version: 'mock-v1', industries, cities, jobs }
  })
}

export function useJobCodes() {
  const source = useSource()
  const store = useFilterStore()
  const label = (code: string, fallback = code) => source.value?.jobs[code]?.label ?? fallback
  const resolve = (query: string) => Object.entries(source.value?.jobs ?? {}).find(([, job]) => job.label === query)?.[0] ?? query
  const summary = computed(() => store.filters.job_title.reduce(
    (text, code) => text.replaceAll(code, () => label(code)), store.summary))
  return { label, resolve, summary }
}
