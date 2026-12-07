"""Generate a SIMULATED pantry_events dataset for the Waste Risk Predictor.

DormiGo has no real used/discarded history yet, so this script simulates one
semester of pantry activity for ~200 dorm students and writes rows with exactly
the same columns as the Supabase `pantry_events` table.

How the simulation works (see ml/README.md, "Data", for the full write-up)
---------------------------------------------------------------------------
Each student gets HIDDEN habit parameters that are never given to the model:
  * cook_days_per_week   - how often they cook (1..6 days/week)
  * forgetfulness        - how fast items "fade from mind" after buying
  * expiry_awareness     - how much they speed up when an item is about to expire
  * category_appetite    - per-category tendency to actually eat that food
  * disliked_items       - 2 foods they habitually buy but rarely finish
  * shopping habits      - trip interval, items per trip, over-buying factor

The student is then simulated day by day. Every active item has a small daily
chance of being finished ("used") or thrown out ("discarded"). Those chances
depend on the habits above, on how long the item has been in the pantry, on
how close it is to expiring, on where it is stored and on how much was bought.
There is NO rule of the form "if X then discarded": labels come out of a noisy
stochastic process, so the model has to *learn* the patterns.

Output: ml/data/synthetic_events.csv            (the training data)
        ml/data/synthetic_users_hidden.csv      (hidden params, for the README only)

Run:    ml/.venv/bin/python ml/generate_data.py
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_STUDENTS = 200
SEMESTER_DAYS = 140                      # ~one semester of activity
SEMESTER_START = datetime(2026, 1, 5)    # first Monday of the term
CATEGORIES = ["vegetables", "protein", "grains", "dairy", "other"]

DATA_DIR = Path(__file__).resolve().parent / "data"


# -----------------------------------------------------------------------------
# Food catalog: realistic dorm foods (mirrors lib/database/seed_data.dart).
# shelf_life maps storage -> (min_days, max_days) from purchase to the printed /
# typical expiry date. Values are rounded from common food-storage guidance
# (e.g. USDA FoodKeeper) and the app's own seed shelf lives.
# weight = how often students buy it, relative to the other foods.
# -----------------------------------------------------------------------------
@dataclass(frozen=True)
class Food:
    name: str
    category: str
    unit: str
    qty_choices: tuple[float, ...]
    shelf_life: dict[str, tuple[int, int]]
    weight: float = 1.0


CATALOG: list[Food] = [
    # vegetables (short-lived leafy greens -> long-lived roots)
    Food("Spinach", "vegetables", "g", (250, 500), {"fridge": (3, 6)}, 1.0),
    Food("Kangkong", "vegetables", "g", (250, 500), {"fridge": (2, 4)}, 1.2),
    Food("Pechay", "vegetables", "g", (250, 500), {"fridge": (3, 5)}, 1.0),
    Food("Tomato", "vegetables", "pcs", (3, 4, 6), {"shelf": (4, 7), "fridge": (7, 12)}, 1.5),
    Food("Carrots", "vegetables", "pcs", (2, 3, 5), {"fridge": (14, 28)}, 1.0),
    Food("Cabbage", "vegetables", "pcs", (1,), {"fridge": (10, 21)}, 0.8),
    Food("Eggplant", "vegetables", "pcs", (2, 3), {"fridge": (5, 8)}, 0.8),
    Food("String Beans", "vegetables", "g", (250, 500), {"fridge": (4, 7)}, 0.7),
    Food("Bell Pepper", "vegetables", "pcs", (1, 2, 3), {"fridge": (7, 12)}, 0.7),
    Food("Cucumber", "vegetables", "pcs", (1, 2), {"fridge": (6, 10)}, 0.6),
    Food("Banana", "vegetables", "pcs", (4, 6, 8), {"shelf": (3, 6)}, 1.2),
    Food("Onion", "vegetables", "pcs", (3, 5), {"shelf": (21, 45)}, 1.2),
    Food("Garlic", "vegetables", "pcs", (1, 2), {"shelf": (30, 60)}, 1.0),
    Food("Potato", "vegetables", "pcs", (3, 5), {"shelf": (14, 35)}, 0.8),
    Food("Frozen Mixed Veg", "vegetables", "g", (500, 1000), {"freezer": (120, 240)}, 0.5),
    # protein
    Food("Eggs", "protein", "pcs", (6, 12, 30), {"fridge": (18, 28), "shelf": (7, 14)}, 2.0),
    Food("Chicken Breast", "protein", "g", (500, 1000), {"fridge": (1, 3), "freezer": (60, 180)}, 1.3),
    Food("Ground Pork", "protein", "g", (250, 500), {"fridge": (1, 2), "freezer": (60, 120)}, 1.0),
    Food("Tofu", "protein", "pcs", (1, 2), {"fridge": (4, 7)}, 0.9),
    Food("Hotdog", "protein", "pcs", (6, 12), {"fridge": (10, 14), "freezer": (45, 90)}, 1.2),
    Food("Tocino", "protein", "g", (250, 500), {"fridge": (7, 14), "freezer": (45, 90)}, 1.0),
    Food("Longganisa", "protein", "pcs", (6, 12), {"fridge": (7, 14), "freezer": (45, 90)}, 1.0),
    Food("Canned Tuna", "protein", "pcs", (2, 3, 5), {"shelf": (300, 720)}, 1.3),
    Food("Corned Beef", "protein", "pcs", (1, 2, 3), {"shelf": (300, 720)}, 1.0),
    Food("Sardines", "protein", "pcs", (2, 3, 5), {"shelf": (300, 720)}, 1.1),
    # grains
    Food("Rice", "grains", "kg", (1, 2, 5), {"shelf": (150, 365)}, 1.5),
    Food("Instant Ramen", "grains", "pcs", (3, 5, 10), {"shelf": (120, 240)}, 1.8),
    Food("Pancit Canton", "grains", "pcs", (3, 5, 10), {"shelf": (120, 240)}, 1.6),
    Food("Bread Loaf", "grains", "pcs", (1,), {"shelf": (4, 7), "fridge": (7, 12)}, 1.5),
    Food("Pandesal", "grains", "pcs", (6, 10), {"shelf": (2, 3)}, 1.2),
    Food("Oats", "grains", "g", (400, 800), {"shelf": (120, 300)}, 0.6),
    Food("Pasta", "grains", "g", (400, 900), {"shelf": (300, 600)}, 0.7),
    Food("Tortilla Wraps", "grains", "pcs", (6, 8), {"shelf": (10, 14), "fridge": (18, 25)}, 0.5),
    # dairy
    Food("Milk", "dairy", "L", (1, 2), {"fridge": (5, 9)}, 1.4),
    Food("Yogurt", "dairy", "pcs", (2, 4), {"fridge": (8, 14)}, 0.8),
    Food("Cheese Slices", "dairy", "pcs", (10, 12), {"fridge": (18, 30)}, 0.8),
    Food("Butter", "dairy", "g", (200, 250), {"fridge": (30, 60)}, 0.5),
    Food("Condensed Milk", "dairy", "pcs", (1, 2), {"shelf": (180, 360)}, 0.6),
    # other (condiments, spreads, snacks)
    Food("Soy Sauce", "other", "L", (0.5, 1), {"shelf": (180, 365)}, 0.6),
    Food("Cooking Oil", "other", "L", (0.5, 1), {"shelf": (120, 240)}, 0.6),
    Food("Ketchup", "other", "g", (320, 550), {"shelf": (120, 240), "fridge": (150, 300)}, 0.5),
    Food("Mayonnaise", "other", "g", (220, 470), {"fridge": (45, 75)}, 0.5),
    Food("Peanut Butter", "other", "g", (340, 500), {"shelf": (90, 180)}, 0.6),
    Food("Crackers", "other", "pcs", (1, 2, 3), {"shelf": (60, 120)}, 0.9),
]

FOOD_WEIGHTS = np.array([f.weight for f in CATALOG]) / sum(f.weight for f in CATALOG)

# Category-level "how much students like / actually eat it" (multiplies the
# daily chance of finishing an item). Leafy vegetables are the classic
# "bought with good intentions, rotted in the fridge" category.
CATEGORY_APPETITE_MEAN = {
    "vegetables": 0.75, "protein": 1.15, "grains": 1.25, "dairy": 0.95, "other": 1.0,
}
# How "visible" items are by storage: freezer items are easy to forget.
STORAGE_VISIBILITY = {"shelf": 0.9, "fridge": 1.0, "freezer": 0.55}
# Reference quantity per unit, used to measure "how much was bought".
UNIT_REFERENCE = {"pcs": 4.0, "g": 400.0, "kg": 2.0, "L": 1.0}


@dataclass
class Student:
    user_id: str
    cook_days_per_week: int
    forgetfulness: float
    expiry_awareness: float
    category_appetite: dict[str, float]
    disliked_items: tuple[str, ...]
    shop_interval_days: int
    items_per_trip: int
    overbuy: float


def make_student(i: int, rng: np.random.Generator) -> Student:
    """Draw one student's hidden habits."""
    appetite = {
        c: CATEGORY_APPETITE_MEAN[c] * float(np.exp(rng.normal(0.0, 0.45)))
        for c in CATEGORIES
    }
    disliked = tuple(rng.choice([f.name for f in CATALOG], size=2, replace=False))
    return Student(
        user_id=f"sim-user-{i:03d}",
        cook_days_per_week=int(rng.integers(1, 7)),            # 1..6
        forgetfulness=float(rng.beta(2.0, 4.0)),                 # mean ~0.33
        expiry_awareness=float(rng.beta(3.0, 3.0)),              # mean 0.5
        category_appetite=appetite,
        disliked_items=disliked,
        shop_interval_days=int(rng.integers(3, 10)),             # 3..9 days
        items_per_trip=int(rng.integers(2, 8)),                  # 2..7 items
        overbuy=float(np.exp(rng.normal(0.0, 0.3))),
    )


