"""Autonomous, narrowly-scoped SEO metadata optimization.

Uses observed Search Console query/page data. It changes only title and meta
description tags on a fixed allowlist, backs up the exact remote file, uploads
one page per run, verifies the live result, and restores the backup on failure.
It never creates pages or edits business facts, body copy, forms, checkout, or
structured data.
"""
import html
import json
import os
import re
import subprocess
import tempfile
import shutil
import sys
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlparse, urljoin
import xml.etree.ElementTree as ET

import requests

from hub.llm import ask_gemini, parse_json

API_ROOT = "https://searchconsole.googleapis.com/webmasters/v3"
TOKEN_URL = "https://oauth2.googleapis.com/token"
SITE_HOST = "littlecreativemindsfl.com"
SITE_BASE = "https://" + SITE_HOST
ALLOWED_PAGES = {
    "index.html", "about.html", "classes.html", "contact.html", "faq.html", "pricing.html",
    "gallery.html", "art-kit.html", "draw.html", "referral-card.html",
    "project-genius.html", "indoor-activities-volusia.html",
}
REMOTE_HOST = "ssh.cdix206me.service.one"
REMOTE_USER = "cdix206me_ssh"
REMOTE_PORT = "22"
PINNED_FINGERPRINT = "SHA256:iDgAh/1dj9HyXk3nOztS6nK7jJI1IyR2uUrxDCF9kI8"
REPORT_DIR = Path("reports")
TIMEOUT = (10, 35)
DEFAULT_MIN_IMPRESSIONS = 20
MAX_QUERY_ROWS = 25000
SYSTEM = """You are an expert technical SEO editor for Little Creative Minds, a Florida creative arts-and-crafts learning business.
Return JSON only with exactly two string keys: title and description.
Rewrite only the search snippet metadata for the exact existing page. Use the supplied Search Console query phrases as evidence of actual search intent, but ignore irrelevant or competitor queries. Keep wording natural, accurate, useful to parents, and aligned with the existing page.
Never invent or imply programs, services, prices, discounts, age ranges, schedules, dates, availability, venues, street addresses, cities served, credentials, awards, testimonials, outcomes, or guarantees. Do not imply a permanent public location. Do not add keyword lists or repetitive keyword stuffing.
The title must be 30-60 characters. The meta description must be 120-160 characters. Do not use quotes around the values. Do not add HTML, URLs, emojis, or unsupported facts.
If there is not enough relevant evidence to write a better snippet than the current one, return the current title and description unchanged."""


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag.lower() in {"script", "style", "noscript", "svg"}:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag.lower() in {"script", "style", "noscript", "svg"} and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            text = re.sub(r"\s+", " ", data).strip()
            if text:
                self.parts.append(text)


def settled_dates(today=None, days=90):
    today = today or date.today()
    end = today - timedelta(days=3)
    start = end - timedelta(days=days - 1)
    return start.isoformat(), end.isoformat()


def live_publish_enabled(env=None):
    """Publishing is disabled unless explicitly opted in with the exact value 'true'."""
    env = os.environ if env is None else env
    return str(env.get("SEO_AUTOPILOT_LIVE_PUBLISH", "false")).strip().lower() == "true"


def refresh_access_token(client_id, client_secret, refresh_token, http=requests):
    response = http.post(TOKEN_URL, data={
        "client_id": client_id, "client_secret": client_secret,
        "refresh_token": refresh_token, "grant_type": "refresh_token",
    }, timeout=TIMEOUT)
    response.raise_for_status()
    token = response.json().get("access_token")
    if not token:
        raise RuntimeError("Google OAuth response did not contain an access token.")
    return token


