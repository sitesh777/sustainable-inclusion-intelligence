"""Build the reference point for per-request driver explanations.

Usage (from `project/`):

    python -m src.models.build_explanation_reference

For every deployed logistic artifact the script takes the country-disjoint
training rows recorded in `reports/phase3_country_holdout_manifest.csv`,
transforms them with the artifact's own preprocessor and stores the
survey-weighted mean of the transformed features. Driver contributions are then
`coefficient x (transformed value - that mean)`, so the contributions sum to
`predicted logit - baseline logit` exactly.

The reference is written to `models/findex/explanation_reference.json` and to
`backend/assets/explanation_reference.json` with a `.sha256` sidecar, mirroring
the model metadata contract.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.models.findex_common import (
    TARGETS,
    load_findex_frame,
    sha256_file,
    target_arrays,
)
from src.runtime_integrity import sha256_runtime_asset, write_utf8_lf

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv"
MODEL_DIR = ROOT / "models/findex"
REPORT_DIR = ROOT / "reports"
ASSET_ROOT = ROOT / "backend/assets"
MANIFEST = REPORT_DIR / "phase3_country_holdout_manifest.csv"


def build() -> dict:
    frame, audit = load_findex_frame(DATA_PATH)
    data_hash = sha256_file(DATA_PATH)
    manifest = pd.read_csv(MANIFEST)
    metadata = json.loads((ASSET_ROOT / "model_metrics.json").read_text(encoding="utf-8"))

    targets: dict[str, dict] = {}
    for target, config in TARGETS.items():
        record = metadata["models"][target]
        artifact_path = MODEL_DIR / record["artifact"]
        model = joblib.load(artifact_path)
        preprocessor = model.named_steps["preprocessor"]
        feature_names = list(preprocessor.get_feature_names_out())

        X, _, weights, groups = target_arrays(frame, target)
        split = manifest[manifest.target == target]
        train_countries = set(split.loc[split.split == "train", "economycode"])
        mask = groups.isin(train_countries)
        if not mask.any():
            raise ValueError(f"{target}: no recorded training countries found in the extract")

        transformed = preprocessor.transform(X.loc[mask])
        if hasattr(transformed, "toarray"):
            transformed = transformed.toarray()
        transformed = np.asarray(transformed, dtype=float)
        w = weights.loc[mask].to_numpy(dtype=float)
        mean = np.average(transformed, axis=0, weights=w)

        coef = np.asarray(model.named_steps["classifier"].coef_[0], dtype=float)
        intercept = float(model.named_steps["classifier"].intercept_[0])
        baseline_logit = float(intercept + mean @ coef)

        targets[target] = {
            "label": config["label"],
            "artifact": record["artifact"],
            "artifact_sha256": record["artifact_sha256"],
            "reference_rows": int(mask.sum()),
            "reference_countries": int(groups.loc[mask].nunique()),
            "feature_names": feature_names,
            "weighted_mean": [float(value) for value in mean],
            "intercept": intercept,
            "coefficients": [float(value) for value in coef],
            "baseline_logit": baseline_logit,
            "method": (
                "survey-weighted mean of the artifact-preprocessed features over the recorded "
                "training countries; contributions are coefficient x (x - mean)"
            ),
        }
        print(
            f"{target}: reference {targets[target]['reference_rows']:,} rows / "
            f"{targets[target]['reference_countries']} countries, baseline logit {baseline_logit:+.4f}",
            flush=True,
        )

    payload = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": {"path": DATA_PATH.relative_to(ROOT).as_posix(), "sha256": data_hash, "age_policy": audit},
        "note": "Associations in survey data, not causal effects.",
        "targets": targets,
    }
    text = json.dumps(payload, indent=2)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    write_utf8_lf(MODEL_DIR / "explanation_reference.json", text)
    ASSET_ROOT.mkdir(parents=True, exist_ok=True)
    asset_path = ASSET_ROOT / "explanation_reference.json"
    write_utf8_lf(asset_path, text)
    write_utf8_lf(ASSET_ROOT / "explanation_reference.sha256", sha256_runtime_asset(asset_path) + "\n")
    print(f"Wrote {asset_path} ({len(text):,} bytes)")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    args = parser.parse_args()
    if args.data != DATA_PATH:
        raise SystemExit("--data is fixed to the recorded extract so the reference cannot silently drift")
    build()


if __name__ == "__main__":
    main()
