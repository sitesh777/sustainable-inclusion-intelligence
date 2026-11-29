# Real Brave browser test report

## Browser and launch

- Executable: `C:\Users\saura\AppData\Local\BraveSoftware\Brave-Browser\Application\brave.exe`
- Product version observed: 158.1.100.59; CDP browser engine: 158.0.8127.92.
- Brave was launched visibly/headed with a separate temporary profile at `C:\Users\saura\AppData\Local\Temp\SII_Brave_QA_Profile` and remote debugging on port 9222. The Playwright runner connected over CDP to that existing Brave process; it did not launch bundled Chromium.
- Browser API confirmed `navigator.brave.isBrave() === true`. Structured evidence: `browser_qa/brave_qa_results.json`.

## Results

- Frontend: `http://localhost:3000/`; backend: `http://localhost:8000/`.
- 8 routes visited directly, each heading checked and route refreshed.
- 30 named E2E checks passed, 0 failed. Workflows and exports are listed in `automated_test_report.md` and `functional_test_matrix.csv`.
- 12 responsive checks at 1280×800, 768×1024 and 390×844 across overview, countries, individual and scoring found no page-level horizontal overflow.
- Final run: `consoleErrors=[]`, `pageErrors=[]`, `failedRequests=[]`, `unexpectedResponses=[]`. Expected simulated prediction failure and navigation aborts are separately recorded in JSON.

## Screenshot evidence

`browser_qa/screenshots/` contains 20 actual Brave screenshots: all 8 routes at 1440×900, four laptop captures, four tablet captures and four mobile captures. Final E2E run deliberately skipped screenshot recapture; the desktop/laptop captures are from the headed production QA session and the tablet/mobile set is from an earlier headed dev-server session (one capture may show the development badge). Final production responsive assertions were run separately and passed. No screenshots were fabricated or edited.

CSV/JSON download evidence is under `browser_qa/downloads/` (7 files); the runner checked expected headers/rows and parsed the individual assessment JSON.

## Limits

This is functional visual QA, not a full WCAG audit, assistive-technology test, cross-browser matrix, load test, or production deployment test. Text contrast and touch-target dimensions were not measured systematically. The page-level overflow assertions do not prove every table/chart is comfortable at every viewport.
