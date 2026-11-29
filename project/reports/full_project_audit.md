# Full project audit

**Audit scope:** repository source and documentation review, local execution, automated checks, and headed Brave browser QA. **Review boundary:** this is an engineering audit; it is not independent financial model validation, a penetration test, legal review, or production authorization.

## Architecture and inspected inventory

- `frontend/`: Next.js App Router application, eight user routes, shared shell, charting, API client, styles, TypeScript configuration, lockfile, lint configuration, and the Brave QA runner.
- `backend/`: FastAPI application, route handlers, configuration, model and runtime-asset loading, scoring/business logic, and API integration tests.
- `src/`, `models/`, and `data/`: research/modeling and data-preparation code; four existing binary Findex model artifacts and their metadata; source datasets and derived runtime/context files. Raw datasets and trained models were not replaced. Runtime assets were regenerated from source using the existing preparation path.
- `scripts/`: preparation and validation utilities, including runtime asset generation and integrity-manifest handling.
- `tests/` and `backend/tests/`: scoring, data, model, readiness and API regression checks.
- `reports/`: source inventories, data quality and provenance evidence, phase signoffs, model methodology/evaluation, prior production engineering findings, validation evidence, and this QA package.
- Root/frontend/backend dependency manifests and lockfiles, Next/TypeScript/Biome configuration, and deployment configuration were reviewed. Docker execution was unavailable in this environment.

## Route and feature inventory

| Route | User-visible features exercised |
|---|---|
| `/` | Summary context, chart, country drill-down, model/data navigation, context CSV |
| `/individual` | Six-field individual assessment, validation, four model outputs, error state, JSON export |
| `/countries` | Search, keyboard country selection, detail panel, comparison selection/limit, two CSV exports, empty state |
| `/business` | Aggregate survey table, country/year filtering, missing values, empty state |
| `/scoring` | Individual/business scenario switch, formula boundary inputs, invalid/missing input messages |
| `/models` | Four model cards, governance text, chart tooltip, metrics CSV |
| `/data` | Source catalog/coverage/quality, quality and source CSV downloads |
| `/about` | Methodology, scope, safeguards, internal links |

Every route was loaded directly and refreshed. The QA runner exercised the documented critical workflows; this should not be interpreted as exhaustive verification of every possible control state or browser/assistive-technology combination.

## Defects found and corrected

- Enterprise Surveys source decoding failed on non-UTF-8 bytes; preparation now uses the source-compatible encoding, normalizes dot missing values, and carries the breakdown/method/sector dimensions so duplicate business indicator groups remain distinguishable.
- Business API labels exposed country names with a year suffix; response fields now separate the clean country display label and year and include pagination totals, dimensions, and null numeric values for missing observations.
- Business frontend had unstable duplicate row keys and displayed missing numeric values misleadingly; composite keys and explicit missing-value rendering address these cases.
- Country searches could resolve out of order; an active-request guard prevents stale results. Country selection is keyboard-operable and labeled. Dashboard chart links now initialize country selection through the query string.
- Country comparison exports needed safe CSV escaping/encoding and a hard five-country selection limit; these are implemented and exercised.
- Individual age input converted an empty field to zero, and prior outputs could remain visible after a failed/new request; string-backed form state, range validation, and stale-result clearing fix this behavior.
- Score forms could coerce blank fields into numeric zero and show stale scores; explicit finite/range validation and clearing now preserve missing-input semantics.
- Frontend model governance copy overstated what subgroup/calibration analysis demonstrated; copy now distinguishes descriptive subgroup analysis from fairness validation and states calibration was evaluated but not adopted.
- A dead `/ABOUT.md` link and a static green status indicator implying live service health were removed.
- API validation errors now produce readable client messages. API model status includes validation metadata and training data for the model governance view.

## Model, score, and data integrity

The four existing models load and their expected feature order and binary class labels are checked. Predictions remain exploratory probabilities; no loan decision, credit score, limit, rate, eligibility decision, or lending recommendation is produced. The documented individual SIS formula (0.70/0.30) and business scenario formula (0.35/0.45/0.20) remain unchanged. SIS weights remain heuristic and unvalidated. Missing data is represented as missing rather than silently converted to zero. Enterprise Surveys remain country-survey aggregates, and manual business SIS inputs remain illustrative scenarios.

## Verification summary

- Backend: 25 tests passed (`python -m pytest backend\tests tests -q`).
- Frontend: latest production build completed with Node 22.23.5; Biome lint and TypeScript checks passed after implementation fixes.
- Actual headed Brave: identity verified with `navigator.brave.isBrave() === true`; 8 routes, 30 functional checks passed, 12 responsive overflow checks passed; no unexpected console/page errors, failed requests, or HTTP responses in the final run. A separately injected prediction network failure was expected and handled in the UI.
- Dependency review: backend pinned requirements and frontend lockfile audit reported no known vulnerabilities at audit time.
- Runtime: FastAPI readiness and frontend production server were confirmed locally. Docker build/staging deployment were not run.

See `automated_test_report.md`, `api_test_report.md`, `brave_browser_test_report.md`, and `security_review.md` for scope and limits. Known open production gates are documented in `production_readiness_report.md`.
