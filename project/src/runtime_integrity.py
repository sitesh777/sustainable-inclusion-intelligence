"""Canonical hashing helpers for text and binary runtime assets."""
from __future__ import annotations

import hashlib
from pathlib import Path

TEXT_ASSET_SUFFIXES = frozenset({".csv", ".json"})


def canonical_text_bytes(content: bytes) -> bytes:
    """Return UTF-8 text with normalized LF endings and no leading BOM."""
    text = content.decode("utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def write_utf8_lf(path: Path, text: str) -> None:
    path.write_bytes(canonical_text_bytes(text.encode("utf-8")))


def sha256_runtime_asset(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        if path.suffix.lower() in TEXT_ASSET_SUFFIXES:
            digest.update(canonical_text_bytes(stream.read()))
        else:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()
