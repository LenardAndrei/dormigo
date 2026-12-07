import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

base = Path(__file__).resolve().parents[1]
summary_path = base / "analysis" / "equipment_feasibility_summary.csv"
output_path = base / "analysis" / "equipment_feasibility.png"

df = pd.read_csv(summary_path)
df = df.sort_values("recipe_count", ascending=True)

labels = (
    df["feasibility_status"]
    .str.replace("_", " ", regex=False)
    .str.title()
)

fig, ax = plt.subplots(figsize=(11, 7))

bars = ax.barh(labels, df["recipe_count"])

ax.set_title(
    "Recipe Equipment Feasibility",
    fontsize=15,
    pad=15
)
ax.set_xlabel("Number of Recipes")
ax.set_ylabel("Feasibility Status")
ax.set_xlim(0, max(df["recipe_count"]) * 1.18)
ax.grid(axis="x", linestyle="--", alpha=0.35)
ax.set_axisbelow(True)

for bar, count, percentage in zip(
    bars,
    df["recipe_count"],
    df["percentage"]
):
    ax.text(
        bar.get_width() + 3,
        bar.get_y() + bar.get_height() / 2,
        f"{count} ({percentage:.2f}%)",
        va="center",
        fontsize=9
    )

fig.text(
    0.5,
    0.01,
    "Based on 790 TheMealDB recipes. Feasibility is assessed "
    "against DORMIGO's six supported dorm appliances.",
    ha="center",
    fontsize=8
)

plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(output_path, dpi=300, bbox_inches="tight")
plt.close()

print("Chart saved:", output_path)
print("Recipes represented:", int(df["recipe_count"].sum()))
