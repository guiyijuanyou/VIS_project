"""数据访问层：模拟样例与 DuckDB 真实查询的唯一入口。

路由不关心数据来自哪里。真实查询要求先运行 backend/scripts/import_data.py 建库；
库或 manifest 缺失时按契约返回 503 DATA_NOT_READY，不隐式回落到模拟数据。
"""

from __future__ import annotations

import importlib
import json
import math
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Iterator, Sequence

import duckdb

from ..core.envelope import FilterSet
from ..core.errors import AppError, data_not_ready, not_found
from ..schemas import (
    Capabilities,
    CodeOption,
    DistanceComponent,
    Distribution,
    FieldDoc,
    FilterOptions,
    JobDistanceData,
    JobOptionItem,
    JobOptionsData,
    JobProfileData,
    MetaData,
    OverviewData,
    ProfileDistributions,
    Record,
    RecordsData,
    RegionStats,
    RegionsData,
    SalaryQuantiles,
    SalarySummary,
    ShareItem,
    SimilarRegionItem,
    SimilarRegionsData,
)
from ..settings import (
    ANALYSIS_DIR,
    EXAMPLES_DIR,
    MOCK_DATA_VERSION,
    SAMPLE_THRESHOLD,
    allow_mock,
    db_path,
    real_data_ready,
    real_data_version,
    real_manifest,
)
from .catalog import FIELD_DOCS

REAL_ALGORITHM_PENDING = (
    "算法服务模块尚未提供（等待 D 的 backend/app/services/analysis.py，约定见 docs/api/analysis_service.md）"
)

VALID_SALARY = "salary_status = 'valid_range' AND salary_unit = 'K'"
FILTER_COLUMNS = ("city", "job_title", "company_type", "education", "experience")
PROFILE_DIMENSIONS = ("city", "company_type", "education", "experience")
RECORD_COLUMNS = (
    "record_id",
    "source_row",
    "job_title",
    "city",
    "experience",
    "education",
    "company",
    "company_type",
    "salary_raw",
    "salary_lower",
    "salary_upper",
    "salary_mid",
    "salary_unit",
    "pay_months",
    "salary_status",
    "is_extra_duplicate",
)


@dataclass(frozen=True)
class DatasetState:
    ready: bool
    use_mock: bool
    data_version: str


def get_state() -> DatasetState:
    """每个请求判定一次数据可用性，不做隐式回落。"""
    if real_data_ready():
        return DatasetState(ready=True, use_mock=False, data_version=real_data_version())
    if allow_mock():
        return DatasetState(ready=False, use_mock=True, data_version=MOCK_DATA_VERSION)
    raise data_not_ready(
        "清洗数据尚未加载，且未允许模拟响应；请先运行 backend/scripts/import_data.py"
    )


# ---------------------------------------------------------------- 模拟样例


@lru_cache(maxsize=1)
def _examples() -> dict[str, dict]:
    if not EXAMPLES_DIR.is_dir():
        raise data_not_ready("缺少 contracts/v1/examples，请检查仓库完整性")
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in EXAMPLES_DIR.glob("*.json")
    }


def _data(name: str) -> dict:
    try:
        return _examples()[name]["data"]
    except KeyError as exc:  # pragma: no cover - 仓库缺文件时才会触发
        raise data_not_ready(f"缺少模拟样例 {name}.json") from exc


def _analysis_module():
    """D 维护的算法服务模块；仅当模块本身缺失时按契约返回 DATA_NOT_READY。

    analysis.py 内部 import 失败属于代码错误，不能伪装成“算法模块未提供”。
    """
    module_name = "backend.app.services.analysis"
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        if exc.name == module_name:
            raise data_not_ready(REAL_ALGORITHM_PENDING) from exc
        raise


def _empty_distribution() -> Distribution:
    return Distribution(denominator=0, items=[])


# ---------------------------------------------------------------- 真实查询基础


@contextmanager
def _connect() -> Iterator[duckdb.DuckDBPyConnection]:
    path = db_path()
    if not path.is_file():
        raise data_not_ready("数据库尚未生成，请先运行 backend/scripts/import_data.py")
    connection = duckdb.connect(str(path), read_only=True)
    try:
        yield connection
    finally:
        connection.close()


