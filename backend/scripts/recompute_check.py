r"""独立复算一对职位距离与一对地区相似度（B3）。

不调用 A 的算法脚本，也不经过 D 的读取模块：直接从 clean-v1 的 DuckDB 记录按
analysis_manifest 的方法重算，再与 analysis-v1 的结果按 1e-8 容差比对。

用法：
  .\.venv\Scripts\python.exe backend\scripts\recompute_check.py
  .\.venv\Scripts\python.exe backend\scripts\recompute_check.py --db backend\data\vis.duckdb
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DB = PROJECT_ROOT / "backend" / "data" / "vis.duckdb"
DEFAULT_ANALYSIS = PROJECT_ROOT / "data" / "processed" / "analysis-v1"
TOLERANCE = 1e-8

# AC-09 的两个真实职位；AC-10 的目标地区，对比其最相似地区。
JOB_PAIR = ("bfbc45b05c5a4425210cd2cb3d84ae09GC", "c9a30a5443d04270fb0f49d437c3376bAy")
TARGET_CITY = "F047"

DIMENSIONS = (
    ("industry", "company_type"),
    ("region", "city"),
    ("education", "education"),
    ("experience", "experience"),
)


def _total(connection: duckdb.DuckDBPyConnection, key_column: str, value: str) -> int:
    row = connection.execute(
        f"SELECT count(*) FROM records WHERE {key_column} = ?", [value]
    ).fetchone()
    return int(row[0])


def _total_variation(
    connection: duckdb.DuckDBPyConnection,
    left: str,
    right: str,
    column: str,
    key_column: str,
) -> float:
    """0.5 * Σ|p_i - q_i|；缺失类别计入各自分母，分母为对象全部记录数。"""
    rows = connection.execute(
        f"""
        SELECT {column},
               count(*) FILTER (WHERE {key_column} = ?) AS left_count,
               count(*) FILTER (WHERE {key_column} = ?) AS right_count
        FROM records
        WHERE {key_column} IN (?, ?)
        GROUP BY {column}
        """,
        [left, right, left, right],
    ).fetchall()
    left_total = _total(connection, key_column, left)
    right_total = _total(connection, key_column, right)
    return 0.5 * sum(
        abs((left_count or 0) / left_total - (right_count or 0) / right_total)
        for _, left_count, right_count in rows
    )


def _salary_median(connection: duckdb.DuckDBPyConnection, job_title: str) -> float | None:
    row = connection.execute(
        """
        SELECT quantile_cont(salary_mid, 0.5)
        FROM records
        WHERE job_title = ? AND salary_status = 'valid_range' AND salary_unit = 'K'
        """,
        [job_title],
    ).fetchone()
    return None if row[0] is None else float(row[0])


def recompute_job_pair(
    connection: duckdb.DuckDBPyConnection,
    analysis_dir: Path = DEFAULT_ANALYSIS,
    left: str = JOB_PAIR[0],
    right: str = JOB_PAIR[1],
) -> dict:
    manifest = json.loads((analysis_dir / "analysis_manifest.json").read_text(encoding="utf-8"))
    distance_doc = json.loads((analysis_dir / "job_distance.json").read_text(encoding="utf-8"))
    reference = manifest["salary_reference"]
    span = float(reference["upper"]) - float(reference["lower"])
    if span <= 0:
        raise ValueError("salary_reference 上下界之差必须大于 0")

    computed: dict[str, float] = {}
    for key, column in DIMENSIONS:
        computed[key] = _total_variation(connection, left, right, column, "job_title")

    left_median = _salary_median(connection, left)
    right_median = _salary_median(connection, right)
    if left_median is None or right_median is None:
        raise ValueError("参考职位缺少有效薪资，无法复算 salary 维度")
    computed["salary"] = min(1.0, abs(left_median - right_median) / span)
    computed["total"] = (
        sum(computed[key] for key, _ in DIMENSIONS) + computed["salary"]
    ) / (len(DIMENSIONS) + 1)

    component = next(
        item
        for item in distance_doc["components"]
        if {item["left"], item["right"]} == {left, right}
    )
    expected = {key: float(component[key]) for key in ("industry", "region", "education", "experience", "salary", "total")}
    diffs = {key: abs(computed[key] - expected[key]) for key in expected}
    return {
        "left": left,
        "right": right,
        "computed": computed,
        "expected": expected,
        "diffs": diffs,
        "max_diff": max(diffs.values()),
        "passed": max(diffs.values()) <= TOLERANCE,
    }


def recompute_region_pair(
    connection: duckdb.DuckDBPyConnection,
    analysis_dir: Path = DEFAULT_ANALYSIS,
    city: str = TARGET_CITY,
) -> dict:
    similarity_doc = json.loads(
        (analysis_dir / "region_similarity.json").read_text(encoding="utf-8")
    )
    entry = next(item for item in similarity_doc["regions"] if item["city"] == city)
    top = entry["items"][0]
    other = top["city"]
    tv = _total_variation(connection, city, other, "company_type", "city")
    computed = 1.0 - tv
    expected = float(top["similarity"])
    diff = abs(computed - expected)
    return {
        "city": city,
        "other": other,
        "computed": computed,
        "expected": expected,
        "diff": diff,
        "passed": diff <= TOLERANCE,
    }


def recompute_all(
    db: Path = DEFAULT_DB,
    analysis_dir: Path = DEFAULT_ANALYSIS,
    left: str = JOB_PAIR[0],
    right: str = JOB_PAIR[1],
    city: str = TARGET_CITY,
) -> dict:
    if not Path(db).is_file():
        raise FileNotFoundError(f"数据库不存在：{db}；请先运行 backend/scripts/import_data.py")
    connection = duckdb.connect(str(db), read_only=True)
    try:
        job_pair = recompute_job_pair(connection, analysis_dir, left, right)
        region_pair = recompute_region_pair(connection, analysis_dir, city)
    finally:
        connection.close()
    return {
        "job_pair": job_pair,
        "region_pair": region_pair,
        "tolerance": TOLERANCE,
        "passed": job_pair["passed"] and region_pair["passed"],
    }


def _print_report(report: dict) -> None:
    job = report["job_pair"]
    print(f"职位距离复算：{job['left']} ↔ {job['right']}")
    for key in ("industry", "region", "education", "experience", "salary", "total"):
        print(
            f"  {key:<10} 复算 {job['computed'][key]:.16f}  参考 {job['expected'][key]:.16f}"
            f"  差值 {job['diffs'][key]:.2e}"
        )
    region = report["region_pair"]
    print(f"地区相似度复算：{region['city']} ↔ {region['other']}")
    print(
        f"  相似度    复算 {region['computed']:.16f}  参考 {region['expected']:.16f}"
        f"  差值 {region['diff']:.2e}"
    )
    print("独立复算通过" if report["passed"] else "独立复算失败：差值超过 1e-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="独立复算一对职位距离与一对地区相似度")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--analysis-dir", type=Path, default=DEFAULT_ANALYSIS)
    parser.add_argument("--left", default=JOB_PAIR[0], help="左职位代码")
    parser.add_argument("--right", default=JOB_PAIR[1], help="右职位代码")
    parser.add_argument("--city", default=TARGET_CITY, help="目标地区代码")
    args = parser.parse_args(argv)
    try:
        report = recompute_all(args.db, args.analysis_dir, args.left, args.right, args.city)
    except Exception as exc:
        print(f"复算失败：{exc}", file=sys.stderr)
        return 1
    _print_report(report)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
