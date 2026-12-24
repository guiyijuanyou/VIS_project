"""真实数据查询测试：clean-v1 导入与六个基础接口（B1/B2）。

用仓库内的 clean-v1 产物临时建库，逐条核对 reference_checks 与 V5 第 4 节的验收数字。
"""

from __future__ import annotations

import json
import sys
import types
from collections.abc import Iterator
from pathlib import Path

import duckdb
import pytest
from fastapi.testclient import TestClient

from backend.app.core.errors import not_found
from backend.app.main import app
from backend.app.services import repository
from backend.scripts.import_data import (
    DEFAULT_SCHEMA,
    DEFAULT_SOURCE,
    ImportCheckError,
    import_dataset,
    validate_records,
)
from backend.scripts.recompute_check import recompute_all

PARQUET = DEFAULT_SOURCE / "jobs_clean.parquet"
pytestmark = pytest.mark.skipif(not PARQUET.is_file(), reason="clean-v1 数据未检出")

REFERENCE = json.loads((DEFAULT_SOURCE / "reference_checks.json").read_text(encoding="utf-8"))
AC09_LEFT = "bfbc45b05c5a4425210cd2cb3d84ae09GC"
AC09_RIGHT = "c9a30a5443d04270fb0f49d437c3376bAy"


@pytest.fixture(scope="session")
def real_report(tmp_path_factory: pytest.TempPathFactory) -> tuple[dict, str]:
    db_path = tmp_path_factory.mktemp("real") / "vis.duckdb"
    report = import_dataset(DEFAULT_SOURCE, DEFAULT_SCHEMA, db_path)
    return report, str(db_path)


@pytest.fixture(scope="module")
def client(real_report: tuple[dict, str]) -> Iterator[TestClient]:
    _, db_path = real_report
    mp = pytest.MonkeyPatch()
    mp.setenv("VIS_DB_PATH", db_path)
    mp.setenv("APP_ALLOW_MOCK", "0")
    with TestClient(app) as test_client:
        yield test_client
    mp.undo()


def test_import_report_counts(real_report: tuple[dict, str]) -> None:
    report, _ = real_report
    assert report["data_version"] == "clean-v1"
    assert report["row_count"] == 430664
    assert report["duplicate_count"] == 53
    assert report["spot_checked"] == 10
    assert report["reference_checked"] == len(REFERENCE)
    assert report["schema_checked"] >= 250


def _query_params(filters: dict) -> list[tuple[str, str]]:
    return [(key, value) for key, values in filters.items() for value in values]


@pytest.mark.parametrize("case", REFERENCE, ids=lambda case: str(case["filters"] or "all"))
def test_overview_matches_reference_checks(client: TestClient, case: dict) -> None:
    response = client.get("/api/v1/overview", params=_query_params(case["filters"]))
    assert response.status_code == 200
    body = response.json()
    assert body["data_version"] == "clean-v1"
    assert body["meta"]["scope"] == "filtered"
    data = body["data"]
    assert data["total_records"] == case["total_records"]
    assert data["company_count"] == case["company_count"]
    assert data["job_count"] == case["job_count"]
    assert data["salary_valid_count"] == case["salary_valid_count"]
    if case["salary_median"] is None:
        assert data["salary_median"] is None
    else:
        assert data["salary_median"] == pytest.approx(case["salary_median"], abs=1e-8)


def test_or_and_semantics_match_v5(client: TestClient) -> None:
    params = [("city", "F047"), ("city", "P949"), ("company_type", "type_BLfSmG")]
    data = client.get("/api/v1/overview", params=params).json()["data"]
    assert data["total_records"] == 4300
    assert data["salary_valid_count"] == 4048

    body = client.get("/api/v1/overview", params=params).json()
    assert body["meta"]["filters"]["city"] == ["F047", "P949"]
    assert body["meta"]["filters"]["company_type"] == ["type_BLfSmG"]


def test_unknown_code_is_zero_result(client: TestClient) -> None:
    data = client.get("/api/v1/overview", params={"city": "NO_SUCH_CITY"}).json()["data"]
    assert data == {
        "total_records": 0,
        "company_count": 0,
        "job_count": 0,
        "salary_valid_count": 0,
        "salary_median": None,
    }


def test_case_sensitive_education(client: TestClient) -> None:
    upper = client.get("/api/v1/overview", params={"education": "GI"}).json()["data"]
    lower = client.get("/api/v1/overview", params={"education": "Gi"}).json()["data"]
    assert upper["total_records"] == 136346
    assert lower["total_records"] == 13
    assert lower["salary_valid_count"] == 0
    assert lower["salary_median"] is None


