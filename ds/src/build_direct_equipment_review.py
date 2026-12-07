import csv
import re
from pathlib import Path

source = Path("ds/data/processed/recipes.csv")
output = Path("ds/analysis/equipment_direct_mention_review.csv")

patterns = {
    "Rice Cooker": r"\brice cooker\b",
    "Kettle": r"\b(?:electric )?kettle\b",
    "Microwave": r"\bmicrowave\b",
    "Toaster": r"\btoaster\b",
    "Hot Plate": r"\bhot plate\b",
    "Electric Pan": r"\belectric (?:pan|skillet|frying pan)\b"
}

with source.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

rows = []

for recipe in recipes:
    instructions = recipe.get("instructions") or ""

    for equipment, pattern in patterns.items():
        matches = list(re.finditer(pattern, instructions, re.IGNORECASE))

        if matches:
            evidence = []
            for match in matches:
                start = max(0, match.start() - 120)
                end = min(len(instructions), match.end() + 180)
                evidence.append(
                    re.sub(r"\s+", " ", instructions[start:end])
                )

            rows.append({
                "recipe_id": recipe["recipe_id"],
                "recipe_name": recipe["recipe_name"],
                "equipment": equipment,
                "mention_count": len(matches),
                "evidence": " || ".join(evidence),
                "instructions": instructions,
                "requirement_type": "pending_review",
                "review_status": "pending"
            })

output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "recipe_id",
        "recipe_name",
        "equipment",
        "mention_count",
        "evidence",
        "instructions",
        "requirement_type",
        "review_status"
    ])
    writer.writeheader()
    writer.writerows(rows)

print("Direct-mention review file created.")
print("Total recipe-equipment records:", len(rows))
print("Unique recipes:", len(set(r["recipe_id"] for r in rows)))
print("Output:", output)
