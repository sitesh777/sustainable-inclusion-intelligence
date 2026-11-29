import numpy as np
import pandas as pd
from pathlib import Path

source_path = Path(
    "reports/imf_fas_sii_candidate_panel_2010_2024.csv"
)

processed_path = Path(
    "data/processed/imf_fas/"
    "imf_fas_sii_country_year_2010_2024.csv"
)

features = [
    "active_mobile_money_per_1000",
    "atms_per_100k_adults",
    "borrowers_households",
    "branches_per_100k_adults",
    "deposit_accounts_households",
    "depositors_households",
    "loan_accounts_households",
    "mobile_money_transactions_per_1000",
]

source = pd.read_csv(source_path)
processed = pd.read_csv(processed_path)

source_keys = ["COUNTRY", "year"]
processed_keys = ["country_name_imf", "year"]

for name, data, keys in [
    ("Source", source, source_keys),
    ("Processed", processed, processed_keys),
]:
    if data.duplicated(keys).any():
        raise ValueError(f"{name} contains duplicate country-year rows.")

    missing = [c for c in features + keys if c not in data.columns]
    if missing:
        raise ValueError(f"{name} is missing columns: {missing}")

comparison = source.merge(
    processed,
    left_on=source_keys,
    right_on=processed_keys,
    how="outer",
    suffixes=("_source", "_processed"),
    indicator=True,
    validate="one_to_one",
)

left_only = int((comparison["_merge"] == "left_only").sum())
right_only = int((comparison["_merge"] == "right_only").sum())
matched = comparison[comparison["_merge"] == "both"].copy()

results = []

for feature in features:
    source_values = pd.to_numeric(
        matched[f"{feature}_source"], errors="coerce"
    )
    processed_values = pd.to_numeric(
        matched[f"{feature}_processed"], errors="coerce"
    )

    missing_mismatches = int(
        (source_values.isna() != processed_values.isna()).sum()
    )

    numeric_mismatches = int(
        (
            ~np.isclose(
                source_values.to_numpy(dtype=float, na_value=np.nan),
                processed_values.to_numpy(dtype=float, na_value=np.nan),
                rtol=1e-12,
                atol=1e-12,
                equal_nan=True,
            )
        ).sum()
    )

    results.append({
        "feature": feature,
        "matched_country_years": len(matched),
        "missing_pattern_mismatches": missing_mismatches,
        "value_mismatches": numeric_mismatches,
    })

report = pd.DataFrame(results)

print("\n========== SOURCE / PROCESSED RECONCILIATION ==========")
print("Source rows:", len(source))
print("Processed rows:", len(processed))
print("Matched country-years:", len(matched))
print("Source-only country-years:", left_only)
print("Processed-only country-years:", right_only)

print("\n========== FEATURE VALUE COMPARISON ==========")
print(report.to_string(index=False))

# Check country-code consistency.
code_checks = {
    "missing_country_codes": int(processed["country_code"].isna().sum()),
    "duplicate_country_years": int(
        processed.duplicated(["country_code", "year"]).sum()
    ),
    "country_names_without_codes": int(
        processed.groupby("country_name_imf")["country_code"]
        .nunique()
        .gt(1).sum()
    ),
}

print("\n========== COUNTRY-CODE CHECKS ==========")
for check, value in code_checks.items():
    print(f"{check}: {value}")

passed = (
    left_only == 0
    and right_only == 0
    and report["missing_pattern_mismatches"].sum() == 0
    and report["value_mismatches"].sum() == 0
    and all(value == 0 for value in code_checks.values())
)

output = Path("reports/imf_fas_reconciliation_report.csv")
report.to_csv(output, index=False)

print("\nRECONCILIATION STATUS:", "PASS" if passed else "REVIEW REQUIRED")
print("Saved:", output)

if not passed:
    raise ValueError("IMF FAS reconciliation found discrepancies.")
