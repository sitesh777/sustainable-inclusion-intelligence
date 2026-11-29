import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, _score_business, _score_individual, models

@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_ready_and_artifacts(client):
    assert client.get("/health").status_code == 200
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["models_loaded"] == 4
    assert ready.json()["runtime_manifest"]["verified_files"] >= 7
    assert len(models()) == 4
    expected = ["age", "female", "educ", "inc_q", "emp_in", "urbanicity"]
    for model in models().values():
        assert list(model.feature_names_in_) == expected
        encoder = model.named_steps["preprocessor"].named_transformers_["categorical"].named_steps["encoder"]
        assert [list(values) for values in encoder.categories_] == [[1.0, 2.0], [1.0, 2.0, 3.0], [1.0, 2.0, 3.0, 4.0, 5.0], [1.0, 2.0], [1.0, 2.0]]


def test_all_four_models_predict(client):
    result = client.post("/api/v1/predictions/individual", json={"age": 35, "female": 1, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1})
    assert result.status_code == 200
    assert set(result.json()["predictions"]) == {"has_account", "formal_savings", "formal_borrowing", "uses_digital_payment"}
    assert all(0 <= item["probability"] <= 1 for item in result.json()["predictions"].values())


def test_prediction_input_validation(client):
    response = client.post("/api/v1/predictions/individual", json={"age": 14, "female": 1, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1})
    assert response.status_code == 422
    response = client.post("/api/v1/predictions/individual", json={"age": 35, "female": 1, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1, "account": 1})
    assert response.status_code == 422
    response = client.post("/api/v1/predictions/individual", json={"age": 35, "female": 7, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1})
    assert response.status_code == 422


def test_scores_validate_and_respect_boundaries(client):
    assert _score_individual(1, 0)["score"] == 0
    assert _score_individual(0, 100)["score"] == 100
    assert _score_business(1, 0, 0)["score"] == 0
    assert _score_business(0, 100, 100)["score"] == 100
    assert client.post("/api/v1/scores/individual", json={"account_access_probability": 1.5, "green_context_score": 30}).status_code == 422
    assert client.post("/api/v1/scores/individual", json={"account_access_probability": None, "green_context_score": 30}).status_code == 422
    assert client.post("/api/v1/scores/individual", json={"account_access_probability": 0.6, "green_context_score": 40}).status_code == 200
    assert client.post("/api/v1/scores/business", json={"credit_access_probability": 0.6, "resource_efficiency_score": 40, "green_context_score": 50}).json()["scenario_only"] is True
    assert client.post("/api/v1/scores/business", json={"credit_access_probability": 0.6, "resource_efficiency_score": 101, "green_context_score": 50}).status_code == 422


def test_score_monotonicity_weights_and_reproducibility():
    # Individual score decreases with access probability and increases with green context.
    assert _score_individual(0.8, 40)["score"] < _score_individual(0.2, 40)["score"]
    assert _score_individual(0.5, 20)["score"] < _score_individual(0.5, 80)["score"]
    assert _score_individual(0.3, 55) == _score_individual(0.3, 55)
    # Business component weights sum to 1 and each input has its stated direction.
    result = _score_business(0.5, 50, 50)
    assert result["score"] == 50
    assert _score_business(0.8, 50, 50)["score"] < result["score"]
    assert _score_business(0.5, 60, 50)["score"] > result["score"]
    assert _score_business(0.5, 50, 60)["score"] > result["score"]


def test_country_search_detail_compare_and_missing_data(client):
    response = client.get("/api/v1/countries?search=IND&limit=20")
    assert response.status_code == 200
    india = next(item for item in response.json()["items"] if item["iso3"] == "IND")
    detail = client.get("/api/v1/countries/IND")
    assert detail.status_code == 200
    assert detail.json()["country"]["iso3"] == "IND"
    assert client.get("/api/v1/countries/compare", params=[("iso3", "IND"), ("iso3", "KEN")]).status_code == 200
    assert client.get("/api/v1/countries/ZZZ").status_code == 404
    assert "vulnerability" in india
    assert client.get("/api/v1/countries?search=%5B").status_code == 200
    assert client.get("/api/v1/countries?sort=private_file_path").status_code == 422
    assert client.get("/api/v1/countries/compare", params=[("iso3", "IND"), ("iso3", "IND")]).status_code == 400


