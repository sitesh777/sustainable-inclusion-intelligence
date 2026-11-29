import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(path, low_memory=False)

year_cols = [str(y) for y in range(2004, 2026)]

print("\n========== IMF FAS PROFILE ==========")

print("\nCOUNTRY COVERAGE")
print("Unique countries:", df["COUNTRY"].nunique())
print("Country names:")
print(sorted(df["COUNTRY"].dropna().unique()))

print("\nINDICATOR COVERAGE")
print("Unique indicator descriptions:", df["INDICATOR"].nunique())
print("Unique series codes:", df["SERIES_CODE"].nunique())

print("\nMOST COMMON INDICATORS")
print(df["INDICATOR"].value_counts().head(30).to_string())

print("\nSECTOR CATEGORIES")
print(df["SECTOR"].value_counts().to_string())

print("\nSEX CATEGORIES")
print(df["SEX"].value_counts().to_string())

print("\nUNIT CATEGORIES")
print(df["UNIT"].value_counts().head(30).to_string())

print("\nOBSERVATION COUNTS BY YEAR")
for year in year_cols:
    print(year, ":", int(df[year].notna().sum()))

print("\nDUPLICATE SERIES CHECK")
dimensions = [
    "COUNTRY",
    "SERIES_CODE",
    "SECTOR",
    "COUNTERPARTY_SECTOR",
    "SEX",
    "TYPE_OF_TRANSFORMATION",
    "FREQUENCY",
]

print(
    "Duplicate dimension combinations:",
    int(df.duplicated(subset=dimensions).sum())
)

print("\nIMF FAS PROFILE COMPLETED")
