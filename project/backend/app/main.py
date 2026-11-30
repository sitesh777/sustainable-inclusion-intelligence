from __future__ import annotations

import logging
import json
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send
from src.explain.drivers import ASSOCIATION_NOTE, explain_row
from src.index.country_index import COVERAGE_COLUMN, SCORE_COLUMN, compute_index, index_items, load_config
from src.index.country_frame import country_frame
from src.scoring.sii_score import business_sis, individual_sis
from src.scoring.sustainability_proxy import SUSTAINABILITY_PROXY
from src.runtime_integrity import sha256_runtime_asset
from src.models.findex_common import sha256_file

ROOT = Path(__file__).resolve().parents[2]
ASSET_ROOT = ROOT / "backend" / "assets"
MODEL_DIR = (ASSET_ROOT / "models" / "findex") if (ASSET_ROOT / "models" / "findex").exists() else ROOT / "models" / "findex"
DATA_DIR = (ASSET_ROOT / "data" / "processed") if (ASSET_ROOT / "data" / "processed").exists() else ROOT / "data" / "processed"
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("sii.api")
request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
MAX_REQUEST_BYTES = 64 * 1024

TARGETS = {
    "has_account": "Account ownership",
    "formal_savings": "Formal savings",
    "formal_borrowing": "Formal borrowing",
    "uses_digital_payment": "Digital payments",
}
# Every model metric is read from the generated metadata file; nothing is hard-coded
# here. The .sha256 sidecar makes accidental hand-editing fail loudly at startup.
METRICS_PATH = ASSET_ROOT / "model_metrics.json"
METRICS_HASH_PATH = ASSET_ROOT / "model_metrics.sha256"
EXPLANATION_REFERENCE_PATH = ASSET_ROOT / "explanation_reference.json"
EXPLANATION_REFERENCE_HASH_PATH = ASSET_ROOT / "explanation_reference.sha256"
FEATURES = ["age", "female", "educ", "inc_q", "emp_in", "urbanicity"]
ALLOWED = {"female": {1, 2}, "educ": {1, 2, 3}, "inc_q": {1, 2, 3, 4, 5}, "emp_in": {1, 2}, "urbanicity": {1, 2}}
SORT_CONFIG_PATH = ROOT / "frontend" / "src" / "lib" / "country-sort-fields.json"
SORT_CONFIG = json.loads(SORT_CONFIG_PATH.read_text(encoding="utf-8"))
DEFAULT_COUNTRY_SORT: str = SORT_CONFIG["default"]
COUNTRY_SORT_FIELDS: tuple[str, ...] = tuple(SORT_CONFIG["fields"])


class IndividualInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    age: int = Field(ge=15, le=100)
    female: int
    educ: int
    inc_q: int
    emp_in: int
    urbanicity: int

    @field_validator("female", "educ", "inc_q", "emp_in", "urbanicity")
    @classmethod
    def check_category(cls, value: int, info):
        if value not in ALLOWED[info.field_name]:
            raise ValueError(f"Invalid {info.field_name} category code")
        return value


