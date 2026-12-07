// Parity test: the generated Dart Waste Risk Predictor must reproduce the
// Python model's outputs on 20 held-out rows (ml/export/parity_cases.json,
// written by ml/export_model.py) to within 1e-6.
//
// Each case is rebuilt as a real PantryItem + UserHistory, so this also checks
// the Dart feature code (calendar days, clipping, cold start, shrinkage), not
// just the weights.

import 'dart:convert';
import 'dart:io';

import 'package:dormigo/ai/user_history.dart';
import 'package:dormigo/ai/waste_risk_model.dart';
import 'package:dormigo/models/pantry_event.dart';
import 'package:dormigo/models/pantry_item.dart';
import 'package:flutter_test/flutter_test.dart';

const double tolerance = 1e-6;

void main() {
  final cases =
      (jsonDecode(
                File('ml/export/parity_cases.json').readAsStringSync(),
              )['cases']
              as List)
          .cast<Map<String, dynamic>>();

  // Fixed "now" so the test does not depend on the day it runs.
  final now = DateTime(2026, 3, 15, 12, 30);
  final today = DateTime(now.year, now.month, now.day);

  test('there are 20 parity cases', () => expect(cases, hasLength(20)));

  for (var i = 0; i < cases.length; i++) {
    final c = cases[i];
    test('case $i: ${c['item_name']} (${c['category']}/${c['storage']})', () {
      final due = c['days_until_expiry'] as int?;
      final age = c['days_since_added'] as int;
      final item = PantryItem(
        id: 'parity-$i',
        name: c['item_name'] as String,
        category: FoodCategory.values.byName(c['category'] as String),
        storageLocation: StorageLocation.values.byName(c['storage'] as String),
        quantity: (c['quantity'] as num).toDouble(),
        unit: c['unit'] as String,
        expiryDate: due == null
            ? null
            : DateTime(today.year, today.month, today.day + due),
        addedAt: DateTime(today.year, today.month, today.day - age, 9),
      );

      final h = c['history'] as Map<String, dynamic>;
      final cat = item.category.name;
      final key = normalizeItemName(item.name);
      final history = UserHistory(
        totalCount: h['n_total'] as int,
        categoryCount: {cat: h['n_cat'] as int},
        categoryDiscards: {cat: h['d_cat'] as int},
        itemCount: {key: h['n_item'] as int},
        itemDiscards: {key: h['d_item'] as int},
      );

      // Features match Python.
      final f = computeWasteRiskFeatures(item, history, now: now);
      final pf = c['features'] as Map<String, dynamic>;
      expect(
        f.daysUntilExpiry,
        closeTo((pf['days_until_expiry'] as num).toDouble(), tolerance),
      );
      expect(
        f.daysSinceAdded,
        closeTo((pf['days_since_added'] as num).toDouble(), tolerance),
      );
      expect(
        f.quantityNorm,
        closeTo((pf['quantity_norm'] as num).toDouble(), tolerance),
      );
      expect(
        f.userPastWasteRateItem,
        closeTo((pf['user_past_waste_rate_item'] as num).toDouble(), tolerance),
      );
      expect(
        f.userPastWasteRateCategory,
        closeTo(
          (pf['user_past_waste_rate_category'] as num).toDouble(),
          tolerance,
        ),
      );
      expect(
        f.userHistoryCount,
        closeTo((pf['user_history_count'] as num).toDouble(), tolerance),
      );

      // Logistic regression (the app's score) matches Python.
      expect(
        predictWasteRisk(item, history, now: now),
        closeTo((c['p_lr'] as num).toDouble(), tolerance),
      );

      // Decision tree (explanations) matches Python too.
      final explained = explainWasteRisk(f);
      expect(
        explained.risk,
        closeTo((c['p_tree'] as num).toDouble(), tolerance),
      );
      expect(explained.path, isNotEmpty);
    });
  }

  group('UserHistory.fromEvents', () {
    PantryEvent ev(
      String name,
      FoodCategory cat,
      PantryAction a,
      DateTime at,
    ) => PantryEvent(
      itemId: name,
      itemName: name,
      category: cat,
      storage: StorageLocation.fridge,
      quantity: 1,
      unit: 'pcs',
      addedAt: at.subtract(const Duration(days: 3)),
      action: a,
      actionAt: at,
    );

    test('counts only events strictly before the cutoff (no leakage)', () {
      final cutoff = DateTime(2026, 3, 10);
      final h = UserHistory.fromEvents([
        ev(
          'Spinach',
          FoodCategory.vegetables,
          PantryAction.discarded,
          DateTime(2026, 3, 1),
        ),
        ev(
          ' spinach ',
          FoodCategory.vegetables,
          PantryAction.used,
          DateTime(2026, 3, 5),
        ),
        ev(
          'Milk',
          FoodCategory.dairy,
          PantryAction.discarded,
          DateTime(2026, 3, 9),
        ),
        ev(
          'Spinach',
          FoodCategory.vegetables,
          PantryAction.discarded,
          cutoff,
        ), // not before
        ev(
          'Spinach',
          FoodCategory.vegetables,
          PantryAction.discarded,
          DateTime(2026, 3, 12),
        ),
      ], before: cutoff);

      expect(h.totalCount, 3);
      expect(h.categoryCount['vegetables'], 2);
      expect(h.categoryDiscards['vegetables'], 1);
      expect(h.itemCount['spinach'], 2);
      expect(h.itemDiscards['spinach'], 1);
      expect(h.categoryDiscards['dairy'], 1);
    });

    test('cold start uses the global category rate', () {
      final item = PantryItem(
        id: 'x',
        name: 'Spinach',
        category: FoodCategory.vegetables,
        quantity: 250,
        unit: 'g',
        storageLocation: StorageLocation.fridge,
        expiryDate: DateTime(2026, 3, 20),
        addedAt: DateTime(2026, 3, 14),
      );
      final f = computeWasteRiskFeatures(
        item,
        UserHistory.empty,
        now: DateTime(2026, 3, 15),
      );
      expect(
        f.userPastWasteRateCategory,
        globalCategoryWasteRate['vegetables'],
      );
      expect(f.userPastWasteRateItem, globalCategoryWasteRate['vegetables']);
    });
  });
}
