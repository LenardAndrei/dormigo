import csv
from pathlib import Path

path = Path("ds/data/processed/foods.csv")

with path.open("r", encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        if row["product_id"] in {"222", "223", "459"}:
            print("\nID:", row["product_id"])
            print("Name:", row["name"])
            print("Subtitle:", row["subtitle"])
            print("Keywords:", row["keywords"])
