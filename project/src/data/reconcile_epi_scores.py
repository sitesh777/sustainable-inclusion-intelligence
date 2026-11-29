import numpy as np
import pandas as pd
from pathlib import Path

source_path = Path(
    "data/raw/environmental_indices/epi/"
    "EPI_2026_Scores_Trends_Ranks.xlsx"
)

processed_path = Path(
    "data/processed/environmental_indices/"
    "epi_2026_country_scores.csv"
)

source_columns = pd.read_excel(
    source_path,
    sheet_name="data",
    nrows=0,
).columns.tolist()

score_columns = [
    col for col in source_columns
    if str(col).endswith(".new")
]

if len(score_columns) != 63:
    raise ValueError(
        f"Expected 63 source score columns, found {len(score_columns)}"
    )

required = ["iso3", "country_name"] + score_columns
processed_columns = pd.read_csv(processed_path, nrows=0).columns.tolist()
missing = [col for col in required if col not in processed_columns]

if missing:
    raise ValueError(f"Processed file missing columns: {missing}")

source = pd.read_excel(
    source_path,
    sheet_name="data",
    usecols=["iso", "country", *score_columns],
)
processed = pd.read_csv(processed_path, usecols=required)

# Validate unique country identifiers.
if source["iso"].duplicated().any():
    raise ValueError("Duplicate ISO codes in source workbook.")

if processed["iso3"].duplicated().any():
    raise ValueError("Duplicate ISO codes in processed dataset.")

# Align both datasets by their unique ISO code without merging all score columns.
source_by_iso = source.set_index("iso")
processed_by_iso = processed.set_index("iso3")
source_only = len(source_by_iso.index.difference(processed_by_iso.index))
processed_only = len(processed_by_iso.index.difference(source_by_iso.index))
matched_codes = source_by_iso.index.intersection(processed_by_iso.index)
source_matched = source_by_iso.loc[matched_codes]
processed_matched = processed_by_iso.loc[matched_codes]

# Check country names.
name_mismatches = int(
    (
        source_matched["country"].astype(str)
        != processed_matched["country_name"].astype(str)
    ).sum()
)

# Compare missingness and numerical values for all 63 score columns.
results = []

for feature in score_columns:
    source_values = pd.to_numeric(
        source_matched[feature], errors="coerce"
    )

    processed_values = pd.to_numeric(
        processed_matched[feature], errors="coerce"
    )

    missing_mismatches = int(
        (source_values.isna() != processed_values.isna()).sum()
    )

    values_match = np.isclose(
        source_values.to_numpy(dtype=float, na_value=np.nan),
        processed_values.to_numpy(dtype=float, na_value=np.nan),
        rtol=1e-12,
        atol=1e-12,
        equal_nan=True,
    )

    value_mismatches = int((~values_match).sum())

    results.append({
        "feature": feature,
        "matched_countries": len(matched_codes),
        "missingness_mismatches": missing_mismatches,
        "value_mismatches": value_mismatches,
    })

report = pd.DataFrame(results)

# Check score ranges.
range_errors = {}

for feature in score_columns:
    values = pd.to_numeric(processed[feature], errors="coerce")
    invalid = values.notna() & ~values.between(0, 100)
    range_errors[feature] = int(invalid.sum())

total_range_errors = sum(range_errors.values())

passed = (
    len(source) == 177
    and len(processed) == 177
    and len(matched_codes) == 177
    and source_only == 0
    and processed_only == 0
    and name_mismatches == 0
    and report["missingness_mismatches"].sum() == 0
    and report["value_mismatches"].sum() == 0
    and total_range_errors == 0
)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

report_path = reports / "epi_2026_reconciliation_report.csv"
report.to_csv(report_path, index=False)

print("\n========== EPI SOURCE / PROCESSED RECONCILIATION ==========")
print("Source countries:", len(source))
print("Processed countries:", len(processed))
print("Matched countries:", len(matched_codes))
print("Source-only countries:", source_only)
print("Processed-only countries:", processed_only)
print("Country-name mismatches:", name_mismatches)
print("Score columns checked:", len(score_columns))

print("\n========== FEATURE VALUE COMPARISON ==========")
print(report.to_string(index=False))

print("\n========== RANGE CHECK ==========")
print("Values outside 0 to 100:", total_range_errors)

print("\nRECONCILIATION STATUS:", "PASS" if passed else "REVIEW REQUIRED")
print("Saved report:", report_path)

if not passed:
    raise ValueError("EPI source-to-processed reconciliation failed.")

print("\nEPI RECONCILIATION COMPLETED")
