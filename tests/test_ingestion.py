import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.ingest_table17 import ROOT, SOURCE, STORE, register


class IngestionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / SOURCE
        self.source.parent.mkdir(parents=True)
        self.original = (ROOT / SOURCE).read_bytes()

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            register(self.root)

    def test_bad_schema(self):
        for bad in (b"wrong,columns\n1,2\n", self.original.splitlines()[0] + b"\n1,2\n"):
            self.source.write_bytes(bad)
            with self.assertRaises(ValueError):
                register(self.root)
        self.assertFalse((self.root / STORE).exists())

    def test_repeat_and_revision(self):
        self.source.write_bytes(self.original)
        first = register(self.root)
        saved = first.read_bytes()
        metadata = json.loads(saved)
        self.assertEqual(metadata["sha256"], hashlib.sha256(self.original).hexdigest())
        self.assertIsNone(metadata["acquired_at_utc"])
        self.assertEqual(register(self.root).read_bytes(), saved)
        self.assertEqual(self.source.read_bytes(), self.original)
        self.source.write_bytes(self.original.replace(b"6660841", b"6660842", 1))
        second = register(self.root)
        self.assertNotEqual(first, second)
        self.assertEqual((first.parent / SOURCE.name).read_bytes(), self.original)
        self.assertEqual(len(list((self.root / STORE).iterdir())), 2)

    def test_damaged_snapshot(self):
        self.source.write_bytes(self.original)
        manifest = register(self.root)
        (manifest.parent / SOURCE.name).write_bytes(b"damaged")
        with self.assertRaises(ValueError):
            register(self.root)
