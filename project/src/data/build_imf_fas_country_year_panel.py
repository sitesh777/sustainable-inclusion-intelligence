import pandas as pd
from pathlib import Path

panel_path = Path(
    "reports/imf_fas_sii_candidate_panel_2010_2024.csv"
)

mapping_path = Path(
    "reports/imf_fas_country_mapping_audited.csv"
)

if not panel_path.exists():
    raise FileNotFoundError(panel_path)

if not mapping_path.exists():
    raise FileNotFoundError(mapping_path)

panel = pd.read_csv(panel_path)
mapping = pd.read_csv(mapping_path, dtype=str).fillna("")

# Standardize country names for an exact, auditable join.
panel["COUNTRY"] = panel["COUNTRY"].astype(str).str.strip()
mapping["country_name_imf"] = (
    mapping["country_name_imf"].astype(str).str.strip()
)

if mapping["country_name_imf"].duplicated().any():
    raise ValueError("Duplicate country names in mapping.")

if mapping["country_code"].duplicated().any():
    raise ValueError("Duplicate country codes in mapping.")

if panel.duplicated(["COUNTRY", "year"]).any():
    raise ValueError("Duplicate IMF country-year rows found.")

# Join the audited mapping without dropping IMF observations.
merged = panel.merge(
    mapping[
        [
            "country_name_imf",
            "iso3",
            "country_code",
            "code_standard",
            "wdi_merge_status",
        ]
    ],
    left_on="COUNTRY",
    right_on="country_name_imf",
    how="left",
    validate="many_to_one",
    indicator=True,
)

# Every IMF country in the candidate panel must be mapped.
unmatched = merged[merged["_merge"] != "both"]

if not unmatched.empty:
    print("\nUnmapped IMF country names:")
    print(unmatched["COUNTRY"].drop_duplicates().to_string(index=False))
    raise ValueError("Some IMF country names were not mapped.")

if merged["country_code"].isna().any():
    raise ValueError("Missing country codes after mapping.")

# The mapping should preserve unique country-year observations.
if merged.duplicated(["country_code", "year"]).any():
    raise ValueError("Duplicate country-code/year rows after mapping.")

merged = merged.drop(columns=["_merge", "country_name_imf"])

merged = merged.rename(
    columns={"COUNTRY": "country_name_imf"}
)

# Put identifiers first.
identifier_cols = [
    "country_code",
    "iso3",
    "code_standard",
    "country_name_imf",
    "year",
    "wdi_merge_status",
]

feature_cols = [
    col for col in merged.columns
    if col not in identifier_cols
]

merged = merged[identifier_cols + feature_cols]
merged = merged.sort_values(["country_code", "year"]).reset_index(drop=True)

# Save processed data separately from immutable raw data.
output_dir = Path("data/processed/imf_fas")
output_dir.mkdir(parents=True, exist_ok=True)

output_path = (
    output_dir / "imf_fas_sii_country_year_2010_2024.csv"
)

merged.to_csv(output_path, index=False)

print("\n========== IMF FAS COUNTRY-YEAR PANEL ==========")
print("Rows:", len(merged))
print("Countries:", merged["country_code"].nunique())
print("Years:", merged["year"].min(), "to", merged["year"].max())
print("Duplicate country-year rows:", merged.duplicated(
    ["country_code", "year"]
).sum())

print("\nWDI mapping status:")
print(merged["wdi_merge_status"].value_counts().to_string())

print("\nFeature missingness:")
for col in feature_cols:
    print(
        f"{col}: {merged[col].isna().sum()} "
        f"({merged[col].isna().mean() * 100:.2f}%)"
    )

print("\nSample records:")
print(merged.head(10).to_string(index=False))

print("\nSaved processed panel:", output_path)
print("\nIMF FAS COUNTRY-YEAR PANEL BUILD COMPLETED")
