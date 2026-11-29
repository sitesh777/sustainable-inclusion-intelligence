import pandas as pd
from pathlib import Path

mapping_path = Path(
    "reports/imf_fas_country_iso3_mapping_reviewed.csv"
)

wdi_path = Path(
    "data/raw/wdi/wdi_country_year_2010_2024.csv"
)

mapping = pd.read_csv(mapping_path, dtype=str).fillna("")
wdi = pd.read_csv(wdi_path, usecols=["iso3"])

# Validate the source mapping.
if mapping["country_name_imf"].duplicated().any():
    raise ValueError("Duplicate IMF country names found.")

kosovo_name = "Kosovo, Republic of"
kosovo = mapping["country_name_imf"] == kosovo_name

if kosovo.sum() != 1:
    raise ValueError("Expected exactly one Kosovo record.")

wdi_codes = set(wdi["iso3"].dropna().astype(str).str.strip())

if "XKX" not in wdi_codes:
    raise ValueError("XKX is not present in the WDI country codes.")

# Preserve official ISO3 codes separately from World Bank codes.
mapping["country_code"] = mapping["iso3"]
mapping["code_standard"] = "ISO 3166-1 alpha-3"

# Kosovo uses the World Bank WB-3 statistical code.
mapping.loc[kosovo, "iso3"] = ""
mapping.loc[kosovo, "country_code"] = "XKX"
mapping.loc[kosovo, "mapping_method"] = (
    "world_bank_statistical_code_wdi_verified"
)
mapping.loc[kosovo, "code_standard"] = (
    "World Bank WB-3 statistical code; not official ISO3"
)

# Verify every assigned code against the actual WDI dataset.
mapping["wdi_code_match"] = mapping["country_code"].isin(wdi_codes)

mapping["review_required"] = ~mapping["wdi_code_match"]

# Ensure all country names have an assigned code.
if mapping["country_code"].eq("").any():
    raise ValueError("Some IMF country names still lack a country code.")

# Ensure no two IMF names accidentally map to the same country code.
duplicates = mapping[
    mapping["country_code"].duplicated(keep=False)
].sort_values("country_code")

if not duplicates.empty:
    raise ValueError(
        "Duplicate country-code assignments found:\n"
        + duplicates[
            ["country_name_imf", "country_code"]
        ].to_string(index=False)
    )

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

final_path = reports / "imf_fas_country_code_mapping_final.csv"
pending_path = reports / "imf_fas_country_code_mapping_unmatched_wdi.csv"

mapping.to_csv(final_path, index=False)

pending = mapping[~mapping["wdi_code_match"]].copy()
pending.to_csv(pending_path, index=False)

print("\n========== FINAL IMF COUNTRY MAPPING ==========")
print("Total IMF country names:", len(mapping))
print("Unique country codes:", mapping["country_code"].nunique())
print("Official ISO3 assignments:", mapping["iso3"].ne("").sum())
print("World Bank statistical-code assignments:", (mapping["code_standard"] != "ISO 3166-1 alpha-3").sum())
print("Codes matched in WDI:", int(mapping["wdi_code_match"].sum()))
print("Pending WDI matches:", len(pending))

print("\n========== KOSOVO VALIDATION ==========")
print(
    mapping.loc[
        kosovo,
        [
            "country_name_imf",
            "iso3",
            "country_code",
            "code_standard",
            "wdi_code_match",
        ],
    ].to_string(index=False)
)

print("\nSaved final mapping:", final_path)
print("Saved unmatched WDI codes:", pending_path)

print("\nFINAL IMF COUNTRY MAPPING COMPLETED")
