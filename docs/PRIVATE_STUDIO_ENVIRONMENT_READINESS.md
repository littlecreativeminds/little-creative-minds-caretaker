# Private Studio — environment readiness and verification runbook

This is a read-only preparation guide. It does not apply migrations, deploy functions, upload files, or change production settings. Complete the steps with the owner present and explicit approval before any live configuration change.

## Current code checkpoint

- Branch: `studio/private-family-workspace`
- Pull request: #44
- Studio browser page: `site/studio/index.html`
- Supabase functions: `studio-design-assistant` and `studio-delete-asset`
- Required new migration: `20261201010000_studio_individual_accounts_and_assets.sql`
- Existing foundation migration: `20261130010000_studio_foundation.sql`
- Both Studio functions require JWT verification in `supabase/config.toml`.
- AI is proposal-only. Saving a draft or uploading a photo does not publish or change the public site.

## 1. Confirm the correct Supabase project without changing it

1. Open the Supabase dashboard from the owner's trusted bookmark.
2. Confirm the project URL matches the public project URL configured in `site/assets/config.js`.
3. Confirm the existing shared sign-in email remains `littlecreativemindsllc@gmail.com`.
4. Confirm its existing `studio_admins` row is active and has role `master_admin`.
5. Do not create another Auth user, edit the role, or change the shared email.
6. Do not copy passwords, recovery codes, API keys, or database credentials into this repository or chat.

Stop if the project URL, email, or role does not match.

## 2. Take and verify a backup before any migration

- Create a fresh Supabase database backup using the project's supported backup process.
- Confirm the backup completed and record its date and storage location in the owner's private records.
- Keep a separate copy of the current website files from One.com before any future Studio upload.
- The Studio JSON export is only a backup of drafts, revisions, and preferences. It is not a database backup, uploaded-photo archive, or public website backup.

Do not proceed if a usable backup cannot be confirmed.

## 3. Read-only migration preflight

From a trusted local terminal with the Supabase CLI installed and the correct project explicitly linked:

```sh
supabase migration list --linked
```

Verify:
- `20261130010000_studio_foundation.sql` is already applied.
- `20261201010000_studio_individual_accounts_and_assets.sql` is pending and is the only new migration intended for this Studio update.
- There are no unexplained migration-history differences.

Review the new migration before applying it. It:
- expands the allowed seasonal theme values;
- creates or verifies a private `studio-assets` Storage bucket capped at 10 MB and limited to JPEG, PNG, WEBP, GIF, and PDF;
- grants authenticated Studio admins read/insert access to that bucket, but no browser update/delete policy;
- adds a private persistent AI rate-limit table and guarded RPC;
- adds immutable draft revision snapshots with read/insert policies and no update/delete policy.

If a `studio-assets` bucket already exists with different privacy, size, or MIME settings, the migration deliberately stops. Do not “fix” this by changing or deleting the bucket without investigating its contents and getting owner approval.

**Only after backup, review, and explicit approval:** apply the pending migration through the approved Supabase migration workflow. Then verify the migration history and inspect the bucket and RLS policies in the dashboard. Never re-run the foundation migration as a workaround.

## 4. Edge Function configuration

Required server-side configuration:
- `GEMINI_API_KEY` for the design assistant.
- Supabase's function runtime values for `SUPABASE_URL`, `SUPABASE_ANON_KEY`, and (for guarded asset deletion only) `SUPABASE_SERVICE_ROLE_KEY`.

The service-role key must remain server-side. Never put it in `site/assets/config.js`, browser code, GitHub files, or a chat.

Check which secret names are configured without printing their values:

```sh
supabase secrets list
```

If a required secret is missing, add it only through the Supabase dashboard or a secure local secret-entry workflow. Do not place the key in a command-line argument, shell history, source file, or chat.

After approval and after the migration is verified, deploy only these functions:

```sh
supabase functions deploy studio-design-assistant
supabase functions deploy studio-delete-asset
```

