import { ApiError, type ApiErrorBody } from './error'
import type { Envelope, Filters } from './types'

export type QueryParams = Record<string, string | number | readonly string[] | null | undefined>
export type ApiMode = 'mock' | 'real'
const mode = import.meta.env.VITE_API_MODE ?? 'mock'
if (mode !== 'mock' && mode !== 'real') throw new Error('VITE_API_MODE 须为 mock 或 real')
export const API_MODE: ApiMode = mode
export const API_BASE = (import.meta.env.VITE_API_BASE ?? '/api/v1').replace(/\/$/, '')

function queryString(params: QueryParams) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value == null) continue
    if (Array.isArray(value)) {
      for (const code of value) search.append(key, code)
    } else search.append(key, String(value))
  }
  return search.size ? '?' + search : ''
}

async function fetchEnvelope(path: string, params: QueryParams, signal?: AbortSignal) {
  let response: Response
  try {
    response = await fetch(API_BASE + path + queryString(params), { headers: { Accept: 'application/json' }, signal })
  } catch (error) {
    if (signal?.aborted) throw error
    throw new ApiError(0, 'NETWORK_ERROR', '无法连接 ' + API_BASE + '，请检查服务地址与连接。')
  }
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    const error = (body as ApiErrorBody | null)?.error
    throw new ApiError(response.status, error?.code ?? 'HTTP_ERROR', error?.message ?? '请求失败 ' + path, error?.request_id)
  }
  return body as Envelope<unknown> | null
}

function matchesFilters(filters: Filters | null, params: QueryParams) {
  if (!filters || filters.salary_min !== params.salary_min || filters.salary_max !== params.salary_max) return false
  return (['city', 'job_title', 'company_type', 'education', 'experience'] as const)
    .every(key => JSON.stringify(filters[key]) === JSON.stringify(params[key]))
}

// 先加载 /meta，在同一页面会话内阻止不同版本、筛选或作用域的结果混用。
let version: string | undefined
let analysisVersion: string | null | undefined
export async function apiGet<T>(
  path: string, scope: 'global' | 'filtered', params: QueryParams, signal?: AbortSignal,
): Promise<Envelope<T>> {
  const body = API_MODE === 'mock'
    ? await (await import('@/mock/handlers')).mockGet(path, params, signal)
    : await fetchEnvelope(path, params, signal)
  signal?.throwIfAborted()
  if (!body || !body.data || body.schema_version !== '1.0' || !body.data_version ||
      body.meta?.salary_unit !== 'K' || body.meta.duplicate_policy !== 'keep_all' ||
      body.meta.salary_basis !== 'quoted_range_midpoint' || body.meta.scope !== scope ||
      (scope === 'global' ? body.meta.filters !== null : !matchesFilters(body.meta.filters, params))) {
    throw new ApiError(0, 'INVALID_RESPONSE', path + ' 返回的版本、口径或生效条件与请求不符。')
  }
  const algorithm = (body.data as { analysis_version?: string | null }).analysis_version
  if (path === '/meta') {
    version = body.data_version
    analysisVersion = algorithm
  } else if ((version && version !== body.data_version) ||
      (analysisVersion && algorithm && analysisVersion !== algorithm)) {
    throw new ApiError(0, 'VERSION_CHANGED', '数据或算法版本已变更，请刷新页面。')
  }
  return body as Envelope<T>
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}
