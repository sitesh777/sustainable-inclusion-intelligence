"""Prepare local globe assets (textures + ISO3 centroids).

Run once from `frontend/`:
    python scripts/prepare_globe_assets.py

Sources (downloaded at prepare time, never at runtime):
  Textures  - NASA Blue Marble / cloud composite and topology, via the
              three-globe example bundle (MIT) which redistributes NASA imagery.
              NASA Earth imagery is in the public domain.
  Centroids - Google DSPL canonical countries table (ISO-2 + lat/lng), joined to
              ISO-3 with pycountry so the frontend can key on our API's `iso3`.
"""

from __future__ import annotations

import csv
import json
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageOps

import pycountry

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public" / "globe"
GEO = ROOT / "src" / "lib" / "geo"
CENTROID_URL = (
    "https://raw.githubusercontent.com/google/dspl/master/samples/google/canonical/countries.csv"
)
TEXTURE_BASE = "https://unpkg.com/three-globe/example/"
THREE_GLOBE_IMG = ROOT / "node_modules" / "three-globe" / "example" / "img"
THREE_GLOBE_CLOUDS = ROOT / "node_modules" / "three-globe" / "example" / "clouds" / "clouds.png"


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    with urllib.request.urlopen(url, timeout=120) as response:
        destination.write_bytes(response.read())


def build_textures() -> None:
    PUBLIC.mkdir(parents=True, exist_ok=True)
    sources = {
        "earth-blue-marble.jpg": TEXTURE_BASE + "img/earth-blue-marble.jpg",
        "earth-topology.png": TEXTURE_BASE + "img/earth-topology.png",
        "earth-water.png": TEXTURE_BASE + "img/earth-water.png",
        "clouds.png": TEXTURE_BASE + "clouds/clouds.png",
    }
    raw = ROOT / ".globe-raw"
    for name, url in sources.items():
        target = raw / name
        if not target.exists():
            download(url, target)

    day = Image.open(raw / "earth-blue-marble.jpg").convert("RGB")
    day.resize((2048, 1024), Image.LANCZOS).save(
        PUBLIC / "earth-day-2k.jpg", quality=84, optimize=True, progressive=True
    )
    day.resize((1024, 512), Image.LANCZOS).save(
        PUBLIC / "earth-day-1k.jpg", quality=82, optimize=True, progressive=True
    )

    bump = Image.open(raw / "earth-topology.png").convert("L")
    bump.resize((1024, 512), Image.LANCZOS).save(PUBLIC / "earth-bump-1k.png", optimize=True)

    water = Image.open(raw / "earth-water.png").convert("L")
    water.resize((1024, 512), Image.LANCZOS).save(PUBLIC / "earth-water-1k.png", optimize=True)

    # The source has dark clouds on white; invert it for white clouds with transparent sky.
    clouds = Image.open(raw / "clouds.png").convert("RGBA")
    luminance = ImageOps.invert(clouds.convert("L"))
    luminance.resize((1024, 512), Image.LANCZOS).save(
        PUBLIC / "cloud-alpha-1k.png", optimize=True
    )
    white = Image.new("RGBA", clouds.size, (255, 255, 255, 0))
    white.putalpha(luminance)
    white.resize((1024, 512), Image.LANCZOS).save(PUBLIC / "clouds-1k.png", optimize=True)

    build_reference_textures()

    print("textures written to public/globe")


def build_reference_textures() -> None:
    """Bundle the local Blue Marble and Black Marble example maps at 4K/2K."""
    day_source = THREE_GLOBE_IMG / "earth-blue-marble.jpg"
    night_source = THREE_GLOBE_IMG / "earth-night.jpg"
    if not day_source.is_file() or not night_source.is_file():
        raise FileNotFoundError(
            "Expected three-globe example Earth textures after frontend dependencies are installed."
        )

    for source, name in ((day_source, "earth-day"), (night_source, "earth-night")):
        image = Image.open(source).convert("RGB")
        image = image.resize((4096, 2048), Image.LANCZOS)
        image.save(PUBLIC / f"{name}.jpg", quality=88, optimize=True, progressive=True)
        image.resize((2048, 1024), Image.LANCZOS).save(
            PUBLIC / f"{name}-2k.jpg", quality=88, optimize=True, progressive=True
        )

    if THREE_GLOBE_CLOUDS.is_file():
        clouds = Image.open(THREE_GLOBE_CLOUDS).convert("RGBA")
        clouds.resize((4096, 2048), Image.LANCZOS).save(
            PUBLIC / "clouds.png", optimize=True
        )
        clouds.resize((2048, 1024), Image.LANCZOS).save(
            PUBLIC / "clouds-2k.png", optimize=True
        )


def build_centroids() -> None:
    GEO.mkdir(parents=True, exist_ok=True)
    csv_path = ROOT / ".globe-raw" / "countries.csv"
    if not csv_path.exists():
        download(CENTROID_URL, csv_path)

    centroids: dict[str, dict[str, object]] = {}
    skipped: list[str] = []
    blank: list[str] = []
    with csv_path.open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            alpha2 = (row.get("country") or "").strip().upper()
            if not alpha2:
                continue
            record = pycountry.countries.get(alpha_2=alpha2)
            if record is None or not getattr(record, "alpha_3", None):
                skipped.append(alpha2)
                continue
            try:
                lat = float(row["latitude"])
                lng = float(row["longitude"])
            except (TypeError, ValueError):
                blank.append(record.alpha_3)
                continue
            centroids[record.alpha_3] = {
                "lat": round(lat, 4),
                "lng": round(lng, 4),
                "iso2": alpha2,
                "name": row.get("name") or getattr(record, "name", record.alpha_3),
            }

    (GEO / "country-centroids.json").write_text(
        json.dumps(dict(sorted(centroids.items())), separators=(",", ":")),
        encoding="utf-8",
    )
    print(f"centroids: {len(centroids)} ISO3 codes ({len(skipped)} unmatched: {skipped})")


if __name__ == "__main__":
    try:
        build_textures()
        build_centroids()
    except Exception as error:  # noqa: BLE001 - prepare script surfaces the real cause
        print(f"failed: {error}", file=sys.stderr)
        raise
