import '../models/pantry_event.dart';

/// Normalised food-name key used for the per-item waste rate.
/// Must match `normalize_name` in ml/features.py.
String normalizeItemName(String name) =>
    name.trim().toLowerCase().split(RegExp(r'\s+')).join(' ');

/// A student's past used/discarded counts, the "history" input of the Waste
/// Risk Predictor. Only events strictly before the prediction moment count
/// (same leakage rule as training, see ml/features.py).
class UserHistory {
  /// Number of resolved items so far.
  final int totalCount;

  /// Resolved / discarded counts per category (`FoodCategory.name`).
  final Map<String, int> categoryCount;
  final Map<String, int> categoryDiscards;

  /// Resolved / discarded counts per normalised item name.
  final Map<String, int> itemCount;
  final Map<String, int> itemDiscards;

  const UserHistory({
    required this.totalCount,
    this.categoryCount = const {},
    this.categoryDiscards = const {},
    this.itemCount = const {},
    this.itemDiscards = const {},
  });

  /// No history at all: the model falls back to global category rates.
  static const UserHistory empty = UserHistory(totalCount: 0);

  /// Builds the history from logged events, counting only those with
  /// `actionAt` strictly before [before] (defaults to now).
  factory UserHistory.fromEvents(
    Iterable<PantryEvent> events, {
    DateTime? before,
  }) {
    final cutoff = before ?? DateTime.now();
    var total = 0;
    final catN = <String, int>{};
    final catD = <String, int>{};
    final itemN = <String, int>{};
    final itemD = <String, int>{};

    for (final e in events) {
      if (!e.actionAt.isBefore(cutoff)) continue;
      total++;
      final cat = e.category.name;
      final key = normalizeItemName(e.itemName);
      catN[cat] = (catN[cat] ?? 0) + 1;
      itemN[key] = (itemN[key] ?? 0) + 1;
      if (e.isDiscarded) {
        catD[cat] = (catD[cat] ?? 0) + 1;
        itemD[key] = (itemD[key] ?? 0) + 1;
      }
    }

    return UserHistory(
      totalCount: total,
      categoryCount: catN,
      categoryDiscards: catD,
      itemCount: itemN,
      itemDiscards: itemD,
    );
  }
}
