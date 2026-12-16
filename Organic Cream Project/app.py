import os
import random
from datetime import datetime
import pytz


def run_elite_quad_video_pipeline():
    """Select a scheduled campaign asset and print a local dry-run caption."""
    est_timezone = pytz.timezone("America/New_York")
    current_est_time = datetime.now(est_timezone)
    current_hour = current_est_time.hour

    store_url = os.environ.get("MY_STORE_URL", "").strip()
    if not store_url:
        raise RuntimeError("MY_STORE_URL must be configured with the real store URL.")

    print(
        "[SYSTEM LOG] Local campaign dry run at "
        f"{current_est_time.strftime('%Y-%m-%d %H:%M:%S %Z')}"
    )
    print(f"[SYSTEM LOG] Campaign destination: {store_url}")

    target_peak_hours = [12, 16, 18, 20]
    luxury_target_zones = [
        {"city": "Beverly Hills, California", "zip": "90210", "segment": "Luxury skincare audience"},
        {"city": "Manhattan, New York", "zip": "10021", "segment": "Luxury skincare audience"},
        {"city": "Malibu, California", "zip": "90265", "segment": "Luxury skincare audience"},
        {"city": "Palm Beach, Florida", "zip": "33480", "segment": "Luxury skincare audience"},
    ]
    video_campaign_pool = ["promo1.mp4", "promo2.mp4", "promo3.mp4", "promo4.mp4"]

    if current_hour not in target_peak_hours:
        print(f"[IDLE] Current New York hour ({current_hour}:00) is outside configured campaign slots.")
        return

    active_video = random.choice(video_campaign_pool)
    active_zone = random.choice(luxury_target_zones)
    video_path = os.path.join("Promo", active_video)

    if not os.path.isfile(video_path):
        raise FileNotFoundError(f"Campaign video asset is missing: {video_path}")

    caption = (
        "Discover BUFSOU Atelier Paris skincare. Explore the collection: "
        f"{store_url} | Campaign audience: {active_zone['city']} "
        f"({active_zone['zip']}) | #skincare #beauty"
    )

    print(f"[ASSET VERIFIED] Campaign video exists: {video_path}")
    print(f"[DRY RUN ONLY] Selected audience segment: {active_zone['segment']}")
    print(f"[CAPTION PREVIEW] {caption}")
    print("[NOT PUBLISHED] No social-platform API upload was attempted.")


if __name__ == "__main__":
    run_elite_quad_video_pipeline()
