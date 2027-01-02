import hashlib
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from dashboard_gold import ROOT, DISTRICT, PROVINCE, bundle, load_gold


class DashboardTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.data = Path(temp.name)
        self.snapshot = self.data / "dashboard_gold"
        shutil.copytree(ROOT / "data/dashboard_gold", self.snapshot)

    def test_bundled_dashboard_and_filter(self):
        with patch("dashboard_gold.load_gold", side_effect=lambda: load_gold(self.data)):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            self.assertFalse(app.exception or app.error)
            self.assertEqual(len(app.dataframe[-1].value), 77)
            self.assertEqual(len(app.get("plotly_chart")), 6)
            self.assertEqual(app.metric[2].value, "23.36%")
            self.assertEqual(app.metric[-2].value, "76.25%")
            app.radio[0].set_value("Population aged 15–64").run()
            app.selectbox[1].select("TAPLEJUNG").run()
            self.assertFalse(app.exception)
            self.assertTrue(any("90,733 of 110,370" in m.value for m in app.markdown))
            app.selectbox[0].select("Gandaki").run()
            self.assertFalse(app.exception or app.error)
            self.assertEqual(next(m.value for m in app.metric if m.label == "Selected area rate"), "31.42%")
            rows = app.dataframe[-1].value
            self.assertEqual(len(rows), 11)
            self.assertEqual(rows.iloc[0]["District"], "SYANGJA")
            self.assertEqual(rows.iloc[0]["Province rank"], 1)
            self.assertAlmostEqual(rows.iloc[0]["Gap vs Nepal (pp)"], 13.66, places=2)

    def test_local_precedence_and_corruption(self):
        digest = hashlib.sha256((self.snapshot / "manifest.json").read_bytes()).hexdigest()
        release = self.data / "gold" / digest
        shutil.copytree(self.snapshot, release)
        (release.parent / "current").symlink_to(digest, target_is_directory=True)
        (self.snapshot / PROVINCE).unlink()
        self.assertTrue(load_gold(self.data)[-1])
        bundle(self.data)
        self.assertTrue((self.snapshot / PROVINCE).exists())
        (release / DISTRICT).write_text("broken")
        with self.assertRaisesRegex(ValueError, "checksum"):
            load_gold(self.data)
        with patch("dashboard_gold.load_gold", side_effect=lambda: load_gold(self.data)):
            app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertTrue(app.error)
            self.assertEqual(app.slider[0].label, "Year range")
            self.assertFalse(app.selectbox)
