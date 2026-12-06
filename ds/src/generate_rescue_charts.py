
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[2]
ANALYSIS_DIR = ROOT / "ds" / "analysis"

candidates = pd.read_csv(
    ANALYSIS_DIR / "rescue_recipe_candidates.csv"
)

ingredient_frequency = pd.read_csv(
    ANALYSIS_DIR / "rescue_ingredient_frequency_summary.csv"
)

storage_summary = pd.read_csv(
    ANALYSIS_DIR / "rescue_storage_scenario_summary.csv"
)

plt.rcParams["figure.figsize"] = (11, 6)
plt.rcParams["axes.titlesize"] = 14
plt.rcParams["axes.labelsize"] = 11


# 1. Candidate equipment feasibility
equipment_counts = (
    candidates["equipment_feasibility"]
    .value_counts()
    .sort_values()
)

fig, ax = plt.subplots()
equipment_counts.plot(kind="barh", ax=ax)
ax.set_title("Rescue Recipe Candidates by Equipment Feasibility")
ax.set_xlabel("Number of Recipes")
ax.set_ylabel("Equipment Feasibility")
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(
    ANALYSIS_DIR / "rescue_equipment_feasibility.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close(fig)


# 2. Most frequently matched short-duration ingredients
top_ingredients = (
    ingredient_frequency
    .sort_values("matched_occurrences", ascending=True)
    .tail(15)
)

fig, ax = plt.subplots()
ax.barh(
    top_ingredients["ingredient_name"],
    top_ingredients["matched_occurrences"]
)
ax.set_title("Most Frequently Matched Short-Duration Ingredients")
ax.set_xlabel("Recipe Ingredient Occurrences")
ax.set_ylabel("Ingredient")
ax.grid(axis="x", alpha=0.3)
fig.tight_layout()
fig.savefig(
    ANALYSIS_DIR / "rescue_ingredient_frequency.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close(fig)


# 3. Candidate distribution by distinct matched ingredients
ingredient_distribution = (
    candidates["distinct_short_duration_ingredients"]
    .value_counts()
    .sort_index()
)

fig, ax = plt.subplots()
ax.bar(
    ingredient_distribution.index.astype(str),
    ingredient_distribution.values
)
ax.set_title("Rescue Candidates by Number of Matched Ingredients")
ax.set_xlabel("Distinct Short-Duration Ingredients")
ax.set_ylabel("Number of Candidate Recipes")
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(
    ANALYSIS_DIR / "rescue_candidate_ingredient_distribution.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close(fig)


# 4. FoodKeeper storage scenario distribution
storage_counts = (
    storage_summary.groupby("storage_method")[
        "matched_recipe_ingredient_records"
    ]
    .sum()
    .sort_values()
)

fig, ax = plt.subplots()
storage_counts.plot(kind="bar", ax=ax)
ax.set_title("Matched Rescue Ingredients by FoodKeeper Storage Method")
ax.set_xlabel("Storage Method")
ax.set_ylabel("Matched Storage Scenario Records")
ax.tick_params(axis="x", rotation=0)
ax.grid(axis="y", alpha=0.3)
fig.tight_layout()
fig.savefig(
    ANALYSIS_DIR / "rescue_storage_method_distribution.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close(fig)


print("=== RESCUE CHART GENERATION ===")

for filename in [
    "rescue_equipment_feasibility.png",
    "rescue_ingredient_frequency.png",
    "rescue_candidate_ingredient_distribution.png",
    "rescue_storage_method_distribution.png",
]:
    path = ANALYSIS_DIR / filename
    print(f"Saved: {filename} ({path.stat().st_size:,} bytes)")

print("\nAll rescue-analysis charts generated successfully.")
