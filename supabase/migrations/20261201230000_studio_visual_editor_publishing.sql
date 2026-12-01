-- Guarded publishing for the private visual editor.
-- This migration is staged only. Do not apply to production until a staging project
-- verifies the RPCs and the public visual-content renderer has passed browser QA.

-- Only images explicitly selected for publishing are copied here by the guarded
-- publish Edge Function. The original Studio upload bucket remains private.
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('studio-published-assets', 'studio-published-assets', true, 10485760,
  array['image/jpeg','image/png','image/webp','image/gif'])
on conflict (id) do nothing;

do $bucket$
begin
  if not exists (
    select 1 from storage.buckets
    where id = 'studio-published-assets' and public = true
      and file_size_limit = 10485760
      and allowed_mime_types @> array['image/jpeg','image/png','image/webp','image/gif']
      and array['image/jpeg','image/png','image/webp','image/gif'] @> allowed_mime_types
  ) then
    raise exception 'studio-published-assets bucket does not match the required public image-only configuration';
  end if;
end;
$bucket$;

create table if not exists public.public_site_visual_content (
  page_path text primary key check (page_path in (
    '/', '/about.html', '/classes.html', '/gallery.html', '/faq.html',
    '/what-to-expect.html', '/make-at-home.html', '/draw.html'
  )),
  changes jsonb not null default '[]'::jsonb
    check (jsonb_typeof(changes) = 'array'),
  updated_at timestamptz not null default now(),
  updated_by uuid references auth.users(id) on delete set null
);

create table if not exists public.public_site_visual_content_audit (
  id uuid primary key default gen_random_uuid(),
  page_path text not null check (page_path in (
    '/', '/about.html', '/classes.html', '/gallery.html', '/faq.html',
    '/what-to-expect.html', '/make-at-home.html', '/draw.html'
  )),
  previous_changes jsonb not null default '[]'::jsonb
    check (jsonb_typeof(previous_changes) = 'array'),
  new_changes jsonb not null default '[]'::jsonb
    check (jsonb_typeof(new_changes) = 'array'),
  source_version_id uuid references public.studio_content_versions(id) on delete restrict,
  action text not null check (action in ('publish', 'restore')),
  performed_by uuid not null references auth.users(id) on delete restrict,
  created_at timestamptz not null default now()
);

create index if not exists public_site_visual_content_audit_page_created_idx
  on public.public_site_visual_content_audit (page_path, created_at desc);

alter table public.public_site_visual_content enable row level security;
alter table public.public_site_visual_content_audit enable row level security;

drop policy if exists "Studio admins can read visual publish audit"
  on public.public_site_visual_content_audit;
create policy "Studio admins can read visual publish audit"
  on public.public_site_visual_content_audit
  for select to authenticated
  using (public.is_studio_admin());

revoke all on public.public_site_visual_content from anon, authenticated;
revoke all on public.public_site_visual_content_audit from anon, authenticated;
grant select on public.public_site_visual_content_audit to authenticated;

create or replace function public.get_public_site_visual_content(p_page_path text)
returns jsonb
language plpgsql
stable
security definer
set search_path = ''
as $function$
declare
  v_changes jsonb;
begin
  if p_page_path is null or p_page_path not in (
    '/', '/about.html', '/classes.html', '/gallery.html', '/faq.html',
    '/what-to-expect.html', '/make-at-home.html', '/draw.html'
  ) then
    return '[]'::jsonb;
  end if;

  select c.changes into v_changes
  from public.public_site_visual_content as c
  where c.page_path = p_page_path;

  return coalesce(v_changes, '[]'::jsonb);
end;
$function$;

revoke all on function public.get_public_site_visual_content(text) from public;
grant execute on function public.get_public_site_visual_content(text) to anon, authenticated;

