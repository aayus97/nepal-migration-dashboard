"""Build and test a private candidate, then promote its CSVs together."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import duckdb

ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data/silver/nepal_2021.duckdb"
GOLD = ROOT / "data/gold"
DISTRICT = "district_migration_2021.csv"


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class GoldTestsFailed(RuntimeError):
    """Only dbt assertion failures, never infrastructure or compilation errors."""


def run_dbt(silver, directory):
    candidate = directory / "warehouse.duckdb"
    env = dict(os.environ, NEPAL_SILVER_DB=str(silver), NEPAL_GOLD_DB=str(candidate),
               DBT_SEND_ANONYMOUS_USAGE_STATS="false", DBT_USE_COLORS="false")
    result = subprocess.run([str(Path(sys.executable).with_name("dbt")), "build", "--profiles-dir", ".",
                    "--target-path", str(directory / "target"), "--no-partial-parse"],
                   cwd=ROOT / "dbt", env=env, check=False)
    report = directory / "target/run_results.json"
    if result.returncode == 1 and report.is_file():
        nodes = json.loads(report.read_text())["results"]
        failed = [n["unique_id"] for n in nodes if n["status"] == "fail"]
        if failed and not any(n["status"] == "error" for n in nodes):
            raise GoldTestsFailed(*failed)
    result.check_returncode()
    return candidate


def export(candidate, output, silver):
    with duckdb.connect(str(silver), read_only=True) as source:
        sources = {key: json.loads(info) for key, info in source.execute(
            "select id, metadata from individual_sources").fetchall()}
        if sources != json.loads((ROOT / "data/individual_sources.json").read_text()):
            raise ValueError("Rebuild Silver with the current individual source registry")
        for info in sources.values():
            if fingerprint(ROOT / "data/raw" / info["filename"]) != info["sha256"]:
                raise ValueError("Individual data changed since the Silver build")
        digest, = source.execute("select sha256 from source_version").fetchall()[0]
    if digest != fingerprint(ROOT / "data/raw/census_table17_absent_households.csv"):
        raise ValueError("Silver is stale. Rebuild it before publishing.")
    with duckdb.connect(str(candidate), read_only=True) as con:
        con.execute("""create temp view dashboard as
            select district, province, total_households, households_with_absentee_abroad,
                   people_abroad, male_abroad, female_abroad, household_rate_pct
            from mart_district_absence_2021""")
        differences = con.execute("""
            select count(*) from dashboard a full join read_csv_auto(?) b
              using (district, province)
            where a.total_households is distinct from b.total_households
               or a.households_with_absentee_abroad is distinct from b.households_with_absentee_abroad
               or a.people_abroad is distinct from b.people_abroad
               or a.male_abroad is distinct from b.male_abroad
               or a.female_abroad is distinct from b.female_abroad
               or b.household_rate_pct is null
               or abs(a.household_rate_pct - b.household_rate_pct) > 0.0001
        """, [str(ROOT / "data/processed" / DISTRICT)]).fetchall()[0][0]
        if differences:
            raise ValueError(f"{differences} district mismatches with the dashboard")
        for name, relation, order in [
            (DISTRICT, "dashboard", "household_rate_pct desc, district"),
            ("district_analysis_2021.csv", "mart_district_context_2021", "district_code"),
            ("province_absence_2021.csv", "mart_province_absence_2021", "province_code"),
        ]:
            con.sql(f"select * from {relation} order by {order}").write_csv(str(output / name), header=True)
    metadata = {"individual_sources": sources, "table17_sha256": digest, "files": {
        p.name: fingerprint(p) for p in sorted(output.glob("*.csv"))}}
    (output / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n")


def build(silver=SILVER, gold=GOLD):
    gold.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=gold) as temp:
        work = Path(temp)
        candidate = run_dbt(silver, work)
        output = work / "exports"
        output.mkdir()
        export(candidate, output, silver)
        release = gold / fingerprint(output / "manifest.json")
        if release.exists():
            for file in output.iterdir():
                if fingerprint(file) != fingerprint(release / file.name):
                    raise ValueError(f"Damaged release: {release}")
        else:
            output.rename(release)
        link = work / "current"
        link.symlink_to(release.name, target_is_directory=True)
        link.replace(gold / "current")
    print("Verified Gold exports:", gold / "current")


if __name__ == "__main__":
    build()
