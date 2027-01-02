# Beyond Borders

**Household absence abroad in Nepal’s 77 districts** · 2021 census · Annual remittances, 1993–2025

[Live Streamlit dashboard](https://nepal-migration-dashboard-txem5tvhve9z4rvpbjfj9e.streamlit.app) · [Architecture](docs/architecture.md) · [Data dictionary](data/README.md) · [Contributor guide](CONTRIBUTING.md)

In Nepal’s 2021 household Table 17, 1,555,961 of 6,660,841 households reported at least one member absent abroad (23.36%). The dashboard shows how this share varies across districts and provinces, alongside literacy, age composition and national remittances. The live deployment can differ from this branch.

## Run the dashboard

Use the repository root. The dashboard reads a bundled snapshot. No census download, warehouse or API key is required. Map background tiles may require connectivity.

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints-app.txt
.venv/bin/python -m streamlit run app.py
```

Choose Gandaki in **District explorer**. Its 11 districts should give 31.42% while Nepal stays at 23.36%. Check the release fingerprint under **Sources & methods**.

## Rebuild the research project

Use macOS or Linux, Make, Python 3.14 and Python 3.12. The Gold publisher uses a symbolic link. The first command installs dependencies and fetches four NSO CSVs directly from Nepal’s census portal. Their SHA-256 fingerprints must match the source registry. With existing environments, run `make sources` once before `make verify`. Verified local copies work offline.

```sh
make setup
make verify
```

Verification checks the source tables, rebuilds DuckDB and dbt, compares four bundled files byte for byte, exercises an intentional rejection, regenerates the four research reports and runs the Python tests. It does not refresh external sources, edit the tracked snapshot or deploy the app. A deliberate one-household error in a temporary copy should trigger a dbt failure followed by a PASS message.

| Task | Command |
| --- | --- |
| Start Streamlit | `make app` |
| Check census and remittances | `make baseline` |
| Rebuild through DuckDB or dbt | `make silver` or `make gold` |
| Check a fresh Gold release against the bundle | `make check-snapshot` |
| Run Python tests only | `make test` |
| Generate reports from the currently available Gold release | `make research` |
| Intentionally refresh the tracked bundle after review | `make snapshot` |

## Read the research

Run `make research` before opening the notebooks. Generated reports remain local. Open each output directory’s index.html in a browser.

| Question | Notebook | Output under research/ |
| --- | --- | --- |
| How do literacy and household absence vary together? | [District analysis](notebooks/01_district_eda.ipynb) | results/ |
| Do neighboring districts resemble each other? | [Spatial statistics](notebooks/02_spatial_statistics.ipynb) | spatial_results/ |
| Where does geographic dependence enter a model? | [Spatial econometrics](notebooks/03_spatial_econometrics.ipynb) | econometric_results/ |
| How well do predictions transfer to other provinces? | [Spatial validation](notebooks/04_spatial_validation.ipynb) | cv_results/ |

The spatial error model’s mean absolute error rose from 3.67 percentage points for scattered holdouts to 6.03 for whole provinces and 8.44 when their neighbors were withheld too. In the buffered comparison a training mean scored 8.04. These are internal tests on one census. They cannot establish individual migration behavior, causal effects or future accuracy.

## Sources and study guide

The [Nepal National Statistics Office census portal](https://censusresults.nsonepal.gov.np/downloads/census-dataset) provides the household and individual tables. The [World Bank remittance indicator](https://data.worldbank.org/indicator/BX.TRF.PWKR.DT.GD.ZS?locations=NP) measures annual personal remittances as a share of GDP. District shapes come from [nepal-geo-data](https://github.com/bedbyaspokhrel/nepal-geo-data). See [data definitions and coverage limits](data/README.md).

Follow the [thirteen lessons](docs/README.md) from verifying one census percentage through reviewing a pull request and its CI checks.
