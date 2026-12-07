
import json
from pathlib import Path

path = Path("ds/data/raw/themealdb/all_meals_raw.json")

with open(path, encoding="utf-8") as file:
    meals = json.load(file)

target_ids = {"53425", "52894", "53366"}

print("===== RAW THEMEALDB DUPLICATE INVESTIGATION =====")

for meal in meals:
    if str(meal.get("idMeal")) not in target_ids:
        continue

    print(f"\nRecipe: {meal.get('strMeal')}")
    print(f"Recipe ID: {meal.get('idMeal')}")

    for i in range(1, 21):
        ingredient = meal.get(f"strIngredient{i}")
        measurement = meal.get(f"strMeasure{i}")

        if ingredient and ingredient.strip():
            print({
                "ingredient": ingredient.strip(),
                "measurement": measurement.strip() if measurement else ""
            })

print("\n===== INVESTIGATION COMPLETE =====")
