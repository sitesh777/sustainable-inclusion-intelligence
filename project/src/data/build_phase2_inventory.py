import pandas as pd
import zipfile
from pathlib import Path

# -------------------------------------------------
# 1. FILE INVENTORY
# -------------------------------------------------

roots = [
    Path("data/raw"),
    Path("data/processed"),
]

records = []

def inspect_csv(path):
    last_error = None

    for encoding in ["utf-8-sig", "cp1252", "latin1"]:
        try:
            rows = 0
            columns = 0

            for chunk in pd.read_csv(
                path,
                chunksize=100000,
                low_memory=False,
                encoding=encoding,
            ):
                rows += len(chunk)
                columns = len(chunk.columns)

            return rows, columns, f"read successfully ({encoding})"

        except Exception as exc:
            last_error = exc

    return None, None, f"inspection error: {last_error}"


for root in roots:
    if not root.exists():
        continue

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue

        suffix = path.suffix.lower()
        size = path.stat().st_size

        record = {
            "relative_path": str(path),
            "collection": str(root),
            "file_type": suffix,
            "size_bytes": size,
            "rows": None,
            "columns": None,
            "sheets": "",
            "zip_file_count": None,
            "zip_uncompressed_bytes": None,
            "inspection_status": "file identified only",
        }

        try:
            if suffix == ".csv":
                rows, cols, status = inspect_csv(path)
                record["rows"] = rows
                record["columns"] = cols
                record["inspection_status"] = status

            elif suffix in [".xlsx", ".xls"]:
                workbook = pd.ExcelFile(path)
                sheet_info = []

                for sheet in workbook.sheet_names:
                    data = pd.read_excel(
                        workbook,
                        sheet_name=sheet,
                    )
                    sheet_info.append(
                        f"{sheet}: {len(data)} rows x {len(data.columns)} columns"
                    )

                record["sheets"] = " | ".join(sheet_info)
                record["inspection_status"] = "workbook inspected"

            elif suffix == ".zip":
                with zipfile.ZipFile(path, "r") as archive:
                    members = [
                        item for item in archive.infolist()
                        if not item.is_dir()
                        and not item.filename.startswith("__MACOSX/")
                    ]

                    record["zip_file_count"] = len(members)
                    record["zip_uncompressed_bytes"] = sum(
                        item.file_size for item in members
                    )

                    record["inspection_status"] = "archive listing inspected"

        except Exception as exc:
            record["inspection_status"] = (
                f"inspection error: {type(exc).__name__}: {exc}"
            )

        records.append(record)

inventory = pd.DataFrame(records)

reports = Path("reports")
reports.mkdir(parents=True, exist_ok=True)

inventory_path = reports / "phase2_data_inventory.csv"
inventory.to_csv(inventory_path, index=False)


# -------------------------------------------------
# 2. REQUIRED SOURCE FILE CHECKLIST
# -------------------------------------------------

required_files = [
    "data/raw/global_findex/extracted/findex_microdata_2025_labelled_update112425.csv",
    "data/raw/global_findex/2021/extracted/WLD_2021_FINDEX_v03_M.csv",
    "data/raw/enterprise_surveys/aggregate/indicators_long_view_November_11_2024.csv",
    "data/raw/enterprise_surveys/documentation/Indicator and Topic Names (1).xls",
    "data/raw/wdi/wdi_country_year_2010_2024.csv",
    "data/raw/imf_fas/dataset_2026-11-29T10_28_11.429459231Z_DEFAULT_INTEGRATION_IMF.STA_FAS_9.0.0.csv",
    "data/processed/imf_fas/imf_fas_sii_country_year_2010_2024.csv",
    "data/raw/environmental_indices/epi/EPI_2026_Scores_Trends_Ranks.xlsx",
    "data/processed/environmental_indices/epi_2026_country_scores.csv",
    "data/raw/environmental_indices/nd_gain/NDGAIN_CountryIndex_2026.zip",
    "data/processed/environmental_indices/ndgain_country_year_1995_2024.csv",
    "data/processed/environmental_indices/ndgain_country_year_2010_2024.csv",
]

