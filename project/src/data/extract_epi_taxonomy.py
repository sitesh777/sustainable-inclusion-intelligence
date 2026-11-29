import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/environmental_indices/epi/"
    "EPI_2026_Scores_Trends_Ranks.xlsx"
)

readme = pd.read_excel(source, sheet_name="README", header=None)
data = pd.read_excel(source, sheet_name="data")

# Extract the complete taxonomy from the first three README columns.
taxonomy = readme.iloc[1:, 0:3].copy()
taxonomy.columns = ["Type", "TLA", "Component"]

taxonomy = taxonomy.dropna(subset=["TLA", "Component"])
taxonomy["TLA"] = taxonomy["TLA"].astype(str).str.strip()
taxonomy["Component"] = taxonomy["Component"].astype(str).str.strip()

# Remove repeated header rows if present.
taxonomy = taxonomy[
    (taxonomy["TLA"] != "TLA")
    & (taxonomy["Component"] != "Component")
]

print("\n========== COMPLETE EPI TAXONOMY ==========")
print("Taxonomy rows:", len(taxonomy))

print(
    taxonomy.to_string(index=False)
)

# Profile all latest-score columns.
new_columns = [
    col for col in data.columns
    if str(col).endswith(".new")
]

score_records = []

for col in new_columns:
    values = pd.to_numeric(data[col], errors="coerce")

    score_records.append({
        "column": col,
        "TLA": str(col).replace(".new", ""),
        "valid_countries": int(values.notna().sum()),
        "missing_countries": int(values.isna().sum()),
        "minimum": values.min(),
        "median": values.median(),
        "maximum": values.max(),
    })

score_profile = pd.DataFrame(score_records)

# Attach taxonomy descriptions to the score columns.
score_profile = score_profile.merge(
    taxonomy[["TLA", "Type", "Component"]],
    on="TLA",
    how="left",
)

print("\n========== LATEST SCORE COLUMN PROFILE ==========")
print(
    score_profile[
        [
            "TLA",
            "Type",
            "Component",
            "valid_countries",
            "missing_countries",
            "minimum",
            "median",
            "maximum",
        ]
    ].to_string(index=False)
)

print("\n========== UNMATCHED SCORE CODES ==========")
unmatched = score_profile[score_profile["Component"].isna()]

if unmatched.empty:
    print("All latest-score columns matched to taxonomy.")
else:
    print(unmatched[["TLA", "column"]].to_string(index=False))

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

taxonomy_path = reports / "epi_2026_complete_taxonomy.csv"
score_path = reports / "epi_2026_latest_score_profile.csv"

taxonomy.to_csv(taxonomy_path, index=False)
score_profile.to_csv(score_path, index=False)

print("\nSaved taxonomy:", taxonomy_path)
print("Saved score profile:", score_path)
print("\nEPI TAXONOMY EXTRACTION COMPLETED")
