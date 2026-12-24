// 以同一份 Vue 源码生成可直接用浏览器打开的模拟试用页，不经过后端。
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { build } from 'vite'

process.env.VITE_API_MODE = 'mock'
process.env.VITE_API_BASE = '/api/v1'
const { output } = await build({
  mode: 'offline',
  build: {
    write: false,
    cssCodeSplit: false,
    modulePreload: false,
    rollupOptions: { input: 'src/main.ts', output: { inlineDynamicImports: true } },
  },
})
const script = output.find(entry => entry.type === 'chunk' && entry.isEntry)
const style = output.find(entry => entry.type === 'asset' && entry.fileName.endsWith('.css'))
if (!script || !style || output.length !== 2) throw new Error('离线版需要单一脚本与样式文件。')
const template = await readFile('index.html', 'utf8')
const html = template.replace('<title>', '<title>模拟试用 · ')
  .replace('</head>', () => '<style>' + style.source + '</style></head>')
  .replace('<script type="module" src="/src/main.ts"></script>', () =>
    '<script type="module">' + script.code.replaceAll(/<\/script/gi, '<\\/script') + '</script>')
await mkdir('dist', { recursive: true })
await writeFile('dist/模拟试用.html', html)
console.log('已生成 dist/模拟试用.html，前三页为模拟数据，分析发现为 clean-v1 固定案例')
