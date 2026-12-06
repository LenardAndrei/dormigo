# DORMIGO DS Seed Data

## Purpose
This directory contains cleaned, normalized CSV exports prepared for
DORMIGO's Data Science dataset and future database integration.

The exports are derived from two separate sources:
- TheMealDB: recipe, ingredient, and recipe-ingredient data.
- USDA FoodKeeper: food, category, shelf-life, cooking-tip, and cooking-method data.

These datasets remain separate. They are not a merged master table.

## Exported tables

| Table | Rows | Source |
|---|---:|---|
| recipes | 790 | TheMealDB |
| ingredients | 946 | TheMealDB |
| recipe_ingredient | 8,152 | TheMealDB |
| foods | 661 | USDA FoodKeeper |
| food_categories | 25 | USDA FoodKeeper |
| shelf_life | 1,412 | USDA FoodKeeper |
| cooking_tips | 93 | USDA FoodKeeper |
| cooking_methods | 89 | USDA FoodKeeper |

Total exported data rows: 12,168.

See `seed_manifest.csv` for table-level metadata.

## Relationships

- `recipe_ingredient.recipe_id` references `recipes.recipe_id`.
- `recipe_ingredient.ingredient_id` references `ingredients.ingredient_id`.
- `foods.category_id` references `food_categories.category_id`.
- `shelf_life.product_id` references `foods.product_id`.
- `cooking_tips.product_id` is intended to reference `foods.product_id`.
- `cooking_methods.product_id` is intended to reference `foods.product_id`.

## Validation results

- No duplicate values were found in the checked primary-key columns.
- No blank identifiers were found in the checked tables.
- The first four relationships above have zero invalid references.
- Two cooking-tip records and one cooking-method record reference product IDs
  that are absent from `foods.csv`. These source records are retained.
- The recipe-ingredient table contains 279 repeated recipe/ingredient pairs:
  51 groups with identical measurements and 228 groups with different
  measurements. All source rows are retained.

## Data handling notes

- Original source identifiers are preserved.
- Source rows are not silently deleted to force referential integrity.
- FoodKeeper storage durations and special duration units are preserved.
- Repeated recipe-ingredient rows are retained.
- Ingredient-to-food crosswalk decisions are maintained separately under
  `ds/analysis`; they are not treated as fully verified foreign keys.

## Integration status

These files are local CSV seed exports. They have not been imported into
Supabase and do not establish or modify the application's database schema.

The Flutter application's existing demo recipe and pantry seed data remain
unchanged.
