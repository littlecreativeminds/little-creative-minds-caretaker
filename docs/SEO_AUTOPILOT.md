# SEO Autopilot

## Operating mode

This is an unattended, weekly optimizer. It runs every Tuesday at 15:00 UTC and can also be started manually. There is no per-page approval step for the narrowly allowlisted metadata changes described below.

It reads the latest 90 complete days of Google Search Console query/page data, excluding the last three days because Search Console data is delayed. It only considers six existing public pages: home, about, classes, contact, FAQ and pricing.

A page qualifies only when it has:
- At least two distinct, non-brand query phrases relevant to the page.
- Query positions from 4 through 30.
- At least 20 combined impressions in the analysis window.

The system uses Gemini to rewrite only the page title and meta description. It must preserve verified business facts and may return the existing snippet unchanged. At most one page is changed per run.

## Automatic publication and rollback

When a better fact-safe snippet is produced:
1. The workflow downloads the exact current remote HTML from One.com.
2. It changes only the title, standard description, Open Graph title/description and Twitter title/description.
3. It uploads the single allowlisted HTML file over SFTP using strict host verification and the pinned ED25519 fingerprint.
4. It requests the live URL and verifies that the new title and description are being served.
5. If upload or live verification fails, it restores the exact downloaded backup automatically.
6. The run report is retained as a GitHub Actions artifact for 90 days.

No human approval is requested for these limited metadata changes. The system does not edit body copy, navigation, scripts, CSS, schema, canonical URLs, robots directives, forms, registration, schedules, prices, payments, policies, customer data, or any other public files. It does not create new pages or alter the sitemap.

## Required one-time GitHub Actions configuration

The workflow needs these repository secrets:
- `GSC_OAUTH_CLIENT_ID`
- `GSC_OAUTH_CLIENT_SECRET`
- `GSC_OAUTH_REFRESH_TOKEN` (authorized for `https://www.googleapis.com/auth/webmasters.readonly`)
- `GEMINI_API_KEY`
- `SFTP_PASSWORD`

And these repository Actions variables:
- `SFTP_REMOTE_DIR` (the exact One.com webroot directory)
- `SFTP_KNOWN_HOSTS` (the verified ED25519 known-host entry for `ssh.cdix206me.service.one`)
- Optional `GSC_SITE_URL` (defaults to `sc-domain:littlecreativemindsfl.com`)
- Optional `GEMINI_MODEL` and `GEMINI_FALLBACK_MODEL`

Missing configuration causes a visible `needs_configuration` report and no connection or website change. The workflow never prints secret values. It uses the existing requests dependency, Gemini credential, GitHub Actions and One.com connection; it does not add a paid SEO provider.

## Important limits

- Search Console data is first-party evidence of queries that already reached the site; it is not a complete keyword-volume database or a live trend feed.
- This version does not use Google Search grounding because grounded search calls may incur separate charges. No paid trend API is enabled.
- It optimizes existing snippets only. It does not mass-produce new landing pages, change business claims, or promise rankings.
- Low traffic means the system may correctly make no changes for weeks. This is preferable to changing pages based on weak or irrelevant evidence.
- A ranking improvement is never guaranteed. Google controls indexing and ranking; monitor clicks, impressions, conversions and actual business outcomes.
