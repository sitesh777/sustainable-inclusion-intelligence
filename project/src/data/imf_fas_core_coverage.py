import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(source, low_memory=False)

selected_indicators = [
    "Borrowers",
    "Deposit accounts",
    "Depositors",
    "Loan accounts",
    "Branches excluding headquarters",
    "Automated teller machines (ATMs)",
    "Active mobile money accounts",
    "Mobile money transactions (during the reference year)",
]

selected_transformations = [
    "Per 1,000 adults",
    "Per 100,000 adults",
]

# Use total-sex observations for the initial country-level features.
data = df[
    df["INDICATOR"].isin(selected_indicators)
    & df["TYPE_OF_TRANSFORMATION"].isin(selected_transformations)
    & (df["SEX"] == "Total")
].copy()

dimension_cols = [
    "INDICATOR",
    "SECTOR",
    "COUNTERPARTY_SECTOR",
    "TYPE_OF_TRANSFORMATION",
    "UNIT",
]

for col in dimension_cols:
    data[col] = data[col].fillna("Missing").astype(str)

year_cols = [str(year) for year in range(2010, 2025)]

long_df = data.melt(
    id_vars=dimension_cols + ["COUNTRY", "SERIES_CODE"],
    value_vars=year_cols,
    var_name="year",
    value_name="value",
)

long_df["year"] = long_df["year"].astype(int)
long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")

valid = long_df.dropna(subset=["value"]).copy()

coverage = (
    valid.groupby(dimension_cols, dropna=False)
    .agg(
        countries=("COUNTRY", "nunique"),
        country_years=("year", "count"),
        distinct_series=("SERIES_CODE", "nunique"),
        first_year=("year", "min"),
        last_year=("year", "max"),
    )
    .reset_index()
    .sort_values(["INDICATOR", "countries"], ascending=[True, False])
)

output = Path("reports/imf_fas_core_exact_coverage.csv")
output.parent.mkdir(parents=True, exist_ok=True)
coverage.to_csv(output, index=False)

print("\n========== EXACT CORE SERIES COVERAGE ==========")

if coverage.empty:
    print("No matching total-sex normalized series found.")
else:
    print(coverage.to_string(index=False))

print("\nTotal valid country-year observations:", len(valid))
print("Countries across all selected series:", valid["COUNTRY"].nunique())
print("Selected series combinations:", len(coverage))

print("\nSaved report:", output)
print("\nIMF FAS EXACT COVERAGE CHECK COMPLETED")
