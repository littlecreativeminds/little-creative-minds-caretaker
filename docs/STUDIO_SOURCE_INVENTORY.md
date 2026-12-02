# Little Creative Minds — source inventory and baseline decisions

Date: 2026-12-02  
Repository: `littlecreativeminds/little-creative-minds-caretaker`  
Working branch: `studio/assistant-takeover-2026-12-02`  
Required Studio URL: `https://littlecreativemindsfl.com/studio-preview/`

## Archives inspected

Four website ZIP archives were found in the project Library and inspected.

| Archive | Files | HTML | JS | CSS | Images | SHA-256 |
|---|---:|---:|---:|---:|---:|---|
| `www (2).zip` | 64 | 21 | 4 | 1 | 19 | `3fdb83c48de7706c645888d0b724eb6ae754f7b6fd09a593bc5e2401d26f7db6` |
| `www (2)(1).zip` | 64 | 21 | 4 | 1 | 19 | `3fdb83c48de7706c645888d0b724eb6ae754f7b6fd09a593bc5e2401d26f7db6` |
| `www (2)(2).zip` | 74 | 21 | 16 | 8 | 19 | `d4f04f244147706da77b230cac8390cdab7017370de616b76e41a663937101b5` |
| `www (2)(3).zip` | 111 | 33 | 22 | 9 | 33 | `478896fb58360e9cf82d2dfc39e85000894378cbad4327da374612d0bd97841a` |

Findings:

- `www (2).zip` and `www (2)(1).zip` are byte-for-byte identical; they are duplicate snapshots, not separate implementations.
- `www (2)(2).zip` retains all 64 earlier files, adds 10 files, and changes 26 common files.
- `www (2)(3).zip` retains all 74 files from `www (2)(2).zip`, adds 37 files, and changes 26 common files.
- `www (2)(3).zip` is the newest supplied public-site snapshot and is the best available ZIP representation of the everyday-site baseline. It must still be reconciled with the current GitHub `site/` tree before any release.

## Latest ZIP contents

The newest archive contains:

- 33 HTML pages, including the public business pages and 11 pages under `studio-preview/`.
- 22 JavaScript files and 9 CSS files.
- 33 image assets.
- `README_DEPLOY.md`, `STUDIO_INTEGRATION.md`, and `MANIFEST.txt`.
- A mixed Studio package under `studio-preview/`, including `index.html`, `themes.html`, `visual-editor.html`, `dashboard.html`, `preview.html`, `assistant.html`, `help.html`, `editor.html`, `genius.html`, `photos.html`, and `drafts.html`.

The public-site files and their business functionality are to be preserved. The original everyday version is not to be overwritten by theme work.

## Studio versions and what should be retained

The ZIP's older standalone Studio pages are not a safe replacement for the current repository Studio:

- `studio-preview/assets/storage.js` stores drafts and history in browser `localStorage`; that is not a server-backed, recoverable publishing system.
- The old `assistant.html` explicitly describes built-in suggestions rather than a connected AI service.
- The old `genius.html` is a local website-improvement checklist, not the full Project Genius workspace required by the directive.
- The old `preview.js` renders a generic preview structure; it is not the required full, actual website preview.
- The old `drafts.html` states that activation is preview-only and does not publish or restore production files.
- The old `editor.html` stores local drafts and offers a Studio-only activation, not a verified production release.

The repository's newer `site/studio/index.html`, `site/studio/themes.html`, and `site/studio/visual-editor.html` are the preferred implementation base because they use the existing Supabase Auth/admin membership, private draft storage, authenticated server-side AI Design Assistant, private photo storage, and controlled preview architecture. The newer editor and theme files must still be completed and tested; their existence is not proof that publishing is ready.

The public `project-genius.html` and `supabase/functions/project-genius` are the customer-facing children's creative-project generator. They are not the private website Project Genius required in this directive. Do not expose that public endpoint as the Studio's privileged project-management feature. The private website Project Genius should use the authenticated Studio AI service and save private project drafts.

## Important reconciliation issues found

