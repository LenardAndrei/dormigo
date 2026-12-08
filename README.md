<h1 align="center">DORMIGO</h1>
<h3 align="center">A Smart Pantry and Recipe Recommendation Mobile Application for Dormitory Students<br>extended with a Data Science pipeline and an on-device Waste Risk Predictor</h3>

<div align="center">

![Dart](https://img.shields.io/badge/Dart-Language-0175C2?style=flat-square&logo=dart)
![Flutter](https://img.shields.io/badge/Flutter-Framework-02569B?style=flat-square&logo=flutter)
![Supabase](https://img.shields.io/badge/Supabase-Backend-3FCF8E?style=flat-square&logo=supabase)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-4169E1?style=flat-square&logo=postgresql)
![Python](https://img.shields.io/badge/Python-Data%20Science-3776AB?style=flat-square&logo=python)
![scikit-learn](https://img.shields.io/badge/scikit--learn-ML-F7931E?style=flat-square&logo=scikitlearn)
![Platform](https://img.shields.io/badge/Platform-Android-3DDC84?style=flat-square&logo=android)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Status](https://img.shields.io/badge/Status-In%20Development-yellow?style=flat-square)

</div>

![Dormigo](Dormigo.png)

DORMIGO helps dormitory students manage their food inventory, track expiration dates, and find recipes that fit their pantry and their limited cooking equipment. This repository is a **fork of [nikkibuttowsk/dormigo](https://github.com/nikkibuttowsk/dormigo)**. On top of the original Flutter application, it adds:

- **A reproducible Data Science pipeline** (`ds/`) that acquires, cleans, profiles and analyzes 790 recipes from TheMealDB and 1,412 USDA FoodKeeper storage records, and exports database-ready seed tables.
- **A Waste Risk Predictor** (`ml/` → `lib/ai/`): a calibrated logistic regression model. It is trained in Python, exported to plain Dart, and runs offline on the phone to estimate each pantry item's probability of being thrown away.

> [!NOTE]
> The Waste Risk Predictor is currently trained on **simulated** student behaviour, because no real usage history exists yet. Its metrics demonstrate that the pipeline works and how the models compare. They are not a measure of real-world accuracy. See [Project Scope and Limitations](#project-scope-and-limitations).

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [Data Science and Machine Learning Implementations](#data-science-and-machine-learning-implementations)
   - [Part A: Data Science Pipeline (`ds/`)](#part-a-data-science-pipeline-ds)
   - [Part B: Waste Risk Predictor (`ml/`)](#part-b-waste-risk-predictor-ml)
4. [Data Science Workflow and Architecture](#data-science-workflow-and-architecture)
5. [Technology Stack](#technology-stack)
6. [Repository Structure](#repository-structure)
7. [Installation and Setup](#installation-and-setup)
8. [Project Scope and Limitations](#project-scope-and-limitations)
9. [Future Enhancements](#future-enhancements)
10. [Developers and Acknowledgements](#developers-and-acknowledgements)
11. [License](#license)
12. [References](#references)

---

## Project Overview

### The original application

DORMIGO is a Flutter mobile application written in Dart and backed by Supabase (PostgreSQL). It was designed for students in dormitories and boarding houses. These students deal with limited storage, busy academic schedules, and restricted cooking equipment. Without an organized inventory, ingredients are forgotten, expiration dates are overlooked, and unnecessary purchases add to food waste.

The original project covers the main food-management loop:

1. Add ingredients to a digital pantry.
2. Monitor their expiration dates.
3. Find recipes that match the pantry and the available dorm appliances.
4. Follow step-by-step cooking instructions.
5. Track what was used or discarded.

**Target users:**

- Dormitory students
- College students with limited time, budget, storage, and appliances
- Students in shared accommodation
- Future developers who maintain or extend the app

### What this fork adds

The original app sorts the pantry by expiry date. However, *"expires soon"* is not the same as *"will be wasted"*: students differ in how reliably they finish what they buy. The original app also relies on 30 hand-written demo recipes. This fork adds two Data Science workstreams to address both gaps:

| Workstream | Question it answers | Status |
|---|---|---|
| **DS pipeline** (`ds/`) | What does real recipe and food-storage data say about ingredient coverage, dorm-appliance feasibility, short-shelf-life foods, and "rescue" recipes? | Offline analysis and CSV seed exports. **Not yet imported into Supabase or used by the app.** |
| **Waste Risk Predictor** (`ml/`, `lib/ai/`) | Which pantry items is *this* student most likely to throw away? | **Integrated** into the Expiry Tracker, Food Waste Monitor, and Amigo assistant. Trained on simulated data. |

---

## Key Features

### Core application features (inherited from the original project)

| Feature | What the current code does |
|---|---|
| **Smart Digital Pantry** | Add, edit, and delete food items with quantity, unit, storage location, and expiry date. Items can carry a photo (camera or gallery, uploaded to Supabase Storage). Duplicate entries are merged with per-batch expiry notes. The food category is inferred from the item name using keyword rules. |
| **Expiry Date Tracker** | Lists items by urgency, highlights items close to expiry, and lets the user mark items as *used* or *discarded*. |
| **Recipe Recommendations** | Ranks the 30 built-in recipes (`lib/database/seed_data.dart`) by how many of their ingredients are in the pantry, and filters them by the user's appliances. |
| **Dorm Equipment Filter** | Six supported appliances: Rice Cooker, Kettle, Microwave, Hot Plate, Toaster, Electric Pan. |
| **Step-by-Step Cooking Guide** | Ingredients, measurements, steps, and preparation time for each recipe. |
| **Food Waste Monitor** | A statistics screen for used vs. discarded food. |
| **Amigo assistant** | A floating in-app chat assistant. It answers with rule-based logic over the user's pantry, equipment, and the built-in recipes (meal plans, ingredient swaps, equipment-specific ideas). No external AI or LLM service is called. |
| **Accounts and profiles** | Supabase authentication, guest mode, editable profile and avatar, per-user data, and clickable notifications. |

> The original project objectives also describe *AI-assisted food identification from photos* and *AI-generated recipe recommendations*. The current code base implements these with rule-based logic (keyword category inference, ingredient-overlap ranking). It does not use a trained vision model or an external AI API.

### Data Science and ML enhancements (added in this fork)

| Enhancement | Where it appears |
|---|---|
| **Waste risk score (0–100%) for every pantry item** | Expiry Tracker: a *"Likely to be wasted · NN%"* badge when risk ≥ 60%. High-risk items sort first, and the *Use First!* banner shows the riskiest item due within 3 days. |
| **Personalised from the user's own history** | Every *used* / *discarded* action is logged to a new `pantry_events` table and feeds the model's per-user features. |
| **"Most wasted categories" card** | Food Waste Monitor, computed from real `pantry_events`. Home → *View Stats* now opens this screen instead of a placeholder. |
| **Waste-aware Amigo replies** | A new starter prompt, *"What should I use first so nothing goes to waste?"*, returns the top 3 risky items with a reason. |
| **Curated recipe and food-storage datasets** | `ds/data/seed/`: 8 cleaned tables, 12,168 rows, ready for future database import. |
| **Analytical reports and charts** | `ds/analysis/`: ingredient coverage, equipment feasibility, storage-guidance profiling, rescue-recipe candidates. |

---

## Data Science and Machine Learning Implementations

### Part A: Data Science Pipeline (`ds/`)

A set of Python scripts (pandas, matplotlib, requests) that turns two public datasets into clean relational tables and answers dorm-specific questions about them. The full methodology and script-level notes are in [`ds/README.md`](ds/README.md).

#### A.1 Data acquisition and cleaning

- **Purpose:** Replace hand-written demo content with real, structured recipe and food-storage data.
- **Methodology:**
  - [TheMealDB](https://www.themealdb.com/api.php) is fetched by first letter (`search.php?f=a…z`). The raw responses are saved per letter, and meals are de-duplicated by `idMeal`.
  - The [USDA FSIS FoodKeeper](https://catalog.data.gov/dataset/fsis-foodkeeper-data) JSON is normalized into products, categories, shelf-life records, cooking tips, and cooking methods.
  - Source identifiers, blank values, special duration units, and repeated recipe–ingredient rows are **preserved, not silently dropped**.
- **Implementation:** `ds/src/fetch_themealdb.py`, `clean_themealdb.py`, `clean_foodkeeper.py`, plus `inspect_*` / `profile_*` scripts for duplicate and schema checks.
- **Output:** `ds/data/processed/`

| Table | Rows | Source |
|---|---:|---|
| `recipes.csv` | 790 | TheMealDB |
| `ingredients.csv` | 946 | TheMealDB |
| `recipe_ingredient.csv` | 8,152 | TheMealDB |
| `foods.csv` | 661 | FoodKeeper |
| `food_categories.csv` | 25 | FoodKeeper |
| `shelf_life.csv` | 1,412 | FoodKeeper |
| `cooking_tips.csv` | 93 | FoodKeeper |
| `cooking_methods.csv` | 89 | FoodKeeper |

#### A.2 Data quality assessment

- **Purpose:** Document missingness and referential integrity before any analysis.
- **Implementation:** `ds/src/generate_data_quality_report.py` → [`ds/analysis/data_quality_report.txt`](ds/analysis/data_quality_report.txt)
- **Findings:**
  - No invalid recipe, ingredient, category, or shelf-life references.
  - 279 repeated recipe–ingredient groups (51 exact duplicates, 228 with different measurements). These are retained.
  - 3 cooking tip/method records reference products absent from `foods.csv`. These are retained and documented.
  - Notable missingness: `storage_tips` (1,222 / 1,412) and `min/max_duration` (~190) in `shelf_life`.

#### A.3 Ingredient-to-food crosswalk and coverage analysis

- **Purpose:** Link recipe ingredients (TheMealDB) to storage guidance (FoodKeeper). This makes it possible to ask how long the ingredients of a recipe keep.
- **Methodology:** A conservative, auditable matching process:
  - Exact normalized-name matches with a single product are labelled `exact_unique`.
  - Hand-curated mappings are labelled `manual_approved`.
  - Uncertain candidates are kept apart as `proposed_manual_review` or `ambiguous_review`.
  - **Only `exact_unique` and `manual_approved` count as confirmed.**
  - Coverage is reported both per unique ingredient and weighted by how often each ingredient appears in recipes.
- **Implementation:** `build_ingredient_food_crosswalk.py` (initial generation only; rerunning it overwrites manual review decisions), `calculate_crosswalk_coverage.py`, `generate_coverage_charts.py`
- **Output:** `ds/analysis/ingredient_food_crosswalk.csv`, `coverage_summary.csv`
  - **107 confirmed ingredients**
  - **11.31%** unique-ingredient coverage
  - **36.57%** usage-weighted coverage. The confirmed ingredients are the ones recipes use most.

<p align="center"><img src="ds/analysis/usage_weighted_coverage.png" alt="Recipe-ingredient occurrences by crosswalk match status" width="650"></p>

#### A.4 Recipe equipment feasibility

- **Purpose:** Estimate which recipes can actually be cooked with DORMIGO's six supported dorm appliances.
- **Methodology:** TheMealDB has no structured equipment field, so feasibility is inferred from instruction-text keyword evidence and cooking-method evidence, then resolved by manual recipe-level review. Mapping rules ([`equipment_mapping_rules.csv`](ds/analysis/equipment_mapping_rules.csv)) record a confidence level for each method:
  - Stovetop cooking maps to *Hot Plate* (inferred).
  - Oven, grill, and air-fryer cooking are *unsupported*.
  - Deep frying and steaming are *conditional* on a hot plate.
  - Generic pan or boiling mentions require manual review.
- **Implementation:** `build_equipment_keyword_evidence.py`, `build_cooking_method_evidence.py`, `build_recipe_equipment_evidence.py`, `review_direct_equipment_mentions.py`, `generate_equipment_feasibility_chart.py`. The reviewed evidence lives in `equipment_evidence_master.csv` and the per-method `*_equipment_review.csv` files.
- **Output:** [`recipe_equipment_feasibility.csv`](ds/analysis/recipe_equipment_feasibility.csv), with a status for all 790 recipes:
  - 313 hot-plate candidates
  - 64 conditional hot-plate
  - 22 need no cooking
  - 367 (46.5%) need unsupported equipment
  - 7 remain `needs_manual_review`

<p align="center"><img src="ds/analysis/equipment_feasibility.png" alt="Recipe equipment feasibility across 790 recipes" width="700"></p>

#### A.5 Food storage and shelf-life guidance analysis

- **Purpose:** Profile how long foods keep under each storage method, and identify short-shelf-life items.
- **Methodology:**
  - Each FoodKeeper record is classified as one of: numeric duration, indefinite, package-date, condition-based, text-only, not recommended, and so on.
  - Numeric durations are summarized by storage method (Pantry / Refrigerate / Freeze) and by food category.
  - Records with a maximum duration of 7 days or less are binned into analytical urgency bands: ≤1 day, 1–3 days, 3–7 days. These bands are the project's own grouping, not an official FoodKeeper classification.
- **Implementation:** `analyze_spoilage.py`, `generate_spoilage_charts.py`
- **Output:**
  - 1,219 of 1,412 records have a numeric duration.
  - **295 records are short-duration** (12 ≤1 day, 87 in 1–3 days, 196 in 3–7 days).
  - Summaries and charts are in `ds/analysis/` (`spoilage_classification.png`, `numeric_storage_method.png`, `category_shelf_life_coverage.png`, `short_duration_urgency.png`).

This describes *published storage guidance*. It does not measure observed spoilage.

#### A.6 Rescue recipe candidates

- **Purpose:** Find recipes that could use up perishable ingredients and that are cookable in a dorm.
- **Methodology:** Join the outputs of A.3 → A.5 → A.4:
  1. Start from confirmed crosswalk ingredients.
  2. Keep those with short-duration storage guidance.
  3. Collect the recipes that contain them.
  4. Split the recipes by equipment feasibility. *Primary* means hot-plate, kettle, or no-cook. *Conditional* means conditional or alternative hot-plate or toaster.
- **Implementation:** `analyze_rescue_recipes.py`, `generate_rescue_charts.py`
- **Output:**
  - 22 short-duration confirmed ingredients
  - 354 matching recipe–ingredient records
  - **285 candidate recipes**: **154 primary dorm-compatible** ([`dorm_rescue_recipe_candidates.csv`](ds/analysis/dorm_rescue_recipe_candidates.csv)) and 22 conditional

These are dataset-level candidates, not personalized recommendations based on a user's pantry.

#### A.7 Seed data export

- **Purpose:** Provide clean, validated tables for a future migration from the 30 demo recipes to a real recipe database.
- **Implementation:** [`ds/data/seed/`](ds/data/seed/) holds 8 CSV tables (12,168 rows), [`seed_manifest.csv`](ds/data/seed/seed_manifest.csv) (row counts and primary keys), and [`README.md`](ds/data/seed/README.md) (relationships and validation results). The seed files are checked against `data/processed/` with SHA-256 checksums.
- **Integration:** **Not yet imported into Supabase.** No app schema was created or changed by the DS pipeline.

---

### Part B: Waste Risk Predictor (`ml/`)

A binary classifier that predicts, for every active pantry item, the probability that it will end up **discarded rather than used**. Full documentation, including the cited literature, is in [`ml/README.md`](ml/README.md).

<p align="center"><img src="ml/results/app/expiry_tracker.png" alt="Expiry Tracker with Likely-to-be-wasted badges" width="300"></p>

#### B.1 Problem framing and model choice

The model must run **offline, on the phone, in plain Dart, with no ML runtime**, and its output must be explainable to a student. Three approaches are compared:

| Model | Role | Rationale |
|---|---|---|
| **Logistic regression** (balanced class weights, standardized numeric + one-hot categorical features, Platt-calibrated) | **Produces the risk % shown in the app** | Smooth, calibrated probabilities. It is a dot product plus a sigmoid, so it ports to Dart exactly, and each coefficient is interpretable. |
| **Decision tree** (depth 5, `min_samples_leaf=200`) | Readable explanation rules, exported as if/else | Clear rules, but its leaf-level probabilities are too coarse for a 0–100% score. |
| **Baseline rule** `days_until_expiry <= 3` | Comparison only | Approximates the original expiry-only behaviour. |

#### B.2 Data: event logging and simulation

- **Real data collection:** A Supabase migration ([`supabase/migrations/20261207000000_create_pantry_events.sql`](supabase/migrations/20261207000000_create_pantry_events.sql)) adds an append-only `pantry_events` table:
  - Each row is a snapshot of the item (category, storage, quantity, unit, dates) plus the action (`used` / `discarded`).
  - It is written each time a user resolves an item in the Expiry Tracker.
  - Row-level security restricts each user to their own rows.
  - Guest events stay in memory.
- **Training data (simulated):** No real history exists yet, so `ml/generate_data.py` simulates a 140-day semester and produces rows with the **same columns as `pantry_events`**:
  - **Students:** 200, each with hidden habit parameters: cooking frequency, forgetfulness, expiry awareness, per-category appetite, disliked foods, and shopping behaviour.
  - **Foods:** 44, mirroring the app's seed list.
  - **Seed:** 42
  - **Labels:** No hand-written label rules. Labels emerge from a stochastic daily process.
  - **Result:** 21,418 resolved items, **23.1% discarded**. The rate varies by category, from 35% for vegetables to 6% for "other".

#### B.3 Feature engineering (`ml/features.py`)

Each item is scored at the moment it is added and then once per day for up to 30 days. This gives 165,078 training snapshots, matching how the app re-scores items whenever it opens.

| Feature | Definition |
|---|---|
| `category`, `storage` | One-hot (5 + 3 columns) |
| `days_until_expiry` | Days to expiry, clipped to [−14, 60]; no expiry → 60. The LR caps it at 7. |
| `days_since_added` | Item age in days, clipped to [0, 60] |
| `quantity_norm` | Quantity ÷ training median for its unit, clipped to [0, 10] |
| `user_past_waste_rate_item` / `_category` | The user's past discard rate for this food / category, smoothed toward the global category rate |
| `user_history_count` | Number of the user's resolved items so far, clipped to [0, 100] |

**Leakage controls:**
- History features use only events strictly before the snapshot time. A brute-force `leakage_self_check()` runs on every training.
- The train/test split is **by student** (`GroupShuffleSplit`, 150 / 50).
- All global statistics come from training students only.

**Cold start:**
- Users with fewer than 3 resolved items fall back to global category waste rates.
- After that, personal rates are shrunk toward the fallback with additive smoothing.
- The UI states whether a score is *"based on typical student habits"* or *"based on your habits"*.

#### B.4 Training and calibration (`ml/train.py`)

- **Hyperparameter search:** Student-grouped 5-fold cross-validation on the training students, scored by **PR-AUC**, which suits the imbalanced positive class.
  - Selected tree depth: 5.
  - Selected LR settings: `C = 1` and a 7-day expiry cap (CV PR-AUC 0.766, vs. 0.742 uncapped).
- **Calibration:** Platt scaling is fitted on out-of-fold LR scores (`a = 0.983`, `b = −0.607`). The calibration is monotonic, so it changes the probabilities without changing the ranking.
- **Reproducibility:** All seeds are fixed. The pipeline is deterministic end to end.

#### B.5 Evaluation results (50 held-out simulated students, 40,133 snapshots)

| Model | Accuracy | Precision | Recall | F1 | **PR-AUC** | ROC-AUC | Brier ↓ |
|---|---|---|---|---|---|---|---|
| Baseline `days_until_expiry <= 3` | 0.731 | 0.802 | 0.387 | 0.522 | 0.543 | 0.664 | 0.269 |
| Decision tree (depth 5) | 0.740 | 0.644 | 0.705 | 0.673 | 0.743 | 0.814 | 0.173 |
| **LR, calibrated (app)** @ 0.5 | 0.758 | 0.749 | 0.545 | 0.631 | **0.764** | **0.818** | **0.164** |
| **LR, calibrated (app)** @ 0.6 (badge) | 0.753 | 0.805 | 0.460 | 0.586 | 0.764 | 0.818 | 0.164 |

What the results show:

- **Both models beat the expiry-only rule.** PR-AUC rises from 0.54 to 0.76, and from 0.28 to 0.48 for items scored at the moment they are added.
- **The 0.6 badge threshold favours precision.** About 80% of badged items are in fact discarded, but the badge catches only about 46% of discards.
- **Expiry dominates, history adds signal.** `days_until_expiry` accounts for 87% of the tree's impurity importance. Personal waste history is the first split once expiry is more than 2 days away.

Full metrics are in [`ml/results/metrics.json`](ml/results/metrics.json). The training log is [`train_log.txt`](ml/results/train_log.txt) and the tree rules are in [`tree_rules.txt`](ml/results/tree_rules.txt).

| | |
|---|---|
| ![Precision–recall curves](ml/results/pr_curves.png) | ![Calibration curves](ml/results/calibration.png) |
| Precision–recall on held-out students | Calibration: the calibrated LR tracks the diagonal within about 0.07 |
| ![Feature importance and LR coefficients](ml/results/feature_importance.png) | ![Confusion matrices](ml/results/confusion_matrices.png) |
| Tree importance and LR coefficients | Confusion matrices at threshold 0.5 |

#### B.6 Deployment to Dart and app integration

| Step | Artifact |
|---|---|
| Export weights, scaler, Platt parameters, priors, and the tree | `ml/export_model.py` → [`ml/export/model.json`](ml/export/model.json) |
| Generate Dart source (do not edit by hand) | `ml/export_to_dart.py` → [`lib/ai/waste_risk_model.dart`](lib/ai/waste_risk_model.dart) (`predictWasteRisk`, `explainWasteRisk`) |
| Per-user history features | [`lib/ai/user_history.dart`](lib/ai/user_history.dart) |
| Human-readable reasons for Amigo | [`lib/ai/waste_risk_insights.dart`](lib/ai/waste_risk_insights.dart) |
| Event model, logging, scoring cache | [`lib/models/pantry_event.dart`](lib/models/pantry_event.dart), [`lib/providers/pantry_provider.dart`](lib/providers/pantry_provider.dart) (`wasteRiskFor`, `topWasteRisks`, `mostWastedCategories`) |
| Python ↔ Dart parity test | [`test/ai/waste_risk_model_test.dart`](test/ai/waste_risk_model_test.dart): 20 held-out cases from `parity_cases.json`, asserted to within 1e-6 |
| Integration tests | [`test/ai/waste_risk_integration_test.dart`](test/ai/waste_risk_integration_test.dart): event logging, badge ordering, waste card, Amigo reason text |

Risk scores are cached per item per day. The cache is cleared on any pantry change, on a new calendar day, or when the app resumes.

| Food Waste Monitor | Amigo |
|---|---|
| <img src="ml/results/app/food_waste_monitor.png" alt="Food Waste Monitor with most wasted categories card" width="280"> | <img src="ml/results/app/amigo.png" alt="Amigo answering which items to use first" width="280"> |

---

## Data Science Workflow and Architecture

```mermaid
flowchart LR
    subgraph DS["ds/  Offline Data Science pipeline"]
        R1["TheMealDB API"] --> F["fetch and clean scripts"]
        R2["USDA FoodKeeper JSON"] --> F
        F --> P["data/processed/*.csv"]
        P --> X["Crosswalk, equipment, storage and rescue analyses"]
        X --> AN["analysis/ CSV reports and charts"]
        P --> SD["data/seed/ CSV exports"]
    end

    subgraph ML["ml/  Waste Risk Predictor training"]
        G["generate_data.py (simulated events)"] --> T["features.py + train.py"]
        T --> EX["export_model.py: model.json"]
        EX --> DG["export_to_dart.py"]
    end

    subgraph APP["Flutter app  lib/"]
        ET["Expiry Tracker: used / discarded"] --> PP["PantryProvider"]
        PP --> UH["UserHistory"]
        UH --> WR["waste_risk_model.dart"]
        WR --> UI["Risk badge, Waste Monitor card, Amigo"]
    end

    DB[("Supabase: pantry_events")]

    DG --> WR
    PP <--> DB
    DB -. "future: export CSV and retrain" .-> T
    SD -. "future: import into Supabase" .-> DB
```

- **Solid arrows** show what runs today.
- **Dotted arrows** show designed but not yet executed steps:
  - Retraining on real `pantry_events`. Setting `WASTE_EVENTS_CSV` switches `train.py` to a real export.
  - Importing the DS seed tables into Supabase.

---

## Technology Stack

| Area | Technology | Role in this repository |
|---|---|---|
| **Mobile Development** | Dart (SDK ^3.14), Flutter | App UI and logic. On-device model inference in generated Dart. |
| | `provider`, `image_picker`, `intl`, `flutter_dotenv` | State management, photo capture, date formatting, `.env` loading |
| **Backend and Database** | Supabase (`supabase_flutter`), PostgreSQL | Auth, `pantry_items`, `user_profiles`, `pantry_events` (RLS), Storage buckets `avatars` and `pantry-images` |
| **Data Science and Analytics** | Python 3.12, pandas, matplotlib, requests | `ds/` acquisition, cleaning, analysis, charts (versions pinned in `ds/requirements.txt`) |
| **Machine Learning** | Python 3.10+, scikit-learn, NumPy, pandas, matplotlib | `ml/` simulation, feature engineering, training, calibration, evaluation |
| **Data Sources** | TheMealDB, USDA FSIS FoodKeeper | Recipe and food-storage datasets |
| **Testing** | `flutter_test` | Python ↔ Dart parity and integration tests (`test/ai/`) |
| **Development Tools** | VS Code, Android Studio, Figma, Git and GitHub | Editing, Android SDK and emulator, UI prototyping, version control |

---

## Repository Structure

```text
dormigo/
├── Dormigo.png                 # Project banner
├── lib/                        # Flutter application
│   ├── ai/                     # [fork] Waste Risk Predictor (generated model, user history, insights)
│   ├── database/               # Supabase data access (db_helper) and 30 demo recipes (seed_data)
│   ├── models/                 # PantryItem, Recipe, PantryEvent [fork]
│   ├── providers/              # Auth, pantry (+ risk scoring [fork]), recipes
│   ├── screens/                # Pantry, Expiry Tracker, Recipes, Cooking Guide, Waste Stats, Amigo, ...
│   ├── utils/  widgets/        # Theme, constants, shared UI components
│   └── main.dart               # Loads .env, initializes Supabase, starts the app
├── test/ai/                    # [fork] Dart model parity and integration tests
├── supabase/migrations/        # [fork] pantry_events table + RLS policies
├── ds/                         # [fork] Data Science pipeline (see ds/README.md)
│   ├── src/                    # Fetch, clean, inspect, analyze, chart scripts
│   ├── data/raw/               # Original TheMealDB and FoodKeeper downloads
│   ├── data/processed/         # Cleaned relational CSV tables
│   ├── data/seed/              # Database-ready exports + manifest
│   └── analysis/               # Crosswalks, reviews, summaries, PNG charts (archive/ = snapshots)
├── ml/                         # [fork] Waste Risk Predictor training (see ml/README.md)
│   ├── generate_data.py  features.py  train.py  export_model.py  export_to_dart.py
│   ├── data/                   # Simulated events (+ hidden user parameters, for documentation)
│   ├── export/                 # model.json, parity_cases.json
│   └── results/                # metrics.json, plots, tree rules, app screenshots
├── android/  web/  windows/    # Flutter platform runners
├── .env.example                # Supabase URL / key template
└── pubspec.yaml
```

`[fork]` marks content added after forking from the original repository.

---

## Installation and Setup

### 1. Mobile application

**Prerequisites:**

- Flutter SDK with Dart ≥ 3.14
- Android Studio (Android SDK and emulator) or a physical Android device
- Git
- A Supabase project

```bash
git clone https://github.com/LenardAndrei/dormigo.git
cd dormigo
flutter pub get
```

**Configure Supabase.** `pubspec.yaml` bundles `.env.local` as an asset, so create the file before building:

```bash
cp .env.example .env.local
```

```dotenv
SUPABASE_URL=https://<your-project>.supabase.co
SUPABASE_ANON_KEY=<your-anon-or-publishable-key>
```

`SUPABASE_PUBLISHABLE_KEY` is accepted as an alternative name. Values can also be passed with `--dart-define`. If no valid configuration is found, the app starts without Supabase.

**Database.**

- **Waste Risk Predictor table:** apply the fork's migration with `supabase db push`, or paste it into the Supabase SQL editor:
  `supabase/migrations/20261207000000_create_pantry_events.sql`
  Without it the app still works, but waste events are kept only in memory.
- **Original app objects:** the code also expects the `pantry_items` and `user_profiles` tables and the `avatars` and `pantry-images` Storage buckets. Their schema is **not included** in this repository and must be created to match `lib/database/db_helper.dart`.

**Run and build:**

```bash
flutter run                      # on a connected device or emulator
flutter build apk --release      # → build/app/outputs/flutter-apk/app-release.apk
```

### 2. Data Science pipeline (`ds/`)

Run all commands from the repository root. The pipeline was developed on Python 3.12.10.

```bash
python -m pip install -r ds/requirements.txt

# Acquisition and cleaning (raw files are already committed; refetching is optional)
python ds/src/fetch_themealdb.py
python ds/src/clean_themealdb.py
python ds/src/clean_foodkeeper.py

# Analyses and charts
python ds/src/calculate_crosswalk_coverage.py
python ds/src/generate_coverage_charts.py
python ds/src/analyze_spoilage.py
python ds/src/generate_spoilage_charts.py
python ds/src/analyze_rescue_recipes.py
python ds/src/generate_rescue_charts.py
```

> [!WARNING]
> Do not rerun `build_ingredient_food_crosswalk.py` or the equipment evidence builders over the committed files. They overwrite manually reviewed decisions. See [`ds/README.md`](ds/README.md#10-reproducibility-notes).

### 3. Waste Risk Predictor (`ml/`)

Requires Python 3.10 or later.

```bash
python3 -m venv ml/.venv
ml/.venv/bin/pip install -r ml/requirements.txt

ml/.venv/bin/python ml/generate_data.py     # → ml/data/synthetic_events.csv
(cd ml && .venv/bin/python train.py)        # → ml/results/*
ml/.venv/bin/python ml/export_model.py      # → ml/export/model.json, parity_cases.json
ml/.venv/bin/python ml/export_to_dart.py    # → lib/ai/waste_risk_model.dart

flutter test test/ai/                       # Dart/Python parity + integration tests
```

To retrain on real data, export `pantry_events` from Supabase as CSV and set `WASTE_EVENTS_CSV`. Timestamps are converted to `Asia/Manila`; override this with `WASTE_TZ`.

```bash
WASTE_EVENTS_CSV=path/to/pantry_events.csv (cd ml && .venv/bin/python train.py)
```

---

## Project Scope and Limitations

### Application (original scope)

- **Platform:** Designed primarily for Android. Behaviour may vary with device and OS version.
- **Internet dependency:** Supabase sync, authentication, and photo upload need a connection.
- **Recipe collection:** The app uses 30 built-in demo recipes. The 790 cleaned TheMealDB recipes in `ds/` are not yet connected.
- **Rule-based "AI":** Food photos are stored, not recognized. Categories, recipe matching, and Amigo replies use deterministic rules.
- **Manual data entry:** Users are responsible for accurate quantities and expiry dates.
- **Equipment:** Recipe filtering is limited to the six supported appliances.
- **Food safety:** DORMIGO does not determine whether food is safe to eat. Users must follow proper food handling and storage practices.

### Data Science pipeline

- **Not integrated:** The outputs are offline CSVs. They have not been imported into Supabase.
- **Conservative coverage:** Ingredient matching covers 11.31% of unique ingredients (36.57% usage-weighted). Ambiguous matches are excluded.
- **Equipment feasibility:** Feasibility is inferred from free-text instructions plus manual review. 7 recipes remain unresolved.
- **Storage data:** FoodKeeper durations are published guidance, not observed spoilage. The urgency bands are the project's own grouping.

### Waste Risk Predictor

- **Simulated training data:** The model learns patterns written into the simulator, so its reported metrics are optimistic and do not describe real students.
- **Snapshot weighting:** Wasted items sit longer and produce more snapshots. As a result, the snapshot discard rate (35–38%) exceeds the item rate (23%).
- **Approximate calibration:** Platt scaling still deviates from the diagonal by up to about 0.07 in some ranges.
- **Badge recall:** At the 0.6 threshold the badge misses about half of discards (recall 0.46).
- **Item matching:** Per-item history matches on the exact normalized name ("Egg" ≠ "Eggs").
- **Binary outcomes:** Partial use is not modelled.
- **Unlogged events:** Pantry-screen deletes are not logged, and guest events are lost on restart.
- **UI coverage:** `explainWasteRisk()` (the tree path) is exported and tested but not shown in the UI.
- **Mock statistics:** The Food Waste Monitor's ring, monthly counts, and weekly bars still use the original hard-coded values. Only the *Most wasted categories* card uses real data.

---

## Future Enhancements

These items are **planned, not implemented.**

**From the original roadmap:**

- Advanced AI food identification
- Personalized recipe recommendations
- Smart expiration notifications
- Nutritional information
- Budget and grocery tracking
- Offline access
- Richer food waste analytics

**Data Science and ML follow-ups:**

- Retrain the Waste Risk Predictor on real `pantry_events`, and evaluate it with a time-based split.
- Re-check calibration per category; consider isotonic calibration once data volume allows.
- A/B-test whether the *Likely to be wasted* badge actually reduces discards.
- Import the `ds/data/seed/` tables into Supabase, and surface rescue-recipe candidates for at-risk pantry items.
- Connect the remaining Food Waste Monitor statistics to `pantry_events`.

---

## Developers and Acknowledgements

### Original DORMIGO team

DORMIGO was developed by a team of students as part of an academic software development project.

| Name | GitHub |
|------|--------|
| Nikki C. Limboc | [@nikkibuttowsk](https://github.com/nikkibuttowsk) |
| Chloe Yzabelle M. Gonzaga | [@chlyzbll](https://github.com/chlyzbll) |
| Jisselle Mae M. Silla | [@ellemrsgn27](https://github.com/ellemrsgn27) |
| Lance T. Buenviaje | [@LncBnvj](https://github.com/LncBnvj) |

### Fork contributions (Data Science extension)

| Contributor | GitHub | Contribution |
|---|---|---|
| Aila Roshiele Donayre | [@ailaroshiele](https://github.com/ailaroshiele) | README documentation |
| Gil Bryan Guillermo | [@gritzoogil](https://github.com/gritzoogil) | Data Science application documentation |
| Lenard Panganiban | [@LenardAndrei](https://github.com/LenardAndrei) | Data Science pipeline, analyses, and seed datasets (`ds/`) |
| Vince Anjo Villar | [@FerosC101](https://github.com/FerosC101) | Waste Risk Predictor and app integration (`ml/`, `lib/ai/`, `pantry_events`) |

### Acknowledgements

We would like to express our sincere gratitude to our project adviser for the continuous guidance, valuable insights, encouragement, and support throughout the development of DORMIGO.

We also extend our appreciation to our instructors, classmates, and everyone who shared their knowledge and provided assistance during the planning, development, and improvement of the application.

This project would not have been possible without the collaboration, dedication, and shared efforts of every member of the development team.

---

## License

```text
MIT License
Copyright (c) 2026 FundForest Development Team

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## References

**Data sources**

- TheMealDB API: <https://www.themealdb.com/api.php>
- USDA FSIS FoodKeeper data: <https://catalog.data.gov/dataset/fsis-foodkeeper-data>

**Methods** (the full reference list is in [`ml/README.md`](ml/README.md#12-references))

- Platt, J. (1999). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. *Advances in Large Margin Classifiers*, 61–74.
- Saito, T., & Rehmsmeier, M. (2015). The precision-recall plot is more informative than the ROC plot when evaluating binary classifiers on imbalanced datasets. *PLOS ONE, 10*(3).
- Kaufman, S., Rosset, S., Perlich, C., & Stitelman, O. (2012). Leakage in data mining. *ACM TKDD, 6*(4).
- Micci-Barreca, D. (2001). A preprocessing scheme for high-cardinality categorical attributes. *ACM SIGKDD Explorations, 3*(1).
- Pedregosa, F., et al. (2011). Scikit-learn: Machine learning in Python. *JMLR, 12*, 2825–2830.
- United Nations Environment Programme (2024). *Food Waste Index Report 2024*.

**Flutter resources**

- [Learn Flutter](https://docs.flutter.dev/get-started/learn-flutter)
- [Write your first Flutter app](https://docs.flutter.dev/get-started/codelab)
- [Flutter documentation](https://docs.flutter.dev/)

<br>

<div align="center">

<i>DORMIGO: Making every ingredient count, one meal at a time.</i>

</div>
