import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

from dashboard_gold import ROOT, PROVINCE
from scripts.check_snapshot import check


class SnapshotTests(unittest.TestCase):
    def test_bundle_alone_cannot_validate_itself(self):
        with tempfile.TemporaryDirectory() as temp:
            data = Path(temp)
            bundle = data / "dashboard_gold"
            shutil.copytree(ROOT / "data/dashboard_gold", bundle)
            with self.assertRaisesRegex(ValueError, "No local Gold"):
                check(data)
            digest = hashlib.sha256((bundle / "manifest.json").read_bytes()).hexdigest()
            shutil.copytree(bundle, data / "gold" / digest)
            (data / "gold/current").symlink_to(digest, target_is_directory=True)
            check(data)
            path = bundle / PROVINCE
            path.write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError, "snapshot differs"):
                check(data)
            self.assertEqual(path.read_bytes(), b"stale")
