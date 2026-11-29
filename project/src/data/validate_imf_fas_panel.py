import pandas as pd
from pathlib import Path

source = Path(
    "data/processed/imf_fas/"
    "imf_fas_sii_country_year_2010_2024.csv"
)

df = pd.read_csv(source)

features = [
    "active_mobile_money_per_1000",
    "atms_per_100k_adults",
    "borrowers_households",
    "branches_per_100k_adults",
    "deposit_accounts_households",
    "depositors_households",
    "loan_accounts_households",
    "mobile_money_transactions_per_1000",
]

required = [
    "country_code",
    "iso3",
    "country_name_imf",
    "year",
    "wdi_merge_status",
] + features

missing_columns = [c for c in required if c not in df.columns]
if missing_columns:
    raise ValueError(f"Missing columns: {missing_columns}")

if df.duplicated(["country_code", "year"]).any():
    raise ValueError("Duplicate country-year observations found.")

if not df["year"].between(2010, 2024).all():
    raise ValueError("Unexpected year found.")

if df["country_code"].isna().any():
    raise ValueError("Missing country codes.")

if df.groupby("country_code")["country_name_imf"].nunique().max() > 1:
    raise ValueError("A country code maps to multiple IMF country names.")

if df.groupby("country_name_imf")["country_code"].nunique().max() > 1:
    raise ValueError("An IMF country name maps to multiple country codes.")

if not (
    df["wdi_merge_status"] == "present_in_selected_wdi_extract"
).all():
    raise ValueError("Unexpected WDI mapping status.")

for feature in features:
    df[feature] = pd.to_numeric(df[feature], errors="coerce")

negative_counts = {
    feature: int((df[feature] < 0).sum())
    for feature in features
}

if sum(negative_counts.values()) > 0:
    raise ValueError(f"Negative indicator values: {negative_counts}")

empty_rows = int(df[features].isna().all(axis=1).sum())

yearly = (
    df.groupby("year")
    .agg(
        countries=("country_code", "nunique"),
        country_year_rows=("country_code", "size"),
    )
    .reset_index()
)

quality_rows = []

for feature in features:
    values = df[feature].dropna()

    quality_rows.append({
        "feature": feature,
        "valid_observations": len(values),
        "missing_observations": int(df[feature].isna().sum()),
        "missing_percent": round(df[feature].isna().mean() * 100, 2),
        "countries_reporting": df.loc[
            df[feature].notna(), "country_code"
        ].nunique(),
        "minimum": values.min() if len(values) else None,
        "median": values.median() if len(values) else None,
        "p95": values.quantile(0.95) if len(values) else None,
        "maximum": values.max() if len(values) else None,
        "zero_values": int((values == 0).sum()),
    })

quality = pd.DataFrame(quality_rows)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

yearly_path = reports / "imf_fas_panel_yearly_qa.csv"
quality_path = reports / "imf_fas_panel_feature_qa.csv"

yearly.to_csv(yearly_path, index=False)
quality.to_csv(quality_path, index=False)

print("\n========== IMF FAS PANEL VALIDATION ==========")
print("Total rows:", len(df))
print("Unique countries:", df["country_code"].nunique())
print("Year range:", df["year"].min(), "to", df["year"].max())
print("Duplicate country-years:", df.duplicated(
    ["country_code", "year"]
).sum())
print("Completely empty feature rows:", empty_rows)
print("Negative feature values:", sum(negative_counts.values()))

print("\n========== YEARLY COUNTRY COVERAGE ==========")
print(yearly.to_string(index=False))

print("\n========== FEATURE QUALITY ==========")
print(quality.round(3).to_string(index=False))

print("\nSaved yearly QA:", yearly_path)
print("Saved feature QA:", quality_path)

print("\nIMF FAS PANEL VALIDATION COMPLETED")
