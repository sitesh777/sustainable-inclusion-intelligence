import pandas as pd
from pathlib import Path

mapping_path = Path("reports/imf_fas_country_code_mapping_final.csv")
wdi_path = Path("data/raw/wdi/wdi_country_year_2010_2024.csv")

mapping = pd.read_csv(mapping_path, dtype=str).fillna("")
wdi = pd.read_csv(wdi_path, usecols=["iso3"])

wdi_codes = set(wdi["iso3"].dropna().astype(str))

# Check mapping integrity.
assert len(mapping) == 195, "Expected 195 IMF country names."
assert mapping["country_name_imf"].nunique() == 195
assert mapping["country_code"].nunique() == 195

mapping["wdi_merge_status"] = mapping["country_code"].apply(
    lambda code: (
        "present_in_selected_wdi_extract"
        if code in wdi_codes
        else "not_in_selected_wdi_extract"
    )
)

# All country names now have an explicitly assigned code.
mapping["mapping_review_required"] = False

output = Path("reports/imf_fas_country_mapping_audited.csv")
mapping.to_csv(output, index=False)

print("\n========== FINAL COUNTRY MAPPING AUDIT ==========")
print("IMF country names:", len(mapping))
print("Unique country codes:", mapping["country_code"].nunique())
print("Codes present in WDI extract:", 
      (mapping["wdi_merge_status"] == "present_in_selected_wdi_extract").sum())
print("Codes absent from WDI extract:",
      (mapping["wdi_merge_status"] == "not_in_selected_wdi_extract").sum())

print("\n========== COUNTRIES WITHOUT WDI ROWS ==========")
print(
    mapping.loc[
        mapping["wdi_merge_status"] == "not_in_selected_wdi_extract",
        ["country_name_imf", "country_code"]
    ].to_string(index=False)
)

print("\nSaved:", output)
print("\nCOUNTRY MAPPING AUDIT COMPLETED")
