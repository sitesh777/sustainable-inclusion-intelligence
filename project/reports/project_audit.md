# SII Project Audit

**Audit date:** 2026-11-29  
**Scope:** repository source, frontend, existing research modules, model files, processed data, requirements, and deployment configuration.

## Initial findings

| Severity | Finding | Repair / disposition |
|---|---|---|
| Critical | Production UI was the generated Next.js starter screen; no API-connected workflow existed. | Replaced with responsive SII dashboard and functional individual, country, business, score, model, data, and methodology pages. |
| Critical | No FastAPI backend existed; root `app.py` was the Streamlit prototype. | Added separate `backend/app/main.py` API, schemas/validation, model loading, country/data/score/report routes and API tests. Replaced the root entry with an ASGI import and removed Streamlit from requirements. |
| High | The only documented setup described the Phase 2 data prototype and omitted current frontend/model capabilities. | Replaced root README and added a distinct engineering reference in ABOUT.md. |
| High | No deployment API configuration, health/readiness endpoints, CORS configuration, or backend container existed. | Added environment examples, Dockerfile, Render service descriptor, readiness checks, and local Compose API service. |
| High | Model artifact inference dependencies and feature order had not been checked in an API setting. | Loaded all four artifacts with scikit-learn 1.9.1 / Python 3.13.17; feature order matched `[age, female, educ, inc_q, emp_in, urbanicity]`. Added cached model loading and inference schema validation. |
| High | Enterprise Surveys aggregates could be misrepresented as firm-level data. | API/UI/docs repeatedly label country-survey aggregation and explicitly avoid firm-level prediction. Build script filters only relevant coded indicators. |
| High | Country indicators have different temporal vintages. | Country response carries EPI, ND-GAIN, and IMF FAS years/labels independently; no common-year claim. |
| Medium | Existing research requirements combined numerous modeling/data packages in one broad file. | Added a separate, pinned backend deployment dependency file. Removed the Streamlit dependency from the research requirements; research packages remain otherwise preserved. |
| Medium | No compact runtime asset packaging or hashes existed. | Added deterministic asset-copy/filter script and SHA-256 manifest. Raw sources remain unmodified. |
| Medium | No UI export workflow existed. | Added CSV downloads for source, quality, model metrics, and country context; individual assessment is downloadable JSON. PDF remains incomplete/roadmap. |
| Low | Frontend still used Next starter metadata, visual design and generic buttons. | Added product metadata, navigation, responsive design, meaningful links and live API-driven actions. |

## Existing validated work retained

- All four original `models/findex/*_logistic_baseline.joblib` files are preserved.
- Existing `src/data` ingestion, coverage, reconciliation, training, and scoring work remains in place.
- Raw datasets under `data/raw/` are not rewritten or deleted.
- Existing processed EPI, ND-GAIN, and IMF FAS files are used as the country runtime context.
- Preliminary model metrics are preserved as documented; no improved metrics are asserted.

## Data and model checks

- Installed environment inspected: Python 3.13.17, scikit-learn 1.9.1, pandas 3.1.1, NumPy 2.5.5, joblib 1.6.0, Node 20.18.0.
- All four pipeline artifacts loaded and showed the expected feature order.
- Source category values were inspected from the Findex 2025 data: female `[1,2]`, education `[1,2,3]`, income quintile `[1..5]`, employment `[1,2]`, urbanicity `[1,2]`, ages 15–100.
- API validates these numeric codes but user-facing code descriptions remain conservative where codebook text is not included in this repository in a machine-readable form.
- No subgroup fairness, calibration, temporal generalization or external-validation results were available; none were invented.

## Remaining limitations

- WDI and some listed data quality reports are not yet connected to runtime pages.
- Business indicator codebook labels require dictionary integration; current UI exposes source codes.
- PDF output, dedicated country comparison visualization, browser E2E, React Query caching, and frontend test suite remain incomplete.
- No authentication, database, rate limiting, or external deployment is implemented.
- Runtime build depends on local research source artifacts; the generated compact payload must be prepared and included for deployment.

## Verification status

- Backend and existing project tests: **23 passed**.
- Frontend TypeScript: `npx tsc --noEmit` **passed**.
- Frontend Biome: `npm run lint` **passed with no diagnostics**.
- Next production build: **passed**, all eight product routes statically generated.
- Live local smoke: backend `/ready`, 4-model prediction, country query/detail/compare, CSV report, CORS preflight, and all eight frontend routes returned successful responses.
- No Playwright/browser interaction test or external hosting deployment was performed.
