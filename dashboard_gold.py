"""Read one Gold release per Streamlit rerun. No warehouse runtime required."""
import hashlib
import json
from io import BytesIO
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DISTRICT = "district_analysis_2021.csv"
PROVINCE = "province_absence_2021.csv"
PUBLIC = "district_migration_2021.csv"
FILES = (DISTRICT, PROVINCE, PUBLIC)
COUNTS = ["total_households", "households_with_absentee_abroad", "people_abroad",
          "male_abroad", "female_abroad"]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read_release(data):
    current = data / "gold/current"
    local = current.exists() or current.is_symlink()
    # Resolve the pointer once so a concurrent build cannot mix two versions.
    directory = (current if local else data / "dashboard_gold").resolve(strict=True)
    raw = (directory / "manifest.json").read_bytes()
    release_id = sha(raw)
    if local and directory.name != release_id:
        raise ValueError("Gold manifest does not match its release")
    manifest = json.loads(raw)
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), dict):
        raise ValueError("Invalid Gold manifest")
    source = data / "raw/census_table17_absent_households.csv"
    if source.exists() and sha(source.read_bytes()) != manifest.get("table17_sha256"):
        raise ValueError("Gold and the census snapshot differ")
    individual = manifest.get("individual_sources")
    if not isinstance(individual, dict) or set(individual) != {"Indv01", "Indv04", "Indv17", "Indv18"}:
        raise ValueError("Missing individual census provenance")
    registry = data / "individual_sources.json"
    if registry.exists() and json.loads(registry.read_bytes()) != individual:
        raise ValueError("Gold and individual source registry differ")
    contents = {}
    for name in FILES:
        contents[name] = (directory / name).read_bytes()
        if sha(contents[name]) != manifest["files"].get(name):
            raise ValueError(f"Gold checksum mismatch for {name}")
    return contents, raw, release_id, local


def load_gold(data=ROOT / "data"):
    contents, raw, release_id, local = read_release(data)
    districts = pd.read_csv(BytesIO(contents[DISTRICT]))
    provinces = pd.read_csv(BytesIO(contents[PROVINCE]))
    context = set("""population male_population female_population population_0_14 population_15_64
        population_65plus age_15_64_pct population_5plus literate_5plus literacy_pct male_literacy_pct
        female_literacy_pct attainment_total graduate_count postgraduate_count""".split())
    common = {"province", "household_rate_pct", *COUNTS}
    for frame, size, key, extra in [
        (districts, 77, "district_code", context | {"district", "province_rank", "gap_vs_nepal_pp", "map_key"}),
        (provinces, 7, "province", {"districts"}),
    ]:
        needed = common | extra | {key}
        if not needed.issubset(frame) or len(frame) != size or frame[key].nunique() != size:
            raise ValueError("Unexpected Gold schema or geography count")
        if frame[list(needed)].isna().any().any():
            raise ValueError("Missing Gold values")
    if set(districts.province) != set(provinces.province) or districts.map_key.nunique() != 77:
        raise ValueError("Inconsistent geography keys")
    return districts, provinces, json.loads(raw), release_id, local


def bundle(data=ROOT / "data"):
    """Explicitly refresh the small, Git-trackable Streamlit snapshot."""
    contents, raw, release_id, local = read_release(data)
    if not local:
        raise ValueError("Build Gold before refreshing the dashboard snapshot")
    dest = data / "dashboard_gold"
    dest.mkdir(exist_ok=True)
    for name, payload in contents.items():
        (dest / name).write_bytes(payload)
    (dest / "manifest.json").write_bytes(raw)
    print(f"Bundled Gold release {release_id[:12]} in {dest}")


if __name__ == "__main__":
    bundle()
