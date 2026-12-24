import { defineStore } from 'pinia'
import type { Envelope, Filters, MetaResponse } from '@/api/types'

export const dimensionNames = {
  city: '地区', company_type: '行业', job_title: '职位', education: '学历', experience: '经验',
}
export type FilterDimension = keyof typeof dimensionNames
export const dimensions = Object.keys(dimensionNames) as FilterDimension[]

export function emptyFilters(): Filters {
  return { city: [], company_type: [], job_title: [], education: [], experience: [], salary_min: null, salary_max: null }
}

function toggleComparison(items: string[], code: string) {
  const index = items.indexOf(code)
  if (index !== -1) items.splice(index, 1)
  else {
    if (items.length === 4) items.shift()
    items.push(code)
  }
}

export const useFilterStore = defineStore('filter', {
  state: () => ({
    filters: emptyFilters(),
    compareRegions: [] as string[],
    compareJobs: [] as string[],
    focusJob: '',
    metadata: null as Envelope<MetaResponse> | null,
  }),

  getters: {
    meta: state => state.metadata?.data,
    dataVersion: state => state.metadata?.data_version,
    salaryUnit: state => state.metadata?.meta.salary_unit ?? 'K',
    sampleThreshold: state => state.metadata?.data.sample_threshold ?? 30,
    onlyCities({ filters: f }): boolean {
      return !f.company_type.length && !f.education.length && !f.experience.length && !f.job_title.length
        && f.salary_min === null && f.salary_max === null
    },
    activeCount({ filters: f }): number {
      return dimensions.reduce((sum, key) => sum + f[key].length, 0)
        + Number(f.salary_min !== null) + Number(f.salary_max !== null)
    },
    summary({ filters: f }): string {
      const parts = dimensions.filter(key => f[key].length)
        .map(key => dimensionNames[key] + ' ' + f[key].join('、'))
      if (f.salary_min !== null) parts.push('报价中点 ≥ ' + f.salary_min + ' K')
      if (f.salary_max !== null) parts.push('报价中点 ≤ ' + f.salary_max + ' K')
      return parts.join(' · ') || '全部数据（无筛选）'
    },
    queryKey: state => JSON.stringify(state.filters),
  },

  actions: {
    toggle(key: FilterDimension, code: string) {
      const list = this.filters[key]
      const index = list.indexOf(code)
      if (index !== -1) list.splice(index, 1)
      else if (code && list.length < 50) list.push(code)
      if (key === 'job_title' && list.length) this.focusJob = list[0]
    },
    resetFilters() {
      this.filters = emptyFilters()
    },
    toggleCompareRegion(code: string) {
      toggleComparison(this.compareRegions, code)
    },
    setCompareRegions(codes: string[]) {
      this.compareRegions = [...new Set(codes)].slice(0, 4)
    },
    setFocusJob(code: string) {
      this.focusJob = code
    },
    applyFocusJob() {
      if (this.focusJob) this.filters.job_title = [this.focusJob]
    },
    toggleCompareJob(code: string) {
      if (this.meta?.distance_candidates?.some(item => item.value === code)) toggleComparison(this.compareJobs, code)
    },
  },
})
