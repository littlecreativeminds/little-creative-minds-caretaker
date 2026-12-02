from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELP = ROOT / "site" / "studio" / "help.html"
STUDIO_HOME = ROOT / "site" / "studio" / "index.html"


class StudioHelpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = HELP.read_text(encoding="utf-8")
        cls.home = STUDIO_HOME.read_text(encoding="utf-8")

    def test_help_page_is_private_and_linked_from_dashboard(self):
        self.assertIn('content="noindex,nofollow,noarchive"', self.page)
        self.assertIn('href="/studio-preview/help.html"', self.home)
        self.assertIn('HELP & GUIDANCE', self.page)
        self.assertIn('href="/studio-preview/"', self.page)

    def test_help_page_requires_authenticated_studio_membership(self):
        self.assertIn("auth.getSession()", self.page)
        self.assertIn(".from('studio_admins')", self.page)
        self.assertIn(".eq('user_id',user.id)", self.page)
        self.assertIn("membership.data?.is_active", self.page)
        self.assertIn("['master_admin','editor']", self.page)

    def test_help_page_covers_every_major_studio_tool(self):
        for label in ("Project Genius", "Holiday & Seasonal Themes", "Customize selected theme", "Photo Studio",
                      "Visual Website Editor", "My Saved Designs", "Publish & Restore"):
            self.assertIn(label, self.page)
        for route in ("project-genius.html", "themes.html", "photo-studio.html",
                      "visual-editor.html", "release-center.html"):
            self.assertIn(route, self.page)

    def test_help_page_is_explicit_about_release_and_backup_limits(self):
        self.assertIn("Live publishing and full website restore are currently disabled.", self.page)
        self.assertIn("not 14 full cloned websites", self.page)
        self.assertIn("not a complete backup", self.page.lower())
        self.assertIn("full-site restore are not ready yet", self.page.lower())

    def test_help_page_includes_family_privacy_and_recovery_guidance(self):
        self.assertIn("children's full names", self.page)
        self.assertIn("Do not paste customer lists", self.page)
        self.assertIn("Forgot password?", self.page)
        self.assertIn("contact the site owner", self.page)


if __name__ == "__main__":
    unittest.main()
