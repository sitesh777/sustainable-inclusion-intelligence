import pandas as pd
from pathlib import Path

source = Path(
    "data/raw/imf_fas/"
    "dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv"
)

df = pd.read_csv(source, low_memory=False)

specs = {
    "borrowers_households": (
        "Borrowers",
        "Deposit-taking corporations, except the central bank",
        "Households",
        "Per 1,000 adults",
    ),
    "deposit_accounts_households": (
        "Deposit accounts",
        "Deposit-taking corporations, except the central bank",
        "Households",
        "Per 1,000 adults",
    ),
    "depositors_households": (
        "Depositors",
        "Deposit-taking corporations, except the central bank",
        "Households",
        "Per 1,000 adults",
    ),
    "loan_accounts_households": (
        "Loan accounts",
        "Deposit-taking corporations, except the central bank",
        "Households",
        "Per 1,000 adults",
    ),
    "branches_per_100k_adults": (
        "Branches excluding headquarters",
        "Deposit-taking corporations, except the central bank",
        "Not applicable",
        "Per 100,000 adults",
    ),
    "atms_per_100k_adults": (
        "Automated teller machines (ATMs)",
        "Not applicable",
        "Not applicable",
        "Per 100,000 adults",
    ),
    "active_mobile_money_per_1000": (
        "Active mobile money accounts",
        "Not applicable",
        "Not applicable",
        "Per 1,000 adults",
    ),
    "mobile_money_transactions_per_1000": (
        "Mobile money transactions (during the reference year)",
        "Not applicable",
        "Not applicable",
        "Per 1,000 adults",
    ),
}

year_cols = [str(y) for y in range(2010, 2025)]

details = []
summaries = []

for feature, (indicator, sector, counterparty, transformation) in specs.items():

    selected = df[
        (df["INDICATOR"] == indicator)
        & (df["SECTOR"] == sector)
        & (df["COUNTERPARTY_SECTOR"] == counterparty)
        & (df["TYPE_OF_TRANSFORMATION"] == transformation)
        & (df["UNIT"] == "Number")
        & (df["SEX"] == "Total")
        & (df["FREQUENCY"] == "Annual")
    ].copy()

    if selected.empty:
        print("WARNING: No original series found:", feature)
        continue

    long = selected.melt(
        id_vars=[
            "COUNTRY",
            "SERIES_CODE",
            "SECTOR",
            "COUNTERPARTY_SECTOR",
            "INDICATOR",
            "TYPE_OF_TRANSFORMATION",
            "SCALE",
            "UNIT",
        ],
        value_vars=year_cols,
        var_name="year",
        value_name="value",
    )

    long["year"] = long["year"].astype(int)
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long.dropna(subset=["value"]).copy()
    long["feature"] = feature

    if long.duplicated(["COUNTRY", "year"]).any():
        raise ValueError(
            f"Duplicate country-year values found for {feature}"
        )

    values = long["value"]

    summaries.append({
        "feature": feature,
        "observations": len(values),
        "countries": long["COUNTRY"].nunique(),
        "minimum": values.min(),
        "median": values.median(),
        "p95": values.quantile(0.95),
        "p99": values.quantile(0.99),
        "maximum": values.max(),
        "exact_zero_count": int((values == 0).sum()),
        "negative_count": int((values < 0).sum()),
    })

    # Preserve original IMF metadata for the five largest observations.
    top = long.nlargest(5, "value").copy()
    details.append(top)

summary = pd.DataFrame(summaries)

if not details:
    raise ValueError("No selected series were found.")

extremes = pd.concat(details, ignore_index=True)

report_dir = Path("reports")
report_dir.mkdir(parents=True, exist_ok=True)

summary_path = report_dir / "imf_fas_value_distribution_audit.csv"
extremes_path = report_dir / "imf_fas_value_extreme_audit.csv"

summary.to_csv(summary_path, index=False)
extremes.to_csv(extremes_path, index=False)

print("\n========== ORIGINAL IMF VALUE DISTRIBUTIONS ==========")
print(summary.round(3).to_string(index=False))

print("\n========== FIVE HIGHEST VALUES PER FEATURE ==========")

display_cols = [
    "feature",
    "COUNTRY",
    "year",
    "value",
    "SCALE",
    "SERIES_CODE",
]

print(
    extremes[display_cols]
    .sort_values(["feature", "value"], ascending=[True, False])
    .to_string(index=False)
)

print("\nSaved distribution audit:", summary_path)
print("Saved extreme-value audit:", extremes_path)

print("\nIMF FAS EXTREME VALUE AUDIT COMPLETED")
