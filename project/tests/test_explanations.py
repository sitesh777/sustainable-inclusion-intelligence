"""B2 / C2 / C4 - per-request driver explanations reconcile exactly with the model."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.app.main import (
    EXPLANATION_REFERENCE_HASH_PATH,
    EXPLANATION_REFERENCE_PATH,
    app,
    explanation_reference,
    models,
)
from src.explain.drivers import ASSOCIATION_NOTE, explain_row
from src.models.findex_common import DRIVER_LABELS, TARGETS
from src.models.findex_common import sha256_file
from src.runtime_integrity import sha256_runtime_asset

ROOT = Path(__file__).resolve().parents[1]

PROFILES = [
    {"age": 18, "female": 1, "educ": 1, "inc_q": 1, "emp_in": 2, "urbanicity": 2},
    {"age": 34, "female": 2, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1},
    {"age": 57, "female": 1, "educ": 3, "inc_q": 5, "emp_in": 1, "urbanicity": 1},
    {"age": 82, "female": 2, "educ": 2, "inc_q": 2, "emp_in": 2, "urbanicity": 2},
]


def test_explanation_reference_is_hash_pinned_to_the_artifacts():
    assert EXPLANATION_REFERENCE_PATH.is_file()
    assert EXPLANATION_REFERENCE_HASH_PATH.is_file()
    digest = sha256_runtime_asset(EXPLANATION_REFERENCE_PATH)
    assert digest == EXPLANATION_REFERENCE_HASH_PATH.read_text(encoding="utf-8").strip()
    reference = explanation_reference()
    for target, record in reference["targets"].items():
        artifact = ROOT / "models" / "findex" / record["artifact"]
        assert sha256_file(artifact) == record["artifact_sha256"], target
        assert len(record["feature_names"]) == len(record["weighted_mean"]) == len(record["coefficients"])


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("target", list(TARGETS))
def test_baseline_plus_contributions_equals_predicted_logit(profile, target):
    reference = explanation_reference()["targets"][target]
    result = explain_row(models()[target], reference, target, profile)

    contributions = sum(driver["contribution"] for driver in result["drivers"])
    assert contributions == pytest.approx(result["reconciliation"]["contributions_sum"], abs=1e-12)
    assert result["baseline_logit"] + contributions == pytest.approx(
        result["reconciliation"]["model_logit"], abs=1e-9
    )
    assert result["reconciliation"]["exact"] is True
    assert abs(result["reconciliation"]["difference"]) < 1e-9


@pytest.mark.parametrize("target", list(TARGETS))
def test_six_human_readable_drivers_with_template_sentences(target):
    result = explain_row(models()[target], explanation_reference()["targets"][target], target, PROFILES[1])
    assert [driver["key"] for driver in result["drivers"]] != []
    assert {driver["key"] for driver in result["drivers"]} == set(DRIVER_LABELS)
    assert len(result["drivers"]) == len(DRIVER_LABELS) == 6
    assert {driver["label"] for driver in result["drivers"]} == set(DRIVER_LABELS.values())
    for driver in result["drivers"]:
        assert driver["sentence"].startswith(driver["label"])
        assert "is associated with" in driver["sentence"]
        assert "differs from the average profile" in driver["sentence"]
    assert result["note"] == ASSOCIATION_NOTE
    assert "not causal effects" in result["note"]


def test_explanations_are_ordered_by_absolute_contribution():
    result = explain_row(
        models()["has_account"], explanation_reference()["targets"]["has_account"], "has_account", PROFILES[2]
    )
    magnitudes = [abs(driver["contribution"]) for driver in result["drivers"]]
    assert magnitudes == sorted(magnitudes, reverse=True)


def test_explanation_endpoint_returns_exact_reconciliation_for_every_target():
    with TestClient(app) as client:
        response = client.post("/api/v1/explanations/individual", json=PROFILES[1])
    assert response.status_code == 200
    payload = response.json()
    assert set(payload["explanations"]) == set(TARGETS)
    assert payload["reconciliation_max_abs_difference"] < 1e-9
    assert payload["inputs_retained"] is False
    for target, explanation in payload["explanations"].items():
        assert explanation["reconciliation"]["exact"] is True
        assert explanation["probability"] == pytest.approx(
            models()[target].predict_proba(
                __import__("pandas").DataFrame([PROFILES[1]], columns=list(PROFILES[1]))
            )[0, 1]
        )
        assert explanation["reference"]["countries"] > 0
