"""Exercise every documented API route against a running local server."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:8000"
PROFILE = {"age": 35, "female": 1, "educ": 2, "inc_q": 3, "emp_in": 1, "urbanicity": 1}
CASES = [
    ("GET", "/health", None), ("GET", "/ready", None),
    ("GET", "/api/v1/metadata", None), ("GET", "/api/v1/models", None),
    ("GET", "/api/v1/models/metrics", None), ("GET", "/api/v1/models/insights", None),
    ("POST", "/api/v1/predictions/individual", PROFILE),
    ("POST", "/api/v1/explanations/individual", PROFILE),
    ("POST", "/api/v1/scores/individual", {"account_access_probability": .6, "green_context_score": 60}),
    ("POST", "/api/v1/scores/business", {"credit_access_probability": .6, "resource_efficiency_score": 70, "green_context_score": 60}),
    ("GET", "/api/v1/countries?limit=2&sort=sii_rank", None), ("GET", "/api/v1/country-index", None),
    ("GET", "/api/v1/recommendations", None),
    ("GET", "/api/v1/countries/compare?iso3=KOR&iso3=IND", None),
    ("GET", "/api/v1/countries/KOR", None),
    ("GET", "/api/v1/dashboard/summary", None), ("GET", "/api/v1/dashboard/trends", None),
    ("GET", "/api/v1/data/sources", None), ("GET", "/api/v1/data/quality", None),
    ("GET", "/api/v1/business/aggregate?country=IND&limit=2", None),
    ("GET", "/api/v1/reports/download?kind=countries", None),
]
KEYS = {
    "/health": ("status",), "/ready": ("models_loaded", "runtime_manifest"),
    "/api/v1/metadata": (), "/api/v1/models": ("models",),
    "/api/v1/models/metrics": ("models",), "/api/v1/models/insights": ("comparison", "importance"),
    "/api/v1/predictions/individual": ("predictions",),
    "/api/v1/explanations/individual": ("explanations",),
    "/api/v1/scores/individual": ("score",), "/api/v1/scores/business": ("score", "scenario_only"),
    "/api/v1/countries": ("items", "total"), "/api/v1/country-index": ("items", "coverage"),
    "/api/v1/recommendations": ("recommendations",), "/api/v1/countries/compare": ("items",),
    "/api/v1/countries/{iso3}": ("country",), "/api/v1/dashboard/summary": ("country_count",),
    "/api/v1/dashboard/trends": ("items",), "/api/v1/data/sources": ("items",),
    "/api/v1/data/quality": ("items",), "/api/v1/business/aggregate": ("items", "total"),
    "/api/v1/reports/download": (),
}


def request(method: str, path: str, body: dict | None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"} if data else {})
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            payload = response.read()
            return response.status, payload, (time.perf_counter() - started) * 1000
    except urllib.error.HTTPError as error:
        return error.code, error.read(), (time.perf_counter() - started) * 1000


def main() -> int:
    failures = 0
    with urllib.request.urlopen(BASE + "/openapi.json", timeout=10) as response:
        schema = json.load(response)
    operations = {
        (method.upper(), path)
        for path, verbs in schema["paths"].items()
        for method in verbs
        if method.lower() in {"get", "post"}
    }
    covered = set()
    print(f"{'METHOD':<7} {'PATH':<52} {'STATUS':>6} {'MS':>8}")
    print("-" * 77)
    for method, path, body in CASES:
        status, payload, elapsed = request(method, path, body)
        print(f"{method:<7} {path:<52} {status:>6} {elapsed:>7.1f}")
        if status != 200:
            failures += 1
            continue
        route = path.split("?", maxsplit=1)[0]
        schema_route = "/api/v1/countries/{iso3}" if route.startswith("/api/v1/countries/") and route != "/api/v1/countries/compare" else route
        covered.add((method, schema_route))
        if "reports/download" not in path:
            try:
                decoded = json.loads(payload)
                if not isinstance(decoded, dict):
                    failures += 1
                missing = set(KEYS.get(schema_route, ())) - set(decoded)
                if missing:
                    print(f"  missing response fields: {', '.join(sorted(missing))}")
                    failures += 1
            except (json.JSONDecodeError, UnicodeDecodeError):
                failures += 1
    for method, path in sorted(operations - covered):
        print(f"UNCOVERED {method:<7} {path}")
        failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
