# DORMIGO Data Science Pipeline

## 1. Project Overview

This directory contains the Data Science (DS) work for **DORMIGO: A Smart Pantry and Recipe Recommendation Mobile Application for Dormitory Students**.

The objective of Job 1 is to:

1. Acquire recipe and food-storage datasets.
2. Clean and normalize the source data into structured tables.
3. Analyze ingredient coverage, dorm equipment feasibility, food-storage guidance, and potential rescue recipes.
4. Generate analysis summaries and visualizations.
5. Export clean CSV tables as database-ready seed data for future integration.

The datasets and outputs in this directory are maintained separately from the Flutter application's existing demo data.

## 2. Data Sources

### TheMealDB
Source: https://www.themealdb.com/api.php

Used for:
- Recipes
- Ingredients
- Recipe-to-ingredient relationships

### USDA FoodKeeper
Source: https://catalog.data.gov/dataset/fsis-foodkeeper-data

Used for:
- Food products
- Food categories
- Shelf-life and storage guidance
- Cooking tips
- Cooking methods

The two sources are maintained as separate datasets. An ingredient-to-food crosswalk is used for selected analyses; it does not merge the original datasets into one table.

## 3. Directory Structure

| Directory | Purpose |
|---|---|
| `src/` | Python acquisition, cleaning, analysis, and chart scripts |
| `data/raw/` | Original downloaded source files |
| `data/processed/` | Cleaned and normalized CSV tables |
| `data/seed/` | Database-ready CSV exports, manifest, and seed documentation |
| `analysis/` | Crosswalks, review files, summaries, charts, and analysis outputs |
| `analysis/archive/` | Historical review snapshots and intermediate files |
| `exports/` | Reserved for additional deliverable exports |
| `notebooks/` | Reserved for exploratory notebooks |

## 4. Environment Setup

Python version used during development: **Python 3.12.10**.

From the repository root, install the dependencies:

```powershell
python -m pip install -r .\ds\requirements.txt
```

Current pinned dependencies:

- requests 2.34.2
- pandas 3.0.3
- matplotlib 3.10.9

Check the installed dependencies:

```powershell
python -m pip check
```

## 5. Data Acquisition and Cleaning

The raw source files are stored under `data/raw/`.

TheMealDB acquisition script:

```powershell
python .\ds\src\fetch_themealdb.py
```

Cleaning scripts:

```powershell
python .\ds\src\clean_themealdb.py
python .\ds\src\clean_foodkeeper.py
```

The cleaned tables are saved under `data/processed/`.

The current processed datasets contain:

| Table | Records | Source |
|---|---:|---|
| `recipes.csv` | 790 | TheMealDB |
| `ingredients.csv` | 946 | TheMealDB |
| `recipe_ingredient.csv` | 8,152 | TheMealDB |
| `foods.csv` | 661 | USDA FoodKeeper |
| `food_categories.csv` | 25 | USDA FoodKeeper |
| `shelf_life.csv` | 1,412 | USDA FoodKeeper |
| `cooking_tips.csv` | 93 | USDA FoodKeeper |
| `cooking_methods.csv` | 89 | USDA FoodKeeper |

## 6. Data Science Analyses

### 6.1 Ingredient Coverage

Purpose:
- Match TheMealDB ingredients to FoodKeeper food products.
- Identify confirmed, ambiguous, proposed, and unmatched ingredient mappings.
- Calculate unique ingredient coverage and usage-weighted coverage.

Main scripts:

The crosswalk-building script is for initial generation only. It overwrites
`analysis/ingredient_food_crosswalk.csv` and can erase manually reviewed
matches. Do not rerun it over the reviewed crosswalk unless you have backed
up and intentionally plan to replace those decisions.

For routine coverage analysis and chart regeneration, run:

```powershell
python .\ds\src\calculate_crosswalk_coverage.py
python .\ds\src\generate_coverage_charts.py
```

Important output:
- `analysis/ingredient_food_crosswalk.csv`
- `analysis/coverage_summary.csv`
- `analysis/unique_ingredient_coverage.png`
- `analysis/usage_weighted_coverage.png`

Current confirmed coverage:
- 107 confirmed unique ingredient mappings.
- 11.31% unique ingredient coverage.
- 36.57% usage-weighted coverage.

Only `exact_unique` and `manual_approved` mappings count as confirmed. Ambiguous and proposed matches are excluded.

### 6.2 Equipment Feasibility

Purpose:
- Evaluate whether recipes may be prepared using DORMIGO's six supported dorm equipment options:
  - Rice Cooker
  - Kettle
  - Microwave
  - Hot Plate
  - Toaster
  - Electric Pan

TheMealDB does not provide structured equipment requirements. Equipment feasibility therefore uses instruction evidence, cooking-method evidence, and manual recipe-level review.

Important outputs:
- `analysis/equipment_evidence_master.csv`
- `analysis/recipe_equipment_feasibility.csv`
- `analysis/equipment_feasibility_summary.csv`
- `analysis/equipment_feasibility.png`

