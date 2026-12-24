r"""按 clean-v1 交付物构建 DuckDB 数据库并自检（B1）。

用法：
  .\.venv\Scripts\python.exe backend\scripts\import_data.py
  .\.venv\Scripts\python.exe backend\scripts\import_data.py --db path\to\test.duckdb

流程：核对 manifest 与 parquet 哈希 → jsonschema 校验 → 建表（record_id 主键）→
校验主键/行数/重复标记/空值/版本 → 抽查 10 条明细与 5 组统计。
任一步失败即非零退出，且不会留下半个数据库文件。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
from jsonschema import Draft202012Validator

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = PROJECT_ROOT / "data" / "processed" / "clean-v1"
DEFAULT_SCHEMA = PROJECT_ROOT / "contracts" / "v1" / "data.schema.json"
DEFAULT_DB = PROJECT_ROOT / "backend" / "data" / "vis.duckdb"

PARQUET_NAME = "jobs_clean.parquet"
MANIFEST_NAME = "manifest.json"
SAMPLE_NAME = "sample_records.json"
REFERENCE_NAME = "reference_checks.json"

COLUMNS = (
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
FILTER_COLUMNS = ("city", "job_title", "company_type", "education", "experience")
DUPLICATE_KEY = ("job_title", "city", "salary_raw", "experience", "education", "company", "company_type")

CONTRACT_STATUSES = ("valid_range", "missing", "unparsed", "invalid_range", "unsupported_unit", "one_sided")
CONTRACT_UNITS = ("K", "other")

# 覆盖不同薪资格式与首尾行：第 2 行 5-6K、第 16 行元/时、第 34 行面议、第 383250 行单边。
SPOT_CHECK_ROWS = (2, 16, 34, 50000, 100000, 150000, 200000, 300000, 383250, 430665)
SPOT_CHECK_COUNT = 10

VALID_SALARY = "salary_status = 'valid_range' AND salary_unit = 'K'"


class ImportCheckError(ValueError):
    """导入自检失败；消息直接面向使用者。"""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ImportCheckError(message)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_json(path: Path, label: str) -> object:
    _require(path.is_file(), f"缺少{label}：{path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        raise ImportCheckError(f"{label}不是合法 JSON：{path}（{exc}）") from exc


def load_inputs(source_dir: Path, schema_path: Path) -> tuple[Path, dict, dict]:
    parquet = source_dir / PARQUET_NAME
    _require(parquet.is_file(), f"缺少清洗数据：{parquet}")

    manifest = _load_json(source_dir / MANIFEST_NAME, " manifest ")
    _require(isinstance(manifest, dict), "manifest 必须是对象")
    schema = _load_json(schema_path, "记录 schema")

    _require(manifest.get("schema_version") == "1.0", f"schema_version 应为 1.0，实际 {manifest.get('schema_version')!r}")
    _require(manifest.get("data_version") == "clean-v1", f"data_version 应为 clean-v1，实际 {manifest.get('data_version')!r}")
    _require(manifest.get("duplicate_policy") == "keep_all", "duplicate_policy 必须为 keep_all")
    _require(manifest.get("salary_basis") == "quoted_range_midpoint", "salary_basis 必须为 quoted_range_midpoint")
    for key in ("output_count", "extra_duplicate_count", "output_sha256"):
        _require(key in manifest, f"manifest 缺少字段 {key}")

    actual_sha = sha256_file(parquet)
    _require(
        actual_sha == manifest["output_sha256"],
        f"parquet 校验值与 manifest 不一致：实际 {actual_sha}，manifest {manifest['output_sha256']}",
    )
    return parquet, manifest, schema


def validate_records(schema: dict, records: list[dict]) -> int:
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    for index, item in enumerate(records):
        errors = sorted(validator.iter_errors(item), key=lambda err: list(err.path))
        if errors:
            error = errors[0]
            where = "/".join(str(part) for part in error.path) or "<root>"
            raise ImportCheckError(f"schema 校验失败 #{index}（{where}）：{error.message}")
    return len(records)


def _escape(path: Path) -> str:
    return str(path).replace("'", "''")


def _sampled_parquet_rows(con: duckdb.DuckDBPyConnection, parquet: Path) -> list[dict]:
    """按 source_row 等距抽样，供 jsonschema 复核全量数据的结构与类型。"""
    sql = (
        f"SELECT {', '.join(COLUMNS)} FROM read_parquet('{_escape(parquet)}') "
        "WHERE source_row % 2000 = 0 ORDER BY source_row"
    )
    rows = con.execute(sql).fetchall()
    return [dict(zip(COLUMNS, row)) for row in rows]


def _create_schema(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        CREATE TABLE records (
            record_id VARCHAR PRIMARY KEY,
            source_row INTEGER NOT NULL,
            job_title VARCHAR,
            city VARCHAR,
            experience VARCHAR,
            education VARCHAR,
            company VARCHAR,
            company_type VARCHAR,
            salary_raw VARCHAR,
            salary_lower DOUBLE,
            salary_upper DOUBLE,
            salary_mid DOUBLE,
            salary_unit VARCHAR,
            pay_months INTEGER,
            salary_status VARCHAR NOT NULL,
            is_extra_duplicate BOOLEAN NOT NULL
        )
        """
    )
    con.execute("CREATE TABLE dataset_meta (key VARCHAR PRIMARY KEY, value VARCHAR)")
    con.execute(
        """
        CREATE TABLE job_counts (
            job_title VARCHAR PRIMARY KEY,
            total_records INTEGER NOT NULL
        )
        """
    )