class IndividualScore(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_access_probability: float = Field(ge=0, le=1)
    green_context_score: float = Field(ge=0, le=100)


class BusinessScore(BaseModel):
    model_config = ConfigDict(extra="forbid")
    credit_access_probability: float = Field(ge=0, le=1)
    resource_efficiency_score: float = Field(ge=0, le=100)
    green_context_score: float = Field(ge=0, le=100)


def _score_individual(p: float, green: float) -> dict[str, Any]:
    return individual_sis(p, green)


def _score_business(p: float, efficiency: float, green: float) -> dict[str, Any]:
    return business_sis(p, efficiency, green)


@lru_cache(maxsize=1)
def model_metadata() -> dict[str, Any]:
    """Load and verify generated model metadata, failing fast with a clear message."""
    if not METRICS_PATH.is_file() or not METRICS_HASH_PATH.is_file():
        raise RuntimeError(
            "Model metadata is missing. Expected backend/assets/model_metrics.json and "
            "backend/assets/model_metrics.sha256. Generate them with "
            "`python -m src.models.train_findex_baselines --seed 42`."
        )
    expected = METRICS_HASH_PATH.read_text(encoding="utf-8").strip()
    actual = sha256_runtime_asset(METRICS_PATH)
    if actual != expected:
        raise RuntimeError(
            f"Model metadata integrity check failed: {METRICS_PATH.name} hashes to {actual}, "
            f"but {METRICS_HASH_PATH.name} records {expected}. Regenerate the file instead of editing it."
        )
    metadata = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    records = metadata.get("models")
    if not isinstance(records, dict) or set(records) != set(TARGETS):
        raise RuntimeError("Model metadata does not describe exactly the four expected targets.")
    for target, record in records.items():
        missing = [key for key in ("artifact", "artifact_sha256", "metrics", "training_data", "decision_threshold") if key not in record]
        if missing:
            raise RuntimeError(f"Model metadata for {target} is missing {missing}.")
        artifact = MODEL_DIR / record["artifact"]
        if not artifact.is_file():
            raise FileNotFoundError(f"Model metadata references a missing artifact: {record['artifact']}")
        if sha256_file(artifact) != record["artifact_sha256"]:
            raise RuntimeError(
                f"Model artifact hash mismatch for {target}: {record['artifact']} does not match model_metrics.json."
            )
    return metadata


@lru_cache(maxsize=1)
def explanation_reference() -> dict[str, Any]:
    """Load and verify the generated explanation reference.

    The weighted training mean behind every driver is data, so it is generated
    by `python -m src.models.build_explanation_reference` and pinned to the
    artifact hash. A missing or edited file fails fast instead of producing
    silently wrong contributions.
    """
    if not EXPLANATION_REFERENCE_PATH.is_file() or not EXPLANATION_REFERENCE_HASH_PATH.is_file():
        raise RuntimeError(
            "Explanation reference is missing. Expected backend/assets/explanation_reference.json and "
            "backend/assets/explanation_reference.sha256. Generate them with "
            "`python -m src.models.build_explanation_reference`."
        )
    expected = EXPLANATION_REFERENCE_HASH_PATH.read_text(encoding="utf-8").strip()
    actual = sha256_runtime_asset(EXPLANATION_REFERENCE_PATH)
    if actual != expected:
        raise RuntimeError(
            f"Explanation reference integrity check failed: {EXPLANATION_REFERENCE_PATH.name} hashes to "
            f"{actual}, but {EXPLANATION_REFERENCE_HASH_PATH.name} records {expected}. Regenerate it."
        )
    reference = json.loads(EXPLANATION_REFERENCE_PATH.read_text(encoding="utf-8"))
    records = reference.get("targets")
    if not isinstance(records, dict) or set(records) != set(TARGETS):
        raise RuntimeError("Explanation reference does not describe exactly the four expected targets.")
    for target, record in records.items():
        artifact = model_metadata()["models"][target]
        if record.get("artifact") != artifact["artifact"]:
            raise RuntimeError(f"Explanation reference for {target} points at a different artifact.")
        if record.get("artifact_sha256") != artifact["artifact_sha256"]:
            raise RuntimeError(f"Explanation reference for {target} was built for a different artifact version.")
    return reference


@lru_cache(maxsize=1)
def models() -> dict[str, Any]:
    loaded = {}
    for target, record in model_metadata()["models"].items():
        path = MODEL_DIR / record["artifact"]
        model = joblib.load(path)
        if list(model.feature_names_in_) != FEATURES:
            raise ValueError(f"Unexpected feature schema in {path.name}")
        if list(model.classes_) != [0, 1]:
            raise ValueError(f"Unexpected target classes in {path.name}")
        loaded[target] = model
    return loaded


@lru_cache(maxsize=1)
def verify_runtime_manifest() -> dict[str, Any]:
    manifest_path = ASSET_ROOT / "manifest.json"
    if not manifest_path.is_file():
        return {"present": False, "verified_files": 0}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verified = 0
    for asset in manifest.get("assets", []):
        relative = Path(asset["path"])
        path = (ASSET_ROOT / relative).resolve()
        if not path.is_relative_to(ASSET_ROOT.resolve()) or not path.is_file():
            raise ValueError("Runtime asset manifest contains an invalid path")
        expected = asset.get("sha256")
        if expected:
            digest = sha256_runtime_asset(path)
            if digest != expected:
                raise ValueError(f"Runtime asset hash mismatch: {relative.name}")
            verified += 1
    return {"present": True, "verified_files": verified, "generated_at_utc": manifest.get("generated_at_utc")}


@lru_cache(maxsize=1)
def country_index_config() -> dict[str, Any]:
    return load_config()


@lru_cache(maxsize=1)
def country_index_meta() -> dict[str, Any]:
    _, meta = compute_index(country_frame(), country_index_config())
    return meta


@asynccontextmanager
async def lifespan(_: FastAPI):
    validate_startup_assets()
    yield


app = FastAPI(title="Sustainable Inclusion Intelligence API", version="1.0.0", description="Financial inclusion and country sustainability context API", lifespan=lifespan)
origins = [origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])


