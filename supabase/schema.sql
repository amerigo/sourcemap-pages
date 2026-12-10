-- Accounts for the ESG score page (site/esg-scores/).
-- Run once in the Supabase SQL editor of the project whose URL and anon key go in CONFIG
-- (SUPABASE_URL, SUPABASE_KEY) at the top of the page script.
--
-- In Supabase, under Authentication:
--   1. Keep the Email provider on. Sign-in is by email link, with no password.
--   2. Add the page address to the redirect URLs, for example
--      https://amerigo.github.io/sourcemap-pages/esg-scores/
--
-- One row per person: the tracked companies (10 at most) and the choice to receive update emails.

create table if not exists public.watchlists (
  user_id    uuid primary key references auth.users (id) on delete cascade,
  companies  text[] not null default '{}',
  subscribed boolean not null default false,
  updated_at timestamptz not null default now(),
  constraint watchlists_max_10 check (coalesce(array_length(companies, 1), 0) <= 10)
);

alter table public.watchlists enable row level security;

-- Each person reads and writes only their own row.
create policy "own row: read"   on public.watchlists for select using (auth.uid() = user_id);
create policy "own row: insert" on public.watchlists for insert with check (auth.uid() = user_id);
create policy "own row: update" on public.watchlists for update using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "own row: delete" on public.watchlists for delete using (auth.uid() = user_id);

create or replace function public.touch_watchlist() returns trigger language plpgsql as $$
begin
  new.updated_at := now();
  return new;
end $$;

drop trigger if exists watchlists_touch on public.watchlists;
create trigger watchlists_touch before update on public.watchlists
  for each row execute function public.touch_watchlist();
