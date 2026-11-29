"""Build the compact backend payload; raw research data stays untouched."""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "backend" / "assets"
KEEP = [
    ROOT / "models/findex/has_account_logistic_baseline.joblib",
    ROOT / "models/findex/formal_savings_logistic_baseline.joblib",
    ROOT / "models/findex/formal_borrowing_logistic_baseline.joblib",
    ROOT / "models/findex/uses_digital_payment_logistic_baseline.joblib",
    ROOT / "data/processed/environmental_indices/epi_2026_country_scores.csv",
    ROOT / "data/processed/environmental_indices/ndgain_country_year_2010_2024.csv",
    ROOT / "data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv",
    ROOT / "data/processed/global_findex/findex_country_aggregates.csv",
]
MODEL_METADATA = ROOT / "models/findex/model_metrics.json"
EXPLANATION_REFERENCE = ROOT / "models/findex/explanation_reference.json"
BUSINESS = ROOT / "data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv"
INDICATORS = ["fin14", "fin16", "fin23", "fin24", "fin21", "fin20", "fin12", "fin13", "in25", "in26", "bready_in9", "bready_in18", "in19", "in20", "in24"]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    manifest = {"generated_at_utc": datetime.now(timezone.utc).isoformat(), "assets": []}
    for source in KEEP:
        if not source.is_file():
            raise FileNotFoundError(source)
        relative = source.relative_to(ROOT)
        target = ASSETS / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        manifest["assets"].append({"path": target.relative_to(ASSETS).as_posix(), "source": relative.as_posix(), "bytes": target.stat().st_size, "sha256": sha256(target)})
    if MODEL_METADATA.is_file():
        target = ASSETS / "model_metrics.json"
        shutil.copy2(MODEL_METADATA, target)
        digest = sha256(target)
        (ASSETS / "model_metrics.sha256").write_text(digest + "\n", encoding="utf-8")
        manifest["assets"].append({"path": "model_metrics.json", "source": MODEL_METADATA.relative_to(ROOT).as_posix(), "bytes": target.stat().st_size, "sha256": digest})
    if EXPLANATION_REFERENCE.is_file():
        target = ASSETS / "explanation_reference.json"
        shutil.copy2(EXPLANATION_REFERENCE, target)
        digest = sha256(target)
        (ASSETS / "explanation_reference.sha256").write_text(digest + "\n", encoding="utf-8")
        manifest["assets"].append({"path": "explanation_reference.json", "source": EXPLANATION_REFERENCE.relative_to(ROOT).as_posix(), "bytes": target.stat().st_size, "sha256": digest})
    if BUSINESS.is_file():
        target = ASSETS / "business_aggregate.csv"
        frame = pd.read_csv(
            BUSINESS,
            usecols=["country", "cabr", "year", "cut", "subcut", "indicator", "value", "N", "method", "sector_MS"],
            dtype={"cabr": "string"},
            encoding="latin1",
        )
        frame = frame[frame.indicator.isin(INDICATORS)]
        frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
        frame.to_csv(target, index=False)
        manifest["assets"].append({"path": "business_aggregate.csv", "source": BUSINESS.relative_to(ROOT).as_posix(), "rows": len(frame), "bytes": target.stat().st_size, "sha256": sha256(target), "aggregation_level": "country-survey aggregate"})
    (ASSETS / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Prepared {len(manifest['assets'])} runtime assets in {ASSETS}")


if __name__ == "__main__":
    main()
