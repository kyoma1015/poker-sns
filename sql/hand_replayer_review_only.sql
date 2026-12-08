-- REVIEW ONLY. Do not apply to production.
begin;
create table public.hand_replayer_drafts (
 id uuid primary key default gen_random_uuid(),
 owner_id uuid not null default auth.uid() references auth.users(id) on delete cascade,
 title text not null check (char_length(title) between 1 and 120),
 payload jsonb not null check (jsonb_typeof(payload)='object' and octet_length(payload::text)<=524288),
 published boolean not null default false,
 updated_at timestamptz not null default now()
);
alter table public.hand_replayer_drafts enable row level security;
revoke all on public.hand_replayer_drafts from public, anon, authenticated;
grant select,insert,update,delete on public.hand_replayer_drafts to authenticated;
create policy hand_owner on public.hand_replayer_drafts for all to authenticated
 using (owner_id=(select auth.uid())) with check (owner_id=(select auth.uid()));
create index hand_replayer_owner_idx on public.hand_replayer_drafts(owner_id);
-- Public sharing intentionally remains disabled until a validated server projection
-- and post visibility integration are implemented and tested. Never grant public
-- SELECT on drafts or expose their JSON through a view.
commit;
