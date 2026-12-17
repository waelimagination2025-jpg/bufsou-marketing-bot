import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import requests

import auto_shorts_engine
from auto_shorts_engine import (
    extract_pexels_video_url,
    extract_script_text,
    search_pexels_video,
)


class ExtractScriptTextTests(unittest.TestCase):
    def test_extracts_first_choice_message(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  Hello  "))]
        )
        self.assertEqual(extract_script_text(response), "Hello")

    def test_rejects_empty_choices(self):
        with self.assertRaises(ValueError):
            extract_script_text(SimpleNamespace(choices=[]))

    def test_rejects_missing_message_content(self):
        response = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=None))]
        )
        with self.assertRaises(ValueError):
            extract_script_text(response)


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


class SearchPexelsVideoTests(unittest.TestCase):
    def test_missing_api_key_fails_before_network(self):
        with patch.object(auto_shorts_engine.requests, "get") as get:
            with self.assertRaises(RuntimeError):
                search_pexels_video("", "test query")
            get.assert_not_called()

    def test_uses_expected_endpoint_and_request_contract(self):
        response = Mock()
        response.json.return_value = {
            "videos": [
                {"video_files": [{"link": "https://cdn.example/result.mp4"}]}
            ]
        }
        with patch.object(auto_shorts_engine.requests, "get", return_value=response) as get:
            result = search_pexels_video("test-key", "luxury product")

        self.assertEqual(result, "https://cdn.example/result.mp4")
        get.assert_called_once_with(
            auto_shorts_engine.PEXELS_VIDEO_SEARCH_URL,
            headers={"Authorization": "test-key"},
            params={"query": "luxury product", "per_page": 1},
            timeout=auto_shorts_engine.REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status.assert_called_once()

    def test_http_failure_is_propagated(self):
        response = Mock()
        response.raise_for_status.side_effect = requests.HTTPError("503 Service Unavailable")
        with patch.object(auto_shorts_engine.requests, "get", return_value=response):
            with self.assertRaises(requests.HTTPError):
                search_pexels_video("test-key", "luxury product")


if __name__ == "__main__":
    unittest.main()
