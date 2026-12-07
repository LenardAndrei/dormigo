// Integration checks for Step 6: the Waste Risk Predictor inside the app.
// Runs in guest mode (no Supabase), where events are kept in memory.

import 'package:dormigo/ai/user_history.dart';
import 'package:dormigo/ai/waste_risk_insights.dart';
import 'package:dormigo/ai/waste_risk_model.dart';
import 'package:dormigo/models/pantry_event.dart';
import 'package:dormigo/models/pantry_item.dart';
import 'package:dormigo/providers/pantry_provider.dart';
import 'package:dormigo/screens/expiry_tracker_screen.dart';
import 'package:dormigo/screens/waste_stats_screen.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:provider/provider.dart';

Future<PantryProvider> _guestProvider() async {
  final p = PantryProvider();
  await p.loadFromSupabase(); // no Supabase -> starter pantry, guest mode
  return p;
}

Widget _host(PantryProvider p, Widget child) => ChangeNotifierProvider.value(
      value: p,
      child: MaterialApp(home: child),
    );

/// Tall phone-width viewport so every ListView row is built.
/// (The test font draws every glyph as a wide square, so the Food Waste
/// Monitor's existing 26px title needs more than phone width here.)
void _tallScreen(WidgetTester tester, {double width = 430}) {
  tester.view.physicalSize = Size(width, 3000);
  tester.view.devicePixelRatio = 1.0;
  addTearDown(tester.view.reset);
}

void main() {
  test('marking items used/discarded logs events and changes risk', () async {
    final p = await _guestProvider();
    expect(p.events, isEmpty);

    final tomato = p.items.firstWhere((i) => i.name == 'Tomato');
    final before = p.wasteRiskFor(tomato).risk;

    // Discard every other vegetable the student has, a few times over.
    for (var i = 0; i < 4; i++) {
      await p.addNewItem(
        name: 'Cabbage $i',
        category: FoodCategory.vegetables,
        quantity: 1,
        unit: 'pcs',
        expiryDate: DateTime.now().add(const Duration(days: 5)),
        storageLocation: StorageLocation.fridge,
      );
    }
    for (final item in p.items.where((i) => i.name.startsWith('Cabbage')).toList()) {
      await p.resolveItemStatus(item.id, 'discarded');
    }
    final eggs = p.items.firstWhere((i) => i.name == 'Eggs');
    await p.resolveItemStatus(eggs.id, 'consumed');

    expect(p.events, hasLength(5));
    expect(p.events.last.action, PantryAction.used);
    expect(p.userHistory.categoryDiscards['vegetables'], 4);

    final after = p.wasteRiskFor(tomato).risk;
    expect(after, greaterThan(before),
        reason: 'a student who tosses vegetables should get a higher tomato risk');

    final top = p.mostWastedCategories;
    expect(top.first.category, FoodCategory.vegetables);
    expect(top.first.discarded, 4);
    expect(top.first.total, 4);
  });

  testWidgets('Expiry Tracker: badge on high-risk items, high-risk first', (tester) async {
    _tallScreen(tester);
    final p = await _guestProvider();
    await tester.pumpWidget(_host(p, const ExpiryTrackerScreen()));
    await tester.pump();

    final thisWeek = p.expiringThisWeek;
    final high = thisWeek.where((i) => p.wasteRiskFor(i).isLikelyWasted).toList();
    expect(high, isNotEmpty, reason: 'starter pantry has items expiring in 2-3 days');
    expect(find.textContaining('Likely to be wasted'), findsNWidgets(high.length));

    // Every high-risk row is drawn above every other row in the list.
    double rowY(PantryItem i) => tester.getTopLeft(find.text(i.name).last).dy;
    final low = thisWeek.where((i) => !p.wasteRiskFor(i).isLikelyWasted);
    for (final h in high) {
      for (final l in low) {
        expect(rowY(h), lessThan(rowY(l)), reason: '${h.name} should be above ${l.name}');
      }
    }
  });

  testWidgets('Food Waste Monitor: most wasted categories from events', (tester) async {
    _tallScreen(tester, width: 700);
    final p = await _guestProvider();
    await tester.pumpWidget(_host(p, const WasteStatsScreen()));
    expect(find.text('Most wasted categories'), findsOneWidget);
    expect(find.textContaining('Nothing discarded yet'), findsOneWidget);

    final milk = p.items.firstWhere((i) => i.name == 'Milk');
    await p.resolveItemStatus(milk.id, 'discarded');
    await tester.pump();

    expect(find.text('Dairy'), findsOneWidget);
    expect(find.text('1 of 1 tossed'), findsOneWidget);
  });

  test("Amigo reason: 'You usually don't finish spinach'", () {
    final now = DateTime(2026, 3, 15, 12);
    PantryEvent ev(PantryAction a, int day) => PantryEvent(
          itemId: 's$day',
          itemName: 'Spinach',
          category: FoodCategory.vegetables,
          storage: StorageLocation.fridge,
          quantity: 250,
          unit: 'g',
          addedAt: DateTime(2026, 3, day - 3),
          action: a,
          actionAt: DateTime(2026, 3, day),
        );
    final history = UserHistory.fromEvents([
      ev(PantryAction.discarded, 4),
      ev(PantryAction.discarded, 8),
      ev(PantryAction.used, 11),
    ], before: now);
    final spinach = PantryItem(
      id: 'sp',
      name: 'Spinach',
      category: FoodCategory.vegetables,
      quantity: 250,
      unit: 'g',
      storageLocation: StorageLocation.fridge,
      expiryDate: DateTime(2026, 3, 18),
      addedAt: DateTime(2026, 3, 14),
    );
    final f = computeWasteRiskFeatures(spinach, history, now: now);
    expect(wasteRiskReason(spinach, history, f),
        "You usually don't finish spinach — try using it today.");
  });
}
