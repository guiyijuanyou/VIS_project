// 从 frontend 运行 npm run test:ui。只启动临时前端，不修改 .env 文件。
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { pathToFileURL } from 'node:url'
import { chromium } from 'playwright-core'
import { createServer } from 'vite'

const args = process.argv.slice(2)
const offline = args.includes('--offline')
const backend = args.includes('--backend')
const unready = args.includes('--unready')
const sample = args.find(s => s.startsWith('--h1='))?.slice(5)
const capture = args.includes('--screenshots')
assert(!(offline && (backend || unready)), '离线版只支持前端模拟')
assert(!sample || backend, 'H1 样例测试须指定 --backend')
assert(!(backend && unready), '请分别测试两种后端模式')
assert(!(capture && (backend || unready)), '只自动保存前端模拟截图')
process.env.VITE_API_MODE = backend || unready ? 'real' : 'mock'
process.env.VITE_API_BASE = '/api/v1'

const server = offline ? null : await createServer({ server: { host: '127.0.0.1', port: 5198 }, logLevel: 'error' })
let browser
try {
  await server?.listen()
  browser = await chromium.launch({ channel: process.env.UI_BROWSER || 'chrome' })
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  page.setDefaultTimeout(8000)
  const errors = []
  const requests = []
  page.on('pageerror', e => errors.push(e.message))
  page.on('request', req => {
    const url = new URL(req.url())
    if (url.pathname.startsWith('/api/v1/')) requests.push(url)
  })
  const $ = selector => page.locator(selector)
  const has = text => page.getByText(text, { exact: false }).first().waitFor()
  const button = name => page.getByRole('button', { name, exact: true })
  const click = name => button(name).click()
  const change = (field, value) => $('#filter-' + field).selectOption(value)
  const compare = city => page.getByLabel('选择比较地区').selectOption(city)
  const navigate = name => page.getByRole('link', { name, exact: true }).click()
  const metric = async (index, expected) => {
    const field = $('.metric__value').nth(index)
    await field.waitFor()
    assert.equal((await field.innerText()).trim(), expected)
  }
  const shot = async name => {
    if (!capture) return
    await page.mouse.move(1, 1)
    await page.evaluate(() => window.scrollTo(0, 0))
    await page.screenshot({ path: '../docs/design/screenshots/mock-' + name + '.png', fullPage: true })
  }
  const mobile = async () => {
    const desktop = page.viewportSize()
    for (const width of [320, 390, 820, 1080]) {
      await page.setViewportSize({ width, height: 844 })
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), '页面横向溢出 ' + width + 'px')
      if (width <= 390 && await $('.region-table').count()) {
        assert(await $('.region-table').evaluate(table => table.scrollWidth <= table.clientWidth), '地区比较被截断')
      }
      if (width <= 390 && await $('.records').count()) {
        const drift = await $('.records').evaluate(table => {
          const rowNumber = table.querySelector('tbody td')
          const left = rowNumber.getBoundingClientRect().left
          table.scrollLeft = table.scrollWidth
          const distance = rowNumber.getBoundingClientRect().left - left
          table.scrollLeft = 0
          return distance
        })
        assert.ok(Math.abs(drift) < 1, '横向滚动时来源行号应保持可见')
      }
    }
    await page.setViewportSize(desktop)
  }
  const jump = async n => {
    await page.getByLabel('目标页码').fill(String(n))
    await click('跳转')
    await has('第 ' + n + ' /')
  }
  const compareJobs = async () => {
    await click('比较 J001')
    await click('比较 J002')
    await $('.matrix__cell').first().waitFor()
    const before = await $('.matrix__cell').first().getAttribute('title')
    assert.equal(before, await $('.matrix__cell').last().getAttribute('title'))
    await $('.matrix__cell').last().click()
    assert.equal(await $('.matrix__components li').count(), 5)
    const parts = await $('.matrix__components').innerText()
    await click('反转顺序')
    await $('.matrix thead th[title="J002"]').waitFor()
    assert.deepEqual(await $('.matrix thead th[title]').allTextContents(), ['J002', 'J001'])
    assert.deepEqual(await $('.matrix tbody td span').allTextContents(), ['0', '0'])
    assert.equal(await $('.matrix__components').innerText(), parts)
    assert.equal(await $('.matrix__cell').first().getAttribute('title'), before)
    assert(Math.abs(Number(before) - (backend ? 0.42 : 0.1462893503466183)) < 1e-8)
    console.log('矩阵对称、零对角、反序与分量通过', before)
  }
  const checkRow = async (n, raw, status) => {
    await click('查看来源行 ' + n)
    const dialog = $('dialog[open]')
    assert.equal(await dialog.locator('dd').count(), 16)
    assert.ok((await dialog.innerText()).includes(raw))
    assert.ok((await dialog.innerText()).includes(status))
    if (n === 22 && capture) await page.screenshot({ path: '../docs/design/screenshots/mock-row.png' })
    await click('关闭')
  }

  if (offline) await page.context().setOffline(true)
  await page.goto(offline ? pathToFileURL('dist/模拟试用.html').href : server.resolvedUrls.local[0])
  if (unready) {
    await has('503 · DATA_NOT_READY')
    await click('重试')
    await has('503 · DATA_NOT_READY')
    assert.equal(await $('.overview').count(), 0)
    assert.equal(await page.getByText(/mock-v1/).count(), 0)
    assert.match(await $('.error').innerText(), /req-/)
    console.log('缺数据时 503、请求编号及重试通过，未回落模拟')
  } else if (backend) {
    await has('后端模拟 · mock-v1')
    await metric(0, '1,015')
    const invalid = await page.request.get(new URL('/api/v1/overview?salary_min=20&salary_max=10', page.url()).href)
    assert.equal(invalid.status(), 422)
    const { error } = await invalid.json()
    assert.equal(error.code, 'INVALID_QUERY')
    assert.ok(error.request_id && Array.isArray(error.details))
    // 制造一次回显错误，验证错误态不显示旧计数，重试后能恢复。
    await page.route('**/api/v1/overview?*', async route => {
      const json = await (await route.fetch()).json()
      json.meta.filters.city = ['wrong']
      await route.fulfill({ json })
    }, { times: 1 })
    await change('city', 'F047')
    await has('INVALID_RESPONSE')
    assert.equal(await $('.overview').count(), 0)
    await click('重试')
    await metric(0, '1,015')
    await click('清除筛选')
    await metric(0, '1,015')
    console.log('后端 422 错误格式、筛选回显不一致与重试恢复通过')
    await compare('F047')
    await has('F047 的相似地区')
    await change('city', 'F047')
    await change('city', 'P949')
    await change('company_type', 'I01')
    await $('.overview').waitFor()
    await $('.scatter-canvas canvas').first().waitFor()
    const last = path => requests.filter(url => url.pathname.endsWith(path)).at(-1).searchParams
    assert.deepEqual(last('/overview').getAll('city'), ['F047', 'P949'])
    assert.equal(last('/overview').get('company_type'), 'I01')
    assert.equal(last('/regions/similar').toString(), 'city=F047&limit=5')
    assert.equal(requests.filter(url => url.pathname.endsWith('/regions/similar')).length, 1)
    await navigate('职位画像与差异')
    await has('有效样本 380 条')
    await compareJobs()
    await change('education', 'GI')
    await has('有效样本 380 条')
    assert.deepEqual(last('/jobs/profile').getAll('job_title'), ['J001'])
    assert.equal(last('/jobs/profile').get('education'), 'GI')
    assert.equal(last('/jobs/distance').toString(), 'job_title=J002&job_title=J001')
    assert.equal(requests.filter(url => url.pathname.endsWith('/jobs/distance')).length, 2)
    await click('比较 J004')
    await has('404 · NOT_FOUND')
    await click('比较 J004')
    await $('.matrix').waitFor()
    await click('清除筛选')
    await navigate('条件比较与证据')
    await checkRow(2, '5-6K', 'valid_range')
    await click('下一页')
    await has('本页没有明细')
    assert.equal(last('/records').toString(), 'page=2&page_size=20')
    await jump(51)
    assert.equal(await $('.records tbody tr').count(), 15)
    console.log('FastAPI 后端模拟的 8 个接口、重复键、全局请求隔离、404 和空页恢复通过')

    if (sample) {
      // 仅替换隔离测试中的明细响应。样例顺序与 /records 排序不同，保留原文件。
      const records = JSON.parse(await readFile(sample, 'utf8')).sort((a, b) => a.source_row - b.source_row)
      assert.equal(records.length, 50)
      const fixture = JSON.parse(await readFile('../contracts/v1/examples/records.page1.json', 'utf8'))
      await page.route('**/api/v1/records?*', route => {
        const page = Number(new URL(route.request().url()).searchParams.get('page'))
        const items = records.slice((page - 1) * 20, page * 20)
        return route.fulfill({ json: { ...fixture, data: { items, page, page_size: 20, total: records.length } } })
      })
      await jump(1)
      for (let index = 0; index < 3; index++) {
        if (index) await click('下一页')
        await has('第 ' + (index + 1) + ' / 3 页')
        const visible = await $('.records .row-link').allTextContents()
        assert.deepEqual(visible.map(Number), records.slice(index * 20, index * 20 + 20).map(item => item.source_row))
        if (!index) {
          await checkRow(2, '5-6K', 'valid_range')
          await checkRow(16, '15-20元/时', 'unsupported_unit')
        }
        if (index === 1) await checkRow(34, '面议', 'unparsed')
        if (index === 2) await checkRow(383250, '6K以上', 'one_sided')
      }
      console.log('H1 隔离渲染通过，50 条样例分 20/20/10 行，核对 4 种解析状态')
    }
  } else {
    if (!offline) {
      const { mockGet } = await server.ssrLoadModule('/src/mock/handlers.ts')
      const empty = await mockGet('/overview', { city: ['__unknown__'] })
      assert.equal(empty.data.total_records, 0)
      assert.equal(empty.data.salary_median, null)
      await assert.rejects(mockGet('/overview', { salary_min: 20, salary_max: 10 }), /INVALID_QUERY/)
      await assert.rejects(mockGet('/jobs/distance', { job_title: ['J001', 'J002'], city: ['F047'] }), /INVALID_QUERY/)
      const pages = await Promise.all(Array.from({ length: 102 }, (_, i) =>
        mockGet('/records', { page: i + 1, page_size: 20 })))
      assert.ok(pages.every(result => result.data.total === 2004))
      const rows = pages.flatMap(result => result.data.items)
      assert.deepEqual(rows.map(row => row.source_row), Array.from({ length: 2004 }, (_, i) => i + 2))
      assert.equal(new Set(rows.map(row => row.salary_status)).size, 6)
      assert.equal(pages.at(-1).data.items.length, 0)
      console.log('模拟查询未知代码、非法范围、全局参数限制、六种状态及 102 页顺序通过')
    }
    await has('前端模拟 · mock-v1')
    await metric(0, '2,004')
    await metric(3, '1,711')
    await $('.scatter-canvas canvas').first().waitFor()
    await compare('F047')
    await has('F047 的相似地区')
    await compare('P949')
    await compare('C789')
    await has('F047 的相似地区')
    assert.equal(await $('.similar__list li').count(), 5)
    const baseline = await $('.similar__list').innerText()
    assert.match(baseline, /^R004/)
    assert.ok(!baseline.includes('F047'))
    await shot('regions')
    await mobile()
    await change('city', 'F047')
    await change('education', 'GI')
    await metric(0, '58')
    await metric(3, '53')
    await metric(4, '10.5 K')
    assert.equal(await $('.similar__list').innerText(), baseline)
    await click('清除筛选')
    await change('city', 'F047')
    await change('city', 'P949')
    await change('company_type', 'I01')
    await metric(0, '76')
    await metric(3, '66')
    await click('清除筛选')
    await change('city', 'C789')
    await has('小样本 · 少于 30 条')
    await metric(0, '14')
    await click('清除筛选')
    await change('education', 'GI')
    await metric(0, '694')
    await click('清除筛选')
    await change('education', 'Gi')
    await metric(0, '13')
    await metric(3, '0')
    await has('这些地区均无有效报价')
    assert.equal(await $('.scatter-canvas').count(), 0)
    await shot('unquoted')
    await click('清除筛选')
    const low = page.getByLabel('最低报价')
    const high = page.getByLabel('最高报价')
    await low.fill('20')
    await high.fill('10')
    await has('最低报价不能大于最高报价')
    assert(await button('应用').isDisabled())
    await high.fill('')
    await low.fill('100')
    await click('应用')
    await has('没有匹配的地区记录')
    await metric(0, '0')
    await click('清除筛选')
    await low.fill('11.5')
    await high.fill('11.5')
    await click('应用')
    await metric(4, '11.5 K')
    await click('清除筛选')
    // 不等待中间结果，最后一次输入应生效。
    await change('education', 'Gi')
    await click('清除筛选')
    await change('education', 'GI')
    await metric(0, '694')
    await page.waitForTimeout(300)
    await metric(0, '694')
    assert.equal(await $('.similar__list').innerText(), baseline)
    console.log('地区比较、样本阈值、筛选、空结果、无有效报价、大小写和快速切换通过')

    await click('清除筛选')
    await navigate('职位画像与差异')
    await has('有效样本 312 条')
    await click('下一页')
    await has('第 2 / 3 页')
    const input = page.getByRole('searchbox')
    await input.fill('j001')
    await input.press('Enter')
    await has('没有匹配的职位')
    await input.fill('J001')
    await input.press('Enter')
    await page.getByRole('button', { name: /^查看 J001 画像/ }).click()
    for (const name of ['地区', '学历', '经验']) {
      await page.getByRole('tab', { name }).click()
      await has('分母 367 条')
      assert.equal((await $('.profile__row span:last-child').allTextContents()).reduce((n, text) => n + parseInt(text), 0), 367)
    }
    await has('未知')
    await page.getByRole('tab', { name: '行业' }).click()
    await compareJobs()
    await shot('jobs')
    await mobile()
    await change('city', 'R005')
    await has('无有效报价')
    await click('清除筛选')
    await change('education', 'GI')
    await $('.profile__stats').waitFor()
    const count = (await $('.profile__stats .metric__value').first().innerText()).split(/\s/)[0]
    await click('按此职位查明细')
    await has('共 ' + count + ' 条')
    assert.match(await $('.snapshot').innerText(), /职位 J001 · 学历 GI/)
    await click('清除筛选')
    await has('第 1 / 101 页')
    await click('下一页')
    await has('第 2 / 101 页')
    await checkRow(22, '10-13K', 'valid_range')
    await shot('evidence')
    await mobile()
    await jump(101)
    assert.deepEqual(await $('.records .row-link').allTextContents(), ['2002', '2003', '2004', '2005'])
    assert(await button('下一页').isDisabled())
    await change('education', 'Gi')
    await has('第 1 / 1 页')
    assert.equal(await $('.records tbody tr').count(), 13)
    console.log('画像四维、搜索、明细联动、来源行、末页、页码复位与三页响应式布局通过')
  }
  if (offline) assert.equal(requests.length, 0)
  assert.deepEqual(errors, [])
  console.log('Chrome', browser.version(), '前端模式', process.env.VITE_API_MODE, '无页面异常')
} finally {
  await browser?.close()
  await server?.close()
}
