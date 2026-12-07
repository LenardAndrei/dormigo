import csv
from pathlib import Path

food_file = Path("ds/data/processed/foods.csv")

candidate_ids = {
    "1", "11", "12",
    "17", "20", "21", "22",
    "227", "228", "229",
    "239", "240", "241",
    "256", "279", "285", "286",
    "294", "295", "296",
    "306", "360", "373", "397",
    "415", "447", "448", "458",
    "459", "468", "469", "470",
    "474", "475", "486", "491",
    "501", "506", "527", "528",
    "530", "548"
}

with food_file.open("r", encoding="utf-8-sig", newline="") as f:
    foods = csv.DictReader(f)
    selected = [
        row for row in foods
        if row["product_id"] in candidate_ids
    ]

selected.sort(key=lambda row: int(row["product_id"]))

print("=" * 75)
print("FOODKEEPER CANDIDATE RECORDS")
print("=" * 75)

for row in selected:
    print(f'\nID: {row["product_id"]}')
    print(f'Name: {row["name"]}')
    print(f'Subtitle: {row["subtitle"]}')
    print(f'Keywords: {row["keywords"]}')

print("\nTotal candidate records inspected:", len(selected))
