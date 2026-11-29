import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

print("\n========== IMF FAS DATASET INSPECTION ==========")

df = pd.read_csv(path, low_memory=False)

print("\nDATASET DIMENSIONS")
print("Rows:", df.shape[0])
print("Columns:", df.shape[1])

print("\nCOLUMN NAMES")
for col in df.columns:
    print("-", col)

print("\nDATA TYPES")
print(df.dtypes.to_string())

print("\nFIRST 10 ROWS")
print(df.head(10).to_string())

print("\nMISSING VALUE REPORT")
missing = pd.DataFrame({
    "missing_count": df.isna().sum(),
    "missing_percentage": (df.isna().mean() * 100).round(2)
})
print(missing.to_string())

print("\nIMF FAS INSPECTION COMPLETED")
