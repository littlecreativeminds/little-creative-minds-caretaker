# Private Studio — owner go-live checklist

Use this only after code review and explicit owner approval. Nothing here has been performed by this PR. The connected Supabase project is production; no separate staging project is currently available.

## 1. Protect the existing account and data
- Confirm the existing shared login is `littlecreativemindsllc@gmail.com` and its active Supabase membership is still `master_admin`.
- Do not create another Auth user, change the email, change the role, or recreate the membership.
- Take a fresh Supabase backup before applying any migration.
- Never paste passwords, service-role keys, Gemini keys, or SFTP passwords into chat or repository files.

## 2. Create staging before applying any new migration
- Create a separate Supabase staging project. Do not use the production project for theme/visual publishing experiments.
- Confirm the staging Auth configuration, storage bucket, Edge Function secrets, and redirect URLs.
- Re-test the existing shared-account arrangement without changing the production account or role.
- Only after staging tests pass should the owner consider any production migration.

## 3. Review the staged Studio migrations
- Confirm `20261130010000_studio_foundation.sql` is already recorded as applied; do not re-run it.
- Review `20261201010000_studio_individual_accounts_and_assets.sql`, `20261201220000_public_seasonal_theme_activation.sql`, and `20261201230000_studio_visual_editor_publishing.sql` against the staging schema.
- Apply these migrations to staging first. Do not apply them to production until separate approval, full backup, and staging acceptance.
- Verify the master-admin membership is unchanged.
- Verify `studio-assets` is private, capped at 10 MB, and allows JPEG, PNG, WEBP, GIF, and PDF. If a bucket with that name already exists with different settings, the migration deliberately stops rather than overwriting it.
- Verify RLS policies for private storage, revisions, and AI rate limits.

## 4. Configure the server-side Edge Functions
Deploy `studio-design-assistant` and `studio-delete-asset`; confirm JWT verification is required for both.
- Add `GEMINI_API_KEY` through Supabase Edge Function secrets.
- Confirm the Supabase service-role credential is available only in the server-side function environment for private asset deletion.
- Never put either secret in browser code, public site configuration, or chat.

## 5. Confirm Auth redirect URLs
Allow only the exact HTTPS routes needed for password recovery/session return at `https://littlecreativemindsfl.com/studio-preview/`. Do not add broad wildcard redirects or the legacy `/studio/` destination.

## 6. Test privately
Using the existing shared account, test sign-in/out and password recovery; JPG/PNG/WEBP/GIF/PDF and iPhone HEIC/HEIF uploads; library search/filter; Photo Studio signed-image loading/CORS, crop/rotate/brightness/contrast/saturation, alt text/captions, large/medium/thumbnail exports, original preservation; draft save/reopen/update/restore; deletion protection for referenced photos; first AI suggestions and multi-turn refinement; AI prompt-injection boundaries; adding approved AI suggestions to private drafts; and phone/tablet/computer previews.
Confirm registration, scheduling, payments, Art Kit checkout, parent forms/signatures, and policy pages remain unchanged.

## 7. Preview deployment
- Verify GitHub Actions settings `SFTP_REMOTE_DIR`, verified `SFTP_KNOWN_HOSTS`, and `SFTP_PASSWORD`.
- Run the isolated Studio preview workflow in dry-run mode first; it must make no One.com connection.
- Only with explicit approval, upload the Studio pages plus the preview-only renderer/artwork into `/studio-preview/`. The workflow must not upload to the public root or delete remote files.
- The legacy `studio-deploy.yml` path to `/studio/` is blocked. Do not use it.
- Confirm Supabase authentication, noindex behavior, actual page previews, theme artwork, and mobile layouts.

## 8. Still not enabled
The new Project Genius, theme gallery, and Release Center are still in the review branch. The connected production database does not yet contain the theme-state or visual-content publishing tables. Live publishing, complete public-site backup, and full-site restore remain disabled. A staging project, allowlisted publisher, owner approval, public-page regression tests, host-file backup, and tested rollback are still required.

## Stop conditions
Stop and ask the owner if the email/role differs, the migration reports unexpected schema or bucket settings, any live business flow changes, the SSH host key or destination cannot be verified, or a step requires sharing a secret in chat.
