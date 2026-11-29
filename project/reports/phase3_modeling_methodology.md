# Phase 3 – Individual Financial Inclusion Baselines

## Targets
- has_account
- formal_savings
- formal_borrowing
- uses_digital_payment

## Model
Survey-weighted logistic regression.

## Predictors
Age, sex category, education, income quintile, employment status,
and urban/rural location.

Direct target variables and related financial-service variables are
excluded from the initial predictor set to reduce target leakage.

## Evaluation
A country-held-out 80/20 split is used. All respondents from a country
belong to either training or test data, never both.

Evaluation metrics use the Global Findex survey weights.

## Target coding
For formal savings and borrowing, only explicit Yes and No responses
are used. Don't know, refused and system-missing observations are excluded
from that target's training set, not treated as No.

## Interpretation
Models describe observed financial-service usage patterns.
They do not estimate creditworthiness, causal effects, future loan
eligibility or the effect of granting credit.

## Limitations
A single country-held-out split is an initial baseline, not final
external validation. Model calibration, subgroup fairness, temporal
validation and additional model comparisons remain part of model review.

Enterprise Surveys currently supplies aggregate country-survey data,
not firm-level microdata. No firm-level classifier is claimed.
