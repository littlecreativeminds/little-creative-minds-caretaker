# SEO Opportunity Discovery

## What it does

A weekly, read-only Google Search Console report identifies query/page pairs that already receive impressions. It prioritizes pages with meaningful impressions and average positions near page one, plus pages whose observed click-through rate merits a snippet review.

- Runs every Monday at 14:00 UTC, or manually from GitHub Actions.
- Uses the most recent 28 complete days, ending three days before the run to allow for Search Console reporting delay.
- Requests only query/page dimensions and read-only Search Console access.
- Produces JSON and Markdown reports as workflow artifacts retained for 30 days.
- Uses observed impressions, clicks, CTR and average position. The priority score is a triage heuristic, not predicted search volume, a Google ranking factor, or a guarantee.
- Does not crawl competitors, infer live trends, generate content, edit the sitemap, publish pages, or deploy to One.com.
- Does not change the website or Search Console property.

## One-time Google connection

The scheduled workflow needs an OAuth refresh token authorized for the Search Console read-only scope:

`https://www.googleapis.com/auth/webmasters.readonly`

Add these three values as GitHub Actions repository secrets (never commit them or put them in website/browser code):

- `GSC_OAUTH_CLIENT_ID`
- `GSC_OAUTH_CLIENT_SECRET`
- `GSC_OAUTH_REFRESH_TOKEN`

Optionally set the repository Actions variable `GSC_SITE_URL` to the exact Search Console property URL. The default is `https://littlecreativemindsfl.com/`; URL-prefix and Domain properties must match the exact property registered in Search Console.

If credentials are absent, the workflow succeeds with a `needs_configuration` report explaining what is missing; it does not pretend to have searched. Authentication errors, API errors and quota exhaustion fail visibly. The code makes no attempt to bypass quota limits.

## How to read the report

- **Near page one:** observed average position 1–10. Review whether the existing page answers the query and whether its title/description match search intent.
- **Page two:** observed average position 11–20. Improve the best matching existing page before considering a new page.
- **Snippet review:** observed click-through rate is low relative to a deliberately conservative internal triage curve.
- **Emerging visibility:** the query/page pair has impressions but is not in the other groups.

Review the existing page before creating another page. Avoid duplicate or doorway content and do not create a new page solely because a query appears in the report.

## Cost and safety

This uses the repository's existing GitHub Actions allowance and existing pinned `requests` dependency. Search Console API access is free within Google's applicable quotas; no new paid SEO provider is introduced. OAuth credentials remain in GitHub Actions secrets. The workflow has read-only repository permissions and cannot publish or deploy anything.

The report is currently an Actions artifact, not yet shown in the sister-facing Studio. Studio integration requires the private Studio application and its authentication/storage path to be safely merged and tested first.
