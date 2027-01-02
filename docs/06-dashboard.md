# Lesson 6 · Serve a tested Gold release in Streamlit

## 1. Separate building from viewing

dbt builds the measurements. Streamlit reads them and handles questions such as which province the visitor selected. Changing a filter should never rebuild the warehouse. This keeps dbt and DuckDB out of the Streamlit runtime.

The [loader](../dashboard_gold.py) resolves data/gold/current once per rerun. It checks the release ID and CSV fingerprints, and compares the census fingerprint when the raw file is present. These checks detect accidental changes. They do not establish authorship. A fresh deployment without a local pointer reads the [bundled Gold files](../data/dashboard_gold). A broken local pointer or changed CSV triggers an error instead of silently switching releases. Remittances have a separate World Bank source and remain available.

## 2. Run from the project root

```sh
.venv-dbt/bin/python scripts/build_gold.py
.venv/bin/python -m streamlit run app.py
```

The first command is needed only to refresh Gold from Silver. For a checkout with the bundled snapshot, the second command alone is enough after installing requirements.txt. If the app is already open, rerun it after a build. A failed build keeps the last successful release, so check the build exit status and compare the release ID under Sources & methods.

## 3. Follow a number from SQL to the screen

Select Gandaki in District explorer. The province file contains 207,910 reporting households among 661,632, giving 31.42%. The selector filters the district table and map to 11 districts. Syangja ranks first at 37.02%, or 13.66 percentage points above Nepal. National cards stay fixed because they sum counts across all seven provinces. The province chart retains all seven for comparison.

[The district model](../dbt/models/mart_district_absence_2021.sql) calculates ranks and gaps before the dashboard applies any filters. Recomputing the national benchmark on just Gandaki would change the question. The map uses Gold map keys for the census rows and normalizes the external boundary labels separately.

## 4. Prepare a deployment

Local generated Gold releases are ignored by Git. To update the version shipped with the app, run the following from the project root after a successful build.

```sh
.venv/bin/python dashboard_gold.py
.venv/bin/python -m unittest discover -s tests
```

Include app.py, dashboard_gold.py, all four data/dashboard_gold files and the tests in the same change. Keep the bundled CSV bytes intact. The release ID in Sources & methods identifies the manifest. Review the snapshot before publishing. This command only refreshes local files.
