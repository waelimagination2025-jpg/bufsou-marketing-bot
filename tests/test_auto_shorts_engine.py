import asyncio
import os
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import Mock, patch

import auto_shorts_engine as engine


class ExtractScriptTextTests(unittest.TestCase):
    def test_extracts_first_choice_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Hello world  "))]
        )
        self.assertEqual(engine.extract_script_text(response), "Hello world")

    def test_rejects_missing_choices(self):
        with self.assertRaisesRegex(ValueError, "no choices"):
            engine.extract_script_text(SimpleNamespace(choices=[]))

    def test_rejects_missing_message(self):
        with self.assertRaises(ValueError):
            engine.extract_script_text(SimpleNamespace(choices=[SimpleNamespace(message=None)]))

    def test_rejects_blank_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  "))]
        )
        with self.assertRaisesRegex(ValueError, "no usable"):
            engine.extract_script_text(response)


class OutputPathSafetyTests(unittest.TestCase):
    def test_each_run_gets_a_unique_output_directory(self):
        with TemporaryDirectory() as root:
            first_voice, first_video = engine.prepare_output_paths(root)
            first_voice.write_text("preserve existing asset", encoding="utf-8")
            second_voice, second_video = engine.prepare_output_paths(root)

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
            engine.extract_pexels_video_url(payload), "https://cdn.example/video.mp4"
        )

    def test_skips_invalid_entries_and_finds_valid_link(self):
        payload = {"videos": [
            None,
            {"video_files": [{"link": "http://cdn.example/video.mp4"}]},
            {"video_files": [{"link": "https://cdn.example/clip.mp4"}]},
        ]}
        self.assertEqual(
            engine.extract_pexels_video_url(payload), "https://cdn.example/clip.mp4"
        )

    def test_rejects_non_object_payload(self):
        with self.assertRaisesRegex(ValueError, "JSON object"):
            engine.extract_pexels_video_url([])

    def test_rejects_missing_videos(self):
        with self.assertRaisesRegex(ValueError, "videos list"):
            engine.extract_pexels_video_url({})

    def test_rejects_payload_without_valid_video_url(self):
        payload = {"videos": [{"video_files": [{"link": "javascript:alert(1)"}]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            engine.extract_pexels_video_url(payload)

    def test_rejects_video_url_with_embedded_credentials(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://user:pass@cdn.example/video.mp4", "file_type": "video/mp4"}
        ]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            engine.extract_pexels_video_url(payload)

    def test_rejects_non_mp4_media_without_mp4_metadata(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://cdn.example/stream.m3u8"}
        ]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            engine.extract_pexels_video_url(payload)

    def test_rejects_whitespace_padded_video_url(self):
        payload = {"videos": [{"video_files": [
            {"link": " https://cdn.example/video.mp4 "}
        ]}]}
        with self.assertRaisesRegex(ValueError, "no valid HTTPS"):
            engine.extract_pexels_video_url(payload)


class BoundedDownloadTests(unittest.TestCase):
    def response(self, chunks, headers=None):
        result = Mock()
        result.iter_content.return_value = iter(chunks)
        result.headers = headers or {}
        return result

    def test_streams_valid_bytes_to_new_file(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"abc", b"", b"def"], {"Content-Length": "6"})
            result = engine.save_video_response(response, target, max_bytes=6, chunk_size=3)
            self.assertEqual(result, target)
            self.assertEqual(target.read_bytes(), b"abcdef")
            response.close.assert_called_once()

    def test_rejects_oversized_declared_length_before_creating_file(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"abc"], {"Content-Length": "7"})
            with self.assertRaisesRegex(RuntimeError, "size limit"):
                engine.save_video_response(response, target, max_bytes=6)
            self.assertFalse(target.exists())

    def test_rejects_stream_that_exceeds_limit_and_removes_partial_file(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"abc", b"defg"])
            with self.assertRaisesRegex(RuntimeError, "size limit"):
                engine.save_video_response(response, target, max_bytes=6, chunk_size=3)
            self.assertFalse(target.exists())

    def test_rejects_empty_download(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"", b""])
            with self.assertRaisesRegex(RuntimeError, "no content"):
                engine.save_video_response(response, target, max_bytes=6)
            self.assertFalse(target.exists())

    def test_never_overwrites_existing_destination(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            target.write_bytes(b"original")
            response = self.response([b"replacement"])
            with self.assertRaises(FileExistsError):
                engine.save_video_response(response, target, max_bytes=100)
            self.assertEqual(target.read_bytes(), b"original")

    def test_rejects_invalid_content_length(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"abc"], {"Content-Length": "not-a-number"})
            with self.assertRaisesRegex(RuntimeError, "invalid Content-Length"):
                engine.save_video_response(response, target, max_bytes=100)
            self.assertFalse(target.exists())

    def test_rejects_non_byte_chunks_and_removes_partial_output(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"abc", "not-bytes"])
            with self.assertRaisesRegex(RuntimeError, "non-byte"):
                engine.save_video_response(response, target, max_bytes=100)
            self.assertFalse(target.exists())


class ExternalExecutionGateTests(unittest.TestCase):
    def test_pipeline_fails_closed_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "External API calls are disabled"):
                asyncio.run(engine.run_elite_quad_video_pipeline())

    def test_pipeline_remains_disabled_when_explicitly_false(self):
        with patch.dict(os.environ, {"ENABLE_PAID_API_CALLS": "false"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "External API calls are disabled"):
                asyncio.run(engine.run_elite_quad_video_pipeline())


if __name__ == "__main__":
    unittest.main()
