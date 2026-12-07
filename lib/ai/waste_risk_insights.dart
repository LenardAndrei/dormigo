import '../models/pantry_item.dart';
import 'user_history.dart';
import 'waste_risk_model.dart';

/// One pantry item with its predicted waste risk and a plain-language reason,
/// used by the Expiry Tracker and by Amigo.
class WasteRiskInsight {
  final PantryItem item;
  final double risk;
  final String reason;

  /// False while the student has too little history (cold start), in which
  /// case the score comes from everyone's category waste rates.
  final bool personalized;

  const WasteRiskInsight({
    required this.item,
    required this.risk,
    required this.reason,
    this.personalized = true,
  });

  bool get isLikelyWasted => risk >= wasteRiskBadgeThreshold;
  int get percent => (risk * 100).round();
}

/// A short, friendly explanation of why [item] is at risk, built from the
/// student's own history first (the personal signal), then expiry and age.
/// Reasons other than the personal one do not start with the item name, so
/// they read well after "• Carrots (51%): " and with plural names.
String wasteRiskReason(
  PantryItem item,
  UserHistory history,
  WasteRiskFeatures f,
) {
  final name = item.name.trim().toLowerCase();
  final key = normalizeItemName(item.name);
  final nItem = history.itemCount[key] ?? 0;
  final dItem = history.itemDiscards[key] ?? 0;
  final nCat = history.categoryCount[item.category.name] ?? 0;
  final dCat = history.categoryDiscards[item.category.name] ?? 0;
  final days = item.daysUntilExpiry;

  if (nItem >= 2 && dItem / nItem >= 0.5) {
    return "You usually don't finish $name — try using it today.";
  }
  if (days != null && days < 0) {
    final ago = -days;
    return 'Expired $ago day${ago == 1 ? '' : 's'} ago — check it before it goes in the bin.';
  }
  if (days != null && days <= 1) {
    return 'Expires ${days == 0 ? 'today' : 'tomorrow'} — cook it tonight.';
  }
  if (nCat >= 3 && dCat / nCat >= 0.4) {
    final cat = item.categoryLabel.toLowerCase();
    return 'You often end up tossing $cat — try to use this within ${days ?? 'a few'} days.';
  }
  if (f.daysSinceAdded >= 7) {
    return 'In your pantry for ${f.daysSinceAdded.toInt()} days — plan a meal around it.';
  }
  if (days != null) {
    return 'Expires in $days days — use it soon.';
  }
  return 'Keep an eye on this one.';
}
