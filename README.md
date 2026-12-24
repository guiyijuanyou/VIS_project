# 职位画像与城市就业机会可视分析系统

基于 ChinaVis 2024 虚拟招聘数据（430,664 条）的可视分析系统。**地区、职位、学历、经验、行业均以代码展示**，数据中没有真实名称、技能、发布时间与经纬度，因此系统不提供地理地图、时间趋势与适岗推荐。

## 四人分工与剩余工作

[查看四人分工 V5、个人任务清单和 12 项验收标准](docs/可视化技术项目分工_V5_四人版.md)

当前最先要打通的是清洗数据到真实接口的链路。周士博负责基础查询，赵梓迪负责算法结果接入和集成验收，两条线可并行开发。廖杰提供数据和核验依据，陶嘉义按接口就绪顺序联调三页。

### 当前进度

本分支已整合主线 `22d4d8e` 的前后端框架和数据分析成果。请先读[数据交接清单](docs/analysis/delivery.md)，可直接使用[清洗数据与算法结果](data/processed/README.md)，无需重新生成。

| 模块 | 已有成果 | 尚未验收 |
|---|---|---|
| 数据与分析 | 已提交 430,664 条清洗记录、20 个候选职位、190 对距离、371 个地区的相似排名、三个案例和五题报告。数据侧 23 项测试通过 | 100 条人工抽检、同伴复算、真实页面核对 |
| 后端 | 已实现 `import_data.py`（clean-v1 导入自检）与元信息、选项、概览、地区、画像、明细分页的真实查询 | `/jobs/distance`、`/regions/similar` 真实取数待 D 的算法服务；H3 联调与 D 复测 |
| 前端 | 主线已有三页、筛选联动、图表、明细和模拟/真实模式切换 | 真实数据联调、使用测试、最终截图与演示 |

### 每个人负责交什么

| 成员 | 现在可以开始 | 后续交付与验收 |
|---|---|---|
| A · 廖杰，数据分析 | 协助 B、D 验证已提交的样例、清洗表与算法结果。按来源行逐条复核 `manual_review_100.csv`，记录判断及理由 | 向 B、D 提供 `reference_checks.json` 和 `case_checks.json`，核对真实页面与三个案例。完成报告的数据、方法、发现及局限章节 |
| B · 周士博，基础后端 | 完成导入与校验，接通元信息、选项、概览、地区统计、职位画像和明细分页。统一依赖，补齐清洗所需的 `jsonschema` | 对照 10 条明细和 5 组统计，独立复算一组职位距离和一组地区相似度。维护 API 契约、公共路由与启动说明，提供 H3 服务 |
| C · 陶嘉义，前端与展示 | 用模拟数据完善三页的空值、错误、快速筛选和全局基线提示，准备验收操作步骤与试用任务 | H3 后联调基础图表与明细，H4 后联调距离矩阵和相似地区。记录用户试用及修改前后对照，数值确认后交付截图、演示视频和交互说明 |
| D · 赵梓迪，算法接口与集成验收 | 在独立服务模块读取算法清单、距离矩阵与相似列表，校验版本、候选和输入哈希。用共享样例编写正常、非法参数、缺失文件测试 | 交付两个算法接口的真实取数实现及测试。汇总 12 项集成用例，记录预期、实际、问题负责人和复测结果，最后在干净环境验证交付包并整理运行记录 |

### 协作边界

- **数据交接**。A 维护 `scripts/`、`config/cleaning_rules.json`、`tests/data/` 和数据说明。B、D 使用同一份 clean-v1 和 analysis-v1，先核对清单与文件哈希。数据分支的入口是 `docs/analysis/delivery.md`，分析报告在 `docs/analysis/question_mapping.md`。
- **后端分工**。D 新建 `backend/app/services/analysis.py` 和 `tests/api/test_analysis.py`，负责按请求顺序截取职位子矩阵、返回分量以及排除目标地区并按 limit 截取相似列表。B 维护 `repository.py` 和路由，将 `/api/v1/jobs/distance`、`/api/v1/regions/similar` 委托给 D 的模块，并在 `/meta` 提供候选。算法公式和阈值由 A 维护。
- **验收记录**。B 维护 `contracts/v1/acceptance_cases.json`，A 给出预期数值，C 提供操作步骤，D 将执行结果写入 `docs/validation/api_checks.md`。计数精确相等，分位数和距离用未舍入结果比较，绝对误差不超过 1e-8。D 负责跟踪复测，具体缺陷由对应模块负责人修复。
- **最终交付**。四人各写自己的报告章节。A 汇总五题证据，B 提供服务启动与依赖说明，C 提供界面和演示材料，D 将复现步骤、验证记录与交付清单整理到 `deliverables/`。

### 联调顺序与完成条件

1. **H1 / H2 数据交接**。A 先交样例与全量数据，B 验证导入、记录数、明细与筛选统计。D 同时用样例开发算法读取和测试，C 可继续模拟试用。
2. **H3 基础接口**。B 提供启动命令和已通过的真实接口清单。C 验证筛选、分页、空结果和无有效报价，D 对照数据基准记录差异。
3. **H4 算法接口**。A 提供算法文件后 D 即可接入，B 完成路由接线与复算。C 验证普通筛选不改变全局结果。示例检查为 F047 最相似地区 K115，得分约 0.85473。
4. **H5 页面与交付**。H3、H4 通过后，A 核对案例，C 完成真实页面截图，D 关闭模拟模式重新启动并复测全部用例。未通过的项目保留失败记录和负责人，不能以模拟截图代替。

