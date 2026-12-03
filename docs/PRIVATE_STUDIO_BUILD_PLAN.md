# Private Studio — build and continuity plan

## Purpose
Build a private, phone-friendly website management workspace so the owner's sister can help maintain Little Creative Minds without needing GitHub, code, hosting, or database knowledge.

## Confirmed account arrangement
- Keep the existing shared Studio login email exactly as littlecreativemindsllc@gmail.com.
- The owner and her sister use this same existing Supabase Auth account. Do not create a second Auth user, change the email, change its role, or repeat the existing administrator membership setup.
- The existing account is already confirmed as master_admin and active in Supabase.
- Because both people use one account, the system cannot reliably distinguish which person performed an action. Audit history identifies the shared account, not the individual. This is an accepted trade-off in the confirmed arrangement.
- Do not put or request the account password, recovery codes, or any secret in GitHub or chat. Document safe account recovery for the sister.

## Safety boundaries
- Work on studio/private-family-workspace; do not deploy to the public site while developing.
- The production deployment workflow excludes site/studio/** from its production upload.
- The Studio preview workflow is manual, defaults to dry-run, requires a verified SSH host key, and uploads Studio pages plus preview-only theme renderer/artwork into the isolated `/studio-preview/` folder. It never uploads to the public root or deletes remote files.
- The legacy manual Studio deployment workflow targeting `/studio/` is blocked by an explicit failing guard. The required Studio destination is `/studio-preview/`; do not use the legacy workflow.
- Never expose Supabase service-role keys, GitHub tokens, AI provider keys, SFTP passwords, or database credentials in browser code.
- All permissions must be enforced by Supabase Row Level Security and server-side functions, not by hiding browser buttons.
- AI output is an untrusted proposal. The Studio design assistant must authenticate the signed-in Studio member server-side, return structured text/design suggestions only, never execute arbitrary code, and never publish. Any future editable operation must be allowlisted, validated, previewed, and explicitly approved.
- Preserve class registration, live class data, payments, Art Kit checkout, parent signatures, legal pages, existing SEO metadata, and current integrations unless the owner approves a specific change.
- Never let Studio AI execute arbitrary HTML, JavaScript, SQL, or shell commands.
- Keep backups/version history and a tested rollback path for every published change.

## Later owner setup
- Use `docs/PRIVATE_STUDIO_OWNER_GO_LIVE_CHECKLIST.md` for staging-project creation, migration review, Edge Function configuration, Auth redirects, private tests, One.com preview, and isolated `/studio-preview/` upload. The checklist is preparation only; no live setup or upload has been performed.

## Existing foundation
- The original `20261130010000_studio_foundation.sql` migration was previously applied by the owner in Supabase; its source is now restored to this repository so the schema history is documented and reproducible.
- The new `20261201010000_studio_individual_accounts_and_assets.sql` migration adds the private file bucket, scoped policies, a database-backed per-user AI rate limit, and immutable draft revision snapshots.
- The staged `20261201220000_public_seasonal_theme_activation.sql` and `20261201230000_studio_visual_editor_publishing.sql` migrations add theme state/effect history and visual-content publishing/restore. None of these new migrations has been applied to the connected production project. A separate staging project is required before testing them.
- Private Studio shell at site/studio/index.html.
- Supabase Auth sign-in and active Studio membership check.
- Existing migration creates studio_admins, studio_settings, and studio_content_versions with RLS.
- Existing shared master-admin identity is preserved; this build does not add separate editor identities.
- Private file bucket is added separately and is not publicly readable; its migration remains unapplied pending the owner's later Supabase step.
- No Studio code has been merged to main or deployed to One.com as part of this work.

## Website page catalog
- `docs/PRIVATE_STUDIO_PAGE_CATALOG.md` inventories public pages and distinguishes safe content-only fields from protected registration, checkout, legal, privacy, safety, and technical surfaces. Reconcile it with the live host before enabling publishing.

## Milestones

### M0 — Foundation and inventory
- Compare the old Studio branch with current main.
- Preserve existing business functionality and identify protected page regions.
- Confirm current Supabase policies, Auth settings, and storage configuration before applying migrations.

### M1 — Secure dashboard
- Preserve the existing shared master-admin account and email.
- No public sign-up; sign-in/out, session handling, clear error states, and a built-in password recovery flow for the existing shared account (recovery changes the password for both users).
- Phone-friendly dashboard with plain-language explanations.
- Test the existing account and permissions before preview.

### M2 — Private file library
- Private studio-assets bucket, 10 MB maximum per file.
- Support JPG, PNG, WEBP, GIF, and PDF only; do not accept SVG or executable formats.
- Private uploads, signed temporary viewing links, file metadata, and safe placement into drafts.
- Never publish an upload just because it was uploaded.

### M3 — Safe content editing
- Approved editable page sections, text blocks, announcements, images, and seasonal themes.
- Visual editor that cannot change protected registration/payment/database integrations.
- Store draft operations separately from public files.

### M4 — AI assistant
- An authenticated `studio-design-assistant` Edge Function validates the Supabase user and active Studio membership before calling Gemini.
- The function returns a bounded, structured design proposal and never writes website content.
- Private asset deletion is a separate authenticated Edge Function; the browser cannot directly delete Storage objects.
- It requires `GEMINI_API_KEY` to be configured as a Supabase Edge Function secret; the existing GitHub Actions secret is not automatically shared.
- Plain-language requests translated into a strict structured schema.
- Assistant explains proposed changes, affected page/section, and risks in everyday language.
- No arbitrary code execution or direct database writes from the browser.
- Accessibility, mobile, link, metadata, and regression checks before preview.

### M5 — Preview, approval, publishing, and rollback
- Full private preview with before/after comparison.
- Explicit confirmation before any live publish.
- Back up the exact previous version before publication.
- Publish only allowlisted validated changes.
- Verify live pages and critical registration/checkout journeys after publication.
- One-click rollback with an audit trail.

### M6 — Sister's handover and continuity
- A plain-language operating guide with screenshots and recovery steps.
- Explain how to sign in with the existing shared account, upload files, request AI edits, preview, publish, and undo.
- Document account recovery, backup locations, hosting support details, and what not to touch.
- Run a practice exercise with the sister before considering the Studio ready.

## Current implementation on this branch
- Added `docs/PRIVATE_STUDIO_SISTER_GUIDE.md`, a plain-language guide covering sign-in, uploads, creative ideas, AI proposals, protected website features, limitations, and continuity/recovery.
- Existing shared email is prefilled and unchanged; a built-in recovery flow sends a reset link to the existing shared inbox and updates the shared password for both people.
- Private multi-file upload UI for JPG/PNG/WEBP/GIF/PDF and iPhone HEIC/HEIF photos (converted locally to JPEG), with thumbnails, five-minute signed links, collection labels, filtering, search, and confirmed removal. A server-side deletion function rechecks membership and refuses to delete files referenced by drafts or immutable revisions.
- Guided creative request builder captures target page, section, editable text fields, button wording, photo alt text, optional Google page title and search description, notes, seasonal direction, color palette, mood, layout, text style, photo placement, and optional photo selection. A Google-style text snippet updates as SEO draft fields are typed.
- Page choices cover homepage, about, classes page content, gallery, FAQs, contact, pricing information, what to expect, make-at-home projects, drawing activities, safety/policies, and announcements. Live class data, payment/checkout links, parent forms/signatures, and policy details remain protected.
- Structured editable fields are saved as private draft data only; they do not write to public page files.
- Saved drafts can be reopened, edited, and updated without creating duplicate draft records.
- Before a saved draft is updated, the previous title and structured payload are copied to an immutable revision table. The Studio can restore one of the last ten saved snapshots; the current state is backed up before restoration is saved.
- Private concept preview supports optional photo selection, page layout, and phone/desktop widths.
- A second, isolated real-page preview loads the current public template for nine allowlisted content pages, applies the selected supported heading/introduction, homepage CTA wording without changing its destination, and supported homepage/gallery photo locally, removes scripts and interactive destinations, disables controls, and renders in a sandboxed iframe. Pricing, safety, registration, and other protected pages are blocked.
- The real-page preview does not yet apply every structured field or dynamic data; complete field-by-field preview remains a later milestone.
- Secure AI design assistant added as a Supabase Edge Function; it checks the signed-in user and active Studio membership, and returns text/design plus bounded SEO title/description suggestions only. It requires a Supabase `GEMINI_API_KEY` secret before live testing.
- Original foundation SQL is preserved in source control; the storage/theme extension migration remains unapplied.
- Additive migration only creates the private storage bucket and scoped storage policies; it does not change the existing administrator identity or membership.
- Uploads remain private; temporary signed links expire after five minutes.
- A downloadable JSON export preserves private Studio drafts, immutable draft revisions, and saved design preferences. It clearly states that this is not a full backup of the public website, uploaded Photo Studio originals, or business data.
- Added a dedicated private Project Genius workspace using the authenticated Studio AI function, append-only project versions, and safe previews of actual website pages.
- Added a Release Center that lists drafts/revisions and offers scoped page/theme restores only when their database services are installed. Live publishing and full-site backup/restore are explicitly disabled.
- Added a 14-theme library backed by separate files in `site/assets/themes/` with 14 original SVG illustrations plus 14 standalone JSON theme definitions and a manifest in `site/assets/themes/`, distinct design treatments, 14 unique animation keyframes, effect controls, reduced-motion support, real-site thumbnails, and page-by-page responsive preview.
- Added a dedicated Photo Studio that edits private copies in the browser, supports crop ratios/zoom/rotation/brightness/contrast/saturation, adds alt text/captions, and creates large/medium/thumbnail JPEG derivatives without overwriting originals. Animated GIFs remain untouched.
- The AI assistant now supports a bounded multi-turn refinement conversation. Prior messages are treated as untrusted context, limited to the four most recent exchanges and 700 characters per message. The assistant still returns structured text/design proposals only; it does not execute code or change the website.
- AI suggestions can be explicitly copied into a private draft. Live website editing, owner approval workflow, publishing, full production backups, and tested rollback are intentionally not enabled yet.
