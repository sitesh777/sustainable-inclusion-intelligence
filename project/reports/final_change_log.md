# Final change log

## Application and QA changes

- `backend/app/main.py` — normalized business-country labels; included year, survey dimensions and pagination metadata; preserved missing values as null; expanded model validation metadata.
- `scripts/prepare_runtime_assets.py` — decoded Enterprise Surveys source correctly, normalized missing markers and retained source breakdown dimensions; regenerated runtime files/manifest only.
- `backend/tests/test_api.py` — regression coverage for business label/dimensions, unique sector-aware groups, missing values and empty filtered pagination.
- `frontend/src/app/individual/page.tsx` — preserved editable age text, validated before conversion and cleared stale outputs.
- `frontend/src/app/countries/page.tsx` — guarded stale search results, enabled keyboard selection and query preselection, constrained comparison size and hardened CSV output.
- `frontend/src/app/page.tsx` — made chart country links accessible and usable as drill-downs.
- `frontend/src/app/business/page.tsx` — request guards, null display, dimensions, totals and stable group keys.
- `frontend/src/app/scoring/page.tsx` — blank/finite/range validation and stale score reset.
- `frontend/src/app/models/page.tsx`, `frontend/src/app/about/page.tsx` — corrected methodological claims and removed dead document link.
- `frontend/src/components/shell.tsx`, `frontend/src/lib/api.ts`, related styles — removed misleading static health indicator, improved error translation and keyboard focus treatment.
- `frontend/package.json`, `frontend/package-lock.json` — added Playwright dev dependency and `qa:brave` script.
- `frontend/scripts/brave_qa.mjs` — headed Brave CDP route/workflow/export/responsive evidence runner; screenshot status text now reflects skipped captures truthfully.
- `frontend/scripts/capture_brave_responsive.mjs` — responsive capture utility was added but its scripted run stalled; retained screenshots came from separate successful browser sessions. Treat utility as unverified.

## Evidence reports added/updated

- Added `full_project_audit.md`, `code_quality_refactor_report.md`, `functional_test_matrix.csv`, `api_test_report.md`, `automated_test_report.md`, `brave_browser_test_report.md`, `security_review.md`, and this change log.
- Updated `production_readiness_report.md` with current engineering/browser verification and continuing production gates.
- Retained existing data provenance, phase signoff, model validation, risk register and prior production evidence reports.

No trained model, target definition, original source dataset, or scoring formula was removed or replaced. No migrations were required. Runtime assets were regenerated from existing source files and integrity hashes updated through the established preparation script. Playwright was the only intentional frontend dependency addition; no backend dependency was added for these changes.
