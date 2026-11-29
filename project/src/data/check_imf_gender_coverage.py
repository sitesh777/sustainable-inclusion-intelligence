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
    "Active mobile money accounts",
]

result = df[
    df["INDICATOR"].isin(selected)
    & df["TYPE_OF_TRANSFORMATION"].isin(
        ["Per 1,000 adults", "Per 100,000 adults"]
    )
].copy()

year_cols = [str(y) for y in range(2010, 2025)]

long_df = result.melt(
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

long_df["year"] = long_df["year"].astype(int)

valid = long_df.dropna(subset=["value"])

coverage = (
    valid.groupby(["INDICATOR", "SEX"])
    .agg(
        countries=("COUNTRY", "nunique"),
        observations=("value", "count"),
        first_year=("year", "min"),
        last_year=("year", "max"),
    )
    .reset_index()
    .sort_values(["INDICATOR", "SEX"])
)

output = Path("reports/imf_fas_gender_coverage.csv")
output.parent.mkdir(parents=True, exist_ok=True)
coverage.to_csv(output, index=False)

print("\n========== IMF FAS GENDER COVERAGE ==========")
print(coverage.to_string(index=False))

print("\nSaved:", output)
print("\nIMF FAS GENDER COVERAGE CHECK COMPLETED")
