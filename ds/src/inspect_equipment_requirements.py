import csv
from pathlib import Path

path = Path("ds/data/processed/recipes.csv")

with path.open("r", encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    rows = list(reader)
    columns = reader.fieldnames

print("=" * 65)
print("RECIPE DATASET INSPECTION")
print("=" * 65)

print("\nAvailable columns:")
for column in columns:
    print("-", column)

print("\nTotal recipes:", len(rows))

print("\nSAMPLE RECIPES")
print("=" * 65)

for row in rows[:5]:
    print("\nRecipe ID:", row.get("recipe_id"))
    print("Name:", row.get("recipe_name"))
    print("Category:", row.get("category"))
    print("Instructions:", (row.get("instructions") or "")[:500])
    print("-" * 65)
