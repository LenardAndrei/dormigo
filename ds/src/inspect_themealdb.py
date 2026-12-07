
import json
from collections import Counter

# Load the original raw dataset
file_path = "ds/data/raw/themealdb/all_meals_raw.json"

with open(file_path, "r", encoding="utf-8") as file:
    recipes = json.load(file)

# Inspect missing values
missing_categories = 0
missing_countries = 0
missing_instructions = 0
missing_ingredients = 0
total_ingredients = 0

category_counts = Counter()
ingredient_counts = Counter()

for recipe in recipes:
    if not recipe.get("strCategory"):
        missing_categories += 1

    if not recipe.get("strCountry"):
        missing_countries += 1

    if not recipe.get("strInstructions"):
        missing_instructions += 1

    recipe_ingredients = 0

    for i in range(1, 21):
        ingredient = recipe.get(f"strIngredient{i}")

        if ingredient and ingredient.strip():
            recipe_ingredients += 1
            total_ingredients += 1
            ingredient_counts[ingredient.strip().lower()] += 1

    if recipe_ingredients == 0:
        missing_ingredients += 1

    if recipe.get("strCategory"):
        category_counts[recipe["strCategory"]] += 1

# Display report
print("\n===== THEMEALDB DATA QUALITY REPORT =====")
print("Total recipes:", len(recipes))
print("Missing categories:", missing_categories)
print("Missing countries:", missing_countries)
print("Missing instructions:", missing_instructions)
print("Recipes without ingredients:", missing_ingredients)
print("Total ingredient entries:", total_ingredients)
print("Unique ingredient names:", len(ingredient_counts))

print("\n===== TOP 10 RECIPE CATEGORIES =====")
for category, count in category_counts.most_common(10):
    print(f"{category}: {count}")

print("\n===== TOP 10 INGREDIENTS =====")
for ingredient, count in ingredient_counts.most_common(10):
    print(f"{ingredient}: {count}")

print("\n===== INSPECTION COMPLETE =====")
