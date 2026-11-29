# SII – Phase 2 Consolidated Data Inventory

## Inventory summary
- Files scanned: 20
- Files in data/raw: 15
- Files in data/processed: 5
- Required project files present: 12 of 12

## Required file checklist

| File | Present |
|---|---|
| `data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv` | Yes |
| `data/raw/global_findex/2021/extracted/WLD_2021_FINDEX_v03_M.csv` | Yes |
| `data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv` | Yes |
| `data/raw/enterprise_surveys/documentation/Indicator and Topic Names (1).xls` | Yes |
| `data/raw/wdi/wdi_country_year_2010_2024.csv` | Yes |
| `data/raw/imf_fas/dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv` | Yes |
| `data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv` | Yes |
| `data/raw/environmental_indices/epi/EPI_2026_Scores_Trends_Ranks.xlsx` | Yes |
| `data/processed/environmental_indices/epi_2026_country_scores.csv` | Yes |
| `data/raw/environmental_indices/nd_gain/NDGAIN_CountryIndex_2026.zip` | Yes |
| `data/processed/environmental_indices/ndgain_country_year_1995_2024.csv` | Yes |
| `data/processed/environmental_indices/ndgain_country_year_2010_2024.csv` | Yes |

## Source roles and limitations

| Source | Data level | Intended role | Important limitation |
|---|---|---|---|
| Global Findex 2025 | Individual survey | Financial inclusion prediction targets | Survey weights and structural missingness must be respected |
| Global Findex 2021 | Individual survey | Historical comparison and robustness | Some 2021 file observations carry year 2022 |
| Enterprise Surveys | Country-survey aggregates | Business finance and resource context | Not firm-level microdata; environmental measures are sparse |
| WDI | Country-year | Economic, digital and environmental context | Indicator-specific missingness and units |
| IMF FAS | Country-year | Financial infrastructure and usage | Aggregated measures, not individual records |
| EPI 2026 | Country snapshot | Environmental performance context | One release snapshot, not an annual time series |
| ND-GAIN 2026 | Country-year | Climate vulnerability and adaptation readiness | Liechtenstein and San Marino have missing vulnerability and overall scores |

## Project boundaries

- Global Findex is the individual-level source.
- Enterprise Surveys data currently available is aggregate, not firm-level microdata.
- Country-level features must not be represented as individual behaviour.
- Missing data is not zero.
- EPI 2026 is treated as a snapshot.
- ND-GAIN vulnerability and readiness remain separate features.
- No firm-level resource-efficiency score can be claimed from the available aggregate Enterprise Surveys file.
- The Sustainable Inclusion Score is a descriptive framework, not a credit score or automated lending decision.

## Generated files

- `reports/phase2_data_inventory.csv`
- `reports/phase2_required_file_checklist.csv`
- `reports/phase2_data_dictionary.csv`
