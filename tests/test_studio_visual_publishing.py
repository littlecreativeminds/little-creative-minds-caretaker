import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class StudioVisualPublishingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.migration = (ROOT / "supabase/migrations/20261201230000_studio_visual_editor_publishing.sql").read_text(encoding="utf-8")
        cls.edge = (ROOT / "supabase/functions/studio-publish-visual-draft/index.ts").read_text(encoding="utf-8")
        cls.renderer = (ROOT / "site/assets/visual-content.js").read_text(encoding="utf-8")
        cls.editor = (ROOT / "site/studio/visual-editor.html").read_text(encoding="utf-8")
        cls.config = (ROOT / "supabase/config.toml").read_text(encoding="utf-8")
        cls.theme_migration = (ROOT / "supabase/migrations/20261201220000_public_seasonal_theme_activation.sql").read_text(encoding="utf-8")
        cls.theme_loader = (ROOT / "site/assets/seasonal-theme.js").read_text(encoding="utf-8")

    def test_public_images_are_separate_from_private_upload_bucket(self):
        self.assertIn("studio-published-assets", self.migration)
        self.assertIn("values ('studio-published-assets', 'studio-published-assets', true", self.migration)
        self.assertNotIn("alter table storage.buckets", self.migration)

    def test_publication_tables_are_not_directly_accessible(self):
        self.assertIn("alter table public.public_site_visual_content enable row level security", self.migration)
        self.assertIn("revoke all on public.public_site_visual_content from anon, authenticated", self.migration)
        self.assertIn("public.is_studio_admin()", self.migration)

    def test_public_read_rpc_returns_only_allowlisted_page_changes(self):
        self.assertIn("get_public_site_visual_content(p_page_path text)", self.migration)
        self.assertIn("grant execute on function public.get_public_site_visual_content(text) to anon, authenticated", self.migration)
        self.assertIn("return coalesce(v_changes, '[]'::jsonb)", self.migration)

    def test_publish_rpc_validates_page_and_change_allowlists(self):
        self.assertIn("publish_studio_visual_draft(p_version_id uuid)", self.migration)
        self.assertIn("Only visual editor drafts can be published", self.migration)
        self.assertIn("Unsupported visual editor change type", self.migration)
        self.assertIn("published/[A-Za-z0-9._/-]", self.migration)
        self.assertIn("Studio administrator access required", self.migration)

    def test_rollback_restores_previous_snapshot_and_audits_it(self):
        self.assertIn("restore_public_site_visual_content(p_audit_id uuid)", self.migration)
        self.assertIn("v_target.previous_changes", self.migration)
        self.assertIn("'restore', v_user_id", self.migration)

    def test_publish_edge_function_requires_authorized_user_and_jwt(self):
        self.assertIn("authorize(baseUrl, anonKey, token)", self.edge)
        self.assertIn("SUPABASE_SERVICE_ROLE_KEY", self.edge)
        self.assertIn("studio_admins", self.edge)
        self.assertIn("verify_jwt = true", self.config)

    def test_private_images_are_copied_only_when_explicitly_published(self):
        self.assertIn("/storage/v1/object/studio-assets/", self.edge)
        self.assertIn("/storage/v1/object/studio-published-assets/", self.edge)
        self.assertIn("IMAGE_TYPES", self.edge)
        self.assertIn("uploadedPaths", self.edge)
        self.assertIn("A selected private photo could not be read", self.edge)

    def test_public_image_upload_checks_binary_signatures_not_only_mime_headers(self):
        self.assertIn("function hasValidImageSignature", self.edge)
        self.assertIn('starts(0xff, 0xd8, 0xff)', self.edge)
        self.assertIn('starts(0x89, 0x50, 0x4e, 0x47', self.edge)
        self.assertIn('starts(0x47, 0x49, 0x46, 0x38)', self.edge)
        self.assertIn('bytes[11] === 0x50', self.edge)
        self.assertIn("await hasValidImageSignature(blob, contentType)", self.edge)

    def test_publish_error_recovery_keeps_authenticated_owner_in_scope(self):
        self.assertIn("let authenticatedUser:", self.edge)
        self.assertIn("authenticatedUser = user", self.edge)
        self.assertIn('created_by: "eq." + authenticatedUser.id', self.edge)
        catch_block = self.edge.split("  } catch (error) {", 1)[1]
        self.assertIn('created_by: "eq." + authenticatedUser.id', catch_block)
        self.assertNotIn('created_by: "eq." + user.id', catch_block)

    def test_draft_is_owner_scoped_before_private_images_are_copied(self):
        self.assertIn('created_by: "eq." + user.id', self.edge)
        self.assertIn('created_by: "eq." + authenticatedUser.id', self.edge)

    def test_seasonal_theme_state_is_only_accessible_through_guarded_rpcs(self):
        self.assertIn("alter table public.public_site_theme_state enable row level security", self.theme_migration)
        self.assertIn("revoke all on table public.public_site_theme_state from public, anon, authenticated", self.theme_migration)
        self.assertIn("grant execute on function public.get_public_site_theme() to anon, authenticated", self.theme_migration)
        self.assertIn("grant execute on function public.set_public_site_theme(text) to authenticated", self.theme_migration)
        self.assertIn("public.is_studio_admin()", self.theme_migration)

    def test_seasonal_theme_loader_only_applies_allowlisted_visual_palettes(self):
        self.assertIn("Object.prototype.hasOwnProperty.call(themes,result.theme_id)", self.theme_loader)
        self.assertIn("Object.prototype.hasOwnProperty.call(themes,theme.id)", self.theme_loader)
        self.assertIn("credentials: 'omit'", self.theme_loader)
        self.assertIn("Fail closed to the protected everyday design", self.theme_loader)
        self.assertNotIn("innerHTML", self.theme_loader)
        self.assertNotIn("location.href", self.theme_loader)
        self.assertNotIn("fetch(", self.theme_loader.split("fetch(url + '/rest/v1/rpc/get_public_site_theme_settings'", 1)[0])

    def test_publish_failure_restores_draft_and_removes_copied_images(self):
        self.assertIn("change_payload: originalPayload", self.edge)
        self.assertIn("method: \"DELETE\"", self.edge)
        self.assertIn("live page was not changed", self.edge)

    def test_public_renderer_fails_closed_and_uses_safe_dom_apis(self):
        self.assertIn("get_public_site_visual_content", self.renderer)
        self.assertIn("credentials: \"omit\"", self.renderer)
        self.assertIn("el.textContent = change.value", self.renderer)
        self.assertNotIn("innerHTML", self.renderer)
        self.assertIn("catch {", self.renderer)

    def test_public_renderer_sends_publishable_key_only_as_apikey(self):
        request = self.renderer.split("const response = await fetch(", 1)[1].split("if (!response.ok)", 1)[0]
        self.assertIn("apikey: SUPABASE_PUBLIC_KEY", request)
        self.assertNotIn("Authorization:", request)

    def test_public_renderer_protects_business_flows_and_limits_css(self):
        self.assertIn("form,button,a,input,select,textarea,nav,footer,header", self.renderer)
        self.assertIn("const allowed = [\"color\", \"backgroundColor\", \"fontSize\", \"textAlign\"]", self.renderer)
        self.assertIn("studio-published-assets", self.renderer)

    def test_section_reordering_preserves_non_section_sibling_positions(self):
        self.assertIn("const slots = [...parent.children].filter", self.renderer)
        self.assertIn("const markers = slots.map", self.renderer)
        self.assertIn("markers[index].replaceWith(child)", self.renderer)
        self.assertNotIn("parent.append(child)", self.renderer)

    def test_only_supported_public_pages_load_visual_renderer(self):
        pages = [
            "index.html", "about.html", "classes.html", "gallery.html",
            "faq.html", "what-to-expect.html", "make-at-home.html", "draw.html",
        ]
        for page in pages:
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertIn('/assets/visual-content.js', html, page)

    def test_publish_control_remains_locked_until_staging_and_browser_qa(self):
        self.assertIn("const PUBLISHING_ENABLED=false", self.editor)
        self.assertIn("$('publish').disabled=true", self.editor)
        self.assertIn("studio-publish-visual-draft", self.editor)

    def test_migration_has_one_complete_publish_and_restore_rpc(self):
        self.assertEqual(self.migration.count("create or replace function public.publish_studio_visual_draft"), 1)
        self.assertEqual(self.migration.count("create or replace function public.restore_public_site_visual_content"), 1)
        self.assertIn("published/[A-Za-z0-9._/-]{1,240}$", self.migration)
        self.assertIn("version.created_by = v_user_id", self.migration)

    def test_editor_preview_preserves_form_layout_but_disables_actions(self):
        self.assertIn("parsed.querySelectorAll('form').forEach", self.editor)
        self.assertIn("x.disabled=true", self.editor)
        self.assertNotIn("querySelectorAll('script,form')", self.editor)
        self.assertNotIn("\\n$('apply-text')", self.editor)


if __name__ == "__main__":
    unittest.main()
