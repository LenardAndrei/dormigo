import csv
import re
from pathlib import Path
from collections import defaultdict

BASE = Path("ds/data/processed")
OUTPUT = Path("ds/analysis")
OUTPUT.mkdir(parents=True, exist_ok=True)


def normalize(value):
    value = (value or "").strip().casefold()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def read_csv(filename):
    with (BASE / filename).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


ingredients = read_csv("ingredients.csv")
foods = read_csv("foods.csv")

food_lookup = defaultdict(list)
food_by_id = {}

for food in foods:
    food_by_id[food["product_id"]] = food
    food_lookup[normalize(food["name"])].append(food)


# Manually reviewed mappings with a clear FoodKeeper equivalent.
# These are counted as manual_approved, separately from exact matches.
approved_candidates = {
    "onion": ("294", "FoodKeeper record explicitly covers yellow, white, red, etc. onions."),
    "red onions": ("294", "FoodKeeper record explicitly includes red onions."),
    "spring onions": ("295", "FoodKeeper record specifies spring or green onions."),
    "scallions": ("295", "Scallions are used as a name for spring/green onions."),
    "ginger": ("286", "FoodKeeper record is Ginger root."),
    "garlic clove": ("285", "FoodKeeper record is generic Garlic, not garlic powder."),
    "soy sauce": ("360", "FoodKeeper record explicitly includes soy sauce."),
    "chicken stock": ("486", "FoodKeeper record explicitly includes chicken broth and stock."),
    "vanilla extract": ("530", "FoodKeeper record is Pure vanilla extract."),
    "tomato": ("306", "FoodKeeper record is Tomatoes."),
    "carrots": ("279", "FoodKeeper record explicitly includes carrots."),
    "lime": ("256", "FoodKeeper citrus record explicitly includes lime."),
    "plain flour": ("222", "FoodKeeper record specifies white flour."),
    "all purpose flour": ("222", "Mapped to white flour as the practical all-purpose flour equivalent."),
    "chilli powder": ("232", "Spelling variation: chilli/chili powder."),
    "ground pork": ("73", "FoodKeeper record specifies ground pork."),
}


# Plausible mappings retained for further review.
proposed_candidates = {
    "green chilli": ("548", "Possible broad match: hot peppers."),
    "red chilli": ("548", "Possible broad match: hot peppers."),
    "plum tomatoes": ("306", "Possible general match: tomatoes."),
    "coriander": ("506", "Possible regional name equivalent: cilantro."),
    "olive oil": ("227", "FoodKeeper oils include olive or vegetable oil."),
    "vegetable oil": ("227", "FoodKeeper oils include olive or vegetable oil."),
}


# Resolve duplicate exact-name records only when a preferred record is justified.
approved_ambiguous = {
    "garlic": (
        "285",
        "Selected generic Garlic; excludes the chopped commercial-jar entry."
    ),
}

proposed_ambiguous = {
    "potatoes": (
        "297",
        "Selected fresh potatoes; excludes instant potatoes. Retained for review."
    ),
}


crosswalk = []

for ingredient in ingredients:
    name = ingredient["ingredient_name"]
    key = normalize(name)
    exact = food_lookup.get(key, [])

    row = {
        "ingredient_id": ingredient["ingredient_id"],
        "ingredient_name": name,
        "product_id": "",
        "food_name": "",
        "match_type": "",
        "match_status": "",
        "review_note": "",
        "candidate_product_ids": "",
    }

    if len(exact) == 1:
        food = exact[0]
        row.update({
            "product_id": food["product_id"],
            "food_name": food["name"],
            "match_type": "exact_name",
            "match_status": "exact_unique",
            "review_note": "Unique normalized name match.",
            "candidate_product_ids": food["product_id"],
        })

    elif len(exact) > 1:
        if key in approved_ambiguous:
            product_id, note = approved_ambiguous[key]
            food = food_by_id[product_id]
            row.update({
                "product_id": product_id,
                "food_name": food["name"],
                "match_type": "manual_selection",
                "match_status": "manual_approved",
                "review_note": note,
                "candidate_product_ids": ";".join(
                    item["product_id"] for item in exact
                ),
            })

        elif key in proposed_ambiguous:
            product_id, note = proposed_ambiguous[key]
            food = food_by_id[product_id]
            row.update({
                "product_id": product_id,
                "food_name": food["name"],
                "match_type": "manual_selection",
                "match_status": "proposed_manual_review",
                "review_note": note,
                "candidate_product_ids": ";".join(
                    item["product_id"] for item in exact
                ),
            })

        else:
            row.update({
                "match_type": "exact_name",
                "match_status": "ambiguous_review",
                "review_note": "Multiple FoodKeeper products share this name.",
                "candidate_product_ids": ";".join(
                    item["product_id"] for item in exact
                ),
            })

    elif key in approved_candidates:
        product_id, note = approved_candidates[key]
        food = food_by_id[product_id]
        row.update({
            "product_id": product_id,
            "food_name": food["name"],
            "match_type": "manual_mapping",
            "match_status": "manual_approved",
            "review_note": note,
            "candidate_product_ids": product_id,
        })

    elif key in proposed_candidates:
        product_id, note = proposed_candidates[key]
        food = food_by_id[product_id]
        row.update({
            "product_id": product_id,
            "food_name": food["name"],
            "match_type": "manual_candidate",
            "match_status": "proposed_manual_review",
            "review_note": note,
            "candidate_product_ids": product_id,
        })

    else:
        row.update({
            "match_type": "none",
            "match_status": "unmatched",
            "review_note": "No reliable match assigned yet.",
        })

    crosswalk.append(row)


output_file = OUTPUT / "ingredient_food_crosswalk.csv"

with output_file.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=crosswalk[0].keys())
    writer.writeheader()
    writer.writerows(crosswalk)


counts = defaultdict(int)

for row in crosswalk:
    counts[row["match_status"]] += 1

print("=" * 60)
print("UPDATED INGREDIENT-FOOD CROSSWALK")
print("=" * 60)
print("Total recipe ingredients:", len(crosswalk))

for status, count in sorted(counts.items()):
    print(f"{status}: {count}")

print("\nAPPROVED MANUAL MATCHES:")
for row in crosswalk:
    if row["match_status"] == "manual_approved":
        print(
            f'{row["ingredient_name"]} -> {row["food_name"]} '
            f'(ID: {row["product_id"]})'
        )

print("\nSTILL NEEDS REVIEW:")
for row in crosswalk:
    if row["match_status"] in {
        "proposed_manual_review",
        "ambiguous_review"
    }:
        print(
            f'{row["ingredient_name"]}: {row["match_status"]} '
            f'| Candidates: {row["candidate_product_ids"]}'
        )

print("\nOutput:", output_file)
