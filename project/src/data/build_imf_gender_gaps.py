import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(source, low_memory=False)

selected = [
    "Borrowers",
    "Deposit accounts",
    "Depositors",
    "Loan accounts",
]

# Use one consistent institutional and customer definition.
data = df[
    df["INDICATOR"].isin(selected)
    & (df["SECTOR"] == "Deposit-taking corporations, except the central bank")
    & (df["COUNTERPARTY_SECTOR"] == "Households")
    & (df["TYPE_OF_TRANSFORMATION"] == "Per 1,000 adults")
    & df["SEX"].isin(["Female", "Male"])
].copy()

year_cols = [str(year) for year in range(2010, 2025)]

long_df = data.melt(
    id_vars=["COUNTRY", "INDICATOR", "SEX"],
    value_vars=year_cols,
    var_name="year",
    value_name="value",
)

long_df["year"] = long_df["year"].astype(int)
long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")

long_df = long_df.dropna(subset=["value"])

# Ensure there is only one observation per country, indicator,
# year and sex before calculating gaps.
keys = ["COUNTRY", "INDICATOR", "year", "SEX"]

duplicate_count = int(long_df.duplicated(subset=keys).sum())

if duplicate_count:
    raise ValueError(
        f"Found {duplicate_count} duplicate observations. "
        "Do not calculate gender gaps until these are resolved."
    )

wide = long_df.pivot(
    index=["COUNTRY", "INDICATOR", "year"],
    columns="SEX",
    values="value",
).reset_index()

if "Female" not in wide.columns or "Male" not in wide.columns:
    raise ValueError("Female or Male observations are missing.")

# Only compare country-years with both observations.
wide = wide.dropna(subset=["Female", "Male"]).copy()

wide = wide.rename(
    columns={
        "Female": "female_rate_per_1000",
        "Male": "male_rate_per_1000",
    }
)

wide["gender_gap_female_minus_male"] = (
    wide["female_rate_per_1000"]
    - wide["male_rate_per_1000"]
)

wide["female_to_male_rate_ratio"] = (
    wide["female_rate_per_1000"]
    / wide["male_rate_per_1000"].replace(0, pd.NA)
)

wide["year"] = wide["year"].astype(int)

output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

detail_path = output_dir / "imf_fas_gender_gaps_bank_households.csv"
summary_path = output_dir / "imf_fas_gender_gap_summary.csv"

wide.to_csv(detail_path, index=False)

summary = (
    wide.groupby("INDICATOR")
    .agg(
        countries=("COUNTRY", "nunique"),
        matched_country_years=("year", "count"),
        first_year=("year", "min"),
        last_year=("year", "max"),
        mean_female_rate=("female_rate_per_1000", "mean"),
        mean_male_rate=("male_rate_per_1000", "mean"),
        mean_gender_gap=("gender_gap_female_minus_male", "mean"),
    )
    .reset_index()
)

summary.to_csv(summary_path, index=False)

print("\n========== GENDER GAP SUMMARY ==========")
print(summary.round(3).to_string(index=False))

print("\nTotal matched country-year observations:", len(wide))
print("Countries represented:", wide["COUNTRY"].nunique())

print("\nSaved detailed data:", detail_path)
print("Saved summary:", summary_path)

print("\nIMF FAS GENDER GAP CALCULATION COMPLETED")