class RequestGuardMiddleware:
    """Bound request bodies and attach correlation/security headers without logging payloads."""

    def __init__(self, app: ASGIApp, max_body_bytes: int = MAX_REQUEST_BYTES):
        self.app = app
        self.max_body_bytes = max_body_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = uuid.uuid4().hex
        token = request_id_var.set(request_id)
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                request_id_var.reset(token)
                return
            body.extend(message.get("body", b""))
            if len(body) > self.max_body_bytes:
                payload = json.dumps({"detail": "Request body exceeds the 64 KiB limit", "request_id": request_id}).encode()
                headers = [(b"content-type", b"application/json"), (b"content-length", str(len(payload)).encode()), (b"x-request-id", request_id.encode()), (b"x-content-type-options", b"nosniff"), (b"x-frame-options", b"DENY"), (b"referrer-policy", b"no-referrer")]
                request_origin = dict(scope.get("headers", [])).get(b"origin", b"").decode("latin-1")
                if request_origin in origins:
                    headers.append((b"access-control-allow-origin", request_origin.encode("latin-1")))
                    headers.append((b"vary", b"Origin"))
                await send({"type": "http.response.start", "status": 413, "headers": headers})
                await send({"type": "http.response.body", "body": payload})
                request_id_var.reset(token)
                return
            if not message.get("more_body", False):
                break
        delivered = False

        async def replay_body() -> Message:
            nonlocal delivered
            if delivered:
                return {"type": "http.request", "body": b"", "more_body": False}
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        async def secured_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"].extend([
                    (b"x-request-id", request_id.encode()),
                    (b"x-content-type-options", b"nosniff"),
                    (b"x-frame-options", b"DENY"),
                    (b"referrer-policy", b"no-referrer"),
                    (b"cache-control", b"no-store"),
                ])
            await send(message)
        started = time.perf_counter()
        try:
            await self.app(scope, replay_body, secured_send)
        finally:
            logger.info(json.dumps({"event": "http_request", "request_id": request_id, "method": scope.get("method"), "path": scope.get("path"), "duration_ms": round((time.perf_counter() - started) * 1000, 2)}))
            request_id_var.reset(token)


app.add_middleware(RequestGuardMiddleware)


def validate_startup_assets():
    if os.getenv("SII_ENV", "development").lower() == "production" and not os.getenv("CORS_ORIGINS"):
        raise RuntimeError("CORS_ORIGINS must be configured in production")
    models()
    model_metadata()
    explanation_reference()
    frame = country_frame()
    if frame.empty or frame["iso3"].isna().any() or frame["iso3"].duplicated().any():
        raise RuntimeError("Country context failed integrity checks")
    if frame[SCORE_COLUMN].notna().sum() == 0:
        raise RuntimeError("Country index has no scored countries; check config/country_index.json")
    verify_runtime_manifest()


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled API exception request_id=%s", request_id_var.get())
    return JSONResponse(status_code=500, content={"detail": "Internal server error", "request_id": request_id_var.get()})


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "request_id": request_id_var.get()},
        headers=exc.headers,
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"detail": jsonable_encoder(exc.errors()), "request_id": request_id_var.get()},
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "sii-api"}


@app.get("/ready")
def ready():
    try:
        loaded = models()
        metadata = model_metadata()
        countries = country_frame()
        manifest = verify_runtime_manifest()
        return {
            "status": "ready",
            "models_loaded": len(loaded),
            "country_context_available": not countries.empty,
            "runtime_manifest": manifest,
            "model_metadata": {
                "generated_at_utc": metadata.get("generated_at_utc"),
                "seed": metadata.get("seed"),
                "targets": len(metadata["models"]),
            },
        }
    except Exception as exc:
        logger.exception("Readiness check failed")
        raise HTTPException(status_code=503, detail="Runtime assets are unavailable") from exc


