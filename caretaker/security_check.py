"""Read-only public website availability and security-header check.

This module sends one ordinary HTTPS GET request to the configured public homepage.
It does not crawl, submit forms, authenticate, or modify the website.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

DEFAULT_URL = "https://littlecreativemindsfl.com/"
ALLOWED_HOSTS = {"littlecreativemindsfl.com", "www.littlecreativemindsfl.com"}
TIMEOUT_SECONDS = 15
USER_AGENT = "LittleCreativeMinds-SecurityGuardian/1.0 (read-only health check)"

SECURITY_HEADERS = {
    "strict-transport-security": "HTTPS transport protection (HSTS)",
    "content-security-policy": "Content Security Policy (CSP)",
    "x-content-type-options": "MIME-sniffing protection",
    "referrer-policy": "Referrer privacy policy",
}


def inspect_response(url: str, timeout: int = TIMEOUT_SECONDS) -> dict:
    """Fetch one homepage response and return safe, non-secret observations."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError("URL must be HTTPS on the approved Little Creative Minds domain.")

    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.8"})
    try:
        response = urlopen(request, timeout=timeout)
    except HTTPError as exc:
        response = exc
    except (URLError, TimeoutError, OSError) as exc:
        return {
            "reachable": False,
            "error": type(exc).__name__,
            "message": "The homepage could not be reached. Check the host and network, then retry.",
            "url": url,
        }

    try:
        status = getattr(response, "status", getattr(response, "code", 0))
        final_url = response.geturl()
        headers = {key.lower(): value for key, value in response.headers.items()}
    finally:
        response.close()

    final = urlparse(final_url)
    same_approved_host = final.hostname in ALLOWED_HOSTS
    https_final = final.scheme == "https"
    observations = {
        "reachable": 200 <= status < 400,
        "status_code": status,
        "final_url": final_url,
        "https_after_redirect": https_final,
        "approved_host_after_redirect": same_approved_host,
        "headers": {},
    }

    for header, label in SECURITY_HEADERS.items():
        present = bool(headers.get(header, "").strip())
        observations["headers"][header] = {
            "label": label,
            "present": present,
        }

    csp = headers.get("content-security-policy", "").lower()
    x_frame = headers.get("x-frame-options", "").lower()
    observations["headers"]["clickjacking_protection"] = {
        "label": "Framing protection (CSP frame-ancestors or X-Frame-Options)",
        "present": "frame-ancestors" in csp or x_frame in {"deny", "sameorigin"},
    }
    observations["safe_to_continue"] = (
        observations["reachable"] and https_final and same_approved_host
    )
    return observations


def render_report(result: dict, checked_at: str | None = None) -> str:
    checked_at = checked_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Little Creative Minds — Security Guardian Website Check",
        "",
        f"- Checked: {checked_at}",
        f"- Target: {result.get('url', DEFAULT_URL)}",
        "- Method: one read-only homepage request; no crawling or form submissions.",
        "",
        "## Availability",
    ]
    if result.get("reachable"):
        lines.append(f"- PASS — Homepage responded with HTTP {result['status_code']}.")
    else:
        lines.append(f"- ALERT — Homepage did not return a successful response. {result.get('message', '')}")
        if "status_code" in result:
            lines.append(f"- HTTP status: {result['status_code']}.")

    if "final_url" in result:
        lines.append(f"- Final URL uses HTTPS: {'yes' if result['https_after_redirect'] else 'NO'}.")
        lines.append(f"- Redirect stayed on the approved domain: {'yes' if result['approved_host_after_redirect'] else 'NO'}.")

    lines.extend(["", "## Security response headers"])
    if "headers" in result:
        for item in result["headers"].values():
            status = "PASS" if item["present"] else "REVIEW"
            lines.append(f"- {status} — {item['label']}.")
    else:
        lines.append("- NOT CHECKED — No HTTP response was available.")

    lines.extend([
        "",
        "## Important interpretation",
        "- Missing headers are recommendations for human review, not proof that the site is compromised.",
        "- The Guardian does not automatically change hosting, DNS, website files, or response headers.",
        "- Content Security Policy needs careful compatibility testing before anyone enables or changes it.",
        "- This is a basic availability/header observation, not a penetration test or full security audit.",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default=DEFAULT_URL)
    parser.add_argument("--output", default="security-website-report.md")
    args = parser.parse_args()

    try:
        result = inspect_response(args.url)
    except ValueError as exc:
        parser.error(str(exc))
    result["url"] = args.url
    report = render_report(result)
    Path(args.output).write_text(report, encoding="utf-8")
    print(report)
    return 0 if result.get("safe_to_continue", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
