import unittest
from unittest.mock import Mock, patch

from hub.website_context import _PageParser, _safe_url, fetch_public_website_context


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

    @patch("hub.website_context.requests.get")
    def test_fetches_homepage_and_relevant_same_domain_class_page(self, get):
        home = Mock()
        home.headers = {"Content-Type": "text/html"}
        home.text = '<html><body><h1>Little Creative Minds</h1><a href="/classes/">Classes</a><a href="https://example.com/classes">bad</a></body></html>'
        home.raise_for_status.return_value = None

        classes = Mock()
        classes.headers = {"Content-Type": "text/html"}
        classes.text = '<html><body><h1>Current Art Classes</h1><p>Watercolor workshop registration.</p></body></html>'
        classes.raise_for_status.return_value = None
        get.side_effect = [home, classes]

        result = fetch_public_website_context()
        self.assertIn("Little Creative Minds", result)
        self.assertIn("Current Art Classes", result)
        self.assertIn("Watercolor workshop registration", result)
        self.assertEqual(get.call_count, 2)

    @patch("hub.website_context.requests.get")
    def test_website_failure_returns_empty_context_without_crashing(self, get):
        import requests
        get.side_effect = requests.Timeout("timeout")
        self.assertEqual(fetch_public_website_context(), "")


if __name__ == "__main__":
    unittest.main()