@app.get("/api/v1/metadata")
def metadata():
    return {"name": "Sustainable Inclusion Intelligence", "version": "1.0.0", "model_status": "preliminary exploratory baselines; calibration evaluated but not adopted; independent external validation pending", "individual_reference": "Global Findex 2025 release, 2024 fieldwork", "country_context": {"epi": "EPI 2026 snapshot", "ndgain": "annual observations; latest available year per country", "imf_fas": "country-level aggregate; latest available year per country"}}


@app.get("/api/v1/models")
@app.get("/api/v1/models/metrics")
def model_metrics():
    metadata = model_metadata()
    records = metadata["models"]
    return {
        "models": [
            {
                "target": target,
                "name": record["label"],
                "metrics": record["metrics"],
                "training_data": record["training_data"],
                "evaluation": record["evaluation"],
                "status": (
                    "preliminary exploratory baseline; 5-fold country-grouped comparison applied the "
                    "documented promotion rule (see reports/model_comparison.md); calibration evaluated "
                    "but not adopted; independent external validation pending"
                ),
                "features": FEATURES,
                "threshold": record["decision_threshold"],
                "threshold_selection": record["threshold_selection"],
                "calibration": {key: record["calibration"][key] for key in ("method", "adopted")},
                "selection": record["selection"],
                "artifact": {"version": record["artifact_version"], "sha256": record["artifact_sha256"], "trained_at": record["trained_at"]},
            }
            for target, record in records.items()
        ],
        "metadata": {"generated_at_utc": metadata.get("generated_at_utc"), "seed": metadata.get("seed"), "promotion_rule": metadata.get("promotion_rule")},
    }


def _records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return frame.astype(object).where(pd.notna(frame), None).to_dict(orient="records")


@app.get("/api/v1/models/insights")
def model_insights():
    """Expose generated comparisons, coefficient importance and subgroup evidence."""
    reports = ROOT / "reports"
    cv = pd.read_csv(reports / "model_comparison_summary.csv")
    holdout = pd.read_csv(reports / "model_comparison_holdout.csv")
    importance = pd.read_csv(reports / "phase3_findex_top_features.csv")
    subgroup = pd.read_csv(reports / "production_validation" / "subgroup_descriptive_metrics.csv")
    pr_curve = pd.read_csv(reports / "model_threshold_pr_curve.csv")
    samples = pd.read_csv(reports / "phase3_findex_target_samples.csv").set_index("target")
    metadata = model_metadata()

    comparisons: list[dict[str, Any]] = []
    for target, model in metadata["models"].items():
        cv_row = cv[(cv.target == target) & (cv.candidate == "logistic_weighted")].iloc[0]
        holdout_row = holdout[(holdout.target == target) & (holdout.candidate == "logistic_weighted")].iloc[0]
        sample = samples.loc[target]
        comparisons.append({
            "target": target,
            "name": model["label"],
            "cv_pr_auc_mean": float(cv_row.pr_auc_mean),
            "cv_pr_auc_sd": float(cv_row.pr_auc_sd),
            "heldout_pr_auc": float(holdout_row.pr_auc),
            "heldout_brier": float(holdout_row.brier),
            "threshold": float(model["decision_threshold"]),
            "threshold_selection": model["threshold_selection"],
            "selection_decision": model["selection"]["decision"],
            "selection_reason": model["selection"]["reason"],
            "positive": int(sample.positive),
            "observations": int(sample.observations),
            "prevalence": float(sample.positive / sample.observations),
        })

    fairness_gaps = []
    for (target, dimension), groups in subgroup.groupby(["target", "dimension"], sort=True):
        fairness_gaps.append({
            "target": target,
            "dimension": dimension,
            "groups": int(len(groups)),
            "fpr_gap": float(groups.fpr.max() - groups.fpr.min()),
            "fpr_min_group": str(groups.loc[groups.fpr.idxmin(), "group"]),
            "fpr_max_group": str(groups.loc[groups.fpr.idxmax(), "group"]),
            "fnr_gap": float(groups.fnr.max() - groups.fnr.min()),
            "fnr_min_group": str(groups.loc[groups.fnr.idxmin(), "group"]),
            "fnr_max_group": str(groups.loc[groups.fnr.idxmax(), "group"]),
        })

    borrowing = next(row for row in comparisons if row["target"] == "formal_borrowing")
    lowest_pr = min(row["heldout_pr_auc"] for row in comparisons)
    borrowing["difficulty_statement"] = (
        f"Formal borrowing has the lowest held-out PR-AUC among the four targets "
        f"({borrowing['heldout_pr_auc']:.4f}; Brier {borrowing['heldout_brier']:.4f}). "
        f"Its development CV PR-AUC is {borrowing['cv_pr_auc_mean']:.4f} ± "
        f"{borrowing['cv_pr_auc_sd']:.4f}; selected threshold "
        f"{borrowing['threshold']:.4f}. Observed positive prevalence is "
        f"{borrowing['prevalence']:.2%} ({borrowing['positive']:,}/"
        f"{borrowing['observations']:,}). "
        + (
            "This is the lowest held-out PR-AUC among the four targets."
            if borrowing["heldout_pr_auc"] == lowest_pr
            else "This is not the lowest held-out PR-AUC among the four targets."
        )
    )
    return {
        "comparison": comparisons,
        "importance": _records(importance),
        "subgroups": _records(subgroup),
        "error_rate_gaps": fairness_gaps,
        "notes": {
            "promotion": "Decisions and reasons come from the generated promotion evaluation.",
            "threshold": "Thresholds are selected by weighted F1 on out-of-fold development predictions; holdout data were not used.",
            "subgroups": "Confidence intervals and subgroup metrics are generated descriptive evidence, not a fairness determination.",
            "pr_view": "The curve is a survey-weighted precision-recall calculation on the recorded country-disjoint holdout. The selected threshold was chosen from out-of-fold development predictions.",
        },
        "pr_curves": {
            target: _records(rows.sort_values("recall", ascending=True))
            for target, rows in pr_curve.groupby("target", sort=True)
        },
    }


