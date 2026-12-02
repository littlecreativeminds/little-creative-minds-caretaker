from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROJECT_GENIUS = ROOT / "site" / "studio" / "project-genius.html"
STUDIO_HOME = ROOT / "site" / "studio" / "index.html"
AI_FUNCTION = ROOT / "supabase" / "functions" / "studio-design-assistant" / "index.ts"


class StudioProjectGeniusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PROJECT_GENIUS.read_text(encoding="utf-8")
        cls.home = STUDIO_HOME.read_text(encoding="utf-8")
        cls.ai = AI_FUNCTION.read_text(encoding="utf-8")

    def test_dashboard_has_all_ten_requested_destinations(self):
        self.assertEqual(len(re.findall(r'class="studio-launch"', self.home)), 10)
        for label in ("Visual Website Editor", "Holiday & Seasonal Themes", "Photo Studio",
                      "AI Design Assistant", "Project Genius", "Website Preview",
                      "My Saved Designs", "Publish & Restore", "Backups & Version History",
                      "Help & Guidance"):
            self.assertIn(label, self.home)

    def test_project_genius_is_a_separate_private_studio_page(self):
        self.assertIn('href="/studio-preview/project-genius.html"', self.home)
        self.assertIn('href="/studio-preview/"', self.page)
        self.assertIn('content="noindex,nofollow,noarchive"', self.page)
        self.assertIn("Project Genius saves private drafts only", self.page)

    def test_project_genius_checks_authenticated_active_studio_membership(self):
        self.assertIn("auth.getSession()", self.page)
        self.assertIn(".from('studio_admins')", self.page)
        self.assertIn(".eq('user_id',user.id)", self.page)
        self.assertIn("membership.data?.is_active", self.page)
        self.assertIn("['master_admin','editor']", self.page)
        self.assertIn("String(membership.data.email).toLowerCase()", self.page)
        self.assertNotIn("service_role", self.page.lower())

    def test_project_genius_uses_the_real_secure_studio_ai_function(self):
        self.assertIn("functions.invoke('studio-design-assistant'", self.page)
        for field in ("page:", "change_type:", "request,", "season:", "color_palette:",
                      "mood:", "layout:", "font_style:", "photo_placement:", "notes:",
                      "conversation:"):
            self.assertIn(field, self.page)
        self.assertIn("verify_jwt = true", (ROOT / "supabase" / "config.toml").read_text(encoding="utf-8"))
        self.assertIn("saved: false, published: false", self.ai)
        self.assertNotIn("functions.invoke('project-genius'", self.page)

    def test_project_types_map_to_ai_allowlisted_pages(self):
        for label in ("Homepage", "About us", "Classes page (page content only)",
                      "Project gallery", "Art Kits information (checkout protected)",
                      "FAQs", "Contact page", "What to expect", "Make-at-home projects",
                      "Drawing activities", "Announcement or banner", "Other"):
            self.assertIn(label, self.page)
            self.assertIn('"' + label + '"', self.ai)
        for project_type in ("seasonal_campaign", "class_promotion", "landing_page",
                             "art_kit_promotion", "special_event"):
            self.assertIn(project_type, self.page)

    def test_project_previews_use_actual_site_pages_in_a_scriptless_sandbox(self):
        self.assertIn('id="project-preview"', self.page)
        self.assertIn('sandbox="allow-same-origin"', self.page)
        self.assertNotRegex(self.page, r'<iframe[^>]*allow-scripts')
        self.assertIn("PAGE_PATHS", self.page)
        self.assertIn("frame.src=path", self.page)
        self.assertIn("doc.querySelectorAll('a').forEach(a=>a.removeAttribute('href'))", self.page)
        self.assertIn("doc.querySelectorAll('form,button,input,select,textarea')", self.page)
        self.assertIn("heading.textContent=currentProposal.headline", self.page)
        self.assertIn("intro.textContent=currentProposal.suggested_copy", self.page)
        self.assertIn("PRIVATE PROJECT PREVIEW · NOT PUBLISHED", self.page)

    def test_seasonal_designs_are_applied_through_shared_preview_renderer(self):
        self.assertIn('src="/studio-preview/seasonal-theme.js" data-preview-only="true"', self.page)
        self.assertIn("window.LCMSeasonalTheme?.applyToDocument", self.page)
        self.assertIn("DEFAULT_EFFECTS", self.page)

    def test_project_saves_are_private_append_only_versions(self):
        self.assertIn("from('studio_content_versions').insert", self.page)
        self.assertIn("created_by:user.id", self.page)
        self.assertIn("status:'draft'", self.page)
        self.assertIn("kind:'studio_project_genius'", self.page)
        self.assertIn("project_key:currentProjectKey", self.page)
        self.assertIn("revision_number:revisionNumber", self.page)
        self.assertIn("published:false", self.page)
        self.assertIn("activation_status:'draft_only'", self.page)
        self.assertIn("Earlier versions remain available.", self.page)
        self.assertIn("eq('created_by',user.id)", self.page)

    def test_project_proposal_is_rendered_as_text_not_untrusted_html(self):
        self.assertIn("p.textContent=value||'Not provided'", self.page)
        self.assertIn("strong.textContent=row.title||'Untitled project'", self.page)
        self.assertIn("small.textContent='Version '", self.page)
        self.assertNotIn("innerHTML", self.page)

    def test_followup_refinement_is_limited_to_recent_conversation(self):
        self.assertIn('id="followup"', self.page)
        self.assertIn("conversation.push({role:'user',text:userMessage})", self.page)
        self.assertIn("conversation.push({role:'assistant',text:JSON.stringify(currentProposal)})", self.page)
        self.assertIn("conversation:conversation.slice(-4)", self.page)
        self.assertIn("conversation.slice(-4)", self.ai)

    def test_dashboard_help_and_project_page_use_preview_destination(self):
        self.assertIn('id="studio-help"', self.home)
        self.assertIn('href="/studio-preview/project-genius.html"', self.home)
        self.assertIn("location.replace('/studio-preview/')", self.page)


if __name__ == "__main__":
    unittest.main()
