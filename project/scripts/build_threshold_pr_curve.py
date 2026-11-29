"""Generate weighted holdout precision-recall points from deployed baselines."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from backend.app.main import model_metadata, models
from src.models.findex_common import TARGETS, load_findex_frame, target_arrays

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "global_findex" / "extracted" / "findex_microdata_2025_labelled_update112425.csv"
MANIFEST = ROOT / "reports" / "phase3_country_holdout_manifest.csv"
OUTPUT = ROOT / "reports" / "model_threshold_pr_curve.csv"


def build() -> pd.DataFrame:
    frame, _ = load_findex_frame(DATA)
    manifest = pd.read_csv(MANIFEST)
    deployed = models()
    metadata = model_metadata()
    rows = []
    for target in TARGETS:
        X, y, weights, countries = target_arrays(frame, target)
        holdout_countries = set(
            manifest.loc[(manifest.target == target) & (manifest.split == "test"), "economycode"]
        )
        holdout = countries.isin(holdout_countries)
        if not holdout.any():
            raise ValueError(f"{target}: recorded country holdout has no usable rows")
        probabilities = deployed[target].predict_proba(X.loc[holdout])[:, 1]
        labels = y.loc[holdout].to_numpy(dtype=int)
        survey_weights = weights.loc[holdout].to_numpy(dtype=float)
        threshold_grid = np.unique(np.quantile(probabilities, np.linspace(0, 1, 101)))
        positive_weight = float(np.sum(survey_weights * labels))
        if positive_weight <= 0:
            raise ValueError(f"{target}: holdout contains no positive survey weight")
        selected_threshold = float(metadata["models"][target]["decision_threshold"])
        for threshold in threshold_grid:
            predicted = probabilities >= threshold
            true_positive = float(np.sum(survey_weights * (predicted & (labels == 1))))
            false_positive = float(np.sum(survey_weights * (predicted & (labels == 0))))
            precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 1.0
            recall = true_positive / positive_weight
            rows.append({
                "target": target,
                "threshold": float(threshold),
                "precision": precision,
                "recall": recall,
                "selected_oof_threshold": selected_threshold,
                "evaluation": "country-disjoint holdout; survey-weighted",
            })
    result = pd.DataFrame(rows)
    result.to_csv(OUTPUT, index=False)
    return result


if __name__ == "__main__":
    curve = build()
    print(f"Wrote {OUTPUT} ({len(curve)} real holdout threshold points)")
