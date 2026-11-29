# Sustainable Inclusion Intelligence

**Making Financial Inclusion Measurable, Explainable, and Sustainable.**

SII is a research MVP joining Global Findex individual inclusion baselines with country financial infrastructure, business survey aggregates, and environmental context. The separate Next.js interface calls a FastAPI backend. It is for exploration and research; it is not an underwriting or lending product.

## What works in this MVP

- Four preserved Global Findex logistic-regression baselines with live inference.
- Individual scenario form with input validation and downloadable JSON result.
- Country search and detail table combining EPI, ND-GAIN, and IMF FAS while displaying observation years.
- Enterprise Surveys country-survey aggregate viewer. No firm-level prediction is claimed.
- Individual and manual business scenario SIS calculators.
- Model governance, source catalogue, data quality summaries, and CSV exports.
- FastAPI health/readiness checks and configurable CORS.

## Architecture

```text
frontend/  Next.js 16 + React 19 + TypeScript + Tailwind CSS + Biome
backend/   FastAPI + Pydantic + pandas + NumPy + scikit-learn + joblib
src/       Existing data processing, modeling, and scoring research code
data/      Preserved raw and processed research data
models/    Four original Findex model artifacts
reports/   Research validation and engineering audit reports
```

The app does not persist individual assessment payloads. Model inference and SIS calculations run in the API. No raw microdata is exposed by an endpoint.

## Requirements

- Python 3.11 or 3.12 recommended for backend deployment (the development artifacts were loaded in Python 3.13.17).
- Node.js 20.18+ (the installed project Next.js package declares Node 22.13+ or 24+; use Node 22.13+ for support).
- Existing processed country data and model artifacts. Raw source datasets are needed only to rebuild runtime assets or rerun research processing.

## Local setup

### Quick start

1. Install Python 3.11–3.13 and Node.js 22.13+ (or 24+).
2. From this `project/` directory, run `python app.py` for development or `python app.py --prod` to build and serve the production frontend.
3. The launcher installs missing dependencies, starts both services, and opens <http://localhost:3000>; press Ctrl+C to stop them.

