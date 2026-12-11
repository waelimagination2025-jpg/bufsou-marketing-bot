# BUFSOU Marketing Asset — Operations and Publishing Safety

**Status:** Code changes staged for review; no workflow or campaign executed.

## Verified source constraints

- Promo contains four MP4 creative assets.
- The old Python campaign script contained raw HTML after its Python entry point, invalidating Python syntax.
- The former video pipeline used incorrect OpenAI response indexing and Pexels endpoint/response handling.
- Previous log lines claimed simulated social publishing success; no social-platform publishing APIs were implemented.

## New behavior

- Organic Cream Project creates a JSON preview only, selecting a local asset from the Promo folder.
- The preview is explicitly marked NOT_PUBLISHED and requires human review.
- Promotional text avoids unverified discounts, shipping promises and clinical outcomes.
- The video pipeline generates a voiceover and local MP4 preview only.
- No TikTok, Instagram, Facebook, YouTube or other publishing API is called.
- No campaign is sent, scheduled, boosted or posted by these scripts.

## Credentials and cost

The video preview requires OPENAI_API_KEY and PEXELS_API_KEY. Those services may incur usage charges under their respective account terms. Do not run the workflow unless the owner has explicitly approved the intended API usage and account budgets.

Do not put credential values into GitHub files, logs, command output or issue comments. Store secrets only in GitHub Actions Secrets or a suitable secret manager.

## Workflow policy

Both proposed workflows are manual-dispatch only. The video preview workflow has an explicit approval input defaulting to false. No workflow run was triggered during this code change.

Before enabling actual social publishing:
1. Implement the official API adapter for a single platform.
2. Review platform terms and account permissions.
3. Add content review and owner approval.
4. Add publication receipts, idempotency, deletion/withdrawal and audit trail.
5. Test against a sandbox or private account where available.
6. Obtain owner approval for the specific channel and campaign.