def validate_database() -> None:
    """启动自检：库可读、与当前 manifest 同版本、包含 job_counts 表。

    不满足直接拒绝启动，避免陈旧或损坏的库被当成真实数据对外服务。
    未建库（模拟模式）时跳过，请求阶段仍按 503 处理。
    """
    if not real_data_ready():
        return
    manifest = real_manifest()
    path = db_path()
    try:
        with _connect() as connection:
            meta = dict(connection.execute("SELECT key, value FROM dataset_meta").fetchall())
            job_rows = int(connection.execute("SELECT count(*) FROM job_counts").fetchone()[0])
    except Exception as exc:
        raise RuntimeError(
            f"数据库无法读取或结构过期（{path}）：请重新运行 backend/scripts/import_data.py"
        ) from exc

    for key in ("data_version", "schema_version", "output_sha256"):
        if meta.get(key) != manifest.get(key):
            raise RuntimeError(
                f"数据库与当前 clean-v1 manifest 不一致（{key}）：请重新运行 backend/scripts/import_data.py"
            )
    if job_rows <= 0:
        raise RuntimeError("数据库缺少 job_counts 统计表：请重新运行 backend/scripts/import_data.py")


def _build_where(
    filters: FilterSet, extra: Sequence[str] = ()
) -> tuple[str, list[Any]]:
    """同字段 OR、字段间 AND；启用薪资筛选时只保留主口径记录。"""
    clauses: list[str] = []
    params: list[Any] = []
    for column in FILTER_COLUMNS:
        values = getattr(filters, column)
        if values:
            clauses.append(f"{column} IN ({', '.join(['?'] * len(values))})")
            params.extend(values)
    if filters.salary_min is not None or filters.salary_max is not None:
        clauses.append(VALID_SALARY)
        if filters.salary_min is not None:
            clauses.append("salary_mid >= ?")
            params.append(filters.salary_min)
        if filters.salary_max is not None:
            clauses.append("salary_mid <= ?")
            params.append(filters.salary_max)
    clauses.extend(extra)
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return where, params


def _float_or_none(value: object) -> float | None:
    if value is None:
        return None
    number = float(value)
    if math.isnan(number) or math.isinf(number):
        return None
    return number


@lru_cache(maxsize=8)
def _filter_options_cached(
    db_file: str, mtime_ns: int
) -> dict[str, tuple[tuple[str, str], ...]]:
    """选项在一个数据库版本内是静态的；按路径 + mtime 缓存，避免每次请求 4 次全表 DISTINCT。"""
    with _connect() as connection:
        options: dict[str, tuple[tuple[str, str], ...]] = {}
        for column in ("city", "company_type", "education", "experience"):
            rows = connection.execute(
                f"SELECT DISTINCT {column} FROM records WHERE {column} IS NOT NULL ORDER BY {column}"
            ).fetchall()
            options[column] = tuple((row[0], row[0]) for row in rows)
    return options


def _real_meta() -> MetaData:
    path = db_path()
    cached = _filter_options_cached(str(path), path.stat().st_mtime_ns)
    filter_options = FilterOptions(
        **{
            column: [CodeOption(value=value, label=label) for value, label in pairs]
            for column, pairs in cached.items()
        }
    )
    analysis_version, candidates = _analysis_meta()
    return MetaData(
        fields=[FieldDoc(**doc) for doc in FIELD_DOCS],
        filter_options=filter_options,
        capabilities=Capabilities(),
        analysis_version=analysis_version,
        distance_candidates=candidates,
        sample_threshold=SAMPLE_THRESHOLD,
    )