@app.post("/api/v1/predictions/individual")
def predict(payload: IndividualInput):
    try:
        frame = pd.DataFrame([{key: getattr(payload, key) for key in FEATURES}], columns=FEATURES)
        return {"predictions": {key: {"label": TARGETS[key], "probability": float(models()[key].predict_proba(frame)[0, 1] if models()[key].classes_[1] == 1 else models()[key].predict_proba(frame)[0, 0])} for key in TARGETS}, "model_status": "preliminary baseline; probabilities are exploratory and not calibrated for decisions", "inputs_retained": False}
    except Exception as exc:
        logger.exception("Prediction failed")
        raise HTTPException(status_code=503, detail="Prediction service is temporarily unavailable") from exc


@app.post("/api/v1/explanations/individual")
def explain_individual(payload: IndividualInput):
    """Exact additive drivers for every target, reconciling with the model logit."""
    try:
        reference = explanation_reference()
        row = {key: getattr(payload, key) for key in FEATURES}
        loaded = models()
        explanations = {
            target: explain_row(loaded[target], reference["targets"][target], target, row)
            for target in TARGETS
        }
        differences = [abs(item["reconciliation"]["difference"]) for item in explanations.values()]
        return {
            "explanations": explanations,
            "method": (
                "logistic contributions: coefficient x (profile value - survey-weighted training mean), "
                "summed over the one-hot levels of each driver"
            ),
            "reconciliation_max_abs_difference": max(differences),
            "note": ASSOCIATION_NOTE,
            "reference": {
                "rows": {target: reference["targets"][target]["reference_rows"] for target in TARGETS},
                "countries": {target: reference["targets"][target]["reference_countries"] for target in TARGETS},
            },
            "inputs_retained": False,
        }
    except Exception as exc:
        logger.exception("Explanation failed")
        raise HTTPException(status_code=503, detail="Explanation service is temporarily unavailable") from exc


@app.post("/api/v1/scores/individual")
def individual_score(payload: IndividualScore):
    return _score_individual(payload.account_access_probability, payload.green_context_score)


@app.post("/api/v1/scores/business")
def business_score(payload: BusinessScore):
    return {
        **_score_business(payload.credit_access_probability, payload.resource_efficiency_score, payload.green_context_score),
        "scenario_only": True,
        "limitation": "No firm-level microdata or validated business model is available; inputs are manually supplied.",
        "proxy": SUSTAINABILITY_PROXY,
    }


