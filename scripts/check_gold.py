"""Exercise the real dbt rejection path using a disposable Silver copy."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from build_gold import SILVER, GoldTestsFailed, build


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        root = Path(temp)
        gold = root / "gold"
        build(SILVER, gold)
        current = gold / "current"
        previous = current.resolve(strict=True)
        broken = root / "broken.duckdb"
        shutil.copyfile(SILVER, broken)
        with duckdb.connect(str(broken)) as db:
            db.execute("""update fact_absence_2021 set total_households = total_households + 1
                          where district_code = 51""")
        try:
            build(broken, gold)
        except GoldTestsFailed as error:
            if error.args != ("test.nepal_gold.district_metrics",):
                raise
        else:
            raise AssertionError("dbt accepted an extra household")
        if current.resolve(strict=True) != previous:
            raise AssertionError("Failed build changed the published release")
        print("PASS: dbt rejected the extra household and preserved the previous release.")
