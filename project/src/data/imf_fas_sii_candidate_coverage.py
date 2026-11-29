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
records = []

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
        print("WARNING: No series found for", feature)
        continue

    long = selected.melt(
        id_vars=["COUNTRY", "SERIES_CODE"],
        value_vars=year_cols,
        var_name="year",
        value_name="value",
    )

    long["year"] = long["year"].astype(int)
    long["value"] = pd.to_numeric(long["value"], errors="coerce")
    long = long.dropna(subset=["value"])

    duplicate_count = long.duplicated(["COUNTRY", "year"]).sum()
    if duplicate_count:
        raise ValueError(
            f"{feature}: {duplicate_count} duplicate country-year records."
        )

    long["feature"] = feature
    records.append(long[["COUNTRY", "year", "feature", "value"]])

if not records:
    raise ValueError("No candidate IMF FAS observations were found.")

all_data = pd.concat(records, ignore_index=True)

coverage = (
    all_data.groupby("feature")
    .agg(
        countries=("COUNTRY", "nunique"),
        country_years=("year", "count"),
        first_year=("year", "min"),
        last_year=("year", "max"),
    )
    .reset_index()
    .sort_values("feature")
)

panel = all_data.pivot(
    index=["COUNTRY", "year"],
    columns="feature",
    values="value",
).reset_index()

groups = {
    "Household financial usage": [
        "borrowers_households",
        "deposit_accounts_households",
        "depositors_households",
        "loan_accounts_households",
    ],
    "Financial infrastructure": [
        "branches_per_100k_adults",
        "atms_per_100k_adults",
    ],
    "Digital financial access": [
        "active_mobile_money_per_1000",
        "mobile_money_transactions_per_1000",
    ],
}

print("\n========== INDIVIDUAL FEATURE COVERAGE ==========")
print(coverage.to_string(index=False))

print("\n========== COMPLETE COUNTRY-YEAR OVERLAP ==========")

for group_name, features in groups.items():
    available = [f for f in features if f in panel.columns]
    complete = panel.dropna(subset=available)

    print(f"\n{group_name}")
    print(f"Features available: {len(available)} of {len(features)}")
    print("Complete country-years:", len(complete))
    print("Countries:", complete["COUNTRY"].nunique())

    if not complete.empty:
        print(
            "Year range:",
            int(complete["year"].min()),
            "to",
            int(complete["year"].max()),
        )

all_features = list(specs.keys())
available_all = [f for f in all_features if f in panel.columns]
complete_all = panel.dropna(subset=available_all)

print("\n========== ALL EIGHT FEATURES ==========")
print("Available feature columns:", len(available_all))
print("Complete country-years:", len(complete_all))
print("Countries:", complete_all["COUNTRY"].nunique())

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

coverage_path = reports / "imf_fas_sii_candidate_feature_coverage.csv"
panel_path = reports / "imf_fas_sii_candidate_panel_2010_2024.csv"

coverage.to_csv(coverage_path, index=False)
panel.to_csv(panel_path, index=False)

print("\nSaved coverage:", coverage_path)
print("Saved panel:", panel_path)
print("\nIMF FAS SII CANDIDATE COVERAGE COMPLETED")
