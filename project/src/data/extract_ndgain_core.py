import zipfile
from pathlib import Path
import pandas as pd

archive = Path(
    "data/raw/environmental_indices/nd_gain/"
    "NDGAIN_CountryIndex_2026.zip"
)

output = Path("data/raw/environmental_indices/nd_gain/core")
output.mkdir(parents=True, exist_ok=True)

selected = {
    "resources 2/gain/gain.csv": "gain.csv",
    "resources 2/vulnerability/vulnerability.csv": "vulnerability.csv",
    "resources 2/readiness/readiness.csv": "readiness.csv",
}

with zipfile.ZipFile(archive, "r") as z:
    available = set(z.namelist())

    for member, filename in selected.items():
        if member not in available:
            raise FileNotFoundError(
                f"Expected dataset missing from archive: {member}"
            )

        destination = output / filename
        destination.write_bytes(z.read(member))

        print(f"\nExtracted: {destination}")
        print(f"Size: {destination.stat().st_size:,} bytes")

        data = pd.read_csv(destination)

        print("Rows:", len(data))
        print("Columns:", len(data.columns))
        print("Column names:", data.columns.tolist())
        print("\nPreview:")
        print(data.head(3).to_string(index=False))

print("\nND-GAIN CORE EXTRACTION COMPLETED")
