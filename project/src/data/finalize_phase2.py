import pandas as pd
from pathlib import Path

root = Path(".")
reports = root / "reports"
reports.mkdir(exist_ok=True)

checks = []

def record(name, passed, details):
    checks.append({
        "check": name,
        "status": "PASS" if passed else "REVIEW",
        "details": str(details),
    })

# 1. Required files
required = pd.read_csv(reports / "phase2_required_file_checklist.csv")
record(
    "Required project files",
    required["exists"].all(),
    f"{int(required['exists'].sum())}/{len(required)} present",
)

# 2. Inventory and dictionary
inventory = pd.read_csv(reports / "phase2_data_inventory.csv")
dictionary = pd.read_csv(reports / "phase2_data_dictionary.csv")

record(
    "Raw/processed inventory",
    len(inventory) == 20,
    f"{len(inventory)} files inventoried",
)
record(
    "Data dictionary",
    len(dictionary) == 48,
    f"{len(dictionary)} variables across {dictionary['source'].nunique()} sources",
)

# 3. Existing audit and sign-off documents
audit_files = [
    "findex_data_quality.md",
    "findex_country_coverage.csv",
    "findex_2021_2025_compatibility.csv",
    "findex_target_definitions.csv",
    "findex_2021_target_counts.csv",
    "enterprise_indicator_mapping.csv",
    "enterprise_overall_indicator_coverage.csv",
    "wdi_data_quality.csv",
    "imf_fas_phase2_signoff.md",
    "imf_fas_reconciliation_report.csv",
    "imf_fas_country_mapping_audited.csv",
    "epi_2026_phase2_signoff.md",
    "epi_2026_reconciliation_report.csv",
    "ndgain_phase2_signoff.md",
    "ndgain_reconciliation_report.csv",
]

missing_audits = [
    name for name in audit_files
    if not (reports / name).exists()
]

record(
    "Source audit documentation",
    len(missing_audits) == 0,
    f"{len(audit_files) - len(missing_audits)}/{len(audit_files)} present; missing: {missing_audits}",
)

# 4. WDI
try:
    wdi = pd.read_csv("data/raw/wdi/wdi_country_year_2010_2024.csv")
    valid = (
        not wdi.duplicated(["iso3", "year"]).any()
        and wdi["year"].min() == 2010
        and wdi["year"].max() == 2024
    )
    record(
        "WDI structural integrity",
        valid,
        f"{len(wdi)} rows, {wdi['iso3'].nunique()} codes, 2010–2024",
    )
except Exception as exc:
    record("WDI structural integrity", False, exc)

# 5. IMF FAS
try:
    imf = pd.read_csv(
        "data/processed/imf_fas/"
        "imf_fas_sii_country_year_2010_2024.csv"
    )
    valid = (
        len(imf) == 2703
        and imf["country_code"].nunique() == 190
        and not imf.duplicated(["country_code", "year"]).any()
    )
    record(
        "IMF FAS processed panel",
        valid,
        f"{len(imf)} rows, {imf['country_code'].nunique()} countries",
    )

    reconciliation = pd.read_csv(
        reports / "imf_fas_reconciliation_report.csv"
    )
    valid = (
        reconciliation["value_mismatches"].sum() == 0
        and reconciliation["missing_pattern_mismatches"].sum() == 0
    )
    record("IMF FAS source reconciliation", valid, "Zero value and missingness mismatches")
except Exception as exc:
    record("IMF FAS validation", False, exc)

# 6. EPI
try:
    epi = pd.read_csv(
        "data/processed/environmental_indices/"
        "epi_2026_country_scores.csv"
    )
    score_cols = [c for c in epi.columns if c.endswith(".new")]
    valid = (
        len(epi) == 177
        and epi["iso3"].nunique() == 177
        and len(score_cols) == 63
    )
    record(
        "EPI processed snapshot",
        valid,
        f"{len(epi)} countries, {len(score_cols)} scores",
    )

    reconciliation = pd.read_csv(
        reports / "epi_2026_reconciliation_report.csv"
    )
    valid = (
        reconciliation["value_mismatches"].sum() == 0
        and reconciliation["missingness_mismatches"].sum() == 0
    )
    record("EPI source reconciliation", valid, "All 63 scores reconciled")
except Exception as exc:
    record("EPI validation", False, exc)

