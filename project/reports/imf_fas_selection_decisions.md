# IMF Financial Access Survey (FAS) – SII Data Selection Decisions

## Source
IMF Financial Access Survey (FAS), downloaded CSV.
Observation period inspected: 2004–2025.
Analysis coverage assessed: 2010–2024.
Frequency: Annual.

The source has country-level observations, not individual respondent records.

## Selected feature groups

### A. Household financial usage
Institutional sector: Deposit-taking corporations, except the central bank.
Counterparty sector: Households.
Sex: Total.
Frequency: Annual.
Unit: Number.

| Feature | Transformation |
|---|---|
| Borrowers | Per 1,000 adults |
| Deposit accounts | Per 1,000 adults |
| Depositors | Per 1,000 adults |
| Loan accounts | Per 1,000 adults |

Complete country-year coverage:
- 2010: 14 countries
- 2020: 42 countries
- 2021: 45 countries
- 2022: 46 countries
- 2023: 44 countries
- 2024: 45 countries

### B. Financial infrastructure

| Feature | Transformation |
|---|---|
| Branches excluding headquarters | Per 100,000 adults |
| ATMs | Per 100,000 adults |

Branch definition:
Deposit-taking corporations, except the central bank.

ATM definition:
Not applicable sector classification in the source.

Complete country-year coverage:
- 2010: 166 countries
- 2020: 169 countries
- 2021: 167 countries
- 2022: 167 countries
- 2023: 163 countries
- 2024: 159 countries

### C. Digital financial access

| Feature | Transformation |
|---|---|
| Active mobile money accounts | Per 1,000 adults |
| Mobile money transactions during reference year | Per 1,000 adults |

Complete country-year coverage:
- 2010: 6 countries
- 2020: 54 countries
- 2021: 53 countries
- 2022: 51 countries
- 2023: 48 countries
- 2024: 50 countries

## Complete coverage across feature groups

| Year | Household usage | Infrastructure | Digital access | All eight |
|---|---:|---:|---:|---:|
| 2010 | 14 | 166 | 6 | 1 |
| 2015 | 35 | 179 | 38 | 11 |
| 2020 | 42 | 169 | 54 | 20 |
| 2021 | 45 | 167 | 53 | 18 |
| 2022 | 46 | 167 | 51 | 19 |
| 2023 | 44 | 163 | 48 | 18 |
| 2024 | 45 | 159 | 50 | 21 |

## SII design decisions

1. Keep household usage, infrastructure and digital access as separate feature groups.
2. Do not require all eight indicators to be available in one country-year.
3. Use infrastructure as the broad-coverage FAS feature group.
4. Use household measures as a more focused financial-inclusion feature group.
5. Treat digital access as supplementary because its coverage is lower.
6. Preserve missing observations as missing. Never replace missing values with zero.
7. Do not forward-fill or interpolate observations without a separately justified methodology.
8. Preserve the original observation year when preparing country-level snapshots.
9. Keep raw values and source series definitions available for traceability.
10. Do not treat country-level FAS measures as individual-level predictions.

## Gender gap module

Four household financial-access indicators have matched female and male observations:
- Borrowers
- Deposit accounts
- Depositors
- Loan accounts

Gender comparisons must use matched country, year, indicator and institutional/customer definitions.

Gender gaps are supporting descriptive features, not individual-level predictions.

## Coverage and report files

- `reports/imf_fas_indicator_coverage_2010_2024.csv`
- `reports/imf_fas_selected_series_summary.csv`
- `reports/imf_fas_normalized_indicator_coverage.csv`
- `reports/imf_fas_gender_coverage.csv`
- `reports/imf_fas_gender_paired_coverage.csv`
- `reports/imf_fas_gender_paired_country_year.csv`
- `reports/imf_fas_gender_gaps_bank_households.csv`
- `reports/imf_fas_gender_gap_summary.csv`
- `reports/imf_fas_core_exact_coverage.csv`
- `reports/imf_fas_sii_candidate_feature_coverage.csv`
- `reports/imf_fas_sii_candidate_panel_2010_2024.csv`
- `reports/imf_fas_yearly_feature_coverage.csv`
- `reports/imf_fas_yearly_group_coverage.csv`

## Pending before final integration

- Harmonize IMF country names to ISO3 codes.
- Check country mapping exceptions manually.
- Assess overlap with WDI and Global Findex.
- Recalculate feature coverage after the country-code merge.
- Preserve source and observation-year metadata.
