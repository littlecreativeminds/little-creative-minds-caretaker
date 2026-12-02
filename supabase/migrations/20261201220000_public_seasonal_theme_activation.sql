-- Public seasonal theme switch with validated, configurable decorative effects.
-- The public endpoint exposes only the active built-in theme and safe effect settings.
-- Studio writes are authenticated and audited; no business data is stored here.
create table if not exists public.public_site_theme_state (
  id boolean primary key default true check (id = true),
  active_theme_id text not null default 'none'
    check (active_theme_id in (
      'none','valentines-day','st-patricks-day','easter','mothers-day',
      'fathers-day','fourth-of-july','halloween','thanksgiving','christmas',
      'new-years','spring','summer','fall','winter'
    )),
  effect_settings jsonb not null default
    '{"enabled":false,"speed":1,"intensity":0.65,"size":1,"frequency":1,"position":"upper","paused":false}'::jsonb,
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
  previous_effect_settings jsonb not null default '{}'::jsonb,
  active_effect_settings jsonb not null default '{}'::jsonb,
  activated_by uuid not null references auth.users(id),
  activated_at timestamptz not null default now()
);

alter table public.public_site_theme_state enable row level security;
alter table public.public_site_theme_audit enable row level security;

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

create or replace function public.get_public_site_theme_settings()
returns jsonb
language sql
stable
security definer
set search_path = ''
as $function$
  select jsonb_build_object(
    'theme_id', coalesce(s.active_theme_id, 'none'),
    'effect_settings', coalesce(
      s.effect_settings,
      '{"enabled":false,"speed":1,"intensity":0.65,"size":1,"frequency":1,"position":"upper","paused":false}'::jsonb
    )
  )
  from (select 1) as singleton
  left join public.public_site_theme_state as s on s.id = true;
$function$;

revoke all on function public.get_public_site_theme_settings() from public;
grant execute on function public.get_public_site_theme_settings() to anon, authenticated;

create or replace function public.set_public_site_theme_settings(
  p_theme_id text,
  p_effect_settings jsonb default '{}'::jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_previous text;
  v_previous_effects jsonb;
  v_effects jsonb;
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

  if p_effect_settings is not null and jsonb_typeof(p_effect_settings) is distinct from 'object' then
    raise exception 'Effect settings must be a JSON object'
      using errcode = '22023';
  end if;

  if exists (
    select 1
    from jsonb_object_keys(coalesce(p_effect_settings, '{}'::jsonb)) as setting_key
    where setting_key not in ('enabled','speed','intensity','size','frequency','position','paused')
  ) then
    raise exception 'Unsupported effect setting'
      using errcode = '22023';
  end if;

  v_effects :=
    '{"enabled":true,"speed":1,"intensity":0.65,"size":1,"frequency":1,"position":"upper","paused":false}'::jsonb
    || coalesce(p_effect_settings, '{}'::jsonb);

  if jsonb_typeof(v_effects->'enabled') is distinct from 'boolean'
     or jsonb_typeof(v_effects->'paused') is distinct from 'boolean'
     or jsonb_typeof(v_effects->'speed') is distinct from 'number'
     or jsonb_typeof(v_effects->'intensity') is distinct from 'number'
     or jsonb_typeof(v_effects->'size') is distinct from 'number'
     or jsonb_typeof(v_effects->'frequency') is distinct from 'number'
     or jsonb_typeof(v_effects->'position') is distinct from 'string' then
    raise exception 'Effect settings contain an invalid value type'
      using errcode = '22023';
  end if;

  if (v_effects->>'speed')::numeric not between 0.5 and 2.0
     or (v_effects->>'intensity')::numeric not between 0.1 and 1.0
     or (v_effects->>'size')::numeric not between 0.5 and 1.5
     or (v_effects->>'frequency')::numeric not between 0.25 and 2.0
     or v_effects->>'position' not in ('top','upper','full','edges','bottom') then
    raise exception 'Effect settings are outside the supported range'
      using errcode = '22023';
  end if;

  if p_theme_id = 'none' then
    v_effects := v_effects || '{"enabled":false,"paused":false}'::jsonb;
  end if;

  select s.active_theme_id, s.effect_settings
    into v_previous, v_previous_effects
  from public.public_site_theme_state as s
  where s.id = true
  for update;

  if not found then
    insert into public.public_site_theme_state (id, active_theme_id, effect_settings, updated_by)
    values (
      true,
      'none',
      '{"enabled":false,"speed":1,"intensity":0.65,"size":1,"frequency":1,"position":"upper","paused":false}'::jsonb,
      (select auth.uid())
    )
    returning active_theme_id, effect_settings
      into v_previous, v_previous_effects;
  end if;

  update public.public_site_theme_state
  set active_theme_id = p_theme_id,
      effect_settings = v_effects,
      updated_at = now(),
      updated_by = (select auth.uid())
  where id = true;

  insert into public.public_site_theme_audit (
    previous_theme_id,
    active_theme_id,
    previous_effect_settings,
    active_effect_settings,
    activated_by
  ) values (
    coalesce(v_previous, 'none'),
    p_theme_id,
    coalesce(v_previous_effects, '{}'::jsonb),
    v_effects,
    (select auth.uid())
  );

  return jsonb_build_object('theme_id', p_theme_id, 'effect_settings', v_effects);
end;
$function$;

revoke all on function public.set_public_site_theme_settings(text, jsonb) from public;
grant execute on function public.set_public_site_theme_settings(text, jsonb) to authenticated;

-- Backwards-compatible RPC for existing Studio clients; it applies safe defaults.
create or replace function public.set_public_site_theme(p_theme_id text)
returns text
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_result jsonb;
begin
  v_result := public.set_public_site_theme_settings(p_theme_id, '{}'::jsonb);
  return v_result->>'theme_id';
end;
$function$;

revoke all on function public.set_public_site_theme(text) from public;
grant execute on function public.set_public_site_theme(text) to authenticated;

grant select on public.public_site_theme_audit to authenticated;
