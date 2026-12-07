
import csv
from pathlib import Path
from collections import defaultdict

path = Path("ds/data/processed/recipe_ingredient.csv")

with open(path, encoding="utf-8-sig", newline="") as file:
    rows = list(csv.DictReader(file))

groups = defaultdict(list)

for row in rows:
    key = (row["recipe_id"], row["ingredient_id"])
    groups[key].append(row)

exact_duplicates = []

for key, records in groups.items():
    if len(records) > 1:
        unique_records = {
            tuple(sorted(record.items()))
            for record in records
        }

        if len(unique_records) == 1:
            exact_duplicates.append((key, records))

print("===== EXACT DUPLICATE RECORDS =====")
print("Exact duplicate groups:", len(exact_duplicates))

for key, records in exact_duplicates[:15]:
    print(f"\nRecipe ID: {key[0]} | Ingredient ID: {key[1]}")
    print("Occurrences:", len(records))
    print("Record:", records[0])

print("\n===== INSPECTION COMPLETE =====")
