# IMF Financial Access Survey: Gender Gap Methodology

## Data source
- Source: IMF Financial Access Survey (FAS)
- Observation period: 2010–2024
- Financial institution: Deposit-taking corporations, except the central bank
- Customer sector: Households
- Frequency: Annual
- Selected transformation: Per 1,000 adults
- Sex categories: Female and Male

## Gender-specific rates

The IMF's sex-disaggregated measures use sex-specific adult population denominators:
- Female: per 1,000 female adults
- Male: per 1,000 male adults

## Matched coverage

| Indicator | Matched countries | Matched country-years |
|---|---:|---:|
| Borrowers | 64 | 551 |
| Deposit accounts | 59 | 490 |
| Depositors | 52 | 419 |
| Loan accounts | 62 | 535 |

Total matched observations: 1,995 country-years across 77 countries.

## Calculated features

- Female rate per 1,000 female adults
- Male rate per 1,000 male adults
- Gender gap = female rate minus male rate
- Female-to-male ratio, where the male rate is nonzero

A negative gender gap indicates a lower female rate than male rate.

## Descriptive results

The following are unweighted means across available matched country-year observations.

| Indicator | Mean female rate | Mean male rate | Mean gender gap |
|---|---:|---:|---:|
| Borrowers | 175.422 | 223.471 | -48.048 |
| Deposit accounts | 1113.244 | 1276.760 | -163.517 |
| Depositors | 668.518 | 795.598 | -127.080 |
| Loan accounts | 341.135 | 429.998 | -88.863 |

## Interpretation and limitations

1. These are country-level, sex-specific financial-service usage rates, not individual-level probabilities.
2. Averages are unweighted across available country-year observations. They are not global population-weighted estimates.
3. Coverage is unbalanced across countries and years.
4. Account counts can exceed the number of adults because an individual may hold multiple accounts.
5. Borrower counts may be approximated by loan-account counts in some country submissions.
6. Missing observations must remain missing; they must not be interpreted as zero.
7. These measures describe financial-service usage and access. They are not measures of creditworthiness or loan eligibility.

## Output files

- `reports/imf_fas_gender_gaps_bank_households.csv`
- `reports/imf_fas_gender_gap_summary.csv`
- `reports/imf_fas_gender_paired_coverage.csv`
- `reports/imf_fas_gender_paired_country_year.csv`

## SII decision

Retain the four gender-disaggregated indicators as candidate supporting features for the country-level inclusion analysis. Preserve female and male rates separately as well as the derived gap. Reassess coverage after harmonizing country identifiers and merging with the other country-year datasets.
