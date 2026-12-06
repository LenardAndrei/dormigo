import csv
from pathlib import Path
from collections import Counter

BASE = Path("ds/data/processed")
ANALYSIS = Path("ds/analysis")

def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

ingredients = read_csv(BASE / "ingredients.csv")
relationships = read_csv(BASE / "recipe_ingredient.csv")
crosswalk = read_csv(ANALYSIS / "ingredient_food_crosswalk.csv")

usage = Counter(row["ingredient_id"] for row in relationships)

confirmed_statuses = {"exact_unique", "manual_approved"}

confirmed_ids = {
    row["ingredient_id"]
    for row in crosswalk
    if row["match_status"] in confirmed_statuses
}

confirmed_unique = len(confirmed_ids)
confirmed_relationships = sum(
    usage[ingredient_id] for ingredient_id in confirmed_ids
)

print("=" * 60)
print("UPDATED CONFIRMED COVERAGE")
print("=" * 60)

print("Total unique ingredients:", len(ingredients))
print("Total recipe-ingredient records:", len(relationships))
print("Confirmed unique ingredients:", confirmed_unique)
print("Confirmed recipe-ingredient records:", confirmed_relationships)

print(
    f"Unique ingredient coverage: "
    f"{confirmed_unique / len(ingredients) * 100:.2f}%"
)

print(
    f"Usage-weighted coverage: "
    f"{confirmed_relationships / len(relationships) * 100:.2f}%"
)

print("\nUnconfirmed recipe-ingredient records:",
      len(relationships) - confirmed_relationships)
