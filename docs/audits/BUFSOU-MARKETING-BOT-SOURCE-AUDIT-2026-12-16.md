# BUFSOU Marketing Bot — Source Audit
Date: 2026-12-16
Repository: waelimagination2025-jpg/bufsou-marketing-bot
Audit branch: audit/bufsou-marketing-bot-source-review-20261216
Base: main
Status: SOURCE AUDIT COMPLETE — IMPLEMENTATION / RUNTIME NOT VERIFIED

## Scope and evidence
Read-only inspection of:
- `Organic Cream Project/app.py` (blob `bbcec37c4459711b169d50a4f6b9ff7d68833f02`)
- `auto_shorts_engine.py` (blob `435db9c0723b3eb1372720145751b8781d69f746`)
- `requirements.txt` (blob `3678454170b6b475765f9ca552050778ccb7143a`)
- `.github/workflows/main.yml` (blob `58bb47f6d39ffbae39a262b6fb18386032e7946a`)
- `.github/workflows/viral_publisher.yml` (blob `c8c32459a2f630a23cad115c085783edcf911bfa`)

The repository root `README.md` and root `app.py` returned 404 on main; this means those exact paths were not present/readable at audit time, not that documentation is absent elsewhere.

## Findings

### Critical — Python entry point contains non-Python markup
`Organic Cream Project/app.py` executes Python and then appends raw Google Analytics HTML/JavaScript tags after the `if __name__ == "__main__":` block. As a single .py file, this is invalid Python syntax and should fail parsing before the workflow can run the intended function.

### Critical — OpenAI response extraction is incorrect
`auto_shorts_engine.py` uses `response.choices.message.content`. The Chat Completions response exposes a choices collection; the message is accessed through an individual choice (for example, `response.choices[0].message.content`). The current expression will fail.

### Critical — Pexels request and response parsing are not an API integration
The code requests `https://pexels.com` rather than the documented video-search API endpoint, then assumes a `videos.video_files.link` response shape. No query or valid response-item selection is implemented. This is not a functioning Pexels video retrieval path.

### High — Publishing and rendering are simulated, not implemented
The script prints successful rendering and successful deployment messages, but does not invoke FFmpeg, add captions, or call platform publishing APIs. The loop over ten platform labels only prints messages. These logs must not be treated as published posts, delivered videos, or campaign results.

### High — Workflow execution is externally gated
`.github/workflows/viral_publisher.yml` installs dependencies and invokes the broken script on a schedule and by manual dispatch. It requires OpenAI and Pexels secrets and calls the `gpt-4o` API. No workflow was run and no paid API was called. Hosted Actions quota is already recorded as externally blocked in the portfolio blocker register.

### High — Product / campaign claims need validation
`Organic Cream Project/app.py` contains a placeholder fallback store URL and campaign copy asserting a 62% discount and complimentary US shipping. The audit found no evidence in these files that the offer, inventory, shipping terms, product claims, or store URL are validated. Treat these as unverified marketing content, not approved claims.

### Medium — Duplicate scheduled automation paths
The repository has two independent scheduled workflows: an hourly workflow invoking `Organic Cream Project/app.py` and a six-hour workflow invoking `auto_shorts_engine.py`. Their execution scopes and shared publishing safeguards are not coordinated. Neither workflow was run.

### Medium — Dependency declaration is incomplete / inconsistent
`requirements.txt` declares OpenAI, requests and edge-tts, but not pytz, which the hourly workflow installs separately. The two workflows therefore have different dependency installation contracts. Pinning and reproducibility need review before runtime acceptance.

## Acceptance matrix
| Layer | Result |
|---|---|
| Source files located and read | VERIFIED |
| Static source findings documented | VERIFIED |
| Python syntax check | NOT RUN — no repository checkout/runtime |
| Unit / integration tests | NOT RUN — none executed in this audit |
| API connectivity | NOT RUN |
| Video rendering / captioning | NOT IMPLEMENTED by inspected script |
| Real platform publishing | NOT IMPLEMENTED by inspected script |
| Runtime verification | UNKNOWN / NOT VERIFIED |
| Production readiness | NOT READY |
| Paid API usage | NONE |
| GitHub Actions execution | NONE |

## Recommended repair order (not yet implemented)
1. Separate analytics HTML into an HTML/template asset; restore a pure-Python entry point.
2. Correct Chat Completions choice indexing and add response validation / explicit missing-key handling.
3. Implement Pexels video-search API request, timeout/error handling, and selection of a valid downloadable video file.
4. Either implement actual FFmpeg render/caption steps or remove the success claims until they exist.
5. Keep publishing disabled until each platform has an authenticated, documented adapter, dry-run mode, idempotency, and explicit owner approval.
6. Consolidate or clearly partition the two scheduled workflows; use a shared pinned dependency contract.
7. Verify offer, price, discount, shipping, product claims, and store URL before any external campaign.

## Safety / disposition
- No source code was changed.
- No secrets were read or exposed.
- No paid API, subscription, hosted runner, or external publishing action was used.
- No merge, release, publish, or deployment was performed.
- This audit does not establish customer demand, revenue, conversion, or commercial readiness.

## Resume condition
A separate implementation task may begin on an isolated branch after scope is approved. First restore syntax correctness and add offline tests with mocked OpenAI/Pexels clients; do not call paid APIs or publish externally.
