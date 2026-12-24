import type { RecordItem } from '../api/types'
import fixture from '../../../contracts/v1/examples/meta.json'

/** SIMULATED · 仅在前端 mock 模式生成，用于验证筛选、翻页与状态切换。 */
const codes = (prefix: string, size: number) =>
  Array.from({ length: size }, (_, i) => prefix + String(i + 1).padStart(3, '0'))
const cities = ['F047', 'P949', 'A123', 'B456', 'C789', ...codes('R', 24)]
const jobs = codes('J', 26)
const industries = ['I01', 'I02', 'I03', 'I04', 'I05', 'I06', 'I07', 'I08']
const educations = ['ED', 'GI', 'MD']
const experiences = ['EX1', 'EX2', 'EX3', 'EX4']
const options = (values: string[]) => values.map(value => ({ value, label: value }))

// 使用共享的字段说明、候选列表和样本阈值，筛选选项与本地生成的记录匹配。
export const metadata = {
  ...fixture.data,
  filter_options: {
    city: options(cities),
    company_type: options(industries),
    education: options([...educations, 'Gi']),
    experience: options(experiences),
  },
}

type Quote = Pick<RecordItem, 'salary_raw' | 'salary_status' | 'salary_unit' | 'salary_lower' | 'salary_upper' | 'salary_mid' | 'pay_months'>
const unavailable: Quote = {
  salary_raw: null, salary_status: 'missing', salary_unit: null,
  salary_lower: null, salary_upper: null, salary_mid: null, pay_months: null,
}
const examples: Quote[] = [
  unavailable,
  { ...unavailable, salary_raw: '面议', salary_status: 'unparsed' },
  { ...unavailable, salary_raw: '9-5K', salary_status: 'invalid_range', salary_unit: 'K' },
  { ...unavailable, salary_raw: '200-300元/天', salary_status: 'unsupported_unit', salary_unit: 'other' },
  { ...unavailable, salary_raw: '8K以上', salary_status: 'one_sided', salary_unit: 'K', salary_lower: 8 },
]

function quote(lower: number, upper: number, months: number | null): Quote {
  return {
    salary_raw: `${lower}-${upper}K${months ? '·' + months + '薪' : ''}`,
    salary_status: 'valid_range', salary_unit: 'K',
    salary_lower: lower, salary_upper: upper, salary_mid: (lower + upper) / 2, pay_months: months,
  }
}

function generate(): RecordItem[] {
  // 固定种子保证跨次运行可核对同一条模拟来源行。最后一页保留 4 条（每页 20 条）。
  let seed = 20241118
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0
    return seed / 4294967296
  }
  const pick = <T>(list: T[]) => list[Math.floor(random() * list.length)]
  const weights = cities.map((_, i) => [200, 170, 120, 90, 15][i] ?? (14 + (i * 47) % 110))
  const pool = cities.flatMap((city, i) => Array<string>(weights[i]).fill(city))
  const rows: RecordItem[] = []
  for (let i = 0; i < 2004; i++) {
    const id = { source_row: i + 2, record_id: `mock-v1:simulated:${i + 2}` }
    if (i && i % 97 === 0) {
      rows.push({ ...rows[i - 1], ...id, is_extra_duplicate: true })
      continue
    }
    const city = pick(pool)
    const cityIndex = cities.indexOf(city)
    const jobIndex = Math.floor(random() ** 2 * jobs.length)
    const education = i % 156 === 10 ? 'Gi' : pick(educations)
    const industry = random() < 0.33 ? industries[cityIndex % industries.length] : pick(industries)
    const lower = 3 + cityIndex % 7 + jobIndex % 6 + Math.floor(random() * 8)
    const salary = city === 'R005' || education === 'Gi' || random() < 0.12
      ? pick(examples)
      : quote(lower, lower + 1 + Math.floor(random() * 9), random() < 0.15 ? 13 : null)
    rows.push({
      ...id, ...salary, city, job_title: jobs[jobIndex], education,
      company: 'C' + String(1 + Math.floor(random() * 280)).padStart(3, '0'),
      company_type: industry, experience: i % 29 ? pick(experiences) : null,
      is_extra_duplicate: false,
    })
  }
  return rows
}

export const records = generate()
