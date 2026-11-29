import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/environmental_indices/epi/"
    "EPI_2026_Scores_Trends_Ranks.xlsx"
)

if not source.exists():
    raise FileNotFoundError(source)

data = pd.read_excel(source, sheet_name="data")

score_columns = [
    col for col in data.columns
    if str(col).endswith(".new")
]

if len(score_columns) != 63:
    raise ValueError(
        f"Expected 63 latest-score columns, found {len(score_columns)}"
    )

selected_columns = ["iso", "country"] + score_columns

epi = data[selected_columns].copy()

epi = epi.rename(columns={
    "iso": "iso3",
    "country": "country_name",
})

epi["iso3"] = epi["iso3"].astype(str).str.strip().str.upper()

if epi["iso3"].duplicated().any():
    raise ValueError("Duplicate EPI country codes found.")

if epi["iso3"].isna().any():
    raise ValueError("Missing EPI country codes.")

# Convert every score to numeric without replacing missing values.
for col in score_columns:
    epi[col] = pd.to_numeric(epi[col], errors="coerce")

# EPI scores should be on a 0-100 scale.
invalid_ranges = {}

for col in score_columns:
    invalid = epi[col].notna() & ~epi[col].between(0, 100)
    invalid_ranges[col] = int(invalid.sum())

if sum(invalid_ranges.values()) > 0:
    raise ValueError(
        f"Scores outside the expected 0-100 range: {invalid_ranges}"
    )

# Build a feature-level quality report.
quality_rows = []

for col in score_columns:
    values = epi[col].dropna()

    quality_rows.append({
        "feature": col,
        "valid_countries": len(values),
        "missing_countries": int(epi[col].isna().sum()),
        "missing_percent": round(epi[col].isna().mean() * 100, 2),
        "minimum": values.min() if len(values) else None,
        "median": values.median() if len(values) else None,
        "maximum": values.max() if len(values) else None,
    })

quality = pd.DataFrame(quality_rows)

# Preserve all EPI countries, including Taiwan.
output_dir = Path("data/processed/environmental_indices")
output_dir.mkdir(parents=True, exist_ok=True)

output_path = output_dir / "epi_2026_country_scores.csv"

epi.to_csv(output_path, index=False)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

quality_path = reports / "epi_2026_score_quality.csv"
quality.to_csv(quality_path, index=False)

print("\n========== EPI PROCESSED SCORE DATA ==========")
print("Countries:", len(epi))
print("Unique ISO3 codes:", epi["iso3"].nunique())
print("Latest-score features:", len(score_columns))
print("Duplicate ISO codes:", epi["iso3"].duplicated().sum())
print("Taiwan retained:", bool((epi["iso3"] == "TWN").any()))

print("\n========== SCORE MISSINGNESS ==========")
print(
    quality[
        ["feature", "valid_countries", "missing_countries", "missing_percent"]
    ].to_string(index=False)
)

print("\n========== SAMPLE RECORDS ==========")
print(epi.head(5).to_string(index=False))

print("\nSaved processed EPI data:", output_path)
print("Saved quality report:", quality_path)

print("\nEPI SCORE EXTRACTION COMPLETED")
