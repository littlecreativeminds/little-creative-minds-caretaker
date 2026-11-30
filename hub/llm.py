"""Google Gemini API client with bounded retries and a secondary-model fallback."""
import json
import logging
import os
import re
import time

import requests

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}
ATTEMPTS_PER_MODEL = 2
RETRY_DELAYS = (3,)
CONNECT_TIMEOUT = 10
READ_TIMEOUT = 35
DEFAULT_MODEL = "gemini-3.8-flash"
DEFAULT_FALLBACK_MODEL = "gemini-3.5-flash-lite"
log = logging.getLogger("hub.llm")


def _model_response(model: str, token: str, payload: dict) -> str:
    """Call one model, retrying only transient HTTP/network failures."""
    headers = {"x-goog-api-key": token, "Content-Type": "application/json"}
    last_error = None

    for attempt in range(ATTEMPTS_PER_MODEL):
        try:
            response = requests.post(
                API_URL.format(model=model),
                headers=headers,
                json=payload,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT),
            )
            if response.status_code in TRANSIENT_STATUS_CODES:
                last_error = requests.HTTPError(
                    f"Gemini {model} returned HTTP {response.status_code}",
                    response=response,
                )
                if attempt < ATTEMPTS_PER_MODEL - 1:
                    delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                    log.warning("Gemini model %s returned HTTP %s; retrying in %ss",
                                model, response.status_code, delay)
                    time.sleep(delay)
                    continue
                raise last_error

            response.raise_for_status()
            data = response.json()
            candidates = data.get("candidates") or []
            if not candidates:
                reason = (data.get("promptFeedback") or {}).get("blockReason", "no candidate returned")
                raise RuntimeError(f"Gemini returned no usable response: {reason}")

            parts = (candidates[0].get("content") or {}).get("parts") or []
            answer = "".join(
                part.get("text", "") for part in parts if isinstance(part, dict)
            ).strip()
            if not answer:
                finish = candidates[0].get("finishReason", "unknown")
                raise RuntimeError(f"Gemini returned an empty response (finish reason: {finish})")
            return answer

        except (requests.Timeout, requests.ConnectionError) as exc:
            last_error = exc
            if attempt < ATTEMPTS_PER_MODEL - 1:
                delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                log.warning("Gemini model %s network timeout/error (%s); retrying in %ss",
                            model, type(exc).__name__, delay)
                time.sleep(delay)
                continue
            raise
        except requests.HTTPError:
            raise

    if last_error:
        raise last_error
    raise RuntimeError(f"Gemini model {model} failed without a response")


def ask_gemini(system: str, user: str, max_tokens: int = 1500) -> str:
    """Generate content using the primary model, then a configured fallback.

    The fallback is attempted only for transient service/network failures or a
    missing model (404). Authentication, permission, and malformed-request
    errors fail immediately so configuration problems are visible.
    """
    token = os.getenv("GEMINI_API_KEY", "").strip()
    if not token:
        raise RuntimeError("GEMINI_API_KEY is not set (add it as a GitHub Actions secret)")

    primary = os.getenv("GEMINI_MODEL", DEFAULT_MODEL).strip()
    fallback = os.getenv("GEMINI_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL).strip()
    for model in (primary, fallback):
        if not re.fullmatch(r"[A-Za-z0-9._-]+", model):
            raise RuntimeError("Gemini model setting contains invalid characters")

    models = [primary]
    if fallback and fallback != primary:
        models.append(fallback)

    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": max_tokens,
            "responseMimeType": "application/json",
        },
    }

    last_error = None
    for index, model in enumerate(models):
        try:
            answer = _model_response(model, token, payload)
            if index:
                log.warning("Gemini fallback model %s generated the response", model)
            return answer
        except requests.RequestException as exc:
            last_error = exc
            status = getattr(getattr(exc, "response", None), "status_code", None)
            is_transient = isinstance(exc, (requests.Timeout, requests.ConnectionError)) or status in TRANSIENT_STATUS_CODES or status == 404
            if not is_transient or index == len(models) - 1:
                raise
            log.warning("Primary Gemini model %s unavailable; trying fallback %s", model, models[index + 1])
        except RuntimeError as exc:
            # Empty/blocked model responses are not safe to silently reinterpret.
            raise RuntimeError(f"Gemini model {model} could not produce a usable response: {exc}") from exc

    raise RuntimeError("All configured Gemini models failed") from last_error


def parse_json(text: str) -> dict:
    """Parse a JSON object, tolerating surrounding whitespace and Markdown fences."""
    cleaned = text.strip()
    cleaned = re.sub(r"^\s*```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```\s*$", "", cleaned)
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("No JSON object in model reply")
        value = json.loads(cleaned[start:end + 1])

    if not isinstance(value, dict):
        raise ValueError("Model reply JSON must be an object, not an array or scalar")
    return value


def ask_claude(system: str, user: str, max_tokens: int = 1500) -> str:
    """Backward-compatible alias; the configured provider is Gemini."""
    return ask_gemini(system, user, max_tokens=max_tokens)
