"""Download publicly accessible project inputs into data/raw without modifying them.

Manual downloads are still required for Global Findex individual microdata,
World Bank Enterprise Surveys firm-level data, IMF FAS, and some environmental
archives because their portals require terms acceptance / registration / UI actions.

Run from the repository root:
    python -m src.data.download --all --start-year 2010 --end-year 2024
    python -m src.data.download --download-wdi --start-year 2010 --end-year 2024
    python -m src.data.download --download-findex-2025-aggregates
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests

LOGGER = logging.getLogger("sii.download")

# Official Global Findex 2025 country-level CSV linked from the World Bank page.
FINDEX_2025_COUNTRY_CSV_URL = (
    "https://thedocs.worldbank.org/en/doc/"
    "be6615202d1f08a25855c8ac2d615122-0050012025/related/"
    "GlobalFindexDatabase2025.csv"
)

# WDI identifiers. Codes are official World Bank Indicators API series IDs.
WDI_INDICATORS: dict[str, str] = {
    "gdp_per_capita_current_usd": "NY.GDP.PCAP.CD",
    "internet_users_pct_population": "IT.NET.USER.ZS",
    "mobile_subscriptions_per_100_people": "IT.CEL.SETS.P2",
    "renewable_energy_pct_final_consumption": "EG.FEC.RNEW.ZS",
    "co2e_emissions_ex_lulucf_t_per_capita": "EN.GHG.CO2.PC.CE.AR5",
    "energy_intensity_mj_per_2021_ppp_gdp": "EG.EGY.PRIM.PP.KD",
    "urban_population_pct": "SP.URB.TOTL.IN.ZS",
    "rural_population_pct": "SP.RUR.TOTL.ZS",
    "adult_literacy_rate_pct": "SE.ADT.LITR.ZS",
}

DEFAULT_TIMEOUT = (20, 120)


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def ensure_directories(root: Path) -> None:
    for relative in (
        "data/raw/global_findex",
        "data/raw/enterprise_surveys",
        "data/raw/wdi",
        "data/raw/imf_fas",
        "data/raw/environmental_indices/epi",
        "data/raw/environmental_indices/nd_gain",
        "data/interim",
        "data/processed",
        "reports",
    ):
        (root / relative).mkdir(parents=True, exist_ok=True)


def save_manifest_entry(root: Path, entry: dict[str, Any]) -> None:
    manifest_path = root / "reports" / "download_manifest.json"
    existing: list[dict[str, Any]] = []
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            LOGGER.warning("Could not parse existing manifest; starting a new one.")
    existing.append(entry)
    manifest_path.write_text(json.dumps(existing, indent=2), encoding="utf-8")


def download_file(url: str, destination: Path, source_name: str) -> Path:
    """Download a source file byte-for-byte to a new raw file."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        LOGGER.info("Already exists; leaving untouched: %s", destination)
        return destination

    LOGGER.info("Downloading %s", source_name)
    response = requests.get(url, stream=True, timeout=DEFAULT_TIMEOUT, headers={"User-Agent": "SII-hackathon-research/1.0"})
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "").lower()
    if "text/html" in content_type:
        raise RuntimeError(
            f"{source_name} returned an HTML page rather than a data file. "
            "Use the official portal manually and place the downloaded file in data/raw."
        )

    temp_path = destination.with_suffix(destination.suffix + ".part")
    total = 0
    try:
        with temp_path.open("wb") as file_handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    file_handle.write(chunk)
                    total += len(chunk)
        if total == 0:
            raise RuntimeError(f"Downloaded file is empty: {source_name}")
        temp_path.replace(destination)
    finally:
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)

    save_manifest_entry(
        project_root_from_destination(destination),
        {
            "source": source_name,
            "url": url,
            "local_path": str(destination),
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            "bytes": total,
            "content_type": content_type,
        },
    )
    LOGGER.info("Saved %s (%.2f MB)", destination, total / (1024 * 1024))
    return destination


def project_root_from_destination(destination: Path) -> Path:
    # Expected layout: <repo>/data/raw/<source_category>/<file>.
    return destination.resolve().parents[3]


def _fetch_wdi_with_wbgapi(start_year: int, end_year: int) -> pd.DataFrame:
    """Preferred WDI retrieval using wbgapi. Raises to allow REST fallback."""
    import wbgapi as wb  # type: ignore

    indicator_codes = list(WDI_INDICATORS.values())
    result = wb.data.DataFrame(
        indicator_codes,
        economy="all",
        time=range(start_year, end_year + 1),
        index=["economy", "time"],
        columns="series",
        labels=False,
        numericTimeKeys=True,
        skipBlanks=True,
        skipAggs=True,
    )
    result = result.reset_index()
    result.columns = [str(column).strip().lower() for column in result.columns]

    # wbgapi versions may name index columns differently. Normalize known forms.
    rename: dict[str, str] = {}
    for column in result.columns:
        if column in {"economy", "economycode", "country", "iso3"}:
            rename[column] = "iso3"
        elif column in {"time", "year", "date"}:
            rename[column] = "year"
    result = result.rename(columns=rename)

    if "iso3" not in result.columns or "year" not in result.columns:
        raise RuntimeError(f"Unexpected wbgapi dataframe shape/columns: {result.columns.tolist()}")

    reverse_codes = {code: name for name, code in WDI_INDICATORS.items()}
    result = result.rename(columns=reverse_codes)
    result["iso3"] = result["iso3"].astype(str).str.upper()
    result["year"] = pd.to_numeric(result["year"], errors="coerce").astype("Int64")
    result = result[~result["iso3"].isin({"WLD", "HIC", "LIC", "LMC", "UMC", "EAS", "SAS", "SSF", "ECS", "LCN", "MEA", "NAC"})]
    return result.sort_values(["iso3", "year"]).reset_index(drop=True)


