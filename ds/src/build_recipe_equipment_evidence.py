
import csv
from pathlib import Path
from collections import Counter

direct_file = Path("ds/analysis/equipment_direct_mention_review.csv")
method_file = Path("ds/analysis/recipe_cooking_method_evidence.csv")
rules_file = Path("ds/analysis/equipment_mapping_rules.csv")
output_file = Path("ds/analysis/recipe_equipment_evidence.csv")


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


direct_records = read_csv(direct_file)
method_records = read_csv(method_file)
rules = read_csv(rules_file)

rule_lookup = {
    rule["cooking_method"]: rule
    for rule in rules
}

rows = []
skipped_records = Counter()

# 1. Preserve manually reviewed direct appliance mentions.
for record in direct_records:
    rows.append({
        "recipe_id": record["recipe_id"],
        "recipe_name": record["recipe_name"],
        "equipment": record["equipment"],
        "evidence_source": "direct_appliance_mention",
        "source_method": "",
        "requirement_type": record["requirement_type"],
        "mapping_type": "direct",
        "confidence": "high",
        "evidence_text": record["evidence"],
        "review_status": record["review_status"],
        "review_note": "Classification from manual direct-mention review"
    })

# 2. Add equipment candidates from cooking-method rules.
for record in method_records:
    method = record["cooking_method"]

    # Avoid duplicating manually reviewed microwave mentions.
    if method == "microwave":
        skipped_records["microwave_duplicate_of_direct_mentions"] += 1
        continue

    if method not in rule_lookup:
        raise ValueError(
            f"Missing mapping rule for cooking method: {method}"
        )

    rule = rule_lookup[method]

    candidates = [
        item.strip()
        for item in rule["candidate_equipment"].split(";")
        if item.strip()
    ]

    if not candidates:
        skipped_records[method] += 1
        continue

    mapping_type = rule["mapping_type"]

    if mapping_type == "unsupported":
        requirement_type = "unsupported_candidate"
    elif mapping_type == "conditional":
        requirement_type = "conditional_candidate"
    elif mapping_type == "manual_review":
        requirement_type = "manual_review_candidate"
    elif mapping_type == "direct":
        requirement_type = "direct_candidate"
    else:
        requirement_type = "inferred_candidate"

    for equipment in candidates:
        rows.append({
            "recipe_id": record["recipe_id"],
            "recipe_name": record["recipe_name"],
            "equipment": equipment,
            "evidence_source": "cooking_method_inference",
            "source_method": method,
            "requirement_type": requirement_type,
            "mapping_type": mapping_type,
            "confidence": rule["confidence"],
            "evidence_text": record["evidence"],
            "review_status": "pending_review",
            "review_note": rule["rule_note"]
        })

output_file.parent.mkdir(parents=True, exist_ok=True)

fieldnames = [
    "recipe_id",
    "recipe_name",
    "equipment",
    "evidence_source",
    "source_method",
    "requirement_type",
    "mapping_type",
    "confidence",
    "evidence_text",
    "review_status",
    "review_note"
]

with output_file.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print("Recipe equipment evidence file created:", output_file)
print("Total evidence records:", len(rows))
print("Unique recipes:", len(set(row["recipe_id"] for row in rows)))

print("\nRecords by evidence source:")
for source, count in sorted(
    Counter(row["evidence_source"] for row in rows).items()
):
    print(f"{source}: {count}")

print("\nRecords by requirement type:")
for requirement, count in sorted(
    Counter(row["requirement_type"] for row in rows).items()
):
    print(f"{requirement}: {count}")

print("\nRecords by review status:")
for status, count in sorted(
    Counter(row["review_status"] for row in rows).items()
):
    print(f"{status}: {count}")

print("\nCooking-method records skipped:")
for method, count in sorted(skipped_records.items()):
    print(f"{method}: {count}")

print("Total skipped:", sum(skipped_records.values()))