create or replace function public.publish_studio_visual_draft(p_version_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_payload jsonb;
  v_changes jsonb;
  v_page_path text;
  v_previous jsonb := '[]'::jsonb;
  v_change jsonb;
  v_style jsonb;
  v_key text;
  v_kind text;
  v_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select v.change_payload into v_payload
  from public.studio_content_versions as v
  where v.id = p_version_id and v.status = 'draft'
  for update;

  if not found then
    raise exception 'A saved private draft was not found or is no longer editable'
      using errcode = '22023';
  end if;

  if coalesce(v_payload->>'kind', '') <> 'visual_editor_draft' then
    raise exception 'Only visual editor drafts can be published'
      using errcode = '22023';
  end if;

  v_page_path := v_payload->>'page_path';
  if v_page_path is null or v_page_path not in (
    '/', '/about.html', '/classes.html', '/gallery.html', '/faq.html',
    '/what-to-expect.html', '/make-at-home.html', '/draw.html'
  ) then
    raise exception 'This page is not in the visual editor publishing allowlist'
      using errcode = '22023';
  end if;

  v_changes := v_payload->'changes';
  if v_changes is null or jsonb_typeof(v_changes) <> 'array'
     or jsonb_array_length(v_changes) < 1
     or jsonb_array_length(v_changes) > 100 then
    raise exception 'Draft must contain between 1 and 100 supported changes'
      using errcode = '22023';
  end if;

  for v_change in select value from jsonb_array_elements(v_changes)
  loop
    v_kind := v_change->>'kind';
    v_key := v_change->>'selector';

    if v_key is null or v_key !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$' then
      raise exception 'Unsupported visual editor element reference'
        using errcode = '22023';
    end if;

    if v_kind = 'text' then
      if coalesce(jsonb_typeof(v_change->'value'), '') <> 'string'
         or length(v_change->>'value') > 1500 then
        raise exception 'Text changes must be plain text up to 1500 characters'
          using errcode = '22023';
      end if;
    elsif v_kind = 'alt' then
      if jsonb_typeof(v_change->'value') <> 'string'
         or length(v_change->>'value') > 250 then
        raise exception 'Photo descriptions must be plain text up to 250 characters'
          using errcode = '22023';
      end if;
    elsif v_kind = 'image' then
      if coalesce(jsonb_typeof(v_change->'value'), '') <> 'object'
         or coalesce(v_change->'value'->>'path', '') !~ '^published/[A-Za-z0-9._/-]{1,240} then
        raise exception 'Photo replacement must reference an existing private Studio photo'
          using errcode = '22023';
      end if;
    elsif v_kind = 'style' then
      v_style := v_change->'value';
      if coalesce(jsonb_typeof(v_style), '') <> 'object'
         or exists (
           select 1 from jsonb_object_keys(v_style) as keys(key)
           where key not in ('color','backgroundColor','fontSize','textAlign')
         ) then
        raise exception 'Unsupported visual style property'
          using errcode = '22023';
      end if;
      if (v_style ? 'color' and coalesce(v_style->>'color','') <> '' and v_style->>'color' !~ '^#[0-9A-Fa-f]{6}
         or (v_style ? 'backgroundColor' and coalesce(v_style->>'backgroundColor','') <> '' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;

         or position('..' in (v_change->'value'->>'path')) > 0
         or not exists (
           select 1 from storage.objects as o
           where o.bucket_id = 'studio-published-assets'
             and o.name = v_change->'value'->>'path'
         ) then
        raise exception 'Photo replacement must reference an existing private Studio photo'
          using errcode = '22023';
      end if;
    elsif v_kind = 'style' then
      v_style := v_change->'value';
      if coalesce(jsonb_typeof(v_style), '') <> 'object'
         or exists (
           select 1 from jsonb_object_keys(v_style) as keys(key)
           where key not in ('color','backgroundColor','fontSize','textAlign')
         ) then
        raise exception 'Unsupported visual style property'
          using errcode = '22023';
      end if;
      if (v_style ? 'color' and v_style->>'color' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'backgroundColor' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;
)
         or (v_style ? 'backgroundColor' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;

         or position('..' in (v_change->'value'->>'path')) > 0
         or not exists (
           select 1 from storage.objects as o
           where o.bucket_id = 'studio-published-assets'
             and o.name = v_change->'value'->>'path'
         ) then
        raise exception 'Photo replacement must reference an existing private Studio photo'
          using errcode = '22023';
      end if;
    elsif v_kind = 'style' then
      v_style := v_change->'value';
      if coalesce(jsonb_typeof(v_style), '') <> 'object'
         or exists (
           select 1 from jsonb_object_keys(v_style) as keys(key)
           where key not in ('color','backgroundColor','fontSize','textAlign')
         ) then
        raise exception 'Unsupported visual style property'
          using errcode = '22023';
      end if;
      if (v_style ? 'color' and v_style->>'color' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'backgroundColor' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;
)
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;

         or position('..' in (v_change->'value'->>'path')) > 0
         or not exists (
           select 1 from storage.objects as o
           where o.bucket_id = 'studio-published-assets'
             and o.name = v_change->'value'->>'path'
         ) then
        raise exception 'Photo replacement must reference an existing private Studio photo'
          using errcode = '22023';
      end if;
    elsif v_kind = 'style' then
      v_style := v_change->'value';
      if coalesce(jsonb_typeof(v_style), '') <> 'object'
         or exists (
           select 1 from jsonb_object_keys(v_style) as keys(key)
           where key not in ('color','backgroundColor','fontSize','textAlign')
         ) then
        raise exception 'Unsupported visual style property'
          using errcode = '22023';
      end if;
      if (v_style ? 'color' and v_style->>'color' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'backgroundColor' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;
)
         or (v_style ? 'backgroundColor' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;

         or position('..' in (v_change->'value'->>'path')) > 0
         or not exists (
           select 1 from storage.objects as o
           where o.bucket_id = 'studio-published-assets'
             and o.name = v_change->'value'->>'path'
         ) then
        raise exception 'Photo replacement must reference an existing private Studio photo'
          using errcode = '22023';
      end if;
    elsif v_kind = 'style' then
      v_style := v_change->'value';
      if coalesce(jsonb_typeof(v_style), '') <> 'object'
         or exists (
           select 1 from jsonb_object_keys(v_style) as keys(key)
           where key not in ('color','backgroundColor','fontSize','textAlign')
         ) then
        raise exception 'Unsupported visual style property'
          using errcode = '22023';
      end if;
      if (v_style ? 'color' and v_style->>'color' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'backgroundColor' and v_style->>'backgroundColor' !~ '^#[0-9A-Fa-f]{6}$')
         or (v_style ? 'fontSize' and v_style->>'fontSize' not in ('','0.9rem','1rem','1.15rem','1.35rem','1.7rem'))
         or (v_style ? 'textAlign' and v_style->>'textAlign' not in ('','left','center','right')) then
        raise exception 'Visual style value is outside the approved choices'
          using errcode = '22023';
      end if;
    elsif v_kind = 'order' then
      if jsonb_typeof(v_change->'value') <> 'object'
         or coalesce(v_change->'value'->>'parent','') !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         or coalesce(jsonb_typeof(v_change->'value'->'children'), '') <> 'array'
         or jsonb_array_length(v_change->'value'->'children') > 30
         or exists (
           select 1 from jsonb_array_elements(v_change->'value'->'children') as child(value)
           where jsonb_typeof(child.value) <> 'string'
             or child.value #>> '{}' !~ '^\[data-lcm-editor-key="[0-9]{1,5}"\]$'
         ) then
        raise exception 'Section rearrangement is outside the approved format'
          using errcode = '22023';
      end if;
    else
      raise exception 'Unsupported visual editor change type'
        using errcode = '22023';
    end if;
  end loop;

  select c.changes into v_previous
  from public.public_site_visual_content as c
  where c.page_path = v_page_path
  for update;
  v_previous := coalesce(v_previous, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_page_path, v_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (v_page_path, v_previous, v_changes, p_version_id, 'publish', v_user_id)
  returning id into v_audit_id;

  update public.studio_content_versions
  set status = 'published', published_at = now()
  where id = p_version_id and status = 'draft';

  return v_audit_id;
end;
$function$;

revoke all on function public.publish_studio_visual_draft(uuid) from public;
grant execute on function public.publish_studio_visual_draft(uuid) to authenticated;

create or replace function public.restore_public_site_visual_content(p_audit_id uuid)
returns uuid
language plpgsql
security definer
set search_path = ''
as $function$
declare
  v_user_id uuid := (select auth.uid());
  v_target public.public_site_visual_content_audit%rowtype;
  v_current jsonb := '[]'::jsonb;
  v_new_audit_id uuid;
begin
  if v_user_id is null or not public.is_studio_admin() then
    raise exception 'Active Studio administrator access required'
      using errcode = '42501';
  end if;

  select * into v_target
  from public.public_site_visual_content_audit
  where id = p_audit_id
  for update;

  if not found then
    raise exception 'The requested publishing history entry was not found'
      using errcode = '22023';
  end if;

  select c.changes into v_current
  from public.public_site_visual_content as c
  where c.page_path = v_target.page_path
  for update;
  v_current := coalesce(v_current, '[]'::jsonb);

  insert into public.public_site_visual_content (page_path, changes, updated_at, updated_by)
  values (v_target.page_path, v_target.previous_changes, now(), v_user_id)
  on conflict (page_path) do update
    set changes = excluded.changes,
        updated_at = excluded.updated_at,
        updated_by = excluded.updated_by;

  insert into public.public_site_visual_content_audit (
    page_path, previous_changes, new_changes, source_version_id, action, performed_by
  ) values (
    v_target.page_path, v_current, v_target.previous_changes,
    null, 'restore', v_user_id
  )
  returning id into v_new_audit_id;

  return v_new_audit_id;
end;
$function$;

revoke all on function public.restore_public_site_visual_content(uuid) from public;
grant execute on function public.restore_public_site_visual_content(uuid) to authenticated;
