import csv
import re
from pathlib import Path
from collections import defaultdict

BASE = Path("ds")
PROCESSED = BASE / "data" / "processed"
ANALYSIS = BASE / "analysis"
ANALYSIS.mkdir(parents=True, exist_ok=True)

def normalize_name(value):
    value = (value or "").strip().casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())

def read_csv(filename):
    with (PROCESSED / filename).open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))

ingredients = read_csv("ingredients.csv")
foods = read_csv("foods.csv")

food_lookup = defaultdict(list)

for food in foods:
    key = normalize_name(food["name"])
    if key:
        food_lookup[key].append(food)

matches = []
unmatched = []

for ingredient in ingredients:
    key = normalize_name(ingredient["ingredient_name"])
    candidates = food_lookup.get(key, [])

    if candidates:
        for food in candidates:
            matches.append({
                "ingredient_id": ingredient["ingredient_id"],
                "ingredient_name": ingredient["ingredient_name"],
                "product_id": food["product_id"],
                "food_name": food["name"],
                "subtitle": food["subtitle"],
                "match_type": "ambiguous" if len(candidates) > 1 else "exact",
            })
    else:
        unmatched.append({
            "ingredient_id": ingredient["ingredient_id"],
            "ingredient_name": ingredient["ingredient_name"],
        })

def write_csv(filename, rows):
    if not rows:
        print(f"No records to export: {filename}")
        return

    with (ANALYSIS / filename).open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

matched_ingredients = {
    row["ingredient_id"] for row in matches
}
ambiguous_ingredients = {
    row["ingredient_id"]
    for row in matches
    if row["match_type"] == "ambiguous"
}

print("=" * 60)
print("INGREDIENT-TO-FOOD EXACT MATCH REPORT")
print("=" * 60)
print("Total recipe ingredients:", len(ingredients))
print("Total FoodKeeper food records:", len(foods))
print("Matched unique ingredients:", len(matched_ingredients))
print("Unmatched ingredients:", len(unmatched))
print("Ambiguous matched ingredients:", len(ambiguous_ingredients))
print("Total matching rows:", len(matches))

if ingredients:
    coverage = len(matched_ingredients) / len(ingredients) * 100
    print(f"Exact-match coverage: {coverage:.2f}%")

print("\nSAMPLE MATCHES:")
for row in matches[:15]:
    print(
        f'{row["ingredient_name"]} -> {row["food_name"]} '
        f'(Product ID: {row["product_id"]}, {row["match_type"]})'
    )

print("\nSAMPLE UNMATCHED INGREDIENTS:")
for row in unmatched[:25]:
    print("-", row["ingredient_name"])

write_csv("ingredient_food_exact_matches.csv", matches)
write_csv("unmatched_recipe_ingredients.csv", unmatched)

print("\nReports saved in ds/analysis/")
