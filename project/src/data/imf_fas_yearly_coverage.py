import pandas as pd
from pathlib import Path

source = Path("reports/imf_fas_sii_candidate_panel_2010_2024.csv")
panel = pd.read_csv(source)

features = [
    "borrowers_households",
    "deposit_accounts_households",
    "depositors_households",
    "loan_accounts_households",
    "branches_per_100k_adults",
    "atms_per_100k_adults",
    "active_mobile_money_per_1000",
    "mobile_money_transactions_per_1000",
]

groups = {
    "household_usage": features[:4],
    "infrastructure": features[4:6],
    "digital_access": features[6:8],
    "all_eight": features,
}

required = ["COUNTRY", "year"] + features
missing = [col for col in required if col not in panel.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

if panel.duplicated(["COUNTRY", "year"]).any():
    raise ValueError("Duplicate country-year rows found in the saved panel.")

feature_rows = []
group_rows = []

for year in range(2010, 2025):
    yearly = panel[panel["year"] == year].copy()

    feature_record = {"year": year}

    for feature in features:
        feature_record[feature] = (
            yearly.loc[yearly[feature].notna(), "COUNTRY"].nunique()
        )

    feature_rows.append(feature_record)

    group_record = {"year": year}

    for group_name, group_features in groups.items():
        complete = yearly.dropna(subset=group_features)
        group_record[group_name + "_countries"] = (
            complete["COUNTRY"].nunique()
        )

    group_rows.append(group_record)

feature_coverage = pd.DataFrame(feature_rows)
group_coverage = pd.DataFrame(group_rows)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

feature_path = reports / "imf_fas_yearly_feature_coverage.csv"
group_path = reports / "imf_fas_yearly_group_coverage.csv"

feature_coverage.to_csv(feature_path, index=False)
group_coverage.to_csv(group_path, index=False)

print("\n========== YEARLY INDIVIDUAL FEATURE COVERAGE ==========")
print(feature_coverage.to_string(index=False))

print("\n========== YEARLY COMPLETE FEATURE GROUP COVERAGE ==========")
print(group_coverage.to_string(index=False))

print("\nSaved individual coverage:", feature_path)
print("Saved group coverage:", group_path)

print("\nIMF FAS YEARLY COVERAGE CHECK COMPLETED")
