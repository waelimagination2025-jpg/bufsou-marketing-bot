import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from unittest.mock import patch

import app


class CampaignPlanTests(unittest.TestCase):
    def test_off_peak_returns_idle(self):
        now = datetime(2026, 12, 16, 9, tzinfo=ZoneInfo("America/New_York"))
        self.assertEqual(app.build_campaign_plan(now)["status"], "IDLE")

    def test_peak_without_asset_fails_closed(self):
        now = datetime(2026, 12, 16, 12, tzinfo=ZoneInfo("America/New_York"))
        with tempfile.TemporaryDirectory() as tmp:
            result = app.build_campaign_plan(now, tmp)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "no_campaign_video_asset_found")

    def test_peak_with_asset_is_plan_only(self):
        now = datetime(2026, 12, 16, 12, tzinfo=ZoneInfo("America/New_York"))
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "promo1.mp4").write_bytes(b"synthetic")
            with patch.dict("os.environ", {"MY_STORE_URL": "https://shop.example"}):
                result = app.build_campaign_plan(now, tmp)
        self.assertEqual(result["status"], "PLAN_READY")
        self.assertEqual(result["publishing"], "NOT_CONFIGURED")
        self.assertIsNone(result["performance_claim"])

    def test_naive_datetime_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            app.build_campaign_plan(datetime(2026, 12, 16, 12))


if __name__ == "__main__":
    unittest.main()
