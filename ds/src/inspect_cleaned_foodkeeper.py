import csv
from pathlib import Path
from collections import Counter

BASE_DIR = Path("ds/data/processed")

FILES = [
    "foods.csv",
    "food_categories.csv",
    "shelf_life.csv",
    "cooking_tips.csv",
    "cooking_methods.csv",
]

print("===== FOODKEEPER DATA QUALITY INSPECTION =====")

for filename in FILES:
    path = BASE_DIR / filename

    with open(path, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    print(f"\n===== {filename.upper()} =====")
    print("Total rows:", len(rows))

    if not rows:
        continue

    columns = rows[0].keys()

    for column in columns:
        missing = sum(
            1 for row in rows
            if not row[column].strip()
        )

        if missing > 0:
            print(f"{column}: {missing} missing values")

    if filename == "shelf_life.csv":
        print("\nStorage methods:")
        print(Counter(row["storage_method"] for row in rows))

        print("\nStorage conditions:")
        print(Counter(row["storage_condition"] for row in rows))

        print("\nDuration units:")
        print(Counter(row["duration_unit"] for row in rows))

print("\n===== INSPECTION COMPLETE =====")