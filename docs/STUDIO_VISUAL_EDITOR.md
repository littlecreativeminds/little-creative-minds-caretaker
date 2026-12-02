# Private visual editor and guarded publishing

## Current branch implementation

The private visual editor is a draft-first website customization workspace for these supported pages:

- Homepage
- About
- Classes
- Gallery
- FAQs
- What to expect
- Make at home
- Drawing activities

The editor can select eligible headings, paragraphs, photographs, and safe content sections; edit text and appearance; replace photos from the private Studio library; edit photo alt text; rearrange eligible sections; undo; preview desktop/tablet/phone layouts; save private drafts; and reopen drafts.

The preview is sandboxed without script execution. Forms and interactive controls are removed or made non-interactive. Navigation, footer, headers, checkout, payments, registration, schedules, account/customer data, policies, and form/signature areas are excluded from editing.

## Draft and publishing flow

1. Changes are saved as private `studio_content_versions` rows with status `draft`.
2. The publish Edge Function requires a valid Supabase session and an active Studio administrator/editor membership.
3. Only photos explicitly included in the selected draft are copied from the private `studio-assets` bucket into the separate public `studio-published-assets` bucket. The original private uploads are not made public.
4. The Edge Function invokes the administrator-only `publish_studio_visual_draft` RPC.
5. The RPC validates the page allowlist, change types, text lengths, style properties, element references, image paths, and image object existence.
6. The previous page changes and new changes are written to an immutable audit row before the draft is marked published.
7. The public `visual-content.js` renderer calls a read-only RPC and applies only text, alt text, approved styles, approved image URLs, and eligible section order. It uses DOM text/attribute/style APIs, never HTML injection.
8. If the publish RPC rejects the draft, the Edge Function restores the draft payload and removes any newly copied public image objects. The page remains unchanged.

## Rollback

The administrator-only `restore_public_site_visual_content` RPC restores the previous JSON snapshot from a publishing audit row and writes a new audit record describing the rollback. Previously published image objects are retained so earlier page versions continue to render.

The rollback RPC is not yet exposed as a user-facing Studio control. Add that UI only after staging verification.

## Deliberate release gates

- The editor's `PUBLISHING_ENABLED` feature flag is currently `false`; the Publish button remains disabled.
- The new Supabase migration is staged in this branch only and has not been applied to production.
- The new Edge Function is staged in this branch only and has not been deployed to Supabase.
- The visual renderer is staged in this branch only and has not been deployed to One.com.
- The renderer's stable element-key mapping must be verified against the live DOM on all eight supported pages. Inline page scripts or injected content may affect element order; if a page's mapping differs, publishing must remain disabled for that page until a stable key mapping is implemented.
- The migration and RPCs must be tested in a separate non-production Supabase project. No staging project is currently connected.
- Browser QA is required on iPhone Safari, Android Chrome, tablet, and desktop.
- Test registration, checkout/payment links, parent forms/signatures, schedules, Art Kit orders, contact details, and existing integrations before enabling any public publishing.
- Take a fresh production database and website backup before any production release.
- One.com deployment requires the official ED25519 SSH host key and strict host verification. Never disable host-key checking.

## Deployment

The manual One.com workflow remains dry-run by default. It now verifies and uploads the visual renderer only with the allowlisted public pages and requires explicit confirmation that both the seasonal-theme migration and visual-publishing migration have been tested and applied. No deployment should be run until the host key has been verified with One.com.

## Safety principle

The original website and its business workflows remain the source of truth. Visual publishing is a controlled overlay on a small allowlist of presentation elements; it is not a general-purpose HTML editor and it cannot rewrite forms, scripts, business records, integrations, or checkout behavior.
