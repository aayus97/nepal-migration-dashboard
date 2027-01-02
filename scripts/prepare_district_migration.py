
from pathlib import Path
import pandas as pd

# 1. Set file paths
ROOT = Path(__file__).resolve().parents[1]

INPUT = (
    ROOT / "data" / "raw"
    / "census_table17_absent_households.csv"
)

OUTPUT = (
    ROOT / "data" / "processed"
    / "district_migration_2021.csv"
)

# 2. Load census data
df = pd.read_csv(INPUT)

print("Original dataset shape:", df.shape)

# 3. Select only district-level rows
districts = df[
    (df["prov"] > 0) &
    (df["dist"] > 0) &
    (df["gapa"] == 0)
].copy()

print("District rows:", len(districts))

# 4. Validate geographic records
if len(districts) != 77:
    raise ValueError(
        f"Expected 77 districts, found {len(districts)}"
    )

if districts.duplicated(["prov", "dist"]).any():
    raise ValueError("Duplicate district codes found.")

# 5. Map official province codes to current names
province_names = {
    1: "Koshi",
    2: "Madhesh",
    3: "Bagmati",
    4: "Gandaki",
    5: "Lumbini",
    6: "Karnali",
    7: "Sudurpashchim"
}

districts["province"] = districts["prov"].map(
    province_names
)

# 6. Rename columns for the dashboard
districts = districts.rename(columns={
    "dname": "district",
    "TotHhld": "total_households",
    "absntHhld": "households_with_absentee_abroad",
    "total": "people_abroad",
    "male": "male_abroad",
    "female": "female_abroad"
})

# 7. Keep useful columns
districts = districts[[
    "district",
    "province",
    "total_households",
    "households_with_absentee_abroad",
    "people_abroad",
    "male_abroad",
    "female_abroad"
]].copy()

# 8. Validate household counts
numeric_cols = [
    "total_households",
    "households_with_absentee_abroad",
    "people_abroad",
    "male_abroad",
    "female_abroad"
]

for col in numeric_cols:
    districts[col] = pd.to_numeric(
        districts[col], errors="raise"
    )

if districts[numeric_cols].isna().any().any():
    raise ValueError("Missing numeric values found.")

if (
    (districts["total_households"] <= 0).any()
    or (
        districts["households_with_absentee_abroad"]
        > districts["total_households"]
    ).any()
):
    raise ValueError("Invalid household counts found.")

# 9. Calculate household migration-related proportion
districts["household_rate_pct"] = (
    districts["households_with_absentee_abroad"]
    / districts["total_households"] * 100
)

# 10. Sort highest to lowest
districts = districts.sort_values(
    "household_rate_pct", ascending=False
)

# 11. Compare district sums with the national row
national = df.loc[
    (df["prov"] == 0) &
    (df["dist"] == 0) &
    (df["gapa"] == 0)
].iloc[0]

for column, national_column in [
    ("total_households", "TotHhld"),
    ("households_with_absentee_abroad", "absntHhld"),
    ("people_abroad", "total"),
    ("male_abroad", "male"),
    ("female_abroad", "female")
]:
    actual = districts[column].sum()
    expected = national[national_column]
    if actual != expected:
        raise ValueError(
            f"{column} sum {actual} "
            f"does not match national total {expected}"
        )

# 12. Save cleaned data
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
districts.to_csv(OUTPUT, index=False)

print("\nTOP 10 DISTRICTS:")
print(
    districts[[
        "district",
        "province",
        "household_rate_pct"
    ]].head(10).to_string(index=False)
)

print("\nSaved cleaned data to:", OUTPUT)
