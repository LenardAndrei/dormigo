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

print("===== FOODKEEPER DUPLICATE CHECK =====")

for filename in FILES:
    with open(BASE_DIR / filename, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    print(f"\n===== {filename.upper()} =====")
    print("Total records:", len(rows))

    if filename == "foods.csv":
        keys = ["product_id"]
    elif filename == "food_categories.csv":
        keys = ["category_id"]
    elif filename == "shelf_life.csv":
        keys = [
            "product_id",
            "storage_method",
            "storage_condition"
        ]
    elif filename == "cooking_tips.csv":
        keys = ["tip_id"]
    else:
        keys = ["method_id"]

    counts = Counter(tuple(row[k] for k in keys) for row in rows)
    duplicates = [key for key, count in counts.items() if count > 1]

    print("Duplicate key groups:", len(duplicates))

    for key in duplicates[:5]:
        print("Duplicate:", key)

print("\n===== DUPLICATE CHECK COMPLETE =====")