@app.get("/api/v1/countries")
def countries(
    search: str = Query("", max_length=100),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
    sort: str = Query(DEFAULT_COUNTRY_SORT, json_schema_extra={"enum": list(COUNTRY_SORT_FIELDS)}),
):
    frame = country_frame()
    if search:
        mask = frame["country_name"].astype(str).str.contains(search, case=False, na=False, regex=False) | frame["iso3"].astype(str).str.contains(search, case=False, na=False, regex=False)
        frame = frame[mask]
    if sort not in COUNTRY_SORT_FIELDS or sort not in frame.columns:
        raise HTTPException(status_code=422, detail="Unsupported sort field")
    frame = frame.sort_values(sort, na_position="last")
    total = len(frame)
    return {"items": frame.iloc[offset:offset + limit].to_dict(orient="records"), "total": total, "limit": limit, "offset": offset}


@app.get("/api/v1/country-index")
def country_index():
    """Transparent sub-indices and composite with coverage and weight sensitivity."""
    meta = country_index_meta()
    frame = country_frame()
    return {
        **meta,
        "items": index_items(frame),
        "coverage": {
            "scored": int(frame[SCORE_COLUMN].notna().sum()),
            "partial_or_missing": int(frame[SCORE_COLUMN].isna().sum()),
            "financial_access_scored": int(frame["financial_access_index"].notna().sum()),
            "sustainability_scored": int(frame["sustainability_index"].notna().sum()),
        },
    }


@app.get("/api/v1/recommendations")
def recommendations():
    path = ROOT / "reports" / "fintech_playbook.json"
    if not path.is_file():
        raise HTTPException(
            status_code=503,
            detail="Generated playbook is unavailable; run scripts/build_fintech_playbook.py.",
        )
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/v1/countries/compare")
def compare_countries(iso3: list[str] = Query(..., min_length=2, max_length=5)):
    codes = [code.upper() for code in iso3]
    if len(set(codes)) != len(codes):
        raise HTTPException(status_code=400, detail="Country codes must be unique")
    frame = country_frame()
    result = frame[frame.iso3.isin(codes)]
    missing = sorted(set(codes) - set(result.iso3))
    if missing:
        raise HTTPException(status_code=404, detail=f"Unknown country code(s): {', '.join(missing)}")
    return {"items": result.to_dict(orient="records"), "vintages": {"epi": "2026 snapshot", "ndgain": "country-specific latest annual observation", "imf_fas": "country-specific latest available year"}}


@app.get("/api/v1/countries/{iso3}")
def country(iso3: str):
    frame = country_frame()
    rows = frame[frame.iso3 == iso3.upper()]
    if rows.empty:
        raise HTTPException(status_code=404, detail="Country not found")
    return {"country": rows.iloc[0].to_dict(), "source_notes": {"epi_score": "EPI 2026 snapshot; not an annual 2026 measurement", "vulnerability": "Higher values mean greater climate vulnerability", "readiness": "Higher values mean stronger adaptation readiness", "imf_fas": "Country-level aggregate; year is shown per country"}}


@app.get("/api/v1/dashboard/summary")
def dashboard_summary():
    frame = country_frame()
    return {"country_count": int(frame.iso3.nunique()), "epi_coverage": int(frame.epi_score.notna().sum()), "ndgain_coverage": int(frame.nd_gain.notna().sum()), "fas_coverage": int(frame.fas_year.notna().sum()), "models": len(TARGETS), "sources": ["Global Findex", "Environmental Performance Index", "ND-GAIN", "IMF Financial Access Survey"], "note": "Coverage counts reflect available processed context, not a common year or complete global coverage."}


@app.get("/api/v1/dashboard/trends")
def dashboard_trends():
    frame = country_frame()
    values = frame.dropna(subset=["epi_score", "nd_gain"])
    return {"items": values[["iso3", "country_name", "epi_score", "nd_gain", "vulnerability", "readiness"]].sort_values("epi_score", ascending=False).head(30).to_dict("records"), "note": "Cross-country snapshot comparison; EPI 2026 is a snapshot and ND-GAIN year varies by country."}


