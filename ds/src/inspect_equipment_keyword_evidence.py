import csv
import re
from pathlib import Path

path = Path("ds/data/processed/recipes.csv")

groups = {
    "Kettle": ["kettle", "boil water"],
    "Microwave": ["microwave"],
    "Toaster": ["toaster", "toast"],
    "Hot Plate candidates": ["stove", "hob", "burner", "hot plate", "cooktop"],
    "Electric Pan candidates": ["frying pan", "skillet", "saucepan", "wok"],
    "Other equipment": ["oven", "air fryer", "blender", "food processor", "grill"]
}

with path.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

for group, terms in groups.items():
    print("\n" + "=" * 70)
    print(group.upper())
    print("=" * 70)

    shown = 0

    for recipe in recipes:
        instructions = recipe.get("instructions") or ""

        for term in terms:
            match = re.search(re.escape(term), instructions, re.IGNORECASE)

            if match:
                start = max(0, match.start() - 100)
                end = min(len(instructions), match.end() + 150)
                snippet = re.sub(r"\s+", " ", instructions[start:end])

                print(f"\nRecipe: {recipe['recipe_name']} (ID: {recipe['recipe_id']})")
                print(f"Matched term: {term}")
                print(f"Evidence: ...{snippet}...")

                shown += 1
                break

        if shown >= 5:
            break

    if shown == 0:
        print("No examples found.")
