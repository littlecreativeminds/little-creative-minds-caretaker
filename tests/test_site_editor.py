import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from hub import site_editor


class SiteEditorSafetyTests(unittest.TestCase):
    def test_title_edit_is_limited_to_sixty_characters(self):
        self.assertTrue(site_editor._safe_seo_edit(
            "<title>Old title</title>",
            "<title>Clear new title</title>",
        ))
        self.assertFalse(site_editor._safe_seo_edit(
            "<title>Old title</title>",
            "<title>" + ("x" * 61) + "</title>",
        ))

    def test_description_edit_preserves_all_other_attributes_and_limit(self):
        old = '<meta name="description" content="Old" data-owner="keep">'
        good = '<meta name="description" content="New description" data-owner="keep">'
        bad = '<meta name="description" content="New description" data-owner="changed">'
        too_long = '<meta name="description" content="' + ("x" * 161) + '" data-owner="keep">'
        self.assertTrue(site_editor._safe_seo_edit(old, good))
        self.assertFalse(site_editor._safe_seo_edit(old, bad))
        self.assertFalse(site_editor._safe_seo_edit(old, too_long))

    def test_image_alt_edit_preserves_source_and_other_attributes(self):
        old = '<img src="art.jpg" alt="old" width="100">'
        good = '<img src="art.jpg" alt="A child painting" width="100">'
        changed_src = '<img src="other.jpg" alt="A child painting" width="100">'
        self.assertTrue(site_editor._safe_seo_edit(old, good))
        self.assertFalse(site_editor._safe_seo_edit(old, changed_src))

    def test_visible_copy_scripts_forms_and_arbitrary_tags_are_rejected(self):
        for old, new in [
            ("<p>Old copy</p>", "<p>New copy</p>"),
            ("<script>safe()</script>", "<script>unsafe()</script>"),
            ("<form><input></form>", "<form><input><button>Submit</button></form>"),
            ('<meta name="robots" content="index">', '<meta name="robots" content="noindex">'),
        ]:
            self.assertFalse(site_editor._safe_seo_edit(old, new))

    def test_apply_edits_accepts_only_unique_safe_metadata(self):
        html = "<html><head><title>Old</title></head><body><p>Keep me</p></body></html>"
        edits = [
            {"find": "<title>Old</title>", "replace": "<title>New title</title>", "reason": "Better title"},
            {"find": "<p>Keep me</p>", "replace": "<p>Changed copy</p>", "reason": "Unsafe copy"},
            {"find": "<p>missing</p>", "replace": "<p>missing</p>", "reason": "Not present"},
        ]
        result, applied, rejected = site_editor.apply_edits(html, edits)
        self.assertIn("<title>New title</title>", result)
        self.assertIn("<p>Keep me</p>", result)
        self.assertEqual(applied, ["Better title"])
        self.assertEqual(len(rejected), 2)

    def test_protected_and_noindex_pages_are_never_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pricing.html").write_text("<title>Pricing</title>", encoding="utf-8")
            (root / "about.html").write_text(
                '<meta name="robots" content="noindex"><title>About</title>',
                encoding="utf-8",
            )
            (root / "home.html").write_text("<title>Home</title>", encoding="utf-8")
            with patch.object(site_editor, "SITE_DIR", root), patch.dict(
                "os.environ", {"TARGET_PAGE": "pricing.html"}
            ):
                self.assertIsNone(site_editor.pick_page(list(root.glob("*.html"))))
            with patch.object(site_editor, "SITE_DIR", root), patch.dict(
                "os.environ", {"TARGET_PAGE": "about.html"}
            ):
                self.assertIsNone(site_editor.pick_page(list(root.glob("*.html"))))
            with patch.object(site_editor, "SITE_DIR", root), patch.dict(
                "os.environ", {"TARGET_PAGE": "home.html"}
            ):
                self.assertEqual(
                    site_editor.pick_page(list(root.glob("*.html"))).name,
                    "home.html",
                )


if __name__ == "__main__":
    unittest.main()
