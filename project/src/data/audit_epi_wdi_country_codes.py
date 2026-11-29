import pandas as pd
from pathlib import Path

epi_path = Path(
    "data/raw/environmental_indices/epi/"
    "EPI_2026_Scores_Trends_Ranks.xlsx"
)

wdi_path = Path(
    "data/raw/wdi/wdi_country_year_2010_2024.csv"
)

epi = pd.read_excel(epi_path, sheet_name="data")
wdi = pd.read_csv(wdi_path, usecols=["iso3"])

epi["iso"] = epi["iso"].astype(str).str.strip().str.upper()
wdi["iso3"] = wdi["iso3"].astype(str).str.strip().str.upper()

if epi["iso"].duplicated().any():
    raise ValueError("Duplicate EPI ISO codes found.")

if wdi["iso3"].duplicated().any():
    print("Note: WDI contains repeated ISO3 codes across years.")

epi_codes = set(epi["iso"].dropna())
wdi_codes = set(wdi["iso3"].dropna())

matched_codes = epi_codes.intersection(wdi_codes)
epi_only = epi_codes - wdi_codes
wdi_only = wdi_codes - epi_codes

audit = epi[["iso", "country"]].copy()

audit["wdi_match"] = audit["iso"].isin(wdi_codes)

audit["status"] = audit["wdi_match"].map({
    True: "present_in_wdi",
    False: "not_in_selected_wdi_extract",
})

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

audit_path = reports / "epi_2026_wdi_country_code_audit.csv"
unmatched_path = reports / "epi_2026_unmatched_wdi_codes.csv"

audit.to_csv(audit_path, index=False)

audit[audit["wdi_match"] == False].to_csv(
    unmatched_path,
    index=False,
)

print("\n========== EPI / WDI COUNTRY CODE AUDIT ==========")
print("EPI countries:", len(epi_codes))
print("WDI distinct codes:", len(wdi_codes))
print("Matched EPI codes:", len(matched_codes))
print("EPI codes absent from WDI:", len(epi_only))
print("WDI codes absent from EPI:", len(wdi_only))

print("\n========== EPI COUNTRIES NOT IN WDI ==========")

if epi_only:
    print(
        audit.loc[
            audit["iso"].isin(epi_only),
            ["iso", "country"],
        ].to_string(index=False)
    )
else:
    print("None")

print("\nSaved audit:", audit_path)
print("Saved unmatched list:", unmatched_path)

print("\nEPI / WDI COUNTRY CODE AUDIT COMPLETED")
