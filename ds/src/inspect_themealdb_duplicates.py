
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

duplicates = {
    key: records
    for key, records in groups.items()
    if len(records) > 1
}

exact_duplicates = 0
repeated_pairs_with_different_data = 0

for records in duplicates.values():
    unique_records = {
        tuple(sorted(record.items()))
        for record in records
    }

    if len(unique_records) == 1:
        exact_duplicates += 1
    else:
        repeated_pairs_with_different_data += 1

print("===== DUPLICATE RELATIONSHIP INVESTIGATION =====")
print("Total relationship rows:", len(rows))
print("Duplicate recipe-ingredient pairs:", len(duplicates))
print("Exact duplicate groups:", exact_duplicates)
print("Groups with different data:", repeated_pairs_with_different_data)

print("\n===== FIRST 10 DUPLICATE GROUPS =====")

for key, records in list(duplicates.items())[:10]:
    print(f"\nRecipe ID: {key[0]} | Ingredient ID: {key[1]}")

    for record in records:
        print(record)

print("\n===== INVESTIGATION COMPLETE =====")
