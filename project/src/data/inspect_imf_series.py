import pandas as pd
from pathlib import Path

path = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(path, low_memory=False)

selected = [
    "Deposit accounts",
    "Depositors",
    "Borrowers",
    "Loan accounts",
    "Outstanding deposits",
    "Outstanding loans",
    "Automated teller machines (ATMs)",
    "Branches excluding headquarters",
    "Mobile and internet banking transactions (during the reference year)",
    "Active mobile money accounts",
    "Mobile money transactions (during the reference year)",
]

result = df[df["INDICATOR"].isin(selected)].copy()

columns = [
    "INDICATOR",
    "SERIES_CODE",
    "SECTOR",
    "COUNTERPARTY_SECTOR",
    "SEX",
    "TYPE_OF_TRANSFORMATION",
    "FREQUENCY",
    "SCALE",
    "UNIT",
]

print("\n========== IMF SERIES DEFINITIONS ==========")
print(
    result[columns]
    .drop_duplicates()
    .sort_values(["INDICATOR", "SERIES_CODE"])
    .to_string(index=False)
)

print("\nTOTAL SELECTED SERIES:", result["SERIES_CODE"].nunique())
print("\nIMF SERIES INSPECTION COMPLETED")
