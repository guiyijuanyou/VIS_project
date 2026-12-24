# 算法服务接口约定（B ↔ D）

状态：B 侧调用方已实现，D 侧 `backend/app/services/analysis.py` 待交付。

`repository.py` 通过 `backend.app.services.analysis` 懒加载调用，**不复制算法公式**；算法产物与阈值由 A 的 `analysis-v1` 维护。

## 模块位置

```text
backend/app/services/analysis.py   # D 维护，B 只调用
```

模块或函数缺失时，B 的路由返回 503 `DATA_NOT_READY`，不会回落到模拟数据。

## 三个函数

### 1. `load_meta() -> tuple[str | None, list[CodeOption] | None]`

校验 `data/processed/analysis-v1/analysis_manifest.json`：

- `data_version` 与 `clean-v1/manifest.json` 一致；
- `source_parquet_sha256` 等于 `clean-v1` 的 `output_sha256`；
- 可选校验 `file_sha256` 中各结果文件。

返回 `(analysis_version, distance_candidates)`。文件缺失或版本不匹配时返回 `(None, None)`，**不要抛错** —— `/meta` 仍应可用，只是 `analysis_version` 为 `null`。

### 2. `job_distance(job_titles: list[str]) -> JobDistanceData | dict`

- `job_titles` 已由路由校验：2～4 个、去重、保持请求顺序。
- 从 `job_distance.json` 按请求顺序截子矩阵；`components` 只返回两端都在请求集合内、且 `i<j` 的无序对。
- 返回结构同 `docs/api/contract.md` 6.8；Pydantic 模型或等价 dict 均可（B 会 `model_validate`）。
- 错误：职位不在 `distance_candidates` → `not_found(404)`；结果文件缺失、哈希/版本不符、参考范围为零 → `data_not_ready(503)`。

### 3. `region_similar(city: str, limit: int) -> SimilarRegionsData | dict`

- `city` 恰好 1 个；`limit` 1～10（默认 5）。
- 从 `region_similarity.json` 取目标地区的候选，按 `similarity` 降序、同分 `city` 升序，取前 `limit` 条，**不含自身**。
- `method` 使用文件中的固定说明；`analysis_version` 回显。
- 错误：`city` 不存在 → `not_found(404)`；已知但无可比较分布 → `items = []`；文件缺失/哈希不符 → `data_not_ready(503)`。

## 错误与日志

统一用 `backend.app.core.errors` 的两个工厂：

```python
from backend.app.core.errors import data_not_ready, not_found

raise not_found(f"职位代码 {code} 不在差异度候选集内", field="job_title")
raise data_not_ready("analysis-v1 结果文件缺失或校验失败")
```

B 的全局异常处理器会输出契约第 3 节的统一错误体，D 不需要自己拼 JSON。

## 性能与缓存

`job_distance.json`（20 个职位、190 对）与 `region_similarity.json`（371 个地区、每地区 10 条）体积很小，模块内 `lru_cache` 一次加载即可；不要在请求里重复解析整个文件。

## B 侧当前实现

- `repository.py`：`_analysis_module()` 懒加载、`_real_distance()` / `_real_similar()` 透传、`_analysis_meta()` 优先调用 `load_meta()`。
- 过渡态：D 模块尚未交付时，`/meta` 回退为直接读 `analysis_manifest.json`（已校验版本与 parquet 哈希）；`/jobs/distance`、`/regions/similar` 返回 503。
- 测试：`tests/api/test_real_queries.py` 用假模块验证适配层（正常、缺失、404 透传）。
- 独立复算：`backend/scripts/recompute_check.py`，不依赖 D 的模块，直接由 DuckDB 与公式复算一对职位、一对地区并与 `analysis-v1` 比对。
