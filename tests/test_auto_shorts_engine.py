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
            self.assertEqual(Path(target).read_bytes(), b"video-bytes")
        search.close.assert_called_once()
        download.close.assert_called_once()
        self.assertEqual(get.call_args_list[0].args[0], "https://api.pexels.com/videos/search")
        self.assertEqual(get.call_args_list[1].args[0], "https://cdn.example/video.mp4")

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_rejects_empty_search_results(self, get):
        response = Mock()
        response.json.return_value = {"videos": []}
        get.return_value = response
        with self.assertRaisesRegex(RuntimeError, "no matching videos"):
            engine.download_pexels_video("missing")

    def test_pexels_rejects_empty_query_before_network(self):
        with patch.object(engine.requests, "get") as get:
            with self.assertRaisesRegex(ValueError, "non-empty"):
                engine.download_pexels_video(" ")
        get.assert_not_called()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_preserves_existing_target_when_download_fails(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()
        download.iter_content.return_value = [b"partial"]
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-good-file")
            with patch.object(engine, "MAX_VIDEO_BYTES", 3):
                with self.assertRaisesRegex(RuntimeError, "100 MiB"):
                    engine.download_pexels_video("skincare", str(target))
            self.assertEqual(target.read_bytes(), b"previous-good-file")
            self.assertEqual(list(Path(tmp).glob("*.part")), [])

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_rejects_empty_download_without_replacing_target(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()
        download.iter_content.return_value = []
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-good-file")
            with self.assertRaisesRegex(RuntimeError, "empty video"):
                engine.download_pexels_video("skincare", str(target))
            self.assertEqual(target.read_bytes(), b"previous-good-file")
            self.assertEqual(list(Path(tmp).glob("*.part")), [])

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_rejects_malformed_video_file_list(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": "not-a-list"}]}
        get.return_value = search
        with self.assertRaisesRegex(RuntimeError, "invalid video file list"):
            engine.download_pexels_video("skincare")


    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_http_error_stops_before_video_download(self, get):
        search = Mock()
        search.raise_for_status.side_effect = engine.requests.HTTPError("429 rate limited")
        get.return_value = search
        with self.assertRaisesRegex(engine.requests.HTTPError, "429"):
            engine.download_pexels_video("skincare")
        get.assert_called_once()
        search.close.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_interrupted_stream_preserves_target_and_cleans_temp(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()

        def interrupted_chunks():
            yield b"partial"
            raise engine.requests.ConnectionError("connection interrupted")

        download.iter_content.return_value = interrupted_chunks()
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-good-file")
            with self.assertRaisesRegex(engine.requests.ConnectionError, "interrupted"):
                engine.download_pexels_video("skincare", str(target))
            self.assertEqual(target.read_bytes(), b"previous-good-file")
            self.assertEqual(list(Path(tmp).glob(".*.part")), [])
        download.close.assert_called_once()


    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=True)
    @patch.object(engine, "OpenAI")
    def test_generate_script_rejects_empty_or_non_text_content(self, openai_cls):
        client = openai_cls.return_value
        for content in ("   ", None, 42):
            with self.subTest(content=content):
                client.chat.completions.create.return_value.choices = [
                    Mock(message=Mock(content=content))
                ]
                with self.assertRaisesRegex(RuntimeError, "empty or non-text"):
                    engine.generate_script()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_rejects_http_video_link(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "http://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        get.return_value = search
        with self.assertRaisesRegex(RuntimeError, "no usable HTTPS"):
            engine.download_pexels_video("skincare")
        get.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_video_download_http_error_preserves_target(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()
        download.raise_for_status.side_effect = engine.requests.HTTPError("503 unavailable")
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-good-file")
            with self.assertRaisesRegex(engine.requests.HTTPError, "503"):
                engine.download_pexels_video("skincare", str(target))
            self.assertEqual(target.read_bytes(), b"previous-good-file")
            self.assertEqual(list(Path(tmp).glob(".*.part")), [])
        self.assertEqual(get.call_count, 2)
        search.close.assert_called_once()
        download.close.assert_called_once()


    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_invalid_json_closes_search_response(self, get):
        search = Mock()
        search.json.side_effect = ValueError("invalid JSON payload")
        get.return_value = search
        with self.assertRaisesRegex(ValueError, "invalid JSON"):
            engine.download_pexels_video("skincare")
        search.close.assert_called_once()
        get.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_invalid_destination_closes_video_response(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "not-a-directory"
            blocker.write_bytes(b"file blocks directory")
            target = blocker / "scene.mp4"
            with self.assertRaises(OSError):
                engine.download_pexels_video("skincare", str(target))
        search.close.assert_called_once()
        download.close.assert_called_once()
        download.iter_content.assert_not_called()


    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_search_close_error_is_not_ignored(self, get):
        search = Mock()
        search.json.return_value = {"videos": []}
        search.close.side_effect = RuntimeError("search close failure")
        get.return_value = search
        with self.assertRaisesRegex(RuntimeError, "search close failure"):
            engine.download_pexels_video("skincare")
        search.close.assert_called_once()
        get.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_json_error_is_not_masked_by_search_close_error(self, get):
        search = Mock()
        search.json.side_effect = ValueError("original JSON failure")
        search.close.side_effect = RuntimeError("secondary close failure")
        get.return_value = search
        with self.assertRaisesRegex(ValueError, "original JSON failure") as raised:
            engine.download_pexels_video("skincare")
        self.assertTrue(any("secondary close failure" in note for note in getattr(raised.exception, "__notes__", [])))
        search.close.assert_called_once()
        get.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_stream_error_is_not_masked_by_video_close_error(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()

        def interrupted_chunks():
            yield b"partial"
            raise engine.requests.ConnectionError("original stream failure")

        download.iter_content.return_value = interrupted_chunks()
        download.close.side_effect = RuntimeError("secondary video close failure")
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-good-file")
            with self.assertRaisesRegex(engine.requests.ConnectionError, "original stream failure") as raised:
                engine.download_pexels_video("skincare", str(target))
            self.assertEqual(target.read_bytes(), b"previous-good-file")
            self.assertEqual(list(Path(tmp).glob(".*.part")), [])
            self.assertTrue(any("secondary video close failure" in note for note in getattr(raised.exception, "__notes__", [])))
        search.close.assert_called_once()
        download.close.assert_called_once()

    @patch.dict(os.environ, {"PEXELS_API_KEY": "test-key"}, clear=True)
    @patch.object(engine.requests, "get")
    def test_pexels_video_close_failure_preserves_target_before_replace(self, get):
        search = Mock()
        search.json.return_value = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "width": 640, "height": 360}
        ]}]}
        download = Mock()
        download.iter_content.return_value = [b"new-video"]
        download.close.side_effect = RuntimeError("video close failure")
        get.side_effect = [search, download]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "scene.mp4"
            target.write_bytes(b"previous-good-file")
            with self.assertRaisesRegex(RuntimeError, "video close failure"):
                engine.download_pexels_video("skincare", str(target))
            self.assertEqual(target.read_bytes(), b"previous-good-file")
            self.assertEqual(list(Path(tmp).glob(".*.part")), [])
        search.close.assert_called_once()
        download.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
