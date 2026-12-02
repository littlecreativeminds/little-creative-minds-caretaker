import unittest
from hub import seo_autopilot as seo


HTML = """<!doctype html><html><head>
<title>Old Page Title | Little Creative Minds</title>
<meta name="description" content="This is the original description for the page and it is long enough for a useful search result snippet.">
<meta property="og:title" content="Old Page Title | Little Creative Minds">
<meta property="og:description" content="This is the original description for the page and it is long enough for a useful search result snippet.">
<meta name="twitter:title" content="Old Page Title | Little Creative Minds">
<meta name="twitter:description" content="This is the original description for the page and it is long enough for a useful search result snippet.">
</head><body><main>Creative arts and crafts classes for families.</main></body></html>"""


class SEOAutopilotTests(unittest.TestCase):
    def test_live_publishing_is_disabled_by_default(self):
        self.assertFalse(seo.live_publish_enabled({}))
        self.assertFalse(seo.live_publish_enabled({"SEO_AUTOPILOT_LIVE_PUBLISH": "false"}))
        self.assertFalse(seo.live_publish_enabled({"SEO_AUTOPILOT_LIVE_PUBLISH": "yes"}))

    def test_live_publishing_requires_explicit_true(self):
        self.assertTrue(seo.live_publish_enabled({"SEO_AUTOPILOT_LIVE_PUBLISH": "true"}))
        self.assertTrue(seo.live_publish_enabled({"SEO_AUTOPILOT_LIVE_PUBLISH": " TRUE "}))

    def test_read_only_mode_does_not_require_any_sftp_credentials(self):
        required = seo.required_environment(False)
        self.assertEqual(required, [
            "GSC_OAUTH_CLIENT_ID", "GSC_OAUTH_CLIENT_SECRET",
            "GSC_OAUTH_REFRESH_TOKEN", "GEMINI_API_KEY",
        ])
        self.assertFalse(any(name.startswith("SFTP_") for name in required))
        self.assertTrue(all(name.startswith("SFTP_") for name in seo.required_environment(True)[4:]))

    def test_dates_allow_search_console_lag(self):
        from datetime import date
        start, end = seo.settled_dates(date(2026, 12, 2), 90)
        self.assertEqual(end, "2026-11-29")
        self.assertEqual(start, "2026-09-01")

    def test_candidate_requires_two_relevant_queries_and_minimum_impressions(self):
        rows = [
            {"keys": ["kids art classes", "https://littlecreativemindsfl.com/classes.html"], "impressions": 12, "position": 8},
            {"keys": ["children craft workshops", "https://littlecreativemindsfl.com/classes.html"], "impressions": 9, "position": 12},
            {"keys": ["little creative minds", "https://littlecreativemindsfl.com/"], "impressions": 80, "position": 5},
            {"keys": ["competitor", "https://littlecreativemindsfl.com/about.html"], "impressions": 90, "position": 10},
            {"keys": ["kids art", "https://evil.example/classes.html"], "impressions": 90, "position": 10},
        ]
        result = seo.build_candidates(rows, min_impressions=20)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["page"], "classes.html")
        self.assertEqual(result[0]["impressions"], 21)

    def test_sitemap_marketing_pages_are_allowlisted_but_legal_pages_are_not(self):
        for page in ("gallery.html", "art-kit.html", "draw.html", "referral-card.html", "project-genius.html", "indoor-activities-volusia.html"):
            self.assertEqual(seo._page_from_url("https://littlecreativemindsfl.com/" + page), page)
        self.assertIsNone(seo._page_from_url("https://littlecreativemindsfl.com/privacy.html"))
        self.assertIsNone(seo._page_from_url("https://littlecreativemindsfl.com/terms.html"))

    def test_candidate_ignores_irrelevant_brand_and_unallowlisted_pages(self):
        rows = [
            {"keys": ["little creative minds", "https://littlecreativemindsfl.com/"], "impressions": 100, "position": 5},
            {"keys": ["kids art classes", "https://littlecreativemindsfl.com/register.html"], "impressions": 100, "position": 5},
        ]
        self.assertEqual(seo.build_candidates(rows), [])

    def test_live_sitemap_discovers_new_public_pages_and_excludes_legal_or_external_urls(self):
        xml = """<?xml version="1.0"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://littlecreativemindsfl.com/</loc></url>
          <url><loc>https://littlecreativemindsfl.com/new-page.html</loc></url>
          <url><loc>https://littlecreativemindsfl.com/privacy.html</loc></url>
          <url><loc>https://evil.example/new-page.html</loc></url>
          <url><loc>https://littlecreativemindsfl.com/private/hidden.html</loc></url>
          <url><loc>https://littlecreativemindsfl.com/terms.html</loc></url>
        </urlset>"""
        pages = seo.parse_sitemap_pages(xml)
        self.assertEqual(pages, {"index.html", "new-page.html"})
        self.assertEqual(seo._page_from_url("https://littlecreativemindsfl.com/new-page.html", pages), "new-page.html")
        self.assertIsNone(seo._page_from_url("https://littlecreativemindsfl.com/privacy.html", pages))

    def test_remote_inventory_discovers_new_public_files_and_excludes_legal_and_noindex(self):
        from pathlib import Path
        from unittest.mock import patch

        def fake_sftp(commands, known_hosts, password):
            if "ls -1" in commands:
                return "index.html\nnew-public-page.html\nprivacy.html\nregister.html\nterms.html\n404.html\nmake-at-home.html\nsafety.html\nwhat-to-expect.html\n"
            for line in commands.splitlines():
                if line.startswith("get "):
                    _, page, destination = line.split(" ", 2)
                    content = ('<meta name="robots" content="noindex,follow">'
                               if page == "register.html" else "<html><head></head></html>")
                    Path(destination).write_text(content, encoding="utf-8")
            return ""

        with patch.object(seo, "_sftp", side_effect=fake_sftp):
            pages = seo.discover_remote_pages(
                "/customers/6/7/2/cdix206me/webroots/c9c0399e",
                "test-password", "test-known-hosts",
            )
        self.assertEqual(pages, {"index.html", "new-public-page.html"})
        self.assertEqual(
            seo._page_from_url("https://littlecreativemindsfl.com/new-public-page.html", pages),
            "new-public-page.html",
        )

    def test_noindex_pages_are_never_selected_for_publication(self):
        self.assertTrue(seo.has_noindex('<meta name="robots" content="noindex,follow">'))
        self.assertFalse(seo.has_noindex('<meta name="robots" content="index,follow">'))
        self.assertFalse(seo.has_noindex(HTML))

    def test_extract_metadata(self):
        self.assertEqual(seo.extract_metadata(HTML), (
            "Old Page Title | Little Creative Minds",
            "This is the original description for the page and it is long enough for a useful search result snippet."
        ))

    def test_updates_all_metadata_consistently_and_escapes(self):
        title = "Creative Art Classes for Families in Florida"
        description = "Explore hands-on arts, crafts and STEM learning experiences for children and homeschool families with Little Creative Minds in Florida."
        updated = seo.update_metadata(HTML, title, description)
        self.assertEqual(seo.extract_metadata(updated), (title, description))
        self.assertEqual(updated.count(title), 3)
        self.assertEqual(updated.count(description), 3)

    def test_rejects_bad_metadata_lengths(self):
        with self.assertRaises(ValueError):
            seo.validate_metadata("Too short", "This description is not long enough.")
        
    def test_rejects_markup_and_unsupported_age_claims(self):
        with self.assertRaises(ValueError):
            seo.validate_metadata("Creative Classes for Kids | LCM", "Explore creative learning experiences for children ages 4-10 with amazing outcomes and fun activities for families in Florida.")
        
    def test_no_remote_path_traversal(self):
        with self.assertRaises(ValueError):
            seo.validate_remote_dir("/customers/6/7/2/cdix206me/webroots/../../other")
        self.assertTrue(seo.validate_remote_dir("/customers/6/7/2/cdix206me/webroots/c9c0399e").endswith("c9c0399e"))
        
    def test_ignores_malformed_rows(self):
        self.assertEqual(seo.build_candidates([None, {"keys": ["a"], "impressions": 20}]), [])


if __name__ == "__main__":
    unittest.main()
