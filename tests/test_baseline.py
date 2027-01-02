import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BaselineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        project = Path(__file__).resolve().parents[1]
        self.script = root / "scripts/validate_baseline.py"
        self.raw = root / "data/raw/census_table17_absent_households.csv"
        self.districts = root / "data/processed/district_migration_2021.csv"
        self.series = root / "data/processed/nepal_remittances_pct_gdp.csv"
        self.report = root / "data/quality_reports/baseline_validation.json"
        for path in (self.script, self.raw, self.districts, self.series):
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(project / path.relative_to(root), path)

    def check_run(self, error=None):
        result = subprocess.run([sys.executable, str(self.script)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1 if error else 0, result.stderr + result.stdout)
        report = json.loads(self.report.read_text())
        self.assertEqual(report["status"], "fail" if error else "pass")
        if error:
            self.assertIn(error, report["error"])

    def test_missing_year_replaces_previous_pass(self):
        self.check_run()
        lines = self.series.read_text().splitlines(keepends=True)
        self.series.write_text("".join(line for line in lines if not line.startswith("2004,")))
        self.check_run("Missing remittance years: [2004]")

    def test_swapped_district_names_preserve_national_totals(self):
        with self.districts.open(newline="") as file:
            rows = list(csv.reader(file))
        rows[1][0], rows[2][0] = rows[2][0], rows[1][0]
        with self.districts.open("w", newline="") as file:
            csv.writer(file).writerows(rows)
        self.check_run("expected total_households")

    def test_missing_source(self):
        self.raw.unlink()
        self.check_run("Missing required input")

    def test_duplicate_year(self):
        with self.series.open("a") as file:
            file.write("\n2004,12\n")
        self.check_run("Duplicate remittance")