def _manifest_analysis_meta() -> tuple[str | None, list[CodeOption] | None]:
    """直接读 analysis-v1 的 manifest（D 模块未交付时的回退）。"""
    path = ANALYSIS_DIR / "analysis_manifest.json"
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, None
    data_manifest = real_manifest()
    if (
        manifest.get("data_version") != data_manifest.get("data_version")
        or manifest.get("source_parquet_sha256") != data_manifest.get("output_sha256")
    ):
        return None, None
    version = manifest.get("analysis_version")
    candidates = manifest.get("distance_candidates") or []
    options = [CodeOption(value=code, label=code) for code in candidates] if candidates else None
    return (str(version) if version else None), options


def _analysis_meta() -> tuple[str | None, list[CodeOption] | None]:
    """优先调用 D 的 load_meta()；模块或函数缺失时回退直接读 manifest。"""
    try:
        module = _analysis_module()
    except AppError:
        return _manifest_analysis_meta()
    loader = getattr(module, "load_meta", None)
    if not callable(loader):
        return _manifest_analysis_meta()
    try:
        version, candidates = loader()
    except AppError:
        return None, None
    options = None
    if candidates:
        options = [
            item if isinstance(item, CodeOption) else CodeOption.model_validate(item)
            for item in candidates
        ]
    return (str(version) if version else None), options


def _real_distance(job_titles: list[str]) -> JobDistanceData:
    module = _analysis_module()
    func = getattr(module, "job_distance", None)
    if not callable(func):
        raise data_not_ready("算法服务缺少 job_distance()，约定见 docs/api/analysis_service.md")
    result = func(job_titles)
    if isinstance(result, JobDistanceData):
        return result
    return JobDistanceData.model_validate(result)


def _real_similar(city: str, limit: int) -> SimilarRegionsData:
    module = _analysis_module()
    func = getattr(module, "region_similar", None)
    if not callable(func):
        raise data_not_ready("算法服务缺少 region_similar()，约定见 docs/api/analysis_service.md")
    result = func(city, limit)
    if isinstance(result, SimilarRegionsData):
        return result
    return SimilarRegionsData.model_validate(result)


def _real_overview(filters: FilterSet) -> OverviewData:
    where, params = _build_where(filters)
    with _connect() as connection:
        row = connection.execute(
            f"""
            SELECT count(*) AS total_records,
                   count(DISTINCT company) AS company_count,
                   count(DISTINCT job_title) AS job_count,
                   count(*) FILTER (WHERE {VALID_SALARY}) AS salary_valid_count,
                   quantile_cont(salary_mid, 0.5) FILTER (WHERE {VALID_SALARY}) AS salary_median
            FROM records{where}
            """,
            params,
        ).fetchone()
    return OverviewData(
        total_records=int(row[0]),
        company_count=int(row[1]),
        job_count=int(row[2]),
        salary_valid_count=int(row[3]),
        salary_median=_float_or_none(row[4]),
    )


def _real_regions(filters: FilterSet) -> RegionsData:
    where, params = _build_where(filters, extra=("city IS NOT NULL",))
    with _connect() as connection:
        rows = connection.execute(
            f"""
            SELECT city,
                   count(*) AS total_records,
                   count(DISTINCT company) AS company_count,
                   count(*) FILTER (WHERE {VALID_SALARY}) AS salary_valid_count,
                   quantile_cont(salary_mid, 0.25) FILTER (WHERE {VALID_SALARY}) AS q1,
                   quantile_cont(salary_mid, 0.5) FILTER (WHERE {VALID_SALARY}) AS median,
                   quantile_cont(salary_mid, 0.75) FILTER (WHERE {VALID_SALARY}) AS q3,
                   min(salary_mid) FILTER (WHERE {VALID_SALARY}) AS min_value,
                   max(salary_mid) FILTER (WHERE {VALID_SALARY}) AS max_value
            FROM records{where}
            GROUP BY city
            ORDER BY total_records DESC, city ASC
            """,
            params,
        ).fetchall()

    items: list[RegionStats] = []
    for city, total, companies, valid, q1, median, q3, low, high in rows:
        valid_count = int(valid)
        salary = None
        if valid_count:
            salary = SalaryQuantiles(
                q1=_float_or_none(q1),
                median=_float_or_none(median),
                q3=_float_or_none(q3),
                min=_float_or_none(low),
                max=_float_or_none(high),
            )
        items.append(
            RegionStats(
                city=city,
                total_records=int(total),
                company_count=int(companies),
                salary_valid_count=valid_count,
                salary=salary,
                small_sample=valid_count < SAMPLE_THRESHOLD,
            )
        )
    return RegionsData(items=items)