@app.get("/api/v1/data/sources")
def data_sources():
    return {"items": [
        {"name": "Global Findex 2025", "level": "individual survey microdata", "vintage": "2024 fieldwork", "path": "data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv", "used_for": "four preliminary inclusion classifiers"},
        {"name": "EPI", "level": "country snapshot", "vintage": "2026 release", "path": "data/processed/environmental_indices/epi_2026_country_scores.csv", "used_for": "provisional green-context proxy"},
        {"name": "ND-GAIN", "level": "country-year", "vintage": "1995–2024; integration extract 2010–2024", "path": "data/processed/environmental_indices/ndgain_country_year_2010_2024.csv", "used_for": "vulnerability and readiness context"},
        {"name": "IMF FAS", "level": "country-year aggregate", "vintage": "2010–2024", "path": "data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv", "used_for": "financial infrastructure and usage context"},
        {"name": "Enterprise Surveys", "level": "country survey aggregates", "vintage": "multiple country-specific survey years", "path": "data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv", "used_for": "aggregate business context only; no firm predictions"},
        {"name": "WDI", "level": "country-year", "vintage": "2010–2024", "path": "data/raw/wdi/wdi_country_year_2010_2024.csv", "used_for": "macro and digital context (not yet exposed in MVP endpoints)"},
    ]}


@app.get("/api/v1/data/quality")
def data_quality():
    frame = country_frame()
    return {"items": [{"dataset": "EPI 2026", "rows": int(frame.epi_score.notna().sum()), "missing_score": int(frame.epi_score.isna().sum()), "status": "processed country snapshot"}, {"dataset": "ND-GAIN latest per country", "rows": int(frame.nd_gain.notna().sum()), "missing_score": int(frame.nd_gain.isna().sum()), "status": "annual data retained with observation year"}, {"dataset": "IMF FAS latest available per country", "rows": int(frame.fas_year.notna().sum()), "missing_score": int(frame.fas_year.isna().sum()), "status": "country-level aggregate; year retained"}], "missing_values": "Missing observations remain null; no zero-fill or runtime imputation."}


@app.get("/api/v1/business/aggregate")
def business_aggregate(country: str = Query("", max_length=100), year: int | None = None, limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    path = ASSET_ROOT / "business_aggregate.csv"
    if not path.exists():
        path = ROOT / "data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv"
    if not path.exists():
        return {"items": [], "available": False, "total": 0, "limit": limit, "offset": offset, "level": "country-survey aggregates"}
    df = _business_frame()
    if country:
        df = df[df.cabr.str.contains(country.upper(), na=False, regex=False) | df.country.str.contains(country, case=False, na=False, regex=False)]
    if year is not None:
        df = df[df.year == year]
    total = len(df)
    records = json.loads(df.iloc[offset:offset + limit].to_json(orient="records"))
    return {"items": records, "available": True, "total": total, "limit": limit, "offset": offset, "level": "country-survey aggregates", "note": "No firm-level respondent records are available."}


@lru_cache(maxsize=1)
def _business_frame() -> pd.DataFrame:
    path = ASSET_ROOT / "business_aggregate.csv"
    if not path.exists():
        path = ROOT / "data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv"
    cols = ["country", "cabr", "year", "cut", "subcut", "indicator", "value", "N", "method", "sector_MS"]
    frame = pd.read_csv(path, usecols=cols, dtype={"cabr": "string"})
    year = pd.to_numeric(frame["year"], errors="coerce").astype("Int64").astype("string")
    source_country = frame["country"].astype("string")
    suffix_matches = source_country.str.slice(start=-4).eq(year).fillna(False)
    frame["country"] = source_country.where(~suffix_matches, source_country.str.slice(stop=-4))
    return frame[frame.indicator.isin(["fin14", "fin16", "fin23", "fin24", "fin21", "fin20", "fin12", "fin13", "in25", "in26", "bready_in9", "bready_in18", "in19", "in20", "in24"])]


@app.get("/api/v1/reports/download")
def download_report(kind: str = Query(..., pattern="^(models|quality|sources|countries)$")):
    if kind == "models":
        rows = [
            {
                "target": target,
                **record["metrics"],
                "decision_threshold": record["decision_threshold"],
                "selection": record["selection"]["decision"],
                "artifact_sha256": record["artifact_sha256"],
            }
            for target, record in model_metadata()["models"].items()
        ]
        filename = "model-performance.csv"
    elif kind == "quality":
        rows = data_quality()["items"]
        filename = "data-quality.csv"
    elif kind == "sources":
        rows = data_sources()["items"]
        filename = "source-inventory.csv"
    else:
        rows = country_frame().to_dict("records")
        filename = "country-context.csv"
    csv = pd.DataFrame(rows).to_csv(index=False)
    return Response(csv, media_type="text/csv", headers={"Content-Disposition": f"attachment; filename={filename}"})
