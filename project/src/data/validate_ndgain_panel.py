import numpy as np
import pandas as pd
from pathlib import Path

source = Path(
    "data/processed/environmental_indices/"
    "ndgain_country_year_1995_2024.csv"
)

wdi_path = Path("data/raw/wdi/wdi_country_year_2010_2024.csv")

df = pd.read_csv(source)
wdi = pd.read_csv(wdi_path, usecols=["iso3"])

features = ["nd_gain", "vulnerability", "readiness"]

df["iso3"] = df["iso3"].astype(str).str.strip().str.upper()
wdi_codes = set(wdi["iso3"].dropna().astype(str).str.strip().str.upper())

if df.duplicated(["iso3", "year"]).any():
    raise ValueError("Duplicate country-year records found.")

if df["iso3"].isna().any() or df["iso3"].eq("").any():
    raise ValueError("Missing country codes.")

if set(df["year"]) != set(range(1995, 2025)):
    raise ValueError("Unexpected year coverage.")

# Numeric range checks.
range_report = []

for feature in features:
    df[feature] = pd.to_numeric(df[feature], errors="coerce")
    values = df[feature].dropna()

    lower, upper = (0, 100) if feature == "nd_gain" else (0, 1)

    invalid = values[~values.between(lower, upper)]

    range_report.append({
        "feature": feature,
        "valid": len(values),
        "missing": int(df[feature].isna().sum()),
        "missing_percent": round(df[feature].isna().mean() * 100, 2),
        "minimum": values.min(),
        "maximum": values.max(),
        "outside_expected_range": len(invalid),
    })

ranges = pd.DataFrame(range_report)

# Check overall score formula against the two component scores.
complete = df.dropna(subset=features).copy()

calculated = (
    complete["readiness"] - complete["vulnerability"] + 1
) * 50

difference = (complete["nd_gain"] - calculated).abs()

formula_mismatches = int((difference > 0.00001).sum())
max_difference = float(difference.max()) if len(difference) else None

# Year-by-year feature availability.
yearly = (
    df.groupby("year")
    .agg(
        countries=("iso3", "nunique"),
        nd_gain_available=("nd_gain", "count"),
        vulnerability_available=("vulnerability", "count"),
        readiness_available=("readiness", "count"),
        all_three_available=(
            "iso3",
            lambda x: int(
                df.loc[x.index, features].notna().all(axis=1).sum()
            ),
        ),
    )
    .reset_index()
)

# Identify countries with missing scores.
country_quality = (
    df.groupby(["iso3", "country_name"])
    .agg(
        nd_gain_missing=("nd_gain", lambda x: int(x.isna().sum())),
        vulnerability_missing=(
            "vulnerability", lambda x: int(x.isna().sum())
        ),
        readiness_missing=("readiness", lambda x: int(x.isna().sum())),
    )
    .reset_index()
)

missing_countries = country_quality[
    country_quality[[
        "nd_gain_missing",
        "vulnerability_missing",
        "readiness_missing",
    ]].sum(axis=1) > 0
]

# WDI country-code overlap.
nd_codes = set(df["iso3"])
overlap = nd_codes.intersection(wdi_codes)

df["wdi_match"] = df["iso3"].isin(wdi_codes)

# Create 2010-2024 panel without dropping countries.
recent = df[df["year"].between(2010, 2024)].copy()

output_dir = Path("data/processed/environmental_indices")
output_dir.mkdir(parents=True, exist_ok=True)

recent_path = output_dir / "ndgain_country_year_2010_2024.csv"
recent.to_csv(recent_path, index=False)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

ranges.to_csv(reports / "ndgain_feature_quality.csv", index=False)
yearly.to_csv(reports / "ndgain_yearly_coverage_corrected.csv", index=False)
missing_countries.to_csv(
    reports / "ndgain_missing_country_audit.csv", index=False
)

print("\n========== ND-GAIN VALIDATION ==========")
print("Countries:", df["iso3"].nunique())
print("Rows:", len(df))
print("Duplicate country-years:", df.duplicated(["iso3", "year"]).sum())

print("\n========== FEATURE QUALITY ==========")
print(ranges.to_string(index=False))

print("\n========== SCORE FORMULA CHECK ==========")
print("Complete observations:", len(complete))
print("Formula mismatches:", formula_mismatches)
print("Maximum absolute difference:", max_difference)

print("\n========== MISSING COUNTRY DETAILS ==========")
if missing_countries.empty:
    print("No countries have missing scores.")
else:
    print(missing_countries.to_string(index=False))

print("\n========== WDI COUNTRY OVERLAP ==========")
print("ND-GAIN countries:", len(nd_codes))
print("WDI countries:", len(wdi_codes))
print("Matched codes:", len(overlap))
print("ND-GAIN codes absent from WDI:", len(nd_codes - wdi_codes))

print("\n========== 2010-2024 PANEL ==========")
print("Rows:", len(recent))
print("Countries:", recent["iso3"].nunique())
print("Years:", recent["year"].min(), "to", recent["year"].max())

print("\n========== YEARLY COVERAGE ==========")
print(yearly.to_string(index=False))

print("\nSaved 2010-2024 panel:", recent_path)
print("\nND-GAIN VALIDATION COMPLETED")