def _real_job_options(q: str | None, page: int, page_size: int) -> JobOptionsData:
    where = ""
    params: list[Any] = []
    if q:
        where = " WHERE contains(job_title, ?)"
        params.append(q)
    offset = (page - 1) * page_size
    with _connect() as connection:
        total = int(
            connection.execute(
                f"SELECT count(*) FROM job_counts{where}", params
            ).fetchone()[0]
        )
        rows = connection.execute(
            f"""
            SELECT job_title, total_records
            FROM job_counts{where}
            ORDER BY total_records DESC, job_title ASC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    items = [
        JobOptionItem(job_title=title, label=title, total_records=int(count))
        for title, count in rows
    ]
    return JobOptionsData(items=items, page=page, page_size=page_size, total=total)


def _real_profile(filters: FilterSet, job_title: str) -> JobProfileData:
    where, params = _build_where(filters)
    with _connect() as connection:
        exists = connection.execute(
            "SELECT 1 FROM records WHERE job_title = ? LIMIT 1", [job_title]
        ).fetchone()
        if exists is None:
            raise not_found(f"职位代码 {job_title} 不存在", field="job_title")

        row = connection.execute(
            f"""
            SELECT count(*),
                   count(*) FILTER (WHERE {VALID_SALARY}),
                   quantile_cont(salary_mid, 0.25) FILTER (WHERE {VALID_SALARY}),
                   quantile_cont(salary_mid, 0.5) FILTER (WHERE {VALID_SALARY}),
                   quantile_cont(salary_mid, 0.75) FILTER (WHERE {VALID_SALARY}),
                   min(salary_mid) FILTER (WHERE {VALID_SALARY}),
                   max(salary_mid) FILTER (WHERE {VALID_SALARY})
            FROM records{where}
            """,
            params,
        ).fetchone()
        total = int(row[0])
        salary = SalarySummary(
            valid_count=int(row[1]),
            q1=_float_or_none(row[2]),
            median=_float_or_none(row[3]),
            q3=_float_or_none(row[4]),
            min=_float_or_none(row[5]),
            max=_float_or_none(row[6]),
        )

        distributions: dict[str, Distribution] = {}
        for column in PROFILE_DIMENSIONS:
            rows = connection.execute(
                f"""
                SELECT {column} AS value, count(*) AS n
                FROM records{where}
                GROUP BY {column}
                ORDER BY n DESC, value ASC NULLS LAST
                """,
                params,
            ).fetchall()
            items = [
                ShareItem(
                    value=value,
                    count=int(count),
                    share=(int(count) / total) if total else 0.0,
                )
                for value, count in rows
            ]
            distributions[column] = Distribution(denominator=total, items=items)

    return JobProfileData(
        job_title=job_title,
        label=job_title,
        total_records=total,
        salary=salary,
        distributions=ProfileDistributions(**distributions),
    )


def _real_records(
    filters: FilterSet, page: int, page_size: int
) -> RecordsData:
    where, params = _build_where(filters)
    offset = (page - 1) * page_size
    with _connect() as connection:
        total = int(
            connection.execute(f"SELECT count(*) FROM records{where}", params).fetchone()[0]
        )
        rows = connection.execute(
            f"""
            SELECT {', '.join(RECORD_COLUMNS)}
            FROM records{where}
            ORDER BY source_row ASC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ).fetchall()
    items = [Record(**dict(zip(RECORD_COLUMNS, row))) for row in rows]
    return RecordsData(items=items, page=page, page_size=page_size, total=total)


# ---------------------------------------------------------------- 对外入口


def meta(state: DatasetState) -> MetaData:
    if state.use_mock:
        payload = dict(_data("meta"))
        payload["sample_threshold"] = SAMPLE_THRESHOLD
        return MetaData(**payload)
    return _real_meta()


