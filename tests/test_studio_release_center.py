from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
RELEASE_CENTER = ROOT / "site" / "studio" / "release-center.html"
STUDIO_HOME = ROOT / "site" / "studio" / "index.html"


class StudioReleaseCenterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = RELEASE_CENTER.read_text(encoding="utf-8")
        cls.home = STUDIO_HOME.read_text(encoding="utf-8")

    def test_release_center_is_linked_from_the_private_dashboard(self):
        self.assertIn('href="/studio-preview/release-center.html"', self.home)
        self.assertIn('href="/studio-preview/release-center.html#backups"', self.home)
        self.assertIn('id="backups"', self.page)

    def test_live_publishing_and_full_site_backup_remain_disabled(self):
        self.assertIn('id="publish"', self.page)
        self.assertIn('id="full-backup"', self.page)
        self.assertIn('disabled title="Publishing remains locked', self.page)
        self.assertIn('disabled title="A verified live-site manifest', self.page)
        self.assertIn("Live publishing is intentionally locked.", self.page)
        self.assertIn("complete live-site snapshot and automatic release rollback: not yet verified", self.page.lower())
        self.assertIn("not a complete backup of the public website", self.page.lower())

    def test_page_requires_authenticated_active_studio_membership(self):
        self.assertIn("auth.getSession()", self.page)
        self.assertIn(".from('studio_admins')", self.page)
        self.assertIn(".eq('user_id',user.id)", self.page)
        self.assertIn("membership.data?.is_active", self.page)
        self.assertIn("['master_admin','editor']", self.page)
        self.assertNotIn("service_role", self.page.lower())

    def test_visual_restore_is_limited_to_a_single_page_overlay_and_confirmed(self):
        self.assertIn("restore_public_site_visual_content", self.page)
        self.assertIn("Restore this page version", self.page)
        self.assertIn("window.confirm('Restore the earlier visual-content settings for this page?", self.page)
        self.assertIn("These restore points cover only approved visual-content overlays", self.page)
        self.assertIn("not full website releases", self.page)

    def test_theme_restore_is_limited_to_theme_settings_and_confirmed(self):
        self.assertIn("set_public_site_theme_settings", self.page)
        self.assertIn("window.confirm('Restore the previous seasonal theme and its effect settings?", self.page)
        self.assertIn("Restore everyday theme only", self.page)
        self.assertIn("This button restores the everyday seasonal theme settings only.", self.page)
        self.assertIn("not a full website restore", self.page)

    def test_history_lists_are_read_only_except_for_explicit_restore_actions(self):
        for element_id in ("draft-history", "revision-history", "visual-history", "theme-history"):
            self.assertIn('id="' + element_id + '"', self.page)
        self.assertIn("studio_content_versions", self.page)
        self.assertIn("studio_draft_revisions", self.page)
        self.assertIn("public_site_visual_content_audit", self.page)
        self.assertIn("public_site_theme_audit", self.page)
        self.assertIn("eq('created_by',user.id)", self.page)

    def test_release_center_does_not_claim_a_successful_publish_or_full_restore(self):
        self.assertIn("It will not report success or change the live website.", self.page)
        self.assertIn("full website or undo separate page-content changes", self.page)
        self.assertNotIn("PUBLISH SUCCESSFUL", self.page)
        self.assertNotIn("Full website restored successfully", self.page)


if __name__ == "__main__":
    unittest.main()
