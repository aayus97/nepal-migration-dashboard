"""Compare a newly built release with the tracked snapshot without modifying either."""
from dashboard_gold import ROOT, read_release


def check(data=ROOT / "data"):
    files, raw, digest, local = read_release(data)
    if not local:
        raise ValueError("No local Gold build. Run make gold first.")
    snapshot = data / "dashboard_gold"
    expected = {**files, "manifest.json": raw}
    different = [name for name, payload in expected.items()
                 if not (snapshot/name).is_file() or (snapshot/name).read_bytes() != payload]
    if different:
        raise ValueError(f"Bundled snapshot differs: {different}. Review before running make snapshot.")
    print(f"Snapshot matches Gold release {digest[:12]} ({len(expected)} files).")


if __name__ == "__main__":
    check()
