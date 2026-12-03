import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from urllib.request import Request

from caretaker.monitor import (
    ApprovedDomainRedirectHandler,
    RateLimitedError,
    UnsafeRedirectError,
    fetch,
    is_approved_https_url,
    is_cloudflare_internal_url,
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

    def test_cloudflare_internal_email_protection_is_excluded(self):
        self.assertTrue(is_cloudflare_internal_url(
            "https://littlecreativemindsfl.com/cdn-cgi/l/email-protection"
        ))
        self.assertFalse(is_cloudflare_internal_url(
            "https://littlecreativemindsfl.com/privacy.html"
        ))

    def test_approved_https_redirect_is_allowed(self):
        handler = ApprovedDomainRedirectHandler()
        redirected = handler.redirect_request(
            Request("https://littlecreativemindsfl.com/"),
            None, 302, "Found", {},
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
                        None, 302, "Found", {}, target,
                    )

    def test_fetch_rejects_unapproved_initial_url_without_network_access(self):
        with self.assertRaises(ValueError):
            fetch("http://example.com/")

    def test_fetch_retries_rate_limit_then_succeeds(self):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.status = 200
        response.headers = {"Content-Type": "text/html"}
        response.read.return_value = b"ok"
        response.geturl.return_value = "https://littlecreativemindsfl.com/"
        opener = Mock()
        opener.open.side_effect = [
            HTTPError("https://littlecreativemindsfl.com/", 429, "Limited", {}, None),
            response,
        ]
        sleeper = Mock()
        result = fetch("https://littlecreativemindsfl.com/", opener=opener, sleep=sleeper)
        self.assertEqual(result[0], 200)
        self.assertEqual(opener.open.call_count, 2)
        sleeper.assert_called_once_with(2)

    def test_persistent_rate_limit_is_inconclusive_not_unhandled_http_error(self):
        opener = Mock()
        opener.open.side_effect = [
            HTTPError("https://littlecreativemindsfl.com/", 429, "Limited", {}, None),
            HTTPError("https://littlecreativemindsfl.com/", 429, "Limited", {}, None),
            HTTPError("https://littlecreativemindsfl.com/", 429, "Limited", {}, None),
        ]
        with self.assertRaises(RateLimitedError):
            fetch("https://littlecreativemindsfl.com/", opener=opener, sleep=Mock())
        self.assertEqual(opener.open.call_count, 3)

    def test_non_rate_limit_http_error_is_not_retried(self):
        opener = Mock()
        opener.open.side_effect = HTTPError(
            "https://littlecreativemindsfl.com/missing", 404, "Not Found", {}, None
        )
        with self.assertRaises(HTTPError):
            fetch("https://littlecreativemindsfl.com/missing", opener=opener, sleep=Mock())
        self.assertEqual(opener.open.call_count, 1)


if __name__ == "__main__":
    unittest.main()
