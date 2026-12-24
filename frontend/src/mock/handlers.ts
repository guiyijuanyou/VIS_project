import type { QueryParams } from '../api/client'
import type {
  Envelope, Filters, RecordItem, MetaResponse, JobDistanceResponse, JobProfileResponse, JobOptionsResponse,
  SimilarRegionsResponse, RegionsResponse, RecordsResponse, OverviewResponse,
} from '../api/types'
import { metadata, records } from './dataset'

/** SIMULATED · 对同一份本地记录模拟 v1 查询；不读取、填补或变更真实接口结果。 */
const dimensions = ['city', 'company_type', 'job_title', 'education', 'experience'] as const
type Dimension = typeof dimensions[number]
const filterKeys = [...dimensions, 'salary_min', 'salary_max']
const filtered = new Set(['/overview', '/regions', '/jobs/profile', '/records'])
const allowed: Record<string, string[]> = {
  '/meta': [],
  '/options/jobs': ['q', 'page', 'page_size'],
  '/overview': filterKeys,
  '/regions': filterKeys,
  '/jobs/profile': filterKeys,
  '/records': [...filterKeys, 'page', 'page_size'],
  '/jobs/distance': ['job_title'],
  '/regions/similar': ['city', 'limit'],
}

function check(valid: boolean, message: string): asserts valid {
  if (!valid) throw new Error(`INVALID_QUERY · ${message}`)
}

function codes(value: QueryParams[string]): string[] {
  const list: readonly string[] = value == null ? [] : Array.isArray(value) ? value : [String(value)]
  const result = [...new Set(list)]
  check(!result.includes('') && result.length <= 50, '代码不能为空，每组最多 50 项')
  return result
}

function bound(value: QueryParams[string]) {
  if (value == null) return null
  const n = Number(value)
  check(!Array.isArray(value) && String(value).trim() !== '' && Number.isFinite(n) && n >= 0, '报价须为非负数')
  return n
}

function readFilters(params: QueryParams): Filters {
  const salary_min = bound(params.salary_min)
  const salary_max = bound(params.salary_max)
  check(salary_min == null || salary_max == null || salary_min <= salary_max, '最低报价不能大于最高报价')
  return {
    city: codes(params.city), company_type: codes(params.company_type), job_title: codes(params.job_title),
    education: codes(params.education), experience: codes(params.experience), salary_min, salary_max,
  }
}

function select(filters: Filters) {
  const { salary_min, salary_max } = filters
  return records.filter(row => {
    if (salary_min != null || salary_max != null) {
      if (row.salary_mid == null || row.salary_unit !== 'K' || row.salary_status !== 'valid_range') return false
      if (salary_min != null && row.salary_mid < salary_min) return false
      if (salary_max != null && row.salary_mid > salary_max) return false
    }
    return dimensions.every(key => !filters[key].length || filters[key].includes(row[key] ?? ''))
  })
}

function paginate<T>(rows: T[], params: QueryParams) {
  const page = Number(params.page ?? 1)
  const page_size = Number(params.page_size ?? 20)
  check(Number.isInteger(page) && page >= 1, '页码至少为 1')
  check(Number.isInteger(page_size) && page_size >= 1 && page_size <= 100, '每页须有 1～100 条')
  const start = (page - 1) * page_size
  return { items: rows.slice(start, start + page_size), total: rows.length, page, page_size }
}

function groupBy(rows: RecordItem[], key: 'city' | 'job_title') {
  const groups = new Map<string, RecordItem[]>()
  for (const row of rows) {
    const value = row[key]
    if (value == null) continue
    if (!groups.has(value)) groups.set(value, [])
    groups.get(value)!.push(row)
  }
  return groups
}

function validQuotes(rows: RecordItem[]) {
  return rows.flatMap(row =>
    row.salary_status === 'valid_range' && row.salary_unit === 'K' && row.salary_mid != null
      ? [row.salary_mid] : [],
  ).sort((a, b) => a - b)
}

function quantile(values: number[], q: number) {
  const position = (values.length - 1) * q
  const index = Math.floor(position)
  return values[index] + (position - index) * (values[Math.ceil(position)] - values[index])
}

