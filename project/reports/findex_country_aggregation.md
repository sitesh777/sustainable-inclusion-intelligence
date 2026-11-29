# Findex country aggregates - Financial Access sub-index inputs

Generated 2026-11-29 18:56 UTC from `data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv` (SHA-256 `59f22173a99edf1206504e50cb9329147eae5e944bd6b75c16df5c1b2034472a`).

## Method

- Each economy's share is the survey-weighted mean of the 0/1 response: `sum(w * y) / sum(w)` over respondents with a non-missing answer and a positive weight.
- Weights are the Global Findex design weights; no class balancing, model prediction or imputation is applied.
- A share is `null` when an economy has no usable response; it is never filled or zero-coded.
- The number of usable responses per measure is published alongside the share so coverage is visible for every country.
- `findex_year` is retained for each economy and is exposed with its country-level share; the 2025 release used here records 2024 fieldwork.
- Account ownership is a configured Financial Access headline component. Digital-payment use is published descriptively and tested as a separate sensitivity scenario because its module does not cover every economy; it is not silently required or imputed.
- The Financial Access score combines the observed branches, ATM and account-ownership percentile components using `config/country_index.json`; it does not use model predictions.
- Age rule (A2) applied before aggregation: ages 15-100, excluding missing age (0), below 15 (0) and above 100 (0). Rows retained: 144,090.

## Coverage

- Economies with any usable response: 140.
- Economies with an account-ownership share: 140.
- Economies with a digital-payment share: 98.
- Survey year(s) represented: 2024.

## Limits

A country share is a descriptive survey estimate for the fieldwork year, not a model output and not a prediction for any individual. Sampling error is not propagated into the index.
