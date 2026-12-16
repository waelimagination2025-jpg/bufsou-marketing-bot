import asyncio
import os
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from auto_shorts_engine import (
    extract_pexels_video_url,
    extract_script_text,
    run_elite_quad_video_pipeline,
    _prepare_output_paths,
)


class ExtractScriptTextTests(unittest.TestCase):
    def test_extracts_first_choice_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Hello world  "))]
        )
        self.assertEqual(extract_script_text(response), "Hello world")

    def test_rejects_missing_choices(self):
        with self.assertRaisesRegex(ValueError, "no choices"):
            extract_script_text(SimpleNamespace(choices=[]))

    def test_rejects_missing_message(self):
        with self.assertRaises(ValueError):
            extract_script_text(SimpleNamespace(choices=[SimpleNamespace(message=None)]))

    def test_rejects_blank_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  "))]
        )
        with self.assertRaisesRegex(ValueError, "no usable"):
            extract_script_text(response)


class OutputPathSafetyTests(unittest.TestCase):
    def test_each_run_gets_a_unique_output_directory(self):
        with TemporaryDirectory() as root:
            first_voice, first_video = _prepare_output_paths(root)
            first_voice.write_text("preserve existing asset", encoding="utf-8")
            second_voice, second_video = _prepare_output_paths(root)

            self.assertNotEqual(first_voice.parent, second_voice.parent)
            self.assertNotEqual(first_video, second_video)
            self.assertEqual(first_voice.read_text(encoding="utf-8"), "preserve existing asset")
            self.assertFalse(second_voice.exists())
            self.assertFalse(second_video.exists())


class ExtractPexelsVideoUrlTests(unittest.TestCase):
    def test_extracts_https_mp4_link(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "file_type": "video/mp4"}
        ]}]}
        self.assertEqual(
            extract_pexels_video_url(payload), "https://cdn.example/video.mp4"
        )

    def test_skips_invalid_entries_and_finds_valid_link(self):
        payload = {"videos": [
            None,
            {"video_files": [{"link": "http://cdn.example/video.mp4"}]},
            {"video_files": [{"link": "https://cdn.example/clip.mp4"}]},
        ]}
        self.assertEqual(
            extract_pexels_video_url(payload), "https://cdn.example/clip.mp4"
        )

    def test_rejects_non_object_payload(self):
        with self.assertRaisesRegex(ValueError, "JSON object"):
            extract_pexels_video_url([])

    def test_rejects_missing_videos(self):
        with self.assertRaisesRegex(ValueError, "videos list"):
            extract_pexels_video_url({})

    def test_rejects_payload_without_valid_video_url(self):
        payload = {"videos": [{"video_files": [{"link": "javascript:alert(1)"}]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            extract_pexels_video_url(payload)

    def test_rejects_video_url_with_embedded_credentials(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://user:pass@cdn.example/video.mp4", "file_type": "video/mp4"}
        ]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            extract_pexels_video_url(payload)

    def test_rejects_non_mp4_media_without_mp4_metadata(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://cdn.example/stream.m3u8"}
        ]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            extract_pexels_video_url(payload)

    def test_rejects_whitespace_padded_video_url(self):
        payload = {"videos": [{"video_files": [
            {"link": " https://cdn.example/video.mp4 "}
        ]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            extract_pexels_video_url(payload)

    def test_pipeline_disables_paid_calls_by_default(self):
        with patch.dict(os.environ, {"ENABLE_PAID_API_CALLS": "false"}):
            with self.assertRaisesRegex(RuntimeError, "External API calls are disabled"):
                asyncio.run(run_elite_quad_video_pipeline())


if __name__ == "__main__":
    unittest.main()
