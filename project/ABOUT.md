# Sustainable Inclusion Intelligence — Technical Reference

**Tagline:** Making Financial Inclusion Measurable, Explainable, and Sustainable.

This is the system reference for engineers and research maintainers taking over the SII MVP. It distinguishes implemented behavior from source assets or future work. The system is an exploratory research tool, not a validated financial decision product.

> **Release status (2026-11-29): NOT YET APPROVED FOR PRODUCTION FINANCIAL DECISIONING.** Local engineering checks and retrospective evaluation are not independent model-risk, fairness, legal, security, or deployment approval. See `reports/production_readiness_report.md`, `reports/production_validation_matrix.csv`, and `reports/production_risk_register.csv`.

## 1. Mission and problem

Financial inclusion is often measured without the surrounding infrastructure, business conditions, and environmental risks that shape access. SII brings these evidence layers into one interface while preserving their observation levels and vintages. Intended users include financial inclusion researchers, sustainability analysts, policy teams, and engineers reviewing the data pipeline. The MVP supports exploration, not automated eligibility or lending decisions.

## 2. Implemented product modules

| Module | Route | Current behavior |
|---|---|---|
| Executive overview | `/` | Runtime coverage KPIs, actual country-context scatter, documented model metric summaries |
| Individual inclusion | `/individual` | Validated demographic/socioeconomic inputs; live four-target API prediction; SIS; JSON report download |
| Country intelligence | `/countries` | Searchable processed EPI, ND-GAIN and IMF FAS join; country detail and observation vintages; CSV download |
| Business context | `/business` | Country-survey aggregate indicators, country/year filters; explicitly no firm-level prediction |
| Score studio | `/scoring` | Individual formula and manual illustrative business scenario, input validation via API |
| Model governance | `/models` | Target definitions, saved baseline metrics and methodological limits |
| Data intelligence | `/data` | Source catalogue, selected runtime coverage/missingness, CSV exports |
| About/methodology | `/about` | Mission, formulas, levels, vintages and responsible-use boundaries |

The Next.js routes use a shared responsive shell and centralized `frontend/src/lib/api.ts` client. Loading/error behavior is basic request state handling; a full React Query cache, global error boundary, and skeleton system are not implemented. JSON assessment export is implemented; branded PDF report export is roadmap. WDI is inventoried but its indicators are not currently displayed by API. Retrospective calibration and descriptive subgroup analyses are documented in production validation outputs; they do not constitute validated calibration or fairness, and subgroup uncertainty coverage is incomplete.

The later local hardening pass added bounded request bodies, correlation/security headers, structured request logs without payloads, literal bounded country search, pagination, input validation, and checksum/readiness checks. It also evaluated calibration, repeated country splits, temporal transfer, bootstrap intervals, and descriptive subgroups. Calibration was not adopted because Brier scores worsened. Subgroup analysis is not a fairness finding. Explicit Pydantic response models for every API route, production rate limiting/authentication, and independent signoff remain open.

## 3. Architecture and technology choices

```text
Browser
  └── Next.js 16 / React 19 / TypeScript / Tailwind CSS / Lucide
        └── typed fetch client, NEXT_PUBLIC_API_URL, input Zod validation
              └── FastAPI 1.x / Pydantic 2 / pandas / NumPy / scikit-learn / joblib
                    ├── existing Findex joblib pipelines
                    ├── processed EPI, ND-GAIN, and IMF FAS tables
                    └── filtered Enterprise Surveys aggregate table
```

Frontend and backend are separate deployable applications. Server-side predictions and score arithmetic run in FastAPI. No database is justified for the current non-persistent assessment flow. The models load once per Python worker through an LRU cache. Country files load once per worker; the source microdata is never loaded on ordinary requests. Logs record exception details for operators but not individual input values.

## 4. Repository map

```text
project/
├── ABOUT.md, README.md
├── backend/                 FastAPI application, Docker, Render config, tests
│   ├── app/main.py           API schemas, routes, services (compact MVP module)
│   └── assets/               generated deployable runtime payload and manifest
├── frontend/                Next.js app and environment example
├── data/raw/                 preserved source files; do not alter in-place
├── data/processed/           reconciled country context panels
├── models/findex/            four preserved logistic baseline pipelines
├── reports/                  validation, methodology and audit artifacts
├── scripts/prepare_runtime_assets.py
├── src/data/                 ingestion and reconciliation utilities
├── src/models/               baseline model training code
├── src/scoring/sii_score.py  existing research score implementation
└── tests/                    data processing and score tests
```

## 5. Data inventory and interpretation

