@'
# IMF FAS Extreme Value Audit and Decisions

## Audit scope

Period: 2010–2024
Source: IMF Financial Access Survey CSV
Selected features: Eight SII candidate indicators

## Findings

All selected original series use:
- Unit: Number
- Scale: Units
- Annual frequency
- Adult-normalized transformation

No negative values were identified.

## Selected high observations

| Feature | Country | Year | Value per 1,000 adults |
|---|---|---:|---:|
| Active mobile money accounts | Guinea-Bissau | 2024 | 2432.083 |
| Depositors | Ukraine | 2012 | 3304.967 |
| Deposit accounts | Kazakhstan | 2024 | 11633.665 |
| Mobile money transactions | Zimbabwe | 2023 | 979574.565 |

## Interpretation

1. Account counts are not equivalent to unique people.
2. Individuals may hold accounts with multiple providers.
3. Depositor counts aggregated across institutions should not automatically be interpreted as unique national individuals.
4. Mobile money transactions measure annual transaction activity, not unique users.
5. A value above 1000 per 1000 adults is not automatically an error.
6. Transaction counts can be substantially higher than account counts because accounts can conduct repeated transactions.

## Conversion examples

Mobile money transactions:
979574.565 per 1000 adults = approximately 979.575 transactions per adult per year.

Active mobile money accounts:
2432.083 per 1000 adults = approximately 2.432 accounts per adult.

These conversions are explanatory only. Preserve the original IMF values in the processed dataset.

## Data treatment decisions

- Do not automatically remove high observations.
- Do not cap indicators at 1000.
- Do not replace high values with percentages.
- Do not automatically winsorize the original features.
- Keep original series codes and units for traceability.
- Investigate future statistical outliers using country-specific metadata where necessary.
- Keep mobile money features supplementary due to their limited coverage.
- Preserve missing values.

## Output audit files

- reports/imf_fas_value_distribution_audit.csv
- reports/imf_fas_value_extreme_audit.csv
- reports/imf_fas_panel_feature_qa.csv
- reports/imf_fas_panel_yearly_qa.csv

## Final decision

All eight selected features remain eligible as candidate country-level features.

Their interpretation must distinguish financial-service counts, account density, infrastructure density and transaction intensity.

No observations have been deleted or modified as a result of this audit.
'@ | Set-Content -Path ".\reports\imf_fas_extreme_value_decisions.md" -Encoding utf8