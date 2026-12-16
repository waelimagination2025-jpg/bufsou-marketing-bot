import unittest
from types import SimpleNamespace

from auto_shorts_engine import extract_pexels_video_url, extract_script_text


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


if __name__ == "__main__":
    unittest.main()
