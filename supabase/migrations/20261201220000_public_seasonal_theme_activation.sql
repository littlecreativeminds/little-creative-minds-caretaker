-- Public seasonal theme switch. The public endpoint exposes only the active theme ID.
-- Studio writes are authenticated and audited; no business data is stored here.
create table if not exists public.public_site_theme_state (
  id boolean primary key default true check (id = true),
  active_theme_id text not null default 'none'
    check (active_theme_id in (
      'none','valentines-day','st-patricks-day','easter','mothers-day',
      'fathers-day','fourth-of-july','halloween','thanksgiving','christmas',
      'new-years','spring','summer','fall','winter'
    )),
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id)
);

insert into public.public_site_theme_state (id, active_theme_id)
values (true, 'none')
on conflict (id) do nothing;

create table if not exists public.public_site_theme_audit (
  id bigint generated always as identity primary key,
  previous_theme_id text not null,
  active_theme_id text not null,
  activated_by uuid not null references auth.users(id),
  activated_at timestamptz not null default now()
);

alter table public.public_site_theme_state enable row level security;
alter table public.public_site_theme_audit enable row level security;

-- Theme state is exposed only through the narrow public read RPC and admin write RPC.
revoke all on table public.public_site_theme_state from public, anon, authenticated;
revoke all on table public.public_site_theme_audit from public, anon, authenticated;

drop policy if exists "Studio admins can read theme audit" on public.public_site_theme_audit;
create policy "Studio admins can read theme audit"
  on public.public_site_theme_audit
  for select to authenticated
  using (public.is_studio_admin());

create or replace function public.get_public_site_theme()
returns text
language sql
stable
security definer
set search_path = ''
as $function$
  select coalesce(
    (select s.active_theme_id
     from public.public_site_theme_state as s
     where s.id = true),
    'none'
  );
$function$;

revoke all on function public.get_public_site_theme() from public;
grant execute on function public.get_public_site_theme() to anon, authenticated;

create or replace function public.set_public_site_theme(p_theme_id text)
returns text
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_previous text;
begin
  if (select auth.uid()) is null or not public.is_studio_admin() then
    raise exception 'Studio administrator access required'
      using errcode = '42501';
  end if;

  if p_theme_id is null or p_theme_id not in (
    'none','valentines-day','st-patricks-day','easter','mothers-day',
    'fathers-day','fourth-of-july','halloween','thanksgiving','christmas',
    'new-years','spring','summer','fall','winter'
  ) then
    raise exception 'Unsupported seasonal theme'
      using errcode = '22023';
  end if;

  select s.active_theme_id into v_previous
  from public.public_site_theme_state as s
  where s.id = true
  for update;

  if not found then
    insert into public.public_site_theme_state (id, active_theme_id, updated_by)
    values (true, 'none', (select auth.uid()))
    returning active_theme_id into v_previous;
  end if;

  update public.public_site_theme_state
  set active_theme_id = p_theme_id,
      updated_at = now(),
      updated_by = (select auth.uid())
  where id = true;

  insert into public.public_site_theme_audit (
    previous_theme_id, active_theme_id, activated_by
  ) values (coalesce(v_previous, 'none'), p_theme_id, (select auth.uid()));

  return p_theme_id;
end;
$function$;

revoke all on function public.set_public_site_theme(text) from public;
grant execute on function public.set_public_site_theme(text) to authenticated;

grant select on public.public_site_theme_audit to authenticated;
