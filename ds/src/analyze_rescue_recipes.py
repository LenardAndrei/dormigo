
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# DORMIGO — Rescue Recipe Analysis
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = ROOT / "ds" / "data" / "processed"
ANALYSIS_DIR = ROOT / "ds" / "analysis"

ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

# Input files
recipes_path = PROCESSED_DIR / "recipes.csv"
recipe_ingredients_path = PROCESSED_DIR / "recipe_ingredient.csv"
crosswalk_path = ANALYSIS_DIR / "ingredient_food_crosswalk.csv"
short_duration_path = ANALYSIS_DIR / "short_duration_guidance.csv"
equipment_path = ANALYSIS_DIR / "recipe_equipment_feasibility.csv"

# Output files
ingredient_matches_path = ANALYSIS_DIR / "rescue_recipe_ingredient_matches.csv"
storage_scenarios_path = ANALYSIS_DIR / "rescue_recipe_storage_scenarios.csv"
candidates_path = ANALYSIS_DIR / "rescue_recipe_candidates.csv"
dorm_candidates_path = ANALYSIS_DIR / "dorm_rescue_recipe_candidates.csv"
conditional_candidates_path = ANALYSIS_DIR / "conditional_rescue_recipe_candidates.csv"
equipment_summary_path = ANALYSIS_DIR / "rescue_recipe_equipment_summary.csv"
ingredient_summary_path = ANALYSIS_DIR / "rescue_ingredient_frequency_summary.csv"
storage_summary_path = ANALYSIS_DIR / "rescue_storage_scenario_summary.csv"
overall_summary_path = ANALYSIS_DIR / "rescue_recipe_summary.csv"


def read_csv(path):
    if not path.exists():
        raise FileNotFoundError(f"Required input file not found: {path}")

    return pd.read_csv(path, dtype=str, keep_default_na=False)


def save_csv(dataframe, path):
    dataframe.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"Saved: {path.name} ({len(dataframe)} rows)")


