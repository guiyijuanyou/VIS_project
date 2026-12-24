/** docs/api/contract.md v1. 界面状态与接口原代码共用同一套名称。 */
export type Code = string
export interface Filters {
  city: Code[]
  job_title: Code[]
  company_type: Code[]
  education: Code[]
  experience: Code[]
  salary_min: number | null
  salary_max: number | null
}

export interface Envelope<T> {
  schema_version: '1.0'
  data_version: string
  meta: {
    scope: 'filtered' | 'global'
    filters: Filters | null
    duplicate_policy: 'keep_all'
    salary_unit: 'K'
    salary_basis: 'quoted_range_midpoint'
  }
  data: T
}

export interface CodeOption { value: string; label: string }
export interface MetaResponse {
  fields: { name: string; data_type: string; nullable: boolean; unit: string | null; description: string }[]
  filter_options: Record<'city' | 'company_type' | 'education' | 'experience', CodeOption[]>
  capabilities: Record<'real_names' | 'geo' | 'time_series' | 'skills', boolean>
  analysis_version: string | null
  distance_candidates: CodeOption[] | null
  sample_threshold: number
}

interface Page<T> { items: T[]; page: number; page_size: number; total: number }
export interface JobOptionItem { job_title: string; label: string; total_records: number }
export type JobOptionsResponse = Page<JobOptionItem>
export interface OverviewResponse {
  total_records: number
  company_count: number
  job_count: number
  salary_valid_count: number
  salary_median: number | null
}

export interface SalaryQuantiles {
  min: number | null
  q1: number | null
  median: number | null
  q3: number | null
  max: number | null
}
export interface RegionStats {
  city: string
  total_records: number
  company_count: number
  salary_valid_count: number
  salary: SalaryQuantiles | null
  small_sample: boolean
}
export interface RegionsResponse { items: RegionStats[] }
export interface SimilarRegionItem { city: string; similarity: number; total_records: number }
export interface SimilarRegionsResponse {
  city: string
  items: SimilarRegionItem[]
  method: string
  analysis_version: string
}

export interface ShareItem { value: string | null; count: number; share: number }
export interface Distribution { denominator: number; items: ShareItem[] }
export interface SalarySummary extends SalaryQuantiles { valid_count: number }
export type ProfileDistributions = Record<'city' | 'company_type' | 'education' | 'experience', Distribution>
export interface JobProfileResponse extends JobOptionItem {
  salary: SalarySummary | null
  distributions: ProfileDistributions
}

export interface DistanceComponent {
  left: string
  right: string
  industry: number | null
  region: number | null
  education: number | null
  experience: number | null
  salary: number | null
  total: number
}
export interface DistanceMethod {
  name: string
  version: string
  dimensions: string[]
  weights: Record<string, number>
  salary_reference: Record<string, number>
  reference_scope: string
  min_salary_samples: number
}
export interface JobDistanceResponse {
  job_titles: string[]
  matrix: (number | null)[][]
  components: DistanceComponent[]
  method: DistanceMethod
  analysis_version: string
}

export type SalaryStatus = 'valid_range' | 'missing' | 'unparsed' | 'invalid_range' | 'unsupported_unit' | 'one_sided'
export type SalaryUnit = 'K' | 'other' | null
export interface RecordItem {
  record_id: string
  source_row: number
  job_title: string | null
  city: string | null
  experience: string | null
  education: string | null
  company: string | null
  company_type: string | null
  salary_raw: string | null
  salary_lower: number | null
  salary_upper: number | null
  salary_mid: number | null
  salary_unit: SalaryUnit
  pay_months: number | null
  salary_status: SalaryStatus
  is_extra_duplicate: boolean
}
export type RecordsResponse = Page<RecordItem>
