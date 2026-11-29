from pathlib import Path

import pandas as pd

from src.data.load import normalize_column_name, standardize_columns, summarize_years, detect_country_column


def test_normalize_column_name_to_snake_case():
    assert normalize_column_name("GDP per capita (US$)") == "gdp_per_capita_us"


def test_standardize_columns_resolves_normalization_collisions():
    frame = pd.DataFrame([[1, 2]], columns=["Country Name", "country-name"])
    standardized = standardize_columns(frame)
    assert standardized.columns.tolist() == ["country_name", "country_name_2"]


def test_detect_country_column():
    frame = pd.DataFrame({"iso3": ["IND", "KEN"], "year": [2021, 2021]})
    assert detect_country_column(frame) == "iso3"


def test_summarize_years_from_column(tmp_path: Path):
    frame = pd.DataFrame({"survey_year": [2018, 2021, 2021]})
    assert summarize_years(frame, "survey_year", tmp_path / "dataset.csv") == (2018, 2021, 2)


def test_summarize_years_from_filename(tmp_path: Path):
    frame = pd.DataFrame({"value": [1, 2]})
    assert summarize_years(frame, None, tmp_path / "WBES_2022_data.dta") == (2022, 2022, 1)


def test_read_csv_retries_encoding_after_parser_utf8_error(tmp_path: Path, monkeypatch):
    from src.data import load

    source = tmp_path / "legacy.csv"
    source.write_bytes(b"name,value\nAndre\xf4,1\n")
    read_csv = pd.read_csv
    attempted_encodings = []

    def read_with_parser_error(path, *, low_memory, encoding):
        attempted_encodings.append(encoding)
        if encoding in ("utf-8-sig", "utf-8"):
            raise ValueError("Invalid UTF8 sequence")
        return read_csv(path, low_memory=low_memory, encoding=encoding)

    monkeypatch.setattr(load.pd, "read_csv", read_with_parser_error)

    frame = load._read_csv(source)

    assert attempted_encodings == ["utf-8-sig", "utf-8", "cp1252"]
    assert frame.iloc[0]["name"] == "Andreô"


def test_read_csv_accepts_reader_options_for_legacy_encoding(tmp_path: Path):
    from src.data.load import _read_csv

    source = tmp_path / "legacy.csv"
    source.write_bytes(b"name,value\nAndr\xe9\x8d,1\n")

    frame = _read_csv(
        source,
        usecols=["name", "value"],
        dtype={"value": "string"},
    )

    assert frame.to_dict("records") == [{"name": "André\x8d", "value": "1"}]


def test_process_file_writes_standardized_copy_and_does_not_change_raw(tmp_path: Path):
    from src.data.load import process_file

    raw_dir = tmp_path / "data" / "raw" / "wdi"
    raw_dir.mkdir(parents=True)
    source = raw_dir / "sample_2021.csv"
    source.write_text("Country Name,Country Code,Year,Metric\nIndia,IND,2021,12.5\n", encoding="utf-8")
    before = source.read_bytes()

    inventory, missingness, coverage = process_file(source, tmp_path)

    assert inventory[0]["rows"] == 1
    assert inventory[0]["columns"] == 4
    assert coverage["sheets"]["data"]["year_min"] == 2021
    assert source.read_bytes() == before
    standardized_path = Path(inventory[0]["standardized_file"])
    assert standardized_path.exists()
    standardized_frame = (
        pd.read_parquet(standardized_path)
        if standardized_path.suffix == ".parquet"
        else pd.read_csv(standardized_path)
    )
    assert standardized_frame.columns.tolist() == ["country_name", "country_code", "year", "metric"]


def test_download_manifest_root_from_nested_raw_destination(tmp_path: Path):
    from src.data.download import project_root_from_destination

    destination = tmp_path / "project" / "data" / "raw" / "global_findex" / "findex.csv"
    assert project_root_from_destination(destination) == tmp_path / "project"
