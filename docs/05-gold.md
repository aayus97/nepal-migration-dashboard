# Lesson 5 · From a query to a tested data product

Start with a question from [the SQL exercises](04-analytical-sql.md). Which district ranks first within each province? If two people separately rewrite the ranking query, one might round before ranking or break ties differently. We can define the calculation once, name it and test the result.

DuckDB runs the SQL. dbt Core reads the SQL files, identifies dependencies, builds tables in order and runs tests. Gold is the set of results we choose to publish for a particular use. Lesson 6 connects the dashboard to this release.

## 1. Follow the dependencies

Open [the district model](../dbt/models/mart_district_absence_2021.sql). A model is a SELECT statement saved as a named file. The source function points at an existing Silver table. The ref function asks dbt for another model and creates a dependency.

- Silver counts feed stg_census_2021_absence. Silver names and codes feed dim_geography.
- The district mart joins these by district code. Each of its 77 rows has a rank within its province and a gap in percentage points against Nepal. RANK preserves ties. The empty OVER() in the gap calculation sums across all districts without losing district rows.
- The [province mart](../dbt/models/mart_province_absence_2021.sql) groups the district results into seven rows. It divides the sum of reporting households by all households in each province. Averaging district percentages would give every district equal weight.

## 2. Run a preview

Start in the repository root. Use the isolated dbt environment to avoid picking up a system-wide dbt installation. For a fresh checkout use Python 3.12 to create .venv-dbt and install requirements-dbt.txt. Build Silver first with the existing pipeline environment.

```sh
.venv/bin/python scripts/build_silver.py
(cd dbt && DBT_SEND_ANONYMOUS_USAGE_STATS=false ../.venv-dbt/bin/dbt build --profiles-dir .)
```

The preview lives in dbt/target/preview.duckdb. The source database is attached read-only. A standard dbt build can leave intermediate tables behind after a failed test, so the preview is for exploration only.

## 3. Publish local CSVs

```sh
.venv-dbt/bin/python scripts/build_gold.py
head -4 data/gold/current/district_analysis_2021.csv
cat data/gold/current/province_absence_2021.csv
```

The builder runs dbt on a fresh candidate, verifies Table 17's fingerprint and compares district counts and rates with the processed reference CSV. It prepares the following files and switches the current link only after the checks pass.

| File | Use |
| --- | --- |
| district_migration_2021.csv | Existing eight-column dashboard format |
| district_analysis_2021.csv | Research table with map keys, rank and percentage-point gap |
| province_absence_2021.csv | Pooled household counts and shares by province |
| manifest.json | Table 17 fingerprint and output checksums |

Identical files reuse the same directory. Generated releases are local and ignored by Git. A failed build leaves the previous release available, so check the command status before treating it as fresh.

## 4. Prove the tests can fail

```sh
.venv-dbt/bin/python scripts/check_gold.py
```

This builds a temporary good release and then adds one household to Arghakhanchi in a disposable Silver copy. The dbt failure is expected. Look for the final PASS. A generic test checks a reusable property such as uniqueness. A custom SQL test returns offending rows, so even one result is a failure. Review [the reconciliation SQL](../dbt/tests/reconcile_2021.sql) before accepting a revised source.

## 5. Interpret the output

Find Arghakhanchi in the district analysis. Its 42.03% household rate exceeds the national 23.36% by 18.67 percentage points. Compare Gandaki and Lumbini. How can Gandaki have the highest household share while Lumbini has the most people abroad? Check the units and denominators before interpreting that difference.
