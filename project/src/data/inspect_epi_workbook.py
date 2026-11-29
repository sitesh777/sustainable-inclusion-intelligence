import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/environmental_indices/epi/"
    "EPI_2026_Scores_Trends_Ranks.xlsx"
)

if not source.exists():
    raise FileNotFoundError(source)

print("Reading EPI workbook:", source)

try:
    workbook = pd.ExcelFile(source)
except ImportError as exc:
    raise ImportError(
        "An Excel reading engine is missing. "
        "We will install the required package."
    ) from exc

print("\n========== EPI WORKBOOK INVENTORY ==========")
print("Workbook sheets:", workbook.sheet_names)

report_lines = [
    "EPI 2026 WORKBOOK INVENTORY",
    f"Source file: {source}",
    f"Sheet names: {workbook.sheet_names}",
]

for sheet in workbook.sheet_names:
    data = pd.read_excel(
        workbook,
        sheet_name=sheet,
        header=None,
    )

    print(f"\n========== SHEET: {sheet} ==========")
    print("Rows:", data.shape[0])
    print("Columns:", data.shape[1])

    preview = data.iloc[:10, :12]
    preview_text = preview.to_string(index=False, header=False)

    print("\nFirst 10 rows (up to 12 columns):")
    print(preview_text.encode("ascii", errors="backslashreplace").decode("ascii"))

    report_lines.extend([
        "",
        f"SHEET: {sheet}",
        f"Rows: {data.shape[0]}",
        f"Columns: {data.shape[1]}",
        "Preview:",
        preview_text,
    ])

output = Path("reports")
output.mkdir(parents=True, exist_ok=True)

report_path = output / "epi_2026_workbook_inventory.txt"
report_path.write_text(
    "\n".join(report_lines),
    encoding="utf-8",
)

print("\nSaved inventory:", report_path)
print("\nEPI WORKBOOK INSPECTION COMPLETED")
