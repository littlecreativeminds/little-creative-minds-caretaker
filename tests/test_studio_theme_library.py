import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "site" / "studio"


class StudioThemeLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = (STUDIO / "themes.html").read_text(encoding="utf-8")
        cls.index = (STUDIO / "index.html").read_text(encoding="utf-8")
        cls.loader = (ROOT / "site" / "assets" / "seasonal-theme.js").read_text(encoding="utf-8")
        cls.migration = (ROOT / "supabase" / "migrations" / "20261201220000_public_seasonal_theme_activation.sql").read_text(encoding="utf-8")
        cls.theme_dir = ROOT / "site" / "assets" / "themes"
        cls.manifest = json.loads((cls.theme_dir / "manifest.json").read_text(encoding="utf-8"))
        cls.theme_defs = {item["id"]: json.loads((cls.theme_dir / item["file"]).read_text(encoding="utf-8"))
                          for item in cls.manifest["themes"]}

    def test_all_fourteen_theme_ids_are_present_once(self):
        ids = [item["id"] for item in self.manifest["themes"]]
        self.assertEqual(self.manifest["theme_count"], 14)
        self.assertEqual(len(ids), 14)
        self.assertEqual(len(set(ids)), 14)
        self.assertEqual(set(ids), set(self.theme_defs))
        for theme_id in ("valentines-day", "st-patricks-day", "easter", "mothers-day",
                         "fathers-day", "fourth-of-july", "halloween", "thanksgiving",
                         "christmas", "new-years", "spring", "summer", "fall", "winter"):
            self.assertIn(theme_id, ids)
            self.assertIn(theme_id, self.loader)
            self.assertTrue((self.theme_dir / (theme_id + ".svg")).is_file(), theme_id)
            self.assertTrue((self.theme_dir / (theme_id + ".json")).is_file(), theme_id)
            self.assertEqual(self.theme_defs[theme_id]["id"], theme_id)
            self.assertEqual(self.theme_defs[theme_id]["art"], theme_id + ".svg")

    def test_each_of_the_fourteen_themes_has_its_own_animation(self):
        motions = [theme["motion"] for theme in self.theme_defs.values()]
        theme_block = self.loader.split("var DEFAULTS", 1)[0]
        renderer_motions = re.findall(r"motion:'([^']+)'", theme_block)
        self.assertEqual(renderer_motions, motions)
        self.assertEqual(len(motions), 14)
        self.assertEqual(len(set(motions)), 14)
        for theme in self.theme_defs.values():
            motion = theme["motion"]
            self.assertIn("@keyframes lcm-" + motion, self.loader)
            self.assertIn(".lcm-motion-" + motion, self.loader)
            self.assertEqual(theme["particles"], json.loads((self.theme_dir / (theme["id"] + ".json")).read_text())["particles"])

    def test_palette_values_are_hex_colors(self):
        palette_values = [value for theme in self.theme_defs.values() for value in theme["p"].values()]
        self.assertEqual(len(palette_values), 14 * 8)
        self.assertTrue(all(re.fullmatch(r"#[0-9A-Fa-f]{6}", value) for value in palette_values))
        self.assertTrue(all(value in self.loader for value in set(palette_values)))

    def test_theme_gallery_loads_the_real_standalone_theme_folder(self):
        self.assertIn("/studio-preview/assets/themes/manifest.json", self.page)
        self.assertIn("fetch('/studio-preview/assets/themes/'+item.file", self.page)
        self.assertIn("THEMES=loaded", self.page)
        self.assertIn("EXPECTED_THEME_IDS", self.page)
        self.assertIn("theme_count!==14", self.page)

    def test_theme_drafts_save_validated_effect_settings_privately(self):
        self.assertIn("from('studio_content_versions').insert", self.page)
        self.assertIn("created_by:user.id", self.page)
        self.assertIn("status:'draft'", self.page)
        self.assertIn("activation_status:'draft_only'", self.page)
        self.assertIn("effect_settings:effectSettings", self.page)

    def test_real_homepage_previews_are_sandboxed_and_lazy_loaded(self):
        self.assertRegex(self.page, r'<iframe[^>]*sandbox="allow-same-origin"')
        self.assertNotRegex(self.page, r'<iframe[^>]*sandbox="[^"]*allow-scripts')
        self.assertIn('class="theme-thumb-frame"', self.page)
        self.assertIn('loading="lazy"', self.page)
        self.assertIn('src="/"', self.page)
        self.assertIn('id="site-preview"', self.page)
        self.assertIn('id="preview-page"', self.page)
        self.assertIn('id="preview-viewport"', self.page)
        for route in ("/about.html", "/classes.html", "/gallery.html", "/art-kit.html", "/pricing.html", "/register.html"):
            self.assertIn(route, self.page)

    def test_shared_renderer_is_used_for_private_preview_without_running_live_fetch(self):
        self.assertIn('src="/studio-preview/seasonal-theme.js" data-preview-only="true"', self.page)
        self.assertIn('href="/studio-preview/"', self.page)
        self.assertIn("window.LCMSeasonalTheme?.applyToDocument", self.page)
        self.assertIn("window.LCMSeasonalTheme?.clearFromDocument", self.page)
        self.assertIn("window.LCM_SEASONAL_THEME_PRESETS", self.page)
        self.assertIn("applyToDocument:applyToDocument", self.loader)
        self.assertIn("if (previewOnly) return", self.loader)

    def test_effect_controls_cover_all_requested_adjustments(self):
        for element_id in ("effects-enabled", "effect-speed", "effect-intensity",
                           "effect-size", "effect-frequency", "effect-position",
                           "effects-pause", "effects-preview", "effects-reset"):
            self.assertIn('id="' + element_id + '"', self.page)
        self.assertIn("prefers-reduced-motion", self.loader)
        self.assertIn("lcm-seasonal-decorations", self.loader)
        self.assertIn("data-lcm-decoration", self.loader)
        self.assertIn("/assets/themes/", self.loader)
        self.assertIn("body>*:not(#lcm-seasonal-decorations)", self.loader)
        self.assertIn("z-index:0;contain:layout paint", self.loader)
        self.assertIn("var lights = doc.createElement", self.loader)
        self.assertIn("var bulb = doc.createElement", self.loader)

    def test_theme_activation_rpc_is_authenticated_and_public_settings_are_narrow(self):
        self.assertIn("create or replace function public.get_public_site_theme_settings()", self.migration)
        self.assertIn("grant execute on function public.get_public_site_theme_settings() to anon, authenticated", self.migration)
        self.assertIn("create or replace function public.set_public_site_theme_settings(", self.migration)
        self.assertIn("grant execute on function public.set_public_site_theme_settings(text, jsonb) to authenticated", self.migration)
        self.assertIn("public.is_studio_admin()", self.migration)
        self.assertIn("revoke all on table public.public_site_theme_state from public, anon, authenticated", self.migration)
        self.assertIn("previous_effect_settings", self.migration)
        self.assertIn("active_effect_settings", self.migration)
        self.assertIn("Unsupported effect setting", self.migration)
        self.assertIn("not between 0.5 and 2.0", self.migration)

    def test_public_loader_fails_closed_and_respects_motion_preferences(self):
        self.assertIn("get_public_site_theme_settings", self.loader)
        self.assertIn("Object.prototype.hasOwnProperty.call(themes,result.theme_id)", self.loader)
        self.assertIn("Fail closed to the protected everyday design", self.loader)
        self.assertIn("credentials: 'omit'", self.loader)
        self.assertIn("'apikey':key", self.loader)
        self.assertNotIn("Authorization", self.loader)
        self.assertIn("prefers-reduced-motion: reduce", self.loader)
        self.assertIn("data-lcm-decoration", self.loader)
        self.assertNotIn("innerHTML", self.loader)

    def test_every_public_page_loads_renderer_and_theme_studio_uses_preview_only_mode(self):
        public_pages = list((ROOT / "site").glob("*.html"))
        self.assertGreaterEqual(len(public_pages), 15)
        for page in public_pages:
            self.assertIn("/assets/seasonal-theme.js", page.read_text(encoding="utf-8"), page.name)
        self.assertIn('src="/studio-preview/seasonal-theme.js" data-preview-only="true"', self.page)

    def test_activation_uses_settings_rpc_and_explicit_confirmation(self):
        self.assertIn("get_public_site_theme_settings", self.page)
        self.assertIn("set_public_site_theme_settings", self.page)
        self.assertIn("window.confirm(", self.page)
        self.assertIn("Restore everyday theme only", self.page)
        self.assertIn("These controls affect seasonal theme settings only", self.page)
        self.assertIn("This does not restore page content or hosting files.", self.page)
        self.assertIn("activate.disabled=true", self.page)
        self.assertIn("restore.disabled=true", self.page)
        self.assertIn("public_site_theme_audit", self.page)

    def test_theme_library_is_linked_from_private_studio(self):
        self.assertIn('href="/studio-preview/themes.html">Holiday themes</a>', self.index)

    def test_seasonal_deploy_workflow_is_manual_dry_run_and_host_verified(self):
        workflow = (ROOT / ".github" / "workflows" / "seasonal-theme-deploy.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("default: true", workflow)
        self.assertIn("confirm_database_migration_applied", workflow)
        self.assertIn("ssh-keygen -F ssh.cdix206me.service.one", workflow)
        self.assertIn("-oStrictHostKeyChecking=yes", workflow)
        self.assertIn("SFTP_KNOWN_HOSTS", workflow)
        self.assertNotRegex(workflow, r"(?im)^\s*(?:rm|remove|delete)\b")
        self.assertIn("confirm_staging_tests_passed", workflow)
        self.assertIn("put site/assets/seasonal-theme.js assets/seasonal-theme.js", workflow)
        self.assertIn("site/assets/themes", workflow)
        self.assertIn("cd $SFTP_REMOTE_DIR/assets/themes", workflow)
        self.assertIn("for artwork in site/assets/themes/*.svg site/assets/themes/*.json", workflow)
        self.assertIn("site/assets/themes/manifest.json", workflow)
        preview_workflow = (ROOT / ".github" / "workflows" / "studio-preview.yml").read_text(encoding="utf-8")
        self.assertIn("put seasonal-theme.js", preview_workflow)
        self.assertIn("REMOTE_PREVIEW_DIR/assets/themes", preview_workflow)
        self.assertIn("No production-root upload", preview_workflow)

    def test_custom_theme_builder_saves_private_palettes_but_cannot_bypass_activation_allowlist(self):
        self.assertIn('id="custom-name"', self.page)
        self.assertIn('id="start-custom"', self.page)
        self.assertIn('id="customize-selected"', self.page)
        self.assertIn("crypto.randomUUID()", self.page)
        self.assertIn("The original theme remains unchanged.", self.page)
        for key in ("pink", "purple", "turq", "yellow", "coral", "lpink", "white", "ink"):
            self.assertIn('id="color-' + key + '"', self.page)
        self.assertIn("Custom design created in the Private Studio.", self.page)
        self.assertIn("!THEMES.some(t=>t.id===selected.id)", self.page)
        self.assertIn("p:p.palette", self.page)
        self.assertIn('id="custom-motif"', self.page)
        self.assertIn("motifs.includes(selected.motif)?selected.motif:'✨'", self.page)


if __name__ == "__main__":
    unittest.main()
