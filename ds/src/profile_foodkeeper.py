
import json
from collections import Counter

FILE_PATH = "ds/data/raw/foodkeeper/foodkeeper_raw.json"

with open(FILE_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)


def flatten_sheet(sheet_name):
    sheet = next(
        s for s in data["sheets"]
        if s["name"] == sheet_name
    )

    records = []

    for row in sheet["data"]:
        record = {}
        for item in row:
            record.update(item)
        records.append(record)

    return records


products = flatten_sheet("Product")
categories = flatten_sheet("Category")

# Check duplicate product names
name_counts = Counter(
    p["Name"].strip().casefold()
    for p in products
    if p.get("Name")
)

duplicates = {
    name: count
    for name, count in name_counts.items()
    if count > 1
}

print("===== DUPLICATE PRODUCT NAMES =====")
print("Unique product names:", len(name_counts))
print("Names appearing more than once:", len(duplicates))

for name, count in duplicates.items():
    print(name, "-", count, "records")

# Check category references
category_ids = {
    c["ID"] for c in categories
}

invalid_categories = [
    p for p in products
    if p.get("Category_ID") not in category_ids
]

print("\n===== CATEGORY REFERENCE CHECK =====")
print("Invalid category references:", len(invalid_categories))

# Check how many products have at least one storage value
storage_fields = [
    field
    for field in [
        "Pantry_Min", "Pantry_Max", "Pantry_Metric",
        "Refrigerate_Min", "Refrigerate_Max", "Refrigerate_Metric",
        "Freeze_Min", "Freeze_Max", "Freeze_Metric",
        "DOP_Pantry_Min", "DOP_Pantry_Max", "DOP_Pantry_Metric",
        "DOP_Refrigerate_Min", "DOP_Refrigerate_Max",
        "DOP_Refrigerate_Metric",
        "DOP_Freeze_Min", "DOP_Freeze_Max", "DOP_Freeze_Metric",
        "Pantry_After_Opening_Min",
        "Refrigerate_After_Opening_Min",
        "Refrigerate_After_Thawing_Min"
    ]
]

products_with_storage = [
    p for p in products
    if any(
        p.get(field) is not None and p.get(field) != ""
        for field in storage_fields
    )
]

print("\n===== STORAGE COVERAGE =====")
print("Products with at least one storage value:",
      len(products_with_storage))
print("Products without any storage value:",
      len(products) - len(products_with_storage))

print("\n===== PROFILE COMPLETE =====")


print("\n===== PRODUCT ID VALIDATION =====")

product_ids = [p.get("ID") for p in products]

print("Total IDs:", len(product_ids))
print("Unique IDs:", len(set(product_ids)))
print("Duplicate IDs:", len(product_ids) - len(set(product_ids)))

print("\n===== SAMPLE DUPLICATE PRODUCT DETAILS =====")

sample_names = ["Cheese", "Beef", "Ham", "Milk", "Rice"]

for name in sample_names:
    print(f"\n--- {name} ---")

    matching = [
        p for p in products
        if (p.get("Name") or "").strip().casefold() == name.casefold()
    ]

    for p in matching:
        print({
            "ID": p.get("ID"),
            "Name": p.get("Name"),
            "Subtitle": p.get("Name_subtitle"),
            "Keywords": p.get("Keywords"),
            "Category_ID": p.get("Category_ID"),
            "Pantry": (
                p.get("DOP_Pantry_Min"),
                p.get("DOP_Pantry_Max"),
                p.get("DOP_Pantry_Metric")
            ),
            "Refrigerate": (
                p.get("DOP_Refrigerate_Min"),
                p.get("DOP_Refrigerate_Max"),
                p.get("DOP_Refrigerate_Metric")
            ),
            "Freeze": (
                p.get("DOP_Freeze_Min"),
                p.get("DOP_Freeze_Max"),
                p.get("DOP_Freeze_Metric")
            )
        })
