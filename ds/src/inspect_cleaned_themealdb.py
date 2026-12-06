
import csv
from pathlib import Path

BASE_DIR = Path("ds/data/processed")

FILES = [
    "recipes.csv",
    "ingredients.csv",
    "recipe_ingredient.csv",
]

print("===== THEMEALDB DATA QUALITY INSPECTION =====")

data = {}

for filename in FILES:
    path = BASE_DIR / filename

    with open(path, encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    data[filename] = rows

    print(f"\n===== {filename.upper()} =====")
    print("Total rows:", len(rows))

    if not rows:
        continue

    for column in rows[0].keys():
        missing = sum(
            1 for row in rows
            if not row[column].strip()
        )

        if missing:
            print(f"{column}: {missing} missing values")

# Duplicate ID checks
print("\n===== DUPLICATE ID CHECK =====")

id_columns = {
    "recipes.csv": "recipe_id",
    "ingredients.csv": "ingredient_id",
}

for filename, id_column in id_columns.items():
    rows = data[filename]
    ids = [row[id_column] for row in rows]

    duplicates = len(ids) - len(set(ids))

    print(f"{filename} duplicate IDs: {duplicates}")

# Relationship integrity
print("\n===== RELATIONSHIP VALIDATION =====")

recipe_ids = {
    row["recipe_id"]
    for row in data["recipes.csv"]
}

ingredient_ids = {
    row["ingredient_id"]
    for row in data["ingredients.csv"]
}

relationships = data["recipe_ingredient.csv"]

invalid_recipes = sum(
    1 for row in relationships
    if row["recipe_id"] not in recipe_ids
)

invalid_ingredients = sum(
    1 for row in relationships
    if row["ingredient_id"] not in ingredient_ids
)

print("Invalid recipe references:", invalid_recipes)
print("Invalid ingredient references:", invalid_ingredients)

# Duplicate relationship checks
relationship_keys = [
    (row["recipe_id"], row["ingredient_id"])
    for row in relationships
]

duplicate_relationships = (
    len(relationship_keys) - len(set(relationship_keys))
)

print("Duplicate recipe-ingredient pairs:", duplicate_relationships)

print("\n===== INSPECTION COMPLETE =====")
