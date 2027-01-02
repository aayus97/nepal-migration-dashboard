"""Build a dedicated DuckDB file from the verified local Bronze version."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

if __package__:
    from . import census_context
    from . import ingest_table17 as bronze, validate_baseline as baseline
else:
    import census_context
    import ingest_table17 as bronze
    import validate_baseline as baseline

SQL_PATH = Path(__file__).resolve().parents[1] / "sql"
SQL = (SQL_PATH / "silver.sql").read_text()
DATABASE = Path("data/silver/nepal_2021.duckdb")
REFERENCE = Path("data/processed/district_migration_2021.csv")
COUNTS = list(baseline.COLUMNS.values())
TOLERANCE = 0.0001  # percentage points


def check(con, reference):
    rows = con.execute("SELECT * FROM district_migration_2021").fetchall()
    expected = baseline.read_rows(reference)
    by_name = {(r["district"], r["province"]): r for r in expected}
    if len(rows) != 77 or len(expected) != 77 or len(by_name) != 77:
        raise ValueError("Expected 77 distinct districts in Silver and the reference CSV")
    for district, province, *values in rows:
        ref = by_name.get((district, province))
        if not ref or values[:-1] != [int(ref[c]) for c in COUNTS]:
            raise ValueError(f"District or count mismatch: {district}, {province}")
        if not math.isclose(values[-1], float(ref["household_rate_pct"]),
                            abs_tol=TOLERANCE, rel_tol=0):
            raise ValueError(f"Rate mismatch: {district}")

    sums = con.execute("SELECT " + ", ".join(f"sum({c})" for c in COUNTS)
                       + " FROM fact_absence_2021").fetchone()
    national = con.execute("""
        SELECT TotHhld, absntHhld, total, male, female FROM census
        WHERE prov = 0 AND dist = 0 AND gapa = 0
    """).fetchall()
    if national != [sums] or sums != tuple(baseline.EXPECTED[c] for c in COUNTS):
        raise ValueError("National totals disagree with Table 17 or the 2021 baseline")


def build(root=bronze.ROOT):
    manifest = bronze.register(root)
    snapshot = manifest.parent / bronze.SOURCE.name
    target = root / DATABASE
    target.parent.mkdir(parents=True, exist_ok=True)
    # A failed build must leave the previous working database intact.
    with TemporaryDirectory(dir=target.parent) as folder:
        candidate = Path(folder) / target.name
        with duckdb.connect(str(candidate)) as con:
            con.execute("""
                CREATE TEMP TABLE census AS
                SELECT * FROM read_csv(?, header=true, types={
                    'prov':'INTEGER', 'dist':'INTEGER', 'gapa':'INTEGER',
                    'TotHhld':'BIGINT', 'absntHhld':'BIGINT', 'total':'BIGINT',
                    'male':'BIGINT', 'female':'BIGINT'})
            """, [str(snapshot)])
            con.execute("CREATE TEMP TABLE provinces(province_code INTEGER, province VARCHAR)")
            con.executemany("INSERT INTO provinces VALUES (?, ?)", list(baseline.PROVINCES.items()))
            con.execute(SQL)
            check(con, root / REFERENCE)
            census_context.load(con, root)
            con.execute("CREATE TABLE source_version AS SELECT * FROM read_json_auto(?)",
                        [str(manifest)])
        candidate.replace(target)
    return target


if __name__ == "__main__":
    print("Verified 77 districts and national totals:", build())