Paths below are relative to `project/`. Runtime counts shown by the API are observed from currently available files. Counts previously validated in reports are noted as project-reported and should be refreshed when data is regenerated.

| Source | Location | Level / coverage | Use and limitation |
|---|---|---|---|
| Global Findex 2025 | `data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv` | Reported 144,090 respondents, 199 columns, ~140 economies; 2024 fieldwork | Individual baseline training. Release year is not fieldwork year. |
| Global Findex 2021 | `data/raw/global_findex/2021/extracted/WLD_2021_FINDEX_v03_M.csv` | Reported 143,887 rows, 128 columns, 139 economies; includes 2021 and 2022 observations | Preserved for research; not merged into current inference. |
| Enterprise Surveys | `data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv` | Country-survey aggregates, multiple survey years | Business context only. No respondent microdata or firm-level classifier. `N` is source sample metadata where provided. |
| Enterprise dictionary | `data/raw/enterprise_surveys/documentation/Indicator and Topic Names (1).xls` | Indicator definitions | Needed to interpret codes; API currently displays source codes alongside values. |
| WDI | `data/raw/wdi/wdi_country_year_2010_2024.csv` | Reported 3,255 rows, 217 ISO3 codes, 2010–2024, no duplicate country-years | Macro/digital context is catalogued but not currently in the country API view. |
| IMF FAS | `data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv` | Reported 2,703 country-year rows, 190 countries, 2010–2024, eight candidate measures | Country aggregate only. Runtime country table picks each country's latest available row and exposes its year. |
| EPI 2026 | `data/processed/environmental_indices/epi_2026_country_scores.csv` | Reported 177 countries and 63 latest-score fields | Snapshot/release vintage; not a common annual observation. `EPI.new` is used as a provisional 0–100 environmental context proxy. |
| ND-GAIN 1995–2024 | `data/processed/environmental_indices/ndgain_country_year_1995_2024.csv` | Historical processed panel | Annual data; preserved separately. |
| ND-GAIN 2010–2024 | `data/processed/environmental_indices/ndgain_country_year_2010_2024.csv` | Reported 192 countries / 2,880 country-years; two rows have missing overall and vulnerability observations | API selects latest available country row and keeps `ndgain_year`. Higher vulnerability means more vulnerability; higher readiness means stronger readiness. |

Notable WDI fields include primary energy intensity, renewable energy, CO₂ per capita, mobile subscriptions, internet users, GDP per capita, literacy, and rural/urban population. Literacy was excluded from initial core features due to missingness. IMF FAS features are `borrowers_households`, `deposit_accounts_households`, `depositors_households`, `loan_accounts_households`, `branches_per_100k_adults`, `atms_per_100k_adults`, `active_mobile_money_per_1000`, and `mobile_money_transactions_per_1000`. EPI preferred fields include EPI, health, ecosystem, climate policy, waste, water, agriculture, and air quality scores.

### Business indicator inventory

The filtered runtime business table retains finance codes `fin14`, `fin16`, `fin23`, `fin24`, `fin21`, `fin20`, `fin12`, `fin13` and environmental/resource codes `in25`, `in26`, `bready_in9`, `bready_in18`, `in19`, `in20`, `in24`. The application exposes source values and country/year/sample-size fields. Code meanings must be read from the provided dictionary; aggregates are not predictors for a hypothetical individual business.

## 6. Data quality and runtime asset process

`scripts/prepare_runtime_assets.py` copies the four trained artifacts and three processed context tables under `backend/assets/`, filters the Enterprise Surveys source columns and indicator codes, and writes a manifest with build timestamp, byte sizes, source paths and SHA-256 hashes. This is a build-time operation; raw files are untouched. Run it before packaging the backend image. The checked-in `.gitkeep` is only a directory marker; generated asset files are build outputs.

Country joins use the processed ISO3 key. EPI is joined to latest available ND-GAIN and latest IMF FAS by country. These are not synchronized observations. Missingness remains null; there is no zero-fill or silent runtime imputation. The API includes per-source years where available. The selected context is not a complete global panel, and the scatter uses only rows with both EPI and ND-GAIN values.

For model inference, the joblib pipelines own training-time numeric median imputation, scaling, categorical most-frequent imputation, and one-hot encoding. Unknown OneHotEncoder categories are ignored as configured during training. API validators restrict categories to observed source codes and age 15–100. These numeric category code mappings must be interpreted against the wave-specific codebook; a numeric code alone is not a universal label.

## 7. Model methodology and governance

Four artifacts are preserved at `models/findex/{target}_logistic_baseline.joblib`:

| Target | Rows / countries | Test rows / held-out countries | Coding | ROC-AUC | Average precision | Brier |
|---|---:|---:|---|---:|---:|---:|
| `has_account` | 144,090 / 140 | 28,119 / 28 | Source account: 1 yes, 0 no | 0.7674 | 0.9170 | 0.1448 |
| `formal_savings` | 102,261 / 98 | 19,981 / 20 | `fin17a`: 1 yes, 2 no; other responses missing | 0.7072 | 0.3535 | 0.1338 |
| `formal_borrowing` | 102,644 / 98 | 20,024 / 20 | `fin22a`: 1 yes, 2 no; other responses missing | 0.6523 | 0.1439 | 0.0769 |
| `uses_digital_payment` | 102,954 / 98 | 20,068 / 20 | `anydigpayment`: 1 yes, 0 no | 0.6898 | 0.6946 | 0.2240 |

Metrics and observation/split counts are from `reports/phase3_findex_baseline_metrics.csv` and `reports/phase3_findex_target_samples.csv`; the API reports but does not recompute them. Training uses weighted logistic regression, one-hot categorical preprocessing, numeric preprocessing, and a country-held-out 80/20 test split. Predictors are age, female, education, income quintile, employment-in-labor-force, and urbanicity. Direct outcome fields are excluded to reduce leakage. Savings/borrowing unknown, refused and missing target responses are not treated as no.

Environment observed during audit: Python 3.13.17; scikit-learn 1.9.1; pandas 3.1.1; NumPy 2.5.5; joblib 1.6.0. All four serialized artifacts loaded and exposed the expected predictor order under this environment. Production requirements pin the observed numerical/model versions to reduce serialization drift. Rebuild artifacts only through the maintained training script and update metrics/model metadata after evaluation.

Metrics are not proof of calibration, fairness, stability, or external validity. Calibration, repeated country splits, temporal validation, subgroup performance for sex/income/education/urbanicity, confidence intervals, and model stability are not implemented. No subgroup disparity result is claimed. Do not interpret coefficients or probabilities as causal effects. Outputs are not credit-risk estimates, default predictions, or lending recommendations.

## 8. Sustainable Inclusion Score definitions

The current endpoint and the existing `src/scoring/sii_score.py` implement these 0–100 formulas.

### Individual

\[
\mathrm{SIS}_{individual}=100\left[0.70(1-P_A)+0.30\left(\frac{G_c}{100}\right)\right]
\]

`P_A` is the baseline predicted account ownership probability; `G_c` is a supplied 0–100 green context score (the MVP uses EPI 2026 as a provisional proxy). Components are `70(1−P_A)` and `0.30G_c`.

### Business scenario

\[
\mathrm{SIS}_{business}=100\left[0.35(1-P_C)+0.45\left(\frac{R}{100}\right)+0.20\left(\frac{G_c}{100}\right)\right]
\]

`P_C` is manually supplied credit access probability, `R` is manually supplied resource efficiency, and `G_c` is the supplied context. Components are `35(1−P_C)`, `0.45R`, and `0.20G_c`.

Scores remain in [0,100]. Higher SIS indicates greater sustainable inclusion opportunity/priority, not greater achieved inclusion. A business score is an illustrative scenario only; there is no validated firm-level model or verified firm-specific resource-efficiency input. EPI is not climate readiness; ND-GAIN measures remain separate.

## 9. API contract

FastAPI is defined in `backend/app/main.py`. OpenAPI UI is available at `/docs`.

| Endpoint | Contract |
|---|---|
| `GET /health` | Liveness |
| `GET /ready` | Loads/checks model artifacts and context paths; 503 if unavailable |
| `GET /api/v1/metadata` | API/model status and source vintages |
| `GET /api/v1/dashboard/summary` | Available country/context and model counts |
| `GET /api/v1/dashboard/trends` | Top actual EPI rows with ND-GAIN metrics; explicitly cross-vintage |
| `GET /api/v1/models` and `/models/metrics` | Four model target cards and recorded weighted metrics |
| `GET /api/v1/data/sources` | Source inventory, level, vintage, role |
| `GET /api/v1/data/quality` | Runtime context count/missingness summary |
| `GET /api/v1/countries` | Search, page size 1–500, offset, stable allowed-column sort |
| `GET /api/v1/countries/{iso3}` | Country data and interpretation notes |
| `GET /api/v1/countries/compare?iso3=...` | 2–5 unique ISO3 codes |
| `POST /api/v1/predictions/individual` | Validated schema → four probabilities; payload not persisted |
| `POST /api/v1/scores/individual` | Validated `account_access_probability`, `green_context_score` |
| `POST /api/v1/scores/business` | Validated manual scenario values, with explicit limitation |
| `GET /api/v1/business/aggregate` | Country/year-filtered Enterprise Surveys aggregates |
| `GET /api/v1/reports/download?kind=` | CSV for `models`, `quality`, `sources`, or `countries` |