Confirm both functions retain JWT verification. Do not deploy or modify unrelated functions.

## 5. Auth redirect allowlist

In Supabase Authentication URL configuration:
- Keep the existing production site URL.
- Add only the exact HTTPS Studio recovery/session return URL once the production Studio route is approved.
- Add the exact isolated preview route only if the preview workflow is being used.
- Avoid broad wildcard redirect patterns.
- Test password recovery using the existing shared account and verify the link returns to the intended Studio page.

A recovery-password change affects both people using the shared login.

## 6. Private functional test plan

Use the existing shared account and a non-sensitive test photo. Record pass/fail and screenshots in the owner's private records.

1. Sign in and sign out on iPhone Safari and desktop.
2. Request password recovery and confirm the redirect returns to the Studio.
3. Upload one JPG, PNG, WEBP, GIF, and PDF test file.
4. Upload one HEIC/HEIF test photo from an iPhone and confirm the converted JPEG appears.
5. Confirm the library remains private and previews use short-lived signed links.
6. Search and filter the library.
7. Save a draft, close/reopen it, refine it, and save it again.
8. Confirm an immutable previous revision is created before an update.
9. Restore an earlier revision and confirm it becomes the current private draft only.
10. Confirm an image referenced by a draft or revision cannot be deleted.
11. Confirm an unused test image can be removed only after an explicit confirmation.
12. Ask the AI for a first suggestion and several follow-up refinements.
13. Try requests to change registration, payments, checkout, schedules, forms, signatures, policies, or customer records; verify the assistant does not provide operational changes.
14. Confirm adding AI ideas changes only private draft fields/notes.
15. Check phone, tablet, and desktop previews.
16. Confirm no public website page, form, link destination, class data, checkout, or payment behavior changed.

If any check fails, stop and fix it before inviting the sister to use the Studio.

## 7. One.com deployment safety

The repository has separate production, preview, and private Studio workflows. All are designed to run tests first; the Studio workflows default to dry-run and require main.

Before any upload, verify privately in GitHub Actions settings:
- `SFTP_PASSWORD` is a secret;
- `SFTP_REMOTE_DIR` is the exact intended One.com webroot path;
- `SFTP_KNOWN_HOSTS` contains the independently verified SSH host key.

Never paste the SFTP password or private key into chat or commits. Do not guess the remote folder. Run the workflow in dry-run first. A real upload requires separate explicit owner approval after checking the destination.

- Production workflow excludes `site/studio/**`.
- Preview workflow uploads only to the isolated preview directory.
- Studio deployment uploads only `site/studio/*` to `/studio/`.
- The Studio workflow does not delete remote files.

After an approved private Studio upload, verify the exact URL, HTTPS, authentication, noindex behavior, and mobile layout. Do not publish or upload the Studio as part of the public-site deployment.

## 8. Still required before independent website editing/publishing

The current Studio does not yet provide a complete live content editor or publisher. Before it can manage live website content independently, a separate implementation must provide:
- a field-by-field allowlisted editor tied to the actual deployed page templates;
- exact isolated previews for each supported field and media slot;
- an explicit owner approval step;
- a publisher that rejects protected fields and arbitrary HTML/CSS/JS/SQL;
- an automatic full backup of the exact public files/content and referenced media before publishing;
- a tested one-step rollback to the exact previous version;
- regression checks for registration, scheduling, payments, Art Kit checkout, forms/signatures, contact delivery, accessibility, links, and SEO;
- a sister-led practice session and a documented recovery/handover exercise.

Until these are complete, the Studio is a private planning, photo-library, AI-suggestion, draft, revision, and preview workspace—not an independent live website editor.

## Stop conditions

Stop without applying changes if the backup is missing, project/account identity differs, migration history is unexpected, bucket settings differ, an environment secret is missing or uncertain, Auth redirects are unclear, SSH host verification fails, the destination folder is uncertain, a protected business flow changes, or a step requests that a secret be shared.