## 环境要求

| 项 | 版本 | 说明 |
|---|---|---|
| Python | **3.12** | 3.13/3.14 上 pandas、pyarrow、duckdb 的轮子尚不稳定，不要用 |
| Node.js | 22 LTS | 前端由 C 维护 |

## 后端启动

```powershell
Set-Location D:\VIS_project

# 1) 建虚拟环境（用 3.12 解释器；本机路径示例）
py -3.12 -m venv .venv
# 若 py -3.12 找不到，可直接指定解释器：
# "C:\Users\<you>\AppData\Roaming\uv\python\cpython-3.12.13-windows-x86_64-none\python.exe" -m venv .venv

# 2) 安装依赖
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3) 构建数据库并自检（读 clean-v1，生成 backend/data/vis.duckdb，约 3 秒）
.\.venv\Scripts\python.exe backend\scripts\import_data.py

# 4) 启动服务
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

`import_data.py` 会核对 manifest 与 parquet 哈希、跑 jsonschema、校验主键/行数/重复标记/空值/版本，并抽查 10 条明细与 5 组统计；失败时非零退出且不留半个库。数据库被 `.gitignore` 排除，换机器重跑即可；需要并存多份库时用 `--db` 或环境变量 `VIS_DB_PATH`。

服务启动时会校验数据库与当前 manifest 的版本/哈希以及 `job_counts` 表；A 更新 `clean-v1` 后必须重跑 `import_data.py`，否则启动直接报错，不会拿旧库对外服务。重建数据库前请先停止占用它的服务。

启动后：

- 健康检查 <http://127.0.0.1:8000/api/v1/health> → `{"status":"ok","api_version":"1.0"}`
- 交互文档 <http://127.0.0.1:8000/docs>
- OpenAPI <http://127.0.0.1:8000/openapi.json>

## 前端启动

```powershell
Set-Location D:\VIS_project\frontend
npm ci
npm run dev   # 固定 5173，/api 代理到 127.0.0.1:8000
```

## 模拟数据与真实数据

下表说明主线后端目前的取数行为。前端本地模拟与后端模拟是两个独立开关。

| 场景 | 条件 | `data_version` |
|---|---|---|
| 结构联调 | 未建库，且 `APP_ALLOW_MOCK=1`（默认） | `mock-v1` |
| 真实查询 | 已运行 `import_data.py`，`backend/data/vis.duckdb` 与 manifest 可读 | `clean-v1` |
| 缺数据 | 未建库，且 `APP_ALLOW_MOCK=0` | 503 `DATA_NOT_READY` |

```powershell
# 答辩与最终验收：必须关掉模拟，缺失数据要暴露成 503 而不是假装有数
$env:APP_ALLOW_MOCK="0"
```

启动前在前端 `frontend/.env.local` 设置 `VITE_API_MODE=mock|real`，选择其中一个值。后端环境变量也需在启动服务前设置。前端 real 模式请求失败时直接报错，不会退回模拟结果。

## 接口契约

- 契约正文：[`docs/api/contract.md`](docs/api/contract.md)（v1，H0 冻结）
- 算法服务约定（B↔D）：[`docs/api/analysis_service.md`](docs/api/analysis_service.md)
- H3 基础接口交接：[`docs/api/h3_handoff.md`](docs/api/h3_handoff.md)
- OpenAPI 快照：[`docs/api/openapi.json`](docs/api/openapi.json)
- 模拟响应：[`contracts/v1/examples/`](contracts/v1/examples)
- 集成用例：[`contracts/v1/acceptance_cases.json`](contracts/v1/acceptance_cases.json)

所有路径以 `/api/v1/` 开头，全部 GET，字段 `snake_case`，响应统一套 `{schema_version, data_version, meta, data}` 外壳（`health` 除外）。

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest
```

覆盖：外壳结构、422/404 统一错误格式、分页边界、全局基线作用域、14 个模拟样例与 Pydantic 模型的一致性，以及 clean-v1 真实查询（逐条核对 `reference_checks.json` 与 V5 验收数字）。真实查询测试会在临时目录建库，不依赖本机已有的 `vis.duckdb`。

## 已知限制（不是缺陷）

1. **算法接口未接入**：`/jobs/distance`、`/regions/similar` 在真实模式下返回 503 `DATA_NOT_READY`，等 D 的 `analysis.py` 与 B3 路由接线；`/meta` 已返回真实 `analysis_version` 与 20 个候选职位。
2. `/regions` 暂不提供地区行业结构，C03 的行业占比比较需要先确认 CC-001（见契约第 12 节）。
3. `distance` 与 `similar` 是**全局基线**，不随页面筛选重算，接口会在 `meta.scope` 与文案里标明。

## 分支约定

`main` 只放可运行版本。开发用 `feat/data-*`（A）、`feat/api-*`（B）、`feat/ui-*`（C）、`feat/analysis-api-*` 或 `feat/validation-*`（D），提交信息用约定式：`<type>(<scope>): <简述>`。
