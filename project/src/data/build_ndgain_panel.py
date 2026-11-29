import pandas as pd
from pathlib import Path

source_dir = Path("data/raw/environmental_indices/nd_gain/core")

files = {
    "gain.csv": "nd_gain",
    "vulnerability.csv": "vulnerability",
    "readiness.csv": "readiness",
}

datasets = {}
summaries = []

for filename, feature in files.items():
    path = source_dir / filename

    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path)
    df["ISO3"] = df["ISO3"].astype(str).str.strip().str.upper()
    df["Name"] = df["Name"].astype(str).str.strip()

    if df["ISO3"].duplicated().any():
        raise ValueError(f"Duplicate ISO3 codes in {filename}")

    if df["ISO3"].isna().any() or df["ISO3"].eq("").any():
        raise ValueError(f"Missing ISO3 codes in {filename}")

    year_columns = [str(y) for y in range(1995, 2025)]

    missing_years = [y for y in year_columns if y not in df.columns]
    if missing_years:
        raise ValueError(f"Missing year columns in {filename}: {missing_years}")

    long = df.melt(
        id_vars=["ISO3", "Name"],
        value_vars=year_columns,
        var_name="year",
        value_name=feature,
    )

    long["year"] = long["year"].astype(int)
    long[feature] = pd.to_numeric(long[feature], errors="coerce")

    values = long[feature].dropna()

    summaries.append({
        "dataset": feature,
        "countries": df["ISO3"].nunique(),
        "observations": len(values),
        "missing_values": int(long[feature].isna().sum()),
        "missing_percent": round(long[feature].isna().mean() * 100, 2),
        "minimum": values.min(),
        "median": values.median(),
        "maximum": values.max(),
    })

    datasets[feature] = long

# Check that all three files cover the same country identifiers.
base_codes = set(datasets["nd_gain"]["ISO3"])

for feature, data in datasets.items():
    if set(data["ISO3"]) != base_codes:
        raise ValueError(f"Country coverage differs in {feature}")

# Check country-name consistency.
name_maps = {
    feature: dict(zip(data["ISO3"], data["Name"]))
    for feature, data in datasets.items()
}

for code in base_codes:
    names = {mapping[code] for mapping in name_maps.values()}
    if len(names) != 1:
        raise ValueError(f"Country-name mismatch for {code}: {names}")

# Merge the three features on ISO3 and year.
panel = datasets["nd_gain"]

for feature in ["vulnerability", "readiness"]:
    panel = panel.merge(
        datasets[feature],
        on=["ISO3", "Name", "year"],
        how="outer",
        validate="one_to_one",
    )

panel = panel.rename(columns={
    "ISO3": "iso3",
    "Name": "country_name",
})

panel = panel.sort_values(["iso3", "year"]).reset_index(drop=True)

if panel.duplicated(["iso3", "year"]).any():
    raise ValueError("Duplicate country-year records in final panel.")

output_dir = Path("data/processed/environmental_indices")
output_dir.mkdir(parents=True, exist_ok=True)

output = output_dir / "ndgain_country_year_1995_2024.csv"
panel.to_csv(output, index=False)

summary = pd.DataFrame(summaries)

report_dir = Path("reports")
report_dir.mkdir(parents=True, exist_ok=True)

summary_path = report_dir / "ndgain_core_quality.csv"
summary.to_csv(summary_path, index=False)

yearly = (
    panel.groupby("year")
    .agg(
        countries=("iso3", "nunique"),
        complete_records=("nd_gain", "count"),
    )
    .reset_index()
)

yearly_path = report_dir / "ndgain_yearly_coverage.csv"
yearly.to_csv(yearly_path, index=False)

print("\n========== ND-GAIN DATASET SUMMARY ==========")
print("Countries:", panel["iso3"].nunique())
print("Years:", panel["year"].min(), "to", panel["year"].max())
print("Country-year rows:", len(panel))
print("Duplicate country-years:", panel.duplicated(["iso3", "year"]).sum())

print("\n========== FEATURE QUALITY ==========")
print(summary.to_string(index=False))

print("\n========== YEARLY COVERAGE ==========")
print(yearly.to_string(index=False))

print("\nSaved processed panel:", output)
print("Saved quality report:", summary_path)
print("Saved yearly coverage:", yearly_path)

print("\nND-GAIN PANEL BUILD COMPLETED")