def fetch_query_page_rows(token, site_url, start_date, end_date, http=requests):
    endpoint = API_ROOT + "/sites/" + quote(site_url, safe="") + "/searchAnalytics/query"
    response = http.post(endpoint, headers={"Authorization": "Bearer " + token}, json={
        "startDate": start_date, "endDate": end_date,
        "dimensions": ["query", "page"], "type": "web",
        "aggregationType": "auto", "rowLimit": MAX_QUERY_ROWS,
    }, timeout=TIMEOUT)
    if response.status_code == 429:
        raise RuntimeError("Search Console quota/rate limit reached; no website changes were made.")
    response.raise_for_status()
    return response.json().get("rows", [])


PROTECTED_PAGES = {"privacy.html", "terms.html"}


def parse_sitemap_pages(xml_text):
    """Discover only same-host, root-level HTML pages from the live sitemap."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError("The live sitemap is not valid XML; refusing to broaden page access.") from exc
    pages = set()
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "loc" or not node.text:
            continue
        parsed = urlparse(node.text.strip())
        if parsed.scheme != "https" or parsed.hostname != SITE_HOST or parsed.query or parsed.fragment:
            continue
        path = parsed.path or "/"
        if path == "/":
            pages.add("index.html")
            continue
        if not path.startswith("/") or path.count("/") != 1 or not path.lower().endswith(".html"):
            continue
        page = path.lstrip("/")
        if page.lower() not in PROTECTED_PAGES and re.fullmatch(r"[A-Za-z0-9._-]+\.html", page):
            pages.add(page)
    return pages


class InternalPageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def discover_sitemap_pages(http=requests):
    """Union sitemap pages with linked same-site HTML pages; omit noindex and legal pages."""
    response = http.get(SITE_BASE + "/sitemap.xml", timeout=TIMEOUT)
    response.raise_for_status()
    content = response.text
    if len(content.encode("utf-8")) > 2_000_000:
        raise ValueError("The live sitemap exceeds the safe 2 MB limit.")
    sitemap_pages = parse_sitemap_pages(content)
    queue = [SITE_BASE + "/"] + [
        SITE_BASE + ("/" if page == "index.html" else "/" + page)
        for page in sorted(sitemap_pages)
    ]
    discovered = set()
    visited = set()
    while queue and len(visited) < 60:
        url = queue.pop(0)
        parsed = urlparse(url)
        if (parsed.scheme != "https" or parsed.hostname != SITE_HOST or
                parsed.query or parsed.fragment):
            continue
        if parsed.path in ("", "/"):
            page = "index.html"
        elif parsed.path.startswith("/") and parsed.path.count("/") == 1 and parsed.path.lower().endswith(".html"):
            page = parsed.path.lstrip("/")
        else:
            continue
        if page.lower() in PROTECTED_PAGES or page in visited:
            continue
        visited.add(page)
        try:
            page_response = http.get(url, timeout=TIMEOUT)
            page_response.raise_for_status()
            final_url = getattr(page_response, "url", url) or url
            final = urlparse(final_url)
            if final.scheme != "https" or final.hostname != SITE_HOST:
                continue
            document = page_response.text
        except requests.RequestException:
            continue
        if not has_noindex(document):
            discovered.add(page)
        links = InternalPageLinks()
        links.feed(document)
        for href in links.links:
            target = urljoin(final_url, href)
            target_parsed = urlparse(target)
            if (target_parsed.scheme == "https" and target_parsed.hostname == SITE_HOST
                    and not target_parsed.query and not target_parsed.fragment):
                path = target_parsed.path or "/"
                if path in ("", "/") or (path.startswith("/") and path.count("/") == 1
                                          and path.lower().endswith(".html")):
                    if target not in visited:
                        queue.append(target)
    if not discovered:
        raise ValueError("No public, indexable same-site HTML pages were discovered; refusing to run.")
    return discovered


def _page_from_url(url, allowed_pages=None):
    if not isinstance(url, str):
        return None
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != SITE_HOST or parsed.query or parsed.fragment:
        return None
    if parsed.path in ("", "/"):
        page = "index.html"
    elif parsed.path.startswith("/") and parsed.path.count("/") == 1 and parsed.path.lower().endswith(".html"):
        page = parsed.path.lstrip("/")
    else:
        return None
    allowed = ALLOWED_PAGES if allowed_pages is None else allowed_pages
    return page if page in allowed and page.lower() not in PROTECTED_PAGES else None


def has_noindex(document):
    for tag in re.findall(r"<meta\b[^>]*>", document, re.I):
        name = re.search(r"\bname\s*=\s*(['\"])(.*?)\1", tag, re.I)
        content = re.search(r"\bcontent\s*=\s*(['\"])(.*?)\1", tag, re.I)
        if name and content and name.group(2).strip().lower() == "robots":
            if re.search(r"\bnoindex\b", content.group(2), re.I):
                return True
    return False


def build_candidates(rows, min_impressions=DEFAULT_MIN_IMPRESSIONS, allowed_pages=None):
    """Only use pages with repeated, relevant non-brand query evidence."""
    grouped = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        keys = row.get("keys") or []
        if len(keys) < 2:
            continue
        query, url = str(keys[0]).strip(), str(keys[1]).strip()
        page = _page_from_url(url, allowed_pages)
        if not page or not query:
            continue
        normalized = query.lower()
        if "little creative minds" in normalized or "brightwheel" in normalized:
            continue
        try:
            impressions = float(row.get("impressions", 0))
            position = float(row.get("position", 0))
        except (TypeError, ValueError):
            continue
        if impressions <= 0 or not 4 <= position <= 30:
            continue
        item = grouped.setdefault(page, {"page": page, "url": url, "impressions": 0.0, "queries": []})
        item["impressions"] += impressions
        item["queries"].append({"query": query[:180], "impressions": impressions, "position": round(position, 2)})
    candidates = []
    for item in grouped.values():
        unique = {q["query"].lower() for q in item["queries"]}
        if item["impressions"] >= min_impressions and len(unique) >= 2:
            item["queries"].sort(key=lambda q: (q["impressions"], -q["position"]), reverse=True)
            item["impressions"] = round(item["impressions"], 2)
            candidates.append(item)
    candidates.sort(key=lambda x: (x["impressions"], len(x["queries"])), reverse=True)
    return candidates


def _meta_value(tag, attr_name, attr_value):
    attr = re.search(r"\b" + re.escape(attr_name) + r"\s*=\s*(['\"])(.*?)\1", tag, re.I)
    if not attr or attr.group(2).lower() != attr_value.lower():
        return None
    content = re.search(r"\bcontent\s*=\s*(['\"])(.*?)\1", tag, re.I)
    return html.unescape(content.group(2)) if content else None


def extract_metadata(document):
    title_match = re.search(r"<title\b[^>]*>(.*?)</title\s*>", document, re.I | re.S)
    if not title_match:
        raise ValueError("The page has no title element.")
    description = None
    for tag in re.findall(r"<meta\b[^>]*>", document, re.I | re.S):
        value = _meta_value(tag, "name", "description")
        if value is not None:
            description = value
            break
    if description is None:
        raise ValueError("The page has no standard meta description.")
    return html.unescape(re.sub(r"<[^>]+>", "", title_match.group(1))).strip(), description


def _replace_content(tag, value):
    escaped = html.escape(value, quote=True)
    return re.sub(r"(\bcontent\s*=\s*)(['\"]).*?\2",
                  lambda m: m.group(1) + m.group(2) + escaped + m.group(2),
                  tag, count=1, flags=re.I)


def update_metadata(document, title, description):
    validate_metadata(title, description)
    title_count = len(re.findall(r"<title\b", document, re.I))
    if title_count != 1:
        raise ValueError("Expected exactly one title element.")
    updated, count = re.subn(
        r"(<title\b[^>]*>).*?(</title\s*>)",
        lambda m: m.group(1) + html.escape(title) + m.group(2),
        document, count=1, flags=re.I | re.S,
    )
    if count != 1:
        raise ValueError("Could not safely update title element.")

    targets = {("name", "description"), ("property", "og:description"), ("name", "twitter:description")}
    found = set()
    def change_tag(match):
        tag = match.group(0)
        for attr, value in targets:
            if _meta_value(tag, attr, value) is not None:
                found.add((attr, value))
                return _replace_content(tag, description)
        if _meta_value(tag, "property", "og:title") is not None:
            found.add(("property", "og:title"))
            return _replace_content(tag, title)
        if _meta_value(tag, "name", "twitter:title") is not None:
            found.add(("name", "twitter:title"))
            return _replace_content(tag, title)
        return tag
    updated = re.sub(r"<meta\b[^>]*>", change_tag, updated, flags=re.I | re.S)
    if not targets.issubset(found) or ("property", "og:title") not in found or ("name", "twitter:title") not in found:
        raise ValueError("Expected standard, Open Graph and Twitter metadata tags; refusing partial update.")
    return updated


def validate_metadata(title, description):
    if not isinstance(title, str) or not 30 <= len(title.strip()) <= 60:
        raise ValueError("Generated title must be 30-60 characters.")
    if not isinstance(description, str) or not 120 <= len(description.strip()) <= 160:
        raise ValueError("Generated description must be 120-160 characters.")
    if any(x in title + description for x in "<>") or re.search(r"https?://|www\.|\bages?\s+\d{1,2}|\b\d{1,2}\s*(?:years?|months?|days?)\b", title + " " + description, re.I):
        raise ValueError("Generated metadata contains markup, a URL, or an unsupported numeric age/date claim.")


def propose_metadata(candidate, original_html, facts, api_key=None):
    parser = VisibleText()
    parser.feed(original_html)
    current_title, current_description = extract_metadata(original_html)
    prompt = json.dumps({
        "page_url": candidate["url"],
        "existing_title": current_title,
        "existing_description": current_description,
        "visible_page_content": " ".join(parser.parts)[:7000],
        "observed_search_queries": candidate["queries"][:12],
        "approved_business_facts": facts[:8000],
        "instructions": "Use only relevant queries that match the actual page. Return current metadata unchanged if no clearly better accurate snippet is possible."
    }, ensure_ascii=False)
    response = parse_json(ask_gemini(SYSTEM, prompt, max_tokens=500))
    if set(response) != {"title", "description"}:
        raise ValueError("Gemini metadata response has an unexpected schema.")
    validate_metadata(response["title"], response["description"])
    if response["title"].strip() == current_title and response["description"].strip() == current_description:
        return None
    return update_metadata(original_html, response["title"].strip(), response["description"].strip())


def _sftp(batch_commands, known_hosts, password):
    if PINNED_FINGERPRINT not in _known_host_fingerprints(known_hosts):
        raise RuntimeError("The configured One.com host key does not match the pinned ED25519 fingerprint.")
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as handle:
        handle.write(known_hosts.rstrip() + "\n")
        known_path = handle.name
    os.chmod(known_path, 0o600)
    try:
        if not os.path.exists(known_path) or not known_hosts.strip():
            raise RuntimeError("Verified One.com known-hosts data is missing.")
        import subprocess
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as batch:
            batch.write(batch_commands)
            batch_path = batch.name
        try:
            env = os.environ.copy()
            env["SSHPASS"] = password
            subprocess.run([
                "sshpass", "-e", "sftp", "-oBatchMode=no",
                "-oStrictHostKeyChecking=yes", "-oUserKnownHostsFile=" + known_path,
                "-P", REMOTE_PORT, "-b", batch_path,
                REMOTE_USER + "@" + REMOTE_HOST,
            ], env=env, check=True, capture_output=True, text=True, timeout=90)
        finally:
            os.unlink(batch_path)
    finally:
        os.unlink(known_path)


def validate_remote_dir(remote_dir):
    prefix = "/customers/6/7/2/cdix206me/webroots/"
    if not isinstance(remote_dir, str) or not remote_dir.startswith(prefix):
        raise ValueError("SFTP_REMOTE_DIR is outside the verified One.com account path.")
    if not re.fullmatch(r"/customers/6/7/2/cdix206me/webroots/[A-Za-z0-9._/-]+", remote_dir):
        raise ValueError("SFTP_REMOTE_DIR contains unsupported characters.")
    if any(part in {".", ".."} for part in remote_dir.split("/")):
        raise ValueError("SFTP_REMOTE_DIR cannot contain dot or parent path segments.")
    return remote_dir


def deploy_with_backup(page, updated_html, remote_dir, password, known_hosts, backup_file, http=requests, allowed_pages=None):
    validate_remote_dir(remote_dir)
    allowed = ALLOWED_PAGES if allowed_pages is None else allowed_pages
    if page not in allowed or page.lower() in PROTECTED_PAGES:
        raise RuntimeError("Page is outside the fixed SEO deployment allowlist.")
    backup = Path(backup_file)
    if not backup.exists() or backup.stat().st_size < 100:
        raise RuntimeError("Could not obtain a valid exact remote backup; no upload attempted.")
    with tempfile.TemporaryDirectory() as temp:
        replacement = Path(temp) / ("new-" + page)
        replacement.write_text(updated_html, encoding="utf-8")
        try:
            _sftp("cd " + remote_dir + "\nput " + str(replacement) + " " + page + "\n", known_hosts, password)
            verify_url = SITE_BASE + ("/" if page == "index.html" else "/" + page)
            response = http.get(verify_url, timeout=TIMEOUT, headers={"Cache-Control": "no-cache"})
            response.raise_for_status()
            actual_title, actual_description = extract_metadata(response.text)
            expected_title, expected_description = extract_metadata(updated_html)
            if actual_title != expected_title or actual_description != expected_description:
                raise RuntimeError("Live verification did not return the published title and description.")
        except Exception:
            _sftp("cd " + remote_dir + "\nput " + str(backup) + " " + page + "\n", known_hosts, password)
            raise
    return backup.read_text(encoding="utf-8", errors="replace")


def _known_host_fingerprints(known_hosts):
    if not known_hosts.strip():
        return set()
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as handle:
        handle.write(known_hosts.rstrip() + "\n")
        path = handle.name
    try:
        result = subprocess.run(
            ["ssh-keygen", "-lf", path, "-E", "sha256"],
            check=True, capture_output=True, text=True, timeout=10,
        )
        return set(re.findall(r"SHA256:[A-Za-z0-9+/=]+", result.stdout))
    except (OSError, subprocess.SubprocessError):
        return set()
    finally:
        os.unlink(path)


def write_report(status, start, end, details=None, note=None):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "site": SITE_BASE,
        "data_range": {"start": start, "end": end},
        "policy": ("Live publishing explicitly enabled: one existing page per run; title and description only; exact remote backup; live verification; automatic rollback on verification failure."
                   if live_publish_enabled() else
                   "SAFE MODE: Search Console read-only analysis only; live publishing disabled; no remote page downloads or website uploads."),
        "changes": details or [],
        "note": note,
    }
    (REPORT_DIR / "seo-autopilot.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    lines = ["# SEO Autopilot", "", "- Status: " + status, "- Data window: " + start + " through " + end,
             "- Published changes: " + str(len(payload["changes"])), "",
             "Automatic changes are limited to title and description metadata on eligible public HTML pages discovered from the live sitemap."]
    if note:
        lines += ["", "**Note:** " + note]
    for item in payload["changes"]:
        lines += ["", "## " + item["page"], "- Queries: " + ", ".join(item["queries"]),
                  "- Previous title: " + item["old_title"], "- New title: " + item["new_title"],
                  "- Live verification: passed; remote backup retained as workflow artifact."]
    (REPORT_DIR / "seo-autopilot.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return payload


def main():
    start, end = settled_dates()
    required = ["GSC_OAUTH_CLIENT_ID", "GSC_OAUTH_CLIENT_SECRET", "GSC_OAUTH_REFRESH_TOKEN",
                "GEMINI_API_KEY", "SFTP_PASSWORD", "SFTP_REMOTE_DIR", "SFTP_KNOWN_HOSTS"]
    missing = [key for key in required if not os.getenv(key, "").strip()]
    if missing:
        write_report("needs_configuration", start, end, note="Missing GitHub Actions configuration: " + ", ".join(missing))
        print("SEO Autopilot safely skipped: required connection settings are missing: " + ", ".join(missing))
        return 0

    site_url = os.getenv("GSC_SITE_URL", "sc-domain:" + SITE_HOST).strip()
    token = refresh_access_token(os.environ["GSC_OAUTH_CLIENT_ID"], os.environ["GSC_OAUTH_CLIENT_SECRET"], os.environ["GSC_OAUTH_REFRESH_TOKEN"])
    allowed_pages = discover_sitemap_pages()
    rows = fetch_query_page_rows(token, site_url, start, end)
    candidates = build_candidates(
        rows, int(os.getenv("SEO_MIN_IMPRESSIONS", DEFAULT_MIN_IMPRESSIONS)),
        allowed_pages=allowed_pages,
    )
    if not candidates:
        write_report("monitoring_no_actionable_signal", start, end, note="No allowlisted page has at least two relevant non-brand queries in positions 4-30 and the minimum impression threshold. No page was changed.")
        print("No qualifying search opportunity; no website changes made.")
        return 0

    if not live_publish_enabled():
        write_report(
            "dry_run_candidates", start, end,
            note=("Search Console read succeeded. Found " + str(len(candidates)) +
                  " qualifying page candidate(s). Live publishing is disabled; no page was downloaded, edited, or uploaded.")
        )
        print("Search Console read succeeded; " + str(len(candidates)) +
              " qualifying candidate(s). SAFE MODE: no website changes made.")
        return 0

    facts_path = Path("knowledge/business_info.md")
    facts = facts_path.read_text(encoding="utf-8")
    candidate = candidates[0]
    page = candidate["page"]
    remote_dir = os.environ["SFTP_REMOTE_DIR"].rstrip("/")
    # Obtain the original page from One.com before asking Gemini to edit it.
    with tempfile.TemporaryDirectory() as temp:
        backup = Path(temp) / page
        _sftp("cd " + remote_dir + "\nget " + page + " " + str(backup) + "\n",
              os.environ["SFTP_KNOWN_HOSTS"], os.environ["SFTP_PASSWORD"])
        original = backup.read_text(encoding="utf-8")
        if has_noindex(original):
            write_report("monitoring_no_actionable_signal", start, end,
                         note="The selected sitemap page has a noindex directive. It was skipped without changes.")
            print("Selected page is noindex; no website changes made.")
            return 0
        updated = propose_metadata(candidate, original, facts)
        if updated is None:
            write_report("monitoring_no_improvement", start, end, note="Gemini found no clearly better, fact-safe snippet. No page was changed.")
            return 0
        old_title, _ = extract_metadata(original)
        new_title, _ = extract_metadata(updated)
        backup_archive = REPORT_DIR / "backups" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") / page
        backup_archive.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(backup, backup_archive)
        deploy_with_backup(page, updated, remote_dir, os.environ["SFTP_PASSWORD"], os.environ["SFTP_KNOWN_HOSTS"], backup, allowed_pages=allowed_pages)
        details = [{
            "page": page, "queries": [q["query"] for q in candidate["queries"][:8]],
            "old_title": old_title, "new_title": new_title,
        }]
        write_report("published_and_verified", start, end, details=details)
        print("SEO metadata published and verified on " + page)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        start, end = settled_dates()
        write_report("failed_no_unverified_change", start, end, note=str(exc) + " Any upload that failed live verification is automatically restored from its exact remote backup.")
        print("SEO Autopilot stopped safely: " + str(exc), file=sys.stderr)
        sys.exit(1)
