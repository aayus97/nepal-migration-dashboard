"""Run the lesson queries against the local Silver file, read-only."""
from pathlib import Path

import duckdb

if __package__:
    from .build_silver import DATABASE
else:
    from build_silver import DATABASE

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    with duckdb.connect(str(ROOT / DATABASE), read_only=True) as con:
        for statement in con.extract_statements((ROOT / "sql/explore.sql").read_text()):
            print(statement.query.strip())
            con.sql(statement.query).show()
