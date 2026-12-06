import csv
from pathlib import Path
from collections import Counter
import matplotlib.pyplot as plt

BASE = Path("ds/data/processed")
ANALYSIS = Path("ds/analysis")
ANALYSIS.mkdir(parents=True, exist_ok=True)

def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

ingredients = read_csv(BASE / "ingredients.csv")
relationships = read_csv(BASE / "recipe_ingredient.csv")
crosswalk = read_csv(ANALYSIS / "ingredient_food_crosswalk.csv")

usage = Counter(row["ingredient_id"] for row in relationships)

statuses = [
    "exact_unique",
    "manual_approved",
    "proposed_manual_review",
    "ambiguous_review",
    "unmatched",
]

unique_counts = Counter()
usage_counts = Counter()

for row in crosswalk:
    status = row["match_status"]
    ingredient_id = row["ingredient_id"]

    unique_counts[status] += 1
    usage_counts[status] += usage[ingredient_id]

labels = [
    "Exact unique",
    "Manual approved",
    "Proposed review",
    "Ambiguous review",
    "Unmatched",
]

unique_values = [unique_counts[s] for s in statuses]
usage_values = [usage_counts[s] for s in statuses]

# Export numerical summary.
summary_file = ANALYSIS / "coverage_summary.csv"

with summary_file.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.writer(f)
    writer.writerow([
        "match_status",
        "unique_ingredients",
        "recipe_ingredient_records",
    ])

    for status in statuses:
        writer.writerow([
            status,
            unique_counts[status],
            usage_counts[status],
        ])

# Chart 1: Unique ingredient coverage.
plt.figure(figsize=(10, 6))
bars = plt.bar(labels, unique_values)

plt.title("TheMealDB Ingredient Coverage by Match Status")
plt.xlabel("Crosswalk Match Status")
plt.ylabel("Number of Unique Ingredients")
plt.xticks(rotation=20, ha="right")

for bar, value in zip(bars, unique_values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        str(value),
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.savefig(ANALYSIS / "unique_ingredient_coverage.png", dpi=300)
plt.close()

# Chart 2: Usage-weighted coverage.
plt.figure(figsize=(10, 6))
bars = plt.bar(labels, usage_values)

plt.title("TheMealDB Ingredient Occurrences by Match Status")
plt.xlabel("Crosswalk Match Status")
plt.ylabel("Number of Recipe-Ingredient Records")
plt.xticks(rotation=20, ha="right")

for bar, value in zip(bars, usage_values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        bar.get_height(),
        str(value),
        ha="center",
        va="bottom"
    )

plt.tight_layout()
plt.savefig(ANALYSIS / "usage_weighted_coverage.png", dpi=300)
plt.close()

print("=" * 60)
print("COVERAGE ANALYSIS OUTPUTS")
print("=" * 60)

for status in statuses:
    print(
        f"{status:<25} "
        f"Ingredients: {unique_counts[status]:<5} "
        f"Occurrences: {usage_counts[status]}"
    )

print("\nSaved files:")
print(ANALYSIS / "coverage_summary.csv")
print(ANALYSIS / "unique_ingredient_coverage.png")
print(ANALYSIS / "usage_weighted_coverage.png")
