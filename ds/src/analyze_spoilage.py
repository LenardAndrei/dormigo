
import pandas as pd
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT_DIR / "data" / "processed"
ANALYSIS_DIR = ROOT_DIR / "analysis"

ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)

NUMERIC_UNITS = {"Hours", "Days", "Weeks", "Months", "Years", "Year"}


def is_numeric(value):
    return pd.to_numeric(value, errors="coerce") is not None and pd.notna(
        pd.to_numeric(value, errors="coerce")
    )


def classify_guidance(row):
    unit = str(row["duration_unit"]).strip()
    minimum = str(row["min_duration"]).strip()
    maximum = str(row["max_duration"]).strip()
    tips = str(row["storage_tips"]).strip()

    if (
        unit in NUMERIC_UNITS
        and is_numeric(minimum)
        and is_numeric(maximum)
    ):
        return "numeric_duration"

    if unit == "Not Recommended":
        return "not_recommended"

    if unit == "Package use-by date":
        return "package_date_guidance"

    if unit == "Indefinitely":
        return "indefinite_guidance"

    if unit == "When Ripe":
        return "condition_based_guidance"

    if not unit and (
        any(char.isalpha() for char in minimum)
        or any(char.isalpha() for char in maximum)
    ):
        return "non_numeric_guidance"

    if tips:
        return "text_only_guidance"

    return "incomplete_or_other"


def main():
    print("Loading processed FoodKeeper data...")

    foods = pd.read_csv(DATA_DIR / "foods.csv", dtype=str).fillna("")
    categories = pd.read_csv(
        DATA_DIR / "food_categories.csv", dtype=str
    ).fillna("")
    shelf_life = pd.read_csv(
        DATA_DIR / "shelf_life.csv", dtype=str
    ).fillna("")

    # Classify every original storage guidance record.
    shelf_life["shelf_life_classification"] = shelf_life.apply(
        classify_guidance, axis=1
    )

    # Enrich storage records with product and category information.
    # Keep the original FoodKeeper food_name column.
    food_lookup = foods[
        ["product_id", "name", "subtitle", "category_id"]
    ].rename(columns={
        "name": "catalog_food_name"
    })

    enriched = shelf_life.merge(
        food_lookup,
        on="product_id",
        how="left",
        validate="many_to_one"
    )

    enriched = enriched.merge(
        categories,
        on="category_id",
        how="left",
        validate="many_to_one"
    )

    # Validate the enrichment.
    assert len(enriched) == len(shelf_life)
    assert enriched["food_name"].ne("").all()
    assert enriched["catalog_food_name"].ne("").all()
    assert enriched["category_name"].ne("").all()

    # Keep the original FoodKeeper product name in the output.
    enriched = enriched[[
        "product_id",
        "food_name",
        "subtitle",
        "category_id",
        "category_name",
        "subcategory_name",
        "storage_method",
        "storage_condition",
        "min_duration",
        "max_duration",
        "duration_unit",
        "storage_tips",
        "shelf_life_classification"
    ]]

    # 1. Guidance classification summary.
    classification_summary = (
        enriched.groupby("shelf_life_classification")
        .agg(
            record_count=("product_id", "size"),
            unique_products=("product_id", "nunique")
        )
        .reset_index()
        .rename(columns={
            "shelf_life_classification": "classification"
        })
        .sort_values("classification")
    )

    classification_summary.to_csv(
        ANALYSIS_DIR / "spoilage_classification_summary.csv",
        index=False
    )

    # 2. Numeric duration records.
    numeric = enriched[
        enriched["shelf_life_classification"] == "numeric_duration"
    ].copy()

    numeric["min_duration"] = pd.to_numeric(
        numeric["min_duration"], errors="raise"
    )
    numeric["max_duration"] = pd.to_numeric(
        numeric["max_duration"], errors="raise"
    )

    assert len(numeric) == 1219
    assert (numeric["min_duration"] <= numeric["max_duration"]).all()

    # Normalize Year to Years only in the analytical dataset.
    numeric["duration_unit"] = numeric["duration_unit"].replace({
        "Year": "Years"
    })

    numeric.to_csv(
        ANALYSIS_DIR / "numeric_shelf_life_guidance.csv",
        index=False
    )

    # 3. Numeric guidance by storage method.
    method_summary = (
        numeric.groupby("storage_method")
        .agg(
            record_count=("product_id", "size"),
            unique_products=("product_id", "nunique")
        )
        .reset_index()
        .sort_values("storage_method")
    )

    method_summary.to_csv(
        ANALYSIS_DIR / "numeric_storage_method_summary.csv",
        index=False
    )

    # 4. Numeric guidance coverage by food category.
    category_summary = (
        enriched.groupby("category_name")
        .agg(
            total_records=("product_id", "size"),
            numeric_records=(
                "shelf_life_classification",
                lambda values: (values == "numeric_duration").sum()
            )
        )
        .reset_index()
        .rename(columns={"category_name": "category"})
    )

    category_summary["non_numeric_records"] = (
        category_summary["total_records"]
        - category_summary["numeric_records"]
    )

    category_summary["numeric_coverage_percent"] = (
        category_summary["numeric_records"]
        / category_summary["total_records"]
        * 100
    ).round(2)

    category_summary = category_summary.sort_values(
        "total_records", ascending=False
    )

    category_summary.to_csv(
        ANALYSIS_DIR / "category_shelf_life_summary.csv",
        index=False
    )

    # 5. Short-duration guidance: Hours and Days, maximum <= 7 days.
    short_duration = numeric[
        numeric["duration_unit"].isin(["Hours", "Days"])
    ].copy()

    short_duration["max_duration_days_equivalent"] = (
        short_duration["max_duration"].where(
            short_duration["duration_unit"] == "Days",
            short_duration["max_duration"] / 24
        )
    ).round(4)

    short_duration = short_duration[
        short_duration["max_duration_days_equivalent"] <= 7
    ].copy()

    short_duration["urgency_band"] = pd.cut(
        short_duration["max_duration_days_equivalent"],
        bins=[-float("inf"), 1, 3, 7],
        labels=[
            "1_day_or_less",
            "over_1_to_3_days",
            "over_3_to_7_days"
        ],
        right=True
    )

    assert short_duration["urgency_band"].notna().all()
    assert len(short_duration) == 295

    short_duration.to_csv(
        ANALYSIS_DIR / "short_duration_guidance.csv",
        index=False
    )

    urgency_summary = (
        short_duration.groupby("urgency_band", observed=False)
        .size()
        .reindex([
            "1_day_or_less",
            "over_1_to_3_days",
            "over_3_to_7_days"
        ], fill_value=0)
        .rename("record_count")
        .reset_index()
    )

    urgency_summary["percentage"] = (
        urgency_summary["record_count"]
        / len(short_duration)
        * 100
    ).round(2)

    urgency_summary.to_csv(
        ANALYSIS_DIR / "short_duration_urgency_summary.csv",
        index=False
    )

    # Final validation and report.
    print("\n=== SPOILAGE ANALYSIS VALIDATION ===")
    print(f"Original storage records: {len(shelf_life)}")
    print(f"Enriched storage records: {len(enriched)}")
    print(f"Numeric duration records: {len(numeric)}")
    print(f"Short-duration records: {len(short_duration)}")
    print("\nClassification counts:")
    print(classification_summary.to_string(index=False))
    print("\nShort-duration bands:")
    print(urgency_summary.to_string(index=False))

    print("\nAnalysis outputs saved to:", ANALYSIS_DIR)


if __name__ == "__main__":
    main()