def _create_indexes(con: duckdb.DuckDBPyConnection) -> None:
    for column in ("city", "job_title", "company_type", "education", "experience", "source_row", "salary_mid"):
        con.execute(f"CREATE INDEX idx_records_{column} ON records ({column})")


def _fill(con: duckdb.DuckDBPyConnection, parquet: Path, manifest: dict) -> None:
    source = ", ".join(COLUMNS)
    con.execute(
        f"""
        INSERT INTO records ({source})
        SELECT record_id, CAST(source_row AS INTEGER), job_title, city, experience, education,
               company, company_type, salary_raw, salary_lower, salary_upper, salary_mid,
               salary_unit, CAST(pay_months AS INTEGER), salary_status, is_extra_duplicate
        FROM read_parquet('{_escape(parquet)}')
        """
    )
    meta_rows = [
        ("data_version", str(manifest["data_version"])),
        ("schema_version", str(manifest["schema_version"])),
        ("output_sha256", str(manifest["output_sha256"])),
        ("output_count", str(manifest["output_count"])),
        ("extra_duplicate_count", str(manifest["extra_duplicate_count"])),
        ("duplicate_policy", str(manifest["duplicate_policy"])),
        ("salary_basis", str(manifest["salary_basis"])),
        ("imported_at", datetime.now(timezone.utc).isoformat()),
    ]
    con.executemany("INSERT INTO dataset_meta (key, value) VALUES (?, ?)", meta_rows)
    con.execute(
        """
        INSERT INTO job_counts (job_title, total_records)
        SELECT job_title, CAST(count(*) AS INTEGER)
        FROM records
        WHERE job_title IS NOT NULL
        GROUP BY job_title
        """
    )


def _where_from_filters(filters: dict) -> tuple[str, list[object]]:
    clauses: list[str] = []
    params: list[object] = []
    for key in FILTER_COLUMNS:
        values = filters.get(key) or []
        if values:
            clauses.append(f"{key} IN ({', '.join(['?'] * len(values))})")
            params.extend(values)
    if filters.get("salary_min") is not None or filters.get("salary_max") is not None:
        clauses.append(VALID_SALARY)
        if filters.get("salary_min") is not None:
            clauses.append("salary_mid >= ?")
            params.append(filters["salary_min"])
        if filters.get("salary_max") is not None:
            clauses.append("salary_mid <= ?")
            params.append(filters["salary_max"])
    return (" WHERE " + " AND ".join(clauses)) if clauses else "", params


def _overview(con: duckdb.DuckDBPyConnection, filters: dict) -> dict:
    where, params = _where_from_filters(filters)
    row = con.execute(
        f"""
        SELECT count(*),
               count(DISTINCT company),
               count(DISTINCT job_title),
               count(*) FILTER (WHERE {VALID_SALARY}),
               quantile_cont(salary_mid, 0.5) FILTER (WHERE {VALID_SALARY})
        FROM records{where}
        """,
        params,
    ).fetchone()
    return {
        "total_records": int(row[0]),
        "company_count": int(row[1]),
        "job_count": int(row[2]),
        "salary_valid_count": int(row[3]),
        "salary_median": None if row[4] is None else float(row[4]),
    }


