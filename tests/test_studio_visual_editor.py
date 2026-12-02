import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT / "site" / "studio"


class StudioVisualEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.editor = (STUDIO / "visual-editor.html").read_text(encoding="utf-8")
        cls.index = (STUDIO / "index.html").read_text(encoding="utf-8")

    def test_editor_is_linked_from_private_studio(self):
        self.assertIn('href="/studio-preview/visual-editor.html"', self.index)
        self.assertIn("Visual Website Editor", self.index)

    def test_editor_requires_authenticated_active_studio_admin(self):
        self.assertIn("db.auth.getSession()", self.editor)
        self.assertIn("from('studio_admins')", self.editor)
        self.assertIn("is_active", self.editor)
        self.assertIn("master_admin", self.editor)
        self.assertIn("editor", self.editor)

    def test_preview_sandbox_does_not_enable_scripts(self):
        self.assertIn('sandbox="allow-same-origin"', self.editor)
        self.assertNotIn("allow-scripts", self.editor)

    def test_preview_removes_scripts_and_embedded_frames_but_preserves_disabled_forms(self):
        self.assertIn("script,iframe,object,embed", self.editor)
        self.assertIn("parsed.querySelectorAll('form').forEach", self.editor)
        self.assertIn("x.disabled=true", self.editor)
        self.assertIn("credentials:'same-origin'", self.editor)

    def test_editable_content_is_limited_to_safe_text_photo_and_section_targets(self):
        self.assertIn("SAFE_TAGS=new Set", self.editor)
        self.assertIn("['H1','H2','H3','H4','P','BLOCKQUOTE']", self.editor)
        self.assertIn("el.querySelector('form,input,select,textarea,button", self.editor)
        self.assertIn("nav,footer,header", self.editor)

    def test_private_photos_use_signed_urls_and_persist_object_paths(self):
        self.assertIn("from('studio-assets').list('shared'", self.editor)
        self.assertIn("createSignedUrl(path,300)", self.editor)
        self.assertIn("record(selected,'image',{path})", self.editor)

    def test_photo_alt_text_is_editable_and_persisted(self):
        self.assertIn('id="alt-text"', self.editor)
        self.assertIn("record(selected,'alt'", self.editor)
        self.assertIn("item.kind==='alt'", self.editor)

    def test_multiple_style_controls_merge_without_overwriting_each_other(self):
        self.assertIn("changes[existing].value={...changes[existing].value,...value}", self.editor)

    def test_saved_image_and_section_order_replay_are_allowlisted(self):
        self.assertIn("createSignedUrl(item.value.path,300)", self.editor)
        self.assertIn("['SECTION','ARTICLE'].includes(child.tagName)", self.editor)

    def test_preview_excludes_entire_generated_holiday_decoration_from_element_keys(self):
        self.assertIn("data-lcm-decoration", self.editor)
        self.assertIn('href="/studio-preview/"', self.editor)
        self.assertIn("location.href='/studio-preview/'", self.editor)
        self.assertIn("data-lcm-decoration", (ROOT / "site/assets/visual-content.js").read_text(encoding="utf-8"))
        self.assertIn("div:not(.xl):not(.xl *)", self.editor)
        self.assertIn("div:not(.xl):not(.xl *)", (ROOT / "site/assets/visual-content.js").read_text(encoding="utf-8"))

    def test_preview_section_reordering_preserves_other_siblings(self):
        self.assertIn("const slots=[...parent.children]", self.editor)
        self.assertIn("markers[index].replaceWith(child)", self.editor)
        self.assertNotIn("parent.append(child)", self.editor)

    def test_visual_edits_are_saved_as_private_drafts(self):
        self.assertIn("kind:'visual_editor_draft'", self.editor)
        self.assertIn("publish_state:'draft_only'", self.editor)
        self.assertIn("from('studio_content_versions').insert", self.editor)
        self.assertIn("status:'draft'", self.editor)
        self.assertIn("loadSavedDrafts", self.editor)

    def test_saved_visual_drafts_can_be_reopened(self):
        self.assertIn('id="saved-drafts"', self.editor)
        self.assertIn("Open this draft", self.editor)
        self.assertIn("loadPage(true)", self.editor)

    def test_visual_editor_has_audited_publishing_history_and_rollback_controls(self):
        self.assertIn('id="publish-history"', self.editor)
        self.assertIn("restore_public_site_visual_content", self.editor)
        self.assertIn("Restore the previous version", self.editor)

    def test_live_publishing_is_disabled_until_release_pipeline_is_ready(self):
        self.assertIn('id="publish" disabled', self.editor)
        self.assertIn("Publishing remains locked", self.editor)
        self.assertIn("backup, rollback and deployment pipeline", self.editor)


if __name__ == "__main__":
    unittest.main()
