import unittest
from types import SimpleNamespace
from unittest.mock import patch

from auto_shorts_engine import (
    extract_openai_text,
    run_pipeline,
    select_pexels_video_url,
    validate_external_config,
)


class OpenAIResponseTests(unittest.TestCase):
    def test_reads_first_choice_message_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Draft script  "))]
        )
        self.assertEqual(extract_openai_text(response), "Draft script")

    def test_rejects_empty_choices(self):
        with self.assertRaises(ValueError):
            extract_openai_text(SimpleNamespace(choices=[]))


class PexelsResponseTests(unittest.TestCase):
    def test_selects_https_mp4_from_video_files(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "file_type": "video/mp4"}
        ]}]}
        self.assertEqual(
            select_pexels_video_url(payload),
            "https://cdn.example/video.mp4",
        )

    def test_rejects_empty_search_results(self):
        with self.assertRaises(ValueError):
            select_pexels_video_url({"videos": []})

    def test_rejects_non_https_video_links(self):
        payload = {"videos": [{"video_files": [
            {"link": "http://cdn.example/video.mp4", "file_type": "video/mp4"}
        ]}]}
        with self.assertRaises(ValueError):
            select_pexels_video_url(payload)

    def test_rejects_non_mp4_video_files(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mov", "file_type": "video/quicktime"}
        ]}]}
        with self.assertRaises(ValueError):
            select_pexels_video_url(payload)

    def test_rejects_malformed_video_file_entries(self):
        payload = {"videos": [None, {"video_files": "not-a-list"}]}
        with self.assertRaises(ValueError):
            select_pexels_video_url(payload)


class SafetyTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_mode_makes_no_external_calls(self):
        with patch("requests.get") as get:
            result = await run_pipeline(allow_external=False, env={})
        self.assertEqual(result, {"status": "dry_run"})
        get.assert_not_called()

    def test_external_services_require_explicit_opt_in(self):
        with self.assertRaises(RuntimeError):
            validate_external_config({})

    def test_external_services_require_both_credentials(self):
        with self.assertRaisesRegex(RuntimeError, "PEXELS_API_KEY"):
            validate_external_config({
                "ALLOW_EXTERNAL_SERVICES": "true",
                "OPENAI_API_KEY": "test-key",
            })


if __name__ == "__main__":
    unittest.main()
