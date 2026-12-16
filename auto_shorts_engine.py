"""BUFSOU short-video asset preparation.

External paid/API calls are disabled unless ENABLE_PAID_API_CALLS=true is
explicitly set by the operator. This module does not publish to social platforms.
"""
import asyncio
import os
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4


def extract_script_text(response):
    """Extract the first non-empty assistant message from an OpenAI response."""
    choices = getattr(response, "choices", None)
    if not isinstance(choices, (list, tuple)) or not choices:
        raise ValueError("OpenAI response contains no choices")

    message = getattr(choices[0], "message", None)
    content = getattr(message, "content", None)
    if not isinstance(content, str) or not content.strip():
        raise ValueError("OpenAI response contains no usable message content")
    return content.strip()


def extract_pexels_video_url(payload):
    """Return the first valid HTTPS MP4 URL from a Pexels video-search payload."""
    if not isinstance(payload, dict):
        raise ValueError("Pexels response must be a JSON object")

    videos = payload.get("videos")
    if not isinstance(videos, list):
        raise ValueError("Pexels response is missing its videos list")

    for video in videos:
        if not isinstance(video, dict):
            continue
        files = video.get("video_files")
        if not isinstance(files, list):
            continue
        for item in files:
            if not isinstance(item, dict):
                continue
            link = item.get("link")
            parsed = urlparse(link) if isinstance(link, str) and link == link.strip() else None
            if (
                parsed
                and parsed.scheme == "https"
                and parsed.hostname
                and parsed.username is None
                and parsed.password is None
            ):
                file_type = item.get("file_type")
                is_mp4 = file_type == "video/mp4" or (
                    file_type is None and parsed.path.lower().endswith(".mp4")
                )
                if is_mp4:
                    return link
    raise ValueError("Pexels response contains no valid HTTPS video file")


def _prepare_output_paths(output_root="outputs/bufsou-video-prep"):
    """Create a unique run directory so preparation never overwrites prior assets."""
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)
    run_dir = root / uuid4().hex
    run_dir.mkdir(exist_ok=False)
    return run_dir / "output_voice.mp3", run_dir / "raw_scene.mp4"


def _required_env(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable is missing: {name}")
    return value


async def run_elite_quad_video_pipeline():
    if os.getenv("ENABLE_PAID_API_CALLS", "").lower() != "true":
        raise RuntimeError(
            "External API calls are disabled. Set ENABLE_PAID_API_CALLS=true "
            "only after explicit owner authorization and budget approval."
        )

    openai_api_key = _required_env("OPENAI_API_KEY")
    pexels_api_key = _required_env("PEXELS_API_KEY")
    voice_path, video_path = _prepare_output_paths()

    # Imports are delayed so the validation helpers and unit tests need no
    # third-party packages and cannot accidentally initialize network clients.
    import requests
    import edge_tts
    from openai import OpenAI

    client = OpenAI(api_key=openai_api_key)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {
                "role": "system",
                "content": (
                    "Write a concise 15-second luxury skincare video script. "
                    "Avoid unsupported clinical, efficacy, discount, or shipping claims."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Create a short promotional script for BUFSOU Atelier Paris. "
                    "Do not invent product benefits, discounts, or delivery promises."
                ),
            },
        ],
    )
    script_text = extract_script_text(response)

    await edge_tts.Communicate(script_text, "en-FR-VivienneNeural").save(str(voice_path))

    search_response = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": pexels_api_key},
        params={"query": "luxury skincare product", "per_page": 1},
        timeout=20,
    )
    search_response.raise_for_status()
    video_url = extract_pexels_video_url(search_response.json())

    video_response = requests.get(video_url, timeout=30)
    video_response.raise_for_status()
    if not video_response.content:
        raise RuntimeError("Pexels returned an empty video asset")

    with open(video_path, "xb") as video_file:
        video_file.write(video_response.content)

    print(f"[PREPARED] Script voice and source video saved: {voice_path}, {video_path}")
    print("[NOT PUBLISHED] Rendering, captioning, and platform uploads are not implemented.")


if __name__ == "__main__":
    asyncio.run(run_elite_quad_video_pipeline())
