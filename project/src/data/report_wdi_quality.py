import pandas as pd
from pathlib import Path

source = Path("data/raw/wdi/wdi_country_year_2010_2024.csv")
output = Path("reports/wdi_data_quality.csv")

df = pd.read_csv(source)

report = pd.DataFrame({
    "indicator": df.columns,
    "missing_count": df.isna().sum().values,
    "missing_percentage": (
        df.isna().mean().values * 100
    ).round(2)
})

output.parent.mkdir(parents=True, exist_ok=True)
report.to_csv(output, index=False)

print("WDI quality report saved to:", output)
print("\nIndicator missingness:")
print(report.to_string(index=False))