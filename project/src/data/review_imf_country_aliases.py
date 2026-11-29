import pandas as pd
import pycountry
from pathlib import Path

source = Path("reports/imf_fas_country_iso3_mapping.csv")

mapping = pd.read_csv(source, dtype=str).fillna("")

# Explicit mapping of IMF country names to standard ISO3 codes.
reviewed_aliases = {
    "Afghanistan, Islamic Republic of": "AFG",
    "Andorra, Principality of": "AND",
    "Anguilla, United Kingdom-British Overseas Territory": "AIA",
    "Armenia, Republic of": "ARM",
    "Aruba, Kingdom of the Netherlands": "ABW",
    "Azerbaijan, Republic of": "AZE",
    "Bahrain, Kingdom of": "BHR",
    "Belarus, Republic of": "BLR",
    "China, People's Republic of": "CHN",
    "Comoros, Union of the": "COM",
    "Congo, Republic of": "COG",
    "Croatia, Republic of": "HRV",
    "Curaçao, Kingdom of the Netherlands": "CUW",
    "Egypt, Arab Republic of": "EGY",
    "Equatorial Guinea, Republic of": "GNQ",
    "Estonia, Republic of": "EST",
    "Eswatini, Kingdom of": "SWZ",
    "Ethiopia, The Federal Democratic Republic of": "ETH",
    "Fiji, Republic of": "FJI",
    "Hong Kong Special Administrative Region, People's Republic of China": "HKG",
    "Kazakhstan, Republic of": "KAZ",
    "Latvia, Republic of": "LVA",
    "Lesotho, Kingdom of": "LSO",
    "Liechtenstein, Principality of": "LIE",
    "Lithuania, Republic of": "LTU",
    "Macao Special Administrative Region, People's Republic of China": "MAC",
    "Madagascar, Republic of": "MDG",
    "Marshall Islands, Republic of the": "MHL",
    "Mauritania, Islamic Republic of": "MRT",
    "Montserrat, United Kingdom-British Overseas Territory": "MSR",
    "Mozambique, Republic of": "MOZ",
    "Naoero, Republic of": "NRU",
    "Netherlands, The": "NLD",
    "North Macedonia, Republic of": "MKD",
    "Palau, Republic of": "PLW",
    "Poland, Republic of": "POL",
    "San Marino, Republic of": "SMR",
    "Serbia, Republic of": "SRB",
    "Slovenia, Republic of": "SVN",
    "South Sudan, Republic of": "SSD",
    "St. Kitts and Nevis": "KNA",
    "St. Lucia": "LCA",
    "St. Vincent and the Grenadines": "VCT",
    "São Tomé and Príncipe, Democratic Republic of": "STP",
    "Tajikistan, Republic of": "TJK",
    "Timor-Leste, Democratic Republic of": "TLS",
    "Türkiye, Republic of": "TUR",
    "Uzbekistan, Republic of": "UZB",
    "Venezuela, República Bolivariana de": "VEN",
    "Yemen, Republic of": "YEM",
}

# Verify that every alias uses a valid ISO 3166-1 alpha-3 code.
for country_name, code in reviewed_aliases.items():
    if pycountry.countries.get(alpha_3=code) is None:
        raise ValueError(
            f"Invalid ISO3 code: {country_name} -> {code}"
        )

# Apply aliases only where the IMF name is currently unmatched.
updated = 0

for country_name, code in reviewed_aliases.items():
    mask = mapping["country_name_imf"] == country_name

    if not mask.any():
        raise ValueError(
            f"IMF country name not found in mapping: {country_name}"
        )

    if (mapping.loc[mask, "iso3"] != "").any():
        raise ValueError(
            f"Country already has an ISO3 assignment: {country_name}"
        )

    mapping.loc[mask, "iso3"] = code
    mapping.loc[mask, "mapping_method"] = "explicit_reviewed_alias"
    mapping.loc[mask, "review_required"] = "False"

    updated += 1

# Kosovo deliberately remains pending until WDI compatibility is checked.
kosovo = mapping["country_name_imf"] == "Kosovo, Republic of"

if kosovo.any():
    mapping.loc[kosovo, "iso3"] = ""
    mapping.loc[kosovo, "mapping_method"] = "pending_WDI_code_check"
    mapping.loc[kosovo, "review_required"] = "True"

reports = Path("reports")

reviewed_path = reports / "imf_fas_country_iso3_mapping_reviewed.csv"
pending_path = reports / "imf_fas_country_iso3_mapping_pending.csv"

mapping.to_csv(reviewed_path, index=False)

pending = mapping[mapping["iso3"] == ""].copy()
pending.to_csv(pending_path, index=False)

print("\n========== REVIEWED COUNTRY MAPPING ==========")
print("Total IMF country names:", len(mapping))
print("New reviewed aliases applied:", updated)
print(
    "Exact name matches:",
    (mapping["mapping_method"] == "exact_pycountry_name").sum()
)
print(
    "Previously defined aliases:",
    (mapping["mapping_method"] == "explicit_alias").sum()
)
print(
    "New reviewed aliases:",
    (mapping["mapping_method"] == "explicit_reviewed_alias").sum()
)
print("Pending country names:", len(pending))
print("Unique assigned codes:", mapping["iso3"].replace("", pd.NA).nunique())

print("\n========== PENDING NAMES ==========")
if pending.empty:
    print("None")
else:
    print(pending[["country_name_imf", "mapping_method"]].to_string(index=False))

print("\nSaved reviewed mapping:", reviewed_path)
print("Saved pending list:", pending_path)
print("\nREVIEWED COUNTRY MAPPING COMPLETED")
