# Production Engineering Audit

**Audit date:** 2026-11-29  
**Decision:** **NOT YET APPROVED FOR PRODUCTION FINANCIAL DECISIONING.**  
**Scope:** Local repository review, code changes, local automated tests, dependency audits, model validation, and HTTP smoke checks. No external deployment, penetration test, legal review, or independent model-risk certification was available.

## Architecture and interfaces

- The browser application is Next.js 16 / React 19 / TypeScript. The backend is FastAPI/Pydantic, with server-side model inference and score calculations. Data are not written to a database by the request flow.
- The API uses Pydantic request models with forbidden extra fields for predictions and scores. Category codes are checked against allowed source codes; age is limited to 15–100. Score requests enforce numeric ranges, including finite values through Pydantic validation.
- Country lists and business aggregates are paginated. Country search treats user text literally, limits search length, checks sortable columns, and rejects duplicate comparison codes. Runtime country identifiers are checked for missing/duplicate ISO3 keys at startup.
- Request bodies are capped at 64 KiB. Responses receive request IDs, `nosniff`, `DENY`, `no-referrer`, and `no-store` headers. Structured request logs include method, path, elapsed milliseconds, and request ID, but not request payloads. Generic unhandled errors return a sanitized message.
- API inputs have explicit Pydantic schemas. **Response objects do not yet have explicit Pydantic response models for every route.** Endpoint integration tests verify key shapes/statuses but do not replace complete generated OpenAPI response contracts. This is a release gap.
- Frontend score fields preserve empty text and validate finite range before POST. The shared client requires `NEXT_PUBLIC_API_URL` and retries GET once on a transient network/5xx failure; POST is not retried. Build-time configuration is public and must not contain secrets.

## Model/data checks

- All four existing joblib models load without modifying their artifacts. Their ordered features are `age, female, educ, inc_q, emp_in, urbanicity`; expected target classes are `[0, 1]`. Tests inspect the fitted one-hot category sets. The application input uses the same field names and order.
- Existing target definitions and source mappings are documented in the research model reports. The current artifacts use four binary Global Findex outcomes and survey weights in training/evaluation. Wave/codebook comparability, source licensing, and independent target-mapping review remain required before consequential use.
- Runtime asset manifest SHA-256 values are checked on startup when a manifest exists; model loading and country context integrity are checked. Generated assets have a manifest. The validation script runs shadow fits and does not overwrite deployed model files.
- Country context joins EPI snapshot, latest available ND-GAIN row, and latest available IMF FAS row by ISO3. Their vintages differ. Missing data remains null; it is not zero-filled. EPI is labeled a 2026 snapshot; ND-GAIN vulnerability/readiness direction is stated; IMF FAS is country-level aggregation.
- Business context uses Enterprise Surveys country-survey aggregates only. No firm-level prediction is produced; business SIS remains manually supplied scenario arithmetic.

## Model validation findings

The independent retrospective workflow used five country-grouped seeds, separate development/calibration/final country splits, sigmoid and isotonic calibration fitted only on calibration countries, a 200-replicate country-cluster bootstrap for the primary seed, subgroup summaries with minimum `n=500`, sensitive-feature ablations, and a 2021-release to 2025-release/2024-fieldwork temporal assessment. Full outputs are under `reports/production_validation/`.

Across repeated held-out country splits, mean ROC-AUC was approximately 0.751 account, 0.719 savings, 0.650 borrowing, and 0.717 digital payments. Average precision must be interpreted against the prevalence in each corresponding split. On average, sigmoid/isotonic recalibration did not improve Brier scores for the four outcomes; baseline outputs remain explicitly exploratory and no calibration was adopted. Temporal validation is not independent geographic validation; shared economies and codebook alignment remain limitations. Subgroup outputs are descriptive and do not establish fairness; AUC/calibration uncertainty and full intersectional fairness acceptance are incomplete. Sensitive attributes must not be used for operational decisions pending independent review.

## Security and operations

- Dependency checks: `pip-audit` reports no known vulnerabilities in the pinned backend requirements; `npm audit` reports zero vulnerabilities in the frontend lockfile.
- Implemented local controls do **not** include authentication/authorization, a role system, rate limiting, a WAF, TLS termination, external secret management, persistent audit-event storage, or abuse monitoring. These require a deployment gateway/identity provider and operational configuration; no custom password handling was added.
- The Render blueprint declares `SII_ENV=production` and leaves `CORS_ORIGINS` as a deployment secret/configuration value. The app fails startup if production CORS origins are not supplied. No production URL or staging credentials were available.
- Docker build/deployment was not verified because Docker is unavailable in the environment. Vercel deployment, browser automation, mobile rendering, and browser-console checks were also unavailable. `frontend` has no Playwright installation.
- Backup/restore and rollback procedures are documented as operational requirements, not executed evidence. No live labelled outcome stream exists, so model performance monitoring is a design requirement rather than a live capability.

## Scoring audit

The implementation matches the documented formulas: individual weights 0.70/0.30 and business weights 0.35/0.45/0.20. Boundary, range, monotonicity, component-direction, and reproducibility checks are automated. The weights have not been empirically validated; scores are experimental opportunity-priority scenarios, not lending decisions or measures of achieved inclusion.
