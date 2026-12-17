import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import auto_shorts_engine as engine


class AutoShortsEngineTests(unittest.TestCase):
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch.object(engine, "OpenAI")
    def test_generate_script_reads_first_choice_content(self, openai_cls):
        client = openai_cls.return_value
        client.chat.completions.create.return_value.choices = [
            Mock(message=Mock(content="A concise product script"))
        ]
        self.assertEqual(engine.generate_script(), "A concise product script")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch.object(engine, "OpenAI")
    def test_generate_script_rejects_empty_choices(self, openai_cls):
        openai_cls.return_value.chat.completions.create.return_value.choices = []
        with self.assertRaisesRegex(RuntimeError, "no completion choices"):
            engine.generate_script()

    @patch.dict(os.environ, {}, clear=True)
    def test_generate_script_requires_api_key(self):
        with self.assertRaisesRegex(RuntimeError, "OPENAI_API_KEY"):
            engine.generate_script()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_search_downloads_selected_https_file(self, get):
        search = Mock()
        search.json.return_value = {
            "videos": [{
                "video_files": [
                    {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
                ]
            }]
        }
        download = Mock()
        download.iter_content.return_value = [b"video-bytes"]
        get.side_effect = [search, download]

        with tempfile.TemporaryDirectory() as tmp:
            target = os.path.join(tmp, "scene.mp4")
            result = engine.download_pexels_video("skincare", target)
            self.assertEqual(str(result), target)
            with open(target, "rb") as video:
                self.assertEqual(video.read(), b"video-bytes")

        self.assertEqual(get.call_args_list[0].args[0], "https://api.pexels.com/videos/search")
        self.assertEqual(get.call_args_list[1].args[0], "https://cdn.example/video.mp4")
        search.close.assert_called_once()
        download.close.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_rejects_empty_search_results(self, get):
        response = Mock()
        response.json.return_value = {"videos": []}
        get.return_value = response
        with self.assertRaisesRegex(RuntimeError, "no matching videos"):
            engine.download_pexels_video("missing")
        response.close.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_interrupted_download_preserves_previous_file_and_cleans_temp_file(self, get):
        search = Mock()
        search.json.return_value = {
            "videos": [{
                "video_files": [
                    {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
                ]
            }]
        }
        download = Mock()

        def interrupted_stream(chunk_size):
            yield b"partial-video"
            raise engine.requests.ConnectionError("simulated network interruption")

        download.iter_content.side_effect = interrupted_stream
        get.side_effect = [search, download]

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-valid-video")

            with self.assertRaisesRegex(engine.requests.ConnectionError, "interruption"):
                engine.download_pexels_video("skincare", str(target))

            self.assertEqual(target.read_bytes(), b"previous-valid-video")
            self.assertEqual(sorted(path.name for path in Path(tmp).iterdir()), ["scene.mp4"])

        search.close.assert_called_once()
        download.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
