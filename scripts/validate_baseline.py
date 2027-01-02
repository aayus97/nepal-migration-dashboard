"""Validate published Nepal migration baseline using only Python's standard library.

Writes the latest quality report; does not modify any source data or app.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISTRICTS = ROOT / "data/processed/district_migration_2021.csv"
REMITTANCES = ROOT / "data/processed/nepal_remittances_pct_gdp.csv"
RAW_CENSUS = ROOT / "data/raw/census_table17_absent_households.csv"
REPORT = ROOT / "data/quality_reports/baseline_validation.json"

EXPECTED = {
    "districts": 77,
    "provinces": 7,
    "total_households": 6_660_841,
    "households_with_absentee_abroad": 1_555_961,
    "people_abroad": 2_190_592,
    "male_abroad": 1_799_675,
    "female_abroad": 390_917,
}


def assert_ok(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def read_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Missing required input: {path}")
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        return list(reader)


def number(value: str, field: str) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError) as error:
        raise ValueError(f"Invalid number for {field}: {value!r}") from error


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


PROVINCES = {
    "1": "Koshi", "2": "Madhesh", "3": "Bagmati", "4": "Gandaki",
    "5": "Lumbini", "6": "Karnali", "7": "Sudurpashchim",
}
COLUMNS = {
    "TotHhld": "total_households",
    "absntHhld": "households_with_absentee_abroad",
    "total": "people_abroad",
    "male": "male_abroad",
    "female": "female_abroad",
}


def reconcile_census(raw, districts, sums):
    """Compare each geography separately so a label swap cannot hide in the sum."""
    national = [r for r in raw if r["prov"] == r["dist"] == r["gapa"] == "0"]
    assert_ok(len(national) == 1, "Raw Table 17 must have one national row")
    for source, field in COLUMNS.items():
        assert_ok(int(national[0][source]) == sums[field], f"National mismatch: {field}")

    by_location = {}
    for row in raw:
        if int(row["prov"]) > 0 and int(row["dist"]) > 0 and row["gapa"] == "0":
            key = PROVINCES[row["prov"]], row["dname"].strip()
            assert_ok(key not in by_location, f"Duplicate census district: {key}")
            by_location[key] = row

    assert_ok(len(by_location) == len(districts), "Raw district count mismatch")
    for row in districts:
        key = row["province"].strip(), row["district"].strip()
        assert_ok(key in by_location, f"District missing from census: {key}")
        for source, field in COLUMNS.items():
            expected = int(by_location[key][source])
            assert_ok(number(row[field], field) == expected,
                      f"{key}: expected {field}={expected}, got {row[field]}")


def validate():
    rows = read_rows(DISTRICTS)
    fields = {
        "district", "province", "total_households",
        "households_with_absentee_abroad", "people_abroad",
        "male_abroad", "female_abroad", "household_rate_pct",
    }
    assert_ok(bool(rows) and fields.issubset(rows[0]), "Missing district CSV columns")
    assert_ok(len(rows) == EXPECTED["districts"], "Expected exactly 77 district records")
    keys = {(r["province"].strip(), r["district"].strip()) for r in rows}
    assert_ok(len(keys) == len(rows), "Duplicate or blank district identifiers")
    assert_ok(all(p and d for p, d in keys), "Blank province/district identifiers")
    assert_ok(len({p for p, _ in keys}) == EXPECTED["provinces"], "Expected 7 provinces")

    sums = dict.fromkeys(COLUMNS.values(), 0)
    for row in rows:
        vals = {col: number(row[col], col) for col in sums}
        for col, value in vals.items():
            assert_ok(value.is_finite() and value >= 0 and value == value.to_integral_value(), f"Invalid count: {col}")
            sums[col] += int(value)
        assert_ok(vals["total_households"] > 0, "Total households must be positive")
        assert_ok(0 <= vals["households_with_absentee_abroad"] <= vals["total_households"], "Invalid absentee household count")
        assert_ok(vals["male_abroad"] + vals["female_abroad"] == vals["people_abroad"], "Sex totals fail to reconcile")
        computed = 100 * vals["households_with_absentee_abroad"] / vals["total_households"]
        assert_ok(abs(computed - number(row["household_rate_pct"], "household_rate_pct")) < Decimal("0.0001"), "District percentage differs from numerator/denominator")

    for field, expected in sums.items():
        assert_ok(expected == EXPECTED[field], f"National reconciliation failed for {field}: {expected}")
    assert_ok(sums["male_abroad"] + sums["female_abroad"] == sums["people_abroad"], "National absent population does not reconcile")

    remittances = read_rows(REMITTANCES)
    assert_ok(bool(remittances) and {"year", "remittances_pct_gdp"}.issubset(remittances[0]), "Missing remittance CSV columns")
    years = [int(r["year"]) for r in remittances]
    assert_ok(len(set(years)) == len(years), "Duplicate remittance calendar years")
    missing = sorted(set(range(1993, 2026)) - set(years))
    assert_ok(not missing, f"Missing remittance years: {missing}")
    assert_ok(all(0 <= number(r["remittances_pct_gdp"], "remittances_pct_gdp") <= 100 for r in remittances), "Invalid remittances-to-GDP value")

    reconcile_census(read_rows(RAW_CENSUS), rows, sums)

    return {
        "status": "pass",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "district_rows": len(rows),
        "province_count": len({p for p, _ in keys}),
        "census_totals": sums,
        "household_absence_pct": round(sums["households_with_absentee_abroad"] / sums["total_households"] * 100, 4),
        "remittance_observations": len(years),
        "remittance_year_range": [min(years), max(years)],
        "raw_census_reconciled": True,
        "inputs_sha256": {
            str(path.relative_to(ROOT)): sha256(path)
            for path in (DISTRICTS, REMITTANCES, RAW_CENSUS)
        },
    }


def main() -> None:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    try:
        report = validate()
    except (AssertionError, OSError, ValueError, KeyError, TypeError, AttributeError,
            InvalidOperation, csv.Error) as error:
        report = {"status": "fail", "error": str(error),
                  "checked_at_utc": datetime.now(timezone.utc).isoformat()}
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["status"] == "fail":
        raise SystemExit(1)
    print(f"\nPASS — baseline validated. Report saved to {REPORT}")


if __name__ == "__main__":
    main()
