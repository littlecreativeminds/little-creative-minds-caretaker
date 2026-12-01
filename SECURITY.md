# Security Policy — Little Creative Minds

## Security Guardian operating rules

The AI Security Guardian is designed to detect, explain, and safely propose fixes. It must use a least-privilege approach.

### Allowed without additional approval

- Run read-only security checks against repository code and dependency manifests.
- Detect accidentally committed credentials and report their file locations without printing secret values.
- Open or update a GitHub issue describing a finding.
- Create a dedicated branch and a pull request for a narrowly scoped, low-risk code or dependency fix.
- Run the existing automated test suite and attach scan reports.

### Approval required

The Guardian must not independently:

- Merge a security pull request or deploy any change to the live website.
- Change DNS, nameservers, Cloudflare settings, hosting configuration, or production files.
- Rotate, reveal, or replace passwords, API keys, tokens, or other credentials.
- Change authentication, account permissions, payment flows, customer data handling, or email delivery.
- Delete files, data, backups, accounts, or user content.
- Run intrusive penetration tests against the live website.

### Severity and response

- **Critical / High:** Create an urgent incident, preserve evidence, and notify the owner. Do not attempt a production fix.
- **Medium:** Explain the impact and propose a reviewed pull request where a safe fix is clear.
- **Low:** A narrowly scoped fix may be prepared on a separate branch and submitted as a pull request. Tests must pass; merging remains a human decision.
- **Informational:** Record the finding and recommended follow-up.

### Required pull request notes

Every security pull request should explain the finding, affected files or dependencies, proposed change, test results, possible side effects, and rollback approach.

## Reporting a vulnerability

Do not publish passwords, API keys, customer information, or exploit details in an issue. Report suspected vulnerabilities privately to the repository owner.

## Public website observation checks

The scheduled/manual Guardian workflow performs a read-only homepage check. It follows redirects only when every redirect remains HTTPS on one of the explicitly approved Little Creative Minds hostnames, using the standard HTTPS port. A redirect to another host, a non-HTTPS URL, or a non-standard port is blocked before it is followed.

- The check does not crawl pages, submit forms, authenticate, or attempt exploitation.
- Pull-request validation does not contact the live website.
- Public website checks and report uploads run only on the trusted `main` branch. Manually dispatching the workflow against another branch will not contact production.
- Missing headers are reported for review. They do not automatically fail the check or prove compromise.
- A failed homepage request or blocked/unapproved redirect fails the website observation step.
- A Markdown report is saved as a GitHub Actions artifact for up to 30 days.
- Do not automatically add or change response headers. In particular, Content Security Policy and HSTS changes require compatibility review and owner approval.
- This is a basic availability/header observation, not a penetration test or complete security audit.
