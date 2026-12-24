# H3 基础接口交接（B → C、D）

日期：2026-12-24　负责人：周士博（B）
基线提交：`9eab674`（六个基础接口真实查询）+ `5896f2a`（算法适配层与独立复算）+ `9bc74a4`（启动自检与预聚合）

状态：**H3 基础接口可真实查询**；H4 算法接口等待 D 的 `backend/app/services/analysis.py`。

## 服务地址与启动

- 地址：`http://127.0.0.1:8000`（前端 `5173` 通过 `/api` 代理）
- 前置：仓库内已有 `data/processed/clean-v1/jobs_clean.parquet` 与 `data/processed/analysis-v1/`

```powershell
Set-Location D:\VIS_project
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe backend\scripts\import_data.py   # 约 3 秒，生成 backend/data/vis.duckdb
$env:APP_ALLOW_MOCK="0"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

前端在 `frontend/.env.local` 设置 `VITE_API_MODE=real`；真实模式失败直接报错，不回落模拟。

服务启动时会校验数据库与当前 manifest 的版本/哈希以及 `job_counts` 表；不一致或库损坏会直接拒绝启动。A 更新 `clean-v1` 后需重跑 `import_data.py`，重建前先停服务。

## 版本

| 项 | 值 |
|---|---|
| `schema_version` | `1.0` |
| `data_version` | `clean-v1`（430,664 行） |
| `analysis_version` | `analysis-v1`（`/meta` 返回；候选 20 个） |
| 数据库 | `backend/data/vis.duckdb`，约 57 MB，已 gitignore；`import_data.py` 可重复构建 |
| 依赖 | Python 3.12，`requirements.txt` 已锁定（含 `jsonschema==4.26.0`） |

## 已通过接口清单（真实模式，`APP_ALLOW_MOCK=0`）

| 接口 | 状态 | 说明 |
|---|---|---|
| `/api/v1/health` | 200 | 不依赖数据库 |
| `/api/v1/meta` | 200 | 选项 371/158/12/10；`analysis_version=analysis-v1`；`distance_candidates` 20 个；`sample_threshold=30` |
| `/api/v1/options/jobs` | 200 | `contains` 区分大小写；按记录量降序、同数按代码升序 |
| `/api/v1/overview` | 200 | 全量 430,664 / 267,296 / 169,540 / 421,212 / 7.5K |
| `/api/v1/regions` | 200 | 371 行，`total_records` 降序、同数 `city` 升序 |
| `/api/v1/jobs/profile` | 200 | 四维完整分布，分母含未知；未知职位 404 |
| `/api/v1/records` | 200 | `source_row` 升序；`page_size` 1～100；越界页空 `items` |
| `/api/v1/jobs/distance` | 503 | 待 D 交付 `analysis.py`；B 侧适配层已就绪（`docs/api/analysis_service.md`） |
| `/api/v1/regions/similar` | 503 | 同上 |

## B 侧自测结果（供 D 复测对照）

- `import_data.py`：行数 430,664；重复标记 53；schema 校验 265 条；明细抽查 10 条一致；`reference_checks` 5/5 一致。
- `pytest`：101 项通过（含 `reference_checks` 5 组、AC-01～08 数字、分页 21534/21535、薪资筛选边界、空画像形状、无库 503、哈希不匹配、启动自检）。
- 独立复算（`backend/scripts/recompute_check.py`，不经过 A 脚本与 D 模块）：
  - 职位 `bfbc45b0…GC` ↔ `c9a30a54…Ay`：total `0.2466695822254791`，最大差值 `2.78e-17`；
  - 地区 `F047` ↔ `K115`：相似度 `0.8547298727050233`，差值 `0`。
- 实测耗时（本机 warm 平均）：meta 7 ms、options/jobs 40 ms、overview 77 ms、regions 77 ms、profile 68 ms、records 38 ms。
- 验收用例：`contracts/v1/acceptance_cases.json` 每条分 `mock` / `real` 两块，真实预期数与状态见各条 `real`。

## 给 C 的联调要点

1. 先跑 `import_data.py`，再以 `APP_ALLOW_MOCK=0` 起后端；`VITE_API_MODE=real`。前端 `client.ts` 会校验 `meta.scope`、`meta.filters`、`schema_version` 与数据/算法版本。
2. 重点核对：筛选回显、`null` 薪资（`education=Gi` 共 13 条，全部无有效报价）、分页第 21,534 页 4 条 / 第 21,535 页为空、来源行号升序、`salary_status` 六种状态。
3. `distance` / `similar` 页面先保持错误态（503 `DATA_NOT_READY`），H4 通过后再联调。
4. CC-001 未确认前，地区行业占比仍显示“接口未提供”。

## 给 D 的复测要点

1. 按 `contracts/v1/acceptance_cases.json` 的 `real` 块逐条执行，把环境、版本、输入、预期、实际、负责人和复测结果写入 `docs/validation/api_checks.md`。
2. AC-09 / AC-10 待 `analysis.py` 交付后由 B 接入路由再一起复测；接口约定见 `docs/api/analysis_service.md`。
3. 失败归属：公共接线/响应 → B；算法读取 → D；数据 → A；展示 → C。

## 已知限制

- CC-001 未决：`/regions` 不提供地区行业结构。
- `distance` / `similar` 为全局基线，不随页面筛选重算。
- 真实模式必须 `APP_ALLOW_MOCK=0`；缺库返回 503，不自动回落 `mock-v1`。