def test_no_salary_region_keeps_publish_count(client: TestClient) -> None:
    items = client.get("/api/v1/regions", params={"education": "Gi"}).json()["data"]["items"]
    assert items
    for item in items:
        assert item["total_records"] > 0
        assert item["salary_valid_count"] == 0
        assert item["salary"] is None
        assert item["small_sample"] is True


def test_regions_cover_all_and_sorted(client: TestClient) -> None:
    items = client.get("/api/v1/regions").json()["data"]["items"]
    assert len(items) == 371
    keys = [(-item["total_records"], item["city"]) for item in items]
    assert keys == sorted(keys)

    f047 = next(item for item in items if item["city"] == "F047")
    assert f047["total_records"] == 25780
    assert f047["company_count"] == 18970
    assert f047["salary_valid_count"] == 24898
    assert f047["salary"]["median"] == pytest.approx(11.0)
    assert f047["salary"]["min"] <= f047["salary"]["q1"] <= f047["salary"]["median"]
    assert f047["salary"]["median"] <= f047["salary"]["q3"] <= f047["salary"]["max"]
    assert f047["small_sample"] is False


def test_pagination_last_and_beyond_page(client: TestClient) -> None:
    first = client.get("/api/v1/records", params={"page": 1, "page_size": 20}).json()["data"]
    second = client.get("/api/v1/records", params={"page": 2, "page_size": 20}).json()["data"]
    last = client.get("/api/v1/records", params={"page": 21534, "page_size": 20}).json()["data"]
    beyond = client.get("/api/v1/records", params={"page": 21535, "page_size": 20}).json()["data"]

    assert first["total"] == last["total"] == beyond["total"] == 430664
    assert len(first["items"]) == 20 and len(second["items"]) == 20
    assert len(last["items"]) == 4
    assert [item["source_row"] for item in last["items"]] == [430662, 430663, 430664, 430665]
    assert beyond["items"] == []

    ids_first = {item["record_id"] for item in first["items"]}
    ids_second = {item["record_id"] for item in second["items"]}
    assert ids_first.isdisjoint(ids_second)
    rows = [item["source_row"] for item in first["items"] + second["items"]]
    assert rows == sorted(rows)


def test_records_filters_and_fields(client: TestClient) -> None:
    data = client.get(
        "/api/v1/records", params={"city": "F047", "education": "GI", "page_size": 5}
    ).json()["data"]
    assert data["total"] == 6324
    assert len(data["items"]) == 5
    for item in data["items"]:
        assert item["city"] == "F047"
        assert item["education"] == "GI"
        assert item["record_id"].endswith(f":second_data:{item['source_row']}")
        assert item["salary_status"] in {"valid_range", "missing", "unparsed", "invalid_range", "unsupported_unit", "one_sided"}
    assert [item["source_row"] for item in data["items"]] == sorted(
        item["source_row"] for item in data["items"]
    )


def test_profile_matches_reference(client: TestClient) -> None:
    data = client.get("/api/v1/jobs/profile", params={"job_title": AC09_LEFT}).json()["data"]
    assert data["job_title"] == AC09_LEFT
    assert data["label"] == AC09_LEFT
    assert data["total_records"] == 3358
    assert data["salary"]["valid_count"] == 3329
    assert data["salary"]["median"] == pytest.approx(7.5)
    assert data["salary"]["q1"] == pytest.approx(5.5)
    assert data["salary"]["q3"] == pytest.approx(9.0)

    for name in ("city", "company_type", "education", "experience"):
        distribution = data["distributions"][name]
        assert distribution["denominator"] == data["total_records"]
        assert sum(item["count"] for item in distribution["items"]) == data["total_records"]
        total_share = sum(item["share"] for item in distribution["items"])
        assert total_share == pytest.approx(1.0, abs=1e-9)
        for item in distribution["items"]:
            assert item["share"] == pytest.approx(item["count"] / data["total_records"], abs=1e-12)


