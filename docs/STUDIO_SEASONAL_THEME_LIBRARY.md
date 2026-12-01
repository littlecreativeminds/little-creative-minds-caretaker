# Private seasonal theme library

The Studio theme library is a private draft-and-preview workspace, not a production theme switch.

## Current behavior
- Lists the 14 themes from the reviewed holiday theme package.
- Uses the existing Supabase Studio session and `studio_admins` membership check.
- Renders the selected visual palette in a sandboxed homepage iframe with page scripts disabled.
- Saves theme selections to `studio_content_versions` as private draft records.
- Allows a saved theme draft to be reopened for preview.
- Keeps the everyday homepage as the default preview.

## Explicitly not enabled
- No theme is activated on the public website.
- No database schema or public-site HTML is changed by this feature.
- No registration, class scheduling, payment, Art Kit, parent form, signature, customer record, or integration logic is modified.
- The preview does not prove that every browser/device renders every theme correctly.

## Production activation requirements
Before enabling a public theme switch, implement and review:
1. A minimal public-readable active-theme setting that exposes only a validated theme ID (not private Studio settings).
2. An authenticated, role-checked activation operation for Studio administrators.
3. An audit trail recording who activated/restored which theme and when.
4. A one-action restore to the protected everyday baseline.
5. A loader added to every relevant public page that loads only allowlisted visual CSS.
6. Tests proving the theme layer cannot change forms, navigation destinations, checkout, class data, registration, signatures, or integrations.
7. Browser QA on iPhone, Android, tablet, and desktop, including no-JavaScript fallback and accessibility checks.

The One.com production deployment remains separate and must retain strict SSH host-key verification.
