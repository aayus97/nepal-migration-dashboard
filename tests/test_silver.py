import shutil
import tempfile
import unittest
from pathlib import Path

import duckdb

from scripts import build_silver as silver


class SilverTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.raw = self.root / silver.bronze.SOURCE
        self.reference = self.root / silver.REFERENCE
        for file in (self.raw, self.reference):
            file.parent.mkdir(parents=True)
            shutil.copyfile(silver.bronze.ROOT / file.relative_to(self.root), file)

        for source in (silver.bronze.ROOT / "data/raw").glob("Indv*.csv"):
            shutil.copyfile(source, self.raw.parent / source.name)

    def test_rebuild_and_geography(self):
        silver.build(self.root)
        path = silver.build(self.root)
        with duckdb.connect(str(path), read_only=True) as con:
            self.assertEqual(con.execute("""
                SELECT count(*), count(DISTINCT province), count(DISTINCT map_key)
                FROM dim_district_2021
            """).fetchone(), (77, 7, 77))
            self.assertEqual(dict(con.execute("""
                SELECT district_code, map_key FROM dim_district_2021
                WHERE district_code IN (43, 47, 53, 66)
            """).fetchall()), {43: "NAWALPARASI EAST", 47: "RUKUM EAST",
                                53: "NAWALPARASI WEST", 66: "RUKUM WEST"})
            self.assertEqual(con.execute("SELECT sha256 FROM source_version").fetchone(),
                             (silver.baseline.sha256(self.raw),))
            for stmt in con.extract_statements((silver.SQL_PATH / "explore.sql").read_text()):
                self.assertTrue(con.execute(stmt.query).fetchall())

    def test_rate_mismatch_preserves_previous_file(self):
        path = silver.build(self.root)
        previous = silver.baseline.sha256(path)
        lines = self.reference.read_text().splitlines()
        lines[1] = lines[1].rsplit(",", 1)[0] + ",0"
        self.reference.write_text("\n".join(lines))
        with self.assertRaisesRegex(ValueError, "Rate mismatch"):
            silver.build(self.root)
        self.assertEqual(previous, silver.baseline.sha256(path))

    def test_bad_sex_total(self):
        self.raw.write_bytes(self.raw.read_bytes().replace(b",6237,5374,863,", b",6237,5374,864,", 1))
        with self.assertRaises(duckdb.ConstraintException):
            silver.build(self.root)
        self.assertFalse((self.root / silver.DATABASE).exists())

    def test_bad_national_total(self):
        self.raw.write_bytes(self.raw.read_bytes().replace(b"6660841", b"6660842", 1))
        with self.assertRaisesRegex(ValueError, "National totals"):
            silver.build(self.root)

    def test_altered_individual_table_stops_build(self):
        path = silver.build(self.root)
        previous = silver.baseline.sha256(path)
        with (self.raw.parent / "Indv17_PopulationByLiteracyStatus.csv").open("ab") as file:
            file.write(b" ")
        with self.assertRaisesRegex(ValueError, "Indv17 source changed"):
            silver.build(self.root)
        self.assertEqual(silver.baseline.sha256(path), previous)

    def test_source_grains_and_literacy_denominator(self):
        with duckdb.connect(str(silver.build(self.root)), read_only=True) as con:
            self.assertEqual(con.execute("""
                select count(*), sum(population) from age_2021
            """).fetchall(), [(1540, 29164578)])
            self.assertEqual(con.execute("""
                select count(*), sum(literate), sum(population_5plus)
                from literacy_2021 where category=0
            """).fetchall(), [(77, 20377980, 26725295)])