def buy_item(student: Student, rng: np.random.Generator) -> dict:
    """Pick a food, storage, quantity and expiry for one purchase."""
    food = CATALOG[rng.choice(len(CATALOG), p=FOOD_WEIGHTS)]
    storage = str(rng.choice(list(food.shelf_life.keys())))
    lo, hi = food.shelf_life[storage]
    shelf_days = int(rng.integers(lo, hi + 1))
    qty = float(rng.choice(food.qty_choices))
    # Over-buyers sometimes grab the bigger pack.
    if student.overbuy > 1.15 and rng.random() < 0.4:
        qty = float(max(food.qty_choices))
    # 15% of long-life (>60-day) shelf items are logged without an expiry date (the app
    # allows that); the model must cope with missing expiry.
    has_expiry = not (storage == "shelf" and shelf_days > 60 and rng.random() < 0.15)
    return {
        "food": food,
        "storage": storage,
        "quantity": qty,
        "shelf_days": shelf_days,
        "has_expiry": has_expiry,
    }


def daily_hazards(student: Student, item: dict, day_in_pantry: int,
                  days_left: int | None, cooking_today: bool) -> tuple[float, float]:
    """Return (p_used_today, p_discarded_today) for one active item.

    These are probabilities of an event *today*, not a final label.
    """
    food: Food = item["food"]
    storage = item["storage"]

    # --- chance of finishing it today ---------------------------------------
    appetite = student.category_appetite[food.category]
    if food.name in student.disliked_items:
        appetite *= 0.3                                   # habitually not finished
    # Bigger packs take longer to finish completely.
    qty_ratio = item["quantity"] / UNIT_REFERENCE[food.unit]
    qty_factor = 1.0 / (1.0 + 0.35 * max(qty_ratio - 1.0, 0.0))
    # Items fade from memory the longer they sit (forgetful students fade fast).
    attention = math.exp(-student.forgetfulness * day_in_pantry / 6.0)
    attention = 0.25 + 0.75 * attention                  # never fully forgotten
    attention *= STORAGE_VISIBILITY[storage]
    # Expiry-aware students prioritise items that are about to expire.
    urgency = 1.0
    if days_left is not None and 0 <= days_left <= 3:
        urgency += 2.0 * student.expiry_awareness

    base = 0.22 if cooking_today else 0.045              # snacking on non-cook days
    p_used = base * appetite * qty_factor * attention * urgency

    if days_left is not None and days_left < 0:
        # Past expiry: shelf-stable things still get eaten sometimes;
        # perishables in the fridge almost never.
        p_used *= 0.35 if storage == "shelf" and food.category in ("grains", "other", "protein") else 0.05

    # --- chance of throwing it out today ------------------------------------
    if days_left is not None and days_left < 0:
        # Expired: noticed and binned at a rate that depends on awareness.
        p_discard = 0.18 + 0.35 * student.expiry_awareness
    else:
        # Before expiry: small background spoilage / "didn't like it" rate,
        # higher for perishables left in the fridge for a while.
        p_discard = 0.003
        if storage == "fridge" and food.category in ("vegetables", "dairy") and day_in_pantry > 4:
            p_discard += 0.018
        if food.name in student.disliked_items:
            p_discard += 0.006

    return min(p_used, 0.95), min(p_discard, 0.95)


