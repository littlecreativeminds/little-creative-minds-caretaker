import unittest
from unittest.mock import patch

import requests

from hub.website_context import (
    _PageParser,
    _config_value,
    _format_live_classes,
    _safe_url,
    fetch_public_website_context,
)


class WebsiteContextTests(unittest.TestCase):
    def test_only_allows_https_urls_on_official_domain(self):
        self.assertEqual(
            _safe_url("/classes/", "https://littlecreativemindsfl.com/"),
            "https://littlecreativemindsfl.com/classes/",
        )
        self.assertIsNone(_safe_url("http://littlecreativemindsfl.com/classes", "https://littlecreativemindsfl.com/"))
        self.assertIsNone(_safe_url("https://example.com/classes", "https://littlecreativemindsfl.com/"))
        self.assertIsNone(_safe_url("//evil.example/classes", "https://littlecreativemindsfl.com/"))

    def test_parser_keeps_page_content_and_links_but_skips_navigation_scripts_and_footer(self):
        parser = _PageParser()
        parser.feed("""
            <html><head><title>Current Classes</title><script>secret()</script></head>
            <body><nav>Navigation noise</nav><main><h1>Spring Art Class</h1>
            <p>Registration is open.</p><a href="/classes/">Classes</a></main>
            <footer>Old footer text</footer></body></html>
        """)
        title, text, links = parser.result()
        self.assertEqual(title, "Current Classes")
        self.assertIn("Spring Art Class", text)
        self.assertIn("Registration is open.", text)
        self.assertNotIn("Navigation noise", text)
        self.assertNotIn("secret()", text)
        self.assertNotIn("Old footer text", text)
        self.assertIn("/classes/", links)

    def test_reads_public_supabase_settings_from_site_config(self):
        source = '''
        window.LCM_CONFIG = {
            supabaseUrl: "https://project.supabase.co",
            supabaseAnonKey: "sb_publishable_example"
        };
        '''
        self.assertEqual(_config_value(source, "supabaseUrl"), "https://project.supabase.co")
        self.assertEqual(_config_value(source, "supabaseAnonKey"), "sb_publishable_example")

    def test_live_class_context_includes_actual_class_and_direct_registration_link(self):
        result = _format_live_classes([{
            "slug": "rainbow-art-day",
            "title": "Rainbow Art Day",
            "description": "A colorful art class.",
            "category": "Arts and Crafts",
            "date": "2026-12-10",
            "start_time": "10:00:00",
            "end_time": "11:30:00",
            "age_range": "4-8",
            "venue": "Community venue",
            "price": 20,
        }])
        self.assertIn("Rainbow Art Day", result)
        self.assertIn("2026-12-10", result)
        self.assertIn("register.html?slug=rainbow-art-day", result)
        self.assertIn("class.html?slug=rainbow-art-day", result)

    def test_empty_live_database_is_distinguished_from_database_unavailable(self):
        self.assertIn("successfully checked", _format_live_classes([]))
        self.assertIn("no published classes", _format_live_classes([]).lower())

    @patch("hub.website_context._fetch_live_classes")
    @patch("hub.website_context._fetch_page")
    def test_fetches_static_pricing_and_live_database_classes(self, fetch_page, fetch_classes):
        fetch_page.side_effect = [
            ("PAGE: Home\\nWelcome", []),
            ("PAGE: Classes\\nTemporary placeholder: no classes posted", []),
            ("PAGE: Pricing\\nSingle class $20; membership $70", []),
        ]
        fetch_classes.return_value = [{
            "slug": "rainbow-art-day",
            "title": "Rainbow Art Day",
            "date": "2026-12-10",
            "start_time": "10:00",
            "end_time": "11:30",
            "price": 20,
        }]
        result = fetch_public_website_context()
        self.assertIn("Rainbow Art Day", result)
        self.assertIn("register.html?slug=rainbow-art-day", result)
        self.assertIn("membership $70", result)
        self.assertEqual(fetch_page.call_count, 3)
        fetch_classes.assert_called_once()

    @patch("hub.website_context._fetch_live_classes", side_effect=requests.Timeout("timeout"))
    @patch("hub.website_context._fetch_page", return_value=("PAGE: Classes\\nNo classes posted right now", []))
    def test_database_failure_never_turns_static_placeholder_into_no_classes_claim(self, fetch_page, fetch_classes):
        result = fetch_public_website_context()
        self.assertIn("LIVE PUBLISHED CLASS DATABASE: UNAVAILABLE", result)
        self.assertIn("No classes posted right now", result)

    @patch("hub.website_context._fetch_live_classes", side_effect=requests.Timeout("timeout"))
    @patch("hub.website_context._fetch_page", side_effect=requests.Timeout("timeout"))
    def test_total_website_failure_returns_explicit_unavailable_context(self, fetch_page, fetch_classes):
        result = fetch_public_website_context()
        self.assertIn("LIVE PUBLISHED CLASS DATABASE: UNAVAILABLE", result)


if __name__ == "__main__":
    unittest.main()
