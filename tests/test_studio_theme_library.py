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

    def test_all_fourteen_theme_ids_are_present_once(self):
        ids = re.findall(r"\{id:'([a-z0-9-]+)',name:", self.page)
        self.assertEqual(len(ids), 14)
        self.assertEqual(len(set(ids)), 14)
        self.assertIn("valentines-day", ids)
        self.assertIn("st-patricks-day", ids)
        self.assertIn("fourth-of-july", ids)
        self.assertIn("new-years", ids)

    def test_palette_values_are_hex_colors(self):
        theme_catalog = self.page.split("const THEMES=[", 1)[1].split("];", 1)[0]
        palette_objects = re.findall(r"p:\{([^}]+)\}", theme_catalog)
        self.assertEqual(len(palette_objects), 14)
        palette_values = []
        for palette in palette_objects:
            palette_values.extend(re.findall(r"(?:pink|purple|turq|yellow|coral|lpink|white|ink):'([^']+)'", palette))
        self.assertEqual(len(palette_values), 14 * 8)
        self.assertTrue(all(re.fullmatch(r"#[0-9A-Fa-f]{6}", value) for value in palette_values))

    def test_theme_drafts_use_existing_private_version_table(self):
        self.assertIn("from('studio_content_versions').insert", self.page)
        self.assertIn("created_by:user.id", self.page)
        self.assertIn("status:'draft'", self.page)
        self.assertIn("activation_status:'draft_only'", self.page)

    def test_preview_is_sandboxed_without_script_execution(self):
        self.assertRegex(self.page, r'<iframe[^>]*sandbox="allow-same-origin"')
        self.assertNotRegex(self.page, r'<iframe[^>]*sandbox="[^"]*allow-scripts')

    def test_saved_theme_preview_uses_validated_palette_not_untrusted_saved_object(self):
        self.assertIn("if(selected){let style=f.contentDocument.createElement('style')", self.page)
        self.assertIn("style.textContent=themeCss(selected)", self.page)
        self.assertIn("/^#[0-9A-Fa-f]{6}$/.test(v)", self.page)

    def test_live_activation_is_guarded_until_production_services_are_available(self):
        self.assertIn("Live activation and one-tap restoration remain unavailable", self.page)
        self.assertIn("activation service has not been installed yet", self.page)
        self.assertIn("activate.disabled=true", self.page)
        self.assertIn("restore.disabled=true", self.page)

    def test_theme_library_is_linked_from_private_studio(self):
        self.assertIn('href="/studio/themes.html">Holiday themes</a>', self.index)



    def test_public_theme_migration_exposes_only_a_safe_theme_getter(self):
        migration = (ROOT / "supabase" / "migrations" / "20261201220000_public_seasonal_theme_activation.sql").read_text(encoding="utf-8")
        self.assertIn("create or replace function public.get_public_site_theme()", migration)
        self.assertIn("grant execute on function public.get_public_site_theme() to anon, authenticated", migration)
        self.assertIn("public.is_studio_admin()", migration)
        self.assertIn("create table if not exists public.public_site_theme_audit", migration)
        self.assertIn("revoke all on function public.set_public_site_theme(text) from public", migration)
        self.assertNotIn("grant select on public.public_site_theme_state to anon", migration)

    def test_public_loader_fails_closed_and_only_uses_allowlisted_visual_palettes(self):
        loader = (ROOT / "site" / "assets" / "seasonal-theme.js").read_text(encoding="utf-8")
        self.assertIn("get_public_site_theme", loader)
        self.assertIn("Object.prototype.hasOwnProperty.call(themes, id)", loader)
        self.assertIn("Fail closed to the protected everyday design", loader)
        self.assertIn("credentials: 'omit'", loader)
        self.assertIn("apikey': key", loader)
        self.assertNotIn("Authorization': 'Bearer ' + key", loader)
        self.assertNotIn("checkout", loader.lower())

    def test_every_public_page_loads_visual_theme_and_private_studio_does_not(self):
        public_pages = list((ROOT / "site").glob("*.html"))
        self.assertGreaterEqual(len(public_pages), 15)
        for page in public_pages:
            self.assertIn("/assets/seasonal-theme.js", page.read_text(encoding="utf-8"), page.name)
        studio_page = (STUDIO / "themes.html").read_text(encoding="utf-8")
        self.assertNotIn('/assets/seasonal-theme.js', studio_page)

    def test_studio_activation_controls_use_guarded_rpc_and_everyday_restore(self):
        self.assertIn("get_public_site_theme", self.page)
        self.assertIn("set_public_site_theme", self.page)
        self.assertIn("Restore everyday website", self.page)
        self.assertIn("activate.disabled=true", self.page)
        self.assertIn("activation service has not been installed yet", self.page)
        self.assertIn("public_site_theme_audit", self.page)
        self.assertIn("Recent live theme changes", self.page)


    def test_seasonal_deploy_workflow_is_manual_dry_run_and_host_verified(self):
        workflow = (ROOT / ".github" / "workflows" / "seasonal-theme-deploy.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("default: true", workflow)
        self.assertIn("confirm_database_migration_applied", workflow)
        self.assertIn("ssh-keygen -F ssh.cdix206me.service.one", workflow)
        self.assertIn("-oStrictHostKeyChecking=yes", workflow)
        self.assertIn("SFTP_KNOWN_HOSTS", workflow)
        self.assertNotRegex(workflow, r"(?im)^\s*(?:rm|remove|delete)\b")
        self.assertIn("put site/assets/seasonal-theme.js assets/seasonal-theme.js", workflow)


    def test_studio_and_public_loader_theme_palettes_stay_in_sync(self):
        loader = (ROOT / "site" / "assets" / "seasonal-theme.js").read_text(encoding="utf-8")
        theme_ids = re.findall(r"\{id:'([a-z0-9-]+)',name:", self.page)
        for theme_id in theme_ids:
            self.assertIn(theme_id, loader)
        theme_catalog = self.page.split("const THEMES=[", 1)[1].split("];", 1)[0]
        palette_objects = re.findall(r"p:\{([^}]+)\}", theme_catalog)
        studio_colors = set()
        for palette in palette_objects:
            studio_colors.update(re.findall(r"(?:pink|purple|turq|yellow|coral|lpink|white|ink):'([^']+)'", palette))
        public_colors = set(re.findall(r"#[0-9A-Fa-f]{6}", loader))
        self.assertEqual(studio_colors, public_colors)


    def test_custom_theme_builder_saves_private_palettes_but_cannot_bypass_activation_allowlist(self):
        self.assertIn('id="custom-name"', self.page)
        self.assertIn('id="start-custom"', self.page)
        for key in ("pink", "purple", "turq", "yellow", "coral", "lpink", "white", "ink"):
            self.assertIn('id="color-' + key + '"', self.page)
        self.assertIn("Custom design created in the Private Studio.", self.page)
        self.assertIn("!THEMES.some(t=>t.id===selected.id)", self.page)
        self.assertIn("p:p.palette", self.page)
        self.assertIn('id="custom-motif"', self.page)
        self.assertIn("motifs.includes(selected.motif)?selected.motif:'✨'", self.page)
        self.assertIn("/^#[0-9A-Fa-f]{6}$/.test(v)", self.page)

if __name__ == "__main__":
    unittest.main()
