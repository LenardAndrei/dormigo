import csv
from pathlib import Path

source = Path("ds/analysis/equipment_direct_mention_review.csv")
output = Path("ds/analysis/equipment_direct_mention_reviewed.csv")

decisions = {
    ("Churros", "Kettle"): (
        "required_in_source_method",
        "Boils water for dough preparation; other cooking equipment is also needed."
    ),
    ("Creamy Tomato Soup", "Kettle"): (
        "optional_helper",
        "Supplies boiling water; the main soup preparation uses stovetop cooking."
    ),
    ("Jam Roly-Poly", "Kettle"): (
        "required_in_source_method",
        "Supplies boiling water for steaming; the recipe also requires an oven."
    ),
    ("Jamon & wild garlic croquetas", "Kettle"): (
        "optional_helper",
        "Blanches wild garlic; other cooking equipment is needed."
    ),
    ("Seafood fideuà", "Kettle"): (
        "optional_helper",
        "Supplies hot water for saffron; the main recipe uses stovetop cooking."
    ),
    ("Spanish rice & prawn one-pot", "Kettle"): (
        "optional_helper",
        "Boils water before the main stovetop cooking."
    ),
    ("Spinach & Ricotta Cannelloni", "Kettle"): (
        "optional_helper",
        "Blanches spinach; the recipe also requires baking."
    ),
    ("Turkish lahmacun", "Kettle"): (
        "optional_helper",
        "Blanches tomatoes; the recipe also requires an oven."
    ),

    ("Baklava with spiced nuts, ricotta & chocolate", "Microwave"): (
        "alternative",
        "Microwave or a double-boiler method can melt the chocolate."
    ),
    ("BBQ Pork Sloppy Joes", "Microwave"): (
        "optional_helper",
        "Melts butter; this preparation step can use another heating method."
    ),
    ("Cajun spiced fish tacos", "Microwave"): (
        "optional_helper",
        "Softens tortillas; this is not the main cooking method."
    ),
    ("Chocolate Caramel Crispy", "Microwave"): (
        "alternative",
        "Microwave or a pan of simmering water can melt the chocolate."
    ),
    ("Chocolate Gateau", "Microwave"): (
        "alternative",
        "Microwave or a saucepan double-boiler method can melt the chocolate."
    ),
    ("Honey Balsamic Chicken with Crispy Broccoli & Potatoes", "Microwave"): (
        "optional_helper",
        "Prepares garlic oil; the recipe also requires oven cooking."
    ),
    ("Hot Chocolate Fudge", "Microwave"): (
        "required_in_source_method",
        "The stated instructions use the microwave to melt the chocolate mixtures."
    ),
    ("Koshari", "Microwave"): (
        "optional_helper",
        "Warms chickpeas; the main recipe uses other cooking methods."
    ),
    ("Moussaka", "Microwave"): (
        "optional_helper",
        "Softens aubergine; the recipe also requires oven cooking."
    ),
    ("Nanaimo Bars", "Microwave"): (
        "required_in_source_method",
        "The stated instructions use the microwave to melt chocolate."
    ),
    ("Poutine", "Microwave"): (
        "alternative",
        "Gravy can be warmed in a saucepan or microwave."
    ),
    ("Rocky Road Fudge", "Microwave"): (
        "required_in_source_method",
        "The stated instructions use the microwave to melt the chocolate mixture."
    ),
    ("Stamppot", "Microwave"): (
        "alternative",
        "Milk can be warmed on the stove or in the microwave."
    ),
    ("Vegetarian Chilli", "Microwave"): (
        "optional_helper",
        "Heats packaged rice; the chilli itself is cooked separately."
    ),

    ("BBQ Pork Sloppy Joes", "Toaster"): (
        "false_match",
        "The instruction says toaster oven, not a standard toaster."
    ),
    ("Num Pang – Cambodian Baguette Sandwich", "Toaster"): (
        "false_match",
        "The instruction says toaster oven or broiler, not a standard toaster."
    ),
    ("Pa Amb Tomaquet (Bread with Tomato)", "Toaster"): (
        "alternative",
        "The bread can be toasted in a standard toaster or baked in an oven."
    )
}

with source.open("r", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

reviewed = []
missing = []

for row in rows:
    key = (row["recipe_name"], row["equipment"])

    if key not in decisions:
        missing.append(key)
        continue

    classification, note = decisions[key]

    row["requirement_type"] = classification
    row["review_note"] = note
    row["review_status"] = "reviewed"
    row["recipe_level_feasibility"] = "not_assessed"

    reviewed.append(row)

if missing:
    print("ERROR: Some records have no review decision:")
    for item in missing:
        print(item)
    raise SystemExit(1)

output.parent.mkdir(parents=True, exist_ok=True)

fields = list(reviewed[0].keys())

with output.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(reviewed)

print("Reviewed file created:", output)
print("Reviewed records:", len(reviewed))
print("Unique recipes:", len(set(r["recipe_id"] for r in reviewed)))

print("\nClassification counts:")
for classification in sorted(set(r["requirement_type"] for r in reviewed)):
    count = sum(r["requirement_type"] == classification for r in reviewed)
    print(f"{classification}: {count}")
