"""Feature engineering for the Waste Risk Predictor.

Turns pantry_events rows (one per resolved item) into training snapshots: the
item as the app would see it at some moment *before* it was resolved, plus the
student's history up to that moment. The label is what eventually happened.

Snapshots (the "prediction points")
-----------------------------------
For every item we create
  * k = 0           : the moment it was added, and
  * k = 1..MAX_DAYS : one snapshot per day while it is still in the pantry,
                      i.e. at added_at + k days, as long as that is strictly
                      before action_at.
That matches how the app uses the model: risk is recomputed every time the app
is opened, so the model must be good on day 0 *and* on later days.

Features (identical in Python and Dart; see lib/ai/waste_risk_model.dart)
------------------------------------------------------------------------
  category, storage                    one-hot
  days_until_expiry                    calendar days, clipped [-14, 60]; no expiry -> 60
  days_since_added                     calendar days, clipped [0, 60]
  quantity_norm                        quantity / median quantity for that unit (train set), clipped [0, 10]
  user_past_waste_rate_item            this student's discard rate for this food name
  user_past_waste_rate_category        this student's discard rate for this category
  user_history_count                   number of this student's resolved items so far, clipped [0, 100]

Leakage prevention
------------------
  * History features only count events with action_at < snapshot time (strict).
    The item's own outcome is always after its snapshots, so it is never used.
  * Global priors (category waste rates, unit medians) are computed from the
    TRAINING students only, and the train/test split is by student.

Cold start
----------
  * If the student has fewer than MIN_HISTORY past events, both personal rates
    fall back to the global category waste rate.
  * Otherwise rates are smoothed (Bayesian shrinkage) toward that fallback, so a
    student with 1 spinach event does not get a 0% or 100% spinach rate:
        cat_rate  = (discards_cat  + M_CAT  * global_cat_rate) / (n_cat  + M_CAT)
        item_rate = (discards_item + M_ITEM * cat_rate)        / (n_item + M_ITEM)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

SEED = 42
# Point WASTE_EVENTS_CSV at a CSV export of the real Supabase pantry_events
# table to retrain on real data; the simulated file is the default.
DATA_PATH = Path(os.environ.get(
    "WASTE_EVENTS_CSV",
    Path(__file__).resolve().parent / "data" / "synthetic_events.csv"))
# Real exports have UTC timestamps (timestamptz); convert them to the students'
# local time so "calendar days" match what the app shows. DormiGo's users are
# in the Philippines.
LOCAL_TZ = os.environ.get("WASTE_TZ", "Asia/Manila")

CATEGORIES = ["vegetables", "protein", "grains", "dairy", "other"]
STORAGES = ["shelf", "fridge", "freezer"]
UNITS = ["pcs", "g", "kg", "L"]

MAX_SNAPSHOT_DAYS = 30        # daily snapshots per item are capped (long-life items)
MIN_HISTORY = 3               # below this, use the global category rate
M_CAT = 5.0                   # shrinkage strength for the category rate
M_ITEM = 3.0                  # shrinkage strength for the item rate
NO_EXPIRY_DAYS = 60           # value used when an item has no expiry date
DUE_CLIP = (-14, 60)
AGE_CLIP = (0, 60)
QTY_CLIP = (0.0, 10.0)
HISTORY_CLIP = (0, 100)

NUMERIC_FEATURES = [
    "days_until_expiry",
    "days_since_added",
    "quantity_norm",
    "user_past_waste_rate_item",
    "user_past_waste_rate_category",
    "user_history_count",
]
CATEGORICAL_FEATURES = ["category", "storage"]
TARGET = "discarded"


def normalize_name(name: str) -> str:
    """Item-name key used for the per-item waste rate (mirrored in Dart)."""
    return " ".join(str(name).strip().lower().split())


@dataclass
class Priors:
    """Everything learned from TRAINING students only, exported to the app."""
    global_category_rate: dict[str, float]
    unit_median_quantity: dict[str, float]
    global_rate: float
    constants: dict = field(default_factory=lambda: {
        "MIN_HISTORY": MIN_HISTORY, "M_CAT": M_CAT, "M_ITEM": M_ITEM,
        "NO_EXPIRY_DAYS": NO_EXPIRY_DAYS, "DUE_CLIP": list(DUE_CLIP),
        "AGE_CLIP": list(AGE_CLIP), "QTY_CLIP": list(QTY_CLIP),
        "HISTORY_CLIP": list(HISTORY_CLIP),
    })


def _to_local_naive(col: pd.Series) -> pd.Series:
    """Parse timestamps; tz-aware ones (Supabase) become naive local time."""
    parsed = pd.to_datetime(col, utc=True, format="mixed")
    if col.astype(str).str.contains(r"(?:Z|[+-]\d\d:?\d\d)$", regex=True).any():
        return parsed.dt.tz_convert(LOCAL_TZ).dt.tz_localize(None)
    return parsed.dt.tz_localize(None)     # already local (simulated data)


def load_events(path: Path = DATA_PATH) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["added_at"] = _to_local_naive(df["added_at"])
    df["action_at"] = _to_local_naive(df["action_at"])
    df["expiry_date"] = pd.to_datetime(df["expiry_date"])  # NaT if missing
    df["name_key"] = df["item_name"].map(normalize_name)
    df[TARGET] = (df["action"] == "discarded").astype(int)
    return df


def fit_priors(train_events: pd.DataFrame) -> Priors:
    """Global category waste rates and per-unit median quantity (train only)."""
    cat_rate = train_events.groupby("category")[TARGET].mean().reindex(CATEGORIES)
    global_rate = float(train_events[TARGET].mean())
    cat_rate = cat_rate.fillna(global_rate)
    unit_med = train_events.groupby("unit")["quantity"].median().reindex(UNITS).fillna(1.0)
    return Priors(
        global_category_rate={k: float(v) for k, v in cat_rate.items()},
        unit_median_quantity={k: float(v) for k, v in unit_med.items()},
        global_rate=global_rate,
    )


# -----------------------------------------------------------------------------
# Per-row reference implementation. Slow but obviously correct; used for the
# leakage self-check and as the spec that the Dart port must match.
# -----------------------------------------------------------------------------
def personal_rates(n_total: int, n_cat: int, d_cat: int, n_item: int, d_item: int,
                   category: str, priors: Priors) -> tuple[float, float]:
    """(item_rate, category_rate) with cold-start fallback and shrinkage."""
    fallback = priors.global_category_rate[category]
    if n_total < MIN_HISTORY:
        return fallback, fallback
    cat_rate = (d_cat + M_CAT * fallback) / (n_cat + M_CAT)
    item_rate = (d_item + M_ITEM * cat_rate) / (n_item + M_ITEM)
    return item_rate, cat_rate


def row_features(category: str, storage: str, quantity: float, unit: str,
                 days_until_expiry: float | None, days_since_added: float,
                 n_total: int, n_cat: int, d_cat: int, n_item: int, d_item: int,
                 priors: Priors) -> dict:
    """Feature dict for one item at one moment, from raw values + history counts."""
    due = NO_EXPIRY_DAYS if days_until_expiry is None else days_until_expiry
    item_rate, cat_rate = personal_rates(n_total, n_cat, d_cat, n_item, d_item, category, priors)
    qty_ref = priors.unit_median_quantity.get(unit, 1.0) or 1.0
    return {
        "category": category,
        "storage": storage,
        "days_until_expiry": float(np.clip(due, *DUE_CLIP)),
        "days_since_added": float(np.clip(days_since_added, *AGE_CLIP)),
        "quantity_norm": float(np.clip(quantity / qty_ref, *QTY_CLIP)),
        "user_past_waste_rate_item": float(item_rate),
        "user_past_waste_rate_category": float(cat_rate),
        "user_history_count": float(np.clip(n_total, *HISTORY_CLIP)),
    }


# -----------------------------------------------------------------------------
# Vectorised dataset builder.
# -----------------------------------------------------------------------------
def make_snapshots(events: pd.DataFrame) -> pd.DataFrame:
    """One row per (item, snapshot day k) with snapshot_time < action_at."""
    ev = events.reset_index(drop=True)
    life_days = (ev["action_at"] - ev["added_at"]) / pd.Timedelta(days=1)
    # k = 0 always; k >= 1 while added_at + k days < action_at.
    n_snap = np.minimum(np.ceil(life_days).astype(int), MAX_SNAPSHOT_DAYS + 1).clip(lower=1)
    idx = np.repeat(ev.index.values, n_snap)
    k = np.concatenate([np.arange(n) for n in n_snap])
    snaps = ev.loc[idx].reset_index(drop=True)
    snaps["k"] = k
    snaps["snapshot_time"] = snaps["added_at"] + pd.to_timedelta(k, unit="D")
    snaps = snaps[snaps["snapshot_time"] < snaps["action_at"]].reset_index(drop=True)
    return snaps


def _prior_counts(snap_times: np.ndarray, ev_times: np.ndarray,
                  ev_disc: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each snapshot time: (#events strictly before it, #discards among them)."""
    order = np.argsort(ev_times, kind="stable")
    t = ev_times[order]
    cum = np.concatenate([[0], np.cumsum(ev_disc[order])])
    pos = np.searchsorted(t, snap_times, side="left")   # strictly earlier events
    return pos, cum[pos]


