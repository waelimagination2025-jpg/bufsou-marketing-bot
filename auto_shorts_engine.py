import asyncio
import os

import edge_tts
import requests
from openai import OpenAI


OPENAI_MODEL = "gpt-4o"
PEXELS_VIDEO_SEARCH_URL = "https://api.pexels.com/videos/search"
REQUEST_TIMEOUT_SECONDS = 30


def extract_script_text(response):
    """Return the first assistant message from a Chat Completions response."""
    choices = getattr(response, "choices", None)
    if not choices:
        raise ValueError("OpenAI response contains no choices")

    message = getattr(choices[0], "message", None)
    content = getattr(message, "content", None)
    if not isinstance(content, str) or not content.strip():
        raise ValueError("OpenAI response contains no text content")
    return content.strip()


def extract_pexels_video_url(payload):
    """Select the first usable downloadable video URL from a Pexels search payload."""
    if not isinstance(payload, dict):
        raise ValueError("Pexels response must be a JSON object")

    videos = payload.get("videos")
    if not isinstance(videos, list) or not videos:
        raise ValueError("Pexels response contains no videos")

    for video in videos:
        if not isinstance(video, dict):
            continue
        files = video.get("video_files")
        if not isinstance(files, list):
            continue
        for video_file in files:
            if not isinstance(video_file, dict):
                continue
            link = video_file.get("link")
            if isinstance(link, str) and link.startswith(("https://", "http://")):
                return link

    raise ValueError("Pexels response contains no downloadable video URL")


def search_pexels_video(api_key, query):
    """Search Pexels using its documented video-search API."""
    if not api_key:
        raise RuntimeError("PEXELS_API_KEY is required; no request was sent")

    response = requests.get(
        PEXELS_VIDEO_SEARCH_URL,
        headers={"Authorization": api_key},
        params={"query": query, "per_page": 1},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return extract_pexels_video_url(response.json())


async def run_elite_quad_video_pipeline():
    openai_api_key = os.getenv("OPENAI_API_KEY")
    pexels_api_key = os.getenv("PEXELS_API_KEY")
    if not openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is required; no OpenAI request was sent")
    if not pexels_api_key:
        raise RuntimeError("PEXELS_API_KEY is required; no Pexels request was sent")

    print("[PROCESS] Generating a BUFSOU short-form advertising script.")
    client = OpenAI(api_key=openai_api_key)
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an advertising copywriter. Write a concise "
                    "15-second product video script without generic introductions."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Create a short marketing script for the BUFSOU Atelier Paris "
                    "signature product priced at $54.95."
                ),
            },
        ],
    )
    script_text = extract_script_text(response)

    voice_file = "output_voice.mp3"
    communicate = edge_tts.Communicate(script_text, "en-FR-VivienneNeural")
    await communicate.save(voice_file)

    print("[PROCESS] Searching Pexels for a suitable source video.")
    video_url = search_pexels_video(
        pexels_api_key, "luxury skincare product lifestyle"
    )
    video_response = requests.get(
        video_url, timeout=REQUEST_TIMEOUT_SECONDS, stream=True
    )
    video_response.raise_for_status()
    with open("raw_scene.mp4", "wb") as video_file:
        for chunk in video_response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                video_file.write(chunk)

    print(
        "[PARTIAL] Script, voice-over, and source footage were prepared. "
        "Video rendering/captioning and platform publishing are not implemented; "
        "no post was published."
    )


if __name__ == "__main__":
    asyncio.run(run_elite_quad_video_pipeline())
