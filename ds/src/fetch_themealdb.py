
import json
import string
import time
from pathlib import Path

import requests

BASE_URL = "https://www.themealdb.com/api/json/v1/1/search.php"

OUTPUT_DIR = Path("ds/data/raw/themealdb")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

all_meals = {}

for letter in string.ascii_lowercase:
    print(f"Fetching recipes starting with '{letter}'...")

    try:
        response = requests.get(
            BASE_URL,
            params={"f": letter},
            timeout=30
        )
        response.raise_for_status()

        data = response.json()
        meals = data.get("meals") or []

        # Save the original API response for this letter.
        raw_file = OUTPUT_DIR / f"meals_{letter}.json"

        with open(raw_file, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4, ensure_ascii=False)

        for meal in meals:
            all_meals[meal["idMeal"]] = meal

        print(f"  Found {len(meals)} recipes.")

        time.sleep(0.3)

    except requests.RequestException as error:
        print(f"  ERROR fetching '{letter}': {error}")

# Save the combined original recipe records.
combined_file = OUTPUT_DIR / "all_meals_raw.json"

with open(combined_file, "w", encoding="utf-8") as file:
    json.dump(
        list(all_meals.values()),
        file,
        indent=4,
        ensure_ascii=False
    )

print("\nFETCHING COMPLETE")
print(f"Unique recipes collected: {len(all_meals)}")
print(f"Saved to: {combined_file}")
