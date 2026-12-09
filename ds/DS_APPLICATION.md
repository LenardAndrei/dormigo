# DS application: using the data in Dormigo

The DS pipeline in `ds/` cleaned and analyzed two public datasets, TheMealDB and USDA FoodKeeper. The app doesn't use either of them yet (see section 9 of `ds/README.md`). This file explains where the data fits in Dormigo and what it would change for a student.

## The problem in the current app

Households produced about 631 million tonnes of food waste in 2022, roughly 60% of the world's total (UNEP, 2024). A dorm pantry is a small piece of that. In the current app, a few things are hardcoded or guessed:

1. Every new pantry item gets an expiry date 7 days out (`lib/screens/add_food_screen.dart`). Chicken and rice get the same date.
2. The Recipes screen and Amigo only know 30 hand-written recipes (`lib/database/seed_data.dart`).
3. The Expiry Tracker shows what's about to go bad, but it doesn't suggest how to use it.

## Where the DS data helps

### Smarter expiry dates (USDA FoodKeeper)

FoodKeeper lists how long a food keeps in the pantry, fridge, and freezer. Those line up with the app's storage options (`shelf`, `fridge`, `freezer` in `lib/models/pantry_item.dart`). If a student types "Chicken breast" and picks Fridge, the app can fill in 1 day instead of 7. We take the shorter end of FoodKeeper's range, so the app never says food is safe longer than the guide does.

The data comes from `data/seed/shelf_life.csv` and the reviewed crosswalk in `analysis/ingredient_food_crosswalk.csv`. In the app, it would set the default expiry in `DraftFood` (`add_food_screen.dart`). The student can still change the date. FoodKeeper also has storage tips, like "May be left at room temperature for 1 to 2 days," which could show under the item.

### A bigger recipe list for dorm equipment (TheMealDB)

The equipment review went through all 790 TheMealDB recipes and checked whether each one can be cooked in a dorm. 352 can be made with a hot plate, kettle, microwave, or toaster, or need no cooking. That's more than ten times the current 30. Each recipe is already tagged with equipment, which is what the Recipes screen filters on (`recipes_screen.dart`).

The data comes from `analysis/recipe_equipment_feasibility.csv`, `data/seed/recipes.csv`, and `data/seed/recipe_ingredient.csv`. It could replace or extend the list in `seed_data.dart`, or go into a Supabase `recipes` table.

### Rescue recipes for food that's about to expire

The rescue analysis found 154 dorm-friendly recipes that use foods with short shelf lives. When an item has 3 days or less left, or the Waste Risk Predictor flags it, the Expiry Tracker or Amigo could suggest a recipe that uses it. Recipes that use more of the student's other pantry items would show first.

This would live in `expiry_tracker_screen.dart` and the Amigo chat (`amigo_screen.dart`). It also pairs well with the AI part. The Waste Risk Predictor tells the student which item is at risk, and this data tells them what to cook with it.

## How it would connect

The app would load the data the same way it loads the Waste Risk Predictor, as small JSON files bundled with the app. Another option is Supabase tables built from `data/seed/`.

| Data | What the app gets | Source files |
|---|---|---|
| Shelf-life lookup | food name, min and max days for shelf, fridge, and freezer, and tips (348 foods) | `shelf_life.csv`, crosswalk |
| Dorm recipe list | name, category, equipment, ingredients, image (352 recipes) | `recipe_equipment_feasibility.csv`, `recipes.csv`, `recipe_ingredient.csv` |
| Rescue index | each ingredient and the dorm recipes that use it | the recipe list above |

A few rules keep the results trustworthy. The app should only use confirmed crosswalk matches (`exact_unique` and `manual_approved`). Ambiguous ones get skipped, like "milk," which matches 5 different FoodKeeper products. For a newly added item, it should only use unopened guidance (`DOP` or `Standard`), not the "After Opening" or "After Thawing" rows. Months count as 30 days and years as 365. Recipes marked `not_feasible`, `conditional`, or `needs_manual_review` stay out of the list.

## Example

Say a student adds these items today. With the DS data, the app would suggest:

| Item | Storage | FoodKeeper says | Default expiry |
|---|---|---|---|
| Chicken breast | Fridge | 1 to 2 days | 1 day |
| Bread | Shelf | 3 to 5 days | 3 days |
| Yogurt | Fridge | 7 to 14 days | 7 days |
| Carrots | Fridge | 14 to 21 days | 14 days |
| Eggs | Fridge | no confirmed match | student sets it |

Right now every one of these would default to 7 days. That's far too long for chicken and too short for carrots.

On the chicken's last day, the Expiry Tracker could suggest one of the 10 dorm recipes that use it, such as Belgian Waterzooi Chicken (hot plate) or Vietnamese veg parcels (kettle).

## Limits

Coverage is the biggest gap. Only about 11% of ingredients have a confirmed FoodKeeper match. Everyday items like eggs, milk, and rice are still marked ambiguous, so for those the app would just ask the student. Reviewing those matches would help more than anything else.

FoodKeeper is a general guide. It doesn't know how fresh the food was when the student bought it.

Matching pantry names is simple. The app compares what the student types to the closest food name, so a typo or a brand name can miss.

TheMealDB is mostly Western food. Some recipes won't feel like normal dorm meals here, and some ingredients are hard to find locally.

None of this is built into the app yet. This file describes how the data would be used, and adding it to the Flutter screens is future work.

## References

- TheMealDB. (n.d.). *Free Meal API*. https://www.themealdb.com/api.php
- U.S. Department of Agriculture, Food Safety and Inspection Service. (n.d.). *FSIS FoodKeeper Data*. Data.gov. https://catalog.data.gov/dataset/fsis-foodkeeper-data
- FoodSafety.gov. (n.d.). *FoodKeeper App*. https://www.foodsafety.gov/keep-food-safe/foodkeeper-app
- United Nations Environment Programme. (2024). *Food Waste Index Report 2024*. https://www.unep.org/resources/publication/food-waste-index-report-2024
