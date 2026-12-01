-- Private Studio: separate owner/editor identities and a private upload library.
-- This migration is additive. It does not alter existing public website data or policies.

create or replace function public.is_studio_master_admin()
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
      and a.role = 'master_admin'
  );
$$;

revoke all on function public.is_studio_master_admin() from public, anon;
grant execute on function public.is_studio_master_admin() to authenticated;

-- A member can read their own membership. The owner can also see the team.
drop policy if exists "Studio admins can read their own membership" on public.studio_admins;
create policy "Studio members and owner can read memberships"
  on public.studio_admins for select to authenticated
  using (
    user_id = (select auth.uid())
    or public.is_studio_master_admin()
  );

-- Only the active master administrator can add a separate editor identity.
-- The Auth user must already exist; no public self-registration is enabled.
drop policy if exists "Owner can add Studio editors" on public.studio_admins;
create policy "Owner can add Studio editors"
  on public.studio_admins for insert to authenticated
  with check (
    public.is_studio_master_admin()
    and user_id <> (select auth.uid())
    and role = 'editor'
    and is_active = true
  );

drop policy if exists "Owner can update Studio members" on public.studio_admins;
create policy "Owner can update Studio members"
  on public.studio_admins for update to authenticated
  using (
    public.is_studio_master_admin()
    and user_id <> (select auth.uid())
  )
  with check (
    public.is_studio_master_admin()
    and user_id <> (select auth.uid())
    and role = 'editor'
  );

-- No browser-side delete policy: membership removal is a deliberate owner action
-- to be added through a controlled server-side workflow.

-- Private bucket for Studio uploads. It is not publicly readable.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'studio-assets',
  'studio-assets',
  false,
  10485760,
  array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf']
)
on conflict (id) do update
set public = false,
    file_size_limit = 10485760,
    allowed_mime_types = array['image/jpeg', 'image/png', 'image/webp', 'image/gif', 'application/pdf'];

drop policy if exists "Studio members can read private assets" on storage.objects;
create policy "Studio members can read private assets"
  on storage.objects for select to authenticated
  using (
    bucket_id = 'studio-assets'
    and public.is_studio_admin()
  );

drop policy if exists "Studio members can upload private assets" on storage.objects;
create policy "Studio members can upload private assets"
  on storage.objects for insert to authenticated
  with check (
    bucket_id = 'studio-assets'
    and public.is_studio_admin()
  );

drop policy if exists "Studio members can update private assets" on storage.objects;
create policy "Studio members can update private assets"
  on storage.objects for update to authenticated
  using (
    bucket_id = 'studio-assets'
    and public.is_studio_admin()
  )
  with check (
    bucket_id = 'studio-assets'
    and public.is_studio_admin()
  );

drop policy if exists "Studio members can remove private assets" on storage.objects;
create policy "Studio members can remove private assets"
  on storage.objects for delete to authenticated
  using (
    bucket_id = 'studio-assets'
    and public.is_studio_admin()
  );
