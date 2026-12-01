# Private Studio — build and continuity plan

## Purpose
Build a private, phone-friendly website management workspace so a non-technical family member can safely maintain Little Creative Minds without needing GitHub, code, hosting, or database knowledge.

## Identity and access model
- The owner keeps the existing individual Supabase Auth identity and master administrator role.
- The sister receives her own separate Supabase Auth identity and an editor membership. Do not share the owner's login or password.
- There is no public sign-up. The owner approves and can deactivate editor memberships.
- Each change is attributed to the individual signed-in account.
- The current owner account and master_admin membership were previously confirmed in Supabase. Do not recreate that account or repeat the membership upsert.
- The sister's email address is not yet supplied. Account invitation is a later setup step; never invent an address or request/store a password.

## Safety boundaries
- Work on `studio/private-family-workspace`; do not deploy to the public site while developing.
- The production deployment workflow explicitly excludes `site/studio/**` from both triggering deployment and the staged production upload.
- The Studio preview workflow is manual, defaults to dry-run, blocks `main`, requires a verified SSH host key, and uploads only Studio files into the isolated `studio-preview` folder.
- Never expose Supabase service-role keys, GitHub tokens, AI provider keys, SFTP passwords, or database credentials in browser code.
- All permissions must be enforced by Supabase Row Level Security and server-side functions, not by hiding browser buttons.
- AI output is an untrusted proposal. It must become a structured, allowlisted operation, be validated, shown as a diff/preview, and require an explicit publish action.
- Preserve class registration, live class data, payments, Art Kit checkout, parent signatures, legal pages, existing SEO metadata, and current integrations unless an owner approves a specific change.
- Never let Studio AI execute arbitrary HTML, JavaScript, SQL, or shell commands.
- Keep backups/version history and a tested rollback path for every published change.

## Current foundation inherited from the original Studio work
- Private Studio shell at `site/studio/index.html`.
- Supabase Auth sign-in and active Studio membership check.
- Existing migration creates `studio_admins`, `studio_settings`, and `studio_content_versions` with RLS.
- Owner's shared-account approach from the first draft is being replaced with separate owner/editor identities.
- Preview upload workflow exists and defaults to dry-run. A real preview upload must only target the isolated `studio-preview` folder and must use verified SSH host-key checking.
- No Studio code has been merged to `main` or deployed to One.com as part of this work.

## Milestones

### M0 — Foundation and inventory
- Compare the old Studio branch with current `main`.
- Preserve existing business functionality and identify protected page regions.
- Confirm current Supabase policies, Auth settings, and storage configuration before applying migrations.

### M1 — Secure accounts and dashboard
- Separate owner master-admin and sister editor identities.
- No public sign-up; owner-controlled invitations and membership management.
- Phone-friendly dashboard, sign-in/out, session handling, clear error states.
- Verify authorization using real separate test accounts before preview.

### M2 — Private file library
- Private `studio-assets` bucket, 10 MB maximum per file.
- Support JPG, PNG, WEBP, GIF, and PDF only; do not accept SVG or executable formats.
- Private uploads, signed temporary viewing links, file metadata, and safe placement into drafts.
- Never publish an upload just because it was uploaded.

### M3 — Safe content editing
- Approved editable page sections, text blocks, announcements, images, and seasonal themes.
- Visual editor that cannot change protected registration/payment/database integrations.
- Store draft operations separately from public files.

### M4 — AI assistant
- Plain-language requests translated into a strict structured schema.
- Assistant explains proposed changes, affected page/section, and risks in everyday language.
- No arbitrary code execution or direct database writes from the browser.
- Accessibility, mobile, link, metadata, and regression checks before preview.

### M5 — Preview, approval, publishing, and rollback
- Full private preview with before/after comparison.
- Explicit owner/editor publish permission rules.
- Backup the exact previous version before publication.
- Publish only allowlisted validated changes.
- Verify live pages and critical registration/checkout journeys after publication.
- One-click rollback with an audit trail.

### M6 — Sister's handover and continuity
- A plain-language operating guide with screenshots and recovery steps.
- Explain how to sign in, upload files, request AI edits, preview, publish, and undo.
- Document account recovery, backup locations, hosting support details, and what not to touch.
- Run a practice exercise with the sister before considering the Studio ready.

## Current implementation on this branch
- Separate-login language and email entry (no shared email prefilled).
- Private upload UI for JPG/PNG/WEBP/GIF/PDF.
- Additive migration for owner/editor membership management and a private storage bucket.
- Uploads remain private; temporary signed links expire after five minutes.
- Draft requests remain inert records. AI editing, live website editing, and publishing are intentionally not enabled yet.
