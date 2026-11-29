"""Country-level descriptive aggregates from the Global Findex microdata.

These aggregates feed the *Financial Access* sub-index. They are plain
survey-weighted shares of adults in each economy who report an account and who
report using a digital payment. No model prediction, imputation or synthetic
value is involved: a share is reported only from the responses that were
actually given, and the number of usable responses travels with it.

Usage (from `project/`):

    python -m src.data.build_findex_country_aggregates

Output: `data/processed/global_findex/findex_country_aggregates.csv` plus a short
method note in `reports/findex_country_aggregation.md`.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from src.models.findex_common import AGE_MAX, AGE_MIN, load_findex_frame, sha256_file

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = ROOT / "data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv"
OUTPUT = ROOT / "data/processed/global_findex/findex_country_aggregates.csv"
REPORT = ROOT / "reports/findex_country_aggregation.md"

MEASURES = {
    "account_ownership_pct": "account",
    "digital_payment_pct": "anydigpayment",
}


def weighted_share(values: pd.Series, weights: pd.Series) -> float | None:
    numeric = pd.to_numeric(values, errors="coerce")
    observed = numeric.notna() & weights.notna() & weights.gt(0)
    if not observed.any():
        return None
    return float(np.average(numeric[observed].astype(float), weights=weights[observed]) * 100.0)


def build_aggregates(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for iso3, group in frame.groupby("economycode", sort=True):
        record: dict[str, object] = {
            "iso3": str(iso3),
            "findex_year": int(pd.to_numeric(group["year"], errors="coerce").max()),
            "sample_rows": int(len(group)),
        }
        for column, source in MEASURES.items():
            share = weighted_share(group[source], group["wgt"])
            record[column] = None if share is None else round(share, 4)
            record[f"{column.replace('_pct', '')}_observed_n"] = int(
                pd.to_numeric(group[source], errors="coerce").notna().sum()
            )
        rows.append(record)
    return pd.DataFrame(rows).sort_values("iso3").reset_index(drop=True)


def write_report(aggregates: pd.DataFrame, audit: dict, data_hash: str, seed_source: str) -> None:
    lines = [
        "# Findex country aggregates - Financial Access sub-index inputs",
        "",
        f"Generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} from "
        f"`{seed_source}` (SHA-256 `{data_hash}`).",
        "",
        "## Method",
        "",
        "- Each economy's share is the survey-weighted mean of the 0/1 response: "
        "`sum(w * y) / sum(w)` over respondents with a non-missing answer and a positive weight.",
        "- Weights are the Global Findex design weights; no class balancing, model prediction or "
        "imputation is applied.",
        "- A share is `null` when an economy has no usable response; it is never filled or zero-coded.",
        "- The number of usable responses per measure is published alongside the share so coverage is "
        "visible for every country.",
        "- `findex_year` is retained for each economy and is exposed with its country-level share; "
        "the 2025 release used here records 2024 fieldwork.",
        "- Account ownership is a configured Financial Access headline component. Digital-payment use "
        "is published descriptively and tested as a separate sensitivity scenario because its module "
        "does not cover every economy; it is not silently required or imputed.",
        "- The Financial Access score combines the observed branches, ATM and account-ownership "
        "percentile components using `config/country_index.json`; it does not use model predictions.",
        f"- Age rule (A2) applied before aggregation: ages {audit['age_min']}-{audit['age_max']}, "
        f"excluding missing age ({audit['excluded_age_missing']:,}), below {audit['age_min']} "
        f"({audit['excluded_age_below_min']:,}) and above {audit['age_max']} "
        f"({audit['excluded_age_above_max']:,}). Rows retained: {audit['rows_after_age_rule']:,}.",
        "",
        "## Coverage",
        "",
        f"- Economies with any usable response: {len(aggregates):,}.",
        f"- Economies with an account-ownership share: {int(aggregates['account_ownership_pct'].notna().sum()):,}.",
        f"- Economies with a digital-payment share: {int(aggregates['digital_payment_pct'].notna().sum()):,}.",
        f"- Survey year(s) represented: {', '.join(str(year) for year in sorted(aggregates['findex_year'].dropna().unique()))}.",
        "",
        "## Limits",
        "",
        "A country share is a descriptive survey estimate for the fieldwork year, not a model output "
        "and not a prediction for any individual. Sampling error is not propagated into the index.",
        "",
    ]
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    args = parser.parse_args()
    if not args.data.is_file():
        raise FileNotFoundError(args.data)

    frame, audit = load_findex_frame(args.data)
    aggregates = build_aggregates(frame)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    aggregates.to_csv(OUTPUT, index=False)
    write_report(
        aggregates,
        audit,
        sha256_file(args.data),
        args.data.relative_to(ROOT).as_posix(),
    )
    print(
        f"Wrote {OUTPUT} ({len(aggregates)} economies, "
        f"{int(aggregates['digital_payment_pct'].notna().sum())} with digital-payment shares)"
    )


if __name__ == "__main__":
    main()
