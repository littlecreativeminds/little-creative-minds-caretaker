"""Free AI via GitHub Models (uses the built-in GITHUB_TOKEN, no extra key or card)."""
import os
import time
import requests

API_URL = "https://models.github.ai/inference/chat/completions"


def ask_claude(system: str, user: str, max_tokens: int = 1500) -> str:
    """Name kept for compatibility; calls whichever model HUB_MODEL points to."""
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GITHUB_TOKEN is not set (workflow needs 'models: read' permission)")
    payload = {
        "model": os.getenv("HUB_MODEL", "openai/gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }
    for attempt in range(3):
        resp = requests.post(API_URL, headers=headers, json=payload, timeout=120)
        if resp.status_code == 429 and attempt < 2:  # free-tier rate limit: wait and retry
            time.sleep(20 * (attempt + 1))
            continue
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    raise RuntimeError("Rate limited by GitHub Models; will retry next run")


def parse_json(text: str) -> dict:
    """Extract the first JSON object from a model reply."""
    import json
    text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object in model reply")
    return json.loads(text[start:end + 1])
