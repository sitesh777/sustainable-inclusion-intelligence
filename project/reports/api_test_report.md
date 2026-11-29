# API test report

## Execution

Backend suite command: `python -m pytest backend\tests tests -q` — **25 passed**. The API was also exercised by the browser client against the local FastAPI service; `/ready` passed with the required runtime models/assets available.

## Endpoint coverage

| Endpoint group | Cases exercised | Result / limit |
|---|---|---|
| Readiness and health | Runtime readiness, model/asset availability and manifest integrity | PASS locally; does not prove deployment health |
| Dashboard/context | Summary and trends; country-context CSV | PASS through browser workflows; response and CSV headers checked |
| Countries | Search/filter, country detail, comparison/context exports, unknown/no-match behavior, pagination | PASS for exercised cases; supported country list comes from processed context |
| Individual predictions | Valid six-field input, invalid/out-of-range categories, missing values, four target outputs, simulated internal-network failure | PASS for exercised cases; simulated browser abort is not a server 500 test |
| Business aggregates | Country/year filters, empty result, null values and survey dimensions | PASS; country-level Enterprise Surveys aggregates only |
| SIS calculation | Individual and business boundaries, blank values, range validation/formula explanation | PASS; score methodology is heuristic/illustrative |
| Models and data catalog | Four model metadata cards, metrics export, data quality and source exports | PASS for browser exercised fields and CSV schemas |

## Response and safety observations

Regression tests verify that business records have normalized country labels, year and breakdown metadata, unique sector-aware grouping, and nulls for missing source values; empty filtered responses retain pagination totals. The API does not expose raw model files or arbitrary filesystem access through tested routes. Structured input validation errors are converted to readable client messages.

## Not fully covered

Not every route has a strict typed response model. No injected unexpected server-side exception/HTTP 500 test was performed for every endpoint. CORS behavior was inspected/configured but not tested from a deployed cross-origin origin. Authentication/authorization is not implemented. Operational limits, abuse controls, load behavior, and production TLS/gateway behavior require a deployment environment.
