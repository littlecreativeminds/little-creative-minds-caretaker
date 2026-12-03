# Little Creative Minds Private Studio — Family Guide

This guide is written for the person maintaining the website, not a web developer.

## What the Studio is for

The Studio is a private workspace for planning safe improvements to the Little Creative Minds website. It is designed to work on a phone or computer. The intended address is `https://littlecreativemindsfl.com/studio-preview/`. The new takeover pages described below are in a review branch and are not live until the owner approves and runs the isolated preview deployment.

The owner and her sister continue using the existing shared Studio account:
- Email: littlecreativemindsllc@gmail.com
- The account and its master-admin membership must remain unchanged.
- Never put the password, recovery codes, or security codes in this guide, GitHub, or a chat.

Because the owner and sister share one sign-in, the Studio can record that the shared account made a change, but it cannot reliably tell which person was using it.

## What you can do in the current Studio build

### 1. Sign in
1. Open the private Studio page supplied by the owner.
2. Sign in with the existing shared Studio account.
3. If access is denied, stop and ask the owner to check the account. Do not create a new account or change its email.

### 2. Upload photos
1. Open **Photo library**.
2. Choose a collection such as Homepage, Project gallery, Classes, Art Kits, Seasonal designs, or General.
3. Tap the file picker and choose up to 8 JPG, PNG, WEBP, GIF, HEIC/HEIF iPhone photos, or PDF files. HEIC/HEIF photos are safely converted to JPG in the browser before upload.
4. Each regular file must be 10 MB or smaller. An original HEIC/HEIF photo may be up to 25 MB before it is converted; the converted JPG must be 10 MB or smaller.
5. Tap **Upload selected files privately**.
6. Wait for the result and check the thumbnails. Use the collection filter or search box to find an upload later.

Uploads stay in private storage. Uploading a photo does not add it to a public page. To remove a file from the private library, tap **Remove from library** on its card and confirm. The Studio first checks whether a saved idea or backup still uses the photo. If it does, it will keep the photo and ask you to update that idea first. Once it is no longer referenced, removal permanently deletes the private upload from Studio storage; it does not change the live website. Only upload photos you have permission to use and for which required family consent is in place. Do not upload forms, addresses, private family records, or other sensitive information.

### 3. Edit a photo in Photo Studio
1. Upload the original photo in the main Studio **Photo library**. iPhone HEIC/HEIF photos are converted to JPG during upload.
2. Open **Photo Studio** and choose the private JPG, PNG, or WEBP photo.
3. Choose the crop shape, adjust zoom, brightness, contrast, and color, or rotate left/right.
4. Add a clear accessible description (alt text) and an optional caption.
5. Tap **Save optimized private copies**. The Studio creates large, medium, and thumbnail JPEG versions in private storage.
6. The original file is never overwritten. Each save creates a new private version, and nothing is published.

Animated GIFs remain untouched in the library; Photo Studio does not turn them into still images automatically.

### 4. Explore the seasonal theme library
1. Open **Holiday & Seasonal Themes**.
2. Choose one of the 14 seasonal or holiday designs.
3. Preview actual website pages and switch between phone, tablet, and desktop widths.
4. To make your own version, tap **Customize selected theme**. This creates a separate private copy of the selected preset; the original preset stays unchanged.
5. Change the colors and decorative motif, then adjust effect speed, intensity, size, frequency, placement, pause, or reset controls.
6. Give your custom copy a name and tap **Save this theme privately**. Each save creates another private version.
7. The Studio's theme folder contains 14 separate JSON theme definitions, a manifest, and 14 matching SVG illustrations. You do not need to manage those files yourself.
8. These are visual themes layered over the same everyday website. They are not 14 separate copies of every website page or business system.

