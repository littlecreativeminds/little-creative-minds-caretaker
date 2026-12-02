"""Discover actionable SEO opportunities from Google Search Console (read-only).

The report is based on observed impressions, clicks, CTR and average position.
It is not a keyword-volume or trend forecast. No website files are changed.
"""
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
API_ROOT = "https://searchconsole.googleapis.com/webmasters/v3"
DEFAULT_SITE_URL = "https://littlecreativemindsfl.com/"
REPORT_DIR = Path("reports")
PAGE_SIZE = 25000
TIMEOUT = (10, 35)


def period_dates(today=None):
    """Use the last 28 complete days, excluding the usual Search Console lag."""
    today = today or date.today()
    end = today - timedelta(days=3)
    start = end - timedelta(days=27)
    return start.isoformat(), end.isoformat()


def refresh_access_token(client_id, client_secret, refresh_token, http=requests):
    response = http.post(
        TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=TIMEOUT,
    )
    response.raise_for_status()
    token = response.json().get("access_token")
    if not token:
        raise RuntimeError("Google OAuth refresh response did not contain an access token.")
    return token


def fetch_search_analytics(access_token, site_url, start_date, end_date, http=requests):
    """Fetch query/page performance rows using the read-only Search Console API."""
    endpoint = API_ROOT + "/sites/" + quote(site_url, safe="") + "/searchAnalytics/query"
    headers = {"Authorization": "Bearer " + access_token}
    rows = []
    start_row = 0
    while True:
        response = http.post(
            endpoint,
            headers=headers,
            json={
                "startDate": start_date,
                "endDate": end_date,
                "dimensions": ["query", "page"],
                "type": "web",
                "aggregationType": "auto",
                "rowLimit": PAGE_SIZE,
                "startRow": start_row,
            },
            timeout=TIMEOUT,
        )
        if response.status_code == 429:
            raise RuntimeError("Google Search Console quota/rate limit reached (HTTP 429). Try the next scheduled run.")
        response.raise_for_status()
        batch = response.json().get("rows", [])
        rows.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
        start_row += PAGE_SIZE
    return rows


def expected_ctr(position):
    """Conservative heuristic for triage only; not a Google ranking benchmark."""
    if position <= 1:
        return 0.28
    if position <= 2:
        return 0.16
    if position <= 3:
        return 0.10
    if position <= 5:
        return 0.06
    if position <= 10:
        return 0.025
    if position <= 20:
        return 0.008
    return 0.002


def build_opportunities(rows):
    """Rank observed query/page pairs; omit rows too sparse to be actionable."""
    opportunities = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        keys = row.get("keys") or []
        if len(keys) < 2:
            continue
        query, page = str(keys[0]).strip(), str(keys[1]).strip()
        if not query or not page:
            continue
        try:
            clicks = max(0, float(row.get("clicks", 0)))
            impressions = max(0, float(row.get("impressions", 0)))
            ctr = max(0.0, float(row.get("ctr", 0)))
            position = max(0.0, float(row.get("position", 0)))
        except (TypeError, ValueError):
            continue
        if impressions < 10 or position <= 0:
            continue

        gap = max(0.0, expected_ctr(position) - ctr)
        # Weighted only from observed impressions and position/CTR; no forecast.
        score = impressions * (1.0 + min(position, 30) / 30.0) * (1.0 + min(gap, 0.28))
        if position <= 10:
            reason = "Near page one: improve relevance, title and snippet alignment."
            category = "near_page_one"
        elif position <= 20:
            reason = "Page-two visibility: strengthen the most relevant existing page."
            category = "page_two"
        elif ctr < expected_ctr(position) * 0.5:
            reason = "Low observed click-through rate: review search intent and snippet clarity."
            category = "snippet_review"
        else:
            reason = "Growing visibility: review whether the existing page fully answers this query."
            category = "emerging_visibility"

        opportunities.append({
            "query": query[:240],
            "page": page[:1000],
            "clicks": round(clicks, 2),
            "impressions": round(impressions, 2),
            "ctr": round(ctr, 5),
            "average_position": round(position, 2),
            "category": category,
            "reason": reason,
            "priority_score": round(score, 2),
        })

    opportunities.sort(key=lambda item: (item["priority_score"], item["impressions"]), reverse=True)
    # Keep the report actionable and compact; source rows remain unmodified.
    return opportunities[:100]


def write_report(opportunities, start_date, end_date, status="complete", note=None):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "source": "Google Search Console Search Analytics API",
        "site": os.getenv("GSC_SITE_URL", DEFAULT_SITE_URL),
        "date_range": {"start": start_date, "end": end_date},
        "method_note": "Observed query/page data only. Priority is a triage heuristic, not a search-volume forecast or ranking guarantee.",
        "opportunity_count": len(opportunities),
        "opportunities": opportunities,
        "note": note,
    }
    (REPORT_DIR / "seo-opportunities.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    lines = [
        "# Search Console SEO opportunities",
        "",
        "- Status: " + status,
        "- Site: " + report["site"],
        "- Data window: " + start_date + " through " + end_date,
        "- Opportunities: " + str(len(opportunities)),
        "- Generated: " + report["generated_at"],
        "",
        "These are observed Search Console query/page pairs, not predicted search volume or guaranteed ranking opportunities.",
    ]
    if note:
        lines += ["", "**Note:** " + note]
    for index, item in enumerate(opportunities[:30], 1):
        lines += [
            "",
            "## " + str(index) + ". " + item["query"],
            "- Existing page: " + item["page"],
            "- Impressions: " + str(item["impressions"]),
            "- Clicks: " + str(item["clicks"]),
            "- CTR: " + str(round(item["ctr"] * 100, 2)) + "%",
            "- Average position: " + str(item["average_position"]),
            "- Priority: " + item["category"],
            "- Suggested review: " + item["reason"],
        ]
    (REPORT_DIR / "seo-opportunities.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def main():
    start_date, end_date = period_dates()
    client_id = os.getenv("GSC_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.getenv("GSC_OAUTH_CLIENT_SECRET", "").strip()
    refresh_token = os.getenv("GSC_OAUTH_REFRESH_TOKEN", "").strip()
    site_url = os.getenv("GSC_SITE_URL", DEFAULT_SITE_URL).strip()

    if not all((client_id, client_secret, refresh_token)):
        write_report(
            [], start_date, end_date, status="needs_configuration",
            note="Read-only Google OAuth credentials are not configured. Add GSC_OAUTH_CLIENT_ID, GSC_OAUTH_CLIENT_SECRET and GSC_OAUTH_REFRESH_TOKEN as GitHub Actions secrets to enable discovery.",
        )
        print("Search Console discovery skipped safely: OAuth credentials are not configured.")
        return 0

    token = refresh_access_token(client_id, client_secret, refresh_token)
    rows = fetch_search_analytics(token, site_url, start_date, end_date)
    opportunities = build_opportunities(rows)
    report = write_report(opportunities, start_date, end_date)
    print("Search Console discovery completed: " + str(report["opportunity_count"]) + " observed opportunities.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print("Search Console discovery failed: " + str(exc), file=sys.stderr)
        sys.exit(1)
