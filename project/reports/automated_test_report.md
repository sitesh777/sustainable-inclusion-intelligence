# Automated test report

## Results

| Check | Command / environment | Result |
|---|---|---|
| Backend tests | `python -m pytest backend\tests tests -q` (Python 3.13.17 virtualenv) | 25 passed |
| Frontend lint | `npm run lint` (frontend, Node 22.23.5) | Passed; Biome checks clean |
| Frontend types | `npx tsc --noEmit` | Passed |
| Production build | `npx --yes --package=node@22 node node_modules/next/dist/bin/next build` | Passed; Next 16.4.6 generated 9 routes |
| Brave browser E2E | `npx --yes --package=node@22 -c "node scripts/brave_qa.mjs"` with `SII_SKIP_SCREENSHOTS=1`, against actual headed Brave via CDP | 30 passed, 0 failed |
| Frontend dependency audit | `npm audit --audit-level=low` | 0 known vulnerabilities reported |
| Backend dependency audit | `.venv\Scripts\pip-audit.exe -r backend\requirements.txt` | No known vulnerabilities reported |
| Research/root dependency audit | `.venv\Scripts\pip-audit.exe -r requirements.txt` | No known vulnerabilities reported |

The production build was run under Node 22.23.5 because the installed system Node 20.18.0 does not satisfy the frontend's declared engine (`^22.13.0 || >=24`). Python virtualenv version was 3.13.17. Browser identity and results are in `browser_qa/brave_qa_results.json`.

## Browser E2E result groups

- 8 direct route loads, heading checks and refreshes.
- Navigation/back-forward, dashboard drill-down and context CSV.
- Individual assessment validation, expected simulated failure handling, four outputs and JSON download.
- Country search/detail, comparison limit and two exports, no-match empty state.
- Business aggregate filters/empty state; individual/business SIS range and missing input checks.
- Model cards, chart tooltip and metrics export; data catalog and quality/source exports; methodology link regression.
- 12 no-horizontal-overflow checks across dashboard/countries/individual/scoring at laptop, tablet and mobile widths.

## Failures and skips

Final suite: no failing checks. The deliberate prediction request abort is an expected negative-path scenario and is separately recorded, not counted as an unexpected network failure. Browser screenshot capture was skipped in the final fast E2E run; screenshots in the report folder are from genuine headed Brave sessions. The responsive screenshots were captured during an earlier dev-server session; responsive overflow assertions in the final run were against production frontend. Docker/staging, load tests, independent accessibility audit, full component suite, and test coverage measurement were not run. No coverage percentage is claimed.
