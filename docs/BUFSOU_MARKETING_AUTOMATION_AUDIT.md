# BUFSOU Marketing Automation — Evidence Audit & Repair Specification

**Audit date:** 11 Dec 2026  
**Repository:** waelimagination2025-jpg/bufsou-marketing-bot  
**Branch at audit:** main  
**Scope:** read-only code and workflow inspection. This note does not publish, delete or modify campaigns.

## 1. Current repository evidence

- The inspected repository tree has 10 file blobs across marketing code, campaign assets and workflow definitions.
- Two workflow families were found: French Atelier Auto Publisher and BUFSOU Omni-Channel Autopilot Engine.
- The latest ten workflow runs returned by the GitHub Actions API were completed with conclusion failure, dated 18–19 September 2026. A fresh run-log/root-cause review is still required; the conclusion alone does not reveal the cause.
- Organic Cream Project/app.py explicitly describes its upload as a simulated TikTok/Shorts/Reels upload. Its default MY_STORE_URL is a placeholder and the checked workflow sets an example Vercel URL. Neither proves a live storefront.
- auto_shorts_engine.py announces successful deployment to ten platforms but contains no platform upload clients, OAuth flows, post IDs or API response verification. Console messages are not publication evidence.

## 2. Code-level defects before reactivation

### auto_shorts_engine.py

1. **Invalid OpenAI response indexing.** response.choices.message.content treats choices as a single object. Choices is a list; select and validate an item before extracting content.
2. **Incorrect Pexels endpoint.** The script calls the Pexels homepage (https://pexels.com) then assumes a videos.video_files.link response. Use the documented video-search API route, query parameters, authentication header and schema validation.
3. **Insufficient credential and HTTP handling.** Missing keys, non-2xx responses, malformed JSON, empty results and download failures need explicit handling, timeouts and bounded retries.
4. **No verified rendering step.** The code claims FFmpeg rendering and caption injection but does not invoke FFmpeg or verify codec, duration, resolution or captions.
5. **No actual platform publisher.** The loop only prints deployed messages. A real publisher must use authorized APIs, inspect responses, persist post/job IDs and verify status before reporting success.
6. **No idempotency or audit trail.** Retries must not create duplicate posts. Store content hash, campaign ID, destination, API response, attempt count and final verified state.
7. **No budget/cost gate.** Model calls, stock media and platform usage need cost ceilings and rights checks.

### Organic Cream Project/app.py

1. It prints a simulated upload-success event rather than calling a social-platform API.
2. It chooses media and target city randomly; this does not prove audience targeting, distribution or conversion.
3. It embeds a fixed discount and product/clinical-style marketing claims. Validate price, offer expiry, shipping terms and substantiation; remove unsupported efficacy, certification or clinical implications.
4. Its fallback store URL is a placeholder. Fail closed when the production URL is absent.
5. Do not re-enable hourly scheduling until dry-run, rate control, deduplication, error reporting and human publication approval are tested.

## 3. Safe recovery sequence

| Gate | Action | Pass condition |
|---|---|---|
| M0 | Preserve current branch and collect complete failed-run logs | Immutable source SHA and log artifact for each failed run |
| M1 | Keep scheduled publishing inactive pending diagnosis | No unintended public posting during repair |
| M2 | Build isolated tests for OpenAI, Pexels, downloads and rendering | Mocked API contract tests and one lawful sample asset |
| M3 | Add real FFmpeg render/validation | Probe verifies duration, dimensions, codec, audio and captions |
| M4 | Add per-platform publisher adapters | Successful sandbox/test response with post ID and verified status |
| M5 | Add rights and claims gate | Asset provenance, license/permission and substantiation record |
| M6 | Add cost caps, rate limits, idempotency, retries and dead-letter handling | Replay creates no duplicate and respects cost cap |
| M7 | Independent dry-run and owner approval | Signed approval for one explicitly scoped pilot post |
| M8 | Controlled pilot and measurement | Verified post receipt, clicks/conversions and cost ledger |

## 4. Publication receipt schema

campaign_id, content_hash, platform, destination_account, asset_sha256, rights_reference, caption_version, requested_at, api_request_id, platform_post_id, status_verified_at, published_url, cost_actual, approver, rollback_or_takedown_reference.

A console line, planned schedule, HTTP 200 from a website homepage or local media render is not evidence of a live post.

## 5. Secrets and privacy

- Keep OpenAI, Pexels and platform credentials in GitHub Actions secrets or a managed secret store, never in source files or logs.
- Use least-privilege tokens, rotation, expiry and platform-specific scopes.
- Redact personal data and never infer a person's wealth, health or sensitive traits from a location list.
- Respect each platform's automation, advertising and data-use requirements.

## 6. Explicit non-claims

This audit does not claim that the storefront is live, a campaign was published, an audience segment was reached or sales were generated. Historical Atelier Paris reports describe local visual tests and a storefront package, but a live domain, payment flow and analytics credentials were not established by this repository inspection.