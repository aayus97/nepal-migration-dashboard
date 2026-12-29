
import pandas as pd
from pathlib import Path

# Locate the project folder
ROOT = Path(__file__).resolve().parents[1]

# Load the CSV data
file_path = (
    ROOT / "data" / "processed"
    / "nepal_remittances_pct_gdp.csv"
)

df = pd.read_csv(file_path)

# 1. See the first five rows
print("\nFIRST FIVE ROWS:")
print(df.head())

# 2. Dataset dimensions
print("\nDATASET SHAPE:")
print(df.shape)

# 3. Column names and data types
print("\nDATA TYPES:")
print(df.dtypes)

# 4. Check for missing values
print("\nMISSING VALUES:")
print(df.isnull().sum())

# 5. Check for duplicate years
print("\nDUPLICATE YEARS:")
print(df["year"].duplicated().sum())

# 6. Summary statistics
print("\nSUMMARY STATISTICS:")
print(df.describe())

# 7. Sort chronologically
df = df.sort_values("year").reset_index(drop=True)

# 8. Find the highest remittance-to-GDP year
highest = df.loc[df["remittances_pct_gdp"].idxmax()]

print("\nHIGHEST REMITTANCE-TO-GDP YEAR:")
print(highest)

# 9. Find the most recent available observation
latest = df.iloc[-1]

print("\nLATEST AVAILABLE YEAR:")
print(latest)

# 10. Annual change in percentage points
df["change_pp"] = df["remittances_pct_gdp"].diff()

# Only compare consecutive calendar years
df.loc[df["year"].diff() != 1, "change_pp"] = float("nan")

print("\nLATEST 10 OBSERVATIONS:")
print(df.tail(10).to_string(index=False))
