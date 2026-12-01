# Private seasonal theme library

The Studio theme library is a private preview, draft, and guarded activation workspace for 14 visual-only themes.

## Current implementation in this branch
- Lists 14 saved themes: Valentine's Day, St. Patrick's Day, Easter, Mother's Day, Father's Day, Fourth of July, Halloween, Thanksgiving, Christmas, New Year's, Spring, Summer, Fall, and Winter.
- Uses the existing Supabase Studio session and active administrator membership.
- Renders selected visual treatments in a sandboxed, non-interactive homepage iframe.
- Saves selections as private `studio_content_versions` draft records.
- Lets the sister create her own named custom design, adjust all eight palette colors, choose from a safe decorative-symbol list, preview it, and save it privately. Custom palettes remain preview/draft-only until a separate validated public custom-palette activation path is completed.
- Adds an audited theme-state table and administrator-only activation RPC in a new migration.
- Adds a public RPC that exposes only the active theme ID, not Studio settings or customer data.
- Adds a fail-closed visual-only loader to all public HTML pages. If the setting cannot be read or is not allowlisted, the original everyday appearance remains.
- Adds Studio controls for activating a selected theme and restoring the everyday design. The controls remain disabled until the activation RPC is available.
- Records each activation/restoration in a private audit table readable only by Studio administrators.

## Business-function isolation
The public loader only applies a fixed, hard-coded color palette and decorative CSS. It does not rewrite page content, links, scripts, form fields, registration, schedules, class data, checkout, Art Kit orders, signatures, customer records, policies, or integrations. The protected everyday design is the default state (`none`).

## Production database safety
The connected Supabase organization currently exposes only the existing production project; no separate staging project is available. The migration has therefore not been executed against the live database. Validate it in a dedicated staging project first, or schedule an explicitly approved production change after a fresh database backup and rollback plan.

## Not yet live
The migration has been staged in this branch but has **not** been applied to the production Supabase project. The public loader and Studio UI have **not** been deployed to One.com. Therefore, public activation remains unavailable until the migration is reviewed/applied and the website assets are deployed together.

## Required release sequence
1. Complete CI and code review on this pull request.
2. Apply the migration to a non-production/test Supabase environment and verify public getter, authenticated setter, role denial, audit rows, and everyday restoration.
3. Test the full site in desktop and mobile browsers, especially iPhone Safari. Verify every public page, registration, checkout links, parent forms, and all existing integrations.
4. Back up the production database and website before rollout.
5. Apply the reviewed migration to production.
6. Deploy the Studio page through the verified `studio-deploy.yml` workflow and the public pages/loader through the new `seasonal-theme-deploy.yml` workflow. Both require strict SSH host-key verification; the seasonal workflow defaults to dry-run and requires confirmation that the migration is applied. Never bypass host verification.
7. Confirm the public site still defaults to the everyday theme, then activate one theme and restore it. Verify the audit log and all business flows.
8. Keep a documented rollback that restores `none` and the previous website backup.

The One.com production deployment remains blocked until its official ED25519 host key is verified.