The preview is read-only. Choosing or customizing a theme does not change the live website. Live theme activation remains locked until the staging database migration and release checks are completed. Restoring the everyday theme resets seasonal theme settings only; it does not restore the entire website or its hosting files.
### 5. Plan a page change
1. Open **Create a change**.
2. Select the page you want to improve.
3. Choose the type of change.
4. Give the idea a short name.
5. Describe what you want in ordinary words.
6. Add any extra instructions, such as keeping an existing button or link unchanged.
7. Optionally choose a photo from the private library, type a new heading or description, and suggest button wording or photo alt text. The existing button destination is not changed by your draft.
8. Choose a layout, text style, and photo placement to try different looks.
9. Use **Preview my idea** for a simple concept preview. Choose **Phone**, **Tablet**, or **Computer** under Preview size to check the layout at different widths.
10. For supported pages, choose **Preview this idea on the website** to load the current public page layout with your proposed heading, introductory wording, and (on the homepage or gallery) selected photo. Forms, links, buttons, scripts, and live class data are disabled in this preview. Pricing, safety, and other owner-review pages are not previewable here.

### 6. Ask the AI design assistant
1. Describe your idea first.
2. Tap **Ask the AI design assistant**.
3. Read the summary, suggested wording, Google title and search-description ideas, visual direction, photo guidance, and accessibility tips.
4. Keep talking to the assistant in the follow-up box. For example, ask it to make the wording warmer, the design simpler, the colors softer, or explain a suggestion. The assistant keeps a short recent conversation so it can refine the same idea.
5. If the updated suggestion is useful, tap **Add these ideas to my draft**.
6. Review everything and tap **Save my idea privately**. This saves the proposal and recent conversation with your private draft; save before leaving the page if you want to keep them.

The AI assistant can have a short, multi-turn design conversation and refine its proposal. It only suggests ideas and fills your private draft when you choose to add them. It cannot publish, edit the live site, or change business records. If it says the assistant is not connected, save your idea as a private draft and ask the owner to complete the secure Supabase configuration.

### 7. Use Project Genius
1. Open **Project Genius** from the Studio dashboard.
2. Give the project a name and choose a seasonal campaign, class promotion, landing-page concept, Art Kit promotion, or special event.
3. Choose the actual website page to preview, then describe your goal and audience.
4. Ask Project Genius to create a structured idea. It uses the secure Studio AI service and saves nothing until you choose to save.
5. Refine the wording or direction in the follow-up box.
6. Preview the suggestion on the selected real website page. The preview disables scripts, forms, buttons, and live links.
7. Save the project privately. Each save creates a new version, preserving earlier versions.

Project Genius creates a project concept and copy proposal. It does not create or publish a new public page by itself.

### 8. Save a private draft
Tap **Save my idea privately**. A saved draft is a request for a future website change. It does not alter the live website.

The full page-by-page editing boundaries are recorded in `PRIVATE_STUDIO_PAGE_CATALOG.md`. It lists each website page and explains which content may eventually be editable and which areas must stay protected.

## Protected parts of the website

Do not use the creative editor or AI to change:
- Class dates, schedules, available places, or live class records
- Registration forms or class sign-up links
- Payments, checkout, or Art Kit purchase processing
- Parent signatures, consent forms, or other submitted forms
- Legal notices, privacy, safety, refund, or cancellation policies
- Supabase data, account access, or website integrations

The visual editor and publishing system must keep these areas protected. Pricing and policy wording always needs owner review.

## If you cannot sign in
1. On the sign-in screen, tap **Forgot password?**.
2. Check the existing shared Studio email inbox for the recovery link.
3. Open the link on the same website and choose a new password of at least 12 characters.
4. This changes the password for both people who share the account. Tell the other person privately so they can sign in again.
5. Never send the password or recovery link through a chat or add it to GitHub.

Open **Help & Guidance** from the dashboard whenever you need the short instructions, password-recovery steps, photo privacy reminders, or an explanation of why a release control is disabled.

## Publish, restore, and version history

Open **Publish & Restore** or **Backups & Version History** to see the Release Center. It shows saved Studio versions and, when the required database setup is installed, page-level visual-content and seasonal-theme history. A page-level restore affects only that page's approved visual overlay; a theme restore affects only theme settings. Neither is a full website restore.