def _check_structure(con: duckdb.DuckDBPyConnection, manifest: dict) -> dict:
    row_count, distinct_ids, distinct_rows = con.execute(
        "SELECT count(*), count(DISTINCT record_id), count(DISTINCT source_row) FROM records"
    ).fetchone()
    _require(row_count == manifest["output_count"], f"行数不一致：库内 {row_count}，manifest {manifest['output_count']}")
    _require(distinct_ids == row_count, f"record_id 主键重复：{row_count - distinct_ids} 条")
    _require(distinct_rows == row_count, f"source_row 重复：{row_count - distinct_rows} 条")

    dup_count = con.execute("SELECT count(*) FROM records WHERE is_extra_duplicate").fetchone()[0]
    _require(
        dup_count == manifest["extra_duplicate_count"],
        f"重复标记数量不一致：库内 {dup_count}，manifest {manifest['extra_duplicate_count']}",
    )

    key = ", ".join(DUPLICATE_KEY)
    mismatched = con.execute(
        f"""
        SELECT count(*) FROM (
            SELECT is_extra_duplicate,
                   row_number() OVER (PARTITION BY {key} ORDER BY source_row) AS rn
            FROM records
        ) WHERE (rn > 1) <> is_extra_duplicate
        """
    ).fetchone()[0]
    _require(mismatched == 0, f"is_extra_duplicate 与七原始字段重复关系不一致：{mismatched} 条")

    statuses = {row[0] for row in con.execute("SELECT DISTINCT salary_status FROM records").fetchall()}
    _require(statuses <= set(CONTRACT_STATUSES), f"出现契约外的 salary_status：{sorted(statuses - set(CONTRACT_STATUSES))}")

    units = {row[0] for row in con.execute("SELECT DISTINCT salary_unit FROM records").fetchall()}
    _require(units <= set(CONTRACT_UNITS) | {None}, f"出现契约外的 salary_unit：{sorted(str(u) for u in units - set(CONTRACT_UNITS) - {None})}")

    invalid_valid = con.execute(
        f"""
        SELECT count(*) FROM records
        WHERE salary_status = 'valid_range' AND NOT (
            salary_unit = 'K'
            AND salary_lower IS NOT NULL AND salary_upper IS NOT NULL AND salary_mid IS NOT NULL
            AND salary_lower > 0 AND salary_upper > 0 AND salary_lower <= salary_upper
            AND abs(salary_mid - (salary_lower + salary_upper) / 2) <= 1e-9
        )
        """
    ).fetchone()[0]
    _require(invalid_valid == 0, f"valid_range 记录不满足上下界/中点约束：{invalid_valid} 条")

    stale_mid = con.execute(
        "SELECT count(*) FROM records WHERE salary_status <> 'valid_range' AND salary_mid IS NOT NULL"
    ).fetchone()[0]
    _require(stale_mid == 0, f"非 valid_range 记录仍有 salary_mid：{stale_mid} 条")

    missing_core = con.execute(
        """
        SELECT count(*) FROM records
        WHERE record_id IS NULL OR source_row IS NULL OR salary_status IS NULL
           OR is_extra_duplicate IS NULL OR city IS NULL OR job_title IS NULL
        """
    ).fetchone()[0]
    _require(missing_core == 0, f"主键/状态/关键类别存在空值：{missing_core} 条")

    jobs_rows, jobs_sum = con.execute(
        "SELECT count(*), coalesce(sum(total_records), 0) FROM job_counts"
    ).fetchone()
    distinct_jobs = con.execute(
        "SELECT count(DISTINCT job_title) FROM records WHERE job_title IS NOT NULL"
    ).fetchone()[0]
    _require(int(jobs_rows) == int(distinct_jobs), f"job_counts 行数不一致：{jobs_rows} != {distinct_jobs}")
    _require(int(jobs_sum) == int(row_count), f"job_counts 计数合计不一致：{jobs_sum} != {row_count}")

    null_counts = con.execute(
        "SELECT " + ", ".join(f"count(*) FILTER (WHERE {name} IS NULL)" for name in COLUMNS) + " FROM records"
    ).fetchone()
    return {
        "row_count": int(row_count),
        "duplicate_count": int(dup_count),
        "null_counts": {name: int(count) for name, count in zip(COLUMNS, null_counts) if count},
    }


def _check_spot_rows(con: duckdb.DuckDBPyConnection, parquet: Path) -> int:
    placeholders = ", ".join(["?"] * len(SPOT_CHECK_ROWS))
    select = ", ".join(COLUMNS)
    db_rows = con.execute(
        f"SELECT {select} FROM records WHERE source_row IN ({placeholders}) ORDER BY source_row",
        list(SPOT_CHECK_ROWS),
    ).fetchall()
    source_rows = con.execute(
        f"SELECT {select} FROM read_parquet('{_escape(parquet)}') "
        f"WHERE source_row IN ({placeholders}) ORDER BY source_row",
        list(SPOT_CHECK_ROWS),
    ).fetchall()
    _require(len(db_rows) == SPOT_CHECK_COUNT, f"抽查失败：只找到 {len(db_rows)} 条明细，预期 {SPOT_CHECK_COUNT} 条")
    _require(len(db_rows) == len(source_rows), "抽查失败：库内与 parquet 行数不一致")
    for db_row, src_row in zip(db_rows, source_rows):
        for name, left, right in zip(COLUMNS, db_row, src_row):
            if isinstance(left, float) or isinstance(right, float):
                _require(
                    (left is None and right is None)
                    or (left is not None and right is not None and abs(left - right) <= 1e-12),
                    f"抽查不一致：source_row={db_row[1]} 字段 {name}：{left!r} != {right!r}",
                )
            else:
                _require(left == right, f"抽查不一致：source_row={db_row[1]} 字段 {name}：{left!r} != {right!r}")
    return len(db_rows)


