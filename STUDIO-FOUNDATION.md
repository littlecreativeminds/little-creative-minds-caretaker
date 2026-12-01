# Little Creative Minds Studio — Foundation Plan

Status: planning and isolated development only
Development branch: `studio-foundation`
Production branch: `main`
Production site: https://littlecreativemindsfl.com/

## Product goal

Build a private, phone-friendly Studio inside the existing website. It is a guided AI website manager for authorized family/team members, not a general-purpose code editor.

A user should be able to describe a desired change in plain language, upload images, select a page/section, see a real preview, and publish only after validation and explicit approval.

## Confirmed login arrangement

- Use one shared Studio login email for both the owner and sister: `littlecreativemindsllc@gmail.com`.
- Do not create a second Studio login for `Flwinterpark@gmail.com`.
- The shared account will have master-administrator permissions so either authorized person can continue managing the Studio if the other is unavailable.
- Because both people use the same account, the system cannot reliably distinguish which person performed an action. Audit records will identify the shared account, not an individual. Separate permissions and individual attribution would require separate sign-in identities.
- Email address is a configuration reference only. No password or authentication secret belongs in GitHub.
- The existing Supabase Auth account `littlecreativemindsllc@gmail.com` has been reused as the shared Studio identity; no duplicate account is needed.

## Confirmed repository facts

- The public site is in `site/` and is deployed by the existing One.com workflow after changes reach `main`.
- The homepage currently contains Christmas-light markup/styles directly in `site/index.html`, marked by `XMAS-LIGHTS-START` and `XMAS-LIGHTS-END`.
- The homepage contains an Owner login link to `admin.html`; that target was not present in the inspected site directory listing.
- The existing `hub/site_editor.py` is deliberately restricted to SEO metadata and image-alt edits. It must not be widened into an unrestricted publisher.
- The existing website context code knows that live class listings are fetched from Supabase; the static classes-page placeholder is not the source of truth.
- The repository already contains Supabase Edge Functions and migrations, but the Studio must be added without changing or weakening existing receptionist, registration, payment, or parent-signature behavior.

## Security and publishing rules

1. Keep all Studio work on `studio-foundation` until reviewed and tested. Never deploy this branch directly to production.
2. Use Supabase Auth for sign-in. Enforce authorization server-side with an explicit allowlist/role table and Row Level Security. Hiding buttons in the browser is not authorization.
3. Never place a Supabase service-role key, GitHub token, AI provider key, or deployment credential in browser code.
4. Keep the existing AI SEO editor's narrow allowlist intact. Studio AI actions will use separate server-side validation.
5. AI output is a proposal, never an automatic live change. Show a preview and a clear diff; require a human publish action.
6. Preserve registration forms, payment URLs, checkout, parent signatures, class data, legal pages, navigation, and current SEO metadata unless an owner explicitly approves a specific change.
7. Keep a versioned backup/audit record and provide rollback for every published content/design change.
8. Do not expose the Studio route publicly until authentication and authorization are implemented and tested.
9. Protect the shared mailbox with strong unique authentication and recovery options, since access to it controls the shared Studio identity.

## Planned milestones

### M0 — Foundation and inventory
- Confirm live site versus repository differences.
- Confirm Supabase project/auth configuration and existing storage buckets/policies.
- Identify current homepage seasonal decoration markup and all live asset paths.
- Identify deployment workflow constraints.

### M1 — Secure Studio shell
- Add a private `/studio/` interface matching the existing Nunito font and brand palette.
- Supabase Auth sign-in and sign-out.
- Shared master-administrator account enforced server-side.
- Mobile-first dashboard and safe empty states.

### M2 — Safe content controls
- Seasonal decoration presets (Christmas, Halloween, Fourth of July, Valentine's Day, none, custom).
- Photo upload, alt text, crop/placement metadata.
- Approved editable text and announcement blocks.
- Preview before publish; immutable version history and rollback.

### M3 — AI design assistant
- Plain-language requests translated into structured, allowlisted design/content operations.
- Generated visual assets only after user approval.
- No unrestricted HTML/JS execution or arbitrary file edits.
- Diff, accessibility checks, mobile preview, and regression checks before publishing.

### M4 — SEO and quality assistant
- Read-only SEO diagnostics plus recommendations.
- Search Console integration only through already-authorized credentials/connection.
- Clearly distinguish technical checks from actual Google performance/rankings.
- Never promise rankings or auto-change protected pages.

### M5 — Controlled publishing
- Publish only approved, validated changes.
- Keep static-site deployment and Supabase content changes distinct.
- Verify the live result after deployment and preserve rollback.

## Implementation progress

### Completed on `studio-foundation`
- Confirmed the website's public Supabase project reference from `site/assets/config.js`: `jnvojxtmjmiacifwznfo`.
- Confirmed the public site deploy workflow only deploys `site/**` after changes reach `main`; Studio branch changes do not deploy.
- Added an isolated preview mode to the existing `.github/workflows/deploy.yml`. When manually run against the `studio-foundation` branch, it defaults to a dry run; only if `dry_run` is turned off and `preview_only` is turned on does it upload `site/studio/*` to the separate One.com `/studio-preview/` folder. That mode never uploads the rest of the website or deletes remote files. Normal production deployment behavior remains unchanged.
- Added `supabase/migrations/20261130010000_studio_foundation.sql` with private Studio administrator membership, seasonal settings, and draft/version history tables.
- Added `site/studio/index.html`, a mobile-friendly sign-in shell using the existing public Supabase client configuration. It has no public sign-up, checks the signed-in user against `studio_admins`, and shows only private settings/version metadata after authorization.
- The initial shell can save a seasonal preference to the private database, but explicitly does not apply that preference to the public website.
- Added a private draft-request form. It saves a structured `design_request` record under the existing RLS-protected version table; it does not execute AI instructions or change the public website.
- Enabled RLS on all new Studio tables. Membership rows cannot be created or modified by browser clients. Draft creation/editing is limited to authorized Studio members; published versions are immutable to browser clients.
- The user confirmed that the migration was successfully applied in Supabase.
- The existing Auth user `littlecreativemindsllc@gmail.com` was reused; the user confirmed the account exists.
- The user ran the administrator membership upsert and verified the row: role `master_admin`, `is_active = true`, and the email-confirmation timestamp is present.
- No bucket or existing production policy was changed.

## First implementation decision

Continue with the authenticated Studio shell and server-side authorization. Do not create a publicly accessible, unauthenticated `admin.html` or `studio/` page. Do not modify `main` or production settings during foundation work.

## Remaining setup information

- Confirm Supabase Auth signup/email-confirmation settings in project `jnvojxtmjmiacifwznfo`.
- Run `Deploy to One.com (SFTP)` from GitHub Actions with branch `studio-foundation` and the default dry-run setting first. Before any real preview upload, obtain and verify the SSH host-key line for `ssh.cdix206me.service.one` from a trusted first connection / One.com support and add it as the repository Actions variable `SFTP_KNOWN_HOSTS`. The preview upload enforces strict SSH host-key checking; it will stop if this variable is missing. Then run with `dry_run` off and `preview_only` on to upload only `site/studio/*` to `/studio-preview/`, and test the shared sign-in. Do not run a production upload.
- Confirm the existing storage buckets and policies before implementing image uploads.
- Do not create another Auth user or repeat the administrator membership upsert; the shared account and `master_admin` membership are already in place.
- Do not request or store user passwords in this repository.
