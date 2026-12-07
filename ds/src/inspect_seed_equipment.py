import ast
import re
from pathlib import Path

path = Path("lib/database/seed_data.dart")
content = path.read_text(encoding="utf-8")

matches = re.findall(
    r"'title':\s*'([^']+)'.*?'equipment':\s*\[(.*?)\]",
    content,
    re.DOTALL
)

print("=" * 65)
print("DORMIGO SEEDED RECIPE EQUIPMENT")
print("=" * 65)
print("Total recipes found:", len(matches))

for index, (title, equipment_text) in enumerate(matches, start=1):
    equipment = re.findall(r"'([^']+)'", equipment_text)
    print(f"\n{index}. {title}")
    print("   Equipment:", ", ".join(equipment))

print("\n===== EQUIPMENT FREQUENCY =====")
counts = {}

for _, equipment_text in matches:
    for item in re.findall(r"'([^']+)'", equipment_text):
        counts[item] = counts.get(item, 0) + 1

for item, count in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
    print(f"{item}: {count} recipes")
