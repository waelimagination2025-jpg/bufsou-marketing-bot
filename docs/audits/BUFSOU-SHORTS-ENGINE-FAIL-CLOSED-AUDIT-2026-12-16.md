# BUFSOU Short Video Engine — Fail-Closed Repair Audit
Date: 2026-12-16
Repository: `waelimagination2025-jpg/bufsou-marketing-bot`
Branch: `fix/shorts-engine-fail-closed-20261216`

## Defects confirmed in the original source
1. OpenAI Chat Completions response accessed `response.choices.message.content`; the SDK response uses a choices list and requires `choices[0].message.content`.
2. Pexels request targeted the website root `https://pexels.com`, not the video-search endpoint.
3. Pexels response parsing treated `video_files` as a single object rather than a list.
4. No explicit API-key validation or HTTP timeouts existed.
5. The script printed false claims that videos had been rendered and deployed across ten social platforms. No platform publishing integration existed in this source.
6. OpenAI dependency is pinned to 1.12.0; runtime compatibility with the pinned package was not tested.

## Changes
- Corrected OpenAI response extraction and reject empty/non-text completions.
- Use Pexels video-search endpoint and parse the returned `video_files` list safely.
- Add request timeouts and HTTP error handling.
- Add explicit external-service opt-in. Default mode performs no API calls, downloads or external work.
- Require both credentials only after explicit opt-in.
- Keep output local and state clearly that no publishing, ad placement or customer contact is implemented.
- Add tests for response parsing, invalid payloads, fail-closed defaults and credential validation.

## Verification
- Source, tests and audit were read back from GitHub after commit.
- A local isolated harness was reconstructed from the read-back source and test logic; Python bytecode compilation passed and 7/7 tests passed.
- This was a source-equivalent harness, not a full repository checkout or byte-for-byte test run of the remote files.
- No external API, paid service, media download, advertising or publishing was run.
- Full repository suite, pinned-dependency integration, production runtime and social publishing remain NOT RUN / NOT IMPLEMENTED.


## Session148 additional test coverage
- Added negative tests rejecting non-HTTPS media URLs, non-MP4 assets, and malformed `video_files` entries.
- The source continues to accept only HTTPS MP4 candidates and raises `ValueError` when no usable candidate exists.
- Tests were added to the PR branch and read back; no Python test execution or external API call is claimed in Session148.