Live publishing and a complete website backup/full-site restore are deliberately disabled until a separate staging project, complete host-file backup, release process, and tested rollback are available. Do not treat the disabled controls as an error or try to bypass them.

## Download a copy of your saved Studio ideas

1. Open **My Saved Designs**.
2. Tap **Download a backup of my saved ideas**.
3. Keep the downloaded JSON file somewhere private and safe, such as the business's secure cloud folder.

This export contains saved Studio ideas, earlier draft versions, and design preferences. It does not include the public website files, original uploaded photos, class records, payments, parent forms, or signatures. It is an extra copy of Studio planning work, not a full website backup.

## Reopen an idea you already saved
1. Go to **Saved ideas & change history**.
2. Find the draft and tap **Continue editing**.
3. Make your changes and tap **Update private draft**. The Studio saves a backup of the previous draft before updating it.
4. To restore an earlier saved version, choose **Restore this version** in the draft's history, review it, and tap **Update private draft**. The current draft is backed up first.
5. To work on something different, tap **Start a new idea**.

## If something goes wrong

- If an upload fails, check the file type and size and try again once. If an iPhone HEIC photo cannot be opened by the browser, export/share it as a JPG and upload that copy.
- If the private library is unavailable, the storage setup may not yet be finished. Do not try to upload files to the public website instead.
- If the AI assistant is unavailable, save the idea privately. Do not paste passwords or API keys into the Studio.
- If you see anything that looks like a live website change, stop and contact the owner before continuing.
- Never change DNS, hosting settings, GitHub settings, Supabase project settings, or payment settings as part of ordinary website editing.

## Current limitations — important

The takeover pages, 14 standalone theme definitions, and 14 original theme illustrations are in the review branch. They have not been deployed to the website. The following still require implementation, approval, or real testing before the Studio is ready for independent day-to-day website management:

- Apply the reviewed Studio storage, theme-state, rate-limit, and draft-revision migrations only after an isolated staging project is available and the owner approves.
- Confirm the exact Supabase Auth password-recovery redirect allowlist for the final Studio and preview URLs.
- Verify the Gemini key is present and valid as a secure Edge Function secret in the approved environment. Never put API keys in the website, this guide, GitHub, or an AI prompt.
- Test real sign-in, password recovery, photo uploads, AI suggestions, and saved versions on the actual hosted preview with the existing shared account.
- Complete the visual editor's approved field coverage and regression-test every protected public feature.
- Keep the real-page preview safe: forms, buttons, scripts, links, payments, and dynamic class data remain disabled. It is not a full interactive clone of the live website.
- Test Photo Studio image CORS/canvas processing and all three optimized sizes on real iPhone photos and desktop browsers.
- Run a fresh full Python, SQL, browser, and Edge Function test suite with zero failures. The first 198-test run reported five failing assertions; those assertions have been corrected, but a fresh complete run is still outstanding.
- Test the 14 theme JSON files and artwork through the isolated hosted preview at phone, tablet, and desktop sizes. They are design overlays, not 14 full website copies.
- Implement and test a complete backup of the One.com public website files and a one-action full-site restore. The current Studio JSON export is not that backup.
- Complete owner-approved publishing, automatic release rollback, and a practice session with the sister before any live publishing is enabled.

The real-page preview currently applies supported headings, introductory wording, and selected images on supported pages. Project Genius uses the same read-only approach for its proposal preview. Neither is a complete preview of every editable field or dynamic data. Do not treat any preview or saved draft as a published change.
## Continuity and recovery

The owner should keep the shared account's recovery email/phone current and securely available to the sister through a trusted password manager or other private method. The built-in **Forgot password?** flow sends a recovery link to the existing shared inbox; changing the password affects both people. Do not store credentials in this repository.

The owner should also keep a current complete backup of the public website and One.com hosting files, plus a copy of the Studio handover guide. The Studio's JSON export is only a backup of Studio drafts, revisions, and preferences. A one-action full website restore is not ready. Before the Studio is used for publishing, the complete backup and rollback process must be implemented, tested, and practiced with the sister.