**PowerShell location matters:** the SII repository files are inside the `project/` directory. If your prompt ends in `SII_Phase2_Starter>`, first run `Set-Location .\project`. Run the following commands one at a time; PowerShell uses a backtick (`` ` ``), not a trailing backslash, for line continuation.

### Backend

From the repository's `project/` directory:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe scripts\prepare_runtime_assets.py
$env:CORS_ORIGINS = "http://localhost:3000"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

If the project virtual environment already exists, skip the `py -3.13 -m venv .venv` line. Use Python 3.12 or 3.13; Python 3.15 is outside the tested environment for the pinned inference stack.

Interactive API docs: <http://localhost:8000/docs>. Readiness: <http://localhost:8000/ready>.

### Frontend

Use Node 22.13+ and run:

```powershell
cd frontend
Copy-Item .env.example .env.local
npm ci
npm run dev
```

The default `NEXT_PUBLIC_API_URL` is `http://localhost:8000`. To use a hosted API, set it to that API's public origin. Frontend variables are public and must never contain secrets.

## Runtime assets and data preparation

`python scripts/prepare_runtime_assets.py` builds `backend/assets/` from the four existing joblib models, processed EPI/ND-GAIN/IMF FAS context, and a filtered Enterprise Surveys aggregate extract. It writes an asset manifest with SHA-256 hashes and preparation time. This avoids scanning the full Findex respondent file for normal runtime requests. It does not alter or delete research originals. Regenerate assets after updating the source artifacts, then deploy the generated assets with the backend.

The project retains existing ingestion and reconciliation tools. See `reports/data_sources_and_downloads.md`, `reports/phase2_completion_report.md`, and other `reports/` documentation before updating raw data.

## Production hardening status (2026-11-29)

**NOT YET APPROVED FOR PRODUCTION FINANCIAL DECISIONING.** Local hardening and retrospective validation do not establish independent model approval or production readiness. The four prediction outputs remain exploratory; probability calibration did not improve Brier scores and no calibration layer was adopted. SIS formulas are experimental and their weights are not empirically validated. Enterprise Surveys data are country-survey aggregates, not firm records.

Run `reports/production_test_evidence.md` for executed results and `reports/production_readiness_report.md` for the release decision. Critical open items include independent model/fairness/legal review, complete typed API response contracts, deployment authentication/rate limiting/TLS controls, staging and Docker verification, browser/mobile/load testing, and operational recovery/monitoring drills. The Render backend sets `SII_ENV=production`; configure `CORS_ORIGINS` to the exact frontend origin before deploying. Never place secrets in `NEXT_PUBLIC_*` variables.

## API routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Liveness check |
| GET | `/ready` | Model and country runtime readiness |
| GET | `/api/v1/metadata` | Version and data-vintage metadata |
| GET | `/api/v1/dashboard/summary` | Context coverage counts |
| GET | `/api/v1/dashboard/trends` | Actual cross-country context points |
| GET | `/api/v1/models`, `/api/v1/models/metrics` | Model targets and documented metrics |
| GET | `/api/v1/data/sources` | Source catalogue |
| GET | `/api/v1/data/quality` | Runtime missingness summaries |
| GET | `/api/v1/countries?search=&limit=&offset=&sort=` | Paginated searchable countries |
| GET | `/api/v1/countries/{iso3}` | Country detail |
| GET | `/api/v1/countries/compare?iso3=IND&iso3=KEN` | Compare selected countries |
| POST | `/api/v1/predictions/individual` | Four Findex probabilities |
| POST | `/api/v1/scores/individual` | Individual SIS formula |
| POST | `/api/v1/scores/business` | Manual illustrative business SIS |
| GET | `/api/v1/business/aggregate?country=&year=` | Enterprise Surveys aggregate rows |
| GET | `/api/v1/reports/download?kind=models\|quality\|sources\|countries` | CSV export |

Example prediction request:

```json
{"age":35,"female":1,"educ":2,"inc_q":3,"emp_in":1,"urbanicity":1}
```

Category fields accept source codes only. See the source codebook; the model artifact pipeline enforces preprocessing learned during training.

## Tests and production checks

```powershell
python -m pytest backend\tests tests -q
cd frontend
npx tsc --noEmit
npm run lint
npm run build
```

`docker compose up --build` builds the local backend container after runtime assets have been prepared. Tests and build commands should be run from the correct directories as shown.

## Deployment

### Vercel frontend

Import the repository and set **Root Directory** to `project/frontend`. Set `NEXT_PUBLIC_API_URL` to the deployed API origin. Build command is `npm run build`; install command is `npm ci`; output is managed by Next.js. Configure the backend's `CORS_ORIGINS` with the exact Vercel production origin (and a preview origin only if required). No `vercel.json` is required for a standard Next.js deployment.

### Render backend

Run the asset preparation script before deployment and include generated `backend/assets/`. Create a Render Web Service using `backend/render.yaml` with repository root `project/`; Dockerfile is `backend/Dockerfile`, Docker context is repository root, health check is `/ready`. The container listens on `0.0.0.0` and uses `PORT`. Set `CORS_ORIGINS` in the service environment. Equivalent Docker hosting can use the same image.

## Existing research commands

```powershell
python -m src.data.load
python -m src.models.train_findex_baselines
pytest -q
```

Training a model replaces an artifact only if the training script is explicitly run; deployment does not retrain models. Preserve raw datasets and review validation reports before regeneration.

## Security, privacy, and responsible use

- Individual requests are not stored and logs omit the request payload.
- The API exposes processed aggregate context, not raw microdata.
- Restrict CORS to actual frontend origins.
- Never commit credentials; environment settings belong in host configuration.
- No authentication or access-control layer is implemented.
- Predictions are preliminary, not calibrated for individual decisions, and not a credit score.

## Data attribution and known limitations

Sources include the World Bank Global Findex, World Development Indicators, Enterprise Surveys, IMF Financial Access Survey, Environmental Performance Index, and ND-GAIN. Review each provider's license, terms, and citation requirements before redistributing data or using it commercially. EPI is a 2026 snapshot; ND-GAIN and IMF FAS are annual country series with observation years retained; Enterprise Surveys currently provides aggregates only. Detailed counts, methodology, metrics, and project limitations are documented in [ABOUT.md](ABOUT.md) and `reports/`.

Git was not available during this engineering task. Install Git separately, initialize/version the repository, and review `.gitignore` before the first push. Never commit raw restricted survey data, generated secrets, or private environment files.