def main():
    print("Loading DORMIGO datasets...")

    recipes = read_csv(recipes_path)
    recipe_ingredients = read_csv(recipe_ingredients_path)
    crosswalk = read_csv(crosswalk_path)
    short_duration = read_csv(short_duration_path)
    equipment = read_csv(equipment_path)

    # -----------------------------------------------------
    # 1. Validate required columns
    # -----------------------------------------------------

    required_columns = {
        "recipes": (recipes, ["recipe_id", "recipe_name", "category", "country"]),
        "recipe_ingredients": (
            recipe_ingredients,
            ["recipe_id", "ingredient_id", "measurement"],
        ),
        "crosswalk": (
            crosswalk,
            [
                "ingredient_id",
                "ingredient_name",
                "product_id",
                "food_name",
                "match_status",
            ],
        ),
        "short_duration": (
            short_duration,
            [
                "product_id",
                "food_name",
                "storage_method",
                "storage_condition",
                "min_duration",
                "max_duration",
                "duration_unit",
                "urgency_band",
            ],
        ),
        "equipment": (equipment, ["recipe_id", "feasibility_status"]),
    }

    for dataset_name, (dataframe, columns) in required_columns.items():
        missing = [column for column in columns if column not in dataframe.columns]

        if missing:
            raise ValueError(
                f"{dataset_name} is missing required columns: {missing}"
            )

    # -----------------------------------------------------
    # 2. Keep confirmed crosswalk matches only
    # -----------------------------------------------------

    confirmed = crosswalk[
        crosswalk["match_status"].isin(["exact_unique", "manual_approved"])
    ].copy()

    if confirmed["ingredient_id"].duplicated().any():
        duplicates = confirmed.loc[
            confirmed["ingredient_id"].duplicated(keep=False),
            "ingredient_id",
        ].unique()

        raise ValueError(
            f"Confirmed crosswalk has duplicate ingredient IDs: {duplicates}"
        )

    # Only confirmed ingredients with short-duration guidance
    short_product_ids = set(short_duration["product_id"])

    rescue_ingredients = confirmed[
        confirmed["product_id"].isin(short_product_ids)
    ].copy()

    if rescue_ingredients["ingredient_id"].duplicated().any():
        raise ValueError(
            "Short-duration ingredient mapping contains duplicate ingredient IDs."
        )

    print("\n=== CONFIRMED SHORT-DURATION INGREDIENTS ===")
    print(f"Confirmed crosswalk matches: {len(confirmed)}")
    print(f"Ingredients with short-duration guidance: {len(rescue_ingredients)}")

    # -----------------------------------------------------
    # 3. Match recipe ingredient records
    # -----------------------------------------------------

    ingredient_matches = recipe_ingredients.merge(
        rescue_ingredients[
            [
                "ingredient_id",
                "ingredient_name",
                "product_id",
                "food_name",
                "match_status",
            ]
        ],
        on="ingredient_id",
        how="inner",
        validate="many_to_one",
    )

    ingredient_matches = ingredient_matches.merge(
        recipes[
            ["recipe_id", "recipe_name", "category", "country"]
        ],
        on="recipe_id",
        how="left",
        validate="many_to_one",
    )

    if ingredient_matches["recipe_name"].eq("").any():
        raise ValueError("Some matched recipe ingredients have no recipe details.")

    ingredient_matches = ingredient_matches[
        [
            "recipe_id",
            "recipe_name",
            "category",
            "country",
            "ingredient_id",
            "ingredient_name",
            "product_id",
            "food_name",
            "measurement",
            "match_status",
        ]
    ]

    # -----------------------------------------------------
    # 4. Attach all FoodKeeper storage scenarios
    # -----------------------------------------------------
    # A product may have multiple short-duration scenarios.
    # Keep each storage method and condition as a separate row.

    guidance = short_duration.rename(
        columns={"food_name": "guidance_food_name"}
    ).copy()

    storage_scenarios = ingredient_matches.merge(
        guidance,
        on="product_id",
        how="left",
        validate="many_to_many",
    )

    if storage_scenarios["storage_method"].eq("").any():
        raise ValueError(
            "Some matched ingredients have no corresponding storage guidance."
        )

    scenario_columns = [
        "recipe_id",
        "recipe_name",
        "ingredient_id",
        "ingredient_name",
        "product_id",
        "guidance_food_name",
        "storage_method",
        "storage_condition",
        "min_duration",
        "max_duration",
        "duration_unit",
        "urgency_band",
    ]

    # Include additional guidance fields when available.
    for column in guidance.columns:
        if column not in scenario_columns and column != "product_id":
            scenario_columns.append(column)

    storage_scenarios = storage_scenarios[scenario_columns]

    # -----------------------------------------------------
    # 5. Attach recipe-level equipment feasibility
    # -----------------------------------------------------

    if equipment["recipe_id"].duplicated().any():
        raise ValueError("Equipment feasibility contains duplicate recipe IDs.")

    candidate_details = ingredient_matches.merge(
        equipment[["recipe_id", "feasibility_status"]],
        on="recipe_id",
        how="left",
        validate="many_to_one",
    )

    if candidate_details["feasibility_status"].eq("").any():
        raise ValueError(
            "Some rescue candidates have no equipment feasibility record."
        )

    # -----------------------------------------------------
    # 6. Aggregate candidate recipes
    # -----------------------------------------------------

    candidate_rows = []

    for recipe_id, group in candidate_details.groupby("recipe_id", sort=False):
        candidate_rows.append(
            {
                "recipe_id": recipe_id,
                "recipe_name": group["recipe_name"].iloc[0],
                "category": group["category"].iloc[0],
                "country": group["country"].iloc[0],
                "distinct_short_duration_ingredients": (
                    group["ingredient_id"].nunique()
                ),
                "matched_ingredient_occurrences": len(group),
                "matched_ingredient_names": "; ".join(
                    sorted(group["ingredient_name"].unique())
                ),
                "matched_foodkeeper_product_ids": "; ".join(
                    sorted(group["product_id"].unique())
                ),
                "equipment_feasibility": (
                    group["feasibility_status"].iloc[0]
                ),
            }
        )

    candidates = pd.DataFrame(candidate_rows)

    candidates = candidates.sort_values(
        by=[
            "distinct_short_duration_ingredients",
            "matched_ingredient_occurrences",
            "recipe_name",
        ],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    candidates.insert(0, "candidate_rank", range(1, len(candidates) + 1))

    # -----------------------------------------------------
    # 7. Separate primary and conditional candidates
    # -----------------------------------------------------

    primary_statuses = [
        "hot_plate_candidate",
        "kettle_candidate",
        "no_cooking_required",
    ]

    conditional_statuses = [
        "conditional_hot_plate",
        "hot_plate_alternative",
        "toaster_alternative",
    ]

    dorm_candidates = candidates[
        candidates["equipment_feasibility"].isin(primary_statuses)
    ].copy()

    dorm_candidates = dorm_candidates.reset_index(drop=True)
    dorm_candidates.insert(
        0, "dorm_candidate_rank", range(1, len(dorm_candidates) + 1)
    )

    conditional_candidates = candidates[
        candidates["equipment_feasibility"].isin(conditional_statuses)
    ].copy()

    conditional_candidates = conditional_candidates.reset_index(drop=True)
    conditional_candidates.insert(
        0, "conditional_candidate_rank",
        range(1, len(conditional_candidates) + 1)
    )

    # -----------------------------------------------------
    # 8. Generate summary tables
    # -----------------------------------------------------

    equipment_summary = (
        candidates.groupby("equipment_feasibility")
        .agg(candidate_count=("recipe_id", "nunique"))
        .reset_index()
        .sort_values("candidate_count", ascending=False)
    )

    equipment_summary["percentage"] = (
        equipment_summary["candidate_count"] / len(candidates) * 100
    ).round(2)

    ingredient_summary = (
        ingredient_matches.groupby(
            ["ingredient_id", "ingredient_name", "product_id", "food_name"]
        )
        .agg(
            matched_occurrences=("recipe_id", "size"),
            unique_recipes=("recipe_id", "nunique"),
        )
        .reset_index()
        .sort_values(
            ["matched_occurrences", "ingredient_name"],
            ascending=[False, True],
        )
    )

    storage_summary = (
        storage_scenarios.groupby(
            [
                "product_id",
                "guidance_food_name",
                "storage_method",
                "storage_condition",
                "min_duration",
                "max_duration",
                "duration_unit",
                "urgency_band",
            ],
            dropna=False,
        )
        .agg(
            matched_recipe_ingredient_records=("recipe_id", "size"),
            unique_recipes=("recipe_id", "nunique"),
        )
        .reset_index()
        .sort_values(
            ["guidance_food_name", "storage_method", "storage_condition"]
        )
    )

    overall_summary = pd.DataFrame(
        [
            ["Total source recipes", len(recipes)],
            ["Total recipe-ingredient records", len(recipe_ingredients)],
            ["Confirmed crosswalk ingredients", len(confirmed)],
            ["Confirmed ingredients with short-duration guidance", len(rescue_ingredients)],
            ["Matched recipe-ingredient records", len(ingredient_matches)],
            ["Unique rescue recipe candidates", len(candidates)],
            ["Primary dorm-compatible candidates", len(dorm_candidates)],
            ["Conditional or alternative candidates", len(conditional_candidates)],
            ["Storage scenario rows", len(storage_scenarios)],
        ],
        columns=["metric", "value"],
    )

    # -----------------------------------------------------
    # 9. Export all outputs
    # -----------------------------------------------------

    print("\n=== EXPORTING RESCUE ANALYSIS OUTPUTS ===")

    save_csv(ingredient_matches, ingredient_matches_path)
    save_csv(storage_scenarios, storage_scenarios_path)
    save_csv(candidates, candidates_path)
    save_csv(dorm_candidates, dorm_candidates_path)
    save_csv(conditional_candidates, conditional_candidates_path)
    save_csv(equipment_summary, equipment_summary_path)
    save_csv(ingredient_summary, ingredient_summary_path)
    save_csv(storage_summary, storage_summary_path)
    save_csv(overall_summary, overall_summary_path)

    # -----------------------------------------------------
    # 10. Validation report
    # -----------------------------------------------------

    print("\n=== RESCUE ANALYSIS VALIDATION ===")

    validation = {
        "Source recipes": len(recipes),
        "Confirmed crosswalk matches": len(confirmed),
        "Short-duration ingredient matches": len(rescue_ingredients),
        "Matched recipe-ingredient records": len(ingredient_matches),
        "Unique candidate recipes": len(candidates),
        "Primary dorm-compatible candidates": len(dorm_candidates),
        "Conditional or alternative candidates": len(conditional_candidates),
        "Storage scenario rows": len(storage_scenarios),
    }

    for label, value in validation.items():
        print(f"{label}: {value}")

    print("\nEquipment feasibility breakdown:")
    print(equipment_summary.to_string(index=False))

    print("\nTop 10 primary dorm-compatible candidates:")
    print(
        dorm_candidates[
            [
                "dorm_candidate_rank",
                "recipe_id",
                "recipe_name",
                "distinct_short_duration_ingredients",
                "matched_ingredient_occurrences",
                "equipment_feasibility",
            ]
        ]
        .head(10)
        .to_string(index=False)
    )

    # Compare with the previously validated PowerShell results.
    expected = {
        "Source recipes": 790,
        "Confirmed crosswalk matches": 107,
        "Short-duration ingredient matches": 22,
        "Matched recipe-ingredient records": 354,
        "Unique candidate recipes": 285,
        "Primary dorm-compatible candidates": 154,
    }

    print("\n=== CHECKPOINT COMPARISON ===")

    for label, expected_value in expected.items():
        actual_value = validation[label]
        status = "PASS" if actual_value == expected_value else "REVIEW"

        print(
            f"{status}: {label} — "
            f"expected {expected_value}, actual {actual_value}"
        )

    print("\nRescue recipe analysis completed.")


if __name__ == "__main__":
    main()
