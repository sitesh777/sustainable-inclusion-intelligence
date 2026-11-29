# IMF Financial Access Survey (FAS) – Phase 2 Sign-off

## Status
VALIDATED FOR PHASE 2 INTEGRATION

## Source
File: IMF FAS 9.0.0 CSV
Raw location: data/raw/imf_fas/
Original file size: 11,457,500 bytes
Original observations: 32,482 rows
Original columns: 34
Distinct country names: 195
Source year range: 2004–2025

Analysis period selected: 2010–2024.

## Selected feature groups

### Household financial usage
- Borrowers per 1,000 adults
- Deposit accounts per 1,000 adults
- Depositors per 1,000 adults
- Loan accounts per 1,000 adults

Definitions retained:
Deposit-taking corporations, except the central bank; households; total sex.

### Financial infrastructure
- Branches excluding headquarters per 100,000 adults
- ATMs per 100,000 adults

### Digital financial access
- Active mobile money accounts per 1,000 adults
- Mobile money transactions per 1,000 adults

Digital access remains supplementary because of lower country coverage.

## Processed panel

File:
data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv

Rows: 2,703
Countries: 190
Years: 2010–2024
Selected features: 8
Duplicate country-years: 0
Completely empty feature rows: 0
Negative feature values: 0

## Country-code mapping

Final mapping:
reports/imf_fas_country_mapping_audited.csv

Total IMF country names: 195
Unique assigned country codes: 195
Official ISO3 codes: 194
World Bank statistical code: XKX for Kosovo
Codes present in selected WDI extract: 193
Valid codes absent from selected WDI extract: AIA and MSR

Anguilla and Montserrat are retained as distinct territories and are not reassigned to the United Kingdom.

## Validation results

### Structural validation
- 2,703 country-year rows
- 190 countries
- No duplicate country-year observations
- No negative feature values
- No completely empty feature rows

### Reconciliation
Source and processed panels:
- Matched country-years: 2,703
- Source-only records: 0
- Processed-only records: 0
- Value mismatches across eight features: 0
- Missingness-pattern mismatches: 0
- Missing country codes: 0

Reconciliation result: PASS.

## Missingness policy

- Missing observations remain missing.
- No automatic zero imputation.
- No arbitrary capping of extreme values.
- No automatic winsorization.
- No automatic forward filling or interpolation.
- Digital features remain optional.

## Gender analysis

Four household banking measures have been examined:
- Borrowers
- Deposit accounts
- Depositors
- Loan accounts

Gender gaps were calculated using matched female and male observations.

These are country-level descriptive measures, not individual-level predictions.

## Important limitations

1. IMF FAS is aggregate country-level data.
2. It cannot replace individual-level Global Findex observations.
3. Household usage measures have incomplete coverage.
4. Digital indicators have substantial missingness.
5. Account counts are not equivalent to unique individuals.
6. Transaction counts represent repeated annual activity.
7. High values were retained after the distribution audit.
8. Country-level indicators must not be interpreted as individual financial behaviour.

## Main output and audit files

- reports/imf_fas_indicator_coverage_2010_2024.csv
- reports/imf_fas_selected_series_summary.csv
- reports/imf_fas_normalized_indicator_coverage.csv
- reports/imf_fas_gender_gap_methodology.md
- reports/imf_fas_gender_gap_summary.csv
- reports/imf_fas_core_exact_coverage.csv
- reports/imf_fas_sii_candidate_feature_coverage.csv
- reports/imf_fas_yearly_feature_coverage.csv
- reports/imf_fas_yearly_group_coverage.csv
- reports/imf_fas_country_mapping_audited.csv
- reports/imf_fas_panel_feature_qa.csv
- reports/imf_fas_panel_yearly_qa.csv
- reports/imf_fas_value_distribution_audit.csv
- reports/imf_fas_value_extreme_audit.csv
- reports/imf_fas_extreme_value_decisions.md
- reports/imf_fas_reconciliation_report.csv

## Final decision

The IMF FAS acquisition, inspection, indicator selection,
country mapping, processing, quality assessment and reconciliation
tasks are complete for Phase 2.

The validated country-year panel is ready for later integration
with WDI and other country-level datasets.

No model training or Phase 3 work is authorized by this sign-off.
