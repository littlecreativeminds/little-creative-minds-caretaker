import unittest
from email.message import Message
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import Request

from caretaker.security_check import (
    ApprovedDomainRedirectHandler,
    UnsafeRedirectError,
    inspect_response,
    render_report,
)


class FakeResponse:
    def __init__(self, status=200, url="https://littlecreativemindsfl.com/", headers=None):
        self.status = status
        self._url = url
        self.headers = Message()
        for key, value in (headers or {}).items():
            self.headers[key] = value
        self.closed = False

    def geturl(self):
        return self._url

    def close(self):
        self.closed = True


class WebsiteSecurityCheckTests(unittest.TestCase):
    @patch("caretaker.security_check.build_opener")
    def test_reports_success_and_present_security_headers(self, build_opener):
        response = FakeResponse(headers={
            "Strict-Transport-Security": "max-age=31536000",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'self'",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "strict-origin-when-cross-origin",
        })
        build_opener.return_value.open.return_value = response
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertTrue(result["safe_to_continue"])
        self.assertTrue(result["headers"]["strict-transport-security"]["present"])
        self.assertTrue(result["headers"]["clickjacking_protection"]["present"])
        self.assertTrue(response.closed)

    @patch("caretaker.security_check.build_opener")
    def test_missing_headers_are_review_items_not_compromise_claims(self, build_opener):
        build_opener.return_value.open.return_value = FakeResponse()
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertTrue(result["safe_to_continue"])
        self.assertFalse(result["headers"]["content-security-policy"]["present"])
        report = render_report(result, checked_at="test time")
        self.assertIn("Missing headers are recommendations", report)
        self.assertIn("REVIEW", report)

    @patch("caretaker.security_check.build_opener")
    def test_reports_network_failure(self, build_opener):
        build_opener.return_value.open.side_effect = URLError("offline")
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertFalse(result["reachable"])
        self.assertFalse(result.get("safe_to_continue", False))

    def test_blocks_redirect_to_unapproved_host_before_following(self):
        handler = ApprovedDomainRedirectHandler()
        request = Request("https://littlecreativemindsfl.com/")
        with self.assertRaises(UnsafeRedirectError):
            handler.redirect_request(
                request, None, 302, "Found", {}, "https://example.org/landing"
            )

    def test_blocks_https_downgrade_and_nonstandard_port(self):
        handler = ApprovedDomainRedirectHandler()
        request = Request("https://littlecreativemindsfl.com/")
        for target in (
            "http://littlecreativemindsfl.com/",
            "https://littlecreativemindsfl.com:8443/",
            "https://user@littlecreativemindsfl.com/",
        ):
            with self.subTest(target=target):
                with self.assertRaises(UnsafeRedirectError):
                    handler.redirect_request(request, None, 302, "Found", {}, target)

    def test_allows_redirect_between_approved_https_hosts(self):
        handler = ApprovedDomainRedirectHandler()
        request = Request("https://littlecreativemindsfl.com/")
        redirected = handler.redirect_request(
            request, None, 301, "Moved", {}, "https://www.littlecreativemindsfl.com/"
        )
        self.assertEqual(
            redirected.full_url, "https://www.littlecreativemindsfl.com/"
        )

    @patch("caretaker.security_check.build_opener")
    def test_final_response_url_is_checked_as_defense_in_depth(self, build_opener):
        build_opener.return_value.open.return_value = FakeResponse(
            url="https://example.org/"
        )
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertFalse(result["approved_host_after_redirect"])
        self.assertFalse(result["safe_to_continue"])

    def test_rejects_unapproved_initial_targets(self):
        for target in (
            "http://littlecreativemindsfl.com/",
            "https://example.org/",
            "https://littlecreativemindsfl.com:8443/",
            "https://user@littlecreativemindsfl.com/",
        ):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    inspect_response(target)


if __name__ == "__main__":
    unittest.main()
