import unittest
from urllib.request import Request

from caretaker.monitor import (
    ApprovedDomainRedirectHandler,
    UnsafeRedirectError,
    fetch,
    is_approved_https_url,
    same_site,
)


class CaretakerRedirectSafetyTests(unittest.TestCase):
    def test_approved_https_hosts_are_allowed(self):
        self.assertTrue(is_approved_https_url("https://littlecreativemindsfl.com/"))
        self.assertTrue(is_approved_https_url("https://www.littlecreativemindsfl.com/page"))

    def test_unapproved_schemes_hosts_ports_and_credentials_are_rejected(self):
        for url in (
            "http://littlecreativemindsfl.com/",
            "https://example.com/",
            "https://littlecreativemindsfl.com:8443/",
            "https://user@littlecreativemindsfl.com/",
            "https://littlecreativemindsfl.com:invalid/",
        ):
            with self.subTest(url=url):
                self.assertFalse(is_approved_https_url(url))

    def test_same_site_requires_approved_https_url(self):
        self.assertTrue(same_site("https://littlecreativemindsfl.com/classes.html"))
        self.assertFalse(same_site("http://littlecreativemindsfl.com/classes.html"))
        self.assertFalse(same_site("https://example.com/"))

    def test_approved_https_redirect_is_allowed(self):
        handler = ApprovedDomainRedirectHandler()
        redirected = handler.redirect_request(
            Request("https://littlecreativemindsfl.com/"),
            None,
            302,
            "Found",
            {},
            "https://www.littlecreativemindsfl.com/next",
        )
        self.assertEqual(
            redirected.full_url,
            "https://www.littlecreativemindsfl.com/next",
        )

    def test_external_or_downgrade_redirect_is_blocked_before_following(self):
        handler = ApprovedDomainRedirectHandler()
        for target in (
            "https://example.com/",
            "http://littlecreativemindsfl.com/",
            "https://littlecreativemindsfl.com:8443/",
        ):
            with self.subTest(target=target):
                with self.assertRaises(UnsafeRedirectError):
                    handler.redirect_request(
                        Request("https://littlecreativemindsfl.com/"),
                        None,
                        302,
                        "Found",
                        {},
                        target,
                    )

    def test_fetch_rejects_unapproved_initial_url_without_network_access(self):
        with self.assertRaises(ValueError):
            fetch("http://example.com/")


if __name__ == "__main__":
    unittest.main()
