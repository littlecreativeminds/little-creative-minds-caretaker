import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from email.message import EmailMessage

from hub.email_agent import body_text, build_reply, should_skip
from hub.llm import parse_json
from hub.site_editor import apply_edits, structure_signature, _safe_seo_edit, pick_page


class EmailSafetyTests(unittest.TestCase):
    def test_skips_automated_sender(self):
        msg = EmailMessage()
        msg["From"] = "mailer-daemon@example.com"
        self.assertTrue(should_skip(msg))

    def test_skips_list_mail(self):
        msg = EmailMessage()
        msg["From"] = "parent@example.com"
        msg["List-Id"] = "announcements.example.com"
        self.assertTrue(should_skip(msg))

    def test_extracts_plain_text_body(self):
        msg = EmailMessage()
        msg.set_content("Hello, I have a question.")
        self.assertIn("Hello, I have a question.", body_text(msg))

    def test_reply_uses_reply_to_and_thread_headers(self):
        original = EmailMessage()
        original["From"] = "Parent <parent@example.com>"
        original["Reply-To"] = "reply@example.com"
        original["Subject"] = "Class question"
        original["Message-ID"] = "<original@example.com>"
        reply = build_reply(original, "Thanks for reaching out.")
        self.assertEqual(reply["To"], "reply@example.com")
        self.assertEqual(reply["Subject"], "Re: Class question")
        self.assertEqual(reply["In-Reply-To"], "<original@example.com>")

    def test_parses_json_from_model(self):
        result = parse_json('{"category":"hours","escalate":false,"reply":"We are open."}')
        self.assertEqual(result["category"], "hours")
        self.assertFalse(result["escalate"])

    def test_parses_json_inside_markdown_fence(self):
        result = parse_json('Here is the result:\n```json\n{"category":"hours"}\n```')
        self.assertEqual(result["category"], "hours")

    def test_rejects_non_object_json(self):
        with self.assertRaises(ValueError):
            parse_json('[{"category":"hours"}]')


class SiteEditorSafetyTests(unittest.TestCase):
    def test_applies_unique_safe_edit(self):
        source = "<html><head><title>Old</title></head><body>Hello</body></html>"
        updated, applied, rejected = apply_edits(source, [
            {"find": "<title>Old</title>", "replace": "<title>New</title>", "reason": "title"}
        ])
        self.assertIn("<title>New</title>", updated)
        self.assertEqual(applied, ["title"])
        self.assertEqual(rejected, [])

    def test_rejects_non_unique_find(self):
        source = "<p>Same</p><p>Same</p>"
        updated, applied, rejected = apply_edits(source, [
            {"find": "<p>Same</p>", "replace": "<p>Changed</p>", "reason": "duplicate"}
        ])
        self.assertEqual(updated, source)
        self.assertEqual(applied, [])
        self.assertEqual(rejected[0][1], "text not found exactly once")

    def test_rejects_form_changes(self):
        source = '<form id="register"><input name="email"></form>'
        updated, applied, rejected = apply_edits(source, [
            {"find": '<input name="email">', "replace": '<input name="phone">', "reason": "form"}
        ])
        self.assertEqual(updated, source)
        self.assertEqual(applied, [])
        self.assertEqual(rejected[0][1], "would alter a form or script")

    def test_structure_signature_tracks_scripts(self):
        before = structure_signature("<script>safe()</script>")
        after = structure_signature("<script>changed()</script>")
        self.assertNotEqual(before, after)

    def test_allows_only_existing_description_metadata_changes(self):
        old = '<meta name="description" content="Old description">'
        new = '<meta name="description" content="A clearer description">'
        self.assertTrue(_safe_seo_edit(old, new))

    def test_rejects_visible_copy_and_registration_changes(self):
        self.assertFalse(_safe_seo_edit("<p>Welcome</p>", "<p>New sales copy</p>"))
        self.assertFalse(_safe_seo_edit('<meta name="robots" content="index">', '<meta name="robots" content="noindex">'))

    def test_protected_manual_target_does_not_fall_back_to_another_page(self):
        from unittest.mock import patch
        from hub.site_editor import pick_page
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            safe = root / "index.html"
            protected = root / "pricing.html"
            safe.write_text("<title>Home</title>", encoding="utf-8")
            protected.write_text("<title>Pricing</title>", encoding="utf-8")
            with patch("hub.site_editor.SITE_DIR", root), patch.dict("os.environ", {"TARGET_PAGE": "pricing.html"}):
                self.assertIsNone(pick_page([safe, protected]))

    def test_rejects_image_source_or_other_attribute_changes(self):
        old = '<img src="photo.webp" alt="Old">'
        changed_src = '<img src="different.webp" alt="New">'
        self.assertFalse(_safe_seo_edit(old, changed_src))

    def test_rejects_title_attribute_changes_and_overlong_title(self):
        self.assertFalse(_safe_seo_edit('<title>Old</title>', '<title data-x="1">New</title>'))
        self.assertFalse(_safe_seo_edit('<title>Old</title>', '<title>' + ('x' * 61) + '</title>'))

    def test_rejects_overlong_description_and_alt(self):
        self.assertFalse(_safe_seo_edit('<meta name="description" content="Old">', '<meta name="description" content="' + ('x' * 161) + '">'))
        self.assertFalse(_safe_seo_edit('<img src="photo.webp" alt="Old">', '<img src="photo.webp" alt="' + ('x' * 126) + '">'))

    def test_compound_protected_pages_cannot_be_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            protected = root / "registration-form.html"
            safe = root / "about-us.html"
            protected.write_text("<title>Registration</title>", encoding="utf-8")
            safe.write_text("<title>About</title>", encoding="utf-8")
            with patch("hub.site_editor.SITE_DIR", root), patch.dict("os.environ", {"TARGET_PAGE": "registration-form.html"}):
                self.assertIsNone(pick_page([protected, safe]))

    def test_noindex_and_404_pages_are_never_selected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            hidden = root / "what-to-expect.html"
            missing = root / "404.html"
            safe = root / "about-us.html"
            hidden.write_text('<meta name="robots" content="noindex, follow"><title>Hidden</title>', encoding="utf-8")
            missing.write_text("<title>Not found</title>", encoding="utf-8")
            safe.write_text("<title>About</title>", encoding="utf-8")
            with patch("hub.site_editor.SITE_DIR", root), patch.dict("os.environ", {"TARGET_PAGE": "what-to-expect.html"}):
                self.assertIsNone(pick_page([hidden, missing, safe]))


if __name__ == "__main__":
    unittest.main()