def simulate_student(student: Student, rng: np.random.Generator) -> list[dict]:
    """Simulate one semester for one student; return resolved-item events."""
    events: list[dict] = []
    active: list[dict] = []
    next_trip = int(rng.integers(0, student.shop_interval_days))
    item_counter = 0
    p_cook = student.cook_days_per_week / 7.0

    for day in range(SEMESTER_DAYS):
        today = SEMESTER_START + timedelta(days=day)

        # Shopping trip: add new items with a random time of day.
        if day == next_trip:
            n_items = max(1, int(rng.poisson(student.items_per_trip)))
            for _ in range(n_items):
                item = buy_item(student, rng)
                item_counter += 1
                item["item_id"] = f"{student.user_id}-item-{item_counter:04d}"
                item["added_at"] = today + timedelta(hours=float(rng.uniform(9, 21)))
                item["added_day"] = day
                expiry = (today + timedelta(days=item["shelf_days"])).date()
                item["expiry_date"] = expiry if item["has_expiry"] else None
                active.append(item)
            # Real people are irregular: jitter the next trip by +/- 2 days.
            next_trip = day + max(1, student.shop_interval_days + int(rng.integers(-2, 3)))

        cooking_today = rng.random() < p_cook
        still_active = []
        for item in active:
            day_in_pantry = day - item["added_day"]
            days_left = (
                (item["expiry_date"] - today.date()).days
                if item["expiry_date"] is not None else None
            )
            p_used, p_discard = daily_hazards(student, item, day_in_pantry, days_left, cooking_today)

            # Housekeeping: anything 30+ days past expiry gets cleared out.
            if days_left is not None and days_left < -30:
                p_discard, p_used = 1.0, 0.0

            r = rng.random()
            action = None
            if r < p_discard:
                action = "discarded"
            elif r < p_discard + p_used:
                action = "used"

            # Items are never resolved before they were added (same-day events
            # happen later in the day than added_at).
            if action is not None:
                if day_in_pantry == 0:
                    action_at = item["added_at"] + timedelta(hours=float(rng.uniform(0.5, 3)))
                else:
                    action_at = today + timedelta(hours=float(rng.uniform(7, 23)))
                food: Food = item["food"]
                events.append({
                    "user_id": student.user_id,
                    "item_id": item["item_id"],
                    "item_name": food.name,
                    "category": food.category,
                    "storage": item["storage"],
                    "quantity": item["quantity"],
                    "unit": food.unit,
                    "added_at": item["added_at"],
                    "expiry_date": item["expiry_date"],
                    "action": action,
                    "action_at": action_at,
                })
            else:
                still_active.append(item)
        active = still_active

    # Items still in the pantry when the semester ends have no label yet
    # (right-censored) and are dropped, exactly as they would be in real data.
    return events


