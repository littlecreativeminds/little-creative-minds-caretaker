\set ON_ERROR_STOP on
-- Stable fixture users. The migration tests run only in this disposable database.
insert into auth.users (id, email) values
  ('11111111-1111-4111-8111-111111111111', 'admin@example.test'),
  ('22222222-2222-4222-8222-222222222222', 'other@example.test')
on conflict (id) do nothing;
insert into public.studio_admins (user_id, email, role, is_active)
values ('11111111-1111-4111-8111-111111111111', 'admin@example.test', 'master_admin', true)
on conflict (user_id) do nothing;

do $assert$
begin
  if has_table_privilege('anon', 'public.public_site_theme_state', 'SELECT') then
    raise exception 'anon unexpectedly has direct theme-state SELECT';
  end if;
  if has_table_privilege('authenticated', 'public.public_site_theme_state', 'SELECT') then
    raise exception 'authenticated unexpectedly has direct theme-state SELECT';
  end if;
  if has_function_privilege('anon', 'public.set_public_site_theme(text)', 'EXECUTE') then
    raise exception 'anon unexpectedly can activate themes';
  end if;
  if not has_function_privilege('anon', 'public.get_public_site_theme()', 'EXECUTE') then
    raise exception 'anon cannot read the public theme RPC';
  end if;
  if not has_function_privilege('anon', 'public.get_public_site_theme_settings()', 'EXECUTE') then
    raise exception 'anon cannot read the safe public theme settings RPC';
  end if;
  if has_function_privilege('anon', 'public.set_public_site_theme_settings(text,jsonb)', 'EXECUTE') then
    raise exception 'anon unexpectedly can change theme settings';
  end if;
  if not has_function_privilege('anon', 'public.get_public_site_visual_content(text)', 'EXECUTE') then
    raise exception 'anon cannot read the public visual-content RPC';
  end if;
end
$assert$;

set role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-4111-8111-111111111111', false);
select public.set_public_site_theme_settings('christmas', '{"enabled":true,"speed":1.4,"intensity":0.8,"size":1.1,"frequency":1.25,"position":"edges","paused":false}'::jsonb);
do $assert$
declare v jsonb;
begin
  v := public.get_public_site_theme_settings();
  if public.get_public_site_theme() <> 'christmas' or v->>'theme_id' <> 'christmas' then
    raise exception 'theme activation RPC did not persist Christmas';
  end if;
  if v->'effect_settings'->>'position' <> 'edges' or v->'effect_settings'->>'speed' <> '1.4' then
    raise exception 'validated effect settings were not persisted';
  end if;
  if not exists (select 1 from public.public_site_theme_audit where active_theme_id = 'christmas' and active_effect_settings->>'position' = 'edges') then
    raise exception 'theme audit did not preserve the selected effect settings';
  end if;
  begin
    perform public.set_public_site_theme_settings('christmas', '{"speed":9}'::jsonb);
    raise exception 'out-of-range effect speed unexpectedly succeeded';
  exception when sqlstate '22023' then
    null;
  end;
end
$assert$;

reset role;
insert into public.studio_content_versions (
  created_by, title, status, change_payload, preview_snapshot
) values (
  '11111111-1111-4111-8111-111111111111',
  'Migration smoke test',
  'draft',
  '{"kind":"visual_editor_draft","page_path":"/","changes":[{"kind":"text","selector":"[data-lcm-editor-key=\"1\"]","value":"Smoke test copy"}]}'::jsonb,
  '{}'::jsonb
);
reset role;

-- Capture the draft ID as psql variable while connected as the database owner.
select id as draft_id from public.studio_content_versions where title = 'Migration smoke test' \gset
select set_config('test.draft_id', :'draft_id', false);

set role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-4111-8111-111111111111', false);
select public.publish_studio_visual_draft(:'draft_id'::uuid) as audit_id \gset
reset role;

set role anon;
do $assert$
begin
  if public.get_public_site_visual_content('/') -> 0 ->> 'value' <> 'Smoke test copy' then
    raise exception 'public visual-content RPC did not return the published change';
  end if;
  if public.get_public_site_theme() <> 'christmas' then
    raise exception 'public theme RPC did not return the active theme';
  end if;
  if public.get_public_site_theme_settings()->>'theme_id' <> 'christmas' then
    raise exception 'public theme settings RPC did not return the active theme id';
  end if;
end
$assert$;
reset role;

set role authenticated;
select set_config('request.jwt.claim.sub', '11111111-1111-4111-8111-111111111111', false);
select public.restore_public_site_visual_content(:'audit_id'::uuid);
select public.set_public_site_theme_settings('none', '{}'::jsonb);
do $assert$
begin
  if public.get_public_site_theme() <> 'none' or (public.get_public_site_theme_settings()->'effect_settings'->>'enabled')::boolean then
    raise exception 'everyday theme restoration did not disable seasonal effects';
  end if;
end
$assert$;
reset role;

set role anon;
do $assert$
begin
  if public.get_public_site_visual_content('/') <> '[]'::jsonb then
    raise exception 'restore RPC did not restore the original empty baseline';
  end if;
end
$assert$;
reset role;

-- A different signed-in Studio administrator must not publish someone else's draft.
insert into public.studio_admins (user_id, email, role, is_active)
values ('22222222-2222-4222-8222-222222222222', 'other@example.test', 'editor', true)
on conflict (user_id) do nothing;
set role authenticated;
select set_config('request.jwt.claim.sub', '22222222-2222-4222-8222-222222222222', false);
do $assert$
begin
  begin
    perform public.publish_studio_visual_draft(current_setting('test.draft_id')::uuid);
    raise exception 'cross-user draft publishing unexpectedly succeeded';
  exception when sqlstate '22023' then
    null;
  end;
end
$assert$;
reset role;

select 'Studio migration integration checks passed' as result;
