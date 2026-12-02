-- Private Studio: private upload library for the existing shared master-admin account.
-- The original Studio foundation migration already created studio_admins and its RLS
-- policies. The existing shared Auth user remains master_admin; do not create a
-- second account, change its email, or alter its membership in this migration.
-- This migration expands the safe seasonal preference list and adds a private Storage bucket with scoped policies.

alter table public.studio_settings
  drop constraint if exists studio_settings_seasonal_theme_check;
alter table public.studio_settings
  add constraint studio_settings_seasonal_theme_check
  check (seasonal_theme in (
    'none', 'spring', 'summer', 'back-to-school', 'fall', 'halloween',
    'thanksgiving', 'christmas', 'fourth-of-july', 'valentines-day', 'custom'
  ));

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'studio-assets',
  'studio-assets',
  false,
  10485760,
  array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf']
)
on conflict (id) do nothing;

-- Never silently change a bucket that may already contain unrelated files.
-- If an existing bucket with this reserved name is configured differently,
-- stop and require a deliberate owner review instead of altering it.
do $$
begin
  if not exists (
    select 1 from storage.buckets
    where id = 'studio-assets'
      and public = false
      and file_size_limit = 10485760
      and allowed_mime_types @> array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf']
      and array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf'] @> allowed_mime_types
  ) then
    raise exception 'the existing studio-assets bucket does not match the required private configuration';
  end if;
end;
$$;

drop policy if exists "Studio members can read private assets" on storage.objects;
create policy "Studio members can read private assets"
  on storage.objects for select to authenticated
  using (bucket_id = 'studio-assets' and public.is_studio_admin());

drop policy if exists "Studio members can upload private assets" on storage.objects;
create policy "Studio members can upload private assets"
  on storage.objects for insert to authenticated
  with check (bucket_id = 'studio-assets' and public.is_studio_admin());

-- No browser UPDATE or DELETE policies are granted on private uploads.
-- New uploads use unique object names; removal uses the guarded Edge Function.

-- No direct client DELETE policy. File removal is handled by the authenticated
-- Studio Edge Function, which checks draft/revision references before deletion.
drop policy if exists "Studio members can remove private assets" on storage.objects;


-- Persistent per-user throttling for the authenticated Studio AI assistant.
-- The table has RLS enabled and intentionally has no browser-facing policies.
create table if not exists public.studio_ai_rate_limits (
  user_id uuid not null references auth.users(id) on delete cascade,
  window_start timestamptz not null,
  request_count integer not null default 0 check (request_count between 1 and 20),
  primary key (user_id, window_start)
);
alter table public.studio_ai_rate_limits enable row level security;

create or replace function public.consume_studio_ai_rate_limit(p_max_requests integer default 8)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_user_id uuid := (select auth.uid());
  v_window timestamptz := date_trunc('minute', now());
  v_count integer;
begin
  if v_user_id is null or p_max_requests < 1 or p_max_requests > 20
     or not public.is_studio_admin() then
    return false;
  end if;

  -- Keep the rate-limit table bounded; only active Studio admins can reach this function.
  delete from public.studio_ai_rate_limits
  where window_start < now() - interval '2 days';

  insert into public.studio_ai_rate_limits (user_id, window_start, request_count)
  values (v_user_id, v_window, 1)
  on conflict (user_id, window_start) do update
    set request_count = public.studio_ai_rate_limits.request_count + 1
    where public.studio_ai_rate_limits.request_count < p_max_requests
  returning request_count into v_count;

  return v_count is not null;
end;
$$;

revoke all on function public.consume_studio_ai_rate_limit(integer) from public, anon;
grant execute on function public.consume_studio_ai_rate_limit(integer) to authenticated;


-- Immutable snapshots are captured before an existing draft is updated.
-- These records support restoring an earlier draft without touching published pages.
create table if not exists public.studio_draft_revisions (
  id uuid primary key default gen_random_uuid(),
  version_id uuid not null references public.studio_content_versions(id) on delete restrict,
  created_by uuid not null references auth.users(id) on delete restrict,
  title text not null check (length(trim(title)) between 1 and 160),
  change_payload jsonb not null default '{}'::jsonb
    check (jsonb_typeof(change_payload) = 'object'),
  created_at timestamptz not null default now()
);
create index if not exists studio_draft_revisions_version_created_idx
  on public.studio_draft_revisions (version_id, created_at desc);
alter table public.studio_draft_revisions enable row level security;

drop policy if exists "Studio admins can read draft revisions" on public.studio_draft_revisions;
create policy "Studio admins can read draft revisions"
  on public.studio_draft_revisions for select to authenticated
  using (public.is_studio_admin());

drop policy if exists "Studio admins can create draft revisions" on public.studio_draft_revisions;
create policy "Studio admins can create draft revisions"
  on public.studio_draft_revisions for insert to authenticated
  with check (public.is_studio_admin() and created_by = (select auth.uid()));

-- Deliberately no update or delete policy: revision snapshots are immutable.

-- Explicit API privileges: revisions are available only to authenticated Studio
-- users, while the rate-limit ledger is accessible only inside its guarded RPC.
revoke all on table public.studio_draft_revisions from anon;
grant select, insert on table public.studio_draft_revisions to authenticated;
revoke all on table public.studio_ai_rate_limits from anon, authenticated;
