import csv
import re
from pathlib import Path

source = Path("ds/data/processed/recipes.csv")

methods = {
    "Stovetop cooking": [
        r"\bstovetop\b", r"\bstove\b", r"\bhob\b",
        r"\bburner\b", r"\bcooktop\b"
    ],
    "Pan frying / sauteing": [
        r"\bfry\b", r"\bfrying\b", r"\bpan[- ]fry\b",
        r"\bsaute\b", r"\bsauté\b"
    ],
    "Boiling / simmering": [
        r"\bboil\b", r"\bboiling\b", r"\bsimmer\b",
        r"\bsimmering\b"
    ],
    "Baking / roasting": [
        r"\bbake\b", r"\bbaking\b", r"\broast\b",
        r"\broasting\b"
    ],
    "Grilling / broiling": [
        r"\bgrill\b", r"\bgrilling\b", r"\bbroil\b",
        r"\bbroiling\b"
    ],
    "Deep frying": [
        r"\bdeep[- ]fry\b", r"\bdeep frying\b",
        r"\bdeep fryer\b"
    ],
    "Steaming": [
        r"\bsteam\b", r"\bsteaming\b", r"\bsteamer\b"
    ],
    "Microwave cooking": [
        r"\bmicrowave\b"
    ],
    "Air frying": [
        r"\bair fryer\b", r"\bair-fry\b"
    ]
}

with source.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

print("=" * 70)
print("THEMEALDB COOKING METHOD PROFILE")
print("=" * 70)
print("Total recipes:", len(recipes))

for method, patterns in methods.items():
    matched = []

    for recipe in recipes:
        instructions = (recipe.get("instructions") or "").casefold()

        if any(re.search(pattern, instructions) for pattern in patterns):
            matched.append(recipe)

    print(f"\n{method}: {len(matched)} recipes")
    print("Examples:")

    for recipe in matched[:4]:
        print(f" - {recipe['recipe_name']} (ID: {recipe['recipe_id']})")

print("\nNOTE: Categories may overlap.")
print("Mentions do not automatically establish required equipment.")