def add_history_counts(snaps: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Attach n_total / n_cat / d_cat / n_item / d_item using only past events."""
    snaps = snaps.copy()
    for col in ["n_total", "n_cat", "d_cat", "n_item", "d_item"]:
        snaps[col] = 0

    ev_by_user = {u: g for u, g in events.groupby("user_id")}
    for user, s_idx in snaps.groupby("user_id").groups.items():
        ev_u = ev_by_user[user]
        s = snaps.loc[s_idx]
        st = s["snapshot_time"].values

        n, _ = _prior_counts(st, ev_u["action_at"].values, ev_u[TARGET].values)
        snaps.loc[s_idx, "n_total"] = n

        for cat, s_cat in s.groupby("category"):
            e = ev_u[ev_u["category"] == cat]
            n, d = _prior_counts(s_cat["snapshot_time"].values, e["action_at"].values, e[TARGET].values)
            snaps.loc[s_cat.index, "n_cat"] = n
            snaps.loc[s_cat.index, "d_cat"] = d

        for key, s_item in s.groupby("name_key"):
            e = ev_u[ev_u["name_key"] == key]
            n, d = _prior_counts(s_item["snapshot_time"].values, e["action_at"].values, e[TARGET].values)
            snaps.loc[s_item.index, "n_item"] = n
            snaps.loc[s_item.index, "d_item"] = d
    return snaps


def compute_features(snaps: pd.DataFrame, priors: Priors) -> pd.DataFrame:
    """Vectorised version of row_features() over a snapshot table."""
    out = pd.DataFrame(index=snaps.index)
    out["category"] = snaps["category"]
    out["storage"] = snaps["storage"]

    snap_day = snaps["snapshot_time"].dt.normalize()
    due = (snaps["expiry_date"] - snap_day).dt.days
    out["days_until_expiry"] = due.fillna(NO_EXPIRY_DAYS).clip(*DUE_CLIP).astype(float)
    age = (snap_day - snaps["added_at"].dt.normalize()).dt.days
    out["days_since_added"] = age.clip(*AGE_CLIP).astype(float)

    qty_ref = snaps["unit"].map(priors.unit_median_quantity).fillna(1.0)
    out["quantity_norm"] = (snaps["quantity"] / qty_ref).clip(*QTY_CLIP)

    fallback = snaps["category"].map(priors.global_category_rate)
    cat_rate = (snaps["d_cat"] + M_CAT * fallback) / (snaps["n_cat"] + M_CAT)
    item_rate = (snaps["d_item"] + M_ITEM * cat_rate) / (snaps["n_item"] + M_ITEM)
    cold = snaps["n_total"] < MIN_HISTORY
    out["user_past_waste_rate_category"] = np.where(cold, fallback, cat_rate)
    out["user_past_waste_rate_item"] = np.where(cold, fallback, item_rate)
    out["user_history_count"] = snaps["n_total"].clip(*HISTORY_CLIP).astype(float)

    # Bookkeeping columns (not model inputs).
    out["user_id"] = snaps["user_id"].values
    out["item_id"] = snaps["item_id"].values
    out["item_name"] = snaps["item_name"].values
    out["k"] = snaps["k"].values
    out[TARGET] = snaps[TARGET].values
    return out


def leakage_self_check(snaps: pd.DataFrame, events: pd.DataFrame,
                       n_rows: int = 300, seed: int = SEED) -> None:
    """Recompute history counts naively for random rows and compare."""
    rng = np.random.default_rng(seed)
    for i in rng.choice(len(snaps), size=min(n_rows, len(snaps)), replace=False):
        r = snaps.iloc[i]
        past = events[(events["user_id"] == r["user_id"]) & (events["action_at"] < r["snapshot_time"])]
        assert r["item_id"] not in set(past["item_id"]), "item's own outcome leaked"
        assert r["n_total"] == len(past)
        pc = past[past["category"] == r["category"]]
        assert r["n_cat"] == len(pc) and r["d_cat"] == pc[TARGET].sum()
        pi = past[past["name_key"] == r["name_key"]]
        assert r["n_item"] == len(pi) and r["d_item"] == pi[TARGET].sum()


@dataclass
class Dataset:
    train: pd.DataFrame
    test: pd.DataFrame
    priors: Priors
    train_users: list[str]
    test_users: list[str]
    snapshots_test: pd.DataFrame     # raw snapshot rows for the Dart parity cases


def build_dataset(events: pd.DataFrame | None = None, test_size: float = 0.25,
                  check_leakage: bool = True) -> Dataset:
    events = load_events() if events is None else events

    # Split by STUDENT so no student appears in both train and test.
    users = events["user_id"].values
    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=SEED)
    tr_idx, te_idx = next(gss.split(events, groups=users))
    train_users = sorted(set(users[tr_idx]))
    test_users = sorted(set(users[te_idx]))
    assert not set(train_users) & set(test_users)

    priors = fit_priors(events.iloc[tr_idx])

    snaps = add_history_counts(make_snapshots(events), events)
    if check_leakage:
        leakage_self_check(snaps, events)

    feats = compute_features(snaps, priors)
    is_train = feats["user_id"].isin(train_users)
    return Dataset(
        train=feats[is_train].reset_index(drop=True),
        test=feats[~is_train].reset_index(drop=True),
        priors=priors,
        train_users=train_users,
        test_users=test_users,
        snapshots_test=snaps[~is_train.values].reset_index(drop=True),
    )


if __name__ == "__main__":
    ds = build_dataset()
    print(f"train: {len(ds.train):,} snapshots from {len(ds.train_users)} students "
          f"(discard {ds.train[TARGET].mean():.1%})")
    print(f"test : {len(ds.test):,} snapshots from {len(ds.test_users)} students "
          f"(discard {ds.test[TARGET].mean():.1%})")
    print("global category waste rates (train):",
          {k: round(v, 3) for k, v in ds.priors.global_category_rate.items()})
    print("unit median quantity (train):", ds.priors.unit_median_quantity)
    print("leakage self-check passed")
    print(ds.train[NUMERIC_FEATURES].describe().round(2).to_string())
