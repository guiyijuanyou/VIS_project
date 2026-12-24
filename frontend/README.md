# 招聘数据可视分析前端

Vue 3、Pinia、TypeScript 与 ECharts。C 的工作范围是 `frontend/` 和 `docs/design/`。本次供模拟试用，默认不会请求后端。

## 本地运行

在项目根目录使用 Node.js 22。首次安装按锁文件执行 `npm ci`。

```powershell
Set-Location frontend
npm ci
npm run dev
```

访问 [本地开发页](http://127.0.0.1:5173/)。三页共享“分析条件”。清除筛选会保留比较对象，重新载入页面会清除全部状态。

## 构建和离线试用

```powershell
npm run build
npm run demo:mock
```

第一条先执行 `vue-tsc --noEmit` 再由 Vite 打包。第二条把同一份前端及模拟记录打包为 `dist/模拟试用.html`，可直接双击，无需联网。`dist` 是临时构建目录，重新构建会清空，请最后生成离线版。离线版始终使用前端模拟，不用于答辩验收。

## 接口切换

| 页头 | 启动配置 | 适用范围 |
|---|---|---|
| 前端模拟 · mock-v1 | 默认 `VITE_API_MODE=mock` | 2,004 条确定性记录，支持实际切换筛选和翻页 |
| 后端模拟 · mock-v1 | 前端 `real`，未导入数据时后端 `APP_ALLOW_MOCK=1` | 主线固定样例，仅验证协议和状态 |
| 后端数据 · clean-v1 | 前端 `real`，后端 `APP_ALLOW_MOCK=0`，H3 数据就绪 | 筛选和来源行核对。算法另查 `analysis-v1` |

按[项目说明](../README.md)在独立终端启动后端。在 `frontend` 执行下面的命令，改动环境变量后需要重启 Vite。请保持 `VITE_API_BASE=/api/v1`，默认代理目标为 `http://127.0.0.1:8000`。

```powershell
$env:VITE_API_MODE = 'real'
npm run dev
# 需要返回前端模拟时，停止开发服务器后重新启动
$env:VITE_API_MODE = 'mock'
npm run dev
```

缺数据、请求失败或响应与当前版本及筛选不符时显示错误和重试入口。后端模拟有单独标识。前端不会在请求失败时自动改用本地样例。

## 浏览器回归

测试使用开发依赖 `playwright-core` 和本机 Chrome，无需另装浏览器。可设置 `$env:UI_BROWSER='msedge'` 改用 Edge。每条命令单独运行，测试临时启动 Vite 并在结束时关闭。后端类测试要求目标服务已启动，可通过 `$env:VITE_PROXY_TARGET` 指定地址。

```powershell
npm run test:ui                       # 本地模拟和全量模拟分页断言
npm run test:ui -- --offline           # 先生成离线页，浏览器断网运行
npm run test:ui -- --screenshots       # 重拍 docs/design/screenshots/mock-*.png
npm run test:ui -- --backend           # 仅适用主线固定样例服务
npm run test:ui -- --unready           # 仅适用缺数据并关闭模拟的服务
```

若已取得 A 的 H1 文件，可在后端模拟服务上运行 `npm run test:ui -- --backend --h1=../data/processed/clean-v1/sample_records.json`。脚本只在测试浏览器内替换明细响应，校验行号与原始值，原文件不变。该步骤不验证数据库导入。

[交接记录](../docs/design/c_handoff.md) · [操作与复测步骤](../docs/design/interaction_flow.md) · [试用任务和前后对照](../docs/design/usability_notes.md) · [v1 对接说明](../docs/design/request_contract_notes.md)
