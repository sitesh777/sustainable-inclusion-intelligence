import pandas as pd
from pathlib import Path

from .load import _read_csv

source = Path(
    "data/raw/enterprise_surveys/aggregate/"
    "indicators_long_view_November_11_2024.csv"
)

codes = [
    "fin14", "fin23", "fin24", "fin16",
    "fin21", "fin20", "fin12", "fin13",
    "in25", "in26", "bready_in9",
    "bready_in18", "in19", "in20", "in24"
]

print("\n========== OVERALL COUNTRY-LEVEL ANALYSIS ==========")

df = _read_csv(
    source,
    usecols=[
        "country", "cabr", "year", "cut",
        "subcut", "indicator", "value", "N"
    ],
    dtype={"value": "string"},
    low_memory=False
)

for col in ["cut", "subcut", "indicator"]:
    df[col] = df[col].astype("string").str.strip()

df["numeric_value"] = pd.to_numeric(
    df["value"].str.strip().replace({".": pd.NA, "": pd.NA}),
    errors="coerce"
)

# Keep overall country-level observations only.
overall = df[
    df["indicator"].isin(codes)
    & df["cut"].str.casefold().eq("all")
    & df["subcut"].str.casefold().eq("all")
].copy()

results = []

for code in codes:

    group = overall[overall["indicator"] == code]
    valid = group[group["numeric_value"].notna()]

    results.append({
        "indicator": code,
        "total_rows": len(group),
        "valid_rows": len(valid),
        "missing_rows": group["numeric_value"].isna().sum(),
        "countries_with_data": valid["cabr"].nunique(),
        "country_year_observations": len(valid[["cabr", "year"]].drop_duplicates()),
        "duplicate_country_year_rows": valid.duplicated(["cabr", "year"]).sum(),
        "first_year": valid["year"].min(),
        "last_year": valid["year"].max(),
        "median_sample_size": valid["N"].median(),
        "minimum_value": valid["numeric_value"].min(),
        "maximum_value": valid["numeric_value"].max()
    })

report = pd.DataFrame(results)

output = Path("reports/enterprise_overall_indicator_coverage.csv")
output.parent.mkdir(parents=True, exist_ok=True)

report.to_csv(output, index=False)

print("\n========== OVERALL INDICATOR COVERAGE ==========")
print(report.to_string(index=False))

print("\n========== SAMPLE OVERALL COUNTRY RECORDS ==========")

print(
    overall[
        overall["indicator"].isin(
            ["fin14", "fin23", "in25", "in26", "bready_in9"]
        )
    ][
        ["country", "cabr", "year", "indicator",
         "value", "numeric_value", "N"]
    ].head(25).to_string(index=False)
)

print("\n========== REPORT SAVED ==========")
print(output)

print("\nANALYSIS COMPLETED")
