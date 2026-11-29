# Phase 2 — Data sources and acquisition guide

## Source register

| Dataset | Official access point | Level | Access route | Phase 2 handling |
|---|---|---|---|---|
| Global Findex 2025 | https://www.worldbank.org/en/publication/globalfindex/download-data | Individual + country aggregate | 2025 individual microdata via World Bank Microdata Library; aggregate CSV/XLSX direct download | Main individual source; also country aggregates for multi-year descriptive analysis |
| Global Findex 2021 | https://microdata.worldbank.org/collections/global-findex | Individual + country aggregate | 2021 global microdata catalogue (WLD_2021_FINDEX_v03_M); older country aggregates through Findex archive/data tools | Historical comparison; harmonize only common questions |
| Enterprise Surveys | https://www.enterprisesurveys.org/en/data | Firm + country aggregate | Free registration and data access protocol required for firm-level microdata | Use standardized cross-economy data when possible; retain questionnaires and codebooks |
| World Development Indicators | https://data.worldbank.org/indicator | Country-year | Public API / `wbgapi` | Automated with `src/data/download.py` |
| IMF Financial Access Survey | https://data.imf.org/Datasets/FAS | Country-year | Dataset page download or IMF SDMX API | Download CSV/XLSX manually and preserve metadata/code lists |
| Yale EPI 2026 | https://epi.yale.edu/epi-downloads | Country snapshot / release | Public ZIP/XLSX downloads | Optional descriptive context only unless licence permits intended use |
| ND-GAIN Country Index | https://gain.nd.edu/our-work/country-index/download-data/ | Country-year | Public ZIP of CSV files | Primary climate vulnerability/readiness context; note data vintage |

## 1. Global Findex 2025 — individual microdata

1. Open https://www.worldbank.org/en/publication/globalfindex/download-data.
2. Under **Individual-level data**, open the World Bank Microdata Library entry.
3. Confirm the study title is **The Global Findex Database 2025: Connectivity and Financial Inclusion in the Digital Economy** and reference ID `WLD_2024_FINDEX_v02_M`.
4. Select **Get Microdata**, review and accept the data-use terms, then download the public-use data file and documentation/codebook.
5. Place the unmodified archive or data file under `data/raw/global_findex/`.
6. Save the questionnaire, codebook, and metadata PDF alongside it.

The 2025 release was collected in 2024, covers 141 economies, and represents approximately 145,000 adults. Use `survey_year=2024` for the individual records, while the release label remains “Global Findex 2025”.

**Important:** The 2025 country-level CSV reports available indicator series for 2024, 2021, 2017, 2014, and 2011. This is useful for country aggregates, but it does not mean the 2025 individual microdata is a multi-year person panel.

The 2025 country-level CSV can be fetched by the downloader:

```bash
python -m src.data.download --download-findex-2025-aggregates
```

The 2021 global individual-level study is directly catalogued at https://microdata.worldbank.org/index.php/catalog/4607 with reference ID `WLD_2021_FINDEX_v03_M`. Download its microdata and matching codebook. Do not assume variable names/codings are identical between the 2021 and 2025 releases.

**Microdata confidentiality:** respect the Microdata Library terms. Do not attempt to identify respondents or link respondent-level records across sources. Any country-level contextual merge must remain aggregate-only and must not enable re-identification.

## 2. Enterprise Surveys — firm-level data

1. Open https://www.enterprisesurveys.org/en/data.
2. Choose **Access microdata → Microdata across economies** for a standardized cross-economy file, or **Microdata by economy** for individual country waves.
3. Create a free account at https://login.enterprisesurveys.org/en/registration.
4. Complete the form, including institution/affiliation, country of residence, and a short research description. Agree to the Data Access Protocol.
5. The portal states that access information is sent by email after the confidentiality agreement is submitted, usually within two business days. Do this early; it is the main external dependency in Phase 2.
6. Download the latest usable **standardized** data for candidate countries and the relevant questionnaires, implementation reports, sampling notes, codebooks, and variable descriptions.
7. Put original `.dta` or archive files in `data/raw/enterprise_surveys/`. Do not overwrite or re-save the raw files.

### Candidate country pool (not yet a confirmed final sample)

Use `reports/country_candidate_shortlist.csv` as the candidate list: Bangladesh, India, Nepal, Pakistan, Cambodia, Indonesia, Philippines, Vietnam, Ghana, Kenya, Nigeria, South Africa, Morocco, and Brazil.

Do not blindly assume that all candidates contain all environmental fields. For each country-wave, verify the existence, wording, response codes, skip patterns, and missingness of:

- finance / loan or line of credit;
- energy use, electricity constraints, and generator use;
- water use / constraints / recycling where asked;
- waste handling or management where asked;
- environmental management / certification / energy-saving measures where asked.

Create the final 8–15 country sample from the intersection of those fields. Prefer the standardized cross-economy file for comparability. If environmental questions are not comparable across enough countries, use a narrower, defensible sustainability feature set and clearly report the country coverage rather than pretending every country has the same questions.

WBES commonly uses stratified sampling by firm size, sector, and geographic region. Use the survey-wave sampling weight documented in its files (often named `w_median` / `wmedian` depending on distribution) for weighted descriptive statistics and appropriate model evaluation. Confirm the exact name and intended weight from the selected wave's documentation.

## 3. World Development Indicators

The starter downloader fetches the following WDI series for all countries:

