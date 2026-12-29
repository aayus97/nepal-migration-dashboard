# 🇳🇵 Beyond Borders — Nepal Migration Explorer

A beginner-friendly Python/Streamlit data portfolio project exploring overseas migration from Nepal and the economic context of remittances.


## 🌐 Live Dashboard

[Explore Nepal Migration Dashboard](https://nepal-migration-dashboard-txem5tvhve9z4rvpbjfj9e.streamlit.app)

## Project Features

- Interactive map of Nepal's 77 districts
- District-level migration-related household percentages
- Rankings of the top 15 districts
- Comparisons across all seven provinces
- Historical remittance trends (1993–2025)
- Interactive filters and downloadable datasets

## Key Findings

- Approximately 23.36% of Nepalese households
  had at least one member abroad in the 2021 census.
- Arghakhanchi had the highest district household
  proportion, approximately 42.03%.
- Lumbini accounted for four of the ten districts
  with the highest proportions.


## Quick start

1. Create a Python virtual environment: `python -m venv .venv`.
2. Activate it: macOS/Linux `source .venv/bin/activate`, Windows PowerShell `.venv\Scripts\Activate.ps1`.
3. Install dependencies: `pip install -r requirements.txt`.
4. Download the World Bank time series: `python scripts/fetch_remittances.py`.
5. Run the dashboard: `streamlit run app.py`.
6. Open the localhost URL printed by Streamlit.

> The first dataset download requires an internet connection. Once downloaded, `data/processed/nepal_remittances_pct_gdp.csv` is read locally and should be committed to GitHub with an appropriate source citation. Data refreshes require rerunning the downloader and committing the new CSV.

## What is already built?

- Official 2021 national headline census counts, with source attribution.
- Remittances-to-GDP trend chart with interactive year range.
- District-level explorer that activates once you add the processed census CSV.
- Source and methodology notes.

## Next analysis milestone

Download from the [Nepal NSO census portal](https://censusresults.nsonepal.gov.np/downloads/census-dataset):
- Household migration data: **Table 17**, households with at least one absentee abroad.
- Total household counts from the relevant census household table (consistent district geography).

Clean them in a notebook or in `scripts/`, and save `data/processed/district_migration_2021.csv` with columns:

- `district`
- `province`
- `total_households`
- `households_with_absentee_abroad`

**Validation before adding:** ensure a single row per district, consistent geography, and a household absentee count no greater than total households. Do not fabricate missing district values.

## Data sources

- National Statistics Office Nepal, *National Population and Housing Census 2021*: https://censusresults.nsonepal.gov.np/downloads/census-dataset
- National report: https://censusresults.nsonepal.gov.np/downloads/national?type=data
- World Bank, *Personal remittances received (% of GDP)* indicator BX.TRF.PWKR.DT.GD.ZS: https://data.worldbank.org/indicator/BX.TRF.PWKR.DT.GD.ZS?locations=NP

## Limitations

A person absent abroad in the census is a snapshot, labour approvals are administrative events, and remittances are monetary flows. Do not use these as interchangeable migrant counts. Descriptive associations do not establish causation.

## Deployment

Push this folder to a public GitHub repository. At https://share.streamlit.io choose **Create app → Yup, I have an app**, select the GitHub repo and the main branch, enter `app.py`, and deploy. It will receive a public `streamlit.app` URL.

## Portfolio checklist

- [ ] Source CSV downloaded and chart verified locally
- [ ] GitHub repo published with this README
- [ ] Live Streamlit URL included in the repo description
- [ ] Clean census district CSV and district rankings added
- [ ] District-level validation against NSO totals
- [ ] Geospatial choropleth and demographic analysis
- [ ] Screenshots, findings, limitations, and data dictionary in README
