import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(path, low_memory=False)

year_cols = [str(y) for y in range(2010, 2025)]

# Convert wide annual data into country-indicator-year records
long_df = df.melt(
    id_vars=[
        "COUNTRY",
        "INDICATOR",
        "SERIES_CODE",
        "SECTOR",
        "SEX",
        "UNIT",
    ],
    value_vars=year_cols,
    var_name="year",
    value_name="value",
)

long_df["year"] = long_df["year"].astype(int)

# Keep only rows with an actual reported value
valid = long_df.dropna(subset=["value"]).copy()

coverage = (
    valid.groupby("INDICATOR")
    .agg(
        reported_observations=("value", "count"),
        countries=("COUNTRY", "nunique"),
        first_year=("year", "min"),
        last_year=("year", "max"),
        units=("UNIT", lambda x: ", ".join(sorted(x.dropna().unique()))),
    )
    .reset_index()
    .sort_values("countries", ascending=False)
)

output = Path("reports/imf_fas_indicator_coverage_2010_2024.csv")
output.parent.mkdir(parents=True, exist_ok=True)
coverage.to_csv(output, index=False)

print("\n========== IMF FAS INDICATOR COVERAGE ==========")
print(coverage.to_string(index=False))
print("\nSaved report:", output)
print("\nTotal reported observations:", len(valid))
print("Indicators with reported values:", len(coverage))
print("\nIMF FAS COVERAGE CHECK COMPLETED")
