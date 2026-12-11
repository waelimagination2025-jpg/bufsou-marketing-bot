import importlib.util
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "app.py"
SPEC = importlib.util.spec_from_file_location("organic_cream_preview", MODULE_PATH)
APP = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(APP)


class CampaignPreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.asset_dir = Path(self.temp.name)
        (self.asset_dir / "promo-a.mp4").write_bytes(b"fixture-a")
        (self.asset_dir / "promo-b.mp4").write_bytes(b"fixture-b")
        self.now = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)

    def tearDown(self):
        self.temp.cleanup()

    def test_preview_uses_existing_asset_and_does_not_publish(self):
        preview = APP.build_campaign_preview(self.now, self.asset_dir)
        self.assertIn(preview["asset_name"], {"promo-a.mp4", "promo-b.mp4"})
        self.assertEqual(preview["publish_status"], "NOT_PUBLISHED")
        self.assertTrue(preview["review_required"])

    def test_store_url_is_optional_and_configurable(self):
        preview = APP.build_campaign_preview(self.now, self.asset_dir, "https://example.test")
        self.assertTrue(preview["store_url_configured"])
        self.assertIn("https://example.test", preview["caption"])

    def test_no_unverified_promotional_claims(self):
        preview = APP.build_campaign_preview(self.now, self.asset_dir, "")
        caption = preview["caption"].lower()
        self.assertNotIn("% off", caption)
        self.assertNotIn("guaranteed", caption)
        self.assertNotIn("clinically proven", caption)

    def test_missing_assets_fail_closed(self):
        empty_dir = Path(self.temp.name) / "empty"
        empty_dir.mkdir()
        with self.assertRaises(FileNotFoundError):
            APP.build_campaign_preview(self.now, empty_dir)


if __name__ == "__main__":
    unittest.main()
