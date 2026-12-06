import csv
from pathlib import Path
from collections import Counter

BASE = Path("ds/data/processed")
OUTPUT = Path("ds/analysis")

def read_csv(filename):
    with (BASE / filename).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

ingredients = read_csv("ingredients.csv")
relationships = read_csv("recipe_ingredient.csv")
crosswalk = read_csv("..\\..\\analysis\\ingredient_food_crosswalk.csv")

usage = Counter(row["ingredient_id"] for row in relationships)
status_lookup = {
    row["ingredient_id"]: row["match_status"]
    for row in crosswalk
}

report = []

for ingredient in ingredients:
    ingredient_id = ingredient["ingredient_id"]
    report.append({
        "ingredient_id": ingredient_id,
        "ingredient_name": ingredient["ingredient_name"],
        "recipe_count": usage[ingredient_id],
        "match_status": status_lookup.get(ingredient_id, "missing"),
    })

report.sort(key=lambda row: row["recipe_count"], reverse=True)

output_file = OUTPUT / "ingredient_usage_priority.csv"

with output_file.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=report[0].keys())
    writer.writeheader()
    writer.writerows(report)

print("=" * 60)
print("INGREDIENT USAGE PRIORITY")
print("=" * 60)

for row in report[:30]:
    print(
        f'{row["ingredient_name"]:<30} '
        f'Recipes: {row["recipe_count"]:<4} '
        f'Status: {row["match_status"]}'
    )

print("\nTotal ingredient relationships:", len(relationships))
print("Unique ingredients:", len(ingredients))
print("Saved:", output_file)
