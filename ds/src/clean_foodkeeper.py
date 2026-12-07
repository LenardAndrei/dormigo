
import json
import csv
from pathlib import Path


# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path("ds/data")

RAW_FILE = BASE_DIR / "raw/foodkeeper/foodkeeper_raw.json"
OUTPUT_DIR = BASE_DIR / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def clean_value(value):
    """Clean whitespace and preserve missing values."""

    if value is None:
        return ""

    if isinstance(value, str):
        return " ".join(value.split())

    if isinstance(value, float) and value.is_integer():
        return int(value)

    return value


def flatten_sheet(data, sheet_name):
    """Convert FoodKeeper sheet rows into dictionaries."""

    sheet = next(
        s for s in data["sheets"]
        if s["name"] == sheet_name
    )

    records = []

    for row in sheet["data"]:
        record = {}

        for item in row:
            record.update(item)

        cleaned_record = {
            key: clean_value(value)
            for key, value in record.items()
        }

        records.append(cleaned_record)

    return records


def export_csv(filename, records, columns):
    """Export records to CSV."""

    output_path = OUTPUT_DIR / filename

    with open(
        output_path,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=columns,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"Exported: {output_path} ({len(records)} rows)")


# ==========================================
# LOAD RAW DATA
# ==========================================

with open(RAW_FILE, "r", encoding="utf-8") as file:
    data = json.load(file)


print("===== FOODKEEPER CLEANING STARTED =====")


# ==========================================
# 1. EXTRACT FOOD PRODUCTS
# ==========================================

products = flatten_sheet(data, "Product")

foods = []

for product in products:
    foods.append({
        "product_id": product.get("ID", ""),
        "name": product.get("Name", ""),
        "subtitle": product.get("Name_subtitle", ""),
        "keywords": product.get("Keywords", ""),
        "category_id": product.get("Category_ID", "")
    })


export_csv(
    "foods.csv",
    foods,
    [
        "product_id",
        "name",
        "subtitle",
        "keywords",
        "category_id"
    ]
)


# ==========================================
# 2. EXTRACT FOOD CATEGORIES
# ==========================================

categories = flatten_sheet(data, "Category")

food_categories = []

for category in categories:
    food_categories.append({
        "category_id": category.get("ID", ""),
        "category_name": category.get("Category_Name", ""),
        "subcategory_name": category.get("Subcategory_Name", "")
    })


export_csv(
    "food_categories.csv",
    food_categories,
    [
        "category_id",
        "category_name",
        "subcategory_name"
    ]
)


# ==========================================
# 3. NORMALIZE STORAGE GUIDANCE
# ==========================================

storage_groups = [
    {
        "prefix": "Pantry",
        "method": "Pantry",
        "condition": "Standard",
        "min": "Pantry_Min",
        "max": "Pantry_Max",
        "metric": "Pantry_Metric",
        "tips": "Pantry_tips"
    },
    {
        "prefix": "DOP_Pantry",
        "method": "Pantry",
        "condition": "DOP",
        "min": "DOP_Pantry_Min",
        "max": "DOP_Pantry_Max",
        "metric": "DOP_Pantry_Metric",
        "tips": "DOP_Pantry_tips"
    },
    {
        "prefix": "Pantry_After_Opening",
        "method": "Pantry",
        "condition": "After Opening",
        "min": "Pantry_After_Opening_Min",
        "max": "Pantry_After_Opening_Max",
        "metric": "Pantry_After_Opening_Metric",
        "tips": None
    },
    {
        "prefix": "Refrigerate",
        "method": "Refrigerate",
        "condition": "Standard",
        "min": "Refrigerate_Min",
        "max": "Refrigerate_Max",
        "metric": "Refrigerate_Metric",
        "tips": "Refrigerate_tips"
    },
    {
        "prefix": "DOP_Refrigerate",
        "method": "Refrigerate",
        "condition": "DOP",
        "min": "DOP_Refrigerate_Min",
        "max": "DOP_Refrigerate_Max",
        "metric": "DOP_Refrigerate_Metric",
        "tips": "DOP_Refrigerate_tips"
    },
    {
        "prefix": "Refrigerate_After_Opening",
        "method": "Refrigerate",
        "condition": "After Opening",
        "min": "Refrigerate_After_Opening_Min",
        "max": "Refrigerate_After_Opening_Max",
        "metric": "Refrigerate_After_Opening_Metric",
        "tips": None
    },
    {
        "prefix": "Refrigerate_After_Thawing",
        "method": "Refrigerate",
        "condition": "After Thawing",
        "min": "Refrigerate_After_Thawing_Min",
        "max": "Refrigerate_After_Thawing_Max",
        "metric": "Refrigerate_After_Thawing_Metric",
        "tips": None
    },
    {
        "prefix": "Freeze",
        "method": "Freeze",
        "condition": "Standard",
        "min": "Freeze_Min",
        "max": "Freeze_Max",
        "metric": "Freeze_Metric",
        "tips": "Freeze_Tips"
    },
    {
        "prefix": "DOP_Freeze",
        "method": "Freeze",
        "condition": "DOP",
        "min": "DOP_Freeze_Min",
        "max": "DOP_Freeze_Max",
        "metric": "DOP_Freeze_Metric",
        "tips": "DOP_Freeze_Tips"
    }
]


