# Private Studio — owner go-live checklist

Use this only during the later Supabase and One.com setup session, after code review and explicit owner approval. Nothing here has been performed by this PR.

## 1. Protect the existing account and data
- Confirm the existing shared login is `littlecreativemindsllc@gmail.com` and its active Supabase membership is still `master_admin`.
- Do not create another Auth user, change the email, change the role, or recreate the membership.
- Take a fresh Supabase backup before applying any migration.
- Never paste passwords, service-role keys, Gemini keys, or SFTP passwords into chat or repository files.

## 2. Apply the new Studio migration only
- Confirm `20261130010000_studio_foundation.sql` is already recorded as applied; do not re-run it.
- Review `20261201010000_studio_individual_accounts_and_assets.sql` against the live schema.
- Apply only the new migration after backup and explicit approval.
- Verify the master-admin membership is unchanged.
- Verify `studio-assets` is private, capped at 10 MB, and allows JPEG, PNG, WEBP, GIF, and PDF. If a bucket with that name already exists with different settings, the migration deliberately stops rather than overwriting it.
- Verify RLS policies for private storage, revisions, and AI rate limits.

## 3. Configure the server-side Edge Functions
Deploy `studio-design-assistant` and `studio-delete-asset`; confirm JWT verification is required for both.
- Add `GEMINI_API_KEY` through Supabase Edge Function secrets.
- Confirm the Supabase service-role credential is available only in the server-side function environment for private asset deletion.
- Never put either secret in browser code, public site configuration, or chat.

## 4. Confirm Auth redirect URLs
Allow only the exact HTTPS routes needed for password recovery/session return, including the eventual `/studio/` path and temporary `/studio-preview/` path if used. Do not add broad wildcard redirects.

## 5. Test privately
Using the existing shared account, test sign-in/out and password recovery; JPG/PNG/WEBP/GIF/PDF and iPhone HEIC/HEIF uploads; library search/filter; draft save/reopen/update/restore; deletion protection for referenced photos; first AI suggestions and multi-turn refinement; AI prompt-injection boundaries; adding approved AI suggestions to private drafts; and phone/tablet/computer previews.
Confirm registration, scheduling, payments, Art Kit checkout, parent forms/signatures, and policy pages remain unchanged.

## 6. Preview and final private Studio upload
- Verify GitHub Actions settings `SFTP_REMOTE_DIR`, verified `SFTP_KNOWN_HOSTS`, and `SFTP_PASSWORD`.
- Run the Studio preview workflow in dry-run mode first; it must make no One.com connection.
- Only with explicit approval, upload to the isolated `/studio-preview/` folder and test privately.
- After PR review and merge, run the separate private Studio deployment workflow in dry-run mode first.
- Only after verifying the exact destination and getting explicit approval, run with dry-run off. It uploads only `site/studio/*` to `/studio/`, never the public site and never deletes remote files.
- Confirm Supabase authentication and noindex behavior.

## 7. Still not enabled
This foundation saves private drafts and previews safe content ideas. It does not yet publish page copy or photos to the public website. A separate allowlisted publisher, owner approval, public-page regression tests, production backup, and tested rollback are still required.

## Stop conditions
Stop and ask the owner if the email/role differs, the migration reports unexpected schema or bucket settings, any live business flow changes, the SSH host key or destination cannot be verified, or a step requires sharing a secret in chat.
