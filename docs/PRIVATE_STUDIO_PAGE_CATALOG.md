# Private Studio — website page catalog and editing boundaries

This catalog was prepared from the current site/ directory. A page appearing here does not mean it is editable or publishable yet.

## Safe content areas the Studio may eventually edit

| Website page | Potential safe editing areas | Must remain protected |
|---|---|---|
| index.html — Homepage | Welcome heading and introduction, approved promotional copy, featured activity descriptions, Art Kit promotional wording only (owner review; checkout destination and purchase processing protected), announcement copy, approved gallery images and captions | Navigation destinations, class registration links, schedules, payments, forms, integrations, contact details unless separately owner-approved |
| about.html — About | Story, mission, general introductory wording, approved photos and captions | Business identity, contact routes, legal statements |
| classes.html — Classes | Introductory copy, category descriptions, approved class photos | Live class records, dates, times, capacity, availability, registration links and scheduling data |
| gallery.html — Project gallery | Approved project photos, captions, alt text, gallery ordering | Private/customer images without permission; any embedded personal information |
| faq.html — FAQs | General explanatory wording and presentation suggestions | Answers about prices, cancellations, refunds, safety, legal matters, or policies require owner review |
| contact.html — Contact | General welcome copy and approved decorative imagery | Email, phone, forms, map/contact destinations and integrations |
| what-to-expect.html — What to expect | Introductory wording, what-to-bring descriptions, approved illustrations | Safety instructions, age requirements, class commitments or policies require owner review |
| make-at-home.html — Make at home | Project descriptions, steps, illustrations and approved photos | Safety instructions and material warnings require owner review |
| draw.html — Drawing activities | Activity descriptions, instructions, approved artwork and illustrations | Safety warnings and external destinations |

## Owner-review or protected pages

| Website page | Studio behavior |
|---|---|
| class.html — Individual class | Read-only. It may display live class information and registration paths. Never edit class records, schedules, capacity or booking links. |
| register.html — Registration | Fully protected and read-only. No copy/layout editing that could alter consent, submission, registration, or payment behavior. |
| pricing.html — Pricing | Read-only until owner approval. Amounts, discounts, payment destinations, refund/cancellation wording, and purchase terms are protected. |
| safety.html — Safety | Read-only. Owner review required for every change to safety, supervision, materials, age suitability or risk wording. |
| terms.html — Terms | Fully protected; owner/legal review required. |
| privacy.html — Privacy | Fully protected; owner/legal review required. |
| referral-card.html — Referral card | Owner-reviewed only. Do not change referral conditions, incentives, tracking, codes or destinations. |
| 404.html — Not found | Technical/system page; do not edit through the family visual editor. |
| robots.txt, sitemap.xml, verification text files | Technical SEO and ownership files; do not expose in the visual editor. |

## Global protected systems

The editor must not change or generate operations for:
- Supabase tables, authentication, RLS, database functions, or customer records
- Class registration, scheduling, attendance, class capacity, and booking links
- Payments, checkout, Art Kit purchase processing, order records, and payment destinations
- Parent signatures, consent, submitted forms, and personal information
- Contact form delivery, email routing, phone number, addresses, social links, or integrations
- Privacy, terms, refund, cancellation, safety, and other policy commitments
- SEO verification files, canonical URLs, robots directives, sitemap generation, or deployment configuration
- Navigation and links to registration, checkout, account, or legal pages

## Required editor behavior

1. Only pages and named fields explicitly listed as safe may be offered as editable.
2. Protected pages should be marked Owner review or Not editable, not silently hidden.
3. AI suggestions are proposals only. The assistant must not invent dates, prices, availability, locations, age ranges, or policies.
4. Photos must be private until selected into an approved image slot in a reviewed draft. Uploading never publishes.
5. Preview must render the actual page template with proposed content in an isolated private preview. A generic concept card is not an exact preview.
6. Before publishing, create a recoverable snapshot of the exact previous public content and record approval (the shared Studio account in the current account arrangement).
7. Publishing must be limited to a narrow allowlist of content fields and media references. Never deploy arbitrary HTML, CSS, JavaScript, SQL, or whole-page replacements from AI output.
8. Run regression checks for registration, payments, Art Kit checkout, forms, contact delivery, mobile layout, links, accessibility, and SEO after publication.
9. Provide a one-step rollback to the exact previous content version and verify it.
10. If a proposed change touches a protected area or cannot be confidently classified, block publishing and request owner review.

## Scope note

The site inventory above reflects the repository branch inspected for this build. Before a future editor or publisher is enabled, compare it with the deployed One.com site and verify that no additional pages, scripts, redirects, or dynamic integrations exist. No live hosting files were inspected or changed as part of this catalog.
