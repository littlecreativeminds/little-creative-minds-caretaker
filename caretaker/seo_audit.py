"""Read-only SEO audit for the static website. Never edits or deploys files."""
import json
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

SITE_DIR = Path("site")
# These pages intentionally remain out of search until their draft/owner-only content is ready.
EXPECTED_NOINDEX_PAGES = {
    "404.html", "register.html", "make-at-home.html",
    "safety.html", "what-to-expect.html",
}
REPORT_DIR = Path("reports")


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = []
        self.in_title = False
        self.description = ""
        self.canonical = ""
        self.h1 = 0
        self.images = []
        self.links = []
        self.noindex = False
        self.json_ld = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = (a.get("name") or "").lower()
            if name == "description":
                self.description = a.get("content", "").strip()
            if name == "robots":
                value = a.get("content", "").lower()
                self.noindex = "noindex" in value or "none" in value
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical = a.get("href", "").strip()
        elif tag == "h1":
            self.h1 += 1
        elif tag == "img":
            self.images.append((a.get("src", ""), a.get("alt")))
        elif tag == "a" and a.get("href"):
            self.links.append((a["href"].strip(), (a.get("rel") or "").lower().split()))
        elif tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self.json_ld += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title and data.strip():
            self.title.append(data.strip())


def local_target(page, href):
    parsed = urlparse(href)
    if parsed.scheme in ("mailto", "tel", "sms", "javascript", "data") or href.startswith("#"):
        return None
    if parsed.scheme in ("http", "https") and parsed.netloc not in ("littlecreativemindsfl.com", "www.littlecreativemindsfl.com"):
        return None
    if parsed.netloc and parsed.netloc not in ("littlecreativemindsfl.com", "www.littlecreativemindsfl.com"):
        return None
    raw = parsed.path
    if not raw:
        return None
    target = (SITE_DIR / raw.lstrip("/")) if raw.startswith("/") else (page.parent / raw)
    target = target.resolve()
    try:
        target.relative_to(SITE_DIR.resolve())
    except ValueError:
        return None
    return target / "index.html" if target.is_dir() else target


def audit_page(page):
    findings = []
    try:
        source = page.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return [{"severity": "error", "code": "read_error", "message": str(exc)}]
    p = Parser()
    p.feed(source)
    title = " ".join(p.title)
    if not title:
        findings.append(("high", "missing_title", "Missing title tag."))
    elif len(title) > 60:
        findings.append(("medium", "long_title", f"Title is {len(title)} characters; review for concise search display."))
    if not p.description:
        findings.append(("high", "missing_description", "Missing meta description."))
    elif len(p.description) > 160:
        findings.append(("low", "long_description", f"Description is {len(p.description)} characters."))
    if p.h1 == 0:
        findings.append(("medium", "missing_h1", "No H1 heading found."))
    elif p.h1 > 1:
        findings.append(("low", "multiple_h1", f"{p.h1} H1 headings found; review heading hierarchy."))
    if not p.canonical:
        findings.append(("low", "missing_canonical", "No canonical URL found; assess whether one is needed."))
    for src, alt in p.images:
        if alt is None:
            findings.append(("medium", "missing_alt", f"Image lacks alt attribute: {src or '(no src)'}"))
    if p.noindex and page.name.lower() not in EXPECTED_NOINDEX_PAGES:
        findings.append(("high", "noindex", "Page has a noindex directive; verify this is intentional for this public page."))
    for href, rel in p.links:
        if "nofollow" in rel:
            continue
        target = local_target(page, href)
        if target and not target.exists():
            findings.append(("medium", "broken_internal_link", f"Missing local target: {href}"))
    if not p.json_ld:
        findings.append(("low", "no_json_ld", "No JSON-LD structured data found; assess relevant schema opportunities."))
    return [{"severity": s, "code": c, "message": m} for s, c, m in findings]


def main():
    pages = sorted(p for p in SITE_DIR.rglob("*.html") if p.is_file())
    results = [{"page": p.relative_to(SITE_DIR).as_posix(), "findings": audit_page(p)} for p in pages]
    counts = {level: sum(1 for page in results for item in page["findings"] if item["severity"] == level) for level in ("high", "medium", "low", "error")}
    report = {"generated_at": datetime.now(timezone.utc).isoformat(), "site": "https://littlecreativemindsfl.com", "pages_audited": len(results), "finding_counts": counts, "pages": results, "policy": "Read-only audit; no site files changed or deployed."}
    REPORT_DIR.mkdir(exist_ok=True)
    (REPORT_DIR / "seo-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    lines = ["# Little Creative Minds SEO Audit", "", f"Generated: {report['generated_at']}", f"Pages audited: {len(results)}", "", "## Finding counts"]
    lines += [f"- {key}: {value}" for key, value in counts.items()]
    for page in results:
        lines += ["", "## " + page["page"], ""]
        lines += [f"- **{x['severity'].upper()} — {x['code']}**: {x['message']}" for x in page["findings"]] or ["No findings from configured checks."]
    lines += ["", report["policy"]]
    (REPORT_DIR / "seo-audit.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
