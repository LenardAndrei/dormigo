import 'pantry_item.dart';

/// What finally happened to a pantry item.
enum PantryAction { used, discarded }

/// One row of `pantry_events`: a snapshot of an item at the moment it was
/// resolved, plus the outcome. This is the label source for the Waste Risk
/// Predictor (see ml/README.md).
class PantryEvent {
  final String? id;
  final String itemId;
  final String itemName;
  final FoodCategory category;
  final StorageLocation storage;
  final double quantity;
  final String unit;
  final DateTime addedAt;
  final DateTime? expiryDate;
  final PantryAction action;
  final DateTime actionAt;

  const PantryEvent({
    this.id,
    required this.itemId,
    required this.itemName,
    required this.category,
    required this.storage,
    required this.quantity,
    required this.unit,
    required this.addedAt,
    this.expiryDate,
    required this.action,
    required this.actionAt,
  });

  bool get isDiscarded => action == PantryAction.discarded;

  /// Builds the event for [item] being resolved with [action] right now.
  factory PantryEvent.fromItem(
    PantryItem item,
    PantryAction action, {
    DateTime? at,
  }) {
    return PantryEvent(
      itemId: item.id,
      itemName: item.name,
      category: item.category,
      storage: item.storageLocation,
      quantity: item.quantity,
      unit: item.unit,
      addedAt: item.addedAt,
      expiryDate: item.expiryDate,
      action: action,
      actionAt: at ?? DateTime.now(),
    );
  }

  /// Maps the app's existing pantry_items.status values to an action.
  /// The app uses 'consumed' for "used"; anything unknown returns null.
  static PantryAction? actionForStatus(String status) {
    switch (status) {
      case 'consumed':
      case 'used':
        return PantryAction.used;
      case 'discarded':
        return PantryAction.discarded;
    }
    return null;
  }

  /// Payload for inserting into Supabase. user_id is filled by the column
  /// default (auth.uid()) and enforced by RLS.
  Map<String, dynamic> toInsertMap() => {
        'item_id': itemId,
        'item_name': itemName,
        'category': category.name,
        'storage': storage.name,
        'quantity': quantity,
        'unit': unit,
        'added_at': addedAt.toUtc().toIso8601String(),
        'expiry_date': expiryDate?.toIso8601String().split('T').first,
        'action': action.name,
        'action_at': actionAt.toUtc().toIso8601String(),
      };

  factory PantryEvent.fromMap(Map<String, dynamic> map) {
    return PantryEvent(
      id: map['id']?.toString(),
      itemId: map['item_id'].toString(),
      itemName: (map['item_name'] as String?) ?? '',
      category: FoodCategory.values.firstWhere(
        (e) => e.name == map['category'],
        orElse: () => FoodCategory.other,
      ),
      storage: StorageLocation.values.firstWhere(
        (e) => e.name == map['storage'],
        orElse: () => StorageLocation.shelf,
      ),
      quantity: (map['quantity'] as num).toDouble(),
      unit: (map['unit'] as String?) ?? 'pcs',
      addedAt: DateTime.parse(map['added_at']).toLocal(),
      expiryDate: map['expiry_date'] != null
          ? DateTime.parse(map['expiry_date'])
          : null,
      action: map['action'] == 'discarded'
          ? PantryAction.discarded
          : PantryAction.used,
      actionAt: DateTime.parse(map['action_at']).toLocal(),
    );
  }
}
