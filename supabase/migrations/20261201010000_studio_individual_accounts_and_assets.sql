-- Private Studio: private upload library for the existing shared master-admin account.
-- The original Studio foundation migration already created studio_admins and its RLS
-- policies. The existing shared Auth user remains master_admin; do not create a
-- second account, change its email, or alter its membership in this migration.
-- This migration only adds a private Storage bucket and scoped Storage policies.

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
  using (bucket_id = 'studio-assets' and public.is_studio_admin());

drop policy if exists "Studio members can upload private assets" on storage.objects;
create policy "Studio members can upload private assets"
  on storage.objects for insert to authenticated
  with check (bucket_id = 'studio-assets' and public.is_studio_admin());

drop policy if exists "Studio members can update private assets" on storage.objects;
create policy "Studio members can update private assets"
  on storage.objects for update to authenticated
  using (bucket_id = 'studio-assets' and public.is_studio_admin())
  with check (bucket_id = 'studio-assets' and public.is_studio_admin());

drop policy if exists "Studio members can remove private assets" on storage.objects;
create policy "Studio members can remove private assets"
  on storage.objects for delete to authenticated
  using (bucket_id = 'studio-assets' and public.is_studio_admin());