| Feature | Indicator code |
|---|---|
| GDP per capita, current US$ | `NY.GDP.PCAP.CD` |
| Internet users (% population) | `IT.NET.USER.ZS` |
| Mobile subscriptions per 100 people | `IT.CEL.SETS.P2` |
| Renewable energy consumption (% final energy) | `EG.FEC.RNEW.ZS` |
| CO2 emissions excluding LULUCF (t CO2e per capita) | `EN.GHG.CO2.PC.CE.AR5` |
| Energy intensity of primary energy | `EG.EGY.PRIM.PP.KD` |
| Urban population (% total) | `SP.URB.TOTL.IN.ZS` |
| Rural population (% total) | `SP.RUR.TOTL.ZS` |
| Adult literacy rate (% ages 15+) | `SE.ADT.LITR.ZS` |

Run:

```bash
python -m src.data.download --download-wdi --start-year 2010 --end-year 2024
```

The script tries `wbgapi` first and falls back to the public World Bank Indicators API v2 if the package call fails. Some indicators (especially literacy and emissions) can have irregular or lagged coverage; a missing value is not zero. The emissions series is CO2-equivalent per capita excluding land use, land-use change and forestry (LULUCF), not a GDP-intensity measure. The report must show each indicator's actual coverage.

## 4. IMF Financial Access Survey

1. Open https://data.imf.org/Datasets/FAS.
2. Review the FAS metadata, frequency, country coverage, provider definitions, and units.
3. Choose **DOWNLOAD** on the dataset page and export the available dataset (CSV/Excel if offered in the current interface).
4. Prefer series whose denominator and definition match the intended indicator, such as commercial bank branches or ATMs per 100,000 adults. Keep provider types separate until you know how the IMF series aggregates them.
5. Save the untouched export and any metadata/code lists under `data/raw/imf_fas/`.

The IMF provides SDMX 2.1 and 3.0 APIs (API documentation: https://data.imf.org/en/Resource-Pages/IMF-API). The API portal may require an account or current portal authorization; use the dataset's UI download if API access blocks the hackathon. Do not reverse-engineer an undocumented endpoint.

## 5. Yale Environmental Performance Index (EPI)

1. Open https://epi.yale.edu/epi-downloads.
2. Download **2026 Scores, trends, and ranks** (XLSX) or the indicator-score/raw-data ZIPs as needed.
3. Put the original file(s) under `data/raw/environmental_indices/epi/`.
4. Save the explanations/targets/weights file with the data so the EPI score is interpreted correctly.

**Licence / time-series caution:** Yale's 2026 EPI materials specify a Creative Commons Attribution-NonCommercial-ShareAlike 4.0 licence. Do not incorporate the 2026 data into a commercial fintech product or redistribute it without checking rights/obtaining permission. Also, Yale explicitly says not to stitch scores from different EPI releases into a time series because methodology and underlying data change. For the core repeatable country-year green context, prioritize WDI indicators and ND-GAIN; treat EPI as a versioned snapshot for non-commercial analysis unless rights are cleared.

## 6. ND-GAIN

1. Open https://gain.nd.edu/our-work/country-index/download-data/.
2. Use **Download ND-GAIN Data** and save the complete ZIP under `data/raw/environmental_indices/nd_gain/`.
3. Preserve all component files, especially index, vulnerability, readiness, and raw/input/score indicator files.
4. The ZIP includes country index, vulnerability/readiness and sector scores, and component indicators. Record the release/vintage in the project manifest.

## 7. Fallbacks if blocked

| Blocker | Fallback | What to do |
|---|---|---|
| Global Findex individual microdata portal is temporarily inaccessible | Official Findex country aggregate CSV/XLSX | Use country-level EDA and a country-level analysis; do not pretend aggregates are person-level model data. Retry microdata portal access later. |
| Findex 2021 variable harmonization is difficult | Use 2021 for trend charts only and train the individual model on 2025 microdata | Do not concatenate survey waves until a variable crosswalk and common-question list are validated. |
| WBES registration or a particular country file is delayed | WBES downloadable country indicators / cross-economy aggregated indicators | Keep business-level supervised ML blocked until firm microdata arrives. Aggregates support country/business-environment analysis but cannot train firm-level rows. |
| WBES lacks environmental fields in enough countries | Build a narrower proxy from energy/generator/water/waste variables that are actually present | Report component availability and coverage. Never encode an unasked question as “No”. |
| IMF API registration blocks download | Download from the FAS dataset page | Keep the source CSV/XLSX plus metadata and code lists. |
| EPI terms do not permit intended commercial use | Use ND-GAIN plus WDI environmental indicators | Keep EPI out of the production SIS formula unless the licence is cleared. |
| ND-GAIN download site is unavailable | Use WDI renewable energy, energy intensity, and CO2 series as a documented partial green context | The environmental context becomes narrower; state that ND-GAIN was unavailable. |

## 8. After placing all files in data/raw

Run:

```bash
python -m src.data.load
```

Expected outputs:

- standardized copies under `data/interim/` (raw source files remain unchanged);
- `reports/data_inventory.csv` — rows, columns, year span, country coverage, and average missingness;
- `reports/missingness_report.csv` — missing counts and percentages for every column;
- `reports/coverage.json` — complete country/year coverage by source and sheet.

Keep the actual download date, dataset version, survey wave, weight field, licence, and citation in the source notes before modeling.