def _fetch_wdi_with_rest(start_year: int, end_year: int) -> pd.DataFrame:
    """Reliable fallback using the public World Bank Indicators API v2."""
    rows: list[dict[str, Any]] = []
    session = requests.Session()
    for friendly_name, indicator_code in WDI_INDICATORS.items():
        url = f"https://api.worldbank.org/v2/country/all/indicator/{indicator_code}"
        params = {
            "format": "json",
            "date": f"{start_year}:{end_year}",
            "per_page": 20000,
            "page": 1,
        }
        LOGGER.info("Fetching WDI indicator %s (%s)", friendly_name, indicator_code)
        try:
            response = session.get(url, params=params, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            LOGGER.warning("Skipping WDI series %s due to retrieval error: %s", indicator_code, exc)
            continue
        if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
            LOGGER.warning("No values returned for WDI indicator %s", indicator_code)
            continue
        metadata, observations = payload[0], payload[1]
        for observation in observations:
            country = observation.get("country", {}) or {}
            region = country.get("region", {}) or {}
            iso3 = str(observation.get("countryiso3code", "")).upper()
            if not re.fullmatch(r"[A-Z]{3}", iso3):
                continue
            # World Bank aggregates normally have region.id == 'NA'; exclude them.
            if region.get("id") == "NA":
                continue
            year = pd.to_numeric(observation.get("date"), errors="coerce")
            rows.append(
                {
                    "iso3": iso3,
                    "country_name": country.get("value"),
                    "year": int(year) if pd.notna(year) else None,
                    friendly_name: observation.get("value"),
                }
            )
    if not rows:
        raise RuntimeError("World Bank API returned no WDI observations. Check connectivity and indicator IDs.")

    long_df = pd.DataFrame(rows)
    id_columns = ["iso3", "year"]
    if "country_name" in long_df.columns:
        country_names = long_df.groupby("iso3", as_index=False)["country_name"].first()
    else:
        country_names = pd.DataFrame(columns=["iso3", "country_name"])
    value_columns = list(WDI_INDICATORS.keys())
    for value_column in value_columns:
        if value_column not in long_df.columns:
            long_df[value_column] = pd.NA
    wide = long_df.groupby(id_columns, as_index=False)[value_columns].first()
    if not country_names.empty:
        wide = wide.merge(country_names, on="iso3", how="left")
    return wide.sort_values(["iso3", "year"]).reset_index(drop=True)


def download_wdi(root: Path, start_year: int, end_year: int) -> Path:
    destination = root / "data" / "raw" / "wdi" / f"wdi_country_year_{start_year}_{end_year}.csv"
    if destination.exists() and destination.stat().st_size > 0:
        LOGGER.info("WDI file already exists; preserving it: %s", destination)
        return destination

    try:
        LOGGER.info("Attempting WDI download via wbgapi.")
        wdi = _fetch_wdi_with_wbgapi(start_year, end_year)
        method = "wbgapi"
    except Exception as exc:  # fallback should keep data acquisition from blocking
        LOGGER.warning("wbgapi path failed (%s); using World Bank API v2 REST fallback.", exc)
        wdi = _fetch_wdi_with_rest(start_year, end_year)
        method = "World Bank Indicators API v2 REST fallback"

    # Add source codes to column-level metadata, not as transformations of raw sources.
    wdi.to_csv(destination, index=False)
    save_manifest_entry(
        root,
        {
            "source": "World Development Indicators",
            "url": "https://api.worldbank.org/v2/",
            "local_path": str(destination),
            "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            "retrieval_method": method,
            "indicator_codes": WDI_INDICATORS,
            "start_year": start_year,
            "end_year": end_year,
            "rows": int(wdi.shape[0]),
            "columns": int(wdi.shape[1]),
        },
    )
    LOGGER.info("Saved WDI with shape %s via %s", wdi.shape, method)
    return destination


def download_findex_2025_aggregates(root: Path) -> Path:
    destination = root / "data" / "raw" / "global_findex" / "global_findex_2025_country_aggregates.csv"
    return download_file(FINDEX_2025_COUNTRY_CSV_URL, destination, "Global Findex 2025 country-level CSV")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=project_root(), help="Project root (defaults to repository root).")
    parser.add_argument("--all", action="store_true", help="Download all sources that are publicly retrievable without portal login.")
    parser.add_argument("--download-wdi", action="store_true", help="Download WDI indicators using wbgapi, with official REST fallback.")
    parser.add_argument("--download-findex-2025-aggregates", action="store_true", help="Download official Global Findex 2025 country-level CSV.")
    parser.add_argument("--start-year", type=int, default=2010)
    parser.add_argument("--end-year", type=int, default=2024)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    root = args.root.resolve()
    ensure_directories(root)

    run_wdi = args.all or args.download_wdi
    run_findex = args.all or args.download_findex_2025_aggregates
    if not run_wdi and not run_findex:
        parser.print_help()
        print("\nNo download action selected. Use --all or one of the --download-* options.")
        return 0

    errors: list[str] = []
    if run_wdi:
        try:
            download_wdi(root, args.start_year, args.end_year)
        except Exception as exc:
            LOGGER.exception("WDI download failed")
            errors.append(f"WDI: {exc}")
    if run_findex:
        try:
            download_findex_2025_aggregates(root)
        except Exception as exc:
            LOGGER.exception("Findex aggregate download failed")
            errors.append(f"Global Findex 2025 aggregates: {exc}")

    if errors:
        print("\nSome downloads failed:")
        for error in errors:
            print(f" - {error}")
        print("Manual portal downloads can still be placed under data/raw; then run src.data.load.")
        return 1

    print("\nPublic-source downloads complete. Raw source files were not edited.")
    print(f"Project root: {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
