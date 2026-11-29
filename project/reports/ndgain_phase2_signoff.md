# ND-GAIN 2026 – Phase 2 Sign-off

## Status
VALIDATED FOR PHASE 2 INTEGRATION

## Source
ND-GAIN Country Index 2026 release.
Original ZIP retained in data/raw/environmental_indices/nd_gain/.

Only three precomputed country-level CSV files were extracted:
- gain.csv
- vulnerability.csv
- readiness.csv

No individual indicator input files were extracted.

## Processed datasets
Historical panel:
data/processed/environmental_indices/ndgain_country_year_1995_2024.csv

Integration-period panel:
data/processed/environmental_indices/ndgain_country_year_2010_2024.csv

## Coverage
- Countries: 192
- Historical years: 1995–2024
- Historical rows: 5,760
- Integration years: 2010–2024
- Integration rows: 2,880
- Duplicate country-years: zero
- WDI country-code matches: 192 of 192

## Selected features
- nd_gain: overall ND-GAIN score, 0–100
- vulnerability: climate vulnerability component, 0–1
- readiness: adaptation readiness component, 0–1

Higher vulnerability indicates greater vulnerability.
Higher readiness indicates stronger adaptive capacity.

The overall score reconciles with:
ND-GAIN = 50 * (1 + readiness - vulnerability)

## Missingness
Liechtenstein (LIE) and San Marino (SMR) lack overall
and vulnerability scores throughout 1995–2024.
Their readiness values are available.

Missing observations remain missing. No imputation was applied.

## Quality and reconciliation
- All values fall within expected ranges.
- No duplicate country-year records.
- Overall score formula check: passed.
- Source-to-processed country-year reconciliation: passed.
- Missingness-pattern mismatches: zero.
- Numerical value mismatches: zero.

## Integration decision
Use the 2010–2024 panel for country-level context.
Keep vulnerability and readiness separate.
Do not interpret ND-GAIN as an individual climate-risk prediction
or as a measure of financial inclusion.

## Reports
- reports/ndgain_core_quality.csv
- reports/ndgain_yearly_coverage_corrected.csv
- reports/ndgain_feature_quality.csv
- reports/ndgain_missing_country_audit.csv
- reports/ndgain_reconciliation_report.csv
