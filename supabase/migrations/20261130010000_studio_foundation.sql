-- Private Studio foundation.
-- No public access, no storage bucket changes, and no production deployment.
-- The first Studio administrator is added manually after the shared Auth user exists.

create table if not exists public.studio_admins (
  user_id uuid primary key references auth.users(id) on delete cascade,
  email text not null unique,
  role text not null default 'master_admin'
    check (role in ('master_admin', 'editor')),
  is_active boolean not null default true,
  created_at timestamptz not null default now()
);

create table if not exists public.studio_settings (
  id boolean primary key default true check (id = true),
  seasonal_theme text not null default 'none'
    check (seasonal_theme in ('none', 'christmas', 'halloween', 'fourth-of-july', 'valentines-day', 'custom')),
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id) on delete set null
);

insert into public.studio_settings (id)
values (true)
on conflict (id) do nothing;

create table if not exists public.studio_content_versions (
  id uuid primary key default gen_random_uuid(),
  created_by uuid not null references auth.users(id) on delete restrict,
  title text not null check (length(trim(title)) between 1 and 160),
  status text not null default 'draft'
    check (status in ('draft', 'published', 'archived')),
  change_payload jsonb not null default '{}'::jsonb
    check (jsonb_typeof(change_payload) = 'object'),
  preview_snapshot jsonb not null default '{}'::jsonb
    check (jsonb_typeof(preview_snapshot) = 'object'),
  created_at timestamptz not null default now(),
  published_at timestamptz
);

create index if not exists studio_content_versions_created_at_idx
  on public.studio_content_versions (created_at desc);
create index if not exists studio_content_versions_status_idx
  on public.studio_content_versions (status, created_at desc);

create or replace function public.is_studio_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1
    from public.studio_admins a
    where a.user_id = (select auth.uid())
      and a.is_active = true
      and a.role in ('master_admin', 'editor')
  );
$$;

revoke all on function public.is_studio_admin() from public, anon;
grant execute on function public.is_studio_admin() to authenticated;

alter table public.studio_admins enable row level security;
alter table public.studio_settings enable row level security;
alter table public.studio_content_versions enable row level security;

drop policy if exists "Studio admins can read their own membership" on public.studio_admins;
create policy "Studio admins can read their own membership"
  on public.studio_admins for select to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists "Studio admins can read settings" on public.studio_settings;
create policy "Studio admins can read settings"
  on public.studio_settings for select to authenticated
  using (public.is_studio_admin());

drop policy if exists "Studio admins can update settings" on public.studio_settings;
create policy "Studio admins can update settings"
  on public.studio_settings for update to authenticated
  using (public.is_studio_admin())
  with check (public.is_studio_admin());

drop policy if exists "Studio admins can read content versions" on public.studio_content_versions;
create policy "Studio admins can read content versions"
  on public.studio_content_versions for select to authenticated
  using (public.is_studio_admin());

drop policy if exists "Studio admins can create drafts" on public.studio_content_versions;
create policy "Studio admins can create drafts"
  on public.studio_content_versions for insert to authenticated
  with check (
    public.is_studio_admin()
    and created_by = (select auth.uid())
    and status = 'draft'
    and published_at is null
  );

drop policy if exists "Studio admins can edit drafts only" on public.studio_content_versions;
create policy "Studio admins can edit drafts only"
  on public.studio_content_versions for update to authenticated
  using (public.is_studio_admin() and status = 'draft')
  with check (public.is_studio_admin() and status = 'draft' and published_at is null);

-- Deliberately no client-side INSERT/UPDATE/DELETE policy on studio_admins.
-- Deliberately no DELETE policy on version history; published versions are immutable.
