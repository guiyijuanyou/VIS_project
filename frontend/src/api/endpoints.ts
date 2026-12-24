import { apiGet, type QueryParams } from './client'
import type {
  Filters, JobDistanceResponse, JobOptionsResponse, JobProfileResponse, MetaResponse,
  OverviewResponse, RecordsResponse, RegionsResponse, SimilarRegionsResponse,
} from './types'

// 请求发出时复制多选数组，避免等候响应时被下一次选择原地修改。
function filterParams(f: Filters): QueryParams {
  return {
    city: [...f.city], company_type: [...f.company_type], job_title: [...f.job_title],
    education: [...f.education], experience: [...f.experience],
    salary_min: f.salary_min, salary_max: f.salary_max,
  }
}

async function filtered<T>(path: string, params: QueryParams, signal?: AbortSignal) {
  return (await apiGet<T>(path, 'filtered', params, signal)).data
}

async function globalData<T>(path: string, params: QueryParams, signal?: AbortSignal) {
  return (await apiGet<T>(path, 'global', params, signal)).data
}

export const api = {
  meta: (signal?: AbortSignal) => apiGet<MetaResponse>('/meta', 'global', {}, signal),
  jobOptions: (q: string, page: number, page_size: number, signal?: AbortSignal) =>
    globalData<JobOptionsResponse>('/options/jobs', { q: q || undefined, page, page_size }, signal),
  overview: (filters: Filters, signal?: AbortSignal) =>
    filtered<OverviewResponse>('/overview', filterParams(filters), signal),
  regions: (filters: Filters, signal?: AbortSignal) =>
    filtered<RegionsResponse>('/regions', filterParams(filters), signal),
  jobProfile: (filters: Filters, job: string, signal?: AbortSignal) =>
    filtered<JobProfileResponse>('/jobs/profile', { ...filterParams(filters), job_title: [job] }, signal),
  jobDistance: (jobs: string[], signal?: AbortSignal) =>
    globalData<JobDistanceResponse>('/jobs/distance', { job_title: [...jobs] }, signal),
  similarRegions: (city: string, signal?: AbortSignal) =>
    globalData<SimilarRegionsResponse>('/regions/similar', { city, limit: 5 }, signal),
  records: (filters: Filters, page: number, page_size: number, signal?: AbortSignal) =>
    filtered<RecordsResponse>('/records', { ...filterParams(filters), page, page_size }, signal),
}
