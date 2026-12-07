# DormiGo Waste Risk Predictor

A small machine-learning model inside the DormiGo app that gives every pantry
item a **0–100% risk of being thrown away instead of eaten**, so students can
use those items first.

> **The model is trained on SIMULATED data.** DormiGo does not yet have any real
> "used / discarded" history, so the training set comes from a simulation of
> dorm students (see [Data](#3-data)). The numbers below show that the pipeline
> works and how the models compare. They are **not** a measurement of real-world
> accuracy. The app already logs real events, and the same code retrains on them
> ([Future work](#11-future-work)).

![Expiry Tracker with risk badges](results/app/expiry_tracker.png)

---

## Contents

1. [Problem](#1-problem)
2. [Why this algorithm](#2-why-this-algorithm)
3. [Data](#3-data)
4. [Features](#4-features)
5. [Leakage and cold-start handling](#5-leakage-and-cold-start-handling)
6. [Training](#6-training)
7. [Results](#7-results)
8. [Integration into DormiGo](#8-integration-into-dormigo)
9. [How to run](#9-how-to-run)
10. [Limitations](#10-limitations)
11. [Future work](#11-future-work)
12. [References](#12-references)

---

## 1. Problem

Household food waste is a large share of all food waste worldwide (UNEP, 2024).
Much of it comes from everyday habits: buying more than you will eat, forgetting
what is in the fridge, and not planning meals (Quested et al., 2013; Stancu et
al., 2016; Schanes et al., 2018). Dorm students have all of these risks, plus
irregular schedules.

DormiGo already sorts the pantry by expiry date. Expiry alone misses two things:

* **People differ.** One student always finishes their eggs; another throws out
  half of every vegetable they buy.
* **"Expires soon" is not "will be wasted".** A 2-day-old pack of instant ramen
  that expires in 5 months is safe. A bag of kangkong bought by someone who
  never cooks is not, even though it has a week left.

**Task:** for every active pantry item, at any moment, predict the probability
that it will end up `discarded` rather than `used`. This is binary
classification. The positive class (`discarded`) is the minority.

## 2. Why this algorithm

The model has to run **on the phone, offline, in Dart, with no ML runtime**, and
its output has to be **explainable to a student**. That rules out large models
and points to two simple ones, each with a clear job:

| Model | Role in the app | Why |
|---|---|---|
| **Logistic regression** (`class_weight='balanced'`, scaled numeric + one-hot categorical, Platt-calibrated) | **Produces the risk % shown in the app** | Gives a smooth score for every item, not a few fixed levels. It is a dot product plus a sigmoid, so it ports to Dart in about 30 lines and matches Python to within 1e-12. Each coefficient is readable ("fridge storage raises risk"). |
| **Decision tree** (`max_depth` 3–5, `class_weight='balanced'`) | Explanation rules, exported as if/else | Readable rules such as "expires in ≤ 2 days → almost always discarded". Its scores take only a few fixed values (one per leaf), so it is a poor fit for a 0–100% score. |
| **Baseline rule** `days_until_expiry <= 3` | Comparison only | Roughly what the app did before. A model that cannot beat this is not worth shipping. |

`class_weight='balanced'` makes discards count as much as uses during training,
so the minority class is not ignored. It also pushes predicted probabilities
upward. To make "67%" mean "about 2 in 3 such items get thrown away", the LR's
scores are then **calibrated with Platt scaling** (Platt, 1999; Niculescu-Mizil &
Caruana, 2005), as described in [Training](#6-training).

## 3. Data

### 3.1 What the app records

Every time a student taps **✓ Mark as used** or **🗑 Discard** in the Expiry
Tracker, the app writes a row to a new Supabase table, `pantry_events`
([migration](../supabase/migrations/20261207000000_create_pantry_events.sql)):

| column | meaning |
|---|---|
| `user_id`, `item_id`, `item_name` | who, which item (no foreign key, so events survive the item being deleted) |
| `category`, `storage`, `quantity`, `unit` | snapshot of the item when it was resolved |
| `added_at`, `expiry_date` | when it was added, when it expires (expiry can be empty) |
| `action`, `action_at` | `used` or `discarded`, and when |

Row-level security restricts each student to reading and inserting their own
rows. Events are never updated. Hard deletes from the Pantry screen are **not**
logged, because they are usually corrections (a typo or a duplicate), not
waste. Guest users' events are kept in memory only.

### 3.2 The simulated dataset (`ml/generate_data.py`)

There is no real history yet, so `generate_data.py` simulates one 140-day
semester and writes rows with **exactly the same columns** as `pantry_events`
to `ml/data/synthetic_events.csv`. All randomness comes from one seed (`42`).

**Students (200).** Each student gets *hidden* habit parameters. The model never
sees them; it has to infer them from behaviour. They are saved to
`ml/data/synthetic_users_hidden.csv` for this README only.

| hidden parameter | distribution | sampled range |
|---|---|---|
| cooking days per week | uniform 1–6 | mean 3.5 |
| forgetfulness (items fade from mind) | Beta(2, 4) | 0.01 – 0.82 |
| expiry awareness (speeds up near expiry) | Beta(3, 3) | 0.06 – 0.93 |
| appetite per category | category mean × lognormal(0, 0.45) | e.g. vegetables 0.28 – 2.09 |
| 2 "disliked" foods | random, appetite × 0.3 | |
| shopping interval / items per trip / over-buying | uniform 3–9 days / uniform 2–7 / lognormal(0, 0.3) | |

**Foods (44).** These mirror the app's own seed list (rice, instant ramen, pancit
canton, pandesal, kangkong, pechay, eggs, tocino, longganisa, canned tuna, milk,
soy sauce…) across the five app categories (`vegetables, protein, grains, dairy,
other`). Each has realistic storage options (`shelf, fridge, freezer`), pack
sizes and units, and a shelf-life range per storage. The shelf lives are
approximations informed by common storage guidance such as USDA FoodKeeper and
by the app's seed data. They are not taken from a single source.

**How labels arise.** Each day, every item still in the pantry has a small chance
of being finished (`used`) or thrown out (`discarded`). The chance of being
finished goes up with cooking frequency, appetite for that category, and expiry
awareness when the item is within 3 days of expiry. It goes down the longer the
item sits (forgetfulness), when it is in the freezer (out of sight), for large
packs, and for disliked foods. Past expiry, perishables are almost never eaten
and are discarded at a rate set by the student's awareness. There is also a
small background spoilage rate before expiry, higher for fridge vegetables and
dairy.

**No hand-written label rules.** No line of the generator says "if X then
discarded". Labels come out of a noisy stochastic process, so the same
student and item can end either way.

**Resulting dataset:** 21,418 resolved items, **23.1% discarded** (target:
20–35%).

| | vegetables | dairy | protein | grains | other |
|---|---|---|---|---|---|
| discard rate | 35% | 27% | 21% | 13% | 6% |

Per student, the discard rate ranges from 1.3% to 57.7% (median 21.7%). Items
still in the pantry at the end of the semester have no label yet and are
dropped, as they would be in real data.

**Assumptions to keep in mind:** behaviour is stationary over the semester;
students do not influence each other; each item is resolved once (no partial
use); shopping, cooking and forgetting follow the simple processes above.

## 4. Features

`ml/features.py`. The Dart port, `lib/ai/waste_risk_model.dart`, implements
exactly the same definitions.

**Prediction points (snapshots).** The app re-scores items every time it opens,
so the model must work at any age of an item. Each item produces one snapshot
**at the moment it is added** and **one per day** after that, up to 30 days,
while it is still in the pantry. The label is the item's final outcome. That
gives 165,078 snapshots in total.

| feature | definition |
|---|---|
| `category`, `storage` | one-hot encoded (5 + 3 columns) |
| `days_until_expiry` | calendar days from the snapshot to expiry, clipped to [−14, 60]. No expiry → 60. The LR additionally caps it at 7 (see §6). |
| `days_since_added` | calendar days since it was added, clipped to [0, 60] |
| `quantity_norm` | quantity ÷ median quantity for that unit in the training data (pcs 4, g 500, kg 2, L 1), clipped to [0, 10] |
| `user_past_waste_rate_item` | this student's past discard rate for this food (name lower-cased, whitespace-normalised) |
| `user_past_waste_rate_category` | this student's past discard rate for this category |
| `user_history_count` | number of the student's items resolved so far, clipped to [0, 100] |

## 5. Leakage and cold-start handling

**Leakage** happens when training uses information that would not be available
at prediction time (Kaufman et al., 2012). Three safeguards:

1. **Strictly past events only.** The history features of a snapshot at time *t*
   count only events with `action_at < t`. The item's own outcome always comes
   after its snapshots, so it can never leak. `leakage_self_check()` recomputes
   the counts by brute force for 300 random snapshots and asserts they match. It
   runs on every training.
2. **Split by student, not by row.** `GroupShuffleSplit` (75/25, seed 42) puts
   whole students in either the training set (150) or the test set (50). A
   random row split would put the same student's habits on both sides and
   inflate the scores.
3. **Global statistics from training students only.** The fallback category
   waste rates and the unit medians are computed only from training students.
   Hyper-parameters and calibration also use only training students, through
   student-grouped 5-fold cross-validation.

**Cold start.** A new student has no history:

* With fewer than **3** resolved items, both personal rates are set to the
  **global category waste rate** from the training students (vegetables 0.35,
  dairy 0.27, protein 0.20, grains 0.13, other 0.05).
* After that, rates are **smoothed toward that fallback** (additive smoothing /
  shrinkage, as in Micci-Barreca, 2001), so one thrown-out spinach bag does not
  mean "100% spinach waster":

  ```
  category_rate = (discards_cat  + 5 × global_cat_rate) / (n_cat  + 5)
  item_rate     = (discards_item + 3 × category_rate)   / (n_item + 3)
  ```

The app says which case applies. A new user's badge tooltip and Amigo reply say
"based on typical student habits"; once 3 or more items have been resolved, they
say "based on your habits".

## 6. Training

`ml/train.py`. All seeds are fixed. Rerunning the whole pipeline (generate →
train → export → Dart) reproduces byte-identical outputs.

* **Hyper-parameters** are chosen by student-grouped 5-fold cross-validation on
  the training students, using PR-AUC as the score (better suited than ROC-AUC
  when positives are the minority; Saito & Rehmsmeier, 2015):
  * Tree depth ∈ {3, 4, 5} → **5** (CV PR-AUC 0.700 / 0.726 / 0.744), with
    `min_samples_leaf=200`.
  * LR `C` ∈ {0.01, 0.1, 1} × expiry cap ∈ {7, 14, 21, 60 days} → **C = 1, cap =
    7** (CV PR-AUC 0.766 at cap 7 vs 0.742 uncapped; `C` made no difference).
* **Why cap expiry for the LR?** Waste risk is not linear in days to expiry. An
  item 60 days out is not "8× safer" than one 7 days out. Without the cap, the
  linear term over-credits long-life items, and the `freezer` and `other`
  coefficients turn *positive* to compensate, which is counter-intuitive and
  misleading. With the cap at 7, all signs match intuition (table below). The
  tree needs no cap because it splits on thresholds.
* **Calibration.** The final LR is fitted on all training students. A 1-D
  logistic fit `p = sigmoid(a·z + b)` on its raw score `z` is then fitted on
  **out-of-fold** scores from the same 5 student-grouped folds, giving
  `a = 0.983`, `b = −0.607`. This is equivalent to scikit-learn's
  `CalibratedClassifierCV(method="sigmoid", ensemble=False)`. It is monotonic,
  so it changes the probabilities but not the ranking.

## 7. Results

All numbers are on the **50 held-out test students** (40,133 snapshots, 38.0%
of them discards). Thresholded metrics use 0.5 unless noted; the app's badge
uses **0.6**. Full output: [`results/metrics.json`](results/metrics.json).

### 7.1 All snapshots

| model | accuracy | precision | recall | F1 | **PR-AUC** | ROC-AUC | Brier ↓ |
|---|---|---|---|---|---|---|---|
| Baseline: `days_until_expiry <= 3` | 0.731 | 0.802 | 0.387 | 0.522 | 0.543 | 0.664 | 0.269 |
| Decision tree (depth 5) | 0.740 | 0.644 | 0.705 | **0.673** | 0.743 | 0.814 | 0.173 |
| LR, uncalibrated | 0.747 | 0.660 | 0.688 | 0.674 | **0.764** | **0.818** | 0.171 |
| **LR, calibrated (app)** @ 0.5 | **0.758** | 0.749 | 0.545 | 0.631 | **0.764** | **0.818** | **0.164** |
| **LR, calibrated (app)** @ 0.6 | 0.753 | **0.805** | 0.460 | 0.586 | 0.764 | 0.818 | 0.164 |

Confusion matrices (rows = actual, TN / FP / FN / TP):

| model | TN | FP | FN | TP |
|---|---|---|---|---|
| Baseline | 23,450 | 1,451 | 9,340 | 5,892 |
| Decision tree | 18,956 | 5,945 | 4,500 | 10,732 |
| LR calibrated @ 0.5 | 22,115 | 2,786 | 6,928 | 8,304 |
| LR calibrated @ 0.6 (app badge) | 23,202 | 1,699 | 8,220 | 7,012 |

### 7.2 Only the moment an item is added (5,033 snapshots, 24% discards)

The hardest case: nothing has happened to the item yet.

| model | accuracy | precision | recall | F1 | PR-AUC | Brier ↓ |
|---|---|---|---|---|---|---|
| Baseline | 0.752 | 0.464 | 0.182 | 0.262 | 0.282 | 0.248 |
| Decision tree | 0.738 | 0.457 | 0.474 | **0.465** | 0.421 | 0.184 |
| LR calibrated | **0.765** | **0.519** | 0.330 | 0.404 | **0.475** | **0.159** |

### 7.3 What the numbers say

* **Both models clearly beat the expiry rule.** PR-AUC rises from 0.54 to 0.76,
  and at the moment of adding from 0.28 to 0.48. The rule's high precision
  (0.80) comes from only firing on items that are about to expire; it misses
  61% of discards.
* **LR ranks best and gives the most trustworthy probabilities**, so it drives
  the app. Calibration cuts the Brier score from 0.171 to 0.164 without changing
  the ranking.
* **The app's 0.6 threshold favours precision.** When the badge appears, 80% of
  those items really are discarded, but it flags only 46% of the discards. That
  suits a warning label (few false alarms), and the risk-sorted list still puts
  the lower-risk discards near the top.
* **The tree is dominated by expiry.** 87% of its impurity importance is
  `days_until_expiry`. Personal history adds a smaller but real signal; it is
  the first split once expiry is more than 2 days away.

### 7.4 Figures (`ml/results/`)

| | |
|---|---|
| ![PR curves](results/pr_curves.png) | ![Calibration](results/calibration.png) |
| Precision–recall on test students | Calibration: raw LR and the tree over-predict; the calibrated LR follows the diagonal within about 0.07 |
| ![Feature importance](results/feature_importance.png) | ![Confusion matrices](results/confusion_matrices.png) |
| Tree importance and LR coefficients | Confusion matrices at 0.5 |

The full tree is in [`results/decision_tree.png`](results/decision_tree.png) and
[`results/tree_rules.txt`](results/tree_rules.txt).

### 7.5 The rules and weights

**Decision tree, top 3 levels** (full depth-5 if/else in `export/model.json`;
ranges are the leaf probabilities below each branch, under balanced weights):

```
if days_until_expiry <= 27.5:
    if days_until_expiry <= 2.5:
        if days_until_expiry <= 0.5:        -> 0.92–1.00  (expired / due today)
        else:                                -> 0.49–0.93
    else:
        if user_past_waste_rate_category <= 0.286:  -> 0.32–0.66
        else:                                        -> 0.58–0.81  (habitual waster)
else:
    if days_until_expiry <= 59.5:
        if days_since_added <= 11.5:         -> 0.13–0.48
        else:                                -> 0.26–0.70  (forgotten)
    else:
        if storage is not freezer:           -> 0.11–0.28
        else:                                -> 0.02–0.55
```

**Logistic regression coefficients** (on standardised numeric inputs; positive
raises risk):

| feature | coef | | feature | coef |
|---|---|---|---|---|
| days_until_expiry (capped at 7) | **−1.097** | | storage = fridge | +0.417 |
| days_since_added | +0.347 | | storage = shelf | −0.340 |
| quantity_norm | +0.328 | | storage = freezer | −0.171 |
| user_past_waste_rate_item | +0.276 | | category = vegetables | +0.326 |
| user_past_waste_rate_category | +0.276 | | category = dairy | +0.136 |
| user_history_count | −0.073 | | category = protein | −0.048 |
| intercept | −0.094 | | category = other | −0.197 |
| | | | category = grains | −0.310 |

## 8. Integration into DormiGo

```
 Expiry Tracker ✓ / 🗑 ──▶ PantryProvider.resolveItemStatus ──▶ pantry_events (Supabase, RLS)
                                         │                         (guests: in memory)
                                         ▼
                            UserHistory.fromEvents(events)        lib/ai/user_history.dart
                                         │
          PantryItem ──▶ computeWasteRiskFeatures ──▶ predictWasteRisk  lib/ai/waste_risk_model.dart
                                                          │            (GENERATED from model.json)
                         PantryProvider.wasteRiskFor ◀────┘   cached per day; cleared on any change,
                                 │                             new day or app resume
         ┌───────────────────────┼─────────────────────────────┐
         ▼                       ▼                             ▼
  Expiry Tracker          Food Waste Monitor                 Amigo
  "Likely to be wasted"   "Most wasted categories"           top 3 risky items + reason
  badge (≥ 0.6),          (from pantry_events)               ("You usually don't finish
  high-risk first                                             spinach — try using it today.")
```

| Python | Dart |
|---|---|
| `export_model.py` → `export/model.json` (LR weights, scaler mean/scale, Platt a/b, priors, tree as if/else + node list) | |
| `export_to_dart.py` | → `lib/ai/waste_risk_model.dart` with `double predictWasteRisk(PantryItem item, UserHistory history)` returning 0–1, plus `explainWasteRisk()` (tree path) |
| `export/parity_cases.json` (20 held-out rows) | `test/ai/waste_risk_model_test.dart` checks every feature and both models' outputs to within **1e-6**. They actually agree to within 1e-12, because the Dart code mirrors scikit-learn's 32-bit tree comparisons and computes calendar days in UTC. |

Screens (`lib/screens/`):

* **Expiry Tracker.** A red "Likely to be wasted · NN%" badge appears when risk
  is ≥ 0.6, with a tooltip saying whose habits the score is based on.
  High-risk items move to the top of the *This week* list, and the *Use First!*
  banner shows the riskiest item due within 3 days.
* **Food Waste Monitor.** A new *Most wasted categories* card ("3 of 5 tossed").
  Home → *View Stats* now opens this screen; it used to open a placeholder.
* **Amigo.** A new starter prompt, "What should I use first so nothing goes to
  waste?", plus a rule that answers waste and expiry questions with the top 3
  risky items and a reason.

| Food Waste Monitor | Amigo |
|---|---|
| ![](results/app/food_waste_monitor.png) | ![](results/app/amigo.png) |

`test/ai/waste_risk_integration_test.dart` covers events being logged and
changing risk, badge count and ordering, the new card, and Amigo's reason text.

## 9. How to run

```bash
# Python 3.10+ (developed on 3.14)
python3 -m venv ml/.venv
ml/.venv/bin/pip install -r ml/requirements.txt

ml/.venv/bin/python ml/generate_data.py      # -> ml/data/synthetic_events.csv  (~4 s)
(cd ml && .venv/bin/python train.py)         # -> ml/results/*  (~40 s)
ml/.venv/bin/python ml/export_model.py       # -> ml/export/model.json, parity_cases.json
ml/.venv/bin/python ml/export_to_dart.py     # -> lib/ai/waste_risk_model.dart

flutter test test/ai/                        # Dart == Python parity + integration tests
```

`python ml/features.py` prints the dataset summary and runs the leakage
self-check on its own.

**Database:** apply `supabase/migrations/20261207000000_create_pantry_events.sql`
(`supabase db push`, or paste it into the Supabase SQL editor). Until it is
applied, the app keeps working, but events stay in memory.

## 10. Limitations

* **Simulated data (the big one).** The models learn the patterns written into
  the simulator, so these results are optimistic and say nothing yet about real
  students. Real behaviour will be noisier and may hinge on things not simulated
  (shared fridges, exams, budget).
* **Snapshot weighting.** Items that sit longer produce more daily snapshots,
  and wasted items tend to sit longer, so the snapshot discard rate (35–38%) is
  higher than the item rate (23%). The at-add table (§7.2) is the fairer
  per-item view.
* **Calibration is approximate.** Platt scaling has 2 parameters. The calibrated
  curve still under-predicts by up to about 0.07 around 30–40% and slightly
  over-predicts around 70%. Isotonic regression could fit better, but it would
  need much more data.
* **The badge misses about half of discards** at 0.6 (recall 0.46). Lowering the
  threshold trades precision for recall (see the PR curve).
* **Item matching is by exact normalised name.** "Egg" and "Eggs" count as
  different foods for the per-item rate (the category rate still links them).
* **No partial use.** An item is either fully used or discarded, as in the app.
* **What is not logged.** Pantry-screen hard deletes, and guest events after the
  app restarts.
* **Explanations are simple.** Amigo's reasons come from a few readable rules
  over the same features (personal item rate, expiry, category rate, age).
  `explainWasteRisk()` (the tree path) is exported and tested but not shown in
  the UI yet.
* **Food Waste Monitor.** Its ring, monthly counts and weekly bars are still
  the original hard-coded mock values; only the new card uses real data.

## 11. Future work

* **Retrain on real `pantry_events`.** After a term of use, export the table as
  CSV from Supabase and run:

  ```bash
  WASTE_EVENTS_CSV=path/to/pantry_events.csv (cd ml && .venv/bin/python train.py)
  ml/.venv/bin/python ml/export_model.py && ml/.venv/bin/python ml/export_to_dart.py
  flutter test test/ai/
  ```

  The columns already match. UTC timestamps are converted to `Asia/Manila`
  (override with `WASTE_TZ`), so calendar days match what students saw. Compare
  the new metrics with §7 before shipping.
* **Evaluate over time:** train on earlier weeks and test on later ones, to
  mirror real deployment.
* **Personal calibration:** re-check calibration per category once real data
  exists, and consider isotonic calibration.
* **Richer signals:** partial use, the "Mark used" path from recipes, meal plans
  from Amigo, and opened vs sealed packs.
* **A/B test the badge:** does seeing "Likely to be wasted" actually reduce
  discards? That is the outcome that matters.
* **Wire up the remaining Food Waste Monitor stats** (used/discarded counts,
  weekly trend) from `pantry_events`.

## 12. References

* Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data
  mining: Formulation, detection, and avoidance. *ACM Transactions on Knowledge
  Discovery from Data, 6*(4), Article 15.
* Micci-Barreca, D. (2001). A preprocessing scheme for high-cardinality
  categorical attributes in classification and prediction problems. *ACM SIGKDD
  Explorations Newsletter, 3*(1), 27–32.
* Niculescu-Mizil, A., & Caruana, R. (2005). Predicting good probabilities with
  supervised learning. In *Proceedings of the 22nd International Conference on
  Machine Learning (ICML)* (pp. 625–632).
* Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python.
  *Journal of Machine Learning Research, 12*, 2825–2830.
* Platt, J. (1999). Probabilistic outputs for support vector machines and
  comparisons to regularized likelihood methods. In A. Smola et al. (Eds.),
  *Advances in Large Margin Classifiers* (pp. 61–74). MIT Press.
* Quested, T. E., Marsh, E., Stunell, D., & Parry, A. D. (2013). Spaghetti soup:
  The complex world of food waste behaviours. *Resources, Conservation and
  Recycling, 79*, 43–51.
* Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more
  informative than the ROC plot when evaluating binary classifiers on imbalanced
  datasets. *PLOS ONE, 10*(3), e0118432.
* Schanes, K., Dobernig, K., & Gözet, B. (2018). Food waste matters: A
  systematic review of household food waste practices and their policy
  implications. *Journal of Cleaner Production, 182*, 978–991.
* Stancu, V., Haugaard, P., & Lähteenmäki, L. (2016). Determinants of consumer
  food waste behaviour: Two routes to food waste. *Appetite, 96*, 7–17.
* United Nations Environment Programme (2024). *Food Waste Index Report 2024*.
  Nairobi: UNEP.
* U.S. Department of Agriculture, Food Safety and Inspection Service.
  *FoodKeeper App* (storage times used as a rough guide for the simulated shelf
  lives). https://www.foodsafety.gov/keep-food-safe/foodkeeper-app
* scikit-learn documentation (version 1.9):
  [Decision Trees](https://scikit-learn.org/stable/modules/tree.html) ·
  [Logistic regression](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression) ·
  [Cross-validation iterators for grouped data](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data) ·
  [Probability calibration](https://scikit-learn.org/stable/modules/calibration.html) ·
  [Model evaluation metrics](https://scikit-learn.org/stable/modules/model_evaluation.html)
