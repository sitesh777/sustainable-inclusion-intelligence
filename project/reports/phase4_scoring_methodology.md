# Phase 4 – Sustainable Inclusion Score Methodology

## Individual score

SIS = 100 × [0.70 × (1 − P_A) + 0.30 × (G_c / 100)]

Where:
- P_A: estimated probability of account ownership.
- G_c: country environmental context score.

## Business score

SIS = 100 × [0.35 × (1 − P_C) + 0.45 × (R / 100) + 0.20 × (G_c / 100)]

Where:
- P_C: probability of business credit access, only when supported by a validated business-level model or explicitly supplied assessment.
- R: measured business resource-efficiency score from 0 to 100.
- G_c: country environmental context score.

## Green context proxy

For the MVP, G_c uses the EPI 2026 overall score (`EPI.new`) on its 0–100 scale.

This is a provisional environmental-performance proxy, not a direct measure of climate readiness.

ND-GAIN vulnerability and readiness remain separate contextual measures.

## Score meaning

A higher score represents greater sustainable inclusion opportunity/priority:
- Lower predicted access increases the access-gap component.
- Higher resource efficiency increases the business sustainability component.
- Higher environmental context increases the green-context component.

The score is not a credit score, loan approval, risk rating or automatic lending recommendation.

## Business data limitation

Enterprise Surveys data currently available is country-level aggregate data, not firm-level microdata.

Therefore, the MVP does not claim to predict firm-level credit access or calculate a verified firm-level resource-efficiency score.

Business scoring requires independently measured inputs. Missing inputs must not be fabricated or replaced with aggregate country averages and represented as firm observations.

## Model probability limitation

The baseline logistic-regression outputs are preliminary probabilities. Calibration and external validation remain pending.

Scores generated from these outputs must be labelled exploratory until calibration and validation are completed.
