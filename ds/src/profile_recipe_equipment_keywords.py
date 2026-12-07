import csv
import re
from pathlib import Path
from collections import Counter

path = Path("ds/data/processed/recipes.csv")

keywords = {
    "Rice Cooker": ["rice cooker"],
    "Kettle": ["kettle", "boil water"],
    "Microwave": ["microwave"],
    "Toaster": ["toaster", "toast"],
    "Hot Plate candidates": [
        "stove", "hob", "burner", "hot plate", "cooktop"
    ],
    "Electric Pan candidates": [
        "frying pan", "skillet", "saucepan", "wok", "sauté", "saute"
    ],
    "Other equipment": [
        "oven", "air fryer", "blender", "food processor", "grill"
    ]
}

with path.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

print("=" * 70)
print("THEMEALDB EQUIPMENT KEYWORD PROFILE")
print("=" * 70)
print("Total recipes:", len(recipes))

for category, terms in keywords.items():
    matched = []
    for recipe in recipes:
        instructions = (recipe.get("instructions") or "").casefold()
        if any(term.casefold() in instructions for term in terms):
            matched.append(recipe)

    print(f"\n{category}: {len(matched)} recipes")
    print("Sample matches:")

    for recipe in matched[:5]:
        print(
            f" - {recipe['recipe_name']} "
            f"(ID: {recipe['recipe_id']})"
        )

print("\nNOTE: Counts may overlap. Keyword matches are not confirmed")
print("equipment requirements.")
