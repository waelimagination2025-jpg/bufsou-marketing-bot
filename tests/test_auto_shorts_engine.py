import unittest
from types import SimpleNamespace

from auto_shorts_engine import extract_pexels_video_url, extract_script_text


class ExtractScriptTextTests(unittest.TestCase):
    def test_extracts_first_choice_message(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Hello  "))]
        )
        self.assertEqual(extract_script_text(response), "Hello")

    def test_rejects_empty_choices(self):
        with self.assertRaises(ValueError):
            extract_script_text(SimpleNamespace(choices=[]))


class ExtractPexelsVideoUrlTests(unittest.TestCase):
    def test_extracts_download_url(self):
        payload = {
            "videos": [
                {"video_files": [{"link": "https://cdn.example/video.mp4"}]}
            ]
        }
        self.assertEqual(
            extract_pexels_video_url(payload),
            "https://cdn.example/video.mp4",
        )

    def test_rejects_missing_video_results(self):
        with self.assertRaises(ValueError):
            extract_pexels_video_url({"videos": []})

    def test_rejects_missing_download_link(self):
        payload = {"videos": [{"video_files": [{"link": ""}]}]}
        with self.assertRaises(ValueError):
            extract_pexels_video_url(payload)


if __name__ == "__main__":
    unittest.main()
