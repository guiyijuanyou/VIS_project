# C 交接记录 · 前端模拟试用

2026-12-24 ｜ C 陶嘉义 → D 赵梓迪复测，A 廖杰复核口径，B 周士博对接接口。接收人确认日期待填。本次完成前端模拟试用及交接准备，H3、H4、H5 保持待验收。

**先试用**　双击离线包中的 `模拟试用.html`。在源码目录可用 `npm run demo:mock` 重新生成 `frontend/dist/模拟试用.html`。无需登录或启动后端。见[试用任务与截图](usability_notes.md)、[操作与复测](interaction_flow.md)、[两分钟彩排](demo_script.md)。

## 本次交付

| 项目 | 已完成 | 后续条件 |
|---|---|---|
| C1 三页交互 | 地区散点及计数比较、全局相似地区、四维职位画像、报价五数概括、可反序矩阵、明细和来源行详情。已检查加载、错误、空结果、小样本、无有效报价 | CC-001 尚未确认，地区比较明确提示行业占比缺失 |
| C2 数据与接口 | 按 v1 更新 8 个接口。完成 H1 样例核对、FastAPI 模拟联调和关闭模拟的失败验证 | 待 B 交接 H3 及 A、D、B 交接 H4，再按 AC-01～12 复测 |
| C3 可用性 | 浏览器自测，保存 3 张旧版和 5 张新版截图，附 3 个试用任务和问题对照 | 尚未收集同学反馈，不以浏览器用例代替真人试用 |
| C4 交付 | 模拟和后端请求两种配置构建通过，附单文件离线版、操作说明、回归脚本及彩排稿 | A 确认数值后再整理真实截图和录屏，本包无正式演示视频 |

## 版本与校验

- 主线基点 `22d4d8e`，本地分支 `feat/ui-v1-handoff`，前端实现提交 `696201cbecf3937039d657d460adce7ac3cfc17f`。`git rev-parse 696201c:frontend/src` 应得 `cf7e68d020c92680a0febf9a965657ab5b08d555`。文档提交号可用 `git log -1 --format=%H -- docs/design/c_handoff.md` 查询。
- 接口 schema `1.0`。前端模拟和后端固定样例的数据与算法版本均为 `mock-v1`，两套模拟的数值不同。H1 仅核对 `clean-v1` 样例，未加载全量或真实算法。
- [前端运行及测试](../../frontend/README.md) · [v1 对接说明](request_contract_notes.md) · [截图 SHA-256](screenshots/SHA256SUMS)。离线文件本次 SHA-256 为 `1c6b9523317b335dab66fe58723cac007168cc4561b0be0861e8f480c4585656`。可用 `Get-FileHash -Algorithm SHA256 -LiteralPath .\模拟试用.html` 核实本次导出，重新生成后以新产物为准。

## H1 样例核对

使用 A 的 [数据分支文件](https://github.com/guiyijuanyou/VIS_project/blob/24817674ee6f1c10f141de1f04aa7e87ed058d00/data/processed/clean-v1/sample_records.json)，提交 `2481767`。本次下载文件的 SHA-256 为 `7307fada037156a18fc31a692526eee82e28aaeb763ea6859156e34dd26d4391`。本地 `data/JobWanted.xlsx` 的 SHA-256 为 `d788b7153922659c92742b45e042eb1208c8184cd02bece3a201f50faf244e2b`，与 A 的清单一致。

- 50 条均具备 16 个字段，记录 ID 与来源行各自唯一。用 `source_row` 对照 Excel 的 `second_data` 工作表，职位、地区、报价原串、经验、学历、企业、行业共 350 个值一致，保留原码大小写。
- 43 条有效 K 报价，中点均等于上下界均值。其余 7 条由其他单位 3 条、未解析 3 条、单边 1 条组成，中点均为 null。缺失与无效区间另用前端模拟覆盖。
- 样例文件为抽样顺序。隔离测试仅在浏览器中将明细按来源行排序后组装为 v1 响应，逐页对照 20、20、10 行。第 2 行 `5-6K`，中点 5.5 K。第 16 行 `15-20元/时`、第 34 行“面议”、第 383250 行 `6K以上` 均保留原串与对应状态。此项不验证导入器或真实接口。

## 实测环境和命令

Windows，Node.js 22.22.0，npm 10.9.4，Vite 5.4.21，Playwright Core 1.56.1，Chrome 159.0.8154.113。后端仅为结构联调，使用本机 Python 3.13.0、FastAPI 0.143.0、Uvicorn 0.35.0 和 Pydantic 2.11.7，未核验 README 要求的 Python 3.12 锁定环境。干净环境复现由 D 另记。

| 在 frontend 执行 | 本轮结果 |
|---|---|
| `npm run build` | 类型检查和默认模拟构建通过 |
| `$env:VITE_API_MODE='real'` 后执行 `npm run build -- --outDir .tmp/real` | 构建通过，产物没有本地模拟处理模块 |
| `npm run test:ui -- --screenshots` | 通过模拟交互、四个维度、矩阵反转、全局基线、快速切换和来源行。102 页检查包含越界页，前 101 页合计 2,004 条，顺序连续。三页在 390、820、1080 和 1440 像素宽度核对 |
| `npm run demo:mock` 后执行 `npm run test:ui -- --offline` | Chrome 断网时三页流程通过，无 API 请求 |
| `npm run test:ui -- --backend --h1=.tmp/h1.json` | 8 个接口通过固定样例结构联调，覆盖重复键、404、422、空页、条件回显错误与重试。H1 表格隔离测试通过 |
| `npm run test:ui -- --unready` | 缺数据且关闭模拟时两次返回 503，显示请求编号，没有回落 |

后端联调以项目根目录运行 `python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 18117`。先分别设置 `$env:APP_ALLOW_MOCK='1'` 或 `'0'` 后启动，对应测试前端终端设置 `$env:VITE_PROXY_TARGET='http://127.0.0.1:18117'`。`.tmp/h1.json` 是本机只读使用的样例副本，复测可换成 A 提供的文件路径。代码保留在本地分支，未向远程推送。

## 接收人待确认

D 按[复测步骤](interaction_flow.md)独立走查，记录环境、输入和结果。B 公布真实地址和已通过的接口清单后，C 核对条件回显、空值、分页与来源行。H4 就绪后再核对候选顺序、样本、分量和全局基线。A 确认数值及展示措辞后开始真实录制。
