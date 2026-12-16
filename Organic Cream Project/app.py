"""BUFSOU campaign scheduler — planning only; it never publishes content."""
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

TARGET_PEAK_HOURS = (12, 16, 18, 20)
VIDEO_ASSETS = ("promo1.mp4", "promo2.mp4", "promo3.mp4", "promo4.mp4")


def build_campaign_plan(now=None, asset_dir="."):
    """Return a transparent dry-run plan; no upload or performance claim is made."""
    current = now or datetime.now(ZoneInfo("America/New_York"))
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    if current.hour not in TARGET_PEAK_HOURS:
        return {"status": "IDLE", "reason": "outside_configured_schedule",
                "timezone": str(current.tzinfo), "scheduled_hour": current.hour}

    available = [name for name in VIDEO_ASSETS if (Path(asset_dir) / name).is_file()]
    if not available:
        return {"status": "BLOCKED", "reason": "no_campaign_video_asset_found",
                "timezone": str(current.tzinfo), "scheduled_hour": current.hour}

    store_url = os.getenv("MY_STORE_URL", "").strip()
    return {
        "status": "PLAN_READY",
        "asset": available[0],
        "store_url": store_url or None,
        "timezone": str(current.tzinfo),
        "scheduled_hour": current.hour,
        "publishing": "NOT_CONFIGURED",
        "performance_claim": None,
    }


def run_elite_quad_video_pipeline():
    plan = build_campaign_plan()
    print(f"[CAMPAIGN PLAN] {plan}")
    print("[DRY RUN ONLY] No social platform upload, geo-targeting, discount, "
          "shipping promise, or performance result was asserted.")


if __name__ == "__main__":
    run_elite_quad_video_pipeline()
