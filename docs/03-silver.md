# Lesson 3 · Build and query the 2021 Silver layer

**Question** What percentage of households in Gandaki reported at least one member abroad in the 2021 census? By the end, you can reproduce the answer from the original counts and explain why averaging district percentages answers a different question.

## 1. Decide what to store

A CSV is a text file. Its header names a column, but it cannot require that every value in that column be a positive whole number. DuckDB is a database engine that runs inside Python. It can read that CSV, enforce rules on tables and save those tables in one local file. SQL is the language we use to tell the engine which rows and calculations we want.

[Bronze](02-bronze.md) preserves the source bytes. Silver gives those records consistent names, data types and relationships. At this scale the main benefit is having one tested definition of the data. We use DuckDB alone for storage here. A separate Parquet export would duplicate the same data without a current consumer.

From the project root, run the following. The existing environment already has DuckDB. To reinstall it later, use `.venv/bin/python -m pip install -r requirements-pipeline.txt`.

```sh
.venv/bin/python scripts/build_silver.py
.venv/bin/python scripts/explore_silver.py
.venv/bin/python -m unittest discover -s tests -v
```

The [builder](../scripts/build_silver.py) registers or verifies the local raw file, opens the corresponding Bronze snapshot and runs [silver.sql](../sql/silver.sql). It replaces the dedicated `data/silver/nepal_2021.duckdb` file only after validation passes. Keep your own queries in SQL files because custom tables in that generated file disappear on rebuild. After a failed build the previous version remains available.

## 2. Choose the grain before adding anything

Table 17 includes Nepal, provinces, districts and local units. Each level summarizes many of the same households. The temporary table named `census` exists only during a build. Read this filter from the SQL file.

```sql
SELECT prov, dist, dname, TotHhld
FROM census
WHERE prov > 0 AND dist > 0 AND gapa = 0;
```

Read FROM first to find the input. WHERE keeps records with province and district codes and a zero local code. SELECT chooses the fields to return. This takes us from 838 records to 77 district totals. The national row stays available as an independent check of the sums.

## 3. Separate identity from measurement

| Object | One row describes | Example |
| --- | --- | --- |
| dim_district_2021 | One district's identity | Code 51, ARGHAKHANCHI, Lumbini |
| fact_absence_2021 | One district's counts in 2021 | Code 51, 48,449 households, 20,364 reporting absence |
| source_version | The registered Table 17 snapshot | SHA-256 fingerprint and source URL |
| district_migration_2021 | One district with its names, counts and calculated percentage | ARGHAKHANCHI, 42.03% |

A primary key uniquely identifies a row. A foreign key requires a matching row in another table. Here the district code serves both roles in the counts table, so a district cannot appear twice or point to an unknown district. These codes apply to the 2021 geography. Historical comparisons need a crosswalk.

A JOIN pairs records that share a code. A view saves the query so the percentage follows from the counts each time. Try this in an interactive Python session started with `.venv/bin/python` from the project root.

```python
import duckdb
db = duckdb.connect("data/silver/nepal_2021.duckdb", read_only=True)
db.sql("SHOW TABLES").show()
db.sql("""
    SELECT district_code, district, province, total_households,
           households_with_absentee_abroad
    FROM dim_district_2021 JOIN fact_absence_2021 USING (district_code)
    WHERE district_code = 51
""").show()
db.close()
```

## 4. Calculate Gandaki's share

Open [explore.sql](../sql/explore.sql). In the second query, insert `WHERE province = 'Gandaki'` immediately before GROUP BY and run the exploration script again. Expect 11 districts and **31.42%**. Remove that line to see all seven provinces.

GROUP BY makes a separate group of rows for each province. SUM adds the counts in each group. Divide the number of households reporting absence by all households in the group, then multiply by 100. Round only at the end. One household with three people abroad contributes one to the numerator.

The last query shows why weighting matters. Each district gets one vote in AVG, giving 22.57%. Each household gets one vote in the ratio of totals, giving 23.36% nationally. These are census measures of household absence. Neither measures annual departures.

## 5. Know when to stop a build

The five counts must match the processed CSV exactly in every district. Rates may differ by at most 0.0001 percentage points for floating-point rounding. All five national sums must match both the raw national row and the established baseline. A legitimate revision needs a review of the reference data before publication.

The [tests](../tests/test_silver.py) use temporary copies to exercise bad counts, a wrong rate, repeat builds and distinct Rukum and Nawalparasi map keys. The dashboard reads Gold CSV exports derived from Silver. No database server or change to Streamlit is required.
