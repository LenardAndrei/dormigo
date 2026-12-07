"""Train and compare the Waste Risk Predictor models.

Models
  1. DecisionTreeClassifier  (max_depth 3-5, class_weight='balanced') - explainable rules
  2. LogisticRegression      (class_weight='balanced', scaled + one-hot) - smooth 0-100% scores,
                             then Platt-calibrated so the % shown in the app is a real probability
  3. Baseline rule           "high risk if days_until_expiry <= 3"

Calibration: class_weight='balanced' trains as if half the rows were discards,
which pushes every probability up. A 1-D logistic fit p = sigmoid(a*z + b) on
the LR score z (Platt scaling) maps scores back to observed frequencies. It is
fitted on OUT-OF-FOLD scores of the training students (same student-grouped
folds), never on test students. It is monotonic, so ranking metrics (PR-AUC,
ROC-AUC) are unchanged; thresholded metrics and the Brier score change.

Hyper-parameters (tree depth, LR regularisation C) are chosen with GroupKFold
cross-validation on the TRAINING students only (grouped by student, scored by
PR-AUC). The held-out test students are used once, for the final numbers.

Outputs
  ml/results/metrics.json            all metrics + confusion matrices
  ml/results/tree_rules.txt          export_text of the tree
  ml/results/lr_coefficients.csv     LR coefficients (on standardised inputs)
  ml/results/*.png                   figures (PR curves, calibration, confusion
                                     matrices, feature importance, tree)
  ml/results/models.pkl              fitted models + priors, read by export_model.py

Run:  ml/.venv/bin/python ml/train.py
"""

from __future__ import annotations

