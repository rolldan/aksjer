-- ============================================================================
-- Supabase Schema for Porteføljesynk & «Følg med på» / «Bevakningslista»
-- Prosjekt: https://ehzxjqtxaiaiofrqnasq.supabase.co
-- Støtter både:
--   - Norsk side:  https://rolldan.github.io/aksjer/  (site = 'aksjer')
--   - Svensk side: https://rolldan.github.io/aktier/  (site = 'aktier')
-- Kjør hele dette skriptet i Supabase Dashboard -> SQL Editor -> New query
-- ============================================================================

-- 1. Hovedtabell per bruker og side ('aksjer' | 'aktier')
create table if not exists public.user_portfolios (
  user_id uuid not null references auth.users(id) on delete cascade default auth.uid(),
  site text not null default 'aksjer' check (site in ('aksjer', 'aktier')),
  cash numeric not null default 0,
  watchlist jsonb not null default '[]'::jsonb,
  positions jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, site)
);

-- 2. Detaljtabell per aksje/ticker (oppdateres automatisk via trigger fra user_portfolios)
create table if not exists public.user_positions (
  user_id uuid not null references auth.users(id) on delete cascade default auth.uid(),
  site text not null default 'aksjer' check (site in ('aksjer', 'aktier')),
  ticker text not null,
  name text not null default '',
  sector text not null default '',
  currency text not null default 'NOK',
  shares numeric not null default 0,
  gav numeric not null default 0,
  in_portfolio boolean not null default false,
  watched boolean not null default false,
  cash numeric not null default 0,
  watchlist jsonb not null default '[]'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, site, ticker)
);

-- 3. Row Level Security (RLS): kun innlogget bruker ser og endrer egne data
alter table public.user_portfolios enable row level security;
alter table public.user_positions enable row level security;

drop policy if exists "Users can view own portfolios" on public.user_portfolios;
create policy "Users can view own portfolios"
  on public.user_portfolios for select
  to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Users can insert own portfolios" on public.user_portfolios;
create policy "Users can insert own portfolios"
  on public.user_portfolios for insert
  to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "Users can update own portfolios" on public.user_portfolios;
create policy "Users can update own portfolios"
  on public.user_portfolios for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "Users can delete own portfolios" on public.user_portfolios;
create policy "Users can delete own portfolios"
  on public.user_portfolios for delete
  to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Users can view own positions" on public.user_positions;
create policy "Users can view own positions"
  on public.user_positions for select
  to authenticated
  using (auth.uid() = user_id);

drop policy if exists "Users can insert own positions" on public.user_positions;
create policy "Users can insert own positions"
  on public.user_positions for insert
  to authenticated
  with check (auth.uid() = user_id);

drop policy if exists "Users can update own positions" on public.user_positions;
create policy "Users can update own positions"
  on public.user_positions for update
  to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

drop policy if exists "Users can delete own positions" on public.user_positions;
create policy "Users can delete own positions"
  on public.user_positions for delete
  to authenticated
  using (auth.uid() = user_id);

-- 4. Automatisk synk fra user_portfolios -> user_positions (slik at hver ticker også ligger som egen rad)
create or replace function public.sync_user_positions_from_portfolio()
returns trigger
language plpgsql
security definer
set search_path = public
as $$
declare
  pos jsonb;
  wt text;
  watched_set text[];
begin
  select coalesce(array_agg(upper(val)), array[]::text[])
    into watched_set
    from jsonb_array_elements_text(coalesce(new.watchlist, '[]'::jsonb)) as t(val);

  delete from public.user_positions
   where user_id = new.user_id
     and site = new.site;

  for pos in
    select value from jsonb_array_elements(coalesce(new.positions, '[]'::jsonb))
  loop
    if coalesce(pos->>'ticker', '') <> '' and (
      coalesce((pos->>'in_portfolio')::boolean, false) = true
      or coalesce((pos->>'shares')::numeric, 0) > 0
      or upper(pos->>'ticker') = any(watched_set)
    ) then
      insert into public.user_positions (
        user_id, site, ticker, name, sector, currency,
        shares, gav, in_portfolio, watched, cash, watchlist, updated_at
      ) values (
        new.user_id,
        new.site,
        upper(pos->>'ticker'),
        coalesce(pos->>'name', upper(pos->>'ticker')),
        coalesce(pos->>'sector', ''),
        coalesce(pos->>'currency', case when new.site = 'aktier' then 'SEK' else 'NOK' end),
        coalesce((pos->>'shares')::numeric, 0),
        coalesce((pos->>'gav')::numeric, 0),
        coalesce((pos->>'in_portfolio')::boolean, false),
        upper(pos->>'ticker') = any(watched_set),
        coalesce(new.cash, 0),
        coalesce(new.watchlist, '[]'::jsonb),
        coalesce(new.updated_at, now())
      )
      on conflict (user_id, site, ticker) do update set
        name = excluded.name,
        sector = excluded.sector,
        currency = excluded.currency,
        shares = excluded.shares,
        gav = excluded.gav,
        in_portfolio = excluded.in_portfolio,
        watched = excluded.watched,
        cash = excluded.cash,
        watchlist = excluded.watchlist,
        updated_at = excluded.updated_at;
    end if;
  end loop;

  foreach wt in array watched_set
  loop
    insert into public.user_positions (
      user_id, site, ticker, name, currency, shares, gav, in_portfolio, watched, cash, watchlist, updated_at
    ) values (
      new.user_id,
      new.site,
      wt,
      wt,
      case when new.site = 'aktier' then 'SEK' else 'NOK' end,
      0,
      0,
      false,
      true,
      coalesce(new.cash, 0),
      coalesce(new.watchlist, '[]'::jsonb),
      coalesce(new.updated_at, now())
    )
    on conflict (user_id, site, ticker) do nothing;
  end loop;

  return new;
end;
$$;

drop trigger if exists trg_sync_user_positions on public.user_portfolios;
create trigger trg_sync_user_positions
  after insert or update on public.user_portfolios
  for each row execute function public.sync_user_positions_from_portfolio();

-- 5. API-grants (tabeller laget via SQL får ikke alltid auto-GRANT til anon/authenticated)
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on table public.user_portfolios to anon, authenticated;
grant select, insert, update, delete on table public.user_positions to anon, authenticated;
notify pgrst, 'reload schema';

-- 6. Aktiver Realtime for user_portfolios (for direkte PC <-> Mobil synk)
alter table public.user_portfolios replica identity full;
do $$
begin
  if not exists (
    select 1
      from pg_publication_tables
     where pubname = 'supabase_realtime'
       and schemaname = 'public'
       and tablename = 'user_portfolios'
  ) then
    alter publication supabase_realtime add table public.user_portfolios;
  end if;
end $$;
