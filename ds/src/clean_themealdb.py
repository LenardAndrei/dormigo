
import json
import csv
import re
from pathlib import Path

# File locations
BASE_DIR = Path("ds/data")
RAW_FILE = BASE_DIR / "raw/themealdb/all_meals_raw.json"
OUTPUT_DIR = BASE_DIR / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Load original dataset
with open(RAW_FILE, "r", encoding="utf-8") as file:
    recipes = json.load(file)


def clean_text(value):
    """Trim whitespace and standardize spacing."""
    if not isinstance(value, str):
        return ""

    return re.sub(r"\s+", " ", value).strip()


# Store normalized data
clean_recipes = []
ingredient_lookup = {}
recipe_ingredient_rows = []

for recipe in recipes:
    recipe_id = clean_text(recipe.get("idMeal"))

    # Recipe table
    clean_recipes.append({
        "recipe_id": recipe_id,
        "recipe_name": clean_text(recipe.get("strMeal")),
        "category": clean_text(recipe.get("strCategory")),
        "country": clean_text(recipe.get("strCountry")),
        "instructions": clean_text(recipe.get("strInstructions")),
        "image_url": clean_text(recipe.get("strMealThumb"))
    })

    # Extract ingredients and measurements
    for i in range(1, 21):
        original_name = clean_text(
            recipe.get(f"strIngredient{i}")
        )

        measurement = clean_text(
            recipe.get(f"strMeasure{i}")
        )

        if not original_name:
            continue

        # Case-insensitive key for consistent ingredient matching
        ingredient_key = original_name.casefold()

        if ingredient_key not in ingredient_lookup:
            ingredient_id = f"ING{len(ingredient_lookup) + 1:04d}"

            ingredient_lookup[ingredient_key] = {
                "ingredient_id": ingredient_id,
                "ingredient_name": ingredient_key
            }

        ingredient_id = ingredient_lookup[ingredient_key][
            "ingredient_id"
        ]

        recipe_ingredient_rows.append({
            "recipe_id": recipe_id,
            "ingredient_id": ingredient_id,
            "measurement": measurement
        })


# Convert ingredient lookup into a list
clean_ingredients = list(ingredient_lookup.values())


def export_csv(filename, rows, columns):
    output_file = OUTPUT_DIR / filename

    with open(output_file, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved: {output_file} ({len(rows)} rows)")


# Export normalized tables
export_csv(
    "recipes.csv",
    clean_recipes,
    ["recipe_id", "recipe_name", "category",
     "country", "instructions", "image_url"]
)

export_csv(
    "ingredients.csv",
    clean_ingredients,
    ["ingredient_id", "ingredient_name"]
)

export_csv(
    "recipe_ingredient.csv",
    recipe_ingredient_rows,
    ["recipe_id", "ingredient_id", "measurement"]
)

print("\n===== CLEANING SUMMARY =====")
print("Original recipes:", len(recipes))
print("Cleaned recipes:", len(clean_recipes))
print("Unique ingredients:", len(clean_ingredients))
print("Recipe-ingredient relationships:", len(recipe_ingredient_rows))
print("\nCLEANING AND NORMALIZATION COMPLETE")
