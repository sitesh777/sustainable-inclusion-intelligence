# Global Findex Data Quality Report

## 1. Dataset profiles

| Attribute | 2021 | 2025 |
|---|---:|---:|
| Respondents | 143887 | 144090 |
| Economies | 139 | 140 |
| Survey years | [2021, 2022] | [2024] |
| Mean survey weight | 1.0 | 1.0 |
| Minimum survey weight | 0.1317 | 0.0782 |
| Maximum survey weight | 6.2457 | 7.5491 |

## 2. Target variable availability

| Target | 2021 missing | 2025 missing |
|---|---:|---:|
| account | 0 | 0 |
| fin17a | 0 | 41,136 |
| fin22a | 0 | 41,136 |
| anydigpayment | 0 | 41,136 |

## 3. Missingness findings

- The 2021 file contains 139 economies and 143,887 records.
- The 2025 file contains 140 economies and 144,090 records.
- In the 2025 file, 41,136 records have all three savings, borrowing and digital-payment indicators missing.
- These records belong to 42 entire economies in the observed country coverage report.
- Account ownership is available for every record in both releases.
- Missing target values must never be converted into negative labels.

## 4. Survey weighting

- Both releases contain the survey weight variable `wgt`.
- Use survey weights for descriptive population estimates.
- Preserve weights in the analysis datasets.
- Document whether model fitting and evaluation are weighted.

## 5. Feature harmonization warnings

| Concept | 2021 | 2025 |
|---|---|---|
| Rural/urban | urbanicity_f2f | urbanicity |
| Mobile ownership | mobileowner | con1 |
| Internet | internetaccess | internet_use |
| Education | educ | educ |
| Age | age | age |
| Gender | female | female |
| Income quintile | inc_q | inc_q |

Matching variable names do not establish identical category definitions. Questionnaire and codebook verification is required.

## 6. Survey-year considerations

- The 2021 release contains interviews from 2021 and 2022.
- The 2025 release contains 2024 observations.
- The datasets are independent cross-sectional survey rounds.
- Do not treat them as a panel of the same individuals.

## 7. Unresolved issues

- The 2021 pooled CSV contains 139 economies.
- The 2025 pooled CSV contains 140 economies.
- The discrepancy between the 2025 CSV and the published 141-economy study coverage remains unresolved.
- Economy-level comparability must be checked before trend comparisons.

## 8. Target definitions

| ML target | Source variable | Definition |
|---|---|---|
| has_account | account | Account ownership |
| formal_savings | fin17a | Formal institutional savings |
| formal_borrowing | fin22a | Formal institutional borrowing |
| uses_digital_payment | anydigpayment | Made or received digital payment |

**Limitations:** Raw respondent counts are not weighted population estimates. Structural missingness and differences in survey coverage must be considered in all analyses.