shelf_life = []

for product in products:

    for group in storage_groups:

        minimum = product.get(group["min"], "") if group["min"] else ""
        maximum = product.get(group["max"], "") if group["max"] else ""
        metric = product.get(group["metric"], "") if group["metric"] else ""

        tips = (
            product.get(group["tips"], "")
            if group["tips"]
            else ""
        )

        # Skip only when all storage fields are empty.
        if not any([minimum, maximum, metric, tips]):
            continue

        shelf_life.append({
            "product_id": product.get("ID", ""),
            "food_name": product.get("Name", ""),
            "storage_method": group["method"],
            "storage_condition": group["condition"],
            "min_duration": minimum,
            "max_duration": maximum,
            "duration_unit": metric,
            "storage_tips": tips
        })


export_csv(
    "shelf_life.csv",
    shelf_life,
    [
        "product_id",
        "food_name",
        "storage_method",
        "storage_condition",
        "min_duration",
        "max_duration",
        "duration_unit",
        "storage_tips"
    ]
)


# ==========================================
# 4. EXTRACT COOKING TIPS
# ==========================================

cooking_tips = flatten_sheet(data, "CookingTips")

cleaned_tips = []

for tip in cooking_tips:
    cleaned_tips.append({
        "tip_id": tip.get("ID", ""),
        "product_id": tip.get("Product_ID", ""),
        "tips": tip.get("Tips", ""),
        "safe_minimum_temperature": tip.get(
            "Safe_Minimum_Temperature", ""
        ),
        "rest_time": tip.get("Rest_Time", ""),
        "rest_time_metric": tip.get("Rest_Time_metric", "")
    })


export_csv(
    "cooking_tips.csv",
    cleaned_tips,
    [
        "tip_id",
        "product_id",
        "tips",
        "safe_minimum_temperature",
        "rest_time",
        "rest_time_metric"
    ]
)


# ==========================================
# 5. EXTRACT COOKING METHODS
# ==========================================

cooking_methods = flatten_sheet(data, "CookingMethods")

cleaned_methods = []

for method in cooking_methods:
    cleaned_methods.append({
        "method_id": method.get("ID", ""),
        "product_id": method.get("Product_ID", ""),
        "cooking_method": method.get("Cooking_Method", ""),
        "measure_from": method.get("Measure_from", ""),
        "measure_to": method.get("Measure_to", ""),
        "size_metric": method.get("Size_metric", ""),
        "cooking_temperature": method.get("Cooking_Temperature", ""),
        "timing_from": method.get("Timing_from", ""),
        "timing_to": method.get("Timing_to", ""),
        "timing_metric": method.get("Timing_metric", ""),
        "timing_per": method.get("Timing_per", "")
    })


export_csv(
    "cooking_methods.csv",
    cleaned_methods,
    [
        "method_id",
        "product_id",
        "cooking_method",
        "measure_from",
        "measure_to",
        "size_metric",
        "cooking_temperature",
        "timing_from",
        "timing_to",
        "timing_metric",
        "timing_per"
    ]
)


# ==========================================
# 6. VALIDATION
# ==========================================

food_ids = {
    food["product_id"]
    for food in foods
}

category_ids = {
    category["category_id"]
    for category in food_categories
}

invalid_category_refs = [
    food for food in foods
    if food["category_id"] not in category_ids
]

invalid_storage_refs = [
    row for row in shelf_life
    if row["product_id"] not in food_ids
]

invalid_tip_refs = [
    row for row in cleaned_tips
    if row["product_id"] not in food_ids
]

invalid_method_refs = [
    row for row in cleaned_methods
    if row["product_id"] not in food_ids
]

print("\n===== VALIDATION RESULTS =====")

print("Total food records:", len(foods))
print("Unique product IDs:", len(food_ids))
print("Total categories:", len(food_categories))
print("Total shelf-life records:", len(shelf_life))
print("Total cooking tips:", len(cleaned_tips))
print("Total cooking methods:", len(cleaned_methods))

print("Invalid category references:", len(invalid_category_refs))
print("Invalid storage references:", len(invalid_storage_refs))
print("Invalid cooking tip references:", len(invalid_tip_refs))
print("Invalid cooking method references:", len(invalid_method_refs))

print("\n===== FOODKEEPER CLEANING COMPLETE =====")
