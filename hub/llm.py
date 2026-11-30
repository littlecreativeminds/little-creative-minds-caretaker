"""Google Gemini API client for the Little Creative Minds email agent.

Requires a Gemini API key attached to a paid Google AI Studio project so
customer email content is not used to improve Google's products.
"""
import json
import os
import re
import time

import requests

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 4
RETRY_DELAYS = (4, 10, 20)


def ask_gemini(system: str, user: str, max_tokens: int = 1500) -> str:
    """Generate a response with bounded retries for temporary Gemini outages."""
    token = os.getenv("GEMINI_API_KEY", "").strip()
    if not token:
        raise RuntimeError("GEMINI_API_KEY is not set (add it as a GitHub Actions secret)")
    model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip()
    if not re.fullmatch(r"[A-Za-z0-9._-]+", model):
        raise RuntimeError("GEMINI_MODEL contains invalid characters")

    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": max_tokens,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "x-goog-api-key": token,
        "Content-Type": "application/json",
    }

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = requests.post(
                API_URL.format(model=model),
                headers=headers,
                json=payload,
                timeout=(10, 90),
            )
            if response.status_code in TRANSIENT_STATUS_CODES and attempt < MAX_ATTEMPTS - 1:
                retry_after = response.headers.get("Retry-After", "")
                try:
                    delay = min(max(float(retry_after), 0), 30) if retry_after else RETRY_DELAYS[attempt]
                except (TypeError, ValueError):
                    delay = RETRY_DELAYS[attempt]
                log_retry(attempt, response.status_code, delay)
                time.sleep(delay)
                continue
            response.raise_for_status()
            data = response.json()
            candidates = data.get("candidates") or []
            if not candidates:
                reason = (data.get("promptFeedback") or {}).get("blockReason", "no candidate returned")
                raise RuntimeError(f"Gemini returned no usable response: {reason}")
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(part.get("text", "") for part in parts if isinstance(part, dict))
            if not text.strip():
                finish = candidates[0].get("finishReason", "unknown")
                raise RuntimeError(f"Gemini returned empty response (finish reason: {finish})")
            return text
        except requests.RequestException as exc:
            if attempt == MAX_ATTEMPTS - 1:
                raise
            delay = RETRY_DELAYS[attempt]
            log_retry(attempt, type(exc).__name__, delay)
            time.sleep(delay)

    raise RuntimeError("Gemini API remained unavailable after retries")


def log_retry(attempt: int, reason, delay: float) -> None:
    """Log retry metadata without exposing request contents or credentials."""
    import logging
    logging.getLogger("hub.llm").warning(
        "Gemini temporary failure (%s); retry %d/%d in %s seconds",
        reason, attempt + 1, MAX_ATTEMPTS - 1, delay,
    )


def parse_json(text: str) -> dict:
    """Parse a JSON object, tolerating whitespace and Markdown code fences."""
    cleaned = text.strip()
    cleaned = re.sub(r"^\\s*```(?:json)?\\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\\s*```\\s*$", "", cleaned)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    first_array = cleaned.find("[")
    if first_array != -1 and (start == -1 or first_array < start):
        raise ValueError("Model reply JSON must be an object, not an array")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model reply")
    value = json.loads(cleaned[start:end + 1])
    if not isinstance(value, dict):
        raise ValueError("Model reply JSON must be an object")
    return value


def ask_claude(system: str, user: str, max_tokens: int = 1500) -> str:
    """Backward-compatible alias for the website editor; uses Gemini, not Claude."""
    return ask_gemini(system, user, max_tokens=max_tokens)
