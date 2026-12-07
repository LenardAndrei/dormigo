-- =============================================================================
-- pantry_events: append-only log of what happened to each pantry item.
--
-- One row is written every time a student resolves an item from the Expiry
-- Tracker ("Mark as used" -> 'used', "Discard" -> 'discarded'). These rows are
-- the training labels for the Waste Risk Predictor (see ml/README.md) and the
-- source for the "most wasted categories" card on the Food Waste Monitor.
--
-- Design notes
--   * item_id is TEXT with no foreign key on purpose: the event must survive
--     the pantry row being edited or hard-deleted, and it works whatever the
--     id type of pantry_items is.
--   * category / storage / quantity / unit / added_at / expiry_date are copied
--     from the item at the moment it was resolved (a snapshot), so the event is
--     self-contained for ML even if the pantry row changes later.
--   * Pantry-screen hard deletes are NOT logged (they are usually corrections).
--   * Does not alter any existing table.
-- =============================================================================

create table if not exists public.pantry_events (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null default auth.uid()
                 references auth.users (id) on delete cascade,
  item_id      text not null,
  item_name    text,                               -- for "you usually don't finish spinach"
  category     text not null
                 check (category in ('vegetables', 'protein', 'grains', 'dairy', 'other')),
  storage      text not null
                 check (storage in ('shelf', 'fridge', 'freezer')),
  quantity     numeric not null check (quantity >= 0),
  unit         text not null,
  added_at     timestamptz not null,
  expiry_date  date,                               -- nullable: some items have no expiry
  action       text not null check (action in ('used', 'discarded')),
  action_at    timestamptz not null default now()
);

comment on table public.pantry_events is
  'Append-only log of pantry item outcomes (used / discarded). Training data for the Waste Risk Predictor.';

-- Typical queries: "this user's events ordered by time" and per-category stats.
create index if not exists pantry_events_user_time_idx
  on public.pantry_events (user_id, action_at desc);
create index if not exists pantry_events_user_category_idx
  on public.pantry_events (user_id, category);

-- -----------------------------------------------------------------------------
-- Row Level Security: a user can only see and write their own events.
-- No UPDATE policy: events are an immutable history.
-- -----------------------------------------------------------------------------
alter table public.pantry_events enable row level security;

drop policy if exists "pantry_events_select_own" on public.pantry_events;
create policy "pantry_events_select_own"
  on public.pantry_events for select
  to authenticated
  using (user_id = auth.uid());

drop policy if exists "pantry_events_insert_own" on public.pantry_events;
create policy "pantry_events_insert_own"
  on public.pantry_events for insert
  to authenticated
  with check (user_id = auth.uid());

drop policy if exists "pantry_events_delete_own" on public.pantry_events;
create policy "pantry_events_delete_own"
  on public.pantry_events for delete
  to authenticated
  using (user_id = auth.uid());