1. The latest ZIP references `assets/account.js` from `account.html`, but that file is absent from all inspected ZIP versions. The supplied `STUDIO_INTEGRATION.md` also calls this out. Parent-account functionality must be inspected and restored only after its intended behavior is confirmed.
2. The latest ZIP mentions `assets/photos/YOUR-KIT.webp` only inside an HTML comment as an owner example for adding future kit photos; it is not an active image request. Do not create or substitute a kit photo without approved source imagery.
3. The latest ZIP's public pages reference `/assets/seasonal-theme.js` and `/assets/visual-content.js`, but those two files are not included in the ZIP. The current GitHub Studio/theme branch contains the corresponding renderer files; the public-site package must include the reviewed versions together with the pages that load them.
4. The ZIP's `STUDIO_INTEGRATION.md` contains older footer-login wording and generic deployment guidance. The master directive supersedes it: public footer text must be **Portal Login**, and its destination must be `/studio-preview/`.
5. The GitHub preview workflow uploads `site/studio/*` into the remote `/studio-preview` directory. The Studio pages originally contained absolute `/studio/` links, which would send users to the wrong path after preview deployment. The takeover branch corrects those links to `/studio-preview/`.
6. The public website ZIP and the current GitHub repository are separate snapshots. Their page and asset differences must be reconciled before a final package is called complete.

## Current implementation status at inventory time

Already present in the repository:

- Authenticated private Studio dashboard and shared account membership checks.
- Private photo/file storage and signed preview links.
- Authenticated, server-side AI Design Assistant with rate limiting and structured proposals.
- Private drafts and revision snapshots.
- A visual editor with a restricted editable-content allowlist.
- A 14-theme palette catalog and a sandboxed real-homepage preview.
- Staged theme and visual-content database functions/migrations.
- Manual, dry-run-first preview deployment workflow with pinned SSH host-key verification.

Not yet proven complete:

- Fourteen distinct, fully designed theme experiences with finished artwork and effects.
- Full real-site page selection and interactive safe previews across the website.
- Dedicated private Project Genius project workspace.
- Full Photo Studio editing/optimization and reusable original artwork.
- Full website/release backups and user-facing version restore.
- Verified live publishing, atomic release, post-publish checks, and automatic rollback.
- Real Supabase staging tests, real-account iPhone/desktop journey tests, and One.com preview validation.


## Takeover changes added after the inventory

These changes are committed on `studio/assistant-takeover-2026-12-02` and are also available for review in draft PR #56, stacked on PR #49:

- Added `site/studio/project-genius.html`: a separate authenticated project workspace that uses the secure `studio-design-assistant` function, saves append-only private project versions, and previews proposed wording on actual website pages in a scriptless sandbox.
- Added `site/studio/release-center.html`: authenticated release readiness, saved version history, and scoped theme/page-overlay restore controls. It explicitly keeps publishing and full-site backup disabled.
- Added `site/studio/photo-studio.html`: authenticated private-image editing with crop/rotate/filters, alt text/captions, and large/medium/thumbnail JPEG derivatives; original uploads remain unchanged.
- Added `site/studio/help.html`: an authenticated, nontechnical help and safety guide covering every Studio tool, account recovery, photo/family privacy, and the limits of backup/restore.
- Added 14 original SVG illustrations plus 14 standalone JSON theme definitions and a manifest in `site/assets/themes/` under `site/assets/themes/`, one per seasonal theme.
- Expanded the seasonal renderer with individual visual treatments, safe decorative layering, configurable effects, reduced-motion support, and the shared renderer used by the Studio preview.
- Expanded the theme gallery with lazy-loaded real-homepage thumbnails, selection of actual public pages, and responsive phone/tablet/desktop preview widths.
- Added effect-setting validation and audit snapshots to the staged seasonal-theme migration. This migration has not been applied to the connected production project.
- Updated the manual preview workflow to place the renderer and its 14 illustrations under the isolated `/studio-preview/` folder, not the public root.
- Corrected Studio page links to the required `/studio-preview/` destination.
- Added Python, browser, and SQL test coverage for the new behavior.

### Live Supabase state checked read-only

Only one Supabase project is currently connected: the production project. Its public schema contains the Studio foundation tables (`studio_admins`, `studio_settings`, `studio_content_versions`, `studio_draft_revisions`, and `studio_ai_rate_limits`), but it does not contain the staged public theme-state or visual-content publishing tables. The secure `studio-design-assistant` Edge Function is active with JWT verification enabled. No staging project is available yet.

No production database changes or deployments were made while adding these takeover changes.

## Release and safety decision

This inventory is documentation only. It does not change the live website, apply a production database migration, merge PR #49, enable publishing, or deploy files. Continue development on `studio/assistant-takeover-2026-12-02`; retain the everyday public-site baseline and all existing business functionality.
