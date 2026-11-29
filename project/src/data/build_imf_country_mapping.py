import re
import unicodedata
import pandas as pd
import pycountry
from pathlib import Path

source = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(source, usecols=["COUNTRY"], low_memory=False)

def normalize(name):
    text = unicodedata.normalize("NFKD", str(name))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.casefold()
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


# Build an exact-name dictionary from the ISO country database.
exact_lookup = {}
ambiguous_names = set()

for country in pycountry.countries:
    for field in ["name", "official_name", "common_name"]:
        value = getattr(country, field, None)

        if not value:
            continue

        key = normalize(value)
        code = country.alpha_3

        if key in exact_lookup and exact_lookup[key] != code:
            ambiguous_names.add(key)
        else:
            exact_lookup[key] = code

# Do not use ambiguous names for automatic mapping.
for key in ambiguous_names:
    exact_lookup.pop(key, None)


# Explicit aliases for common IMF / World Bank country-name variations.
# Each code is an ISO3 code.
aliases = {
    "Bahamas, The": "BHS",
    "Gambia, The": "GMB",
    "Congo, Dem. Rep.": "COD",
    "Congo, Democratic Republic of the": "COD",
    "Democratic Republic of the Congo": "COD",
    "Congo, Rep.": "COG",
    "Republic of the Congo": "COG",
    "Korea, Rep.": "KOR",
    "Korea, Dem. People's Rep.": "PRK",
    "Iran, Islamic Rep.": "IRN",
    "Venezuela, RB": "VEN",
    "Egypt, Arab Rep.": "EGY",
    "Yemen, Rep.": "YEM",
    "Lao PDR": "LAO",
    "Micronesia, Fed. Sts.": "FSM",
    "Russian Federation": "RUS",
    "Slovak Republic": "SVK",
    "Czech Republic": "CZE",
    "Syrian Arab Republic": "SYR",
    "Brunei Darussalam": "BRN",
    "Cote d'Ivoire": "CIV",
    "Côte d'Ivoire": "CIV",
    "Turkiye": "TUR",
    "Türkiye": "TUR",
    "Kyrgyz Republic": "KGZ",
    "Hong Kong SAR, China": "HKG",
    "Macao SAR, China": "MAC",
    "Taiwan Province of China": "TWN",
    "West Bank and Gaza": "PSE",
    "Curacao": "CUW",
    "Sint Maarten": "SXM",
    "Virgin Islands, U.S.": "VIR",
    "United States of America": "USA",
}

alias_lookup = {
    normalize(name): code
    for name, code in aliases.items()
}

# Validate every explicitly supplied alias code.
for name, code in aliases.items():
    if pycountry.countries.get(alpha_3=code) is None:
        raise ValueError(
            f"Invalid ISO3 alias: {name} -> {code}"
        )


# Create a mapping for every distinct IMF country name.
country_names = sorted(df["COUNTRY"].dropna().astype(str).unique())

records = []

for name in country_names:
    key = normalize(name)

    if key in exact_lookup:
        code = exact_lookup[key]
        method = "exact_pycountry_name"

    elif key in alias_lookup:
        code = alias_lookup[key]
        method = "explicit_alias"

    else:
        code = ""
        method = "unmatched_manual_review"

    records.append({
        "country_name_imf": name,
        "iso3": code,
        "mapping_method": method,
        "review_required": code == "",
    })

mapping = pd.DataFrame(records)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

mapping_path = reports / "imf_fas_country_iso3_mapping.csv"
unmatched_path = reports / "imf_fas_unmatched_country_names.csv"

mapping.to_csv(mapping_path, index=False)

unmatched = mapping[
    mapping["review_required"]
].copy()

unmatched.to_csv(unmatched_path, index=False)

print("\n========== IMF COUNTRY MAPPING SUMMARY ==========")
print("Distinct IMF country names:", len(mapping))
print(
    "Exact ISO database matches:",
    (mapping["mapping_method"] == "exact_pycountry_name").sum()
)
print(
    "Explicit alias matches:",
    (mapping["mapping_method"] == "explicit_alias").sum()
)
print("Unmatched names:", len(unmatched))
print("Unique ISO3 codes assigned:", mapping["iso3"].replace("", pd.NA).nunique())

print("\n========== UNMATCHED COUNTRY NAMES ==========")

if unmatched.empty:
    print("No unmatched country names.")
else:
    print(unmatched[["country_name_imf"]].to_string(index=False))

print("\n========== MAPPING PREVIEW ==========")
print(mapping.head(20).to_string(index=False))

print("\nSaved mapping:", mapping_path)
print("Saved unmatched list:", unmatched_path)

print("\nIMF COUNTRY MAPPING AUDIT COMPLETED")
