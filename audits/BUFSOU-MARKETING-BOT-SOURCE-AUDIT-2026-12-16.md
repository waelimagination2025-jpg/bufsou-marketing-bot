# BUFSOU Marketing Bot — Source Integrity Audit
Date: 2026-12-16
Base inspected: `main`
Audit branch: `audit/source-integrity-20261216`
Classification: SOURCE REVIEW / NOT RUNTIME VERIFIED

## Scope and exact source evidence

| Path | Blob SHA | Review result |
|---|---|---|
| `Organic Cream Project/app.py` | `bbcec37c4459711b169d50a4f6b9ff7d68833f02` | Python source is followed by raw HTML/JavaScript at module scope after the `__main__` block. Python parses the whole file before execution, so this file is syntactically invalid as a Python module. |
| `auto_shorts_engine.py` | `435db9c0723b3eb1372720145751b8781d69f746` | OpenAI response access uses `response.choices.message.content`; `choices` is a sequence and must be indexed before accessing `message.content`. |
| `.github/workflows/viral_publisher.yml` | `c8c32459a2f630a23cad115c085783edcf911bfa` | Scheduled and manual workflow installs dependencies and invokes the engine with OpenAI and Pexels secrets. No workflow execution was initiated. |

## Confirmed source-level findings

1. **Blocking Python syntax defect — `Organic Cream Project/app.py`.** Raw `<!-- ... -->`, `<script>` and JavaScript statements appear after the Python entry point. They are not Python comments or strings. The module cannot pass Python parsing until the tracking snippet is moved to a separate HTML/template asset or safely represented as data.
2. **OpenAI response access defect — `auto_shorts_engine.py`.** The code accesses `response.choices.message.content`. The expected Chat Completions structure exposes a choices list; the first choice must be selected before reading its message content.
3. **Pexels request/response defect — `auto_shorts_engine.py`.** The code requests the public site root `https://pexels.com`, then assumes a nested `videos.video_files.link` response. This does not implement a video-search API request and does not correctly select a downloadable video-file URL.
4. **Publishing is not implemented.** The ten-platform loop only prints success messages. No platform upload/publish API clients, authentication, upload calls, or response validation are present in this file. The printed deployment statements are not evidence of publication.
5. **FFmpeg/rendering is not implemented in the reviewed engine.** The source prints that rendering and caption injection succeeded, but the reviewed file contains no FFmpeg invocation or caption-rendering operation.
6. **Paid external dependency gate.** The workflow injects `OPENAI_API_KEY` and calls model `gpt-4o`. No workflow was run and no paid API was called.

## Acceptance boundary

- Source files were fetched from GitHub and reviewed as text.
- No Python compile, pytest, integration test, workflow run, API call, video generation, upload, or publication was executed.
- Repository tree contained 14 entries and no test files at the time of inspection; this is a bounded tree observation, not proof that no tests exist outside the inspected branch/tree.
- No source implementation was changed by this audit.
- This audit does not establish commercial readiness, platform compliance, customer demand, revenue, or production operation.

## Recommended repair order

1. Separate tracking HTML/JavaScript from `app.py`; add a compile regression test.
2. Correct OpenAI response extraction and add a mocked response test.
3. Replace the Pexels root request with a documented video-search request; validate status, JSON schema, empty results, and download URL before writing files.
4. Replace simulated platform success prints with explicit per-platform adapter interfaces and truthful `NOT_CONFIGURED / UPLOAD_PENDING / PUBLISHED / FAILED` states. Keep credentials absent in tests.
5. Add an offline synthetic test suite for pipeline orchestration and failure handling.
6. Keep all paid API calls and live publishing behind separate owner approval; no live credentials in tests.

## Disposition

`SOURCE DEFECTS CONFIRMED / FIX NOT IMPLEMENTED / TESTS NOT RUN / NOT PRODUCTION READY`.