Prediction example:

```http
POST /api/v1/predictions/individual
Content-Type: application/json
```

```json
{"age":35,"female":1,"educ":2,"inc_q":3,"emp_in":1,"urbanicity":1}
```

Response shape:

```json
{"predictions":{"has_account":{"label":"Account ownership","probability":"<computed probability>"}},"model_status":"preliminary baseline; probabilities are exploratory and not calibrated for decisions","inputs_retained":false}
```

The probability field is a placeholder here; actual responses contain the value computed by the loaded artifact.

## 10. Frontend behavior

`NEXT_PUBLIC_API_URL` sets the backend origin. The frontend API client centralizes timeout and error handling. Individual form uses Zod input validation; backend Pydantic validation is authoritative. Country search debounces requests and country details display nulls as unavailable. Exports are API CSV endpoints, except individual result JSON generated locally in the browser. There is no frontend authentication, stored assessment history, or persistent application activity feed.

## 11. Security and privacy

No assessment database exists. Prediction values are not written to logs or disk by the endpoint, and responses indicate `inputs_retained: false`. The public API does not serve raw respondent microdata. CORS uses `CORS_ORIGINS`, with localhost only as the development default. Hosting should restrict this to frontend origins and terminate TLS at the provider. Authentication, rate limiting, abuse monitoring, and user-level access control are not implemented and must be added before exposing sensitive/private use cases. Do not put secrets in frontend environment values.

## 12. Local operation and deployment

### Local

```powershell
# from the workspace root, enter the project directory first
Set-Location .\project
# Use the project Python 3.13 environment, not a workspace Python 3.15 environment
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe scripts\prepare_runtime_assets.py
$env:CORS_ORIGINS = "http://localhost:3000"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# second terminal
Set-Location .\project\frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

### Backend container / Render

`backend/Dockerfile` uses Python 3.12, copies the backend and prepared compact assets, and starts Uvicorn on `0.0.0.0:$PORT`. `backend/render.yaml` selects Docker and `/ready` health checks. The repository root in Render should be `project/`. Configure `CORS_ORIGINS` as a service environment variable. `docker-compose.yml` can start both local services.

### Vercel

Set Vercel Root Directory to `project/frontend`, use `npm ci` and `npm run build`, and set `NEXT_PUBLIC_API_URL` to the deployed backend URL. Standard Next.js Vercel integration needs no custom `vercel.json`. Add the Vercel origin to backend CORS. No external deployment has been performed as part of this task.

## 13. QA and maintenance

The backend API suite is in `backend/tests`; existing data and scoring tests are in `tests/`. Frontend checks are TypeScript compilation, Biome lint, and Next.js production build. Run:

```powershell
python -m pytest backend\tests tests -q
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```

The root `app.py` is a small ASGI compatibility import for `backend.app.main`; the production UI is Next.js. Streamlit is not used or included as a dependency. `requirements.txt` at project root is the broader research environment and is not the backend deployment dependency file.

## 14. Attribution, licensing, and limitations

Data providers include the World Bank (Global Findex, Enterprise Surveys, WDI), IMF (FAS), Yale Environmental Performance Index, and ND-GAIN. Check current provider terms and dataset-specific licensing before redistribution or commercial use; this repository does not assert blanket redistribution rights. See `reports/data_sources_and_downloads.md` for existing attribution and source notes.

Known gaps: WDI not yet integrated into country API; no PDF reports; no React Query caching/retry; no subgroup fairness/calibration report; no persistence/authentication; business survey indicators shown as coded aggregates; full E2E browser automation not configured. These are roadmap items, not completed capabilities.

## 15. Roadmap

1. Build verified WDI and business-indicator presentation with codebook labels and coverage metadata.
2. Improve the multi-country comparison chart and export interaction.
3. Add repeated country-held-out and temporal model validation, calibration assessment, and properly uncertainty-qualified subgroup metrics.
4. Add accessible automated browser flows and component-level frontend tests.
5. Add PDF reporting only with complete, tested source and caveat presentation.
6. Add authentication/rate limiting only if deployment and user needs require them.

## 16. Change protocol

When changing sources, preserve raw originals, validate ISO3/year uniqueness, record missingness and vintage, regenerate runtime assets, check hashes, run all QA commands, update model/data documentation, and review terms. Never silently overwrite the model artifacts or replace missing values with zero. Never describe a country aggregate as an individual or firm observation.
