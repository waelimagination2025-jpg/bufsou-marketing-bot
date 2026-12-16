"""BUFSOU short-video asset generator.

Safe by default: this script performs no network requests unless
ALLOW_EXTERNAL_SERVICES=true is explicitly set. It never publishes content.
"""
from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path
from typing import Mapping, Any

import requests


PEXELS_SEARCH_URL = "https://api.pexels.com/videos/search"
REQUEST_TIMEOUT_SECONDS = 30
DOWNLOAD_TIMEOUT_SECONDS = 60


def extract_openai_text(response: Any) -> str:
    """Extract assistant text from the OpenAI Chat Completions response shape."""
    choices = getattr(response, "choices", None)
    if not choices:
        raise ValueError("OpenAI returned no completion choices.")
    message = getattr(choices[0], "message", None)
    content = getattr(message, "content", None)
    if not isinstance(content, str) or not content.strip():
        raise ValueError("OpenAI returned an empty or non-text message.")
    return content.strip()


def select_pexels_video_url(payload: Mapping[str, Any]) -> str:
    """Select the first usable MP4 URL from a Pexels video-search response."""
    videos = payload.get("videos")
    if not isinstance(videos, list) or not videos:
        raise ValueError("Pexels returned no matching videos.")
    for video in videos:
        files = video.get("video_files", []) if isinstance(video, dict) else []
        for item in files:
            if not isinstance(item, dict):
                continue
            link = item.get("link")
            file_type = item.get("file_type", "video/mp4")
            if isinstance(link, str) and link.startswith("https://") and file_type == "video/mp4":
                return link
    raise ValueError("Pexels response contains no usable HTTPS MP4 file.")


def validate_external_config(env: Mapping[str, str]) -> tuple[str, str]:
    if env.get("ALLOW_EXTERNAL_SERVICES", "").strip().lower() != "true":
        raise RuntimeError(
            "External services are disabled. Set ALLOW_EXTERNAL_SERVICES=true "
            "only after reviewing possible API charges and service terms."
        )
    openai_key = env.get("OPENAI_API_KEY", "").strip()
    pexels_key = env.get("PEXELS_API_KEY", "").strip()
    missing = [
        name for name, value in (
            ("OPENAI_API_KEY", openai_key),
            ("PEXELS_API_KEY", pexels_key),
        ) if not value
    ]
    if missing:
        raise RuntimeError("Missing required environment variables: " + ", ".join(missing))
    return openai_key, pexels_key


async def run_pipeline(
    *,
    allow_external: bool = False,
    env: Mapping[str, str] | None = None,
    output_dir: str | Path = "output",
) -> dict[str, str]:
    """Generate local media assets only; no platform publishing is implemented."""
    settings = os.environ if env is None else env
    if not allow_external:
        print("[SAFE MODE] External services are disabled; no API calls or downloads performed.")
        print("[SAFE MODE] No video generation, upload, advertising or publishing performed.")
        return {"status": "dry_run"}

    openai_key, pexels_key = validate_external_config(settings)

    # Imports and client creation are deliberately delayed until external execution is enabled.
    from openai import OpenAI
    import edge_tts

    client = OpenAI(api_key=openai_key, timeout=REQUEST_TIMEOUT_SECONDS, max_retries=0)
    completion = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": (
                    "Write a concise 15-second marketing video script. "
                    "Do not invent product features, discounts, shipping terms, "
                    "certifications, customer results, or claims not supplied."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Create a draft script for the BUFSOU Atelier Paris signature product. "
                    "Use only verified product details supplied by the operator."
                ),
            },
        ],
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    script_text = extract_openai_text(completion)

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    voice_path = destination / "output_voice.mp3"
    video_path = destination / "raw_scene.mp4"

    speech = edge_tts.Communicate(script_text, "en-US-AriaNeural")
    await speech.save(str(voice_path))

    response = requests.get(
        PEXELS_SEARCH_URL,
        headers={"Authorization": pexels_key},
        params={"query": "luxury skincare product", "per_page": 1},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    video_url = select_pexels_video_url(response.json())

    download = requests.get(video_url, timeout=DOWNLOAD_TIMEOUT_SECONDS, stream=True)
    download.raise_for_status()
    with video_path.open("wb") as output:
        for chunk in download.iter_content(chunk_size=1024 * 1024):
            if chunk:
                output.write(chunk)

    print("[ASSETS READY] Local draft assets created; review rights and content before use.")
    print("[NO PUBLISH] No social platform upload, ad placement or customer contact occurred.")
    return {
        "status": "assets_created",
        "script": script_text,
        "voice_path": str(voice_path),
        "video_path": str(video_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Create BUFSOU short-video draft assets.")
    parser.add_argument(
        "--execute",
        action="store_true",
        help="Enable external services. Review possible charges and set credentials first.",
    )
    parser.add_argument("--output-dir", default="output")
    args = parser.parse_args()
    result = asyncio.run(
        run_pipeline(allow_external=args.execute, output_dir=args.output_dir)
    )
    print(f"[RESULT] {result['status']}")


if __name__ == "__main__":
    main()
