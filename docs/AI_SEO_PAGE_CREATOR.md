# AI SEO Page Creator

## Purpose
Create one substantial, original SEO landing-page draft from a manually supplied topic. It reuses the existing Gemini client and approved business facts. It is manually triggered to avoid mass-producing thin or repetitive pages.

## Run it
1. Open GitHub Actions.
2. Select AI SEO Page Creator (review-only drafts).
3. Choose Run workflow.
4. Enter one topic and, optionally, a unique slug.
5. Review the generated artifact and pull request.

The workflow requires the existing GEMINI_API_KEY GitHub Actions secret. Google's free API tier and quotas are controlled by Google and can change; unlimited free generation is not guaranteed.

## Safety and publication boundary
- Output is written only to seo-drafts/, outside the public site/ directory.
- Draft HTML contains noindex, nofollow and a prominent private-draft warning.
- Drafts are not added to the sitemap.
- The workflow opens a review-only pull request and never merges it.
- The workflow never runs the One.com deployment workflow.
- It does not change forms, scripts, styles, navigation, registration, schedules, prices, checkout, payments, policies, customer data, or existing public pages.
- AI output is schema-validated and generated copy is HTML-escaped before rendering.
- The model is instructed not to invent current offerings, venues, dates, age ranges, prices, credentials, testimonials, or outcomes. Human review remains mandatory.

## Before publication
A human must verify every business-specific statement against the current official website or directly with the team, check for duplication/cannibalization, edit the page for usefulness and accuracy, and separately approve any later move into the public website. This tool does not guarantee indexing, rankings, traffic, or conversions.

## Cost
The workflow uses the repository's existing GitHub Actions allowance and existing Gemini API credential. GitHub and Google free-tier limits, model availability, and account billing settings still apply. No new paid provider or subscription is introduced by this code.
