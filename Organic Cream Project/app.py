"""Create a safe, review-only campaign preview. This module never publishes content."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[1]
PROMO_DIR = REPO_ROOT / "Promo"
OUTPUT_DIR = REPO_ROOT / "campaign_previews"


def build_campaign_preview(
    now: datetime | None = None,
    promo_dir: Path | None = None,
    store_url: str | None = None,
) -> dict[str, Any]:
    """Build a deterministic preview using only existing local assets."""
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    local_time = now.astimezone(ZoneInfo("America/New_York"))
    asset_dir = promo_dir or PROMO_DIR
    assets = sorted(asset_dir.glob("*.mp4"))
    if not assets:
        raise FileNotFoundError(f"No .mp4 campaign assets found in {asset_dir}")

    selected = assets[local_time.weekday() % len(assets)]
    safe_store_url = (store_url if store_url is not None else os.getenv("MY_STORE_URL", "")).strip()
    caption = (
        "Discover the BUFSOU Atelier collection. "
        "Explore product details and choose the items that suit your routine."
    )
    if safe_store_url:
        caption += f" More information: {safe_store_url}"

    return {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "planning_timezone": "America/New_York",
        "planning_local_time": local_time.isoformat(),
        "asset_name": selected.name,
        "asset_path": str(selected.relative_to(REPO_ROOT)) if selected.is_relative_to(REPO_ROOT) else str(selected),
        "caption": caption,
        "store_url_configured": bool(safe_store_url),
        "publish_status": "NOT_PUBLISHED",
        "review_required": True,
        "approval_required_before_external_publication": True,
        "claims_policy": "No unverified discounts, shipping promises, clinical outcomes or performance claims.",
    }


def write_preview(preview: dict[str, Any], output_dir: Path | None = None) -> Path:
    target_dir = output_dir or OUTPUT_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = target_dir / f"campaign-preview-{stamp}.json"
    target.write_text(json.dumps(preview, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def main() -> int:
    preview = build_campaign_preview()
    path = write_preview(preview)
    print(f"PREVIEW_READY: {path}")
    print("NOT_PUBLISHED: human review and explicit platform authorization are required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
