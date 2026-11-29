"""Transparent financial-access and sustainability country indices.

Scores use observed-component percentile ranks only. Sub-indices require every
configured component, and the composite requires both complete sub-indices.
Missing values are never imputed.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config" / "country_index.json"
SCORE_COLUMN = "sii_index"
RANK_COLUMN = "sii_rank"
COVERAGE_COLUMN = "sii_coverage"


def load_config(path: Path = CONFIG_PATH) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    indices = config.get("sub_indices", [])
    if len(indices) != 2 or not config.get("composite", {}).get("weights"):
        raise ValueError("Country index config must define two sub-indices and a composite")
    for sub_index in indices:
        components = sub_index.get("components", [])
        if not components:
            raise ValueError(f"Country index sub-index has no components: {sub_index.get('key')}")
        _validate_weights(
            {component["key"]: float(component["weight"]) for component in components},
            f"{sub_index['key']} component",
        )
        for component in components:
            if component["direction"] not in {"higher", "lower"}:
                raise ValueError(f"Unsupported direction for {component['key']}: {component['direction']}")
    _validate_weights(
        {key: float(value) for key, value in config["composite"]["weights"].items()},
        "composite",
    )
    return config


def _validate_weights(weights: dict[str, float], label: str) -> None:
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-9:
        raise ValueError(f"{label} weights must sum to 1.0 (found {total:.6f})")
    if any(value <= 0 for value in weights.values()):
        raise ValueError(f"{label} weights must be positive")


def _percentiles(values: pd.Series, direction: str) -> pd.Series:
    numeric = pd.to_numeric(values, errors="coerce")
    result = pd.Series(np.nan, index=numeric.index, dtype=float)
    observed = numeric.notna()
    count = int(observed.sum())
    if count:
        ranks = rankdata(numeric[observed].to_numpy(dtype=float), method="average")
        percentile = (ranks - 0.5) / count * 100.0
        if direction == "lower":
            percentile = 100.0 - percentile
        result.loc[observed] = percentile
    return result


def _weighted_score(values: pd.DataFrame, weights: dict[str, float], complete: pd.Series) -> pd.Series:
    return sum(values[key] * weight for key, weight in weights.items()).where(complete)


def _spearman(a: pd.Series, b: pd.Series) -> float | None:
    mask = a.notna() & b.notna()
    if int(mask.sum()) < 3:
        return None
    value = spearmanr(a[mask], b[mask]).statistic
    return None if value is None or np.isnan(value) else float(value)


def _rank(series: pd.Series) -> pd.Series:
    return series.rank(method="min", ascending=False).astype("Int64")


def _tier(rank: int | None, count: int) -> str | None:
    if rank is None or count == 0:
        return None
    quartile = min(3, ((rank - 1) * 4) // count)
    return ("top", "upper-mid", "lower-mid", "bottom")[quartile]


def _component_scenarios(weights: dict[str, float], perturbation: float) -> list[tuple[str, dict[str, float]]]:
    scenarios = [("equal_weights", {key: 1 / len(weights) for key in weights})]
    for key, value in weights.items():
        for sign, label in ((1.0, "plus"), (-1.0, "minus")):
            adjusted = dict(weights)
            adjusted[key] = value * (1 + sign * perturbation)
            total = sum(adjusted.values())
            scenarios.append((f"{key}_{label}_{int(perturbation * 100)}pct", {name: item / total for name, item in adjusted.items()}))
    return scenarios


def _sensitivity(
    values: pd.DataFrame,
    weights: dict[str, float],
    complete: pd.Series,
    scenarios: list[tuple[str, dict[str, float]]],
    headline: pd.Series,
) -> tuple[list[dict[str, Any]], dict[str, pd.Series]]:
    headline_rank = _rank(headline)
    ranks: dict[str, pd.Series] = {"headline": headline_rank}
    report: list[dict[str, Any]] = []
    for method, scenario_weights in scenarios:
        score = _weighted_score(values, scenario_weights, complete)
        scenario_rank = _rank(score)
        ranks[method] = scenario_rank
        shift = (scenario_rank - headline_rank).abs()
        report.append({
            "method": method,
            "weights": {key: round(value, 6) for key, value in scenario_weights.items()},
            "spearman_vs_headline": _spearman(headline, score),
            "max_rank_shift": int(shift.max()) if shift.notna().any() else 0,
            "countries_changed_rank": int((shift > 0).sum()),
            "countries_compared": int(headline.notna().sum()),
        })
    return report, ranks


def compute_index(frame: pd.DataFrame, config: dict[str, Any]) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Return scores, component coverage, tiers, rank ranges and sensitivity."""
    result = frame.copy()
    perturbation = float(config.get("sensitivity", {}).get("perturbation", 0.5))
    sensitivity: dict[str, Any] = {}
    rank_scenarios: dict[str, dict[str, pd.Series]] = {}
    sub_index_scores: dict[str, pd.Series] = {}
    sub_index_components: dict[str, list[dict[str, Any]]] = {}

    for sub_index in config["sub_indices"]:
        key = sub_index["key"]
        components = sub_index["components"]
        component_keys = [component["key"] for component in components]
        percentiles = pd.DataFrame({
            component["key"]: _percentiles(result[component["field"]], component["direction"])
            for component in components
        }, index=result.index)
        coverage = percentiles[component_keys].notna().sum(axis=1)
        complete = coverage.eq(len(component_keys))
        weights = {component["key"]: float(component["weight"]) for component in components}
        score = _weighted_score(percentiles, weights, complete)
        result[f"{key}_index"] = score.round(4)
        result[f"{key}_coverage"] = coverage.astype(int)
        result[f"{key}_components_observed"] = coverage.astype(int)
        sub_index_scores[key] = score
        sub_index_components[key] = components

        scenario_list = _component_scenarios(weights, perturbation)
        report, ranks = _sensitivity(percentiles, weights, complete, scenario_list, score)
        rank_scenarios[key] = ranks
        rank_col = f"{key}_rank"
        result[rank_col] = ranks["headline"]
        scored_count = int(score.notna().sum())
        result[f"{key}_tier"] = result[rank_col].apply(
            lambda rank: _tier(int(rank), scored_count) if pd.notna(rank) else None
        )
        scenario_ranks = pd.DataFrame(ranks).apply(pd.to_numeric, errors="coerce")
        result[f"{key}_rank_min"] = scenario_ranks.min(axis=1).astype("Int64")
        result[f"{key}_rank_max"] = scenario_ranks.max(axis=1).astype("Int64")
        sensitivity[key] = {
            "weights": weights,
            "components": components,
            "component_coverage": {
                component["key"]: int(result[component["field"]].notna().sum())
                for component in components
            },
            "countries_scored": scored_count,
            "countries_total": len(result),
            "sensitivity": report,
        }

    fa_key, sus_key = [item["key"] for item in config["sub_indices"]]
    digital = next(
        (component for component in config.get("supplementary_components", []) if component.get("sub_index") == fa_key),
        None,
    )
    digital_composite: pd.Series | None = None
    digital_composite_sensitivity: dict[str, Any] | None = None
    if digital is not None:
        digital_weight = float(digital["weight_in_sensitivity"])
        if not 0 < digital_weight < 1:
            raise ValueError("Supplementary component sensitivity weight must be between 0 and 1")
        digital_percentile = _percentiles(frame[digital["field"]], digital["direction"])
        fa_components = config["sub_indices"][0]["components"]
        fa_weights = {component["key"]: float(component["weight"]) for component in fa_components}
        fa_percentiles = pd.DataFrame({
            component["key"]: _percentiles(frame[component["field"]], component["direction"])
            for component in fa_components
        }, index=result.index)
        digital_complete = fa_percentiles.notna().all(axis=1) & digital_percentile.notna()
        digital_weights = {
            key: weight * (1 - digital_weight) for key, weight in fa_weights.items()
        }
        digital_weights[digital["key"]] = digital_weight
        digital_score = (
            sum(fa_percentiles[key] * weight for key, weight in digital_weights.items() if key != digital["key"])
            + digital_percentile * digital_weight
        ).where(digital_complete)
        baseline_fa = sub_index_scores[fa_key].where(digital_complete)
        baseline_fa_rank = _rank(baseline_fa)
        digital_fa_rank = _rank(digital_score)
        fa_shift = (digital_fa_rank - baseline_fa_rank).abs()
        sensitivity[fa_key]["sensitivity"].append({
            "method": "require_digital_payments",
            "description": "Require account, branch, ATM and digital-payment observations; assign the supplementary component its configured sensitivity weight.",
            "weights": {key: round(value, 6) for key, value in digital_weights.items()},
            "spearman_vs_headline": _spearman(baseline_fa, digital_score),
            "max_rank_shift": int(fa_shift.max()) if fa_shift.notna().any() else 0,
            "countries_changed_rank": int((fa_shift > 0).sum()),
            "countries_compared": int(digital_complete.sum()),
            "countries_scored": int(digital_score.notna().sum()),
        })
        rank_scenarios[fa_key]["require_digital_payments"] = digital_fa_rank
        fa_rank_frame = pd.DataFrame(rank_scenarios[fa_key]).apply(pd.to_numeric, errors="coerce")
        result[f"{fa_key}_rank_min"] = fa_rank_frame.min(axis=1).astype("Int64")
        result[f"{fa_key}_rank_max"] = fa_rank_frame.max(axis=1).astype("Int64")
        sensitivity[fa_key]["supplementary_component_coverage"] = int(digital_percentile.notna().sum())

    composite = config["composite"]
    composite_weights = {key: float(value) for key, value in composite["weights"].items()}
    if set(composite_weights) != {fa_key, sus_key}:
        raise ValueError("Composite weights must refer to both configured sub-indices")
    complete_composite = sub_index_scores[fa_key].notna() & sub_index_scores[sus_key].notna()
    composite_values = pd.DataFrame(sub_index_scores)
    composite_score = _weighted_score(composite_values, composite_weights, complete_composite)
    result[SCORE_COLUMN] = composite_score.round(4)
    result[COVERAGE_COLUMN] = result[[f"{key}_coverage" for key in (fa_key, sus_key)]].sum(axis=1)
    component_keys = [component["key"] for sub in config["sub_indices"] for component in sub["components"]]
    result["sii_missing_components"] = result.apply(
        lambda row: [
            component["key"] for sub in config["sub_indices"] for component in sub["components"]
            if pd.isna(row[component["field"]])
        ],
        axis=1,
    )
    result["sii_rank"] = _rank(composite_score)
    count = int(composite_score.notna().sum())
    result["sii_tier"] = result["sii_rank"].apply(lambda rank: _tier(int(rank), count) if pd.notna(rank) else None)

    component_scenarios: list[tuple[str, pd.Series, dict[str, Any]]] = []
    for key, sub_index in ((fa_key, config["sub_indices"][0]), (sus_key, config["sub_indices"][1])):
        components = sub_index["components"]
        values = pd.DataFrame({
            component["key"]: _percentiles(result[component["field"]], component["direction"])
            for component in components
        }, index=result.index)
        weights = {component["key"]: float(component["weight"]) for component in components}
        complete = values.notna().all(axis=1)
        for method, scenario_weights in _component_scenarios(weights, perturbation):
            changed_sub_index = _weighted_score(values, scenario_weights, complete)
            changed_values = composite_values.copy()
            changed_values[key] = changed_sub_index
            component_scenarios.append((
                f"{key}_{method}",
                _weighted_score(changed_values, composite_weights, complete_composite),
                {key: {name: round(weight, 6) for name, weight in scenario_weights.items()}},
            ))
    if digital is not None:
        digital_composite = _weighted_score(
            pd.DataFrame({fa_key: digital_score, sus_key: sub_index_scores[sus_key]}),
            composite_weights,
            digital_score.notna() & sub_index_scores[sus_key].notna(),
        )
        baseline_digital_composite = composite_score.where(digital_composite.notna())
        digital_baseline_rank = _rank(baseline_digital_composite)
        digital_composite_rank = _rank(digital_composite)
        digital_shift = (digital_composite_rank - digital_baseline_rank).abs()
        digital_composite_sensitivity = {
            "method": "require_digital_payments",
            "description": "Require digital-payment observation for the Financial Access sub-index; retain configured composite weights.",
            "weights": {
                "financial_access_components": {
                    key: round(value, 6) for key, value in digital_weights.items()
                },
                "composite": composite_weights,
            },
            "spearman_vs_headline": _spearman(baseline_digital_composite, digital_composite),
            "max_rank_shift": int(digital_shift.max()) if digital_shift.notna().any() else 0,
            "countries_changed_rank": int((digital_shift > 0).sum()),
            "countries_compared": int(digital_composite.notna().sum()),
            "countries_scored": int(digital_composite.notna().sum()),
        }
    composite_scenarios: list[tuple[str, pd.Series, dict[str, Any]]] = []
    for key, value in composite_weights.items():
        for sign, label in ((1.0, "plus"), (-1.0, "minus")):
            adjusted = dict(composite_weights)
            adjusted[key] = value * (1 + sign * perturbation)
            total = sum(adjusted.values())
            adjusted = {name: weight / total for name, weight in adjusted.items()}
            composite_scenarios.append((
                f"{key}_{label}_{int(perturbation * 100)}pct",
                _weighted_score(composite_values, adjusted, complete_composite),
                {"composite": {name: round(weight, 6) for name, weight in adjusted.items()}},
            ))
    all_scenarios = [
        (
            "equal_subindex_weights",
            _weighted_score(composite_values, {fa_key: .5, sus_key: .5}, complete_composite),
            {"composite": {fa_key: 0.5, sus_key: 0.5}},
        ),
        *component_scenarios,
        *composite_scenarios,
    ]
    headline_rank = _rank(composite_score)
    composite_rank_scenarios = {"headline": headline_rank}
    composite_sensitivity = []
    for method, scenario_score, scenario_weights in all_scenarios:
        scenario_rank = _rank(scenario_score)
        composite_rank_scenarios[method] = scenario_rank
        compared_headline = composite_score.where(scenario_score.notna())
        compared_headline_rank = _rank(compared_headline)
        shift = (scenario_rank - compared_headline_rank).abs()
        composite_sensitivity.append({
            "method": method,
            "weights": scenario_weights,
            "spearman_vs_headline": _spearman(compared_headline, scenario_score),
            "max_rank_shift": int(shift.max()) if shift.notna().any() else 0,
            "countries_changed_rank": int((shift > 0).sum()),
            "countries_compared": int(scenario_score.notna().sum()),
        })
    if digital_composite is not None and digital_composite_sensitivity is not None:
        composite_rank_scenarios["require_digital_payments"] = _rank(digital_composite)
        composite_sensitivity.append(digital_composite_sensitivity)
    scenario_rank_frame = pd.DataFrame(composite_rank_scenarios).apply(pd.to_numeric, errors="coerce")
    result["sii_rank_min"] = scenario_rank_frame.min(axis=1).astype("Int64")
    result["sii_rank_max"] = scenario_rank_frame.max(axis=1).astype("Int64")
    sensitivity["sii"] = {
        "weights": composite_weights,
        "countries_scored": count,
        "countries_total": len(result),
        "sensitivity": composite_sensitivity,
    }

    meta = {
        "name": config["name"],
        "version": config["version"],
        "description": config["description"],
        "scale": config["scale"],
        "require_complete": True,
        "composite": composite,
        "sub_indices": sensitivity,
        "countries_scored": count,
        "countries_total": len(result),
        "countries_without_full_coverage": len(result) - count,
        "sensitivity": sensitivity["sii"]["sensitivity"],
        "notes": [
            "Percentile-normalised Financial Access and Sustainability sub-indices; no value is imputed.",
            "A sub-index requires all its configured components; the composite requires both complete sub-indices.",
            "Ranks are indicative, not an official ranking; tiers are more stable than exact ranks under weight sensitivity.",
        ],
    }
    return result, meta


def index_items(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Return all countries so unscored countries remain available to the globe."""
    items = []
    for _, row in frame.iterrows():
        item = row.to_dict()
        for key, value in item.items():
            if not isinstance(value, (list, dict)) and pd.isna(value):
                item[key] = None
        items.append(item)
    return items
