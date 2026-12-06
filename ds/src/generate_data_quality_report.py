
import csv
from pathlib import Path
from collections import Counter, defaultdict

BASE_DIR = Path("ds/data/processed")
OUTPUT_DIR = Path("ds/analysis")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

def load_csv(filename):
    with open(BASE_DIR / filename, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))

def missing_values(rows):
    if not rows:
        return {}

    return {
        column: sum(1 for row in rows if not row[column].strip())
        for column in rows[0]
        if any(not row[column].strip() for row in rows)
    }

def duplicate_groups(rows, keys):
    groups = defaultdict(list)

    for row in rows:
        key = tuple(row[column] for column in keys)
        groups[key].append(row)

    return {
        key: records
        for key, records in groups.items()
        if len(records) > 1
    }

datasets = {
    "TheMealDB": [
        "recipes.csv",
        "ingredients.csv",
        "recipe_ingredient.csv",
    ],
    "FoodKeeper": [
        "foods.csv",
        "food_categories.csv",
        "shelf_life.csv",
        "cooking_tips.csv",
        "cooking_methods.csv",
    ],
}

lines = []

def report(message=""):
    print(message)
    lines.append(message)

report("DORMIGO DATA SCIENCE")
report("CONSOLIDATED DATA QUALITY REPORT")
report("=" * 55)

all_data = {}

for dataset, filenames in datasets.items():
    report(f"\n{dataset.upper()}")
    report("-" * 55)

    for filename in filenames:
        rows = load_csv(filename)
        all_data[filename] = rows

        report(f"\nFile: {filename}")
        report(f"Total records: {len(rows)}")

        missing = missing_values(rows)

        if missing:
            report("Missing values:")
            for column, count in missing.items():
                report(f"  {column}: {count}")
        else:
            report("Missing values: None")

# TheMealDB checks
report("\nTHEMEALDB VALIDATION")
report("-" * 55)

recipes = all_data["recipes.csv"]
ingredients = all_data["ingredients.csv"]
relationships = all_data["recipe_ingredient.csv"]

recipe_ids = {row["recipe_id"] for row in recipes}
ingredient_ids = {row["ingredient_id"] for row in ingredients}

invalid_recipes = sum(
    row["recipe_id"] not in recipe_ids for row in relationships
)
invalid_ingredients = sum(
    row["ingredient_id"] not in ingredient_ids for row in relationships
)

pairs = [
    (row["recipe_id"], row["ingredient_id"])
    for row in relationships
]

pair_counts = Counter(pairs)

duplicate_groups = {
    key: count for key, count in pair_counts.items() if count > 1
}

exact_groups = 0
different_data_groups = 0

for key in duplicate_groups:
    records = [
        row for row in relationships
        if (row["recipe_id"], row["ingredient_id"]) == key
    ]

    unique_records = {
        tuple(sorted(row.items())) for row in records
    }

    if len(unique_records) == 1:
        exact_groups += 1
    else:
        different_data_groups += 1

report(f"Invalid recipe references: {invalid_recipes}")
report(f"Invalid ingredient references: {invalid_ingredients}")
report(f"Repeated recipe-ingredient groups: {len(duplicate_groups)}")
report(f"Exact duplicate groups: {exact_groups}")
report(f"Groups with different measurements: {different_data_groups}")

# FoodKeeper checks
report("\nFOODKEEPER VALIDATION")
report("-" * 55)

foods = all_data["foods.csv"]
categories = all_data["food_categories.csv"]
shelf_life = all_data["shelf_life.csv"]
cooking_tips = all_data["cooking_tips.csv"]
cooking_methods = all_data["cooking_methods.csv"]

food_ids = {row["product_id"] for row in foods}
category_ids = {row["category_id"] for row in categories}

invalid_categories = sum(
    row["category_id"] not in category_ids for row in foods
)

invalid_storage = sum(
    row["product_id"] not in food_ids for row in shelf_life
)

invalid_tips = sum(
    row["product_id"] not in food_ids for row in cooking_tips
)

invalid_methods = sum(
    row["product_id"] not in food_ids for row in cooking_methods
)

report(f"Invalid category references: {invalid_categories}")
report(f"Unmatched shelf-life references: {invalid_storage}")
report(f"Unmatched cooking tip references: {invalid_tips}")
report(f"Unmatched cooking method references: {invalid_methods}")

report("\nNOTES")
report("-" * 55)
report("1. Missing source values were preserved as blank.")
report("2. Special FoodKeeper duration values were preserved.")
report("3. Three unmatched cooking references were retained.")
report("4. Repeated TheMealDB ingredient entries were preserved.")
report("5. Raw source files were not modified.")

report("\nEND OF REPORT")

output_path = OUTPUT_DIR / "data_quality_report.txt"
output_path.write_text("\n".join(lines), encoding="utf-8")

print(f"\nReport saved to: {output_path}")
