"""A2 / A5 / A6 / A7 regression tests for the modelling and metadata contract."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.main import ASSET_ROOT, METRICS_HASH_PATH, METRICS_PATH, app, model_metadata, models
from src.models.findex_common import (
    FEATURES,
    TARGETS,
    balanced_sample_weights,
    best_threshold,
    load_findex_frame,
    sha256_file,
)
from src.runtime_integrity import sha256_runtime_asset
from src.scoring.sustainability_proxy import SUSTAINABILITY_PROXY

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "model_comparison.md"


def test_model_metadata_is_hash_pinned():
    assert METRICS_PATH.is_file(), "model_metrics.json must be generated, not hand-written"
    assert METRICS_HASH_PATH.is_file()
    digest = sha256_runtime_asset(METRICS_PATH)
    assert digest == METRICS_HASH_PATH.read_text(encoding="utf-8").strip()
    metadata = model_metadata()
    for target, record in metadata["models"].items():
        artifact = ROOT / "models" / "findex" / record["artifact"]
        assert artifact.is_file()
        assert sha256_file(artifact) == record["artifact_sha256"], target


def test_api_model_metrics_come_from_the_metadata_file():
    with TestClient(app) as client:
        payload = client.get("/api/v1/models").json()
    records = model_metadata()["models"]
    assert [item["target"] for item in payload["models"]] == list(records)
    for item in payload["models"]:
        record = records[item["target"]]
        assert item["metrics"] == record["metrics"]
        assert item["training_data"] == record["training_data"]
        assert item["threshold"] == record["decision_threshold"]
        assert item["selection"]["decision"] in {"keep_logistic", "keep_logistic_marginal_tree", "promote_tree"}


def test_model_comparison_report_records_every_decision():
    assert REPORT.is_file()
    text = REPORT.read_text(encoding="utf-8")
    for target, record in model_metadata()["models"].items():
        assert f"`{target}`" in text
        assert record["selection"]["decision"] in text
        assert "5 `StratifiedGroupKFold` folds" in text
        assert "out-of-fold" in text.lower()


def test_age_rule_excludes_out_of_range_rows_without_clamping(tmp_path: Path):
    rows = [
        # age, expected to survive the rule
        (14, False),
        (15, True),
        (100, True),
        (101, False),
    ]
    frame = pd.DataFrame(
        {
            "age": [age for age, _ in rows] + [np.nan],
            "female": [1] * 5,
            "educ": [2] * 5,
            "inc_q": [3] * 5,
            "emp_in": [1] * 5,
            "urbanicity": [1] * 5,
            "wgt": [1.0] * 5,
            "economycode": ["AAA"] * 5,
            "account": [1, 1, 1, 1, 1],
            "fin17a": [1, 1, 1, 1, 1],
            "fin22a": [1, 1, 1, 1, 1],
            "anydigpayment": [1, 1, 1, 1, 1],
        }
    )
    path = tmp_path / "findex.csv"
    frame.to_csv(path, index=False)

    loaded, audit = load_findex_frame(path)
    assert sorted(loaded["age"].tolist()) == [15.0, 100.0], "ages must be excluded, never clamped"
    assert audit["excluded_age_below_min"] == 1
    assert audit["excluded_age_above_max"] == 1
    assert audit["excluded_age_missing"] == 1
    assert audit["rows_after_age_rule"] == 2


def test_age_policy_is_recorded_in_metadata():
    policy = model_metadata()["source"]["age_policy"]
    assert policy["age_min"] == 15
    assert policy["age_max"] == 100
    assert policy["rows_after_age_rule"] == policy["input_rows"] - (
        policy["excluded_age_missing"] + policy["excluded_age_below_min"] + policy["excluded_age_above_max"]
    )


def test_leakage_guard_keeps_targets_out_of_the_feature_set():
    assert FEATURES == ["age", "female", "educ", "inc_q", "emp_in", "urbanicity"]
    sources = {config["source"] for config in TARGETS.values()}
    assert not sources & set(FEATURES)
    prohibited = {
        "account",
        "account_fin",
        "account_mob",
        "dig_account",
        "anydigpayment",
        "fin17a",
        "fin22a",
        "borrowed",
        "saved",
        "fin14a",
        "fin14b",
    }
    assert not prohibited & set(FEATURES)
    for target, model in models().items():
        assert list(model.feature_names_in_) == FEATURES, target
    metadata = model_metadata()
    assert metadata["features"]["included"] == FEATURES
    assert set(metadata["features"]["excluded_target_sources"].values()) == sources


def test_balanced_weights_multiply_survey_weight_by_class_factor():
    weights = pd.Series([1.0, 3.0, 2.0, 2.0])
    y = pd.Series([0, 0, 0, 1])
    adjusted = balanced_sample_weights(weights, y)
    factor_negative = len(y) / (2 * 3)
    factor_positive = len(y) / (2 * 1)
    np.testing.assert_allclose(adjusted, [1.0 * factor_negative, 3.0 * factor_negative, 2.0 * factor_negative, 2.0 * factor_positive])
    # The survey weight survives inside each class; only the class scale changes,
    # and each class ends up with the same total weight.
    assert adjusted[1] / adjusted[0] == pytest.approx(3.0)
    assert adjusted[:3].sum() == pytest.approx(adjusted[3:].sum())


def test_threshold_is_chosen_on_the_supplied_predictions_only():
    y = np.array([0, 0, 0, 1, 1, 1])
    probability = np.array([0.1, 0.2, 0.3, 0.8, 0.85, 0.9])
    weights = np.ones(len(y))
    threshold, f1 = best_threshold(y, probability, weights)
    assert 0.0 <= threshold <= 1.0
    assert f1 == pytest.approx(1.0)
    # A degenerate prediction cannot produce a fabricated threshold gain.
    _, zero_f1 = best_threshold(np.zeros(6), probability, weights)
    assert zero_f1 == 0.0


def test_business_score_returns_the_proxy_guardrails():
    with TestClient(app) as client:
        payload = client.post(
            "/api/v1/scores/business",
            json={"credit_access_probability": 0.5, "resource_efficiency_score": 60, "green_context_score": 50},
        ).json()
    proxy = payload["proxy"]
    assert proxy["ground_truth_label_available"] is False
    assert "not a measured" in proxy["statement"]
    assert proxy["business_weights"]["credit_access_gap"] == 0.35
    assert SUSTAINABILITY_PROXY["guardrails"]


def test_metadata_sidecar_matches_checked_in_copy():
    """The research copy must not silently drift from the runtime asset."""
    research_copy = ROOT / "models" / "findex" / "model_metrics.json"
    assert research_copy.is_file()
    assert json.loads(research_copy.read_text(encoding="utf-8")) == json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert ASSET_ROOT.is_dir()
