import unittest
from email.message import Message
from types import SimpleNamespace
from unittest.mock import patch
from urllib.error import URLError

from caretaker.security_check import inspect_response, render_report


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
    @patch("caretaker.security_check.urlopen")
    def test_reports_success_and_present_security_headers(self, mocked):
        response = FakeResponse(headers={
            "Strict-Transport-Security": "max-age=31536000",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'self'",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "strict-origin-when-cross-origin",
        })
        mocked.return_value = response
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertTrue(result["safe_to_continue"])
        self.assertTrue(result["headers"]["strict-transport-security"]["present"])
        self.assertTrue(result["headers"]["clickjacking_protection"]["present"])
        self.assertTrue(response.closed)

    @patch("caretaker.security_check.urlopen")
    def test_missing_headers_are_reported_without_claiming_compromise(self, mocked):
        mocked.return_value = FakeResponse()
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertTrue(result["safe_to_continue"])
        self.assertFalse(result["headers"]["content-security-policy"]["present"])
        report = render_report(result, checked_at="test time")
        self.assertIn("Missing headers are recommendations", report)
        self.assertIn("REVIEW", report)

    @patch("caretaker.security_check.urlopen")
    def test_reports_network_failure(self, mocked):
        mocked.side_effect = URLError("offline")
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertFalse(result["reachable"])
        self.assertFalse(result.get("safe_to_continue", False))

    @patch("caretaker.security_check.urlopen")
    def test_rejects_redirect_to_unapproved_host(self, mocked):
        mocked.return_value = FakeResponse(url="https://example.org/")
        result = inspect_response("https://littlecreativemindsfl.com/")
        self.assertFalse(result["approved_host_after_redirect"])
        self.assertFalse(result["safe_to_continue"])

    def test_rejects_non_https_or_unapproved_target(self):
        with self.assertRaises(ValueError):
            inspect_response("http://littlecreativemindsfl.com/")
        with self.assertRaises(ValueError):
            inspect_response("https://example.org/")


if __name__ == "__main__":
    unittest.main()
