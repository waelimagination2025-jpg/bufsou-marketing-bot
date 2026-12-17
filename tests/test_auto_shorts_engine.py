import asyncio
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import auto_shorts_engine as engine


class ExtractScriptTextTests(unittest.TestCase):
    def test_extracts_first_choice_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Hello world  "))]
        )
        self.assertEqual(engine.extract_script_text(response), "Hello world")

    def test_rejects_empty_choices(self):
        with self.assertRaisesRegex(ValueError, "no choices"):
            engine.extract_script_text(SimpleNamespace(choices=[]))

    def test_rejects_blank_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  "))]
        )
        with self.assertRaisesRegex(ValueError, "no usable"):
            engine.extract_script_text(response)


class PexelsUrlTests(unittest.TestCase):
    def test_accepts_https_mp4(self):
        payload = {"videos": [{"video_files": [
            {"link": "https://cdn.example/video.mp4", "file_type": "video/mp4"}
        ]}]}
        self.assertEqual(
            engine.extract_pexels_video_url(payload),
            "https://cdn.example/video.mp4",
        )

    def test_rejects_non_https_and_embedded_credentials(self):
        for link in (
            "http://cdn.example/video.mp4",
            "https://user:pass@cdn.example/video.mp4",
            " javascript:alert(1)",
        ):
            with self.subTest(link=link):
                payload = {"videos": [{"video_files": [{"link": link}]}]}
                with self.assertRaises(ValueError):
                    engine.extract_pexels_video_url(payload)

    def test_rejects_missing_or_malformed_video_list(self):
        for payload in ({}, {"videos": "not-a-list"}, {"videos": [{"video_files": "bad"}]}):
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    engine.extract_pexels_video_url(payload)


class OutputPathTests(unittest.TestCase):
    def test_each_run_uses_a_unique_directory(self):
        with TemporaryDirectory() as root:
            first_voice, first_video = engine.prepare_output_paths(root)
            first_voice.write_bytes(b"keep")
            second_voice, second_video = engine.prepare_output_paths(root)
            self.assertNotEqual(first_voice.parent, second_voice.parent)
            self.assertEqual(first_voice.read_bytes(), b"keep")
            self.assertFalse(second_voice.exists())
            self.assertFalse(second_video.exists())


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
            result = engine.save_video_response(
                response, target, max_bytes=6, chunk_size=3
            )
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
                engine.save_video_response(
                    response, target, max_bytes=6, chunk_size=3
                )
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

    def test_rejects_invalid_content_length_and_cleans_partial_output(self):
        with TemporaryDirectory() as root:
            target = Path(root) / "video.mp4"
            response = self.response([b"abc"], {"Content-Length": "not-a-number"})
            with self.assertRaisesRegex(RuntimeError, "invalid Content-Length"):
                engine.save_video_response(response, target, max_bytes=100)
            self.assertFalse(target.exists())


class ExternalExecutionGateTests(unittest.TestCase):
    def test_pipeline_fails_closed_by_default_without_importing_clients(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "External API calls are disabled"):
                asyncio.run(engine.run_elite_quad_video_pipeline())


if __name__ == "__main__":
    unittest.main()
