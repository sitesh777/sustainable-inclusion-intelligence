import pandas as pd
from pathlib import Path

path = Path("data/raw/wdi/wdi_country_year_2010_2024.csv")
df = pd.read_csv(path)

print("\n========== WDI INTEGRITY CHECK ==========")

# 1. Check the years
years = sorted(df["year"].unique())

print("\nYEAR COVERAGE")
print("Years found:", years)
print("Expected years:", list(range(2010, 2025)))
print("Year coverage correct:", years == list(range(2010, 2025)))

# 2. Check duplicate country-year combinations
duplicates = df.duplicated(
    subset=["iso3", "year"],
    keep=False
)

print("\nDUPLICATE CHECK")
print("Duplicate country-year rows:", int(duplicates.sum()))

# 3. Check number of records for each ISO3 code
records_per_code = df.groupby("iso3")["year"].nunique()

print("\nRECORDS PER ISO3 CODE")
print("Minimum years:", int(records_per_code.min()))
print("Maximum years:", int(records_per_code.max()))
print("Codes with fewer than 15 years:", int((records_per_code < 15).sum()))

# 4. Check whether rural and urban population percentages sum to 100
population_sum = df["sp.rur.totl.zs"] + df["sp.urb.totl.in.zs"]

outside_tolerance = (population_sum - 100).abs() > 0.2

print("\nRURAL + URBAN POPULATION CHECK")
print("Rows where total differs from 100 by more than 0.2:",
      int(outside_tolerance.sum()))

# 5. Final summary
print("\nFINAL CHECKS")
print("No duplicate country-year rows:", not duplicates.any())
print("All ISO3 codes have 15 years:", bool((records_per_code == 15).all()))
print("Rural and urban values approximately sum to 100:",
      not outside_tolerance.any())

print("\nWDI INTEGRITY CHECK COMPLETED")