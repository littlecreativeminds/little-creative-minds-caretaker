import unittest
from unittest.mock import patch

import requests

from hub.llm import ask_gemini


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload or {
            "candidates": [{"content": {"parts": [{"text": '{"category":"hours","escalate":false,"reply":"Hello"}'}]}}]
        }
        self.headers = headers or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return self._payload


class GeminiRetryTests(unittest.TestCase):
    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.8-flash"})
    @patch("hub.llm.time.sleep")
    @patch("hub.llm.requests.post")
    def test_retries_temporary_503_then_succeeds(self, post, sleep):
        post.side_effect = [
            FakeResponse(503, headers={}),
            FakeResponse(503, headers={}),
            FakeResponse(200),
        ]

        result = ask_gemini("system", "user")

        self.assertIn('"category":"hours"', result)
        self.assertEqual(post.call_count, 3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [4, 10])
        self.assertEqual(post.call_args.kwargs["timeout"], (10, 90))

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.8-flash"})
    @patch("hub.llm.time.sleep")
    @patch("hub.llm.requests.post")
    def test_retries_read_timeout_then_succeeds(self, post, sleep):
        post.side_effect = [
            requests.exceptions.ReadTimeout("temporary timeout"),
            FakeResponse(200),
        ]

        result = ask_gemini("system", "user")

        self.assertIn('"reply":"Hello"', result)
        self.assertEqual(post.call_count, 2)
        sleep.assert_called_once_with(4)

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.8-flash"})
    @patch("hub.llm.time.sleep")
    @patch("hub.llm.requests.post")
    def test_honors_bounded_retry_limit(self, post, sleep):
        post.return_value = FakeResponse(503, headers={})

        with self.assertRaises(requests.HTTPError):
            ask_gemini("system", "user")

        self.assertEqual(post.call_count, 4)
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [4, 10, 20])


if __name__ == "__main__":
    unittest.main()