def _check_references(con: duckdb.DuckDBPyConnection, source_dir: Path) -> int:
    references = _load_json(source_dir / REFERENCE_NAME, " reference_checks ")
    _require(isinstance(references, list) and references, "reference_checks 必须是非空数组")
    for index, expected in enumerate(references, start=1):
        actual = _overview(con, expected.get("filters") or {})
        prefix = f"参考统计第 {index} 组（{expected.get('filters') or '全量'}）"
        for key in ("total_records", "company_count", "job_count", "salary_valid_count"):
            _require(actual[key] == expected[key], f"{prefix} {key} 不一致：库内 {actual[key]}，预期 {expected[key]}")
        want, got = expected.get("salary_median"), actual["salary_median"]
        if want is None or got is None:
            _require(want is None and got is None, f"{prefix} salary_median 不一致：库内 {got}，预期 {want}")
        else:
            _require(abs(got - want) <= 1e-8, f"{prefix} salary_median 偏差超 1e-8：库内 {got}，预期 {want}")
    return len(references)


def _verify(con: duckdb.DuckDBPyConnection, parquet: Path, source_dir: Path, manifest: dict, schema: dict) -> dict:
    structure = _check_structure(con, manifest)

    sample = _load_json(source_dir / SAMPLE_NAME, "样例文件")
    _require(isinstance(sample, list), "sample_records.json 必须是数组")
    schema_checked = validate_records(schema, sample)
    schema_checked += validate_records(schema, _sampled_parquet_rows(con, parquet))

    spot_checked = _check_spot_rows(con, parquet)
    reference_checked = _check_references(con, source_dir)
    return {
        "row_count": structure["row_count"],
        "duplicate_count": structure["duplicate_count"],
        "null_counts": structure["null_counts"],
        "schema_checked": schema_checked,
        "spot_checked": spot_checked,
        "reference_checked": reference_checked,
    }


def import_dataset(
    source_dir: Path = DEFAULT_SOURCE,
    schema_path: Path = DEFAULT_SCHEMA,
    db_path: Path = DEFAULT_DB,
) -> dict:
    """构建数据库并自检。成功返回报告；失败抛错且不留下目标文件。"""
    parquet, manifest, schema = load_inputs(source_dir, schema_path)

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    staging = db_path.with_name(db_path.name + ".building")
    for suffix in ("", ".wal"):
        candidate = Path(str(staging) + suffix)
        if candidate.exists():
            candidate.unlink()

    connection = duckdb.connect(str(staging))
    try:
        _create_schema(connection)
        _fill(connection, parquet, manifest)
        _create_indexes(connection)
        report = _verify(connection, parquet, source_dir, manifest, schema)
        report.update(
            {
                "db_path": str(db_path),
                "data_version": manifest["data_version"],
                "schema_version": manifest["schema_version"],
                "extra_duplicate_count": manifest["extra_duplicate_count"],
            }
        )
    except Exception:
        connection.close()
        for suffix in ("", ".wal"):
            candidate = Path(str(staging) + suffix)
            if candidate.exists():
                candidate.unlink()
        raise
    connection.close()

    try:
        os.replace(staging, db_path)
    except PermissionError as exc:
        for suffix in ("", ".wal"):
            candidate = Path(str(staging) + suffix)
            if candidate.exists():
                candidate.unlink()
        raise ImportCheckError(
            f"目标数据库正被占用（{db_path}）：请先停止正在运行的服务后重试"
        ) from exc
    return report


def _print_report(report: dict) -> None:
    print("导入自检通过")
    print(f"  数据库      {report['db_path']}")
    print(f"  数据版本    {report['data_version']} / schema {report['schema_version']}")
    print(f"  行数        {report['row_count']}")
    print(f"  重复标记    {report['duplicate_count']}（与 manifest 一致）")
    nulls = report["null_counts"]
    print("  空值        " + ("、".join(f"{k}={v}" for k, v in nulls.items()) if nulls else "无"))
    print(f"  schema 校验 {report['schema_checked']} 条")
    print(f"  明细抽查    {report['spot_checked']} 条一致")
    print(f"  参考统计    {report['reference_checked']} 组一致")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="按 clean-v1 构建 DuckDB 数据库并自检")
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="clean-v1 交付目录")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA, help="data.schema.json 路径")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="输出 DuckDB 文件")
    args = parser.parse_args(argv)
    try:
        report = import_dataset(args.source, args.schema, args.db)
    except ImportCheckError as exc:
        print(f"导入自检失败：{exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # 环境或 IO 异常
        print(f"导入失败：{exc}", file=sys.stderr)
        return 1
    _print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
