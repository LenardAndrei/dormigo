import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

ANALYSIS_DIR = Path(__file__).resolve().parents[1] / "analysis"

def save_chart(filename):
    plt.tight_layout()
    plt.savefig(ANALYSIS_DIR / filename, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Saved: {filename}")

# 1. FoodKeeper guidance classifications
df = pd.read_csv(ANALYSIS_DIR / "spoilage_classification_summary.csv")

plt.figure(figsize=(11, 6))
plt.barh(df["classification"], df["record_count"])
plt.xlabel("Number of Records")
plt.ylabel("Guidance Classification")
plt.title("FoodKeeper Storage Guidance Classifications")
save_chart("spoilage_classification.png")

# 2. Numeric guidance by storage method
df = pd.read_csv(ANALYSIS_DIR / "numeric_storage_method_summary.csv")

plt.figure(figsize=(8, 5))
plt.bar(df["storage_method"], df["record_count"])
plt.xlabel("Storage Method")
plt.ylabel("Number of Numeric Guidance Records")
plt.title("Numeric Storage Guidance by Method")
save_chart("numeric_storage_method.png")

# 3. Numeric guidance coverage by food category
df = pd.read_csv(ANALYSIS_DIR / "category_shelf_life_summary.csv")
df = df.sort_values("numeric_coverage_percent")

plt.figure(figsize=(11, 7))
plt.barh(df["category"], df["numeric_coverage_percent"])
plt.xlabel("Numeric Guidance Coverage (%)")
plt.ylabel("Food Category")
plt.title("Numeric Storage Guidance Coverage by Food Category")
plt.xlim(0, 100)
save_chart("category_shelf_life_coverage.png")

# 4. Short-duration urgency bands
df = pd.read_csv(ANALYSIS_DIR / "short_duration_urgency_summary.csv")

plt.figure(figsize=(8, 5))
plt.bar(df["urgency_band"], df["record_count"])
plt.xlabel("Analytical Urgency Band")
plt.ylabel("Number of Records")
plt.title("Short-Duration Storage Guidance (7 Days or Less)")
plt.xticks(rotation=15, ha="right")
save_chart("short_duration_urgency.png")

print("\nAll spoilage-analysis charts generated successfully.")
