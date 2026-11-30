"""Fetch verified public website pages and live published class records.

The classes page is populated client-side from Supabase. Reading its static HTML
alone can mistake its temporary "no classes" placeholder for the real state.
"""
from datetime import datetime
from html.parser import HTMLParser
import logging
import re
from urllib.parse import urljoin, urlparse, urldefrag
from zoneinfo import ZoneInfo

import requests

log = logging.getLogger("hub.website_context")
BASE_URL = "https://littlecreativemindsfl.com/"
ALLOWED_HOSTS = {"littlecreativemindsfl.com", "www.littlecreativemindsfl.com"}
SUPABASE_HOST_SUFFIX = ".supabase.co"
TIMEOUT = (4, 8)
MAX_PAGE_CHARS = 4200
MAX_CONTEXT_CHARS = 14000
SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "form"}
CONFIG_URL = urljoin(BASE_URL, "assets/config.js")
CLASS_FIELDS = (
    "slug,title,description,category,date,start_time,end_time,age_range,venue,price,payment_url"
)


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
        text = re.sub(r"\\s+", " ", " ".join(self.parts)).strip()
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
    heading = f"PAGE: {title or url}\\nURL: {url}\\n"
    return heading + text, links


def _config_value(config_text, name):
    match = re.search(
        r"""\\b""" + re.escape(name) + r"""\\s*:\\s*["']([^"']+)["']""",
        config_text,
    )
    return match.group(1).strip() if match else ""


def _fetch_live_classes():
    """Read only published, current/future class rows via the site's public key."""
    config_response = requests.get(CONFIG_URL, timeout=TIMEOUT)
    config_response.raise_for_status()
    supabase_url = _config_value(config_response.text, "supabaseUrl").rstrip("/")
    public_key = _config_value(config_response.text, "supabaseAnonKey")
    parsed = urlparse(supabase_url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.hostname.endswith(SUPABASE_HOST_SUFFIX)
        or not public_key
    ):
        raise ValueError("Official website Supabase public configuration is missing or invalid")

    today = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    response = requests.get(
        supabase_url + "/rest/v1/classes",
        params={
            "select": CLASS_FIELDS,
            "published": "eq.true",
            "date": "gte." + today,
            "order": "date.asc",
        },
        headers={
            "apikey": public_key,
            "Authorization": "Bearer " + public_key,
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    rows = response.json()
    if not isinstance(rows, list):
        raise ValueError("Live class service returned an unexpected response")
    return rows


def _format_live_classes(rows):
    if not rows:
        return (
            "LIVE PUBLISHED CLASS DATABASE (successfully checked): "
            "There are currently no published classes dated today or later. "
            "Do not say this if the live database could not be reached."
        )
    lines = [
        "LIVE PUBLISHED CLASS DATABASE (successfully checked; these records are the source of truth):"
    ]
    for item in rows[:30]:
        slug = str(item.get("slug") or "").strip()
        title = str(item.get("title") or "").strip()
        if not slug or not title:
            continue
        details_url = BASE_URL + "class.html?slug=" + requests.utils.quote(slug, safe="")
        registration_url = BASE_URL + "register.html?slug=" + requests.utils.quote(slug, safe="")
        fields = [
            f"Class: {title}",
            f"Date: {item.get('date') or 'not specified'}",
            f"Time: {item.get('start_time') or 'not specified'}–{item.get('end_time') or 'not specified'}",
        ]
        for label, key in (
            ("Category", "category"), ("Age range", "age_range"),
            ("Venue", "venue"), ("Price per child", "price"),
        ):
            value = item.get(key)
            if value not in (None, ""):
                fields.append(f"{label}: {value}")
        if item.get("description"):
            fields.append("Description: " + str(item["description"])[:1000])
        fields.extend([f"Class details: {details_url}", f"Direct registration form: {registration_url}"])
        if item.get("payment_url"):
            fields.append("Payment link: " + str(item["payment_url"]))
        lines.append(" | ".join(fields))
    return "\\n".join(lines)


def fetch_public_website_context():
    """Return a compact snapshot of public pages plus live published class rows."""
    pages = []
    # Fetch these pages directly: the class page is populated by JavaScript,
    # and the pricing page contains the canonical public prices and policies.
    for path in ("", "classes.html", "pricing.html"):
        url = urljoin(BASE_URL, path)
        try:
            text, _ = _fetch_page(url)
            if text:
                pages.append(text)
        except requests.RequestException as exc:
            log.warning("Official website page %s unavailable (%s)", path or "/", type(exc).__name__)

    try:
        rows = _fetch_live_classes()
        pages.append(_format_live_classes(rows))
    except (requests.RequestException, ValueError, TypeError) as exc:
        log.warning("Live published class data unavailable (%s)", type(exc).__name__)
        pages.append(
            "LIVE PUBLISHED CLASS DATABASE: UNAVAILABLE. "
            "The static page placeholder is NOT proof that there are no classes. "
            "Do not claim there are no classes; escalate class-specific questions."
        )

    snapshot = "\\n\\n".join(pages)
    return snapshot[:MAX_CONTEXT_CHARS] if snapshot else ""
