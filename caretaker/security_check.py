"""Read-only public website availability and security-header check.

The checker performs a homepage GET and follows redirects only when every hop
remains HTTPS on an explicitly approved Little Creative Minds hostname.
It does not crawl, submit forms, authenticate, or modify the website.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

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


class UnsafeRedirectError(Exception):
    """Raised before following a redirect outside the approved HTTPS hosts."""


def is_approved_https_url(url: str) -> bool:
    """Return whether a URL is HTTPS on an approved host and standard port."""
    try:
        parsed = urlparse(url)
        return (
            parsed.scheme.lower() == "https"
            and (parsed.hostname or "").lower() in ALLOWED_HOSTS
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
        )
    except ValueError:
        return False


class ApprovedDomainRedirectHandler(HTTPRedirectHandler):
    """Follow only HTTPS redirects that remain on the approved domain."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_approved_https_url(newurl):
            raise UnsafeRedirectError(
                "A redirect to a non-approved host, scheme, or port was blocked."
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def inspect_response(url: str, timeout: int = TIMEOUT_SECONDS) -> dict:
    """Fetch one homepage response and return safe, non-secret observations."""
    if not is_approved_https_url(url):
        raise ValueError("URL must be HTTPS on the approved Little Creative Minds domain.")

    request = Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*;q=0.8"},
    )
    opener = build_opener(ApprovedDomainRedirectHandler())
    try:
        response = opener.open(request, timeout=timeout)
    except UnsafeRedirectError:
        return {
            "reachable": False,
            "redirect_blocked": True,
            "message": "A redirect outside the approved HTTPS domain was blocked before it was followed.",
            "url": url,
        }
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

    # Defense in depth: validate the final response URL as well as each redirect hop.
    final_is_approved = is_approved_https_url(final_url)
    observations = {
        "reachable": 200 <= status < 400,
        "status_code": status,
        "final_url": final_url,
        "https_after_redirect": urlparse(final_url).scheme.lower() == "https",
        "approved_host_after_redirect": final_is_approved,
        "headers": {},
    }

    for header, label in SECURITY_HEADERS.items():
        present = bool(headers.get(header, "").strip())
        observations["headers"][header] = {"label": label, "present": present}

    csp = headers.get("content-security-policy", "").lower()
    x_frame = headers.get("x-frame-options", "").strip().lower()
    observations["headers"]["clickjacking_protection"] = {
        "label": "Framing protection (CSP frame-ancestors or X-Frame-Options)",
        "present": "frame-ancestors" in csp or x_frame in {"deny", "sameorigin"},
    }
    observations["safe_to_continue"] = (
        observations["reachable"] and final_is_approved
    )
    return observations


def render_report(result: dict, checked_at: str | None = None) -> str:
    checked_at = checked_at or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Little Creative Minds — Security Guardian Website Check",
        "",
        f"- Checked: {checked_at}",
        f"- Target: {result.get('url', DEFAULT_URL)}",
        "- Method: one homepage check; follows only HTTPS redirects to approved domain hosts.",
        "- Scope: no crawling, form submissions, authentication, or website changes.",
        "",
        "## Availability",
    ]
    if result.get("reachable"):
        lines.append(f"- PASS — Homepage responded with HTTP {result['status_code']}.")
    else:
        lines.append(f"- ALERT — Homepage check did not complete safely. {result.get('message', '')}")
        if "status_code" in result:
            lines.append(f"- HTTP status: {result['status_code']}.")

    if "final_url" in result:
        lines.append(f"- Final URL uses HTTPS: {'yes' if result['https_after_redirect'] else 'NO'}.")
        lines.append(f"- Final URL is on an approved host: {'yes' if result['approved_host_after_redirect'] else 'NO'}.")

    lines.extend(["", "## Security response headers"])
    if "headers" in result:
        for item in result["headers"].values():
            status = "PASS" if item["present"] else "REVIEW"
            lines.append(f"- {status} — {item['label']}.")
    else:
        lines.append("- NOT CHECKED — No approved HTTP response was available.")

    lines.extend([
        "",
        "## Important interpretation",
        "- Redirects to other hosts, non-HTTPS URLs, or non-standard ports are blocked before being followed.",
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