import json
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import calibration_curve
from sklearn.metrics import (
    accuracy_score, average_precision_score, brier_score_loss, confusion_matrix, f1_score,
    precision_recall_curve, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

from features import (
    CATEGORIES, NUMERIC_FEATURES, SEED, STORAGES, TARGET, build_dataset,
)

RESULTS = Path(__file__).resolve().parent / "results"
APP_THRESHOLD = 0.6            # the app shows "Likely to be wasted" at >= 0.6
BASELINE_DAYS = 3

ONE_HOT = [f"category={c}" for c in CATEGORIES] + [f"storage={s}" for s in STORAGES]
FEATURE_ORDER = NUMERIC_FEATURES + ONE_HOT     # column order used everywhere (and in Dart)


def encode(df: pd.DataFrame) -> pd.DataFrame:
    """Numeric features + full one-hot of category and storage, fixed order."""
    X = df[NUMERIC_FEATURES].astype(float).copy()
    for c in CATEGORIES:
        X[f"category={c}"] = (df["category"] == c).astype(float)
    for s in STORAGES:
        X[f"storage={s}"] = (df["storage"] == s).astype(float)
    return X[FEATURE_ORDER]


class ScaledLR:
    """StandardScaler on the numeric columns only + LogisticRegression.

    Kept as a tiny explicit class (instead of a Pipeline) so the exported
    weights map 1:1 to what the Dart code computes.

    due_cap: risk is not linear in days_until_expiry (an item 60 days out is
    not "8x safer" than one 7 days out), so for the LR the feature is capped at
    due_cap days. Without the cap the linear term over-credits long-life items
    and the category/storage coefficients flip sign to compensate. The cap is
    chosen by cross-validation like C. (The tree needs no cap: it splits.)
    """

    def __init__(self, C: float, due_cap: float = 60.0):
        self.C = C
        self.due_cap = due_cap
        self.scaler = StandardScaler()
        self.lr = LogisticRegression(C=C, class_weight="balanced", max_iter=2000,
                                     random_state=SEED)
        self.platt_a: float | None = None     # set by calibrate()
        self.platt_b: float | None = None

    def _transform(self, X: pd.DataFrame, fit: bool = False) -> np.ndarray:
        num = X[NUMERIC_FEATURES].copy()
        num["days_until_expiry"] = num["days_until_expiry"].clip(upper=self.due_cap)
        num = num.values
        num = self.scaler.fit_transform(num) if fit else self.scaler.transform(num)
        return np.hstack([num, X[ONE_HOT].values])

    def fit(self, X: pd.DataFrame, y) -> "ScaledLR":
        self.lr.fit(self._transform(X, fit=True), y)
        return self

    def decision_function(self, X: pd.DataFrame) -> np.ndarray:
        """Raw LR score z (log-odds under balanced class weights)."""
        return self.lr.decision_function(self._transform(X))

    def predict_proba_uncalibrated(self, X: pd.DataFrame) -> np.ndarray:
        return self.lr.predict_proba(self._transform(X))

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Calibrated probabilities once calibrate() has run, raw before."""
        if self.platt_a is None:
            return self.predict_proba_uncalibrated(X)
        p = 1.0 / (1.0 + np.exp(-(self.platt_a * self.decision_function(X) + self.platt_b)))
        return np.column_stack([1.0 - p, p])

    def calibrate(self, X: pd.DataFrame, y: np.ndarray, groups: np.ndarray) -> "ScaledLR":
        """Platt scaling on out-of-fold scores (student-grouped 5-fold CV)."""
        z_oof = np.empty(len(y))
        for tr, va in GroupKFold(n_splits=5).split(X, y, groups):
            fold = ScaledLR(self.C, self.due_cap).fit(X.iloc[tr], y[tr])
            z_oof[va] = fold.decision_function(X.iloc[va])
        platt = LogisticRegression(C=1e12, max_iter=1000).fit(z_oof.reshape(-1, 1), y)
        self.platt_a = float(platt.coef_[0, 0])
        self.platt_b = float(platt.intercept_[0])
        return self


def metrics_for(y_true, score, threshold: float) -> dict:
    pred = (score >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "threshold": threshold,
        "accuracy": accuracy_score(y_true, pred),
        "precision": precision_score(y_true, pred, zero_division=0),
        "recall": recall_score(y_true, pred, zero_division=0),
        "f1": f1_score(y_true, pred, zero_division=0),
        "pr_auc": average_precision_score(y_true, score),
        "roc_auc": roc_auc_score(y_true, score),
        "brier": brier_score_loss(y_true, score),   # lower = better-calibrated probabilities
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def cv_select(X: pd.DataFrame, y: np.ndarray, groups: np.ndarray,
              make_model, grid: list) -> tuple[object, dict]:
    """Pick the grid value with the best mean PR-AUC over 5 student-grouped folds."""
    scores = {}
    for value in grid:
        fold_scores = []
        for tr, va in GroupKFold(n_splits=5).split(X, y, groups):
            m = make_model(value).fit(X.iloc[tr], y[tr])
            fold_scores.append(average_precision_score(y[va], m.predict_proba(X.iloc[va])[:, 1]))
        scores[value] = float(np.mean(fold_scores))
    best = max(scores, key=scores.get)
    return best, scores


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    ds = build_dataset()
    X_tr, y_tr = encode(ds.train), ds.train[TARGET].values
    X_te, y_te = encode(ds.test), ds.test[TARGET].values
    groups = ds.train["user_id"].values

    # ---- model selection on training students only -------------------------
    best_depth, depth_cv = cv_select(
        X_tr, y_tr, groups,
        lambda d: DecisionTreeClassifier(max_depth=d, class_weight="balanced",
                                         min_samples_leaf=200, random_state=SEED),
        [3, 4, 5])
    best_lr, c_cv = cv_select(
        X_tr, y_tr, groups, lambda p: ScaledLR(C=p[0], due_cap=p[1]),
        [(c, cap) for c in (0.01, 0.1, 1.0) for cap in (7.0, 14.0, 21.0, 60.0)])
    best_C, best_cap = best_lr
    print(f"CV PR-AUC by tree depth: { {k: round(v, 4) for k, v in depth_cv.items()} } -> {best_depth}")
    print(f"CV PR-AUC by LR (C, due_cap): { {k: round(v, 4) for k, v in c_cv.items()} } -> {best_lr}")

    tree = DecisionTreeClassifier(max_depth=best_depth, class_weight="balanced",
                                  min_samples_leaf=200, random_state=SEED).fit(X_tr, y_tr)
    lr = ScaledLR(C=best_C, due_cap=best_cap).fit(X_tr, y_tr)
    lr_uncal_test = lr.predict_proba_uncalibrated(X_te)[:, 1]
    lr.calibrate(X_tr, y_tr, groups)
    print(f"Platt calibration: p = sigmoid({lr.platt_a:.4f} * z + {lr.platt_b:.4f})")

    scores = {
        "decision_tree": tree.predict_proba(X_te)[:, 1],
        "logistic_regression": lr.predict_proba(X_te)[:, 1],          # calibrated (app)
        "logistic_regression_uncalibrated": lr_uncal_test,
        # The rule is binary, so its "score" is 0/1 and PR-AUC is a single step.
        "baseline_expiry_le_3d": (ds.test["days_until_expiry"].values <= BASELINE_DAYS).astype(float),
    }

    results = {name: metrics_for(y_te, s, 0.5) for name, s in scores.items()}
    results["logistic_regression@app_threshold_0.6"] = metrics_for(
        y_te, scores["logistic_regression"], APP_THRESHOLD)

    # Same metrics restricted to the "just added" snapshot (k = 0): the
    # hardest case, since nothing about this item has happened yet.
    at_add = ds.test["k"].values == 0
    results_at_add = {name: metrics_for(y_te[at_add], s[at_add], 0.5)
                      for name, s in scores.items()}

    metrics = {
        "data": {
            "source": "SIMULATED (ml/generate_data.py)",
            "train_students": len(ds.train_users), "test_students": len(ds.test_users),
            "train_snapshots": int(len(X_tr)), "test_snapshots": int(len(X_te)),
            "train_discard_rate": float(y_tr.mean()), "test_discard_rate": float(y_te.mean()),
        },
        "model_selection": {
            "tree_depth_cv_pr_auc": {str(k): v for k, v in depth_cv.items()},
            "lr_C_due_cap_cv_pr_auc": {str(k): v for k, v in c_cv.items()},
            "chosen_tree_depth": best_depth, "chosen_lr_C": best_C,
            "chosen_lr_due_cap": best_cap,
            "platt_calibration": {"a": lr.platt_a, "b": lr.platt_b,
                                  "fitted_on": "out-of-fold scores, training students"},
        },
        "test_all_snapshots": results,
        "test_at_add_only": results_at_add,
    }
    (RESULTS / "metrics.json").write_text(json.dumps(metrics, indent=2))

    # ---- explanations -------------------------------------------------------
    rules = export_text(tree, feature_names=FEATURE_ORDER, show_weights=True, decimals=3)
    (RESULTS / "tree_rules.txt").write_text(rules)
    coefs = pd.DataFrame({
        "feature": FEATURE_ORDER,
        "coefficient": lr.lr.coef_[0],
    })
    coefs.loc[len(coefs)] = ["(intercept)", lr.lr.intercept_[0]]
    coefs.to_csv(RESULTS / "lr_coefficients.csv", index=False)

    # ---- figures ------------------------------------------------------------
    _plot_importance(tree, lr)
    _plot_pr_curves(y_te, {k: v for k, v in scores.items() if "uncalibrated" not in k})
    _plot_calibration(y_te, scores)
    _plot_confusions(results)
    fig, ax = plt.subplots(figsize=(22, 9))
    plot_tree(tree, feature_names=FEATURE_ORDER, class_names=["used", "discarded"],
              filled=True, rounded=True, impurity=False, proportion=True, fontsize=7, ax=ax)
    fig.savefig(RESULTS / "decision_tree.png", dpi=130, bbox_inches="tight")
    plt.close(fig)

    with open(RESULTS / "models.pkl", "wb") as f:
        pickle.dump({"tree": tree, "lr": lr, "priors": ds.priors,
                     "feature_order": FEATURE_ORDER}, f)

    _print_report(metrics, rules, coefs)


def _plot_importance(tree, lr) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    imp = pd.Series(tree.feature_importances_, index=FEATURE_ORDER).sort_values()
    imp.plot.barh(ax=axes[0], color="#2E6B34")
    axes[0].set_title("Decision tree: impurity-based importance")
    coef = pd.Series(lr.lr.coef_[0], index=FEATURE_ORDER)
    coef = coef.reindex(coef.abs().sort_values().index)
    coef.plot.barh(ax=axes[1], color=np.where(coef > 0, "#C53030", "#2B6CB0"))
    axes[1].set_title(f"Logistic regression coefficients\n(standardised; expiry capped at {lr.due_cap:g} d;"
                      " red = raises risk)")
    axes[1].axvline(0, color="black", lw=0.8)
    fig.tight_layout()
    fig.savefig(RESULTS / "feature_importance.png", dpi=130)
    plt.close(fig)


def _plot_calibration(y, scores) -> None:
    """Reliability diagram: predicted probability vs observed discard rate."""
    fig, ax = plt.subplots(figsize=(6.5, 5))
    ax.plot([0, 1], [0, 1], ls="--", color="gray", lw=0.8, label="perfect calibration")
    styles = {
        "logistic_regression_uncalibrated": ("#9E6B00", "LR, balanced weights (raw)"),
        "logistic_regression": ("#2B6CB0", "LR + Platt calibration (app)"),
        "decision_tree": ("#2E6B34", "Decision tree (explanations only)"),
    }
    for name, (color, label) in styles.items():
        frac, mean_pred = calibration_curve(y, scores[name], n_bins=10, strategy="quantile")
        brier = brier_score_loss(y, scores[name])
        ax.plot(mean_pred, frac, marker="o", ms=4, color=color, label=f"{label} (Brier {brier:.3f})")
    ax.set_xlabel("Predicted probability of discard")
    ax.set_ylabel("Observed discard rate")
    ax.set_title("Calibration on held-out students")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "calibration.png", dpi=130)
    plt.close(fig)


def _plot_pr_curves(y, scores) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 5))
    colors = {"decision_tree": "#2E6B34", "logistic_regression": "#2B6CB0",
              "baseline_expiry_le_3d": "#9E6B00"}
    for name, s in scores.items():
        p, r, _ = precision_recall_curve(y, s)
        ap = average_precision_score(y, s)
        ax.plot(r, p, label=f"{name} (PR-AUC {ap:.3f})", color=colors[name],
                drawstyle="steps-post" if name.startswith("baseline") else "default")
    ax.axhline(y.mean(), ls="--", color="gray", lw=0.8, label=f"chance ({y.mean():.3f})")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-recall on held-out students")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS / "pr_curves.png", dpi=130)
    plt.close(fig)


def _plot_confusions(results) -> None:
    names = ["decision_tree", "logistic_regression", "baseline_expiry_le_3d"]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4))
    for ax, name in zip(axes, names):
        cm = results[name]["confusion_matrix"]
        m = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
        ax.imshow(m, cmap="Greens")
        for (i, j), v in np.ndenumerate(m):
            ax.text(j, i, f"{v:,}", ha="center", va="center",
                    color="white" if v > m.max() / 2 else "black")
        ax.set_xticks([0, 1], ["used", "discarded"])
        ax.set_yticks([0, 1], ["used", "discarded"])
        ax.set_xlabel("predicted")
        ax.set_ylabel("actual")
        ax.set_title(name)
    fig.tight_layout()
    fig.savefig(RESULTS / "confusion_matrices.png", dpi=130)
    plt.close(fig)


def _print_report(metrics, rules, coefs) -> None:
    def table(res):
        rows = []
        for name, m in res.items():
            cm = m["confusion_matrix"]
            rows.append({"model": name, "acc": m["accuracy"], "prec": m["precision"],
                         "recall": m["recall"], "f1": m["f1"], "pr_auc": m["pr_auc"],
                         "roc_auc": m["roc_auc"], "brier": m["brier"],
                         "TN/FP/FN/TP": f"{cm['tn']}/{cm['fp']}/{cm['fn']}/{cm['tp']}"})
        return pd.DataFrame(rows).set_index("model").round(3).to_string()

    print("\n=== Test students, all snapshots ===")
    print(table(metrics["test_all_snapshots"]))
    print("\n=== Test students, at-add snapshot only (k = 0) ===")
    print(table(metrics["test_at_add_only"]))
    print("\n=== Decision tree rules ===")
    print(rules)
    print("=== Logistic regression coefficients (standardised numeric inputs) ===")
    print(coefs.round(4).to_string(index=False))


if __name__ == "__main__":
    # Run through the importable module so pickled classes (ScaledLR) are
    # stored as train.ScaledLR, not __main__.ScaledLR, and can be re-loaded.
    import train
    train.main()
