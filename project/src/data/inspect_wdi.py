import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/wdi/wdi_country_year_2010_2024.csv"
)

print("\n========== WDI DATASET INSPECTION ==========")

if not path.exists():
    raise FileNotFoundError(f"WDI file not found: {path}")

df = pd.read_csv(path)

print("\nDATASET DIMENSIONS")
print("Rows:", df.shape[0])
print("Columns:", df.shape[1])

print("\nALL COLUMN NAMES")
for i, col in enumerate(df.columns, start=1):
    print(f"{i}. {col}")

print("\nDATA TYPES")
print(df.dtypes.to_string())

print("\nFIRST 10 ROWS")
print(df.head(10).to_string(index=False))

print("\nMISSING VALUE REPORT")
missing = pd.DataFrame({
    "missing_count": df.isna().sum(),
    "missing_percentage": (df.isna().mean() * 100).round(2)
})

print(missing.to_string())

print("\nPOSSIBLE COUNTRY AND YEAR COLUMNS")

for col in df.columns:
    if col.lower() in [
        "country", "economy", "economycode",
        "countrycode", "iso3", "iso3c",
        "year", "time", "date"
    ]:
        print(
            col,
            "| Unique values:",
            df[col].nunique(dropna=True)
        )

print("\nWDI INSPECTION COMPLETED")
