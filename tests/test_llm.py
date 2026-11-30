import unittest
from unittest.mock import patch

import requests

from hub.llm import ask_gemini, parse_json


class FakeResponse:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self.headers = {}
        self._payload = payload or {
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": '{"category":"hours","escalate":false,"reply":"Hello"}'
                    }]
                }
            }]
        }

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"{self.status_code} error", response=self
            )

    def json(self):
        return self._payload


class GeminiReliabilityTests(unittest.TestCase):
    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_MODEL": "gemini-3.8-flash",
        "GEMINI_FALLBACK_MODEL": "gemini-3.5-flash-lite",
    })
    @patch("hub.llm.time.sleep")
    @patch("hub.llm.requests.post")
    def test_falls_back_after_primary_model_503(self, post, sleep):
        post.side_effect = [
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(200),
        ]

        result = ask_gemini("system", "user")

        self.assertIn('"category":"hours"', result)
        self.assertEqual(post.call_count, 3)
        self.assertIn("gemini-3.8-flash", post.call_args_list[0].args[0])
        self.assertIn("gemini-3.5-flash-lite", post.call_args_list[2].args[0])
        self.assertEqual(post.call_args.kwargs["timeout"], (10, 35))
        sleep.assert_called_once_with(3)

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_MODEL": "gemini-3.8-flash",
        "GEMINI_FALLBACK_MODEL": "gemini-3.5-flash-lite",
    })
    @patch("hub.llm.time.sleep")
    @patch("hub.llm.requests.post")
    def test_retries_temporary_timeout_then_succeeds(self, post, sleep):
        post.side_effect = [
            requests.exceptions.ReadTimeout("temporary timeout"),
            FakeResponse(200),
        ]

        result = ask_gemini("system", "user")

        self.assertIn('"reply":"Hello"', result)
        self.assertEqual(post.call_count, 2)
        self.assertIn("gemini-3.8-flash", post.call_args.args[0])
        sleep.assert_called_once_with(3)

    @patch.dict("os.environ", {
        "GEMINI_API_KEY": "test-key",
        "GEMINI_MODEL": "gemini-3.8-flash",
        "GEMINI_FALLBACK_MODEL": "gemini-3.5-flash-lite",
    })
    @patch("hub.llm.requests.post")
    def test_authentication_error_does_not_retry_or_fallback(self, post):
        post.return_value = FakeResponse(403)

        with self.assertRaises(requests.HTTPError):
            ask_gemini("system", "user")

        post.assert_called_once()

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"})
    @patch("hub.llm.requests.post")
    def test_uses_default_primary_and_fallback_models(self, post):
        post.side_effect = [FakeResponse(503), FakeResponse(503), FakeResponse(200)]

        with patch("hub.llm.time.sleep"):
            ask_gemini("system", "user")

        self.assertIn("gemini-3.8-flash", post.call_args_list[0].args[0])
        self.assertIn("gemini-3.5-flash-lite", post.call_args_list[-1].args[0])

    def test_parse_json_accepts_markdown_fence(self):
        parsed = parse_json('\\`\\`\\`json\\n{"category":"hours","escalate":false,"reply":"Hi"}\\n\\`\\`\\`')
        self.assertEqual(parsed["category"], "hours")
        self.assertIs(parsed["escalate"], False)

    def test_parse_json_rejects_non_object(self):
        with self.assertRaises(ValueError):
            parse_json('[{"reply":"no"}]')


if __name__ == "__main__":
    unittest.main()
