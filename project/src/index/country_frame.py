"""The joined country context frame used by the API and the index build.

Kept out of `backend.app.main` so the index and playbook builders can use the
same join without importing the FastAPI application.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from src.index.country_index import compute_index, load_config

ROOT = Path(__file__).resolve().parents[2]
ASSET_ROOT = ROOT / "backend" / "assets"
DATA_DIR = (ASSET_ROOT / "data" / "processed") if (ASSET_ROOT / "data" / "processed").exists() else ROOT / "data" / "processed"

FAS_COLUMNS = [
    "borrowers_households",
    "deposit_accounts_households",
    "depositors_households",
    "loan_accounts_households",
    "branches_per_100k_adults",
    "atms_per_100k_adults",
    "active_mobile_money_per_1000",
    "mobile_money_transactions_per_1000",
]


def _country_codes(frame: pd.DataFrame) -> pd.DataFrame:
    normalized = frame.copy()
    normalized["iso3"] = normalized["iso3"].astype("string").str.strip().str.upper()
    return normalized


def _latest_observed(series: pd.DataFrame, field: str) -> pd.DataFrame:
    """Keep each IMF series' latest non-missing value and its own vintage."""
    observed = series.dropna(subset=[field]).sort_values("year")
    latest = observed.groupby("iso3", as_index=False).tail(1)
    return latest[["iso3", "year", field]].rename(columns={"year": f"{field}_year"})


@lru_cache(maxsize=1)
def country_frame() -> pd.DataFrame:
    """EPI + ND-GAIN + IMF FAS + Findex aggregates, inner-free outer join.

    Nothing is imputed: a country simply carries the columns its sources
    observe. The index columns are appended by `compute_index`.
    """
    epi = pd.read_csv(DATA_DIR / "environmental_indices/epi_2026_country_scores.csv")
    nd = pd.read_csv(DATA_DIR / "environmental_indices/ndgain_country_year_2010_2024.csv")
    fas = pd.read_csv(DATA_DIR / "imf_fas/imf_fas_sii_country_year_2010_2024.csv")
    epi = _country_codes(epi).rename(columns={"EPI.new": "epi_score"})[
        ["iso3", "country_name", "epi_score", "HLT.new", "ECO.new", "PCC.new", "WMG.new", "WRS.new", "AGR.new", "AIR.new"]
    ]
    nd = _country_codes(nd).sort_values("year").groupby("iso3", as_index=False).tail(1).rename(columns={"year": "ndgain_year"})
    fas = _country_codes(fas)
    fas_latest_year = fas.sort_values("year").groupby("iso3", as_index=False).tail(1)[["iso3", "year"]].rename(columns={"year": "fas_year"})
    result = epi.merge(nd[["iso3", "ndgain_year", "nd_gain", "vulnerability", "readiness"]], on="iso3", how="outer")
    result = result.merge(fas_latest_year, on="iso3", how="outer")
    for field in FAS_COLUMNS:
        result = result.merge(_latest_observed(fas[["iso3", "year", field]], field), on="iso3", how="outer")

    findex_path = DATA_DIR / "global_findex" / "findex_country_aggregates.csv"
    if not findex_path.is_file():
        findex_path = ROOT / "data" / "processed" / "global_findex" / "findex_country_aggregates.csv"
    findex_columns = [
        "iso3",
        "findex_year",
        "sample_rows",
        "account_ownership_pct",
        "account_ownership_observed_n",
        "digital_payment_pct",
        "digital_payment_observed_n",
    ]
    findex = _country_codes(pd.read_csv(findex_path)) if findex_path.is_file() else pd.DataFrame(columns=findex_columns)
    result = result.merge(findex[findex_columns], on="iso3", how="outer")

    if "country_name" not in result:
        result["country_name"] = result["iso3"]
    result["country_name"] = result["country_name"].fillna(result["iso3"])

    indexed, _ = compute_index(result, load_config())
    return indexed.astype(object).where(pd.notna(indexed), None)