checklist = pd.DataFrame([
    {
        "required_file": filename,
        "exists": Path(filename).exists(),
        "size_bytes": (
            Path(filename).stat().st_size
            if Path(filename).exists() else None
        ),
    }
    for filename in required_files
])

checklist_path = reports / "phase2_required_file_checklist.csv"
checklist.to_csv(checklist_path, index=False)


# -------------------------------------------------
# 3. CONSOLIDATED DATA DICTIONARY
# -------------------------------------------------

dictionary = [
    # Global Findex individual-level data
    ("Global Findex", "has_account", "Official financial account ownership", "Individual", "Primary prediction target", "Observed service ownership"),
    ("Global Findex", "formal_savings", "Formal savings at a financial institution", "Individual", "Prediction target", "Missing responses remain missing"),
    ("Global Findex", "formal_borrowing", "Borrowing from a formal financial institution", "Individual", "Prediction target", "Missing responses remain missing"),
    ("Global Findex", "uses_digital_payment", "Use of digital payments", "Individual", "Prediction target", "Not equivalent to internet access"),
    ("Global Findex", "age", "Respondent age", "Individual", "Demographic feature", "Check survey eligibility"),
    ("Global Findex", "female", "Respondent sex category", "Individual", "Fairness and subgroup analysis", "Retain source coding"),
    ("Global Findex", "educ", "Education category", "Individual", "Demographic feature", "Categorical variable"),
    ("Global Findex", "inc_q", "Within-economy income quintile", "Individual", "Socioeconomic feature", "Not a globally comparable income level"),
    ("Global Findex", "emp_in", "Employment status", "Individual", "Socioeconomic feature", "Preserve missingness"),
    ("Global Findex", "urbanicity", "Rural or urban location", "Individual", "Geographic feature", "Use correct survey-year definition"),
    ("Global Findex", "wgt", "Survey respondent weight", "Individual", "Survey analysis", "Use for weighted estimates"),

    # Enterprise Surveys aggregate indicators
    ("Enterprise Surveys", "fin14", "Firms with a bank loan or line of credit", "Country-survey aggregate", "Business finance context", "Not firm-level microdata"),
    ("Enterprise Surveys", "fin16", "Firms identifying access to finance as a major obstacle", "Country-survey aggregate", "Business finance context", "Survey-specific denominator"),
    ("Enterprise Surveys", "fin23", "Firms fully credit constrained", "Country-survey aggregate", "Business credit context", "Sparse coverage"),
    ("Enterprise Surveys", "fin24", "Firms partially credit constrained", "Country-survey aggregate", "Business credit context", "Sparse coverage"),
    ("Enterprise Surveys", "fin21", "Recent loan application rejected", "Country-survey aggregate", "Business credit context", "Not a firm-level prediction target"),
    ("Enterprise Surveys", "in25", "Firms monitoring CO2 emissions", "Country-survey aggregate", "Environmental management context", "Recent and sparse coverage"),
    ("Enterprise Surveys", "in26", "Firms using energy-management measures", "Country-survey aggregate", "Resource-efficiency proxy", "Recent and sparse coverage"),
    ("Enterprise Surveys", "bready_in9", "Firms owning or sharing a generator", "Country-survey aggregate", "Energy reliability context", "Not a direct clean-energy measure"),
    ("Enterprise Surveys", "bready_in18", "Water insufficiency affecting firms", "Country-survey aggregate", "Business resource constraint", "Sparse coverage"),
    ("Enterprise Surveys", "in24", "Extreme weather damage to firm assets", "Country-survey aggregate", "Climate exposure context", "Sparse coverage"),

    # WDI country-year data
    ("WDI", "eg.egy.prim.pp.kd", "Energy intensity of primary energy", "Country-year", "Energy efficiency context", "Preserve original units"),
    ("WDI", "eg.fec.rnew.zs", "Renewable energy consumption", "Country-year", "Green transition context", "Percentage indicator"),
    ("WDI", "en.ghg.co2.pc.ce.ar5", "CO2 emissions per capita", "Country-year", "Emissions context", "Check source definition and unit"),
    ("WDI", "it.cel.sets.p2", "Mobile cellular subscriptions per 100 people", "Country-year", "Digital infrastructure context", "Not unique users"),
    ("WDI", "it.net.user.zs", "Individuals using the internet", "Country-year", "Digital inclusion context", "Percentage indicator"),
    ("WDI", "ny.gdp.pcap.cd", "GDP per capita, current US dollars", "Country-year", "Economic context", "Nominal currency measure"),
    ("WDI", "sp.rur.totl.zs", "Rural population share", "Country-year", "Geographic context", "Percentage indicator"),
    ("WDI", "sp.urb.totl.in.zs", "Urban population share", "Country-year", "Geographic context", "Percentage indicator"),

    # IMF FAS country-year indicators
    ("IMF FAS", "borrowers_households", "Bank borrowers per 1,000 adults", "Country-year", "Household financial access", "Country-level aggregate"),
    ("IMF FAS", "deposit_accounts_households", "Household deposit accounts per 1,000 adults", "Country-year", "Financial usage", "Accounts are not unique people"),
    ("IMF FAS", "depositors_households", "Household depositors per 1,000 adults", "Country-year", "Financial access", "Check aggregation definitions"),
    ("IMF FAS", "loan_accounts_households", "Household loan accounts per 1,000 adults", "Country-year", "Financial usage", "Accounts are not unique people"),
    ("IMF FAS", "branches_per_100k_adults", "Branches per 100,000 adults", "Country-year", "Physical financial access", "Deposit-taking corporations"),
    ("IMF FAS", "atms_per_100k_adults", "ATMs per 100,000 adults", "Country-year", "Physical financial access", "Infrastructure measure"),
    ("IMF FAS", "active_mobile_money_per_1000", "Active mobile money accounts per 1,000 adults", "Country-year", "Digital financial access", "Limited coverage"),
    ("IMF FAS", "mobile_money_transactions_per_1000", "Mobile money transactions per 1,000 adults", "Country-year", "Digital financial usage", "Transaction intensity, not unique users"),

    # Yale EPI
    ("EPI 2026", "EPI.new", "Environmental Performance Index", "Country snapshot", "Overall environmental benchmark", "Do not combine blindly with all components"),
    ("EPI 2026", "HLT.new", "Environmental Health", "Country snapshot", "Environmental health dimension", "Score from 0 to 100"),
    ("EPI 2026", "ECO.new", "Ecosystem Vitality", "Country snapshot", "Ecosystem dimension", "Score from 0 to 100"),
    ("EPI 2026", "PCC.new", "Climate Change", "Country snapshot", "Climate mitigation dimension", "Not a vulnerability measure"),
    ("EPI 2026", "WMG.new", "Waste Management", "Country snapshot", "Optional environmental context", "Score from 0 to 100"),
    ("EPI 2026", "WRS.new", "Water Resources", "Country snapshot", "Optional environmental context", "Score from 0 to 100"),
    ("EPI 2026", "AGR.new", "Agriculture", "Country snapshot", "Optional environmental context", "Score from 0 to 100"),
    ("EPI 2026", "AIR.new", "Air Quality", "Country snapshot", "Optional environmental context", "Score from 0 to 100"),

    # ND-GAIN
    ("ND-GAIN 2026", "nd_gain", "Overall ND-GAIN index", "Country-year", "Climate adaptation context", "0–100 scale"),
    ("ND-GAIN 2026", "vulnerability", "Climate vulnerability component", "Country-year", "Climate vulnerability", "Higher means more vulnerable; 0–1 scale"),
    ("ND-GAIN 2026", "readiness", "Adaptation readiness component", "Country-year", "Adaptive capacity", "Higher means greater readiness; 0–1 scale"),
]

