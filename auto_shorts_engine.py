"""BUFSOU short-video asset preparation.

This module prepares a script, voice track, and stock-video source.
Social-platform publishing is intentionally not implemented: no success is
reported unless a real, separately configured platform adapter confirms it.
"""
import asyncio
import os
import tempfile
from pathlib import Path

import requests
from openai import OpenAI
import edge_tts

MAX_VIDEO_BYTES = 100 * 1024 * 1024


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable {name} is not configured")
    return value


def generate_script() -> str:
    client = OpenAI(api_key=_required_env("OPENAI_API_KEY"))
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o"),
        messages=[
            {
                "role": "system",
                "content": (
                    "Write a concise 15-second product marketing video script. "
                    "Avoid unsupported medical, clinical, efficacy, discount, or shipping claims."
                ),
            },
            {
                "role": "user",
                "content": os.getenv(
                    "VIDEO_BRIEF",
                    "Create a short promotional script for BUFSOU Atelier Paris skincare.",
                ),
            },
        ],
        timeout=30.0,
    )
    choices = getattr(response, "choices", None) or []
    if not choices:
        raise RuntimeError("OpenAI returned no completion choices")
    message = getattr(choices[0], "message", None)
    content = getattr(message, "content", None)
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("OpenAI returned empty or non-text script content")
    return content.strip()


def _add_cleanup_note(primary_error, action: str, cleanup_error: Exception) -> None:
    add_note = getattr(primary_error, "add_note", None)
    if callable(add_note):
        add_note(f"{action} also failed: {type(cleanup_error).__name__}: {cleanup_error}")


def _close_response(response, primary_error=None) -> None:
    try:
        response.close()
    except Exception as close_error:
        if primary_error is None:
            raise
        _add_cleanup_note(primary_error, "HTTP response close", close_error)


def download_pexels_video(query: str, destination: str = "raw_scene.mp4") -> Path:
    if not isinstance(query, str) or not query.strip():
        raise ValueError("A non-empty video search query is required")
    api_key = _required_env("PEXELS_API_KEY")
    response = requests.get(
        "https://api.pexels.com/videos/search",
        headers={"Authorization": api_key},
        params={"query": query.strip(), "per_page": 1},
        timeout=(10, 30),
    )
    try:
        response.raise_for_status()
        payload = response.json()
    except BaseException as primary_error:
        _close_response(response, primary_error)
        raise
    else:
        _close_response(response)
    videos = payload.get("videos") if isinstance(payload, dict) else None
    if not isinstance(videos, list) or not videos or not isinstance(videos[0], dict):
        raise RuntimeError("Pexels returned no matching videos")
    files = videos[0].get("video_files")
    if not isinstance(files, list):
        raise RuntimeError("Pexels response contained an invalid video file list")
    candidates = [
        item for item in files
        if isinstance(item, dict)
        and isinstance(item.get("link"), str)
        and item["link"].startswith("https://")
    ]
    if not candidates:
        raise RuntimeError("Pexels response contained no usable HTTPS video file")
    selected = sorted(
        candidates,
        key=lambda item: (item.get("width") or 0, item.get("height") or 0),
        reverse=True,
    )[0]
    video_response = requests.get(selected["link"], timeout=(10, 60), stream=True)
    temporary_path = None
    bytes_written = 0
    response_close_attempted = False
    try:
        video_response.raise_for_status()
        target = Path(destination)
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=f".{target.name}.", suffix=".part",
            dir=str(target.parent), delete=False,
        ) as output:
            temporary_path = Path(output.name)
            for chunk in video_response.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                bytes_written += len(chunk)
                if bytes_written > MAX_VIDEO_BYTES:
                    raise RuntimeError("Pexels video exceeds the 100 MiB download limit")
                output.write(chunk)
            output.flush()
            os.fsync(output.fileno())
        if bytes_written == 0:
            raise RuntimeError("Pexels returned an empty video file")

        # Close successfully before replacing an existing destination.
        response_close_attempted = True
        video_response.close()
        os.replace(temporary_path, target)
        temporary_path = None
        return target
    except BaseException as primary_error:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except Exception as cleanup_error:
                _add_cleanup_note(primary_error, "temporary-file cleanup", cleanup_error)
        if not response_close_attempted:
            _close_response(video_response, primary_error)
        raise


async def run_elite_quad_video_pipeline() -> None:
    print("[PROCESS] Preparing BUFSOU short-video assets")
    script_text = generate_script()
    voice_file = "output_voice.mp3"
    communicate = edge_tts.Communicate(script_text, "en-FR-VivienneNeural")
    await communicate.save(voice_file)
    video_path = download_pexels_video(
        os.getenv("PEXELS_VIDEO_QUERY", "luxury skincare product")
    )
    print(f"[ASSET READY] Script and voice track prepared; video saved to {video_path}")
    print(
        "[PUBLISHING NOT CONFIGURED] No social platform upload was attempted. "
        "Configure and verify an approved platform adapter before claiming publication."
    )


if __name__ == "__main__":
    asyncio.run(run_elite_quad_video_pipeline())