def main() -> None:
    rng = np.random.default_rng(SEED)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    students = [make_student(i, rng) for i in range(N_STUDENTS)]
    rows: list[dict] = []
    for s in students:
        rows.extend(simulate_student(s, rng))

    df = pd.DataFrame(rows).sort_values(["user_id", "action_at"]).reset_index(drop=True)
    df.insert(0, "id", [f"evt-{i:06d}" for i in range(len(df))])
    df.to_csv(DATA_DIR / "synthetic_events.csv", index=False)

    hidden = pd.DataFrame([{
        "user_id": s.user_id,
        "cook_days_per_week": s.cook_days_per_week,
        "forgetfulness": round(s.forgetfulness, 4),
        "expiry_awareness": round(s.expiry_awareness, 4),
        **{f"appetite_{c}": round(v, 4) for c, v in s.category_appetite.items()},
        "disliked_items": "|".join(s.disliked_items),
        "shop_interval_days": s.shop_interval_days,
        "items_per_trip": s.items_per_trip,
        "overbuy": round(s.overbuy, 4),
    } for s in students])
    hidden.to_csv(DATA_DIR / "synthetic_users_hidden.csv", index=False)

    # Short summary so the class balance can be checked at a glance.
    rate = (df["action"] == "discarded").mean()
    print(f"events: {len(df):,}  students: {df['user_id'].nunique()}  "
          f"discard rate: {rate:.1%}")
    print(df.groupby("category")["action"].apply(lambda a: (a == "discarded").mean())
            .rename("discard_rate").round(3).to_string())
    print(df.groupby("storage")["action"].apply(lambda a: (a == "discarded").mean())
            .rename("discard_rate").round(3).to_string())
    per_user = df.groupby("user_id")["action"].apply(lambda a: (a == "discarded").mean())
    print(f"per-student discard rate: min {per_user.min():.1%}  "
          f"median {per_user.median():.1%}  max {per_user.max():.1%}")


if __name__ == "__main__":
    main()
