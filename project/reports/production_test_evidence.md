# Production Hardening Test Evidence

Date: 2026-11-29 (local workspace run)

## Executed checks

| Check | Result | Evidence |
|---|---|---|
| Backend unit and API integration tests | PASS | `python -m pytest backend/tests tests -q`: **25 passed** (includes request validation, score properties, artifact feature/category checks, manifest/readiness, pagination, error paths and request guards). |
| Frontend lint | PASS | `npm run lint`: Biome checked 20 files, no findings. |
| Frontend production build and TypeScript | PASS | `npm run build`: Next.js production build compiled, TypeScript completed, all 9 routes statically generated. |
| Frontend dependency audit | PASS | `npm audit --audit-level=low`: **0 vulnerabilities**. |
| Backend dependency audit | PASS | `pip-audit -r backend/requirements.txt`: **No known vulnerabilities found**. |
| Live local HTTP smoke | PASS | Uvicorn on `127.0.0.1:8123`; all 12 GET routes checked plus prediction, individual score, business score and 4 report exports returned HTTP 200. Prediction response included all four targets. |
| Repeated country validation | PASS | Five fixed seeds (42–46); detailed split metrics in `reports/production_validation/repeated_country_validation.csv`. |
| Calibration assessment | PASS | Separate calibration countries and final test countries; sigmoid/isotonic not adopted because mean Brier worsened. |
| Country-cluster uncertainty | PASS | 200 country-cluster bootstrap replicates for primary seed; see confidence interval CSV. This is not official survey-design variance. |
| Subgroup/fairness assessment | FAIL | Descriptive subgroup sample/prevalence/error metrics with `n>=500` and sensitive feature ablations exist. Subgroup AUC/calibration uncertainty and independent fairness acceptance are incomplete; no fairness claim is made. |
| Python static lint | NOT APPLICABLE | No Python lint tool configured in the repository; no new linter was installed as a substitute. |
| Browser automation/mobile/console/accessibility | BLOCKED | Playwright/browser automation is not installed or available in the environment. |
| Docker image build/scan | BLOCKED | Docker CLI unavailable. |
| Staging deployment | BLOCKED | No deployment credentials or staging environment supplied. |
| Bounded local concurrency smoke | PASS | 20 parallel PowerShell HTTP requests to `/api/v1/dashboard/summary`; 0 request failures, 5.363 s wall time including job startup. Not a throughput/latency benchmark. |
| Load/performance capacity test | BLOCKED | No production-like deployment, representative load profile, or SLO; the local concurrency smoke is not a capacity claim. |

## HTTP endpoints exercised

GET `/health`, `/ready`, `/api/v1/metadata`, `/api/v1/models`, `/api/v1/dashboard/summary`, `/api/v1/dashboard/trends`, `/api/v1/data/sources`, `/api/v1/data/quality`, `/api/v1/countries`, `/api/v1/countries/IND`, `/api/v1/countries/compare`, `/api/v1/business/aggregate`; POST `/api/v1/predictions/individual`, `/api/v1/scores/individual`, `/api/v1/scores/business`; GET report downloads with kinds `models`, `quality`, `sources`, `countries`.

## Reproducibility

Run from `project/` using the project Python environment:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests tests -q
.\.venv\Scripts\pip-audit.exe -r backend\requirements.txt
```

Run frontend checks from `frontend/`:

```powershell
npm run build
npm audit --audit-level=low
```

The independent retrospective validation entry point is `scripts/run_production_model_validation.py`. It writes reports under `reports/production_validation/` and does not replace model artifacts.
