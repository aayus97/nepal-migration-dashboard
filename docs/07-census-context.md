# Lesson 7 · Joining education, age and household absence

Open **Education & demographics** and choose Arghakhanchi. It has 177,086 residents, 162,593 people aged five and older in the literacy table, and 48,449 households in the absence table. Which denominator belongs under 130,150 people who can read and write?

## 1. Establish the unit and population covered by each table

The [Nepal NSO census portal](https://censusresults.nsonepal.gov.np/downloads/census-dataset) has separate household and individual series. Use the series and table number together. The [registry](../data/individual_sources.json) pins each original download, its acquisition time, row count and SHA-256. The existing file named census_individual_table01_population.csv actually contains housing ownership. The ingestion code never uses it.

| Source | Grain retained in Silver | Selection |
| --- | --- | --- |
| Household 17 | District | Absence counts and their own household denominator |
| Individual 01 | District | Population by sex |
| Individual 04 | District and five-year age band | 20 bands, excluding the all-ages row |
| Individual 17 | District and sex category | Total, male and female at agegrp 0, ages 5+ |
| Individual 18 | District | All sexes and ages combined within the attainment table |

Individual 01 counts 6,666,937 households. Household 17 counts 6,660,841. The difference is 6,096. The tables alone do not explain it. Keep the latter for absence. Similarly, attainment totals 20,408,124 while literacy covers 26,725,295. The display uses the graduate and postgraduate counts as reported and leaves the reason for the different coverage open.

## 2. Follow the transformation

Run from the project root. Both commands use the existing isolated environments.

```sh
.venv/bin/python scripts/build_silver.py
.venv-dbt/bin/python scripts/build_gold.py
```

[The loader](../scripts/census_context.py) verifies the four raw files and registers Bronze versions. A new download with different bytes requires a review of the source and registry. [Silver SQL](../sql/census_context.sql) selects district totals, checks ages against the population and compares people aged 5+ with the literacy denominator.

Before a join, ask how many matches each key will find. One district has 20 age rows and three literacy rows. A direct join on district would produce 60 matches and repeat the same household count 60 times. [The dbt model](../dbt/models/mart_district_context_2021.sql) first groups the age rows and selects each literacy category into its own column. It joins the resulting 77-row sets by 2021 district code after checking province and census names. Do not reuse these codes for 2011 without a boundary crosswalk.

## 3. Reproduce the indicator yourself

Run `.venv/bin/python` in the project root. Paste this into Python.

```python
import duckdb
db = duckdb.connect("data/silver/nepal_2021.duckdb", read_only=True)
db.sql("""
    SELECT district, literate, population_5plus,
           round(100.0 * literate / population_5plus, 2) AS literacy_pct
    FROM literacy_2021 JOIN dim_district_2021 USING (district_code)
    WHERE category = 0 AND district_code = 51
""").show()
db.close()
```

Expect 130,150 divided by 162,593, or **80.05%**. The numerator counts people who can both read and write. The denominator includes those whose status was unstated. Nationally, sum the counts first. The result is 20,377,980 / 26,725,295 = 76.25%. Never add the total sex category to the male and female rows.

## 4. Check and display

```sh
.venv/bin/python dashboard_gold.py
.venv/bin/python -m unittest discover -s tests
.venv/bin/python -m streamlit run app.py
```

The expanded district_analysis_2021.csv includes the underlying counts. The original eight-column district export remains unchanged. Each dot in the chart has equal visual weight. Changing the horizontal axis leaves the household absence rate on the vertical axis. The 15–64 share describes age only. It does not measure employment.

Try comparing the female and male literacy axes. What changes for the same district? The data cannot connect anyone's own education with their migration status. That would require linked observations or a different research design.
