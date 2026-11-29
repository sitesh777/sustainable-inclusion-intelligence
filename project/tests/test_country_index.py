"""Split country-index coverage, weighting and sensitivity tests."""
from __future__ import annotations

from copy import deepcopy

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, country_frame
from src.index.country_index import CONFIG_PATH, compute_index, load_config


def synthetic_frame(config=None) -> pd.DataFrame:
    config = config or load_config()
    rows = []
    for index, value in enumerate([10.0, 20.0, 30.0, 40.0]):
        row = {"iso3": f"C{index}", "country_name": f"Country {index}"}
        for component in (item for group in config["sub_indices"] for item in group["components"]):
            row[component["field"]] = value
        for component in config.get("supplementary_components", []):
            row[component["field"]] = value
        rows.append(row)
    return pd.DataFrame(rows)


def test_config_has_valid_weights_and_sensitivity_for_all_index_levels():
    config = load_config()
    assert CONFIG_PATH.is_file()
    for sub_index in config["sub_indices"]:
        assert sum(item["weight"] for item in sub_index["components"]) == pytest.approx(1.0)
    assert sum(config["composite"]["weights"].values()) == pytest.approx(1.0)
    assert config["composite"]["weights"] == {"financial_access": 0.5, "sustainability": 0.5}


def test_all_observed_rule_bounds_and_missing_component_report():
    config = load_config()
    frame = synthetic_frame(config)
    scored, meta = compute_index(frame, config)
    for field in ("financial_access_index", "sustainability_index", "sii_index"):
        assert scored[field].between(0, 100).all()
    assert scored["sii_rank"].tolist() == [4, 3, 2, 1]
    assert scored["sii_tier"].tolist() == ["bottom", "lower-mid", "upper-mid", "top"]
    assert meta["countries_scored"] == 4

    frame.loc[3, "readiness"] = None
    partial, partial_meta = compute_index(frame, config)
    assert pd.isna(partial.loc[3, "sustainability_index"])
    assert pd.isna(partial.loc[3, "sii_index"])
    assert partial.loc[3, "financial_access_index"] is not None
    assert "readiness" in partial.loc[3, "sii_missing_components"]
    assert partial_meta["countries_scored"] == 3


def test_composite_obeys_configured_subindex_weights():
    config = deepcopy(load_config())
    frame = synthetic_frame(config)
    equal, _ = compute_index(frame, config)
    config["composite"]["weights"] = {"financial_access": 0.8, "sustainability": 0.2}
    weighted, _ = compute_index(frame, config)
    expected = (
        weighted["financial_access_index"] * 0.8
        + weighted["sustainability_index"] * 0.2
    ).round(4)
    pd.testing.assert_series_equal(weighted["sii_index"], expected, check_names=False)
    assert not equal["sii_index"].equals(weighted["sii_index"])


def test_supplementary_digital_payment_is_not_imputed_or_required_for_headline():
    config = load_config()
    frame = synthetic_frame(config)
    baseline, _ = compute_index(frame, config)
    frame.loc[0, "digital_payment_pct"] = None
    result, meta = compute_index(frame, config)
    assert result.loc[0, "sii_index"] == baseline.loc[0, "sii_index"]
    financial_scenarios = meta["sub_indices"]["financial_access"]["sensitivity"]
    digital_scenario = next(item for item in financial_scenarios if item["method"] == "require_digital_payments")
    assert digital_scenario["countries_scored"] == len(frame) - 1
    composite_scenario = next(item for item in meta["sub_indices"]["sii"]["sensitivity"] if item["method"] == "require_digital_payments")
    assert composite_scenario["countries_scored"] == len(frame) - 1


def test_sensitivity_and_rank_ranges_cover_every_subindex_and_composite():
    scored, meta = compute_index(synthetic_frame(), load_config())
    assert set(meta["sub_indices"]) == {"financial_access", "sustainability", "sii"}
    for key in meta["sub_indices"]:
        assert meta["sub_indices"][key]["sensitivity"]
        assert scored[f"{key}_rank_min"].le(scored[f"{key}_rank_max"]).all()
        assert scored[f"{key}_rank_min"].ge(1).all()
        assert scored[f"{key}_rank_max"].le(4).all()


def test_index_endpoint_exposes_both_subindices_composite_and_unscored_items():
    with TestClient(app) as client:
        payload = client.get("/api/v1/country-index").json()
        countries = client.get("/api/v1/countries?limit=500").json()["items"]
    assert payload["countries_scored"] > 100
    assert payload["countries_scored"] <= payload["countries_total"]
    assert set(payload["sub_indices"]) == {"financial_access", "sustainability", "sii"}
    assert len(payload["items"]) == payload["countries_total"]
    assert any(item["sii_index"] is None for item in payload["items"])
    assert all("sii_missing_components" in item for item in payload["items"])
    assert any(item["sii_index"] is None for item in countries)
    assert "indicative, not an official ranking" in " ".join(payload["notes"]).lower()


def test_country_rows_keep_source_years_and_split_scores():
    frame = country_frame()
    for column in (
        "sii_index", "sii_rank", "sii_tier", "sii_coverage",
        "financial_access_index", "sustainability_index",
        "findex_year", "account_ownership_pct", "digital_payment_pct",
        "epi_score", "nd_gain", "branches_per_100k_adults",
    ):
        assert column in frame.columns
