"""Run from the project root with .venv/bin/python scripts/practice_sql.py 1"""
import argparse
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
TASKS = [
    ("Show the 10 highest district rates.", "ORDER BY household_rate_pct DESC, district LIMIT 10"),
    ("Show all districts above 30%.", "Replace LIMIT with WHERE before ORDER BY. Use > 30."),
    ("Show province, number of districts, total people abroad. Sort by people descending.",
     "GROUP BY province. COUNT(*) counts rows. SUM(people_abroad) counts people."),
    ("Show all districts above the national household rate.",
     "Use WHERE household_rate_pct > (SELECT 100.0 * SUM(households_with_absentee_abroad) / SUM(total_households) FROM district_migration_2021)."),
    ("Show district and gap above Nepal in percentage points, rounded to 2 decimals. Largest first.",
     "Use WITH national AS (...) and CROSS JOIN its one row. Subtract before rounding."),
    ("Show province, district and rate rounded to 2 decimals for each province leader. Sort by province.",
     "Use QUALIFY rank() OVER (PARTITION BY province ORDER BY household_rate_pct DESC) = 1."),
]


def practice(db, index, reveal):
    queries = db.extract_statements((ROOT / "sql/analytical.sql").read_text())
    answer = queries[index].query.strip()
    expected = db.execute(answer).fetchall()
    task, hint = TASKS[index]
    print(f"\nExercise {index + 1}. {task}")
    print("Use district_migration_2021.")
    if index in (0, 1, 3):
        print("Return district, province, round(household_rate_pct, 2). Sort by raw rate descending, then district.")
    if reveal:
        print(answer)
        db.sql(answer).show(max_rows=100)
        return
    print("End SQL with ; or type hint, schema, reset, answer or quit on a separate line.")
    lines = []
    while True:
        try:
            line = input("... " if lines else "sql> ").strip()
        except (EOFError, KeyboardInterrupt):
            return
        command = line.lower()
        if command == "quit":
            return
        if command == "reset":
            lines.clear()
            continue
        if command == "schema":
            db.sql("DESCRIBE district_migration_2021").show()
            continue
        if command == "hint":
            print(hint)
            continue
        if command == "answer":
            print(answer)
            db.sql(answer).show(max_rows=100)
            continue
        lines.append(line)
        if not line.endswith(";"):
            continue
        query = "\n".join(lines)
        lines.clear()
        try:
            statements = db.extract_statements(query)
            if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
                print("Enter one SELECT or WITH query at a time.")
                continue
            result = db.sql(query).limit(1000)
            result.show(max_rows=100)
            actual = result.fetchall()
        except duckdb.Error as error:
            print(error)
            continue
        if actual == expected:
            print("Matched all rows in order. Try another query or type quit.")
        elif len(actual) != len(expected):
            print(f"Got {len(actual)} rows. Target is {len(expected)}. Check filters and grouping.")
        else:
            mismatch = next(i for i, pair in enumerate(zip(actual, expected)) if pair[0] != pair[1])
            print(f"First difference at row {mismatch + 1}. Expected {expected[mismatch]}. Check columns, order and rounding.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exercise", type=int, choices=range(1, len(TASKS) + 1), nargs="?", default=1)
    parser.add_argument("--answer", action="store_true", help="Print the worked query and all rows")
    args = parser.parse_args()
    with duckdb.connect(str(ROOT / "data/silver/nepal_2021.duckdb"), read_only=True) as db:
        practice(db, args.exercise - 1, args.answer)
