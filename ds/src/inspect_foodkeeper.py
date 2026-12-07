
import json

FILE_PATH = "ds/data/raw/foodkeeper/foodkeeper_raw.json"

with open(FILE_PATH, "r", encoding="utf-8") as file:
    data = json.load(file)


def flatten_sheet(sheet_name):
    sheet = next(
        sheet for sheet in data["sheets"]
        if sheet["name"] == sheet_name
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
dictionary = flatten_sheet("Data Dictionary")

print("===== DATASET SUMMARY =====")
print("Total products:", len(products))
print("Total categories:", len(categories))

print("\n===== STORAGE FIELD COMPLETENESS =====")

fields = [
    "Pantry_Min",
    "Pantry_Max",
    "Pantry_Metric",
    "Refrigerate_Min",
    "Refrigerate_Max",
    "Refrigerate_Metric",
    "Freeze_Min",
    "Freeze_Max",
    "Freeze_Metric",
    "DOP_Pantry_Min",
    "DOP_Pantry_Max",
    "DOP_Pantry_Metric",
    "DOP_Refrigerate_Min",
    "DOP_Refrigerate_Max",
    "DOP_Refrigerate_Metric",
    "DOP_Freeze_Min",
    "DOP_Freeze_Max",
    "DOP_Freeze_Metric",
    "Pantry_After_Opening_Min",
    "Refrigerate_After_Opening_Min",
    "Refrigerate_After_Thawing_Min",
]

for field in fields:
    count = sum(
        1 for product in products
        if product.get(field) is not None
        and product.get(field) != ""
    )
    print(f"{field}: {count}/{len(products)} populated")


print("\n===== CATEGORY LIST =====")

for category in categories:
    print(
        category.get("Category_Name"),
        "-",
        category.get("Subcategory_Name")
    )


print("\n===== DATA DICTIONARY: STORAGE DEFINITIONS =====")

for item in dictionary:
    column = str(item.get("Column", ""))
    description = str(item.get("Description", ""))

    if any(word in column.lower() for word in [
        "pantry", "refrigerate", "freeze", "dop"
    ]):
        print(f"{column}: {description}")


print("\n===== SAMPLE PRODUCT RECORDS =====")

for product in products[:5]:
    print(
        product.get("Name"),
        "| Category ID:", product.get("Category_ID"),
        "| Refrigerate:", product.get("DOP_Refrigerate_Min"),
        "-", product.get("DOP_Refrigerate_Max"),
        product.get("DOP_Refrigerate_Metric"),
        "| Freeze:", product.get("DOP_Freeze_Min"),
        "-", product.get("DOP_Freeze_Max"),
        product.get("DOP_Freeze_Metric")
    )

print("\n===== INSPECTION COMPLETE =====")
