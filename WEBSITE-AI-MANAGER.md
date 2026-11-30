# Website AI Manager

## Components
- Website Caretaker: existing live uptime and asset monitoring on its existing 15-minute and weekly schedule.
- SEO Audit: daily, read-only analysis of tracked HTML pages for titles, descriptions, H1 structure, canonical tags, missing image alt attributes, noindex directives, broken local links and JSON-LD opportunities.
- AI Site Editor: existing daily one-page suggestion workflow. Proposed edits are submitted as a pull request for review.
- One.com deployment: existing workflow deploys site changes only after merge to main and successful safety tests.

## Permission boundaries
- The SEO audit never modifies or deploys website files.
- AI edits remain proposals in pull requests; do not enable automatic PR merging.
- Do not automatically change forms, scripts, registration/payment behavior, prices, legal/policy text, brand identity, layout, navigation or page deletion.
- Keep Git history as rollback mechanism and retain SFTP delete_remote_files=false.
- Deploy only after tests pass and an authorized human approves the pull request.

## Schedule
- Live technical checks: existing caretaker schedule.
- SEO audit: daily at 12:30 UTC.
- AI suggestions: existing daily pull-request workflow.
- Live deployment: only after approved merge to main.

## Reports and future integrations
The SEO audit stores Markdown and JSON reports as a 90-day Actions artifact. It does not guarantee Google rankings. Google Search Console and Analytics integration requires separate authorized API credentials. Email alerts require an approved destination and credentials. No new secrets are needed for the read-only audit.
