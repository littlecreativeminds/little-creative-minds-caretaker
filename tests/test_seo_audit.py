import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from caretaker.seo_audit import Parser, audit_page, local_target


class SEOAuditTests(unittest.TestCase):
    def test_parser_reads_metadata(self):
        p = Parser()
        p.feed('<title>Home</title><meta name="description" content="A useful description"><h1>Welcome</h1>')
        self.assertEqual(" ".join(p.title), "Home")
        self.assertEqual(p.description, "A useful description")
        self.assertEqual(p.h1, 1)

    def test_flags_missing_metadata_alt_and_broken_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            page = root / "index.html"
            page.write_text('<img src="x.png"><a href="missing.html">broken</a>', encoding="utf-8")
            with patch("caretaker.seo_audit.SITE_DIR", root):
                codes = {x["code"] for x in audit_page(page)}
            self.assertTrue({"missing_title", "missing_description", "missing_h1", "missing_alt", "broken_internal_link"} <= codes)

    def test_empty_alt_is_not_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            page = root / "index.html"
            page.write_text('<title>Home</title><meta name="description" content="A long enough description for this page"><h1>Home</h1><img src="decorative.svg" alt="">', encoding="utf-8")
            with patch("caretaker.seo_audit.SITE_DIR", root):
                codes = {x["code"] for x in audit_page(page)}
            self.assertNotIn("missing_alt", codes)

    def test_intentionally_draft_pages_keep_noindex_without_audit_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            for name in ("safety.html", "what-to-expect.html"):
                page = root / name
                page.write_text('<title>Draft</title><meta name="description" content="Draft page description"><meta name="robots" content="noindex, follow"><h1>Draft</h1>', encoding="utf-8")
                with patch("caretaker.seo_audit.SITE_DIR", root):
                    codes = {x["code"] for x in audit_page(page)}
                self.assertNotIn("noindex", codes)

    def test_nofollow_owner_link_is_not_flagged_as_broken_seo_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            page = root / "index.html"
            page.write_text('<title>Home</title><meta name="description" content="A useful home page description"><h1>Home</h1><a href="admin.html" rel="nofollow">Owner login</a>', encoding="utf-8")
            with patch("caretaker.seo_audit.SITE_DIR", root):
                codes = {x["code"] for x in audit_page(page)}
            self.assertNotIn("broken_internal_link", codes)

    def test_sms_links_are_not_treated_as_local_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            page = root / "index.html"
            page.write_text('<title>Home</title><meta name="description" content="A useful home page description"><h1>Home</h1><a href="sms:+13862870662">Text us</a>', encoding="utf-8")
            with patch("caretaker.seo_audit.SITE_DIR", root):
                codes = {x["code"] for x in audit_page(page)}
            self.assertNotIn("broken_internal_link", codes)

    def test_link_cannot_escape_site_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "site"
            root.mkdir()
            page = root / "index.html"
            with patch("caretaker.seo_audit.SITE_DIR", root):
                self.assertIsNone(local_target(page, "../../outside.html"))


if __name__ == "__main__":
    unittest.main()
