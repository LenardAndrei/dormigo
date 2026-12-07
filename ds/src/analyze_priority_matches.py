import csv
import re
from pathlib import Path
from collections import Counter, defaultdict

BASE = Path("ds/data/processed")
ANALYSIS = Path("ds/analysis")

def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def tokens(value):
    return set(re.findall(r"[a-z0-9]+", (value or "").casefold()))

ingredients = read_csv(BASE / "ingredients.csv")
relationships = read_csv(BASE / "recipe_ingredient.csv")
foods = read_csv(BASE / "foods.csv")
crosswalk = read_csv(ANALYSIS / "ingredient_food_crosswalk.csv")

usage = Counter(row["ingredient_id"] for row in relationships)
status_lookup = {
    row["ingredient_id"]: row["match_status"]
    for row in crosswalk
}

weighted = defaultdict(int)
unique = Counter()

for ingredient in ingredients:
    ingredient_id = ingredient["ingredient_id"]
    status = status_lookup.get(ingredient_id, "missing")
    count = usage[ingredient_id]
    unique[status] += 1
    weighted[status] += count

print("=" * 65)
print("CROSSWALK COVERAGE BY INGREDIENT USAGE")
print("=" * 65)
print(f"Total recipe-ingredient records: {len(relationships)}")

for status in sorted(unique):
    print(
        f"{status:<25} "
        f"Unique ingredients: {unique[status]:<5} "
        f"Recipe-ingredient records: {weighted[status]}"
    )

confirmed_statuses = {"exact_unique"}
confirmed_unique = unique["exact_unique"]
confirmed_usage = weighted["exact_unique"]

print("\nSTRICT CONFIRMED COVERAGE")
print(
    f"Unique ingredient coverage: "
    f"{confirmed_unique / len(ingredients) * 100:.2f}%"
)
print(
    f"Usage-weighted coverage: "
    f"{confirmed_usage / len(relationships) * 100:.2f}%"
)

print("\nCANDIDATES FOR HIGH-USAGE UNMATCHED INGREDIENTS")
print("=" * 65)

unmatched = [
    item for item in ingredients
    if status_lookup.get(item["ingredient_id"]) == "unmatched"
]
unmatched.sort(
    key=lambda item: usage[item["ingredient_id"]],
    reverse=True
)

for ingredient in unmatched[:25]:
    name = ingredient["ingredient_name"]
    ingredient_tokens = tokens(name)

    candidates = []

    for food in foods:
        searchable = " ".join([
            food["name"],
            food["subtitle"],
            food["keywords"]
        ])
        food_tokens = tokens(searchable)
        overlap = ingredient_tokens & food_tokens

        if overlap:
            score = len(overlap) / len(ingredient_tokens)
            candidates.append((score, food, overlap))

    candidates.sort(key=lambda item: item[0], reverse=True)

    print(
        f"\n{name} | Used in {usage[ingredient['ingredient_id']]} recipes"
    )

    for score, food, overlap in candidates[:3]:
        print(
            f'  Candidate: {food["name"]} '
            f'(ID {food["product_id"]}) '
            f'| Shared terms: {", ".join(sorted(overlap))}'
        )
