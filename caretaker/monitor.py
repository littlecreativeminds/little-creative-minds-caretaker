
import os
import sys
from collections import deque
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, urldefrag
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError

SITE = "https://littlecreativemindsfl.com"
ALLOWED_HOSTS = {"littlecreativemindsfl.com", "www.littlecreativemindsfl.com"}
MAX_PAGES = 40
TIMEOUT = 20

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.assets = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in ("img", "script", "source") and a.get("src"):
            self.assets.append(a["src"])
        if tag == "link" and a.get("href"):
            rel = (a.get("rel") or "").lower()
            if any(x in rel for x in ("stylesheet", "icon", "preload")):
                self.assets.append(a["href"])

def is_approved_https_url(url):
    """Allow only HTTPS URLs on the approved site hosts and standard port."""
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


class UnsafeRedirectError(Exception):
    """Raised before following a redirect outside the approved HTTPS hosts."""


class ApprovedDomainRedirectHandler(HTTPRedirectHandler):
    """Follow redirects only when they remain on the approved HTTPS domain."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not is_approved_https_url(newurl):
            raise UnsafeRedirectError(
                "A redirect to a non-approved host, scheme, or port was blocked."
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def same_site(url):
    return is_approved_https_url(url)


def fetch(url):
    if not is_approved_https_url(url):
        raise ValueError("URL must be HTTPS on an approved Little Creative Minds host.")
    request = Request(
        url,
        headers={"User-Agent": "LittleCreativeMindsCaretaker/1.0"}
    )
    opener = build_opener(ApprovedDomainRedirectHandler())
    with opener.open(request, timeout=TIMEOUT) as response:
        final_url = response.geturl()
        if not is_approved_https_url(final_url):
            raise UnsafeRedirectError(
                "The final response URL is outside the approved HTTPS hosts."
            )
        return (
            response.status,
            response.headers,
            response.read(2000000),
            final_url
        )

def main():
    queue = deque([SITE + "/"])
    visited = set()
    assets = set()
    asset_referrers = {}
    issues = []
    pages_checked = 0
    assets_checked = 0
    homepage_headers = {}

    while queue and pages_checked < MAX_PAGES:
        url = urldefrag(queue.popleft())[0]

        if url in visited or not same_site(url):
            continue

        visited.add(url)

        try:
            status, headers, body, final_url = fetch(url)
            pages_checked += 1

            if status >= 400:
                issues.append(f"PAGE ERROR {status}: {url}")
                continue

            if url == SITE + "/":
                homepage_headers = headers

            if "text/html" not in headers.get("Content-Type", "").lower():
                continue

            parser = PageParser()
            parser.feed(body.decode("utf-8", errors="replace"))

            for link in parser.links:
                target = urldefrag(urljoin(final_url, link))[0]
                if (
                    same_site(target)
                    and urlparse(target).scheme in ("http", "https")
                    and not urlparse(target).path.lower().endswith(
                        (".pdf", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".zip")
                    )
                ):
                    if target not in visited:
                        queue.append(target)

            for asset in parser.assets:
                target = urldefrag(urljoin(final_url, asset))[0]
                if same_site(target):
                    assets.add(target)
                    asset_referrers.setdefault(target, set()).add(final_url)

        except HTTPError as error:
            pages_checked += 1
            issues.append(f"PAGE HTTP {error.code}: {url}")
        except Exception as error:
            pages_checked += 1
            issues.append(f"PAGE ERROR: {url} — {error}")

    for url in sorted(assets):
        try:
            status, _, _, _ = fetch(url)
            assets_checked += 1
            if status >= 400:
                refs = ", ".join(sorted(asset_referrers.get(url, [])))
                issues.append(f"ASSET ERROR {status}: {url} (referenced by: {refs})")
        except Exception as error:
            assets_checked += 1
            refs = ", ".join(sorted(asset_referrers.get(url, [])))
            issues.append(f"ASSET ERROR: {url} — {error} (referenced by: {refs})")

    missing_headers = [
        name for name in [
            "Strict-Transport-Security",
            "Content-Security-Policy",
            "X-Content-Type-Options",
            "Referrer-Policy",
            "Permissions-Policy"
        ]
        if name not in homepage_headers
    ]

    report = [
        "# Little Creative Minds Website Report",
        "",
        f"Checked: {datetime.now(timezone.utc).isoformat()}",
        f"Website: {SITE}",
        f"Pages checked: {pages_checked}",
        f"Assets checked: {assets_checked}",
        "",
        "## Results",
        ""
    ]

    if issues:
        report.extend([f"- {issue}" for issue in issues])
    else:
        report.append("No page or asset errors detected.")

    report.extend([
        "",
        "## Asset reference map",
        ""
    ])
    for asset_url in sorted(assets):
        refs = ", ".join(sorted(asset_referrers.get(asset_url, [])))
        report.append(f"- {asset_url} — referenced by: {refs}")

    report.extend([
        "",
        "## Security header observations",
        ""
    ])

    if missing_headers:
        report.extend([
            f"- Not detected: {header}"
            for header in missing_headers
        ])
    else:
        report.append("All listed headers were present.")

    report.extend([
        "",
        "## Important limitations",
        "- This monitor does not submit registration forms.",
        "- It does not access private Supabase data.",
        "- It does not change website files.",
        "- External links are not checked.",
        "- Missing security headers are observations, not proof of a security breach."
    ])

    output = "\n".join(report) + "\n"

    with open("caretaker-report.md", "w", encoding="utf-8") as file:
        file.write(output)

    print(output)

    if issues:
        sys.exit(1)

if __name__ == "__main__":
    main()
