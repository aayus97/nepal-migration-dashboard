"""Verify the pinned NSO individual tables and isolate district-level measurements."""
import hashlib
import json
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / "data/individual_sources.json"


def load(con, root):
    sources = json.loads(REGISTRY.read_text())
    con.execute("create table individual_sources (id varchar primary key, metadata varchar)")
    for key in ("Indv01", "Indv04", "Indv17", "Indv18"):
        info = sources[key]
        payload = (root / "data/raw" / info["filename"]).read_bytes()
        if hashlib.sha256(payload).hexdigest() != info["sha256"]:
            raise ValueError(f"{key} source changed. Review before upgrading the pinned snapshot.")
        folder = root / "data/bronze" / key / info["sha256"]
        folder.mkdir(parents=True, exist_ok=True)
        for name, content in [(info["filename"], payload),
                              ("manifest.json", (json.dumps(info, indent=2) + "\n").encode())]:
            target = folder / name
            if not target.exists():
                target.write_bytes(content)
            if target.read_bytes() != content:
                raise ValueError(f"Damaged Bronze file: {target}")
        con.execute("insert into individual_sources values (?, ?)", [key, json.dumps(info)])
        con.execute(f"create temp table {key} as select * from read_csv(?, header=true, sample_size=-1)",
                    [str(folder / info["filename"])])
        if con.execute(f"select count(*) from {key}").fetchall()[0][0] != info["rows"]:
            raise ValueError(f"Unexpected row count for {key}")
    con.execute((REGISTRY.parents[1] / "sql/census_context.sql").read_text())
    for table, size in [("population_2021", 77), ("age_2021", 1540),
                        ("literacy_2021", 231), ("attainment_2021", 77)]:
        count, unique_rows = con.execute(f"""
            select count(*), count(distinct (district_code, category))
            from {table}
        """).fetchall()[0]
        if count != size or unique_rows != size:
            raise ValueError(f"Missing or duplicate geography/category in {table}")
    for key in sources:
        bad = con.execute(f"""
            select distinct dname from {key} i left join dim_district_2021 d
              on i.dist=d.district_code and i.prov=d.province_code and trim(i.dname)=d.district
            where i.gapa=0 and i.dist>0 and d.district_code is null
        """).fetchall()
        if bad:
            raise ValueError(f"Unmatched {key} geography: {bad}")
    if con.execute("select * from inconsistent_context").fetchall():
        raise ValueError("Individual counts disagree across tables")
