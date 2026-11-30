## 🚀 Live Demo

**Deployed Website:**  
https://sustainable-inclusion-intelligence-three.vercel.app/


## Demo Video

🎥 **Watch the demo:** [Demo Video](https://screenapp.io/app/share/TbrxsubUAEvINKTPEiLZJPxk)

> A quick walkthrough showing the main features and how to use the app.

# Sustainable Inclusion Intelligence

**Making financial inclusion measurable, explainable, and sustainable.**

Sustainable Inclusion Intelligence (SII) is a research and exploration application that brings together individual financial-inclusion patterns, country-level financial infrastructure, environmental context, and Enterprise Surveys aggregates. It combines a Next.js interface with a FastAPI backend and documented, reproducible research assets.

SII helps analysts, researchers, students, hackathon evaluators, and software engineers explore:

- Four preliminary Global Findex logistic-regression baselines.
- Account ownership, formal savings, formal borrowing, and digital-payment probabilities.
- Country-level access, environmental-performance, and climate-readiness context.
- Individual and manually supplied illustrative Sustainable Inclusion Scores.
- Enterprise Surveys aggregates at country-survey level.
- Model metrics, additive explanation drivers, data quality, and source provenance.

This project is an MVP for research and exploration. It is **not** a lending platform, underwriting engine, credit-scoring service, or source of approved financial recommendations.

---

## Project overview

Financial inclusion is shaped by more than an individual's likelihood of owning or using a financial product. Access also depends on physical infrastructure, demographic circumstances, environmental conditions, and the business environment. SII studies these dimensions separately and presents them as connected but distinct signals.

The application does not claim that a predicted financial outcome causes sustainable inclusion, that a country aggregate describes an individual, or that a survey-based context score is an official certification. It exposes the data sources, formulas, assumptions, and current limitations next to each result.

### Intended users

- Researchers comparing individual survey patterns with country context.
- Hackathon and academic evaluators reviewing an end-to-end applied research MVP.
- Engineers adapting the implementation or data pipeline.
- Policy and inclusion teams exploring transparent, non-operational indicators.

---

## Key capabilities

### Individual financial-inclusion assessment

The Individual route accepts six Global Findex variables: age, sex code, education code, income quintile, employment status, and urban/rural residence. The API validates the values and sends them to four preserved logistic-regression artifacts. It returns four probabilities and exact additive logistic contributions for each target.

The browser can export a JSON assessment containing the profile, predictions, individual SIS result, explanations, and limitations.

### Country-level context

The Countries route searches a joined country frame, shows source vintages, and compares two to five countries. The joined frame combines:

- EPI 2026 environmental scores.
- Latest available ND-GAIN vulnerability and readiness observations.
- Latest available IMF Financial Access Survey observations per field.
- Survey-weighted Global Findex 2024 fieldwork country aggregates.

The application exposes transparent country sub-indices and a composite SII index:

- Financial Access: branches, ATMs, and account ownership.
- Sustainability: EPI, climate readiness, and inverted climate vulnerability.
- Composite: equal headline weights of 50% Financial Access and 50% Sustainability.

Every component is percentile-normalised across observed countries, but a country needs all headline components for the corresponding sub-index and composite. Missing values remain null; the system does not impute them.

### Enterprise Surveys

The Business route filters a runtime extract of Enterprise Surveys indicator aggregates by country and survey year. The backend exposes country-survey rows, breakdown fields, sample counts, methods, and sectors. It does not expose firm-level records and does not infer a firm-level outcome.

### Sustainable Inclusion Scores

The Score Studio provides separate individual and business scenario calculators. The individual formula combines an account-access probability with a green-context input. The business formula is manual scenario arithmetic combining a credit-access probability, a user-supplied resource-efficiency value, and a green-context value.

The formulas are transparent, but their weights are heuristic and unvalidated. The business view is not a firm-level SIS result.

### Governance and reporting

The application exposes model metadata, held-out metrics, model-comparison evidence, feature importance, descriptive subgroup metrics, and precision-recall curves. The Data route lists sources and quality counts. CSV exports cover models, quality, sources, and country context.

---

## System architecture

```mermaid
flowchart TD
    U[User] --> F[Next.js frontend]

    subgraph Presentation["Presentation and browser state"]
        F --> P[React 19 pages and feature views]
        P --> Q[React Query and browser validation]
    end

    Q -->|NEXT_PUBLIC_API_URL| A[FastAPI application]

    subgraph API["API and application layer"]
        A --> V[Pydantic request validation]
        A --> R[Route handlers]
        R --> E[Error envelope and request guard]
    end

    subgraph Intelligence["Intelligence and processing"]
        R --> M[Four logistic-regression pipelines]
        R --> X[Additive model explanations]
        R --> I[Individual SIS calculation]
        R --> B[Illustrative business SIS calculation]
        R --> C[Country frame and percentile index]
    end

    subgraph Data["Data and research assets"]
        D1[Global Findex 2025 / 2024 fieldwork]
        D2[EPI 2026 snapshot]
        D3[ND-GAIN country-year panel]
        D4[IMF Financial Access Survey]
        D5[Enterprise Surveys aggregate extract]
        D6[Prepared country and model runtime assets]
        D6 --> M
        D6 --> C
        D5 --> R
    end

    subgraph Output["Responses and exports"]
        M --> O1[Four inclusion probabilities]
        X --> O2[Per-driver contributions]
        I --> O3[Individual SIS]
        B --> O4[Scenario-only business SIS]
        C --> O5[Country context and ranks]
        R --> O6[Data quality and source catalogue]
        R --> O7[JSON and CSV downloads]
    end

    D1 --> D6
    D2 --> D6
    D3 --> D6
    D4 --> D6
```

The frontend is a thin presentation and browser-validation layer. It calls the FastAPI service through `NEXT_PUBLIC_API_URL`; it does not perform the model inference or scoring calculations itself.

The backend validates payloads, loads hashed model metadata and artifacts, joins processed country data, verifies runtime asset hashes, and constructs API responses. It does not use an application database, queue, object store, or authentication provider.

The research and processing layer contains the training, explanation, country-index, and scoring implementations. Normal application startup uses compact assets under `project/backend/assets/`; raw research data is not scanned for ordinary requests.

---

## Application workflow

### Individual assessment

1. The user submits age and five category-code fields.
2. The Next.js form and Zod schema validate local inputs.
3. The frontend calls the prediction and explanation POST routes.
4. FastAPI validates the payload with Pydantic and loads four joblib pipelines.
5. Each pipeline applies median/mode imputation, numeric scaling, one-hot encoding, and logistic regression.
6. The response contains probabilities for account ownership, formal savings, formal borrowing, and digital payments.
7. The explanation route compares coefficient contributions against a generated survey-weighted training reference and reconciles the drivers with each model's logit.
8. The individual SIS route combines the account probability with the green-context input.
9. The user can download the combined assessment as JSON.

### Country search and detail

1. The frontend requests `/api/v1/countries` with an optional name or ISO3 search.
2. The backend reads the processed country frame and applies source-specific latest-observation rules.
3. Country names and ISO3 codes are searched; the sort field is selected from a shared allowlist.
4. A detail request loads the same frame for one ISO3 code.
5. A comparison request accepts two to five unique ISO3 codes and retains the EPI, ND-GAIN, and IMF observation vintages.

### Enterprise Surveys exploration

1. The user enters a country name or ISO3 code and optional survey year.
2. The frontend calls the paginated aggregate endpoint.
3. FastAPI filters the prepared country-survey extract and preserves country, indicator, year, cut, subcut, sample N, method, and sector fields.
4. The UI presents only aggregate rows and labels the extract as country-survey level.

### Country SIS and score studio

Individual scoring accepts `account_access_probability` and a 0–100 green-context score.

Business scoring accepts a manually supplied credit-access probability, a 0–100 resource-efficiency scenario, and a 0–100 green-context score. These values are not derived from firm records.

---

## Machine learning methodology

### Global Findex baselines

SII retains four survey-weighted logistic-regression baselines. The deployed pipelines use the source features below:

| Target | Source field | Positive mapping | Interpretation |
|---|---|---|---|
| `has_account` | `account` | 1 | Account ownership |
| `formal_savings` | `fin17a` | 1; explicit 2 is negative | Saved at a financial institution |
| `formal_borrowing` | `fin22a` | 1; explicit 2 is negative | Borrowed from a formal financial institution |
| `uses_digital_payment` | `anydigpayment` | 1 | Used a digital payment |

The target fields and direct financial-service variables are excluded from the predictors. The predictor set is:

- `age`: numeric, with ages restricted to 15–100.
- `female`: 1 or 2.
- `educ`: 1, 2, or 3.
- `inc_q`: 1 through 5.
- `emp_in`: 1 or 2.
- `urbanicity`: 1 or 2.

The training pipeline uses:

- Median imputation and standard scaling for age.
- Most-frequent categorical imputation.
- One-hot encoding for categorical fields.
- L2 logistic regression with a maximum of 1,000 iterations.
- Balanced-class scaling applied explicitly through survey weights.
- Country-disjoint held-out evaluation.

The source audit retained 144,090 usable age-filtered rows in the 2024 Findex microdata extract. The recorded model holdout contains 28,119 rows across 28 countries for account ownership, 19,981 rows across 20 countries for formal savings, 20,024 rows across 20 countries for formal borrowing, and 20,068 rows across 20 countries for digital payments.

### Recorded holdout metrics

| Target | PR-AUC | ROC-AUC | Brier | ECE |
|---|---:|---:|---:|---:|
| Account ownership | 0.9170 | 0.7674 | 0.1448 | 0.0564 |
| Formal savings | 0.3535 | 0.7072 | 0.1338 | 0.0287 |
| Formal borrowing | 0.1439 | 0.6523 | 0.0769 | 0.0077 |
| Digital payments | 0.6946 | 0.6898 | 0.2240 | 0.0388 |

These are retrospective country-held-out measurements, not proof of external validity or independent model approval.

The project compared logistic and histogram gradient-boosting candidates using country-grouped folds and a fixed promotion rule. Every target kept the logistic baseline because the tree gain did not meet the minimum criteria. Calibration was assessed with separate calibration and test countries. Sigmoid and isotonic calibration did not improve mean Brier score and were not adopted.

The logistic outputs are descriptive exploratory probabilities. The thresholds stored in model metadata are weighted-F1 thresholds selected from out-of-fold development predictions; the final holdout was not used for threshold selection. API prediction responses remain probability outputs, not binary lending decisions.

Formal borrowing is explicitly the weakest target in the recorded comparison. Subgroup output is descriptive evidence, not a fairness certification. Temporal validation, independent external validation, survey-design uncertainty, and jurisdictional review remain incomplete.

The models describe observed survey patterns. They do not estimate causal effects or future lending outcomes.

### Explainability

For each model, SII calculates:

`coefficient × (profile value - survey-weighted training mean)`

One-hot categorical levels are grouped back into the six user-facing drivers. The API sums the contributions and reconciles them against the model logit. This is association-based explanation of the deployed logistic model, not causal explanation.

---

## Sustainable Inclusion Score methodology

### Individual SIS

The implemented formula is:

```text
SIS = 70 × (1 - P_account) + 0.30 × G_c
```

Where:

- `P_account` is the account-ownership probability, constrained to 0–1.
- `G_c` is a green-context score constrained to 0–100.

The access-gap component receives 70 points at zero account probability and zero points at probability 1. The green-context component is 30% of `G_c`. The formula produces a 0–100 result.

This score prioritises a hypothetical sustainable-inclusion opportunity based on lower predicted access and higher environmental context. It is not an individual credit score or lending decision.

### Illustrative business SIS

The implemented formula is:

```text
SIS = 35 × (1 - P_credit) + 0.45 × R + 0.20 × G_c
```

Where:

- `P_credit` is a manually supplied or hypothetical credit-access probability.
- `R` is a manually supplied resource-efficiency score from 0–100.
- `G_c` is a green-context score from 0–100.

The business formula uses heuristic weights:

| Component | Weight |
|---|---:|
| Credit-access gap | 35% |
| Resource efficiency | 45% |
| Green context | 20% |

The Enterprise Surveys extract does not provide firm-level outcomes or measured firm resource efficiency. Therefore, the business endpoint is explicitly labelled `scenario_only` and must not be interpreted as a validated firm rating.

The heuristic weights are not empirically validated. The individual weights are also experimental.

### Green-context proxy

The MVP green-context input uses the EPI 2026 overall score on its existing 0–100 scale. EPI is a snapshot of environmental performance, not a climate-readiness score or an audited sustainability rating. ND-GAIN readiness and vulnerability remain separate country-context fields.

---

## Data sources and provenance

| Source | Observation level | Vintages used | Role |
|---|---|---|---|
| Global Findex 2025 | Individual public-use microdata and country aggregate shares | 2024 fieldwork / 2025 release | Four logistic baselines and descriptive account/digital-payment country shares |
| Environmental Performance Index | Country snapshot | EPI 2026 | Environmental performance and green-context proxy |
| ND-GAIN Country Index | Country-year | 1995–2024 source; 2010–2024 integration panel | Climate readiness and vulnerability |
| IMF Financial Access Survey | Country-year aggregate | 2010–2024 integration panel | Branches, ATMs, deposits, borrowing, and financial-access context |
| Enterprise Surveys | Country-survey aggregate | Multiple country-specific survey years | Business environment indicator display |
| World Development Indicators | Country-year | 2010–2024 | Retained research context; not exposed as a headline MVP API source |

Source details and access guidance are in [project/reports/data_sources_and_downloads.md](project/reports/data_sources_and_downloads.md).

Important provenance boundaries:

- Global Findex 2025 individual records are survey responses from 2024 fieldwork.
- EPI 2026 must not be stitched into a comparable time series with earlier releases.
- ND-GAIN and IMF FAS retain country-specific observation years rather than forcing every source into a single common year.
- Enterprise Surveys firm-level microdata requires approved access. The repository currently uses an aggregate indicator extract.
- Missing values remain missing; no runtime zero-fill or imputation is applied to country context.

Before redistribution or commercial use, review provider licences and terms. The EPI report specifically cautions that 2026 EPI materials use a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 licence and require licence review.

---

## Technology stack

| Area | Implementation |
|---|---|
| Frontend | Next.js 16.4.6, React 19.3.0, TypeScript 5, Tailwind CSS 4.3.3 |
| UI and charts | Lucide, Recharts, Framer Motion, globe.gl, Three.js |
| Frontend state and validation | TanStack React Query, React Hook Form, Zod |
| Frontend quality | Biome 2.6.9, Playwright 1.65.1 |
| Backend | FastAPI 0.165.0, Uvicorn 0.55.0, Starlette 1.10.0 |
| API validation | Pydantic 2.14.4 |
| Data and ML | pandas 3.1.1, NumPy 2.5.5, SciPy, scikit-learn 1.9.1, joblib 1.6.0 |
| Testing | pytest 9.x, FastAPI TestClient, HTTPX |
| Containers | Docker and Docker Compose |
| Intended frontend deployment | Vercel |
| Intended backend deployment | Render Docker web service |

Node.js must satisfy the frontend engine requirement: `^22.13.0 || >=24`. The backend source supports Python 3.11–3.13. The Dockerfile pins Python 3.12.

---

## Repository structure

```text
SII_Phase2_Starter/
|-- README.md                  # This project document
|-- run-project.ps1            # Windows convenience launcher
|-- project/
|   |-- app.py                 # One-command local launcher
|   |-- ABOUT.md               # Additional project description
|   |-- backend/
|   |   |-- app/main.py        # FastAPI application and routes
|   |   |-- assets/            # Prepared runtime models and processed data
|   |   |-- tests/             # API integration tests
|   |   |-- Dockerfile
|   |   `-- render.yaml
|   |-- frontend/
|   |   |-- src/app/           # Next.js App Router pages
|   |   |-- src/features/      # Domain-specific application views
|   |   |-- src/components/    # Layout, chart, and UI components
|   |   `-- src/lib/api.ts     # Frontend API contract
|   |-- src/
|   |   |-- data/              # Download, reconciliation, and data-quality scripts
|   |   |-- models/            # Findex training and explanation metadata
|   |   |-- index/             # Country frame and transparent index
|   |   |-- scoring/           # Individual and business SIS formulas
|   |   `-- explain/           # Logistic additive explanation logic
|   |-- scripts/
|   |   |-- prepare_runtime_assets.py
|   |   `-- run_production_model_validation.py
|   |-- data/
|   |   |-- raw/               # Preserved source downloads
|   |   `-- processed/         # Reconciled country and model support data
|   |-- models/findex/         # Preserved logistic baseline artifacts
|   |-- config/country_index.json
|   |-- reports/               # Methodology, audit, QA, and readiness records
|   |-- tests/                 # Data, model, scoring, and research tests
|   `-- docker-compose.yml
```

---

## Installation and local setup

### Prerequisites

- Windows 10 or 11.
- Python 3.11, 3.12, or 3.13.
- Node.js `22.13+` or `24+`.
- npm.
- Ports `3000` and `8000` available.

### Quick start from the repository root

The repository contains a workspace-level PowerShell launcher:

```powershell
Set-Location C:\path\to\SII_Phase2_Starter
.\run-project.ps1
```

The launcher expects the workspace `.venv` and installed frontend dependencies. It starts Uvicorn on `127.0.0.1:8000`, starts Next.js on `127.0.0.1:3000`, waits for both services, and opens the frontend. Press `Ctrl+C` to stop both processes.

The `project/app.py` launcher can be run from the `project/` directory and has additional options:

```powershell
Set-Location C:\path\to\SII_Phase2_Starter\project
python app.py
python app.py --reload
python app.py --prod
python app.py --no-browser
python app.py --install
```

`--prod` builds the Next.js production bundle and serves it. `--reload` enables backend reload. `--install` forces dependency installation.

### Manual backend setup

From the repository root:

```powershell
Set-Location C:\path\to\SII_Phase2_Starter
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r project\backend\requirements.txt

Set-Location project
.\..\.venv\Scripts\python.exe scripts\prepare_runtime_assets.py
$env:CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"
.\..\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend starts with runtime assets from `backend/assets/` or falls back to source model and processed directories where configured.

Local API documentation:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health: `http://127.0.0.1:8000/health`
- Readiness: `http://127.0.0.1:8000/ready`

### Manual frontend setup

Open a second PowerShell window:

```powershell
Set-Location C:\path\to\SII_Phase2_Starter\project\frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

Open `http://localhost:3000`.

The default frontend environment file points to `http://127.0.0.1:8000`.

---

## Environment variables and configuration

| Variable | Used by | Purpose |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Next.js | Public origin for the FastAPI backend |
| `CORS_ORIGINS` | FastAPI | Comma-separated allowed frontend origins |
| `SII_ENV` | FastAPI | Set to `production` to require CORS in production startup |
| `LOG_LEVEL` | FastAPI | Python logging level; defaults to `INFO` |
| `PORT` | Container/runtime | Backend listening port; defaults to `8000` in Docker |

`NEXT_PUBLIC_*` values are bundled into browser-visible frontend code. They must never contain credentials or secrets.

For local development:

```text
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

For production, set `CORS_ORIGINS` to the exact frontend origin. Do not set it to `*` for this application.

---

## API documentation

The FastAPI implementation is in [project/backend/app/main.py](project/backend/app/main.py).

### Health and metadata

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Basic liveness response |
| GET | `/ready` | Loads models and country context and verifies the runtime manifest |
| GET | `/api/v1/metadata` | Product, model-status, and data-vintage metadata |

### Models and explanations

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/models` | Model targets, metrics, thresholds, calibration state, and artifacts |
| GET | `/api/v1/models/metrics` | Alias for model metrics |
| GET | `/api/v1/models/insights` | Comparison, feature-importance, subgroup, fairness-gap, and PR-curve evidence |
| POST | `/api/v1/predictions/individual` | Four inclusion probabilities |
| POST | `/api/v1/explanations/individual` | Exact additive logistic contributions and reconciliation |

Individual profile example:

```json
{
  "age": 35,
  "female": 1,
  "educ": 2,
  "inc_q": 3,
  "emp_in": 1,
  "urbanicity": 1
}
```

### Scores

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/v1/scores/individual` | Individual SIS calculation |
| POST | `/api/v1/scores/business` | Manual, scenario-only illustrative business SIS |

### Country context

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/countries` | Paginated searchable country frame |
| GET | `/api/v1/countries/{iso3}` | One country detail |
| GET | `/api/v1/countries/compare` | Two to five countries; repeated `iso3` query parameters |
| GET | `/api/v1/country-index` | Sub-indices, composite scores, tiers, coverage, and sensitivity |
| GET | `/api/v1/dashboard/summary` | Country coverage and source summary |
| GET | `/api/v1/dashboard/trends` | Cross-country EPI/ND-GAIN trend subset |
| GET | `/api/v1/recommendations` | Generated [fintech playbook](project/reports/fintech_playbook.json) |

### Data, business aggregates, and exports

| Method | Route | Purpose |
|---|---|---|
| GET | `/api/v1/data/sources` | Runtime source catalogue |
| GET | `/api/v1/data/quality` | Processed source coverage and missingness |
| GET | `/api/v1/business/aggregate` | Paginated Enterprise Surveys country aggregates |
| GET | `/api/v1/reports/download` | CSV export: `models`, `quality`, `sources`, or `countries` |

All route responses include normal JSON or FastAPI validation details. Oversized requests, unhandled errors, and validation errors include an `X-Request-ID` / `request_id` correlation value where implemented.

---

## Data preparation and runtime assets

The runtime preparation script is [project/scripts/prepare_runtime_assets.py](project/scripts/prepare_runtime_assets.py).

From `project/`:

```powershell
python scripts\prepare_runtime_assets.py
```

The script:

1. Copies the four Findex joblib artifacts and metadata into `backend/assets/models/findex/`.
2. Copies processed EPI, ND-GAIN, IMF FAS, and Findex country-aggregate files.
3. Copies model metrics and explanation-reference JSON plus SHA-256 sidecars.
4. Filters the Enterprise Surveys aggregate extract to the selected indicator list.
5. Writes `backend/assets/manifest.json` with asset paths, bytes, source paths, and SHA-256 hashes.

The script intentionally separates compact runtime assets from raw research data. Re-run it after model, metadata, explanation, country-context, or aggregate-source updates. Startup verifies artifact and metadata hashes and rejects manifest paths outside `backend/assets/`.

For broader data rebuilding, the repository also contains scripts in [project/src/data/](project/src/data/) and existing research commands documented in [project/reports/phase2_completion_report.md](project/reports/phase2_completion_report.md). Raw source datasets remain needed only for ingestion or retraining.

---

## Testing and quality assurance

Run the backend and research tests from `project/`:

```powershell
python -m pytest backend\tests tests -q
```

The suite covers API routes, model artifact schemas, four predictions, explanation/reference integrity, input validation, scoring boundaries, country search and comparison, data quality exports, business aggregate restrictions, and request security headers.

Run frontend verification from `project/frontend/`:

```powershell
npx tsc --noEmit
npm run lint
npm run build
```

Additional executed QA is retained in [project/reports/production_test_evidence.md](project/reports/production_test_evidence.md) and [project/reports/brave_browser_test_report.md](project/reports/brave_browser_test_report.md). The recorded evidence includes:

- 25 backend/research test cases passing.
- Frontend lint passing.
- Frontend production build and TypeScript pass.
- 8 routes and 30 named Brave browser workflows passing in the recorded local run.
- 12 responsive overflow assertions passing at desktop, tablet, and mobile sizes.

Browser evidence is local functional QA, not a WCAG audit or production certification. Docker build and staging checks were blocked because Docker and deployment credentials were unavailable during the recorded run.

---

## Deployment architecture

```mermaid
flowchart LR
    GH[GitHub repository] --> V[Vercel frontend]
    GH --> R[Render Docker backend]

    subgraph Frontend["Frontend deployment"]
        V --> EF["Root directory: project/frontend"]
        EF --> EV["NEXT_PUBLIC_API_URL"]
        EV --> R
    end

    subgraph Backend["Backend deployment"]
        R --> BD["Dockerfile: backend/Dockerfile"]
        BD --> BC["Docker context: project/"]
        BC --> BA["Prepared backend/assets"]
        R --> BE["SII_ENV=production"]
        R --> CO["CORS_ORIGINS=Vercel origin"]
        R --> HC["Health check: /ready"]
    end
```

### Vercel

- Set repository root directory to `project/frontend`.
- Use `npm ci` for installation.
- Use `npm run build` for the build.
- Set `NEXT_PUBLIC_API_URL` to the public Render API origin.
- Do not place secrets in `NEXT_PUBLIC_*` variables.

### Render

[project/backend/render.yaml](project/backend/render.yaml) defines a Docker web service named `sii-api`, with:

- Dockerfile `./backend/Dockerfile`.
- Docker context `.` at repository `project/` root.
- Health check `/ready`.
- `SII_ENV=production`.
- `CORS_ORIGINS` supplied as a service secret/configuration value.

Before deployment, prepare `project/backend/assets/` and include the generated assets. The Docker image uses `${PORT:-8000}` and listens on `0.0.0.0`.

Docker Compose is available for local container orchestration:

```powershell
Set-Location C:\path\to\SII_Phase2_Starter\project
python scripts\prepare_runtime_assets.py
docker compose up --build
```

This describes intended configuration only. A live deployment and successful Docker build were not claimed in the recorded engineering evidence.

The backend Dockerfile should be reviewed before a deployment build because the recorded local evidence did not verify it. In particular, verify that the image includes every Python package imported by the FastAPI application, [project/config/country_index.json](project/config/country_index.json), and prepared assets.

---

## Security, privacy, and responsible use

### Implemented behavior

- Assessment requests are processed in memory and the API response reports `inputs_retained: false`.
- Request logging records method, path, request ID, and duration, not the request payload.
- Request bodies are limited to 64 KiB.
- Responses add request-ID, no-sniff, frame-denial, referrer-policy, and no-store headers.
- CORS is configured by `CORS_ORIGINS` and credentials are disabled.
- Production startup requires `CORS_ORIGINS` when `SII_ENV=production`.
- Runtime metadata and artifacts are checked with SHA-256 hashes.
- Raw Findex microdata is not exposed by an API endpoint.
- Enterprise Surveys endpoints expose the aggregate extract only.

### Not implemented

- Authentication or authorization.
- Per-user identity, audit accounts, or role-based access.
- API rate limiting or abuse controls.
- TLS termination at application level.
- A secrets-management integration.
- A database or persistent request store.
- Independent penetration testing.

### Responsible-use boundary

The individual model probabilities are exploratory and uncalibrated. The SIS formulas are experimental and use unvalidated weights. Enterprise Surveys data are aggregate, not firm-level data. These outputs must not be used for loan approval, rejection, eligibility, pricing, underwriting, limits, or any other financial decision.

No test suite or retrospective validation constitutes approval for production financial decisioning.

---

## Limitations and future improvements

### Current methodological limitations

- Four preliminary logistic baselines remain subject to external-validity and temporal-validation review.
- Formal borrowing has weak recorded PR-AUC.
- Calibration was evaluated and not adopted; probability outputs are not individual decision calibrations.
- Subgroup and fairness evidence is descriptive, not a fairness certification.
- SIS weights are heuristic and should not be treated as validated outcomes.
- EPI is an environmental-performance snapshot, not an official sustainability score.
- ND-GAIN and FAS vintages vary by country and may not represent the same year.
- The country index requires complete headline components and is not an official ranking.
- The codebook and 2025/2024 survey release may need external review for jurisdiction-specific use.

### Deployment work still open

- Verify a Docker build and runtime image.
- Complete staging deployment and rollback drills.
- Add authentication, authorization, rate limiting, TLS, secrets, and monitoring.
- Add complete typed API response contracts.
- Define SLOs, load expectations, backup and recovery procedures.
- Complete independent security and penetration review.

### Future research improvements

- External and temporal model validation.
- Survey-design-aware uncertainty intervals and weighting review.
- Independent fairness and representativeness review.
- Calibration validation on a suitable external cohort.
- Clearer evidence for SIS component weights or replacement by empirically measured sustainability outcomes.
- Verified firm-level data and a validated business model before making firm-level claims.
- Data-license and commercial-use review.

---

## Testing and readiness reports

Key engineering records:

- [Project audit](project/ABOUT.md)
- [Production readiness decision](project/reports/production_readiness_report.md)
- [Production test evidence](project/reports/production_test_evidence.md)
- [Production engineering audit](project/reports/production_engineering_audit.md)
- [Brave browser QA](project/reports/brave_browser_test_report.md)
- [Model methodology](project/reports/phase3_modeling_methodology.md)
- [SIS methodology](project/reports/phase4_scoring_methodology.md)
- [Data source guide](project/reports/data_sources_and_downloads.md)
- [Country-index methodology](project/config/country_index.json)

---

## Research references and acknowledgements

The project draws from the following official and research sources:

- [World Bank Global Findex](https://www.worldbank.org/en/publication/globalfindex/download-data)
- [World Bank Enterprise Surveys](https://www.enterprisesurveys.org/en/data)
- [IMF Financial Access Survey](https://data.imf.org/Datasets/FAS)
- [Yale Environmental Performance Index](https://epi.yale.edu/epi-downloads)
- [ND-GAIN Country Index](https://gain.nd.edu/our-work/country-index/download-data/)
- [World Development Indicators](https://data.worldbank.org/indicator)

Use the linked official sources to review current definitions, survey notes, downloadable terms, and citations. Preserve source licences and restrict downstream use according to those terms.
