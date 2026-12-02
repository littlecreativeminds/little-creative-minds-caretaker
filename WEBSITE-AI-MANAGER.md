# Website AI Manager

## Components
- Website Caretaker: live uptime and asset monitoring every 15 minutes, weekly, and after updates to main. Failures open one GitHub incident and send one owner email per incident when mail credentials are configured; repeated failures update the same incident, and a successful check closes it.
- SEO Audit: daily, read-only analysis of tracked HTML pages for titles, descriptions, H1 structure, canonical tags, missing image alt attributes, noindex directives, broken local links and JSON-LD opportunities.
- AI Site Editor: daily one-page SEO maintenance. It can propose only existing page-title, meta-description and image-alt value changes; its workflow runs the full test suite, auto-merges only its own SEO-only pull request, then dispatches the One.com deploy workflow.
- One.com deployment: existing workflow deploys site changes only after merge to main and successful safety tests.

## Permission boundaries
- The SEO audit never modifies or deploys website files.
- AI auto-publishing is limited to existing SEO metadata and image-alt values. All other website changes remain outside its allowlist and require human review.
- Do not automatically change forms, scripts, registration/payment behavior, prices, legal/policy text, brand identity, layout, navigation or page deletion.
- Keep Git history as rollback mechanism and retain SFTP delete_remote_files=false.
- Automatic SEO deployments occur only after the full safety suite passes; unrelated site changes still require an authorized human merge. The deploy workflow preserves remote files (delete_remote_files=false).

## Schedule
- Live technical checks: existing caretaker schedule.
- SEO audit: daily at 12:30 UTC.
- AI SEO editing: daily, plus after changes to its workflow, editor logic, Gemini client, or approved business facts. Website content changes from the editor do not retrigger it.
- Live deployment: after a validated SEO-only auto-merge or an authorized human merge to main.

## Intentional indexing exclusions

The 404, registration, Make at Home, safety, and What to Expect pages remain `noindex` while they are error/transactional pages or contain owner-only/draft placeholders. The audit treats these as intentional; remove `noindex` only after the owner confirms the page is ready for public search.

## Reports and future integrations
The SEO audit stores Markdown and JSON reports as a 90-day Actions artifact. It does not guarantee Google rankings. Google Search Console and Analytics integration requires separate authorized API credentials. Email alerts require an approved destination and credentials. No new secrets are needed for the read-only audit.
