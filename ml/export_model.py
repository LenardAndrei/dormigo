"""Export the trained models to a portable JSON file + Dart parity cases.

Reads   ml/results/models.pkl          (written by train.py)
Writes  ml/export/model.json           LR weights + scaler params, tree as
                                       if/else rules and as a node list,
                                       feature constants and priors
        ml/export/parity_cases.json    20 held-out rows with raw inputs and the
                                       Python probabilities; the Dart unit test
                                       must reproduce them to 1e-6

Run:    ml/.venv/bin/python ml/export_model.py
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

import features as F
from train import APP_THRESHOLD, FEATURE_ORDER, ONE_HOT, encode

ML_DIR = Path(__file__).resolve().parent
EXPORT = ML_DIR / "export"
N_PARITY = 20


def tree_to_nodes(tree) -> list[dict]:
    """Flat node list. Internal: feature/threshold/left/right. Leaf: p_discard."""
    t = tree.tree_
    nodes = []
    for i in range(t.node_count):
        if t.children_left[i] == -1:
            counts = t.value[i][0]
            nodes.append({"id": i, "leaf": True,
                          "p_discard": float(counts[1] / counts.sum())})
        else:
            nodes.append({"id": i, "leaf": False,
                          "feature": FEATURE_ORDER[t.feature[i]],
                          "threshold": float(t.threshold[i]),
                          "left": int(t.children_left[i]),     # taken when x <= threshold
                          "right": int(t.children_right[i])})
    return nodes


def tree_to_if_else(nodes: list[dict]) -> str:
    """Plain, human-readable if/else rules (x <= threshold goes left)."""
    by_id = {n["id"]: n for n in nodes}
    lines: list[str] = []

    def walk(i: int, depth: int) -> None:
        n, pad = by_id[i], "    " * depth
        if n["leaf"]:
            lines.append(f"{pad}return {n['p_discard']:.4f}  # P(discarded)")
            return
        lines.append(f"{pad}if {n['feature']} <= {n['threshold']:.4f}:")
        walk(n["left"], depth + 1)
        lines.append(f"{pad}else:")
        walk(n["right"], depth + 1)

    walk(0, 0)
    return "\n".join(lines)


def pick_parity_rows(ds: F.Dataset) -> pd.DataFrame:
    """20 held-out snapshots covering every category, cold start and no-expiry."""
    snaps = ds.snapshots_test
    rng = np.random.default_rng(F.SEED)
    chosen: list[int] = []
    masks = [
        snaps["expiry_date"].isna(),                                  # no expiry
        snaps["n_total"] < F.MIN_HISTORY,                             # cold start
        (snaps["expiry_date"] - snaps["snapshot_time"].dt.normalize()).dt.days < 0,  # expired
    ] + [snaps["category"] == c for c in F.CATEGORIES] + [snaps["storage"] == s for s in F.STORAGES]
    for m in masks:
        idx = np.flatnonzero(m.values)
        if len(idx):
            chosen.append(int(rng.choice(idx)))
    rest = np.setdiff1d(np.arange(len(snaps)), chosen)
    chosen += list(rng.choice(rest, size=N_PARITY - len(chosen), replace=False))
    return snaps.iloc[chosen[:N_PARITY]].reset_index(drop=True)


def main() -> None:
    EXPORT.mkdir(parents=True, exist_ok=True)
    with open(ML_DIR / "results" / "models.pkl", "rb") as f:
        bundle = pickle.load(f)
    tree, lr, priors = bundle["tree"], bundle["lr"], bundle["priors"]
    assert bundle["feature_order"] == FEATURE_ORDER

    nodes = tree_to_nodes(tree)
    model = {
        "name": "DormiGo Waste Risk Predictor",
        "trained_on": "SIMULATED data (ml/generate_data.py) - retrain on real pantry_events",
        "app_threshold": APP_THRESHOLD,
        "feature_order": FEATURE_ORDER,
        "categories": F.CATEGORIES,
        "storages": F.STORAGES,
        "constants": priors.constants,
        "priors": {
            "global_category_rate": priors.global_category_rate,
            "unit_median_quantity": priors.unit_median_quantity,
        },
        "logistic_regression": {
            "due_cap": lr.due_cap,
            "numeric_features": F.NUMERIC_FEATURES,
            "scaler_mean": dict(zip(F.NUMERIC_FEATURES, map(float, lr.scaler.mean_))),
            "scaler_scale": dict(zip(F.NUMERIC_FEATURES, map(float, lr.scaler.scale_))),
            "weights": dict(zip(F.NUMERIC_FEATURES + ONE_HOT, map(float, lr.lr.coef_[0]))),
            "intercept": float(lr.lr.intercept_[0]),
            "calibration": {"method": "platt", "a": lr.platt_a, "b": lr.platt_b},
            "formula": "z = intercept + sum_numeric(w * (min(x, due_cap if expiry) - mean) / scale)"
                       " + sum_onehot(w * x);  p = sigmoid(a * z + b)",
        },
        "decision_tree": {
            "max_depth": int(tree.get_depth()),
            "if_else": tree_to_if_else(nodes),
            "nodes": nodes,
        },
    }
    (EXPORT / "model.json").write_text(json.dumps(model, indent=2))

    # ---- parity cases -------------------------------------------------------
    ds = F.build_dataset(check_leakage=False)
    rows = pick_parity_rows(ds)
    cases = []
    for _, r in rows.iterrows():
        snap_day = r["snapshot_time"].normalize()
        due = None if pd.isna(r["expiry_date"]) else int((r["expiry_date"] - snap_day).days)
        age = int((snap_day - r["added_at"].normalize()).days)
        feats = F.row_features(r["category"], r["storage"], float(r["quantity"]), r["unit"],
                               due, age, int(r["n_total"]), int(r["n_cat"]), int(r["d_cat"]),
                               int(r["n_item"]), int(r["d_item"]), priors)
        X = encode(pd.DataFrame([feats]))
        cases.append({
            "item_name": r["item_name"],
            "category": r["category"],
            "storage": r["storage"],
            "quantity": float(r["quantity"]),
            "unit": r["unit"],
            "days_until_expiry": due,          # null = no expiry date
            "days_since_added": age,
            "history": {"n_total": int(r["n_total"]), "n_cat": int(r["n_cat"]),
                        "d_cat": int(r["d_cat"]), "n_item": int(r["n_item"]),
                        "d_item": int(r["d_item"])},
            "features": feats,
            "p_lr": float(lr.predict_proba(X)[0, 1]),                    # calibrated (app)
            "p_lr_uncalibrated": float(lr.predict_proba_uncalibrated(X)[0, 1]),
            "p_tree": float(tree.predict_proba(X)[0, 1]),
        })

    # Sanity: the per-row reference matches the vectorised training features.
    vec = F.compute_features(rows, priors)
    for c, (_, v) in zip(cases, vec.iterrows()):
        for k in F.NUMERIC_FEATURES:
            assert abs(c["features"][k] - v[k]) < 1e-12, (k, c["features"][k], v[k])

    (EXPORT / "parity_cases.json").write_text(json.dumps({"cases": cases}, indent=2))
    print(f"wrote {EXPORT / 'model.json'} and {len(cases)} parity cases")
    print(f"LR p range in cases: {min(c['p_lr'] for c in cases):.3f} .. "
          f"{max(c['p_lr'] for c in cases):.3f}")


if __name__ == "__main__":
    main()
