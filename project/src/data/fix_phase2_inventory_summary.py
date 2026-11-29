import pandas as pd
from pathlib import Path

inventory_path = Path("reports/phase2_data_inventory.csv")
catalog_path = Path("reports/phase2_source_catalog.md")

inventory = pd.read_csv(inventory_path)

# Normalize Windows paths.
inventory["collection"] = (
    inventory["collection"]
    .astype(str)
    .str.replace("\\", "/", regex=False)
)

raw_count = int(inventory["collection"].str.endswith("data/raw").sum())
processed_count = int(
    inventory["collection"].str.endswith("data/processed").sum()
)

# Save normalized inventory.
inventory.to_csv(inventory_path, index=False)

# Correct the source catalog.
catalog = catalog_path.read_text(encoding="utf-8")
lines = catalog.splitlines()

for i, line in enumerate(lines):
    if line.startswith("- Files in data/raw:"):
        lines[i] = f"- Files in data/raw: {raw_count}"
    elif line.startswith("- Files in data/processed:"):
        lines[i] = f"- Files in data/processed: {processed_count}"

catalog_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("========== CORRECTED INVENTORY COUNTS ==========")
print("Total files scanned:", len(inventory))
print("Raw files:", raw_count)
print("Processed files:", processed_count)
print("Required source files present:",
      int(pd.read_csv("reports/phase2_required_file_checklist.csv")["exists"].sum()),
      "of 12")
print("\nInventory and source catalog corrected.")
