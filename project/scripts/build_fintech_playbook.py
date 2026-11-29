"""Generate the evidence-informed fintech playbook from processed project assets."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from backend.app.main import country_frame

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
INDEX_RESULTS = REPORTS / "country_index_results.csv"
PLAYBOOK_JSON = REPORTS / "fintech_playbook.json"
PLAYBOOK_MD = REPORTS / "fintech_playbook.md"
FEATURES = REPORTS / "phase3_findex_top_features.csv"
SUBGROUPS = REPORTS / "production_validation" / "subgroup_descriptive_metrics.csv"


def _driver_name(feature: str) -> str:
    encoded = feature.split("__", maxsplit=1)[-1]
    if encoded.startswith("female_"):
        return "sex category"
    if encoded.startswith("inc_q_"):
        return "income quintile"
    if encoded.startswith("educ_"):
        return "education category"
    if encoded.startswith("emp_in_"):
        return "employment category"
    if encoded.startswith("urbanicity_"):
        return "residence category"
    return encoded.replace("_", " ")


def _percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def build() -> list[dict[str, Any]]:
    features = pd.read_csv(FEATURES)
    subgroups = pd.read_csv(SUBGROUPS)
    countries = country_frame()
    country_columns = [
        "iso3", "country_name", "financial_access_index", "sustainability_index",
        "sii_index", "sii_rank", "sii_rank_min", "sii_rank_max", "sii_tier",
        "financial_access_coverage", "sustainability_coverage", "sii_missing_components",
    ]
    countries[country_columns].to_csv(INDEX_RESULTS, index=False)
    scored = countries.dropna(subset=["sii_index"]).sort_values("sii_rank")
    top = scored.iloc[0]
    bottom = scored.iloc[-1]
    top_name = top.country_name or top.iso3
    bottom_name = bottom.country_name or bottom.iso3

    recommendations: list[dict[str, Any]] = []
    for target, rows in features.groupby("target", sort=True):
        driver = rows.sort_values("absolute_coefficient", ascending=False).iloc[0]
        recommendations.append({
            "id": f"driver-{target}",
            "title": f"Review observed patterns for {target.replace('_', ' ')}",
            "text": (
                f"The largest absolute coefficient in the generated baseline for {target.replace('_', ' ')} "
                f"is the { _driver_name(str(driver.feature)) } feature (|coefficient| "
                f"{float(driver.absolute_coefficient):.3f}). Use this as a prompt for descriptive "
                "follow-up with survey and community evidence, not as a causal intervention rule."
            ),
            "sources": ["reports/phase3_findex_top_features.csv"],
        })

    recommendations.append({
        "id": "country-tiers",
        "title": "Use index tiers as exploratory context",
        "text": (
            f"Start country-level investigation with tier bands rather than a literal league table: "
            f"{top_name} is currently in the {top.sii_tier} tier (score {float(top.sii_index):.1f}; "
            f"sensitivity rank range #{int(top.sii_rank_min)}–#{int(top.sii_rank_max)}), while "
            f"{bottom_name} is in the {bottom.sii_tier} tier (score {float(bottom.sii_index):.1f}; "
            f"range #{int(bottom.sii_rank_min)}–#{int(bottom.sii_rank_max)}). Inspect the two sub-indices "
            "and their source years before selecting a question for further research."
        ),
        "sources": ["reports/country_index_results.csv", "config/country_index.json"],
    })

    prevalence_ranges = []
    for (target, dimension), groups in subgroups.groupby(["target", "dimension"], sort=True):
        low = groups.loc[groups.weighted_prevalence.idxmin()]
        high = groups.loc[groups.weighted_prevalence.idxmax()]
        prevalence_ranges.append((float(high.weighted_prevalence - low.weighted_prevalence), target, dimension, low, high))
    _, target, dimension, low, high = max(prevalence_ranges, key=lambda row: row[0])
    dimension_name = {
        "sex_code": "sex categories",
        "income_quintile": "income quintiles",
        "education_code": "education categories",
        "residence_code": "residence categories",
        "age_band": "age bands",
        "sex_by_income": "sex-by-income groups",
    }.get(dimension, dimension.replace("_", " "))
    recommendations.append({
        "id": "subgroup-follow-up",
        "title": "Validate inclusion gaps with disaggregated research",
        "text": (
            f"For {target.replace('_', ' ')}, the generated subgroup asset reports weighted prevalence "
            f"of {_percent(float(low.weighted_prevalence))} in {dimension_name} group {low.group} and "
            f"{_percent(float(high.weighted_prevalence))} in group {high.group}. Review whether service "
            "design assumptions fit both observed profiles; these descriptive differences do not establish "
            "cause or deservingness."
        ),
        "sources": ["reports/production_validation/subgroup_descriptive_metrics.csv"],
    })

    payload = {
        "label": "Evidence-informed playbook — not causal advice",
        "recommendations": recommendations,
    }
    PLAYBOOK_JSON.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    lines = [
        "# Fintech playbook",
        "",
        "> Evidence-informed playbook, not causal advice. Recommendations below are generated from project assets; associations and country index patterns do not establish causes or prescribe individual decisions.",
        "",
    ]
    for recommendation in recommendations:
        source_text = ", ".join(f"`{source}`" for source in recommendation["sources"])
        lines.extend([
            f"## {recommendation['title']}",
            "",
            recommendation["text"],
            "",
            f"Evidence: {source_text}.",
            "",
        ])
    PLAYBOOK_MD.write_text("\n".join(lines), encoding="utf-8")
    return recommendations


if __name__ == "__main__":
    for item in build():
        print(f"Generated: {item['title']}")
