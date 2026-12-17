# BUFSOU Bounded Media Download Hardening
Date: 2026-12-16
Repository: \`waelimagination2025-jpg/bufsou-marketing-bot\`
Base branch: \`hardening/no-auto-paid-publishing-20261216\`
Working branch: \`fix/bufsou-bounded-media-download-20261216\`

## Scope
This isolated repair retains the parent branch's default-off external-service gate, unique per-run output folders, HTTPS MP4 response validation, and no-publishing boundary. It addresses the remaining unbounded video download found during source review.

## Changes
- Stream downloaded video in bounded chunks rather than reading the complete response into memory.
- Enforce a 100 MiB hard byte limit even when the server omits or lies about Content-Length.
- Reject malformed, negative, or over-limit Content-Length values before creating the output file.
- Reject empty and non-byte response chunks.
- Create destination files exclusively; an existing destination is never overwritten.
- Remove partial output only when the current invocation created it.
- Close the response on success and failure.
- Add offline regression tests for normal streaming, declared and streamed oversize, empty response, invalid Content-Length, and preservation of pre-existing files.

## Safety boundary
- No OpenAI, Pexels, or social platform calls were made.
- No credentials were read.
- No media download, publishing, advertisement, customer contact, merge, release or deploy was performed.
- The API execution gate remains disabled unless the operator explicitly sets \`ENABLE_PAID_API_CALLS=true\`; that setting is not enabled by this work.

## Verification status
- Files were written to this isolated branch and must be read back before accepting the source change.
- Unit tests, compileall, package installation and full repository validation are pending an available permitted Python runtime.
- This branch is an unmerged candidate; the divergent BUFSOU repair branches remain untouched.
