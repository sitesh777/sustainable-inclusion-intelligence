import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(path, low_memory=False)

selected = [
    "Borrowers",
    "Depositors",
    "Deposit accounts",
    "Loan accounts",
    "Branches excluding headquarters",
    "Automated teller machines (ATMs)",
    "Active mobile money accounts",
    "Mobile money transactions (during the reference year)",
]

result = df[df["INDICATOR"].isin(selected)].copy()

result["transformation"] = (
    result["TYPE_OF_TRANSFORMATION"].fillna("").astype(str)
)

normalized = result[
    result["transformation"].str.contains(
        "Per 1,000 adults|Per 100,000 adults",
        case=False,
        regex=True,
    )
].copy()

year_cols = [str(y) for y in range(2010, 2025)]

normalized_long = normalized.melt(
    id_vars=[
        "INDICATOR",
        "SERIES_CODE",
        "COUNTRY",
        "SECTOR",
        "SEX",
        "TYPE_OF_TRANSFORMATION",
        "UNIT",
    ],
    value_vars=year_cols,
    var_name="year",
    value_name="value",
)

normalized_long["year"] = normalized_long["year"].astype(int)

coverage = (
    normalized_long.dropna(subset=["value"])
    .groupby(
        ["INDICATOR", "TYPE_OF_TRANSFORMATION", "UNIT"],
        dropna=False,
    )
    .agg(
        countries=("COUNTRY", "nunique"),
        observations=("value", "count"),
        first_year=("year", "min"),
        last_year=("year", "max"),
    )
    .reset_index()
    .sort_values(["INDICATOR", "TYPE_OF_TRANSFORMATION"])
)

output = Path("reports/imf_fas_normalized_indicator_coverage.csv")
output.parent.mkdir(parents=True, exist_ok=True)
coverage.to_csv(output, index=False)

print("\n========== NORMALIZED IMF FAS INDICATORS ==========")
if coverage.empty:
    print("No normalized series found for the selected indicators.")
else:
    print(coverage.to_string(index=False))

print("\nSaved:", output)
print("\nNORMALIZED INDICATOR CHECK COMPLETED")