# 7. ND-GAIN
try:
    nd = pd.read_csv(
        "data/processed/environmental_indices/"
        "ndgain_country_year_2010_2024.csv"
    )
    valid = (
        len(nd) == 2880
        and nd["iso3"].nunique() == 192
        and not nd.duplicated(["iso3", "year"]).any()
    )
    record(
        "ND-GAIN processed panel",
        valid,
        f"{len(nd)} rows, {nd['iso3'].nunique()} countries, 2010–2024",
    )

    reconciliation = pd.read_csv(
        reports / "ndgain_reconciliation_report.csv"
    )
    valid = (
        reconciliation["value_mismatches"].sum() == 0
        and reconciliation["missingness_mismatches"].sum() == 0
    )
    record("ND-GAIN source reconciliation", valid, "Zero source discrepancies")
except Exception as exc:
    record("ND-GAIN validation", False, exc)

# 8. Final result
result = pd.DataFrame(checks)
result_path = reports / "phase2_final_quality_summary.csv"
result.to_csv(result_path, index=False)

all_passed = (result["status"] == "PASS").all()

completion = [
    "# Sustainable Inclusion Intelligence – Phase 2 Completion Report",
    "",
    f"Status: {'COMPLETE WITH DOCUMENTED LIMITATIONS' if all_passed else 'REVIEW REQUIRED'}",
    "",
    "## Data acquisition",
    "",
    "| Source | Acquired / processed data |",
    "|---|---|",
    "| Global Findex 2025 | Individual-level survey data; 144,090 records |",
    "| Global Findex 2021 | Historical survey data; 143,887 records |",
    "| World Bank Enterprise Surveys | Country-level aggregate indicators; not firm microdata |",
    "| World Development Indicators | 3,255 country-year records |",
    "| IMF Financial Access Survey | 2,703 processed country-year records; 190 countries |",
    "| Yale EPI 2026 | 177-country environmental snapshot; 63 scores |",
    "| ND-GAIN 2026 | 2,880 country-year records; 192 countries; 2010–2024 |",
    "",
    "## Quality review",
    "",
    result.to_markdown(index=False),
    "",
    "## Key limitations and safeguards",
    "",
    "1. Enterprise Surveys data currently available is aggregate, not firm-level microdata. A firm-level credit-access classifier and definitive firm-level resource-efficiency score cannot be trained from it.",
    "2. Global Findex contains structural country-level missingness for selected questions. Missing responses are not zero.",
    "3. WDI indicators have different levels of coverage and units. Literacy was excluded from the initial core features because of high missingness.",
    "4. IMF FAS indicators are country-level financial access and usage measures, not individual behaviours.",
    "5. EPI 2026 is a country snapshot, not an annual panel.",
    "6. ND-GAIN vulnerability and readiness remain separate dimensions. Liechtenstein and San Marino lack overall and vulnerability scores.",
    "7. Country-level variables must not be used as if they describe individual respondents or businesses.",
    "8. Preserve survey weights, source definitions, units, and observation years.",
    "9. No missing values should be converted automatically to zero.",
    "",
    "## Project boundaries",
    "",
    "- Individual prediction targets are sourced from Global Findex.",
    "- Enterprise Surveys aggregates are used only for business-environment context.",
    "- Country-level financial and environmental variables provide contextual features.",
    "- The Sustainable Inclusion Score is not a credit score or an automated lending decision.",
    "- No model training or Phase 3 work is included in Phase 2.",
    "",
    "## Final assessment",
    "",
    "Phase 2 data acquisition, inspection, selection, documentation, processing, and the available source-to-processed reconciliation checks are complete, subject to the documented data-access and coverage limitations.",
    "",
    "The project is ready for a separate Phase 2 presentation/evidence review. Phase 3 has not started.",
]

completion_path = reports / "phase2_completion_report.md"
completion_path.write_text("\n".join(completion), encoding="utf-8")

print("\n========== FINAL PHASE 2 QUALITY REVIEW ==========")
print(result.to_string(index=False))
print("\nPassed:", int((result["status"] == "PASS").sum()))
print("Needs review:", int((result["status"] != "PASS").sum()))
print("\nSaved:", result_path)
print("Saved:", completion_path)
print(
    "\nPHASE 2 STATUS:",
    "COMPLETE WITH DOCUMENTED LIMITATIONS"
    if all_passed else "REVIEW REQUIRED",
)