def job_options(
    state: DatasetState, q: str | None, page: int, page_size: int
) -> JobOptionsData:
    if not state.use_mock:
        return _real_job_options(q, page, page_size)
    items = [JobOptionItem(**item) for item in _data("options.jobs")["items"]]
    if q:
        items = [item for item in items if q in item.job_title]
    start = (page - 1) * page_size
    return JobOptionsData(
        items=items[start : start + page_size],
        page=page,
        page_size=page_size,
        total=len(items),
    )


def overview(state: DatasetState, filters: FilterSet) -> OverviewData:
    if not state.use_mock:
        return _real_overview(filters)
    # 模拟响应固定返回全局数值：只证明结构与状态，不做语义聚合（契约第 9 节）。
    return OverviewData(**_data("overview.normal"))


def regions(state: DatasetState, filters: FilterSet) -> RegionsData:
    if not state.use_mock:
        return _real_regions(filters)
    return RegionsData(items=[RegionStats(**item) for item in _data("regions.normal")["items"]])


def profile(state: DatasetState, filters: FilterSet, job_title: str) -> JobProfileData:
    if not state.use_mock:
        return _real_profile(filters, job_title)
    payload = _data("profile.normal")
    if job_title == payload["job_title"]:
        return JobProfileData(**payload)

    known = {item["job_title"] for item in _data("options.jobs")["items"]}
    if job_title not in known:
        raise not_found(f"职位代码 {job_title} 不存在", field="job_title")
    return JobProfileData(
        job_title=job_title,
        label=job_title,
        total_records=0,
        salary=None,
        distributions=ProfileDistributions(
            city=_empty_distribution(),
            company_type=_empty_distribution(),
            education=_empty_distribution(),
            experience=_empty_distribution(),
        ),
    )


def records(state: DatasetState, filters: FilterSet, page: int, page_size: int) -> RecordsData:
    if not state.use_mock:
        return _real_records(filters, page, page_size)
    first = _data("records.page1")
    last = _data("records.last_page")
    total = first["total"]
    total_pages = math.ceil(total / page_size)

    if page == 1:
        items = [Record(**item) for item in first["items"][:page_size]]
    elif page == total_pages:
        items = [Record(**item) for item in last["items"][:page_size]]
    else:
        items = []
    return RecordsData(items=items, page=page, page_size=page_size, total=total)


def distance(state: DatasetState, job_titles: list[str]) -> JobDistanceData:
    if not state.use_mock:
        return _real_distance(job_titles)
    payload = _data("distance.normal")
    fixture = payload["job_titles"]
    missing = [title for title in job_titles if title not in fixture]
    if missing:
        raise not_found(
            "差异度基线不包含职位 " + "、".join(missing) + "；模拟模式仅支持 "
            + "、".join(fixture),
            field="job_title",
        )

    totals: dict[tuple[str, str], float] = {}
    for component in payload["components"]:
        left, right = component["left"], component["right"]
        totals[(left, right)] = totals[(right, left)] = component["total"]

    matrix = [
        [0.0 if row == column else totals[(row, column)] for column in job_titles]
        for row in job_titles
    ]
    components = [
        DistanceComponent(**component)
        for component in payload["components"]
        if component["left"] in job_titles and component["right"] in job_titles
    ]
    return JobDistanceData(
        job_titles=job_titles,
        matrix=matrix,
        components=components,
        method=payload["method"],
        analysis_version=payload["analysis_version"],
    )


def similar(state: DatasetState, city: str, limit: int) -> SimilarRegionsData:
    if not state.use_mock:
        return _real_similar(city, limit)
    payload = _data("similar.normal")
    known = {item["city"] for item in _data("regions.normal")["items"]}
    if city not in known:
        raise not_found(f"地区代码 {city} 不存在", field="city")

    items = [] if city != payload["city"] else [
        SimilarRegionItem(**item) for item in payload["items"][:limit]
    ]
    return SimilarRegionsData(
        city=city,
        items=items,
        method=payload["method"],
        analysis_version=payload["analysis_version"],
    )
