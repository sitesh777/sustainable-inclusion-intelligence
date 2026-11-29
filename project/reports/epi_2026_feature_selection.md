# EPI 2026 – SII Feature Selection Decisions

## Source
Yale Environmental Performance Index 2026.
Release year: 2026.
Countries: 177.
Country identifier: ISO 3166-1 alpha-3.
Selected source columns: 63 latest-score fields ending in .new.

## Primary feature alternatives

### Variant A: Overall environmental benchmark
- EPI.new: Environmental Performance Index

Use this as a broad environmental-performance benchmark.

### Variant B: Environmental dimensions
- HLT.new: Environmental Health
- ECO.new: Ecosystem Vitality
- PCC.new: Climate Change

Use these for dimensional environmental context and country-level analysis.

Do not include EPI.new alongside all three dimensions in the same
feature matrix without explicitly testing for hierarchical overlap.

## Optional issue-category features

- WMG.new: Waste Management
- WRS.new: Water Resources
- AGR.new: Agriculture
- AIR.new: Air Quality

These are explanatory features and are not mandatory for the core model.

## Excluded from the initial core feature set

- Country rankings ending in .rank
- Score changes ending in .chg
- Regional and world reference statistics ending in .mean
- Neighbor and comparison columns
- Specialized indicators with limited coverage unless separately justified

## Missingness

The full score dataset contains 63 fields.

Overall EPI and the main environmental dimensions have complete coverage.
Specialized biodiversity and marine indicators have higher missingness.

Missing values must remain missing. No automatic zero imputation.

## Country-code coverage

- EPI countries: 177
- Matched WDI codes: 176
- Unmatched EPI country: Taiwan (TWN)

Taiwan must remain a distinct EPI observation. Do not remap it to China.

## Time interpretation

The 2026 release is a country snapshot.
It is not an annual 2026 observation for every underlying indicator.

Do not create an annual EPI panel covering 2010–2024.
Preserve the release edition and source metadata.

## Intended use in SII

EPI provides country-level environmental-performance context.

It does not directly measure:
- Individual financial inclusion
- Firm-level resource efficiency
- Individual climate vulnerability
- Individual creditworthiness

Keep EPI distinct from WDI environmental variables and ND-GAIN
climate vulnerability/readiness measures.

## Processed file

data/processed/environmental_indices/epi_2026_country_scores.csv

## Supporting reports

- reports/epi_2026_workbook_inventory.txt
- reports/epi_2026_complete_taxonomy.csv
- reports/epi_2026_latest_score_profile.csv
- reports/epi_2026_score_quality.csv
- reports/epi_2026_wdi_country_code_audit.csv
- reports/epi_2026_unmatched_wdi_codes.csv
- reports/epi_2026_column_inventory.csv
