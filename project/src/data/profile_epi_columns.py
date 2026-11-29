import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/environmental_indices/epi/"
    "EPI_2026_Scores_Trends_Ranks.xlsx"
)

readme = pd.read_excel(source, sheet_name="README", header=None)
data = pd.read_excel(source, sheet_name="data")


def console_safe(text: str) -> str:
    return text.encode("ascii", errors="backslashreplace").decode("ascii")


# Extract the documentation dictionary.
dictionary = readme.iloc[1:, [0, 1, 2, 4, 5, 7]].copy()
dictionary.columns = [
    "Type",
    "TLA",
    "Component",
    "Column_template",
    "Meaning",
    "Notes",
]

dictionary = dictionary.dropna(subset=["Column_template"])

# Classify actual data columns by their suffix.
suffix_counts = {}
suffix_columns = {}

for col in data.columns:
    name = str(col)

    if "." in name:
        suffix = name.rsplit(".", 1)[1]
    else:
        suffix = "no_suffix"

    suffix_counts[suffix] = suffix_counts.get(suffix, 0) + 1
    suffix_columns.setdefault(suffix, []).append(name)

print("\n========== EPI WORKBOOK PROFILE ==========")
print("Data rows:", len(data))
print("Data columns:", len(data.columns))
print("Unique ISO codes:", data["iso"].nunique())
print("Duplicate ISO codes:", data["iso"].duplicated().sum())
print("Missing ISO codes:", data["iso"].isna().sum())
print("Unique country names:", data["country"].nunique())

print("\n========== COLUMN SUFFIX SUMMARY ==========")

for suffix, count in sorted(suffix_counts.items()):
    print(f"{suffix}: {count} columns")

print("\n========== DOCUMENTATION DICTIONARY ==========")
print(console_safe(dictionary.to_string(index=False)))

print("\n========== COLUMNS ENDING IN .new ==========")
print("\n".join(suffix_columns.get("new", [])))

print("\n========== COLUMNS ENDING IN .chg ==========")
print("\n".join(suffix_columns.get("chg", [])))

print("\n========== DATA QUALITY PREVIEW ==========")
preview = data[["iso", "country", "EPI.new"]].head(10).to_string(index=False)
print(console_safe(preview))

# Save the dictionary and column inventory.
reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

dictionary.to_csv(
    reports / "epi_2026_indicator_dictionary.csv",
    index=False,
)

inventory = pd.DataFrame([
    {"column": col, "suffix": (
        str(col).rsplit(".", 1)[1] if "." in str(col) else "no_suffix"
    )}
    for col in data.columns
])

inventory.to_csv(
    reports / "epi_2026_column_inventory.csv",
    index=False,
)

print("\nSaved: reports/epi_2026_indicator_dictionary.csv")
print("Saved: reports/epi_2026_column_inventory.csv")
print("\nEPI COLUMN PROFILE COMPLETED")
