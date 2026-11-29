# Yale EPI 2026 – Phase 2 Data Sign-off

## Status
VALIDATED FOR PHASE 2 INTEGRATION

## Source
Yale Environmental Performance Index, 2026 edition.

Original workbook:
data/raw/environmental_indices/epi/EPI_2026_Scores_Trends_Ranks.xlsx

Workbook sheets:
- README: 64 rows × 9 columns
- data: 177 rows × 422 columns

Country coverage:
- 177 countries
- 177 unique ISO3 codes
- Zero duplicate country codes
- Zero missing country codes

## Processed dataset

data/processed/environmental_indices/epi_2026_country_scores.csv

Extracted:
- 177 countries
- 63 latest-score features
- 0 duplicate ISO3 codes
- All scores within 0–100

## Feature-selection decisions

Primary alternatives:
1. EPI.new – Overall Environmental Performance Index
2. HLT.new – Environmental Health
3. ECO.new – Ecosystem Vitality
4. PCC.new – Climate Change

Optional explanatory features:
- WMG.new – Waste Management
- WRS.new – Water Resources
- AGR.new – Agriculture
- AIR.new – Air Quality

Avoid combining the overall EPI score with all its hierarchical component scores without testing for overlap.

Exclude rankings, score changes and comparison/reference columns from the initial core feature set.

## Country-code compatibility

- EPI countries: 177
- Matched WDI codes: 176
- EPI-only country: Taiwan (TWN)

Taiwan is retained as a distinct EPI record and is not reassigned to China.

## Reconciliation results

- Source countries: 177
- Processed countries: 177
- Matched countries: 177
- Source-only records: 0
- Processed-only records: 0
- Country-name mismatches: 0
- Score columns checked: 63
- Missingness mismatches: 0
- Numerical value mismatches: 0
- Scores outside 0–100: 0

Reconciliation status: PASS.

## Important limitations

1. EPI is country-level environmental-performance data.
2. The 2026 edition is a snapshot, not a consistent annual panel for 2010–2024.
3. EPI does not measure individual financial inclusion.
4. EPI does not measure firm-level resource efficiency.
5. EPI does not directly measure individual climate vulnerability.
6. Missing specialized indicators remain missing.
7. Different EPI editions should not automatically be combined into a longitudinal series.
8. Preserve attribution and comply with the source's licence terms.

## Audit files

- reports/epi_2026_workbook_inventory.txt
- reports/epi_2026_indicator_dictionary.csv
- reports/epi_2026_column_inventory.csv
- reports/epi_2026_complete_taxonomy.csv
- reports/epi_2026_latest_score_profile.csv
- reports/epi_2026_score_quality.csv
- reports/epi_2026_wdi_country_code_audit.csv
- reports/epi_2026_unmatched_wdi_codes.csv
- reports/epi_2026_feature_selection.md
- reports/epi_2026_reconciliation_report.csv

## Final decision

EPI 2026 acquisition, inspection, extraction, feature selection,
country-code assessment and source-to-processed reconciliation
are complete for Phase 2.

No modelling or Phase 3 activities are included in this sign-off.
