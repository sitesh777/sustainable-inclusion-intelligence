# Sustainable Inclusion Intelligence – Phase 2 Completion Report

Status: COMPLETE WITH DOCUMENTED LIMITATIONS

## Data acquisition

| Source | Acquired / processed data |
|---|---|
| Global Findex 2025 | Individual-level survey data; 144,090 records |
| Global Findex 2021 | Historical survey data; 143,887 records |
| World Bank Enterprise Surveys | Country-level aggregate indicators; not firm microdata |
| World Development Indicators | 3,255 country-year records |
| IMF Financial Access Survey | 2,703 processed country-year records; 190 countries |
| Yale EPI 2026 | 177-country environmental snapshot; 63 scores |
| ND-GAIN 2026 | 2,880 country-year records; 192 countries; 2010–2024 |

## Quality review

| check                         | status   | details                               |
|:------------------------------|:---------|:--------------------------------------|
| Required project files        | PASS     | 12/12 present                         |
| Raw/processed inventory       | PASS     | 20 files inventoried                  |
| Data dictionary               | PASS     | 48 variables across 6 sources         |
| Source audit documentation    | PASS     | 15/15 present; missing: []            |
| WDI structural integrity      | PASS     | 3255 rows, 217 codes, 2010–2024       |
| IMF FAS processed panel       | PASS     | 2703 rows, 190 countries              |
| IMF FAS source reconciliation | PASS     | Zero value and missingness mismatches |
| EPI processed snapshot        | PASS     | 177 countries, 63 scores              |
| EPI source reconciliation     | PASS     | All 63 scores reconciled              |
| ND-GAIN processed panel       | PASS     | 2880 rows, 192 countries, 2010–2024   |
| ND-GAIN source reconciliation | PASS     | Zero source discrepancies             |

## Key limitations and safeguards

1. Enterprise Surveys data currently available is aggregate, not firm-level microdata. A firm-level credit-access classifier and definitive firm-level resource-efficiency score cannot be trained from it.
2. Global Findex contains structural country-level missingness for selected questions. Missing responses are not zero.
3. WDI indicators have different levels of coverage and units. Literacy was excluded from the initial core features because of high missingness.
4. IMF FAS indicators are country-level financial access and usage measures, not individual behaviours.
5. EPI 2026 is a country snapshot, not an annual panel.
6. ND-GAIN vulnerability and readiness remain separate dimensions. Liechtenstein and San Marino lack overall and vulnerability scores.
7. Country-level variables must not be used as if they describe individual respondents or businesses.
8. Preserve survey weights, source definitions, units, and observation years.
9. No missing values should be converted automatically to zero.

## Project boundaries

- Individual prediction targets are sourced from Global Findex.
- Enterprise Surveys aggregates are used only for business-environment context.
- Country-level financial and environmental variables provide contextual features.
- The Sustainable Inclusion Score is not a credit score or an automated lending decision.
- No model training or Phase 3 work is included in Phase 2.

## Final assessment

Phase 2 data acquisition, inspection, selection, documentation, processing, and the available source-to-processed reconciliation checks are complete, subject to the documented data-access and coverage limitations.

The project is ready for a separate Phase 2 presentation/evidence review. Phase 3 has not started.