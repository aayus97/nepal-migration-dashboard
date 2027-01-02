import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from scripts.fetch_individual import BASE, fetch


class IndividualDownloadTests(unittest.TestCase):
    def test_verified_cache_and_corruption(self):
        session = Mock()
        session.get.return_value.content = b"district"
        name = "Indv01.csv"
        info = dict(filename=name, url=BASE + name, sha256=hashlib.sha256(b"district").hexdigest())
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            target = folder / name
            fetch(folder, info, session)
            fetch(folder, info, session)
            session.get.assert_called_once()
            target.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Unexpected bytes"):
                fetch(folder, info, session)
            self.assertEqual(target.read_bytes(), b"changed")
            target.unlink()
            session.get.return_value.content = b"error page"
            with self.assertRaisesRegex(ValueError, "Unexpected bytes"):
                fetch(folder, info, session)
            self.assertFalse(target.exists())
