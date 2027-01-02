from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import fetch_remittances as refresh


class RefreshTests(unittest.TestCase):
    def test_bad_refresh_preserves_reference(self):
        with TemporaryDirectory() as temp, patch.object(refresh.requests, "Session") as session:
            output = Path(temp) / "series.csv"
            output.write_bytes(b"original")
            series = [{"date":str(year), "value":12} for year in range(1993,2026)]
            with patch.object(refresh, "OUTPUT", output):
                for rows in [series[:-1], series + series[:1], series[:-1]+[{"date":"2025","value":-1}]]:
                    session.return_value.get.return_value.json.return_value = [{},rows]
                    with self.assertRaises(SystemExit):
                        refresh.main()
                    self.assertEqual(output.read_bytes(), b"original")
