import numpy as np
import pandas as pd
from pathlib import Path

raw_dir = Path("data/raw/environmental_indices/nd_gain/core")
processed_path = Path(
    "data/processed/environmental_indices/"
    "ndgain_country_year_2010_2024.csv"
)

sources = {
    "nd_gain": "gain.csv",
    "vulnerability": "vulnerability.csv",
    "readiness": "readiness.csv",
}

year_cols = [str(y) for y in range(2010, 2025)]
expected = None

for feature, filename in sources.items():
    df = pd.read_csv(raw_dir / filename)
    df["ISO3"] = df["ISO3"].astype(str).str.strip().str.upper()
    df["Name"] = df["Name"].astype(str).str.strip()

    long = df.melt(
        id_vars=["ISO3", "Name"],
        value_vars=year_cols,
        var_name="year",
        value_name=feature,
    )
    long["year"] = long["year"].astype(int)
    long[feature] = pd.to_numeric(long[feature], errors="coerce")
    long = long.rename(columns={"ISO3": "iso3", "Name": "country_name"})

    if expected is None:
        expected = long
    else:
        expected = expected.merge(
            long,
            on=["iso3", "country_name", "year"],
            how="outer",
            validate="one_to_one",
        )

processed = pd.read_csv(processed_path)

if processed.duplicated(["iso3", "year"]).any():
    raise ValueError("Duplicate processed country-year records.")

comparison = expected.merge(
    processed,
    on=["iso3", "year"],
    how="outer",
    suffixes=("_source", "_processed"),
    indicator=True,
    validate="one_to_one",
)

source_only = int((comparison["_merge"] == "left_only").sum())
processed_only = int((comparison["_merge"] == "right_only").sum())
matched = comparison[comparison["_merge"] == "both"].copy()

name_mismatches = int(
    (
        matched["country_name_source"].astype(str)
        != matched["country_name_processed"].astype(str)
    ).sum()
)

results = []

for feature in sources:
    a = pd.to_numeric(matched[f"{feature}_source"], errors="coerce")
    b = pd.to_numeric(matched[f"{feature}_processed"], errors="coerce")

    missing_mismatches = int((a.isna() != b.isna()).sum())

    equal = np.isclose(
        a.to_numpy(dtype=float, na_value=np.nan),
        b.to_numpy(dtype=float, na_value=np.nan),
        rtol=1e-12,
        atol=1e-12,
        equal_nan=True,
    )

    results.append({
        "feature": feature,
        "matched_country_years": len(matched),
        "missingness_mismatches": missing_mismatches,
        "value_mismatches": int((~equal).sum()),
    })

report = pd.DataFrame(results)

passed = (
    source_only == 0
    and processed_only == 0
    and name_mismatches == 0
    and report["missingness_mismatches"].sum() == 0
    and report["value_mismatches"].sum() == 0
    and len(processed) == 2880
)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

report_path = reports / "ndgain_reconciliation_report.csv"
report.to_csv(report_path, index=False)

print("\n========== ND-GAIN RECONCILIATION ==========")
print("Source country-years:", len(expected))
print("Processed country-years:", len(processed))
print("Matched:", len(matched))
print("Source-only:", source_only)
print("Processed-only:", processed_only)
print("Country-name mismatches:", name_mismatches)
print("\nFeature comparison:")
print(report.to_string(index=False))

print("\nRECONCILIATION:", "PASS" if passed else "REVIEW REQUIRED")

if not passed:
    raise ValueError("ND-GAIN reconciliation failed.")

signoff = """# ND-GAIN 2026 – Phase 2 Sign-off

## Status
VALIDATED FOR PHASE 2 INTEGRATION

## Source
ND-GAIN Country Index 2026 release.
Original ZIP retained in data/raw/environmental_indices/nd_gain/.

Only three precomputed country-level CSV files were extracted:
- gain.csv
- vulnerability.csv
- readiness.csv

No individual indicator input files were extracted.

## Processed datasets
Historical panel:
data/processed/environmental_indices/ndgain_country_year_1995_2024.csv

Integration-period panel:
data/processed/environmental_indices/ndgain_country_year_2010_2024.csv

## Coverage
- Countries: 192
- Historical years: 1995–2024
- Historical rows: 5,760
- Integration years: 2010–2024
- Integration rows: 2,880
- Duplicate country-years: zero
- WDI country-code matches: 192 of 192

## Selected features
- nd_gain: overall ND-GAIN score, 0–100
- vulnerability: climate vulnerability component, 0–1
- readiness: adaptation readiness component, 0–1

Higher vulnerability indicates greater vulnerability.
Higher readiness indicates stronger adaptive capacity.

The overall score reconciles with:
ND-GAIN = 50 * (1 + readiness - vulnerability)

## Missingness
Liechtenstein (LIE) and San Marino (SMR) lack overall
and vulnerability scores throughout 1995–2024.
Their readiness values are available.

Missing observations remain missing. No imputation was applied.

## Quality and reconciliation
- All values fall within expected ranges.
- No duplicate country-year records.
- Overall score formula check: passed.
- Source-to-processed country-year reconciliation: passed.
- Missingness-pattern mismatches: zero.
- Numerical value mismatches: zero.

## Integration decision
Use the 2010–2024 panel for country-level context.
Keep vulnerability and readiness separate.
Do not interpret ND-GAIN as an individual climate-risk prediction
or as a measure of financial inclusion.

## Reports
- reports/ndgain_core_quality.csv
- reports/ndgain_yearly_coverage_corrected.csv
- reports/ndgain_feature_quality.csv
- reports/ndgain_missing_country_audit.csv
- reports/ndgain_reconciliation_report.csv
"""

Path("reports/ndgain_phase2_signoff.md").write_text(
    signoff, encoding="utf-8"
)

print("\nSaved reconciliation:", report_path)
print("Saved sign-off: reports/ndgain_phase2_signoff.md")
print("\nND-GAIN RECONCILIATION AND SIGN-OFF COMPLETED")
