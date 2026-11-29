import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(path, low_memory=False)

selected = [
    "Deposit accounts",
    "Depositors",
    "Borrowers",
    "Loan accounts",
    "Outstanding deposits",
    "Outstanding loans",
    "Automated teller machines (ATMs)",
    "Branches excluding headquarters",
    "Mobile and internet banking transactions (during the reference year)",
    "Active mobile money accounts",
    "Mobile money transactions (during the reference year)",
]

result = df[df["INDICATOR"].isin(selected)].copy()

dimensions = [
    "SECTOR",
    "COUNTERPARTY_SECTOR",
    "SEX",
    "TYPE_OF_TRANSFORMATION",
    "FREQUENCY",
    "SCALE",
    "UNIT",
]

for col in dimensions:
    result[col] = result[col].fillna("Missing").astype(str)

print("\n========== DIMENSION SUMMARY ==========")

for col in dimensions:
    print(f"\n--- {col} ---")
    print(result[col].value_counts().head(20).to_string())

summary = (
    result.groupby(["INDICATOR", "UNIT", "SECTOR"], dropna=False)
    .agg(
        series_count=("SERIES_CODE", "nunique"),
        countries=("COUNTRY", "nunique"),
    )
    .reset_index()
    .sort_values(["INDICATOR", "UNIT", "SECTOR"])
)

output = Path("reports/imf_fas_selected_series_summary.csv")
output.parent.mkdir(parents=True, exist_ok=True)
summary.to_csv(output, index=False)

print("\n========== INDICATOR / UNIT / SECTOR SUMMARY ==========")
print(summary.to_string(index=False))
print("\nSaved:", output)
print("\nIMF FAS DIMENSION SUMMARY COMPLETED")
