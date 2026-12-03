# AI provider setup (free-first)

## Provider order

- Email Agent: Gemini primary, then OpenRouter's fixed `openrouter/free` route when Gemini is unavailable or returns invalid JSON.
- AI Receptionist: configured Gemini models first, then `openrouter/free`.
- Studio Design Assistant: Gemini first, then `openrouter/free`.
- Project Genius: Gemini, then Groq only when `GROQ_FREE_TIER_ENABLED=true` (restricted to `openai/gpt-oss-120b` or `openai/gpt-oss-20b`), then `openrouter/free`.

## No-paid-model guard

The OpenRouter adapter hard-codes `openrouter/free` in server-side code. Callers cannot submit a model ID, and the adapter does not read a model override from an environment variable. This router selects a currently available $0 model. Do not replace it with a paid model ID.

No premium provider or automatic paid fallback is enabled. Do not add billing credentials or enable a paid tier without the owner's separate approval.

## Groq free-tier guard

Project Genius disables Groq unless the Supabase project secret `GROQ_FREE_TIER_ENABLED` is exactly `true`. Keep the GitHub repository variable of the same name set to `false` or unset unless you have verified that the Groq account is still on its Free plan. The code restricts model IDs to the documented free-plan text models `openai/gpt-oss-120b` and `openai/gpt-oss-20b`; the Groq Free Plan limits page lists 30 RPM, 1,000 RPD, 8,000 TPM and 200,000 TPD for these models, but the exact limits for your organization are shown in the Groq console. Do not upgrade the Groq account to Developer tier: the same API can become billable after that upgrade.

Sources: https://console.groq.com/docs/rate-limits and https://console.groq.com/docs/billing-faqs

## OpenRouter limits

OpenRouter currently documents free-variant limits of 20 requests/minute and 50 requests/day on an unfunded account. Failed attempts count against the daily allowance. Buying at least $10 of credits raises the documented daily limit, but this project deliberately does not rely on that and must not purchase credits. Free-model availability, provider capacity, and model behavior can change. Confirm the current account limits in the OpenRouter dashboard before relying on a quota.

Source: https://openrouter.ai/collections/free-models/

## Secrets

- GitHub Actions: `OPENROUTER_API_KEY` repository secret.
- Supabase Edge Functions: `OPENROUTER_API_KEY` project secret. The manual AI Receptionist deployment workflow transfers this secret when run. Supabase project secrets are shared with Edge Functions in that project.
- Email Agent: the `email-agent.yml` workflow passes the GitHub secret to the job environment.

Never place API keys in source files, frontend code, prompts, logs, or commits. Do not paste keys into ChatGPT.

## Monitoring and limits

Provider-side usage and quota enforcement remain authoritative. OpenRouter's dashboard should be checked for request usage and rate-limit responses. This change does not create a shared cross-application usage database or proactive low-quota alerting; those require a separate telemetry design and approval. Application logs must never contain prompts, customer messages, or API keys.

## Deployment safety

Code changes are proposed on a feature branch and must be reviewed and merged before deployment. The new `deploy-ai-functions.yml` workflow is manual only and defaults to a true read-only dry run. Selecting a function transfers configured secrets to Supabase and deploys the selected Edge Function(s). The existing Studio website upload workflow's owner lock is not changed. The Studio website upload workflow's existing owner lock is not changed.