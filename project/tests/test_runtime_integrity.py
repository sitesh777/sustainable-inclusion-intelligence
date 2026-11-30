from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from backend.app import main as app_main
from scripts import prepare_runtime_assets
from src.runtime_integrity import (
    canonical_text_bytes,
    sha256_runtime_asset,
    write_utf8_lf,
)


@pytest.mark.parametrize(
    "content",
    [
        b'{"value":"caf\xc3\xa9"}\n',
        b'{"value":"caf\xc3\xa9"}\r\n',
        b'{"value":"caf\xc3\xa9"}\r',
    ],
)
def test_text_hashing_canonicalizes_supported_line_endings(tmp_path: Path, content: bytes):
    path = tmp_path / "asset.json"
    path.write_bytes(content)

    assert canonical_text_bytes(content) == '{"value":"café"}\n'.encode("utf-8")
    assert sha256_runtime_asset(path) == hashlib.sha256('{"value":"café"}\n'.encode("utf-8")).hexdigest()


def test_text_output_is_utf8_without_bom_and_uses_lf(tmp_path: Path):
    path = tmp_path / "generated.json"
    write_utf8_lf(path, '{"value":"café"}\r\n')

    assert path.read_bytes() == '{"value":"café"}\n'.encode("utf-8")


def test_binary_assets_keep_raw_byte_hashes(tmp_path: Path):
    path = tmp_path / "model.joblib"
    binary_content = b"\x00model\r\n\xff"
    path.write_bytes(binary_content)

    assert sha256_runtime_asset(path) == hashlib.sha256(binary_content).hexdigest()


def test_model_metadata_hash_accepts_crlf_and_rejects_mismatch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    metadata = tmp_path / "model_metrics.json"
    canonical = canonical_text_bytes(app_main.METRICS_PATH.read_bytes())
    metadata.write_bytes(canonical.replace(b"\n", b"\r\n"))
    sidecar = tmp_path / "model_metrics.sha256"
    sidecar.write_text(hashlib.sha256(canonical).hexdigest() + "\n", encoding="utf-8")
    monkeypatch.setattr(app_main, "METRICS_PATH", metadata)
    monkeypatch.setattr(app_main, "METRICS_HASH_PATH", sidecar)
    app_main.model_metadata.cache_clear()

    try:
        assert len(app_main.model_metadata()["models"]) == 4
        app_main.model_metadata.cache_clear()
        sidecar.write_text("0" * 64 + "\n", encoding="utf-8")
        with pytest.raises(RuntimeError, match="integrity check failed"):
            app_main.model_metadata()
    finally:
        app_main.model_metadata.cache_clear()


def test_explanation_reference_hash_accepts_crlf_and_rejects_mismatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    reference = tmp_path / "explanation_reference.json"
    canonical = canonical_text_bytes(app_main.EXPLANATION_REFERENCE_PATH.read_bytes())
    reference.write_bytes(canonical.replace(b"\n", b"\r\n"))
    sidecar = tmp_path / "explanation_reference.sha256"
    sidecar.write_text(hashlib.sha256(canonical).hexdigest() + "\n", encoding="utf-8")
    monkeypatch.setattr(app_main, "EXPLANATION_REFERENCE_PATH", reference)
    monkeypatch.setattr(app_main, "EXPLANATION_REFERENCE_HASH_PATH", sidecar)
    app_main.explanation_reference.cache_clear()

    try:
        assert len(app_main.explanation_reference()["targets"]) == 4
        app_main.explanation_reference.cache_clear()
        sidecar.write_text("0" * 64 + "\n", encoding="utf-8")
        with pytest.raises(RuntimeError, match="integrity check failed"):
            app_main.explanation_reference()
    finally:
        app_main.explanation_reference.cache_clear()


def test_real_model_and_explanation_metadata_integrity():
    assert len(app_main.model_metadata()["models"]) == 4
    assert len(app_main.explanation_reference()["targets"]) == 4
    assert app_main.sha256_runtime_asset(app_main.METRICS_PATH) == app_main.METRICS_HASH_PATH.read_text(encoding="utf-8").strip()
    assert app_main.sha256_runtime_asset(app_main.EXPLANATION_REFERENCE_PATH) == app_main.EXPLANATION_REFERENCE_HASH_PATH.read_text(encoding="utf-8").strip()


