import csv
import re
from pathlib import Path

source = Path("ds/data/processed/recipes.csv")
output = Path("ds/analysis/recipe_cooking_method_evidence.csv")

methods = {
    "stovetop": [r"\bstovetop\b", r"\bstove\b", r"\bhob\b", r"\bburner\b", r"\bcooktop\b"],
    "pan_frying": [r"\bfry\b", r"\bfrying\b", r"\bpan[- ]fry\b", r"\bsaute\b", r"\bsauté\b"],
    "boiling_simmering": [r"\bboil\b", r"\bboiling\b", r"\bsimmer\b", r"\bsimmering\b"],
    "baking_roasting": [r"\bbake\b", r"\bbaking\b", r"\broast\b", r"\broasting\b"],
    "grilling_broiling": [r"\bgrill\b", r"\bgrilling\b", r"\bbroil\b", r"\bbroiling\b"],
    "deep_frying": [r"\bdeep[- ]fry\b",r"\bdeep frying\b(?!\s+(?:pan\b|or\s+(?:sauté|saute)\s+pan\b))",r"\bdeep fryer\b"],
    "steaming": [r"\bsteam\b", r"\bsteaming\b", r"\bsteamer\b"],
    "microwave": [r"\bmicrowave\b"],
    "air_frying": [r"\bair fryer\b", r"\bair-fry\b"]
}

with source.open("r", encoding="utf-8-sig", newline="") as f:
    recipes = list(csv.DictReader(f))

rows = []


for recipe in recipes:
    instructions = recipe.get("instructions") or ""

    # Remove ingredient-only phrases that can cause false baking matches.
    baking_text = re.sub(
        r"\bbaking\s+(?:powder|soda|flour)\b",
        "",
        instructions,
        flags=re.IGNORECASE
    )

    for method, patterns in methods.items():
        search_text = baking_text if method == "baking_roasting" else instructions

        evidence = []
        matched_terms = []

        for pattern in patterns:
            for match in re.finditer(pattern, search_text, re.IGNORECASE):
                start = max(0, match.start() - 100)
                end = min(len(search_text), match.end() + 150)

                snippet = re.sub(
                    r"\s+", " ", search_text[start:end]
                )

                evidence.append(snippet)
                matched_terms.append(match.group(0))

        if evidence:
            rows.append({
                "recipe_id": recipe["recipe_id"],
                "recipe_name": recipe["recipe_name"],
                "cooking_method": method,
                "matched_terms": " | ".join(sorted(set(matched_terms))),
                "evidence": " || ".join(evidence),
                "review_status": "pending"
            })


output.parent.mkdir(parents=True, exist_ok=True)

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=[
        "recipe_id",
        "recipe_name",
        "cooking_method",
        "matched_terms",
        "evidence",
        "review_status"
    ])
    writer.writeheader()
    writer.writerows(rows)

print("Cooking-method evidence file created:", output)
print("Total evidence records:", len(rows))
print("Unique recipes:", len(set(r["recipe_id"] for r in rows)))

print("\nRecords by cooking method:")
for method in methods:
    count = sum(r["cooking_method"] == method for r in rows)
    print(f"{method}: {count}")
