# Little Creative Minds Private Studio — Family Guide

This guide is written for the person maintaining the website, not a web developer.

## What the Studio is for

The Studio is a private workspace for planning safe improvements to the Little Creative Minds website. It is designed to work on a phone or computer.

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

### 3. Choose a creative direction
1. Open **Creative looks**.
2. Pick a season or occasion.
3. Pick a color direction and overall feeling.
4. Save the preference.

These choices are planning preferences only until a future publishing workflow is completed.

### 4. Plan a page change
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

### 5. Ask the AI design assistant
1. Describe your idea first.
2. Tap **Ask the AI design assistant**.
3. Read the summary, suggested wording, Google title and search-description ideas, visual direction, photo guidance, and accessibility tips.
4. Keep talking to the assistant in the follow-up box. For example, ask it to make the wording warmer, the design simpler, the colors softer, or explain a suggestion. The assistant keeps a short recent conversation so it can refine the same idea.
5. If the updated suggestion is useful, tap **Add these ideas to my draft**.
6. Review everything and tap **Save my idea privately**. This saves the proposal and recent conversation with your private draft; save before leaving the page if you want to keep them.

The AI assistant can have a short, multi-turn design conversation and refine its proposal. It only suggests ideas and fills your private draft when you choose to add them. It cannot publish, edit the live site, or change business records. If it says the assistant is not connected, save your idea as a private draft and ask the owner to complete the secure Supabase configuration.

### 6. Save a private draft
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

## Download a copy of your saved Studio ideas

1. Open **Saved ideas & change history**.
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

This guide describes the current foundation and planned workflow. The following still require implementation and real testing before the Studio is ready for independent day-to-day website management:
- Applying the private storage/theme/rate-limit/draft-revision migration in Supabase
- Allowlisting the production Studio and isolated preview URLs as Supabase Auth password-recovery redirect destinations
- Configuring the Gemini key as a Supabase Edge Function secret
- Testing real sign-in, uploads, and AI suggestions with the existing shared account
- Direct editing of approved content fields on the actual website page templates
- A complete exact preview including live dynamic class information (the current safe preview intentionally disables dynamic data and interactive features)
- Owner approval, safe publishing, version backups, and tested rollback
- A practice session with the sister

The real-page preview currently applies selected headings, introductory wording, supported About-page story/mission text, the homepage featured-section heading, homepage button wording (link destination unchanged), gallery captions, and supported image changes; it is not a complete preview of every editable field. Do not treat any preview or saved draft as a published change.

## Continuity and recovery

The owner should keep the shared account's recovery email/phone current and securely available to the sister through a trusted password manager or other private method. The built-in **Forgot password?** flow sends a recovery link to the existing shared inbox; changing the password affects both people. Do not store credentials in this repository.

The owner should also keep a current backup of the website and a copy of the Studio handover guide. Before the Studio is used for publishing, the backup and rollback process must be tested and documented with the sister.
