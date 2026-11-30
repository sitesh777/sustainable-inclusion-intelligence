"""Build the compact backend payload; raw research data stays untouched."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.runtime_integrity import (
    TEXT_ASSET_SUFFIXES,
    canonical_text_bytes,
    sha256_runtime_asset,
    write_utf8_lf,
)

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


def main() -> None:
    manifest = {"generated_at_utc": None, "assets": []}
    for source in KEEP:
        if not source.is_file():
            raise FileNotFoundError(source)
        relative = source.relative_to(ROOT)
        target = ASSETS / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() in TEXT_ASSET_SUFFIXES:
            target.write_bytes(canonical_text_bytes(source.read_bytes()))
        else:
            shutil.copy2(source, target)
        manifest["assets"].append({"path": target.relative_to(ASSETS).as_posix(), "source": relative.as_posix(), "bytes": target.stat().st_size, "sha256": sha256_runtime_asset(target)})
    if MODEL_METADATA.is_file():
        target = ASSETS / "model_metrics.json"
        metadata_bytes = canonical_text_bytes(MODEL_METADATA.read_bytes())
        metadata = json.loads(metadata_bytes.decode("utf-8"))
        target.write_bytes(metadata_bytes)
        digest = sha256_runtime_asset(target)
        write_utf8_lf(ASSETS / "model_metrics.sha256", digest + "\n")
        manifest["assets"].append({"path": "model_metrics.json", "source": MODEL_METADATA.relative_to(ROOT).as_posix(), "bytes": target.stat().st_size, "sha256": digest})
        manifest["generated_at_utc"] = metadata.get("generated_at_utc")
    if EXPLANATION_REFERENCE.is_file():
        target = ASSETS / "explanation_reference.json"
        target.write_bytes(canonical_text_bytes(EXPLANATION_REFERENCE.read_bytes()))
        digest = sha256_runtime_asset(target)
        write_utf8_lf(ASSETS / "explanation_reference.sha256", digest + "\n")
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
        csv_bytes = frame.to_csv(index=False, lineterminator="\n").encode("utf-8")
        target.write_bytes(canonical_text_bytes(csv_bytes))
        manifest["assets"].append({"path": "business_aggregate.csv", "source": BUSINESS.relative_to(ROOT).as_posix(), "rows": len(frame), "bytes": target.stat().st_size, "sha256": sha256_runtime_asset(target), "aggregation_level": "country-survey aggregate"})
    write_utf8_lf(ASSETS / "manifest.json", json.dumps(manifest, indent=2))
    print(f"Prepared {len(manifest['assets'])} runtime assets in {ASSETS}")


if __name__ == "__main__":
    main()