function salaryStats(rows: RecordItem[]) {
  const values = validQuotes(rows)
  return {
    salary_valid_count: values.length,
    salary: values.length ? {
      min: values[0], q1: quantile(values, 0.25), median: quantile(values, 0.5), q3: quantile(values, 0.75), max: values[values.length - 1],
    } : null,
  }
}

function counts(rows: RecordItem[]) {
  return { total_records: rows.length, company_count: new Set(rows.map(row => row.company)).size }
}

function distribution(rows: RecordItem[], key: Dimension) {
  const counts = new Map<string | null, number>()
  for (const row of rows) counts.set(row[key], (counts.get(row[key]) ?? 0) + 1)
  const items = [...counts].map(([value, count]) => ({ value, count, share: count / rows.length }))
  return { denominator: rows.length, items: items.sort((a, b) => b.count - a.count) }
}

function profile(rows: RecordItem[], job_title: string) {
  const { salary, salary_valid_count } = salaryStats(rows)
  return {
    job_title, label: job_title, total_records: rows.length,
    salary: salary && { ...salary, valid_count: salary_valid_count },
    distributions: {
      city: distribution(rows, 'city'), company_type: distribution(rows, 'company_type'),
      education: distribution(rows, 'education'), experience: distribution(rows, 'experience'),
    },
  }
}

// 两个模拟基线只取完整记录。用全表有效报价固定参考范围，切换比较对象不会改变已有职位对。
const byCity = groupBy(records, 'city')
const byJob = groupBy(records, 'job_title')
const candidates = new Map(metadata.distance_candidates.map(({ value }) => [value, profile(byJob.get(value)!, value)]))
const globalQuotes = validQuotes(records)
const lower = globalQuotes.length ? quantile(globalQuotes, 0.05) : 0
const upper = globalQuotes.length ? quantile(globalQuotes, 0.95) : 0

function tv(a: ReturnType<typeof distribution>, b: ReturnType<typeof distribution>) {
  const diff = new Map(a.items.map(item => [item.value, item.share]))
  for (const { value, share } of b.items) diff.set(value, (diff.get(value) ?? 0) - share)
  return Math.min(1, [...diff.values()].reduce((sum, x) => sum + Math.abs(x), 0) / 2)
}

function distance(job_titles: string[]): JobDistanceResponse {
  check(job_titles.length >= 2 && job_titles.length <= 4, '请选择 2～4 个不同的职位')
  if (job_titles.some(code => !candidates.has(code))) throw new Error('NOT_FOUND · 职位不在全局候选集中')
  if (!(upper > lower)) throw new Error('DATA_NOT_READY · 模拟报价参考范围为零')
  const matrix = job_titles.map(() => job_titles.map(() => 0))
  const components = []
  for (const [i, left] of job_titles.entries()) {
    for (let j = i + 1; j < job_titles.length; j++) {
      const right = job_titles[j]
      // 保持求和顺序，避免反向选择时出现浮点尾差。矩阵、分量标签仍按请求顺序返回。
      const a = candidates.get(left < right ? left : right)!
      const b = candidates.get(left < right ? right : left)!
      const parts = {
        industry: tv(a.distributions.company_type, b.distributions.company_type),
        region: tv(a.distributions.city, b.distributions.city),
        education: tv(a.distributions.education, b.distributions.education),
        experience: tv(a.distributions.experience, b.distributions.experience),
        salary: Math.min(1, Math.abs(a.salary!.median - b.salary!.median) / (upper - lower)),
      }
      const total = Object.values(parts).reduce((sum, v) => sum + v, 0) / 5
      components.push({ left, right, ...parts, total })
      matrix[i][j] = matrix[j][i] = total
    }
  }
  const weights = { industry: 0.2, region: 0.2, education: 0.2, experience: 0.2, salary: 0.2 }
  return {
    job_titles, matrix, components, analysis_version: metadata.analysis_version,
    method: {
      name: 'mock_tv_distance', version: '1.0', dimensions: Object.keys(weights), weights,
      salary_reference: { lower, upper }, reference_scope: 'global', min_salary_samples: metadata.sample_threshold,
    },
  }
}