def test_dashboard_sources_quality_and_report_exports(client):
    assert client.get("/api/v1/metadata").status_code == 200
    assert client.get("/api/v1/dashboard/summary").status_code == 200
    assert client.get("/api/v1/dashboard/trends").status_code == 200
    models = client.get("/api/v1/models/metrics").json()["models"]
    assert len(models) == 4
    assert models[0]["training_data"]["test_countries"] == 28
    assert client.get("/api/v1/data/sources").json()["items"]
    assert client.get("/api/v1/data/quality").json()["items"]
    for kind in ("quality", "models", "sources", "countries"):
        exported = client.get(f"/api/v1/reports/download?kind={kind}")
        assert exported.status_code == 200
        assert exported.headers["content-type"].startswith("text/csv")
        assert "attachment; filename=" in exported.headers["content-disposition"]


def test_generated_model_insights_expose_comparison_subgroups_and_gaps(client):
    result = client.get("/api/v1/models/insights")
    assert result.status_code == 200
    payload = result.json()
    assert len(payload["comparison"]) == 4
    assert all(
        {"cv_pr_auc_mean", "cv_pr_auc_sd", "heldout_pr_auc", "heldout_brier", "threshold", "selection_decision", "selection_reason"}
        <= set(item)
        for item in payload["comparison"]
    )
    borrowing = next(item for item in payload["comparison"] if item["target"] == "formal_borrowing")
    assert "lowest held-out PR-AUC" in borrowing["difficulty_statement"]
    assert borrowing["positive"] > 0
    assert payload["importance"]
    assert {"sex_code", "income_quintile", "education_code", "residence_code", "age_band", "sex_by_income"} <= {
        row["dimension"] for row in payload["subgroups"]
    }
    assert payload["error_rate_gaps"]
    assert "not a fairness determination" in payload["notes"]["subgroups"]
    assert set(payload["pr_curves"]) == {item["target"] for item in payload["comparison"]}
    assert all(points for points in payload["pr_curves"].values())
    assert "out-of-fold development predictions" in payload["notes"]["pr_view"]


def test_business_aggregate_claims_aggregation(client):
    result = client.get("/api/v1/business/aggregate?country=IND&limit=3&offset=0")
    assert result.status_code == 200
    assert result.json()["level"] == "country-survey aggregates"
    assert len(result.json()["items"]) <= 3
    assert result.json()["total"] >= len(result.json()["items"])
    assert "No firm-level" in result.json()["note"]
    india = client.get("/api/v1/business/aggregate?country=India&year=2022&limit=500").json()
    assert india["items"]
    assert all(row["country"] == "India" for row in india["items"])
    assert all({"cut", "subcut", "method", "sector_MS"} <= set(row) for row in india["items"])
    assert len({(row["cabr"], row["year"], row["indicator"], row["cut"], row["subcut"], row["method"], row["sector_MS"]) for row in india["items"]}) == len(india["items"])
    assert any(row["value"] is None for row in india["items"])
    assert client.get("/api/v1/business/aggregate?country=India&year=1800").json()["items"] == []


