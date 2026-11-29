# Code quality and refactor report

## Changes made

- Kept the existing Next.js + FastAPI architecture and extracted no replacement/mock application.
- Made input handling explicit in individual and SIS forms: retain raw strings while editing, validate before conversion, reject blank/non-finite/out-of-range values, and clear stale result state before a new request.
- Added stale-request protection to country and business data workflows; cleaned country/year presentation while preserving survey breakdown metadata.
- Improved API error message handling, pagination/empty response shape, missing-value representation, CSV quoting/UTF-8 encoding, and accessible keyboard/focus behavior.
- Updated model/methodology language to accurately characterize calibration, subgroup summaries, heuristic score weights, and aggregate business survey data.
- Added Playwright as a frontend development dependency and an actual Brave-over-CDP workflow runner that records structured results and downloads.
- Rebuilt runtime assets from their source inputs and verified their startup hash manifest. No model artifact, target definition, source dataset, or scoring formula was replaced.

## Readability and structure

Changes emphasize domain-specific API fields and user-facing wording, finite types at form/API boundaries, stable composite row keys, explicit empty/error states, and focused request guards rather than broad architectural rewrites. Relevant behavior is covered by added backend regression assertions and browser workflow checks. Existing code conventions and route/component boundaries were retained.

## Deferred work

- Introduce complete typed response schemas for every API route and a generated frontend client.
- Add broader unit/component tests and measured coverage; no coverage percentage is claimed.
- Split any remaining large route components only when accompanied by isolated tests and clear ownership boundaries.
- Add CI formatting/type/build/test gates and reproducible environment pinning for research dependencies.
- Add production identity, authorization, rate limiting, audit logging, secret management, TLS and operational observability through a reviewed deployment architecture.

No tests or assertions were removed or weakened. Formula values and model artifacts were preserved.
