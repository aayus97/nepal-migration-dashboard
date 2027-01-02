
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw"

# The legacy individual_table01 file actually contains housing ownership.
files = ["census_table17_absent_households.csv",
         *sorted(path.name for path in DATA_DIR.glob("Indv*.csv"))]

for filename in files:
    path = DATA_DIR / filename

    print(f"\n{'=' * 50}")
    print(f"FILE: {filename}")
    print("=" * 50)

    if not path.exists():
        print(f"File not found: {path}")
        continue

    df = pd.read_csv(path, low_memory=False)

    print("\nDATASET SHAPE:")
    print(df.shape)

    print("\nCOLUMN NAMES:")
    print(df.columns.tolist())

    print("\nFIRST 10 ROWS:")
    print(df.head(10).to_string(index=False))

    print("\nMISSING VALUES:")
    print(df.isnull().sum())