def test_profile_unknown_job_is_404(client: TestClient) -> None:
    response = client.get("/api/v1/jobs/profile", params={"job_title": "NO_SUCH_JOB"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_meta_has_real_options_and_candidates(client: TestClient) -> None:
    data = client.get("/api/v1/meta").json()["data"]
    assert len(data["filter_options"]["city"]) == 371
    assert len(data["filter_options"]["company_type"]) == 158
    assert len(data["filter_options"]["education"]) == 12
    assert len(data["filter_options"]["experience"]) == 10
    cities = [item["value"] for item in data["filter_options"]["city"]]
    assert cities == sorted(cities)
    assert data["capabilities"] == {
        "real_names": False,
        "geo": False,
        "time_series": False,
        "skills": False,
    }
    assert data["sample_threshold"] == 30
    assert data["analysis_version"] == "analysis-v1"
    candidates = [item["value"] for item in data["distance_candidates"]]
    assert len(candidates) == 20
    assert AC09_LEFT in candidates and AC09_RIGHT in candidates


def test_job_options_search_and_order(client: TestClient) -> None:
    page = client.get("/api/v1/options/jobs", params={"page": 1, "page_size": 3}).json()["data"]
    assert page["total"] == 169540
    assert page["items"][0]["job_title"] == AC09_LEFT
    assert page["items"][0]["total_records"] == 3358

    found = client.get("/api/v1/options/jobs", params={"q": "bfbc"}).json()["data"]
    assert found["total"] >= 1
    assert all("bfbc" in item["job_title"] for item in found["items"])

    upper = client.get("/api/v1/options/jobs", params={"q": "BFBC"}).json()["data"]
    assert upper["total"] == 0


def test_missing_database_returns_503(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("VIS_DB_PATH", str(tmp_path / "missing.duckdb"))
    monkeypatch.setenv("APP_ALLOW_MOCK", "0")
    response = TestClient(app).get("/api/v1/overview")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "DATA_NOT_READY"


def test_import_rejects_hash_mismatch(tmp_path) -> None:
    parquet = tmp_path / "jobs_clean.parquet"
    connection = duckdb.connect()
    connection.execute(
        """
        COPY (
            SELECT 'id:1' AS record_id, 2 AS source_row, 'J' AS job_title, 'C' AS city,
                   'E1' AS experience, 'GI' AS education, 'co' AS company, 'I1' AS company_type,
                   '5-6K' AS salary_raw, 5.0 AS salary_lower, 6.0 AS salary_upper, 5.5 AS salary_mid,
                   'K' AS salary_unit, NULL::INTEGER AS pay_months, 'valid_range' AS salary_status,
                   FALSE AS is_extra_duplicate
        ) TO ? (FORMAT PARQUET)
        """,
        [str(parquet)],
    )
    connection.close()
    manifest = {
        "data_version": "clean-v1",
        "schema_version": "1.0",
        "output_count": 1,
        "extra_duplicate_count": 0,
        "output_sha256": "0" * 64,
        "duplicate_policy": "keep_all",
        "salary_basis": "quoted_range_midpoint",
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    target = tmp_path / "out.duckdb"
    with pytest.raises(ImportCheckError, match="校验值"):
        import_dataset(tmp_path, DEFAULT_SCHEMA, target)
    assert not target.exists()
    assert not list(tmp_path.glob("*.building*"))


def test_schema_validation_rejects_bad_record() -> None:
    schema = json.loads(DEFAULT_SCHEMA.read_text(encoding="utf-8"))
    with pytest.raises(ImportCheckError, match="schema"):
        validate_records(schema, [{"record_id": "x", "source_row": 1}])


# ---------------------------------------------------------------- B3 适配层与独立复算


def _fake_analysis_module() -> types.ModuleType:
    """按 docs/api/analysis_service.md 约定的假模块，用于验证 B 侧接线。"""
    module = types.ModuleType("backend.app.services.analysis")

    def load_meta():
        return "fake-v1", [{"value": "FAKE", "label": "FAKE"}]

    def job_distance(job_titles):
        size = len(job_titles)
        matrix = [[0.0 if i == j else 0.5 for j in range(size)] for i in range(size)]
        return {
            "job_titles": job_titles,
            "matrix": matrix,
            "components": [
                {
                    "left": job_titles[0],
                    "right": job_titles[1],
                    "industry": 0.5,
                    "region": 0.5,
                    "education": 0.5,
                    "experience": 0.5,
                    "salary": 0.5,
                    "total": 0.5,
                }
            ]
            if size >= 2
            else [],
            "method": {
                "name": "fake",
                "version": "1.0",
                "dimensions": ["industry", "region", "education", "experience", "salary"],
                "weights": {key: 0.2 for key in ("industry", "region", "education", "experience", "salary")},
                "salary_reference": {"lower": 3.5, "upper": 22.5},
                "reference_scope": "global",
                "min_salary_samples": 30,
            },
            "analysis_version": "fake-v1",
        }

    def region_similar(city, limit):
        if city == "NO_SUCH_CITY":
            raise not_found("地区代码不存在", field="city")
        return {
            "city": city,
            "items": [{"city": "K115", "similarity": 0.85, "total_records": 100}][:limit],
            "method": "1-TV；基于全局行业发布结构，不含薪资项",
            "analysis_version": "fake-v1",
        }

    module.load_meta = load_meta
    module.job_distance = job_distance
    module.region_similar = region_similar
    return module


def test_algorithm_routes_503_without_analysis_module(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "backend.app.services.analysis", None)
    distance = client.get(
        "/api/v1/jobs/distance",
        params=[("job_title", AC09_LEFT), ("job_title", AC09_RIGHT)],
    )
    assert distance.status_code == 503
    assert distance.json()["error"]["code"] == "DATA_NOT_READY"

    similar = client.get("/api/v1/regions/similar", params={"city": "F047"})
    assert similar.status_code == 503
    assert similar.json()["error"]["code"] == "DATA_NOT_READY"


def test_distance_route_passes_through_analysis_module(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "backend.app.services.analysis", _fake_analysis_module())
    response = client.get(
        "/api/v1/jobs/distance", params=[("job_title", "B"), ("job_title", "A")]
    )
    assert response.status_code == 200
    body = response.json()
    assert body["meta"]["scope"] == "global"
    assert body["meta"]["filters"] is None
    assert body["data"]["job_titles"] == ["B", "A"]
    assert body["data"]["matrix"] == [[0.0, 0.5], [0.5, 0.0]]
    assert body["data"]["components"][0]["total"] == 0.5
    assert body["data"]["analysis_version"] == "fake-v1"


def test_similar_route_passes_through_analysis_module(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "backend.app.services.analysis", _fake_analysis_module())
    ok = client.get("/api/v1/regions/similar", params={"city": "F047", "limit": 5})
    assert ok.status_code == 200
    assert ok.json()["data"]["items"][0]["city"] == "K115"

    missing = client.get("/api/v1/regions/similar", params={"city": "NO_SUCH_CITY"})
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"


def test_meta_uses_analysis_load_meta(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "backend.app.services.analysis", _fake_analysis_module())
    data = client.get("/api/v1/meta").json()["data"]
    assert data["analysis_version"] == "fake-v1"
    assert [item["value"] for item in data["distance_candidates"]] == ["FAKE"]


def test_independent_recompute_matches_analysis_v1(real_report: tuple[dict, str]) -> None:
    _, db_path = real_report
    report = recompute_all(Path(db_path))
    assert report["passed"] is True
    assert report["job_pair"]["max_diff"] <= 1e-8
    assert report["region_pair"]["diff"] <= 1e-8


def test_salary_filters_keep_only_valid_records(client: TestClient) -> None:
    cases = [
        ({"salary_min": 20}, 35466, 24.5),
        ({"salary_max": 10}, 297133, 6.5),
        ({"salary_min": 7.5, "salary_max": 7.5}, 34685, 7.5),
    ]
    for params, total, median in cases:
        data = client.get("/api/v1/overview", params=params).json()["data"]
        assert data["total_records"] == total
        assert data["salary_valid_count"] == total
        assert data["salary_median"] == pytest.approx(median, abs=1e-8)


def test_empty_profile_keeps_salary_object_shape(client: TestClient) -> None:
    data = client.get(
        "/api/v1/jobs/profile",
        params={"job_title": AC09_LEFT, "city": "__not_a_city__"},
    ).json()["data"]
    assert data["total_records"] == 0
    assert data["salary"] == {
        "valid_count": 0,
        "q1": None,
        "median": None,
        "q3": None,
        "min": None,
        "max": None,
    }
    for name in ("city", "company_type", "education", "experience"):
        assert data["distributions"][name] == {"denominator": 0, "items": []}


def test_validate_database_rejects_manifest_mismatch(
    monkeypatch: pytest.MonkeyPatch, real_report: tuple[dict, str], tmp_path
) -> None:
    _, db_path = real_report
    monkeypatch.setenv("VIS_DB_PATH", db_path)
    manifest = json.loads((DEFAULT_SOURCE / "manifest.json").read_text(encoding="utf-8"))
    manifest["output_sha256"] = "0" * 64
    fake_manifest = tmp_path / "manifest.json"
    fake_manifest.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr("backend.app.settings.MANIFEST_PATH", fake_manifest)
    with pytest.raises(RuntimeError, match="不一致"):
        repository.validate_database()


def test_validate_database_rejects_corrupt_db(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    corrupt = tmp_path / "corrupt.duckdb"
    corrupt.write_bytes(b"not a duckdb file")
    monkeypatch.setenv("VIS_DB_PATH", str(corrupt))
    with pytest.raises(RuntimeError, match="无法读取"):
        repository.validate_database()


def test_analysis_module_internal_import_error_not_masked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_import(name: str):
        raise ModuleNotFoundError("No module named 'some_dep'", name="some_dep")

    monkeypatch.setattr(repository.importlib, "import_module", fake_import)
    with pytest.raises(ModuleNotFoundError) as excinfo:
        repository._analysis_module()
    assert excinfo.value.name == "some_dep"
