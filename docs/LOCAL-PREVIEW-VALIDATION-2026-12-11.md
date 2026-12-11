# BUFSOU — Local Review-Only Preview Validation (2026-12-11)

**PR:** [#1 — Replace simulated publishing claims with safe review-only previews](https://github.com/waelimagination2025-jpg/bufsou-marketing-bot/pull/1)  
**Branch:** `empire/bufsou-preview-safety-20261211`  
**Scope:** Local unit tests and Python bytecode compilation for the Organic Cream preview module.

## Local verification

- **4/4 unit tests passed**:
  - existing local asset selection and explicit `NOT_PUBLISHED` state;
  - optional/configurable store URL;
  - no unsupported discount/guarantee/clinical claims in preview caption;
  - missing-assets fail-closed behavior.
- `python -m compileall` passed for the preview module/test tree.

The test run used synthetic MP4 fixture files and did not generate a real campaign.

## Execution boundary

- No OpenAI or Pexels API call was made.
- No FFmpeg render was run.
- No GitHub Actions workflow was dispatched.
- No social-platform account, publishing endpoint or paid API was used.
- The video-preview pipeline remains separately owner-gated because it requires API credentials and may incur charges.

## Remaining gates

1. Review owner-approved facts and any claims before campaign generation.
2. Approve any OpenAI/Pexels use and account budget before preview pipeline execution.
3. Review the generated local creative before any platform-specific integration.
4. Implement and separately authorize the official social publishing adapter only if required.

This is local test evidence for preview code, not proof of a live marketing operation, campaign publication, customers or revenue.
