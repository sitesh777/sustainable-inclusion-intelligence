"""Load downloaded source files, standardize column names, and create QA reports.

IMPORTANT: files under data/raw are never modified. Standardized copies are written
under data/interim, with inventory, year/country coverage, and missingness reports
written under reports/.

Run from the repository root:
    python -m src.data.load
    python -m src.data.load --root /path/to/project
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd

LOGGER = logging.getLogger("sii.load")
SUPPORTED_SUFFIXES = {".csv", ".txt", ".xlsx", ".xls", ".dta", ".sav", ".parquet"}
COUNTRY_CANDIDATES = (
    "iso3", "iso3_code", "country_code", "economy_code", "country", "economy",
    "country_name", "economy_name", "countrycode", "economycode",
)
YEAR_CANDIDATES = (
    "year", "survey_year", "fieldwork_year", "economy_year", "time", "date",
    "interview_year", "fiscal_year", "survey_date",
)


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def ensure_directories(root: Path) -> None:
    for relative in ("data/raw", "data/interim", "data/processed", "reports"):
        (root / relative).mkdir(parents=True, exist_ok=True)


def normalize_column_name(column: Any) -> str:
    """Convert a source label to stable lower_snake_case without losing distinctions."""
    value = str(column).strip().lower()
    value = value.replace("%", " pct ").replace("&", " and ")
    value = re.sub(r"[\s\-/\\]+", "_", value)
    value = re.sub(r"[^a-z0-9_]+", "", value)
    value = re.sub(r"_+", "_", value).strip("_")
    return value or "unnamed_column"


def standardize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    normalized = [normalize_column_name(column) for column in result.columns]
    # Keep all columns if two labels normalize to the same name.
    seen: dict[str, int] = {}
    unique_names: list[str] = []
    for name in normalized:
        count = seen.get(name, 0)
        unique_names.append(name if count == 0 else f"{name}_{count + 1}")
        seen[name] = count + 1
    result.columns = unique_names
    return result


def _read_csv(path: Path, **options: Any) -> pd.DataFrame:
    last_error: ValueError | None = None
    options.setdefault("low_memory", False)
    for encoding in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return pd.read_csv(path, encoding=encoding, **options)
        except ValueError as exc:
            last_error = exc
    if last_error:
        raise last_error
    return pd.read_csv(path, low_memory=False)


def read_source_file(path: Path) -> dict[str, pd.DataFrame]:
    suffix = path.suffix.lower()
    if suffix in {".csv", ".txt"}:
        return {"data": _read_csv(path)}
    if suffix in {".xlsx", ".xls"}:
        sheets = pd.read_excel(path, sheet_name=None)
        return {str(sheet_name): frame for sheet_name, frame in sheets.items() if isinstance(frame, pd.DataFrame)}
    if suffix == ".dta":
        # Keep coded numeric values. Decode category/value labels later with the codebook.
        return {"data": pd.read_stata(path, convert_categoricals=False)}
    if suffix == ".sav":
        return {"data": pd.read_spss(path)}
    if suffix == ".parquet":
        return {"data": pd.read_parquet(path)}
    raise ValueError(f"Unsupported source extension: {suffix}")


def _safe_extract_zip(zip_path: Path, destination_dir: Path) -> list[Path]:
    """Extract a source archive to interim only; leave the original ZIP untouched."""
    extracted_files: list[Path] = []
    destination_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        for member in archive.infolist():
            if member.is_dir():
                continue
            target = (destination_dir / member.filename).resolve()
            try:
                target.relative_to(destination_dir.resolve())
            except ValueError as exc:
                raise ValueError(f"Unsafe path in ZIP archive: {member.filename}") from exc
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source_handle, target.open("wb") as target_handle:
                target_handle.write(source_handle.read())
            extracted_files.append(target)
    return extracted_files


def collect_source_files(root: Path) -> list[Path]:
    raw_dir = root / "data" / "raw"
    interim_extract_dir = root / "data" / "interim" / "_extracted_archives"
    files: list[Path] = []
    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() == ".zip":
            try:
                extracted = _safe_extract_zip(path, interim_extract_dir / path.stem)
                files.extend(file_path for file_path in extracted if file_path.suffix.lower() in SUPPORTED_SUFFIXES)
            except (zipfile.BadZipFile, OSError, ValueError) as exc:
                LOGGER.error("Could not extract %s: %s", path, exc)
        elif path.suffix.lower() in SUPPORTED_SUFFIXES:
            files.append(path)
    return files


def detect_country_column(frame: pd.DataFrame) -> str | None:
    columns = set(frame.columns)
    for candidate in COUNTRY_CANDIDATES:
        if candidate in columns:
            return candidate
    for column in frame.columns:
        if "country" in column or "economy" in column or column.endswith("iso3"):
            return column
    return None


def detect_year_column(frame: pd.DataFrame) -> str | None:
    columns = set(frame.columns)
    for candidate in YEAR_CANDIDATES:
        if candidate in columns:
            return candidate
    for column in frame.columns:
        if column.endswith("_year") or column.startswith("year_"):
            return column
    return None


def summarize_years(frame: pd.DataFrame, year_column: str | None, source_path: Path) -> tuple[int | None, int | None, int]:
    values: pd.Series | None = None
    if year_column is not None:
        series = frame[year_column]
        if pd.api.types.is_datetime64_any_dtype(series):
            values = series.dt.year
        else:
            years = pd.to_numeric(series.astype(str).str.extract(r"((?:19|20)\d{2})")[0], errors="coerce")
            if years.notna().any():
                values = years
    if values is not None and values.notna().any():
        year_values = sorted({int(value) for value in values.dropna().tolist()})
        return min(year_values), max(year_values), len(year_values)

    # Many country files have one wave and encode its year in the file name/path.
    candidates = re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", str(source_path))
    if candidates:
        years = sorted({int(value) for value in candidates})
        return min(years), max(years), len(years)
    return None, None, 0


def summarize_countries(frame: pd.DataFrame, country_column: str | None) -> tuple[int, str]:
    if country_column is None:
        return 0, ""
    values = frame[country_column].dropna().astype(str).str.strip()
    values = values[values.ne("")]
    unique = sorted(values.unique().tolist())
    # Store a compact preview for the report; full country lists are written to coverage.json.
    preview = "; ".join(unique[:12])
    if len(unique) > 12:
        preview += f"; ... (+{len(unique) - 12} more)"
    return len(unique), preview


def output_stem(path: Path, root: Path, sheet_name: str) -> tuple[Path, str]:
    try:
        relative = path.resolve().relative_to((root / "data" / "raw").resolve())
    except ValueError:
        # Extracted files are already in interim; keep their archive-derived parent.
        relative = Path("_extracted") / path.relative_to(root / "data" / "interim" / "_extracted_archives")
    source_parent = Path(*relative.parts[:-1])
    safe_sheet = normalize_column_name(sheet_name)
    filename = f"{path.stem}__{safe_sheet}_standardized.parquet"
    return root / "data" / "interim" / source_parent / filename, str(relative)


def process_file(path: Path, root: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    sheets = read_source_file(path)
    inventory: list[dict[str, Any]] = []
    missingness: list[dict[str, Any]] = []
    coverage: dict[str, Any] = {"source_file": str(path), "sheets": {}}

    for sheet_name, original_frame in sheets.items():
        frame = standardize_columns(original_frame)
        destination, relative_source = output_stem(path, root, sheet_name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            frame.to_parquet(destination, index=False)
        except (ImportError, ModuleNotFoundError):
            # Allow ingestion to run before optional parquet engines are installed.
            destination = destination.with_suffix(".csv")
            frame.to_csv(destination, index=False)
            LOGGER.warning("pyarrow/fastparquet unavailable; wrote standardized CSV instead: %s", destination)

        country_column = detect_country_column(frame)
        year_column = detect_year_column(frame)
        year_min, year_max, year_count = summarize_years(frame, year_column, path)
        country_count, country_preview = summarize_countries(frame, country_column)
        countries: list[str] = []
        if country_column:
            countries = sorted(
                frame[country_column].dropna().astype(str).str.strip().loc[lambda values: values.ne("")].unique().tolist()
            )

        total_missing = int(frame.isna().sum().sum())
        total_cells = int(frame.shape[0] * frame.shape[1])
        mean_missing_pct = round((total_missing / total_cells) * 100, 3) if total_cells else 0.0
        duplicate_rows = int(frame.duplicated().sum()) if not frame.empty else 0

        inventory.append(
            {
                "dataset_name": path.stem,
                "source_file": str(path),
                "source_relative_path": relative_source,
                "sheet": sheet_name,
                "standardized_file": str(destination),
                "rows": int(frame.shape[0]),
                "columns": int(frame.shape[1]),
                "year_column": year_column or "",
                "year_min": year_min,
                "year_max": year_max,
                "distinct_years": year_count,
                "country_column": country_column or "",
                "distinct_countries": country_count,
                "country_preview": country_preview,
                "mean_missing_pct": mean_missing_pct,
                "duplicate_rows": duplicate_rows,
            }
        )

        for column in frame.columns:
            missing_count = int(frame[column].isna().sum())
            missingness.append(
                {
                    "dataset_name": path.stem,
                    "source_file": str(path),
                    "sheet": sheet_name,
                    "column": column,
                    "dtype": str(frame[column].dtype),
                    "missing_count": missing_count,
                    "missing_pct": round((missing_count / len(frame)) * 100, 3) if len(frame) else 0.0,
                }
            )

        coverage["sheets"][sheet_name] = {
            "shape": [int(frame.shape[0]), int(frame.shape[1])],
            "year_column": year_column,
            "year_min": year_min,
            "year_max": year_max,
            "distinct_years": year_count,
            "country_column": country_column,
            "distinct_countries": country_count,
            "countries": countries,
            "missing_cells": total_missing,
            "mean_missing_pct": mean_missing_pct,
        }

    return inventory, missingness, coverage


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=project_root(), help="Project root (defaults to repository root).")
    parser.add_argument("--top-missing", type=int, default=15, help="Number of most-missing columns to print per dataset sheet.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    root = args.root.resolve()
    ensure_directories(root)
    source_files = collect_source_files(root)
    if not source_files:
        print("No supported source files found under data/raw.")
        print("Download or manually place source files there, then run this command again.")
        return 0

    all_inventory: list[dict[str, Any]] = []
    all_missingness: list[dict[str, Any]] = []
    all_coverage: list[dict[str, Any]] = []
    for path in source_files:
        try:
            LOGGER.info("Loading %s", path)
            inventory, missingness, coverage = process_file(path, root)
            all_inventory.extend(inventory)
            all_missingness.extend(missingness)
            all_coverage.append(coverage)
        except Exception as exc:
            LOGGER.exception("Failed to process %s", path)
            all_inventory.append(
                {
                    "dataset_name": path.stem,
                    "source_file": str(path),
                    "load_error": str(exc),
                }
            )

    inventory_df = pd.DataFrame(all_inventory)
    missingness_df = pd.DataFrame(all_missingness)
    inventory_path = root / "reports" / "data_inventory.csv"
    missingness_path = root / "reports" / "missingness_report.csv"
    coverage_path = root / "reports" / "coverage.json"
    inventory_df.to_csv(inventory_path, index=False)
    missingness_df.to_csv(missingness_path, index=False)
    coverage_path.write_text(json.dumps(all_coverage, indent=2, default=str), encoding="utf-8")

    print("\nDATA INVENTORY")
    printable_columns = [column for column in ("dataset_name", "rows", "columns", "year_min", "year_max", "distinct_countries", "mean_missing_pct", "load_error") if column in inventory_df.columns]
    print(inventory_df[printable_columns].to_string(index=False))

    if not missingness_df.empty:
        print("\nTOP MISSING COLUMNS BY DATASET")
        for (dataset_name, sheet), group in missingness_df.groupby(["dataset_name", "sheet"], dropna=False):
            top = group.sort_values("missing_pct", ascending=False).head(max(1, args.top_missing))
            print(f"\n{dataset_name} / {sheet}")
            print(top[["column", "dtype", "missing_count", "missing_pct"]].to_string(index=False))

    print("\nREPORTS WRITTEN")
    print(f" - {inventory_path}")
    print(f" - {missingness_path}")
    print(f" - {coverage_path}")
    print("\nRaw files remain untouched; standardized copies are under data/interim/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