function similar(city: string, limit: number): SimilarRegionsResponse {
  check(Number.isInteger(limit) && limit >= 1 && limit <= 10, '相似地区数量须为 1～10')
  const rows = byCity.get(city)
  if (!rows) throw new Error('NOT_FOUND · 地区代码不存在')
  const base = distribution(rows, 'company_type')
  const items = [...byCity].filter(([code]) => code !== city)
    .map(([code, group]) => ({
      city: code, similarity: 1 - tv(base, distribution(group, 'company_type')), total_records: group.length,
    }))
    .sort((a, b) => b.similarity - a.similarity || a.city.localeCompare(b.city))
  return {
    city, items: items.slice(0, limit), analysis_version: metadata.analysis_version,
    method: '1 − TV(P‖Q) · 全局行业发布结构，不含薪资项，不随筛选重算',
  }
}

type Payload = MetaResponse | JobOptionsResponse | JobProfileResponse | JobDistanceResponse |
  OverviewResponse | RegionsResponse | SimilarRegionsResponse | RecordsResponse

function response(path: string, params: QueryParams, filters: Filters | null): Payload {
  switch (path) {
    case '/meta': return metadata
    case '/options/jobs': {
      const q = String(params.q ?? '')
      const jobs = [...byJob].filter(([code]) => code.includes(q))
        .map(([job_title, group]) => ({ job_title, label: job_title, total_records: group.length }))
        .sort((a, b) => b.total_records - a.total_records || a.job_title.localeCompare(b.job_title))
      return paginate(jobs, params)
    }
    case '/jobs/distance': return distance(codes(params.job_title))
    case '/regions/similar': {
      const cities = codes(params.city)
      check(cities.length === 1, '请选择 1 个地区')
      return similar(cities[0], Number(params.limit ?? 5))
    }
  }
  if (!filters) throw new Error('缺少筛选条件')
  const rows = select(filters)
  switch (path) {
    case '/overview': {
      const { salary, salary_valid_count } = salaryStats(rows)
      return { ...counts(rows), job_count: groupBy(rows, 'job_title').size, salary_valid_count, salary_median: salary?.median ?? null }
    }
    case '/regions': {
      const items = [...groupBy(rows, 'city')].map(([city, group]) => {
        const stats = salaryStats(group)
        return { city, ...counts(group), ...stats, small_sample: stats.salary_valid_count < metadata.sample_threshold }
      })
      return { items: items.sort((a, b) => b.total_records - a.total_records || a.city.localeCompare(b.city)) }
    }
    case '/jobs/profile':
      check(filters.job_title.length === 1, '画像需要 1 个职位')
      return profile(rows, filters.job_title[0])
    case '/records': return paginate(rows, params)
    default: throw new Error(`NOT_FOUND · 未定义模拟接口 ${path}`)
  }
}

function pause(signal?: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    const abort = () => {
      clearTimeout(timer)
      reject(new DOMException('Aborted', 'AbortError'))
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener('abort', abort)
      resolve()
    }, 120)
    if (signal?.aborted) abort()
    else signal?.addEventListener('abort', abort, { once: true })
  })
}

export async function mockGet(path: string, params: QueryParams = {}, signal?: AbortSignal): Promise<Envelope<unknown>> {
  const keys = allowed[path]
  if (!keys) throw new Error(`NOT_FOUND · 未定义模拟接口 ${path}`)
  for (const key of Object.keys(params)) check(keys.includes(key), `${path} 不接受 ${key}`)
  // 与网络请求相同，等待期间不再读取可能被用户继续修改的响应式参数。
  const snapshot: QueryParams = {}
  for (const [key, value] of Object.entries(params)) snapshot[key] = Array.isArray(value) ? [...value] : value
  const filters = filtered.has(path) ? readFilters(snapshot) : null
  await pause(signal)
  return {
    schema_version: '1.0', data_version: 'mock-v1',
    meta: {
      scope: filters ? 'filtered' : 'global', filters, duplicate_policy: 'keep_all',
      salary_unit: 'K', salary_basis: 'quoted_range_midpoint',
    },
    data: response(path, snapshot, filters),
  }
}
