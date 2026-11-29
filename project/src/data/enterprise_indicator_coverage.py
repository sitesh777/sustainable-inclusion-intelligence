"""Summarize selected Enterprise Surveys indicator coverage."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .load import _read_csv, project_root

FINANCE_CODES = (
    "fin14", "fin23", "fin24", "fin16",
    "fin21", "fin20", "fin12", "fin13",
)
ENVIRONMENT_CODES = (
    "in25", "in26", "bready_in9",
    "bready_in18", "in19", "in20", "in24",
)
DATA_COLUMNS = (
    "country", "cabr", "year", "cut", "subcut",
    "indicator", "value", "N", "method",
)


def main() -> int:
    root = project_root()
    data_path = root / "data" / "raw" / "enterprise_surveys" / "aggregate" / "indicators_long_view_November_11_2024.csv"
    dictionary_path = root / "data" / "raw" / "enterprise_surveys" / "documentation" / "Indicator and Topic Names (1).xls"

    for path in (data_path, dictionary_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required Enterprise Surveys input not found: {path}")

    selected_codes = (*FINANCE_CODES, *ENVIRONMENT_CODES)
    print("\n========== LOADING SELECTED INDICATORS ==========")
    data = _read_csv(
        data_path,
        usecols=list(DATA_COLUMNS),
        dtype={"value": "string"},
    )
    dictionary = pd.read_excel(
        dictionary_path,
        sheet_name="Indicators",
        engine="xlrd",
    )

    data["indicator"] = data["indicator"].astype("string").str.strip()
    dictionary["FieldName"] = dictionary["FieldName"].astype("string").str.strip()
    description_map = dictionary.set_index("FieldName")["EnglishNameShort"].to_dict()

    filtered = data[data["indicator"].isin(selected_codes)].copy()
    filtered["numeric_value"] = pd.to_numeric(
        filtered["value"].str.replace(",", "", regex=False).replace(".", pd.NA),
        errors="coerce",
    )
    print("Selected indicator rows:", len(filtered))

    results: list[dict[str, object]] = []
    print("\n========== INDICATOR COVERAGE ==========")
    for code in selected_codes:
        group = filtered[filtered["indicator"] == code]
        if group.empty:
            print(f"\n{code}: NO OBSERVATIONS")
            continue

        row: dict[str, object] = {
            "indicator": code,
            "description": description_map.get(code),
            "rows": len(group),
            "countries": group["cabr"].nunique(),
            "first_year": group["year"].min(),
            "last_year": group["year"].max(),
            "valid_numeric_values": int(group["numeric_value"].notna().sum()),
            "missing_numeric_values": int(group["numeric_value"].isna().sum()),
            "minimum": group["numeric_value"].min(),
            "maximum": group["numeric_value"].max(),
        }
        results.append(row)

        print(
            f"\n{code}: {row['description']}\n"
            f"Rows: {row['rows']}; countries: {row['countries']}; "
            f"years: {row['first_year']}-{row['last_year']}\n"
            f"Numeric values: {row['valid_numeric_values']}; "
            f"missing/non-numeric: {row['missing_numeric_values']}\n"
            f"Minimum: {row['minimum']}; maximum: {row['maximum']}"
        )
        print("Cut categories:")
        print(group["cut"].value_counts(dropna=False).head(5).to_string())
        print("Subcut categories:")
        print(group["subcut"].value_counts(dropna=False).head(5).to_string())

    print("\n========== ALL / ALL EXAMPLES ==========")
    examples = filtered[
        filtered["cut"].eq("All") & filtered["subcut"].eq("All")
    ]
    print(
        examples[
            ["country", "cabr", "year", "indicator", "value", "numeric_value", "N"]
        ].head(20).to_string(index=False)
    )

    report = pd.DataFrame(results)
    output = root / "reports" / "enterprise_selected_indicator_coverage.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    report.to_csv(output, index=False)
    print("\n========== REPORT SAVED ==========")
    print(output)
    print("\nINDICATOR INSPECTION COMPLETED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