The recipe-level feasibility dataset contains 790 recipe records with reviewed feasibility classifications. Seven remain marked as `needs_manual_review` because their source instructions are insufficient for a reliable decision.

Do not treat generic cookware mentions as proof that a recipe is compatible with a specific DORMIGO appliance.

The manual review CSVs and evidence master are important project artifacts. Do not overwrite them casually by rerunning evidence-building scripts.

### 6.3 Food Storage and Spoilage-Related Analysis

Purpose:
- Classify FoodKeeper storage records.
- Analyze numeric storage durations by method and food category.
- Identify short-duration storage guidance.

Main scripts:

```powershell
python .\ds\src\analyze_spoilage.py
python .\ds\src\generate_spoilage_charts.py
```

Important outputs:
- `analysis/spoilage_classification_summary.csv`
- `analysis/numeric_shelf_life_guidance.csv`
- `analysis/numeric_storage_method_summary.csv`
- `analysis/category_shelf_life_summary.csv`
- `analysis/short_duration_guidance.csv`
- `analysis/short_duration_urgency_summary.csv`

Charts:
- `analysis/spoilage_classification.png`
- `analysis/numeric_storage_method.png`
- `analysis/category_shelf_life_coverage.png`
- `analysis/short_duration_urgency.png`

Current analysis:
- 1,412 storage records.
- 1,219 numeric-duration records.
- 295 records with a maximum numeric duration of seven days or less.

The short-duration bands are analytical groupings, not official FoodKeeper urgency classifications.

This analysis describes published storage guidance. It does not measure actual spoilage events or predict the condition of a user's food.

### 6.4 Rescue Recipe Analysis

Purpose:
- Identify recipes containing confirmed ingredients with short-duration FoodKeeper guidance.
- Evaluate candidate recipes using the recipe-level equipment feasibility results.
- Generate potential rescue recipe candidates and supporting summaries.

Main scripts:

```powershell
python .\ds\src\analyze_rescue_recipes.py
python .\ds\src\generate_rescue_charts.py
```

Important outputs:
- `analysis/rescue_recipe_ingredient_matches.csv`
- `analysis/rescue_recipe_storage_scenarios.csv`
- `analysis/rescue_recipe_candidates.csv`
- `analysis/dorm_rescue_recipe_candidates.csv`
- `analysis/conditional_rescue_recipe_candidates.csv`
- `analysis/rescue_recipe_equipment_summary.csv`
- `analysis/rescue_ingredient_frequency_summary.csv`
- `analysis/rescue_storage_scenario_summary.csv`
- `analysis/rescue_recipe_summary.csv`

Charts:
- `analysis/rescue_equipment_feasibility.png`
- `analysis/rescue_ingredient_frequency.png`
- `analysis/rescue_candidate_ingredient_distribution.png`
- `analysis/rescue_storage_method_distribution.png`

Current analysis:
- 22 confirmed ingredients with short-duration guidance.
- 354 matched recipe-ingredient records.
- 285 candidate recipes.
- 154 primary dorm-compatible candidates.
- 22 conditional or alternative candidates.

These are potential candidates based on source-data matches and equipment feasibility. They are not personalized recommendations based on actual pantry inventory or verified near-expiry items.

## 7. Important Data Limitations

- TheMealDB does not provide structured equipment requirements.
- Ingredient-to-food matching is conservative. Ambiguous and proposed mappings are not treated as confirmed.
- Some FoodKeeper records contain non-numeric or incomplete storage guidance.
- FoodKeeper storage guidance is not a record of observed spoilage.
- Some source cooking-tip and cooking-method records reference product IDs absent from the FoodKeeper product table. These records are retained and documented.
- Repeated recipe-ingredient pairs are preserved rather than silently deleted.
- Seven equipment feasibility decisions remain unresolved due to insufficient source instructions.

## 8. Seed Data Exports

The database-ready CSV exports are stored in:

```text
data/seed/
```

The directory contains eight tables, totaling **12,168 data rows**, together with:

- `seed_manifest.csv`
- `README.md`

The seed files are verified against the corresponding processed CSV files using SHA-256 checksums.

See `data/seed/README.md` for table definitions, relationships, validation findings, and export limitations.

## 9. Integration Status

The CSV files are prepared for future database integration.

**They have not been imported into Supabase.** No application database schema has been created or modified through this DS pipeline.

The Flutter application's existing demo recipes and pantry seed data remain unchanged. Connecting these new datasets to the application requires a separate integration task.

## 10. Reproducibility Notes

- Run commands from the repository root.
- Preserve the original raw datasets.
- Do not overwrite manually reviewed equipment decisions without reviewing the consequences.
- Keep ambiguous ingredient mappings separate from confirmed mappings.
- Regenerate analysis outputs only after checking their input dependencies.
- Keep the seed exports synchronized with their processed source tables.
- Consult `analysis/archive/` for historical review snapshots.

The main analysis scripts can regenerate the coverage, spoilage, and rescue analysis outputs. Equipment feasibility also depends on manually reviewed evidence files and should not be treated as a completely automated pipeline.