def test_runtime_manifest_canonicalizes_text_but_hashes_binary_raw(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "context.csv").write_bytes(b"country,value\r\nA,1\r")
    (assets / "metadata.json").write_bytes(b'{"ok":true}\r\n')
    binary = b"\x00model\r\n\xff"
    (assets / "model.joblib").write_bytes(binary)
    manifest = {
        "assets": [
            {"path": "context.csv", "sha256": hashlib.sha256(b"country,value\nA,1\n").hexdigest()},
            {"path": "metadata.json", "sha256": hashlib.sha256(b'{"ok":true}\n').hexdigest()},
            {"path": "model.joblib", "sha256": hashlib.sha256(binary).hexdigest()},
        ]
    }
    (assets / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(app_main, "ASSET_ROOT", assets)
    app_main.verify_runtime_manifest.cache_clear()

    try:
        assert app_main.verify_runtime_manifest()["verified_files"] == 3
        manifest["assets"][0]["sha256"] = "0" * 64
        (assets / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        app_main.verify_runtime_manifest.cache_clear()
        with pytest.raises(ValueError, match="Runtime asset hash mismatch"):
            app_main.verify_runtime_manifest()
    finally:
        app_main.verify_runtime_manifest.cache_clear()


def test_runtime_asset_preparation_is_reproducible(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = tmp_path / "project"
    asset_root = root / "backend" / "assets"
    metrics_source = root / "models" / "findex" / "model_metrics.json"
    explanation_source = root / "models" / "findex" / "explanation_reference.json"
    business_source = root / "data" / "raw" / "business.csv"
    metric_payload = {"generated_at_utc": "2026-01-02T03:04:05+00:00", "models": {}}
    explanation_payload = {"targets": {}}

    kept_paths = [
        "models/findex/has_account_logistic_baseline.joblib",
        "models/findex/formal_savings_logistic_baseline.joblib",
        "models/findex/formal_borrowing_logistic_baseline.joblib",
        "models/findex/uses_digital_payment_logistic_baseline.joblib",
        "data/processed/environmental_indices/epi_2026_country_scores.csv",
        "data/processed/environmental_indices/ndgain_country_year_2010_2024.csv",
        "data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv",
        "data/processed/global_findex/findex_country_aggregates.csv",
    ]
    keep = []
    for relative in kept_paths:
        source = root / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b"binary-model" if source.suffix == ".joblib" else b"name,value\r\nA,1\r")
        keep.append(source)
    metrics_source.parent.mkdir(parents=True, exist_ok=True)
    metrics_source.write_bytes(json.dumps(metric_payload, indent=2).replace("\n", "\r\n").encode("utf-8"))
    explanation_source.write_bytes(json.dumps(explanation_payload, indent=2).replace("\n", "\r\n").encode("utf-8"))
    business_source.parent.mkdir(parents=True, exist_ok=True)
    business_source.write_text(
        "country,cabr,year,cut,subcut,indicator,value,N,method,sector_MS\n"
        "Aland Islands,ALA,2020,all,all,fin14,1.5,10,method,sector\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(prepare_runtime_assets, "ROOT", root)
    monkeypatch.setattr(prepare_runtime_assets, "ASSETS", asset_root)
    monkeypatch.setattr(prepare_runtime_assets, "KEEP", keep)
    monkeypatch.setattr(prepare_runtime_assets, "MODEL_METADATA", metrics_source)
    monkeypatch.setattr(prepare_runtime_assets, "EXPLANATION_REFERENCE", explanation_source)
    monkeypatch.setattr(prepare_runtime_assets, "BUSINESS", business_source)

    prepare_runtime_assets.main()
    first = {p.relative_to(asset_root).as_posix(): p.read_bytes() for p in asset_root.rglob("*") if p.is_file()}
    prepare_runtime_assets.main()
    second = {p.relative_to(asset_root).as_posix(): p.read_bytes() for p in asset_root.rglob("*") if p.is_file()}

    assert first == second
    assert b"\r" not in first["model_metrics.json"]
    assert first["model_metrics.sha256"].decode().strip() == hashlib.sha256(first["model_metrics.json"]).hexdigest()
    assert b"\r" not in first["explanation_reference.json"]
    assert first["explanation_reference.sha256"].decode().strip() == hashlib.sha256(first["explanation_reference.json"]).hexdigest()