def test_request_guard_and_response_security_headers(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-request-id"]
    assert response.headers["x-content-type-options"] == "nosniff"
    oversized = client.post("/api/v1/predictions/individual", content=b" " * (64 * 1024 + 1), headers={"content-type": "application/json"})
    assert oversized.status_code == 413


def test_country_ranking_accepts_every_documented_sort_field(client):
    import json
    from pathlib import Path
    from backend.app.main import COUNTRY_SORT_FIELDS

    config_path = (
        Path(__file__).resolve().parents[2]
        / "frontend"
        / "src"
        / "lib"
        / "country-sort-fields.json"
    )
    shared_fields = tuple(json.loads(config_path.read_text(encoding="utf-8"))["fields"])
    assert COUNTRY_SORT_FIELDS == shared_fields
    schema = client.get("/openapi.json").json()
    sort_param = next(
        param
        for param in schema["paths"]["/api/v1/countries"]["get"]["parameters"]
        if param["name"] == "sort"
    )
    assert tuple(sort_param["schema"]["enum"]) == shared_fields

    for field in shared_fields:
        response = client.get("/api/v1/countries", params={"sort": field, "limit": 2})
        assert response.status_code == 200, field
        assert len(response.json()["items"]) <= 2


def test_findex_digital_payment_regression_for_known_country(client):
    india = client.get("/api/v1/countries/IND").json()["country"]
    assert india["findex_year"] == 2024
    assert india["account_ownership_pct"] is not None
    assert india["digital_payment_pct"] is not None
    assert india["digital_payment_observed_n"] > 0
    assert india["sii_index"] is not None


def test_korea_country_index_findex_and_field_year_regression(client):
    korea = client.get("/api/v1/countries/KOR").json()["country"]
    assert korea["epi_score"] == 52.65
    assert korea["nd_gain"] == pytest.approx(68.2909, abs=0.001)
    assert korea["branches_per_100k_adults"] == pytest.approx(12.3936, abs=0.001)
    assert korea["branches_per_100k_adults_year"] == 2024
    assert korea["atms_per_100k_adults"] is not None
    assert korea["atms_per_100k_adults_year"] == 2023
    assert korea["account_ownership_pct"] == pytest.approx(96.8949, abs=0.001)
    # The Findex 2024 source contains no usable digital-payment observation for KOR.
    assert korea["digital_payment_pct"] is None
    assert korea["digital_payment_observed_n"] == 0
    assert korea["financial_access_coverage"] == 3
    assert korea["sustainability_coverage"] == 3
    assert korea["sii_index"] is not None
    index = client.get("/api/v1/country-index").json()
    assert any(row["iso3"] == "KOR" and row["sii_index"] is not None for row in index["items"])


def test_invalid_inputs_use_consistent_error_envelope(client):
    for response in (
        client.get("/api/v1/countries?sort=not-a-field"),
        client.post("/api/v1/scores/individual", json={"green_context_score": 400}),
    ):
        assert response.status_code == 422
        assert "detail" in response.json()
        assert response.json()["request_id"]


def test_every_api_route_has_happy_and_invalid_path_coverage(client):
    profile = {"age": 35, "female": 1, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1}
    routes = [
        ("GET", "/health", None), ("GET", "/ready", None),
        ("GET", "/api/v1/metadata", None), ("GET", "/api/v1/models", None),
        ("GET", "/api/v1/models/metrics", None), ("GET", "/api/v1/models/insights", None),
        ("POST", "/api/v1/predictions/individual", profile),
        ("POST", "/api/v1/explanations/individual", profile),
        ("POST", "/api/v1/scores/individual", {"account_access_probability": .5, "green_context_score": 50}),
        ("POST", "/api/v1/scores/business", {"credit_access_probability": .5, "resource_efficiency_score": 50, "green_context_score": 50}),
        ("GET", "/api/v1/countries?limit=1", None), ("GET", "/api/v1/country-index", None),
        ("GET", "/api/v1/recommendations", None),
        ("GET", "/api/v1/countries/compare?iso3=KOR&iso3=IND", None),
        ("GET", "/api/v1/countries/KOR", None), ("GET", "/api/v1/dashboard/summary", None),
        ("GET", "/api/v1/dashboard/trends", None), ("GET", "/api/v1/data/sources", None),
        ("GET", "/api/v1/data/quality", None),
        ("GET", "/api/v1/business/aggregate?limit=1", None),
        ("GET", "/api/v1/reports/download?kind=quality", None),
    ]
    for method, path, payload in routes:
        response = client.request(method, path, json=payload)
        assert response.status_code == 200, (method, path, response.text[:300])
        if method == "GET":
            invalid = client.post(path)
            assert invalid.status_code == 405, (path, invalid.status_code)
        else:
            invalid = client.post(path, json={})
            assert invalid.status_code == 422, (path, invalid.status_code)
            assert invalid.json().get("request_id")

    # Explicit invalid-input checks for parameterized GET endpoints
    invalid_gets = [
        ("/api/v1/countries?sort=invalid_field", 422),
        ("/api/v1/countries?limit=0", 422),
        ("/api/v1/countries/compare?iso3=KOR", 422),
        ("/api/v1/countries/ZZZ", 404),
        ("/api/v1/business/aggregate?year=notanint", 422),
        ("/api/v1/reports/download?kind=invalid", 422),
    ]
    for path, expected_status in invalid_gets:
        invalid = client.get(path)
        assert invalid.status_code == expected_status, (path, invalid.status_code)
        assert "detail" in invalid.json()
        assert invalid.json().get("request_id")


@pytest.mark.parametrize("origin", ["http://localhost:3000", "http://127.0.0.1:3000"])
def test_frontend_cors_preflight_supports_both_local_origins(client, origin):
    response = client.options(
        "/api/v1/countries",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
