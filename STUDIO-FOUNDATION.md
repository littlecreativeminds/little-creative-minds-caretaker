# Little Creative Minds Studio — Foundation Plan

Status: planning and isolated development only
Development branch: `studio-foundation`
Production branch: `main`
Production site: https://littlecreativemindsfl.com/

## Product goal

Build a private, phone-friendly Studio inside the existing website. It is a guided AI website manager for authorized family/team members, not a general-purpose code editor.

A user should be able to describe a desired change in plain language, upload images, select a page/section, see a real preview, and publish only after validation and explicit approval.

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

## Planned milestones

### M0 — Foundation and inventory
- Confirm live site versus repository differences.
- Confirm Supabase project/auth configuration and existing storage buckets/policies.
- Identify current homepage seasonal decoration markup and all live asset paths.
- Identify deployment workflow constraints.

### M1 — Secure Studio shell
- Add a private `/studio/` interface matching the existing Nunito font and brand palette.
- Supabase Auth sign-in and sign-out.
- Owner/editor roles enforced by database policies and server-side checks.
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

## First implementation decision

Start with the secure shell and a seasonal-decoration data model. Do not create a publicly accessible, unauthenticated `admin.html` or `studio/` page. Do not modify `main` or production settings during foundation work.

## Information needed from the owner

- Sister's login email address (email only; never request or store her password in this repository).
- Confirm which Supabase project currently serves the live website and whether Supabase Auth is enabled.
- Confirm whether the Studio should allow sister-editor access only, with owner approval for advanced design/publishing actions.
