"""Fetch missing 2021 individual tables, preserving any existing files."""
import hashlib
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://censusresults.nsonepal.gov.np/files/longform-dataset/"


def fetch(folder, info, session):
    name = info["filename"]
    if Path(name).name != name or not name.startswith("Indv") or info["url"] != BASE + name:
        raise ValueError("Unexpected census source")
    path = folder / name
    if path.exists():
        payload = path.read_bytes()
    else:
        response = session.get(info["url"], timeout=(15, 90))
        response.raise_for_status()
        payload = response.content
    if hashlib.sha256(payload).hexdigest() != info["sha256"]:
        raise ValueError(f"Unexpected bytes for {name}. Review the source before proceeding.")
    if not path.exists():
        with NamedTemporaryFile(dir=folder) as temp:
            temp.write(payload)
            temp.flush()
            path.hardlink_to(temp.name)
    print(f"Verified {name}")


if __name__ == "__main__":
    registry = json.loads((ROOT / "data/individual_sources.json").read_text())
    with requests.Session() as session:
        retries = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
        session.mount("https://", HTTPAdapter(max_retries=retries))
        for record in registry.values():
            fetch(ROOT / "data/raw", record, session)
