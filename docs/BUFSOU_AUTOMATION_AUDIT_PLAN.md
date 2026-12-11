# Marketing Automation Audit Plan

**Scope:** marketing automation only. This document does not authorize new publication, account changes, spend, or changes to the commerce or finance systems.

## Evidence observed on 11 December 2026
The GitHub Actions API returned 944 workflow runs. The newest 10 returned runs were completed with failure conclusions; the newest returned event was 19 September 2026. No newer workflow run appeared in that response. This is stale evidence, not proof of the current external publisher state. The repository currently contains marketing scripts, workflows and promotional media; presence of code or a log is not proof of public posting.

## Audit sequence
1. Snapshot the default branch SHA and enumerate workflows, scripts, assets and dependencies.
2. Fetch run logs for the latest failures; separate workflow startup failure, job failure, test failure and provider rejection.
3. Trace each workflow from trigger to script, provider adapter and persisted audit log.
4. Classify publication calls as dry-run, simulated log, provider-accepted or publicly visible.
5. Check credentials by name/reference only; never print or commit secret values.
6. Add deterministic tests for scheduling, idempotency, retries, media validation, content/rights and rate limits.
7. Stage small reversible repairs on a branch and PR; no auto-merge or live publication.
8. Verify a public post only with platform-side evidence and explicit owner authorization.

## Data boundary
Do not copy customer PII, finance, supplier contracts, inventory, checkout, orders or commission ledgers into this public repository.
