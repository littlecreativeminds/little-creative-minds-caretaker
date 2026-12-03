import unittest
from unittest.mock import patch

import requests

from hub.llm import ask_ai, ask_gemini, ask_openrouter, parse_json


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
            raise requests.HTTPError(f"{self.status_code} error", response=self)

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
        post.side_effect = [FakeResponse(503), FakeResponse(503), FakeResponse(200)]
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
        fence = chr(96) * 3
        response = fence + 'json\n{"category":"hours","escalate":false,"reply":"Hi"}\n' + fence
        parsed = parse_json(response)
        self.assertEqual(parsed["category"], "hours")
        self.assertIs(parsed["escalate"], False)

    def test_parse_json_rejects_non_object(self):
        with self.assertRaises(ValueError):
            parse_json('[{"reply":"no"}]')


    @patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-openrouter-key"}, clear=True)
    @patch("hub.llm.requests.post")
    def test_openrouter_uses_fixed_free_router_and_json_mode(self, post):
        response = FakeResponse(payload={
            "choices": [{"message": {"content": '{"category":"hours","escalate":false,"reply":"Hello"}'}}]
        })
        post.return_value = response
        result = ask_openrouter("system", "user")
        self.assertIn('"category":"hours"', result)
        self.assertEqual(post.call_args.args[0], "https://openrouter.ai/api/v1/chat/completions")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "openrouter/free")
        self.assertEqual(post.call_args.kwargs["json"]["response_format"], {"type": "json_object"})
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer test-openrouter-key")

    @patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-openrouter-key"}, clear=True)
    @patch("hub.llm.ask_gemini", side_effect=RuntimeError("GEMINI_API_KEY is not set"))
    @patch("hub.llm.ask_openrouter", return_value='{"category":"hours","escalate":false,"reply":"Free fallback"}')
    def test_ai_uses_openrouter_when_gemini_key_is_absent(self, openrouter, gemini):
        result = ask_ai("system", "user")
        self.assertIn("Free fallback", result)
        openrouter.assert_called_once()

    @patch.dict("os.environ", {"GEMINI_API_KEY": "test-key", "OPENROUTER_API_KEY": "test-openrouter-key"})
    @patch("hub.llm.ask_gemini", side_effect=requests.Timeout("temporary"))
    @patch("hub.llm.ask_openrouter", return_value='{"category":"hours","escalate":false,"reply":"Fallback"}')
    def test_ai_falls_back_to_openrouter_after_gemini_timeout(self, openrouter, gemini):
        result = ask_ai("system", "user")
        self.assertIn("Fallback", result)
        openrouter.assert_called_once()

    @patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-openrouter-key"}, clear=True)
    @patch("hub.llm.requests.post")
    def test_openrouter_rejects_paid_model_override_by_not_accepting_one(self, post):
        post.return_value = FakeResponse(payload={
            "choices": [{"message": {"content": '{"ok":true}'}}]
        })
        ask_openrouter("system", "user")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "openrouter/free")



if __name__ == "__main__":
    unittest.main()
