import csv
import re
from pathlib import Path

path = Path("ds/data/processed/recipes.csv")

patterns = {
    "Rice Cooker": r"\brice cooker\b",
    "Kettle": r"\b(?:electric )?kettle\b",
    "Microwave": r"\bmicrowave\b",
    "Toaster": r"\btoaster\b",
    "Hot Plate": r"\bhot plate\b",
    "Electric Pan": r"\belectric (?:pan|skillet|frying pan)\b"
}

with path.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

print("=" * 65)
print("EXPLICIT DORMIGO EQUIPMENT MENTIONS")
print("=" * 65)

for equipment, pattern in patterns.items():
    matched = [
        r for r in recipes
        if re.search(pattern, r.get("instructions") or "", re.IGNORECASE)
    ]

    print(f"\n{equipment}: {len(matched)} recipes")

    for recipe in matched[:5]:
        print(f" - {recipe['recipe_name']} (ID: {recipe['recipe_id']})")

print("\nNote: Explicit mentions are evidence, not automatically")
print("confirmed mandatory requirements.")
