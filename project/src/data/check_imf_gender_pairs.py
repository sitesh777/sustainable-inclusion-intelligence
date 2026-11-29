import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(path, low_memory=False)

selected = [
    "Borrowers",
    "Deposit accounts",
    "Depositors",
    "Loan accounts",
]

result = df[
    df["INDICATOR"].isin(selected)
    & df["SEX"].isin(["Female", "Male"])
    & df["TYPE_OF_TRANSFORMATION"].isin(
        ["Per 1,000 adults", "Per 100,000 adults"]
    )
].copy()

year_cols = [str(y) for y in range(2010, 2025)]

dimension_cols = [
    "COUNTRY",
    "INDICATOR",
    "SECTOR",
    "COUNTERPARTY_SECTOR",
    "TYPE_OF_TRANSFORMATION",
    "FREQUENCY",
    "SCALE",
    "UNIT",
]

# Keep missing categories explicit so they do not disappear during grouping.
for col in dimension_cols:
    result[col] = result[col].fillna("Missing").astype(str)

long_df = result.melt(
    id_vars=dimension_cols + ["SEX"],
    value_vars=year_cols,
    var_name="year",
    value_name="value",
)

long_df["year"] = long_df["year"].astype(int)
long_df["value"] = pd.to_numeric(long_df["value"], errors="coerce")

long_df = long_df.dropna(subset=["value"])

# Check whether any matching dimensions have multiple records
# for the same sex and year.
pair_keys = dimension_cols + ["year"]

duplicate_rows = long_df.duplicated(
    subset=pair_keys + ["SEX"],
    keep=False,
)

print("\n========== DUPLICATE MATCH CHECK ==========")
print("Rows involved in duplicate matches:", int(duplicate_rows.sum()))

# Pivot female and male values onto the same country-year row.
paired = long_df.pivot_table(
    index=pair_keys,
    columns="SEX",
    values="value",
    aggfunc="first",
).reset_index()

if "Female" not in paired.columns:
    paired["Female"] = pd.NA

if "Male" not in paired.columns:
    paired["Male"] = pd.NA

paired["both_sexes_available"] = (
    paired["Female"].notna() & paired["Male"].notna()
)

matched = paired[paired["both_sexes_available"]].copy()

summary = (
    matched.groupby(
        [
            "INDICATOR",
            "TYPE_OF_TRANSFORMATION",
            "SECTOR",
            "COUNTERPARTY_SECTOR",
    ],
        dropna=False,
    )
    .agg(
        paired_countries=("COUNTRY", "nunique"),
        paired_country_years=("year", "count"),
        first_year=("year", "min"),
        last_year=("year", "max"),
    )
    .reset_index()
    .sort_values(
        ["INDICATOR", "paired_countries"],
        ascending=[True, False],
    )
)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

summary_path = reports / "imf_fas_gender_paired_coverage.csv"
pairs_path = reports / "imf_fas_gender_paired_country_year.csv"

summary.to_csv(summary_path, index=False)

matched.to_csv(
    pairs_path,
    index=False,
)

print("\n========== MATCHED FEMALE-MALE COVERAGE ==========")
if summary.empty:
    print("No matched female-male country-year series found.")
else:
    print(summary.to_string(index=False))

print("\n========== TOTAL MATCHED RECORDS ==========")
print("Matched country-year records:", len(matched))
print("Countries represented:", matched["COUNTRY"].nunique())

print("\nSaved summary:", summary_path)
print("Saved matched records:", pairs_path)

print("\nIMF FAS GENDER PAIR CHECK COMPLETED")
