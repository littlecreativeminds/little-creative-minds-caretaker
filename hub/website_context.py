"""Fetch current public class/program information from the official website.

Only the configured business domain is queried. Customer-provided URLs are never
used. A failed fetch returns an empty context so the model must fall back to the
verified business knowledge or ask a staff member.
"""
from html.parser import HTMLParser
import logging
import re
from urllib.parse import urljoin, urlparse, urldefrag

import requests

log = logging.getLogger("hub.website_context")
BASE_URL = "https://littlecreativemindsfl.com/"
ALLOWED_HOSTS = {"littlecreativemindsfl.com", "www.littlecreativemindsfl.com"}
PAGE_LIMIT = 4
TIMEOUT = (4, 8)
MAX_PAGE_CHARS = 4200
RELEVANT_PATH = re.compile(
    r"class|program|workshop|event|calendar|schedule|enrich|art.?kit|subscription|homeschool|activity",
    re.IGNORECASE,
)
SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "form"}


class _PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.links = []
        self.skip_stack = []
        self.title_parts = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if self.skip_stack:
            self.skip_stack.append(tag)
        elif tag in SKIP_TAGS:
            self.skip_stack.append(tag)

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if self.skip_stack:
            for index in range(len(self.skip_stack) - 1, -1, -1):
                if self.skip_stack[index] == tag:
                    del self.skip_stack[index:]
                    break

    def handle_data(self, data):
        cleaned = " ".join(data.split())
        if not cleaned:
            return
        if self.in_title:
            self.title_parts.append(cleaned)
        if not self.skip_stack:
            self.parts.append(cleaned)

    def result(self):
        title = " ".join(self.title_parts).strip()
        text = re.sub(r"\s+", " ", " ".join(self.parts)).strip()
        return title, text[:MAX_PAGE_CHARS], self.links


def _safe_url(candidate, base):
    absolute = urldefrag(urljoin(base, candidate))[0]
    parsed = urlparse(absolute)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        return None
    if parsed.username or parsed.password:
        return None
    return absolute


def _fetch_page(url):
    response = requests.get(
        url,
        headers={"User-Agent": "LittleCreativeMindsInfoBot/1.0 (+https://littlecreativemindsfl.com)"},
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    if "text/html" not in response.headers.get("Content-Type", "text/html").lower():
        return "", []
    parser = _PageParser()
    parser.feed(response.text[:500_000])
    title, text, links = parser.result()
    heading = f"PAGE: {title or url}\nURL: {url}\n"
    return heading + text, links


def fetch_public_website_context():
    """Return a compact, bounded snapshot of public class/program pages."""
    try:
        home_text, links = _fetch_page(BASE_URL)
    except requests.RequestException as exc:
        log.warning("Official website context unavailable (%s)", type(exc).__name__)
        return ""

    selected = []
    seen = {BASE_URL}
    for href in links:
        url = _safe_url(href, BASE_URL)
        if not url or url in seen:
            continue
        seen.add(url)
        if RELEVANT_PATH.search(urlparse(url).path):
            selected.append(url)
        if len(selected) >= PAGE_LIMIT - 1:
            break

    pages = [home_text] if home_text else []
    for url in selected:
        try:
            text, _ = _fetch_page(url)
            if text:
                pages.append(text)
        except requests.RequestException as exc:
            log.warning("Could not read official website page %s (%s)", url, type(exc).__name__)

    snapshot = "\n\n".join(pages)
    if not snapshot:
        return ""
    return snapshot[:12_000]
