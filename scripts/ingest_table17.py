"""Register a local Table 17 CSV without modifying the original."""
import csv
import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("data/raw/census_table17_absent_households.csv")
STORE = Path("data/bronze/nso_2021_table17")
HEADER = "prov dist gapa provname dname gapaname TotHhld absntHhld total male female AbsntHhldnotstd".split()


def register(root=ROOT):
    # Read once so the fingerprint and the saved copy describe the same bytes.
    payload = (root / SOURCE).read_bytes()
    digest = hashlib.sha256(payload).hexdigest()
    rows = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("Unexpected Table 17 header")
    count = 0
    for count, row in enumerate(rows, start=1):
        if len(row) != len(HEADER):
            raise ValueError(f"Wrong column count at record {count}")
    if not count:
        raise ValueError("Empty Table 17 dataset")

    version = root / STORE / digest
    manifest = version / "manifest.json"
    metadata = {
        "source": "Nepal National Statistics Office, Census Table 17",
        "source_url": "https://censusresults.nsonepal.gov.np/downloads/census-dataset",
        "reference_year": 2021,
        "acquired_at_utc": None,
        "input_path": str(SOURCE),
        "snapshot": SOURCE.name,
        "sha256": digest,
        "bytes": len(payload),
        "rows": count,
    }
    if version.exists():
        saved = json.loads(manifest.read_text(encoding="utf-8"))
        if ((version / SOURCE.name).read_bytes() != payload
                or any(saved.get(k) != v for k, v in metadata.items())
                or not saved.get("registered_at_utc")):
            raise ValueError(f"Stored version failed verification: {version}")
        return manifest

    metadata["registered_at_utc"] = datetime.now(timezone.utc).isoformat()
    version.parent.mkdir(parents=True, exist_ok=True)
    # Publish the CSV and its manifest together only after both writes succeed.
    with TemporaryDirectory(dir=version.parent) as folder:
        staging = Path(folder)
        (staging / SOURCE.name).write_bytes(payload)
        (staging / manifest.name).write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
        staging.rename(version)
    return manifest


if __name__ == "__main__":
    print("Verified Table 17 version:", register())