dictionary_df = pd.DataFrame(
    dictionary,
    columns=[
        "source",
        "variable",
        "description",
        "data_level",
        "intended_role",
        "limitations_and_notes",
    ],
)

dictionary_path = reports / "phase2_data_dictionary.csv"
dictionary_df.to_csv(dictionary_path, index=False)


# -------------------------------------------------
# 4. SOURCE CATALOG
# -------------------------------------------------

catalog = [
    "# SII – Phase 2 Consolidated Data Inventory",
    "",
    "## Inventory summary",
    f"- Files scanned: {len(inventory)}",
    f"- Files in data/raw: {int(inventory['collection'].eq('data/raw').sum())}",
    f"- Files in data/processed: {int(inventory['collection'].eq('data/processed').sum())}",
    f"- Required project files present: {int(checklist['exists'].sum())} of {len(checklist)}",
    "",
    "## Required file checklist",
    "",
    "| File | Present |",
    "|---|---|",
]

for _, row in checklist.iterrows():
    catalog.append(
        f"| `{row['required_file']}` | {'Yes' if row['exists'] else 'No'} |"
    )

catalog.extend([
    "",
    "## Source roles and limitations",
    "",
    "| Source | Data level | Intended role | Important limitation |",
    "|---|---|---|---|",
    "| Global Findex 2025 | Individual survey | Financial inclusion prediction targets | Survey weights and structural missingness must be respected |",
    "| Global Findex 2021 | Individual survey | Historical comparison and robustness | Some 2021 file observations carry year 2022 |",
    "| Enterprise Surveys | Country-survey aggregates | Business finance and resource context | Not firm-level microdata; environmental measures are sparse |",
    "| WDI | Country-year | Economic, digital and environmental context | Indicator-specific missingness and units |",
    "| IMF FAS | Country-year | Financial infrastructure and usage | Aggregated measures, not individual records |",
    "| EPI 2026 | Country snapshot | Environmental performance context | One release snapshot, not an annual time series |",
    "| ND-GAIN 2026 | Country-year | Climate vulnerability and adaptation readiness | Liechtenstein and San Marino have missing vulnerability and overall scores |",
    "",
    "## Project boundaries",
    "",
    "- Global Findex is the individual-level source.",
    "- Enterprise Surveys data currently available is aggregate, not firm-level microdata.",
    "- Country-level features must not be represented as individual behaviour.",
    "- Missing data is not zero.",
    "- EPI 2026 is treated as a snapshot.",
    "- ND-GAIN vulnerability and readiness remain separate features.",
    "- No firm-level resource-efficiency score can be claimed from the available aggregate Enterprise Surveys file.",
    "- The Sustainable Inclusion Score is a descriptive framework, not a credit score or automated lending decision.",
    "",
    "## Generated files",
    "",
    "- `reports/phase2_data_inventory.csv`",
    "- `reports/phase2_required_file_checklist.csv`",
    "- `reports/phase2_data_dictionary.csv`",
])

catalog_path = reports / "phase2_source_catalog.md"
catalog_path.write_text("\n".join(catalog), encoding="utf-8")


# -------------------------------------------------
# 5. PRINT SUMMARY
# -------------------------------------------------

print("\n========== PHASE 2 INVENTORY SUMMARY ==========")
print("Files scanned:", len(inventory))
print("Raw files:", int(inventory["collection"].eq("data/raw").sum()))
print("Processed files:", int(inventory["collection"].eq("data/processed").sum()))

print("\n========== REQUIRED FILE CHECKLIST ==========")
print(checklist.to_string(index=False))

print("\n========== DATA DICTIONARY ==========")
print("Documented variables:", len(dictionary_df))
print("Sources:", dictionary_df["source"].nunique())

print("\n========== SAVED DELIVERABLES ==========")
print(inventory_path)
print(checklist_path)
print(dictionary_path)
print(catalog_path)

if not checklist["exists"].all():
    print("\nWARNING: Some expected files are missing. Review checklist.")
else:
    print("\nAll required source files are present.")

print("\nPHASE 2 INVENTORY BUILD COMPLETED")
