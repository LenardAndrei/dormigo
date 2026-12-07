import csv
import re
from pathlib import Path

source = Path("ds/data/processed/recipes.csv")
output = Path("ds/analysis/equipment_keyword_evidence.csv")

groups = {
    "Kettle": ["kettle", "boil water"],
    "Microwave": ["microwave"],
    "Toaster": ["toaster", "toast"],
    "Hot Plate candidates": ["stove", "hob", "burner", "hot plate", "cooktop", "stovetop"],
    "Electric Pan candidates": ["frying pan", "skillet", "saucepan", "wok"],
    "Other equipment": ["oven", "air fryer", "blender", "food processor", "grill"]
}

with source.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

rows = []

for recipe in recipes:
    instructions = recipe.get("instructions") or ""

    for category, terms in groups.items():
        matches = []

        for term in terms:
            match = re.search(re.escape(term), instructions, re.IGNORECASE)
            if match:
                start = max(0, match.start() - 100)
                end = min(len(instructions), match.end() + 150)
                snippet = re.sub(r"\s+", " ", instructions[start:end])
                matches.append(f"{term}: {snippet}")

        if matches:
            rows.append({
                "recipe_id": recipe["recipe_id"],
                "recipe_name": recipe["recipe_name"],
                "equipment_category": category,
                "matched_terms": " | ".join(
                    term for term in terms
                    if re.search(re.escape(term), instructions, re.IGNORECASE)
                ),
                "evidence": " || ".join(matches),
                "review_status": "pending"
            })

output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "recipe_id",
        "recipe_name",
        "equipment_category",
        "matched_terms",
        "evidence",
        "review_status"
    ])
    writer.writeheader()
    writer.writerows(rows)

print("Equipment evidence file created.")
print("Total evidence records:", len(rows))
print("Unique recipes:", len(set(r["recipe_id"] for r in rows)))
print("Output:", output)

print("\nRecords by category:")
for category in groups:
    count = sum(r["equipment_category"] == category for r in rows)
    print(f"{category}: {count}")
