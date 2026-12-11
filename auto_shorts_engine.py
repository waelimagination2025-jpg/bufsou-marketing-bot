"""Generate a local video advertisement preview; never publish to social platforms."""
from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
from pathlib import Path

import edge_tts
import requests
from openai import OpenAI

ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = ROOT / "outputs" / "ad-previews"
PEXELS_SEARCH_URL = "https://api.pexels.com/videos/search"


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable is missing: {name}")
    return value


def generate_script(client: OpenAI, product_name: str, product_facts: str) -> str:
    system = (
        "Write a concise, factual 15-second product advertisement voiceover. "
        "Use only the supplied product facts. Do not invent discounts, clinical results, "
        "shipping terms, endorsements, scarcity or guarantees. Return only the voiceover."
    )
    user = f"Product: {product_name}\nVerified facts supplied by owner: {product_facts or 'No additional verified facts supplied.'}"
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        max_tokens=120,
        temperature=0.4,
    )
    try:
        text = response.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as exc:
        raise RuntimeError("AI provider returned an unexpected chat-completion structure") from exc
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("AI provider returned an empty advertisement script")
    return text.strip()


def fetch_video_url(api_key: str, query: str) -> str:
    response = requests.get(
        PEXELS_SEARCH_URL,
        headers={"Authorization": api_key},
        params={"query": query, "per_page": 1, "orientation": "portrait"},
        timeout=(10, 30),
    )
    response.raise_for_status()
    payload = response.json()
    videos = payload.get("videos")
    if not isinstance(videos, list) or not videos:
        raise RuntimeError("Pexels returned no matching videos")
    files = videos[0].get("video_files", [])
    if not isinstance(files, list):
        raise RuntimeError("Pexels video_files field is malformed")
    candidates = [
        item for item in files
        if isinstance(item, dict)
        and isinstance(item.get("link"), str)
        and item.get("file_type") == "video/mp4"
    ]
    if not candidates:
        raise RuntimeError("Pexels result contains no downloadable MP4 video")
    candidates.sort(key=lambda item: (item.get("quality") == "hd", item.get("width", 0)), reverse=True)
    return candidates[0]["link"]


def download_video(url: str, destination: Path) -> None:
    with requests.get(url, stream=True, timeout=(10, 60)) as response:
        response.raise_for_status()
        with destination.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    handle.write(chunk)
    if destination.stat().st_size == 0:
        raise RuntimeError("Downloaded stock video is empty")


async def create_voiceover(script: str, destination: Path) -> None:
    voice = os.getenv("EDGE_TTS_VOICE", "en-US-JennyNeural")
    await edge_tts.Communicate(script, voice).save(str(destination))
    if not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError("Text-to-speech did not produce an audio file")


def render_preview(video_path: Path, audio_path: Path, output_path: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg is not installed or not present on PATH")
    command = [
        ffmpeg, "-y", "-stream_loop", "-1", "-i", str(video_path),
        "-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0",
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30",
        "-t", "15", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
        str(output_path),
    ]
    subprocess.run(command, check=True, timeout=180)


async def run_preview_pipeline() -> Path:
    openai_key = required_env("OPENAI_API_KEY")
    pexels_key = required_env("PEXELS_API_KEY")
    product_name = os.getenv("PRODUCT_NAME", "BUFSOU Atelier collection").strip()
    product_facts = os.getenv("PRODUCT_FACTS", "").strip()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    client = OpenAI(api_key=openai_key)
    script = generate_script(client, product_name, product_facts)
    video_url = fetch_video_url(pexels_key, product_name)

    video_path = OUTPUT_DIR / "source-stock-video.mp4"
    audio_path = OUTPUT_DIR / "voiceover.mp3"
    output_path = OUTPUT_DIR / "campaign-preview.mp4"

    download_video(video_url, video_path)
    await create_voiceover(script, audio_path)
    render_preview(video_path, audio_path, output_path)

    (OUTPUT_DIR / "campaign-preview.txt").write_text(
        "PREVIEW ONLY — NOT PUBLISHED\n\n"
        f"Product: {product_name}\n\nScript:\n{script}\n",
        encoding="utf-8",
    )
    print(f"PREVIEW_READY: {output_path}")
    print("NOT_PUBLISHED: no social-platform publishing API is implemented.")
    return output_path


if __name__ == "__main__":
    asyncio.run(run_preview_pipeline())
