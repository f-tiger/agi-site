import json
import os
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("GOOGLE_API_KEY", None)

import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
HISTORY_PATH = BASE_DIR / "published_history.json"
BASE_URL = "https://getecoback.com"
PRIORITY_URL = "https://getecoback.com/guide/waesche-trocknen-wohnung.html"
PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "bpj-website-510603").strip() or "bpj-website-510603"

HTTP_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}

TEXT_MODELS = [
    ("global", "gemini-3.5-flash-lite"),
    ("global", "gemini-3.5-flash"),
    ("global", "gemini-2.5-flash-lite"),
    ("us-central1", "gemini-2.5-flash-lite"),
]

VIDEO_MODELS = [
    ("us-central1", "veo-3.1-fast-generate-001"),
    ("global", "veo-3.1-fast-generate-001"),
    ("us-central1", "veo-3.1-generate-001"),
    ("global", "veo-3.1-generate-001"),
    ("us-central1", "veo-3.0-fast-generate-001"),
]


def send_telegram(message: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram credentials not configured; skipping notification.")
        return
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": message, "disable_web_page_preview": False},
            timeout=20,
        )
        resp.raise_for_status()
        print("Telegram notification sent.")
    except Exception as exc:
        print(f"Telegram notification failed (non-fatal): {exc}")


def load_history() -> list:
    if not HISTORY_PATH.exists():
        return []
    try:
        data = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_history(history: list) -> None:
    HISTORY_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def discover_guide_urls() -> list[str]:
    urls = []
    try:
        resp = requests.get(f"{BASE_URL}/sitemap.xml", headers=HTTP_HEADERS, timeout=20)
        if resp.ok:
            root = ET.fromstring(resp.text)
            for elem in root.iter():
                if elem.tag.endswith("loc") and elem.text:
                    loc = elem.text.strip()
                    if "/guide/" in loc and loc.endswith(".html"):
                        urls.append(loc)
    except Exception as exc:
        print(f"Sitemap fetch warning: {exc}")

    if not urls:
        try:
            resp = requests.get(BASE_URL, headers=HTTP_HEADERS, timeout=20)
            if resp.ok:
                soup = BeautifulSoup(resp.text, "html.parser")
                for a in soup.find_all("a", href=True):
                    href = a["href"].strip()
                    if "/guide/" in href and href.endswith(".html"):
                        full = href if href.startswith("http") else f"{BASE_URL}/{href.lstrip('/')}"
                        if full not in urls:
                            urls.append(full)
        except Exception as exc:
            print(f"Homepage crawl warning: {exc}")

    if not urls:
        for html_file in sorted(REPO_ROOT.rglob("guide/*.html")):
            rel = html_file.relative_to(REPO_ROOT).as_posix()
            idx = rel.find("guide/")
            if idx != -1:
                urls.append(f"{BASE_URL}/{rel[idx:]}")

    if PRIORITY_URL not in urls:
        urls.insert(0, PRIORITY_URL)
    return list(dict.fromkeys(urls))


def pick_target_url(history: list) -> str:
    published_urls = {
        item.get("guide_url") or item.get("url")
        for item in history
        if isinstance(item, dict)
    }
    candidates = discover_guide_urls()
    if PRIORITY_URL not in published_urls:
        return PRIORITY_URL
    for url in candidates:
        if url not in published_urls:
            return url
    return PRIORITY_URL


def _parse_html_summary(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else "EcoBack Spartipp"
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))
    return title, text[:3500]


def fetch_page_summary(url: str) -> tuple[str, str]:
    try:
        resp = requests.get(url, headers=HTTP_HEADERS, timeout=25)
        resp.raise_for_status()
        return _parse_html_summary(resp.text)
    except Exception as exc:
        print(f"HTTP fetch failed for {url} ({exc}); trying local repository fallback...")
        path_part = urlparse(url).path.lstrip("/")
        local_candidates = [REPO_ROOT / path_part]
        filename = Path(path_part).name
        if filename:
            local_candidates.extend(REPO_ROOT.rglob(filename))
        for candidate in local_candidates:
            if candidate.is_file():
                print(f"Loaded local HTML fallback: {candidate}")
                return _parse_html_summary(candidate.read_text(encoding="utf-8", errors="ignore"))

        slug_topic = Path(path_part).stem.replace("-", " ").strip() or "Energie sparen im Haushalt"
        print(f"Using URL topic fallback: {slug_topic}")
        return (
            f"EcoBack Ratgeber: {slug_topic}",
            f"Praktischer deutscher Spartipp zum Thema '{slug_topic}' auf getecoback.com ({url}). "
            f"Zeigt konkrete Maßnahmen, um in einer deutschen Wohnung Strom, Heizkosten und Geld zu sparen.",
        )


def generate_script_and_metadata(guide_url: str, page_title: str, page_text: str) -> dict:
    prompt = f"""
You are a German home energy & money-saving YouTube Shorts creator for getecoback.com.
Based on this guide page:
URL: {guide_url}
Title: {page_title}
Content: {page_text}

Return ONLY a valid JSON object (no markdown fences) with these exact keys:
- "title": Catchy German YouTube Shorts pain-point title including "#Shorts" (max 95 chars).
- "description": Engaging German description with concrete annual Euro savings math, practical tip, and the exact link {guide_url} plus https://getecoback.com.
- "tags": Array of 6-10 relevant German tags (e.g. "Energiesparen", "Stromsparen", "Shorts", "Haushaltstipps").
- "subtitles": Array of exactly 4 short, punchy German subtitle sentences (max 8 words each) for an 8-second video.
- "veo_prompt": Detailed English prompt for an 8-second realistic 9:16 vertical video inside a modern German apartment showing close-up interior scenes (no human faces to avoid safety blocks), warm natural lighting, realistic textures, AND an off-screen German male voiceover clearly speaking the 4 German subtitle sentences naturally within 8 seconds.
"""
    last_err = None
    for loc, model_name in TEXT_MODELS:
        try:
            print(f"Trying text generation with {model_name} in {loc}...")
            client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.7,
                    response_mime_type="application/json",
                ),
            )
            raw = (response.text or "").strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
            data = json.loads(raw)
            if not isinstance(data.get("subtitles"), list) or len(data["subtitles"]) < 1:
                raise ValueError("Missing subtitles in JSON response")
            if "#Shorts" not in data.get("title", ""):
                data["title"] = f"{data.get('title', 'Spartipp')} #Shorts"[:95]
            print(f"Text generation succeeded with {model_name} ({loc}).")
            return data
        except Exception as exc:
            print(f"Text generation failed for {model_name} ({loc}): {exc}")
            last_err = exc
    raise RuntimeError(f"All text generation models failed: {last_err}")


def generate_veo_video(veo_prompt: str, out_path: Path) -> None:
    last_err = None
    for loc, model_name in VIDEO_MODELS:
        try:
            print(f"Trying video generation with {model_name} in {loc}...")
            video_client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            try:
                operation = video_client.models.generate_videos(
                    model=model_name,
                    prompt=veo_prompt,
                    config=types.GenerateVideosConfig(
                        aspect_ratio="9:16",
                        number_of_videos=1,
                        duration_seconds=8,
                        resolution="720p",
                        generate_audio=True,
                    ),
                )
            except Exception as cfg_exc:
                print(f"Retrying {model_name} without resolution param due to: {cfg_exc}")
                operation = video_client.models.generate_videos(
                    model=model_name,
                    prompt=veo_prompt,
                    config=types.GenerateVideosConfig(
                        aspect_ratio="9:16",
                        number_of_videos=1,
                        duration_seconds=8,
                        generate_audio=True,
                    ),
                )

            while not operation.done:
                print("Waiting 15s for Veo video generation...")
                time.sleep(15)
                operation = video_client.operations.get(operation)

            if getattr(operation, "error", None):
                raise RuntimeError(f"Veo operation error: {operation.error}")

            result = getattr(operation, "result", None) or getattr(operation, "response", None)
            generated_videos = getattr(result, "generated_videos", None) or []
            if not generated_videos:
                raise RuntimeError("No generated_videos returned in operation result")

            video_obj = generated_videos[0].video
            video_bytes = getattr(video_obj, "video_bytes", None)
            if not video_bytes:
                raise RuntimeError("video_bytes is empty in generated video response")

            out_path.write_bytes(video_bytes)
            print(f"Veo video saved ({len(video_bytes)} bytes) using {model_name} ({loc}).")
            return
        except Exception as exc:
            print(f"Video generation failed for {model_name} ({loc}): {exc}")
            last_err = exc
    raise RuntimeError(f"All Veo video models failed: {last_err}")


def format_ass_time(seconds: float) -> str:
    cs = int(round(seconds * 100))
    h = cs // 360000
    cs %= 360000
    m = cs // 6000
    cs %= 6000
    s = cs // 100
    cs %= 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass_subtitles(subtitles: list[str], ass_path: Path, total_duration: float = 8.0) -> None:
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,DejaVu Sans,64,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,70,70,340,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    count = len(subtitles)
    seg = total_duration / max(count, 1)
    for idx, text in enumerate(subtitles):
        start = format_ass_time(idx * seg)
        end = format_ass_time((idx + 1) * seg)
        clean = str(text).replace("\n", " ").replace("{", "").replace("}", "").strip()
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{clean}")
    ass_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_final_video(raw_mp4: Path, ass_path: Path, final_mp4: Path) -> None:
    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    vf = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,setsar=1,"
        f"ass='{ass_escaped}',"
        "drawtext=text='getecoback.com':fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
        "fontsize=36:fontcolor=white:box=1:boxcolor=black@0.55:boxborderw=14:x=w-tw-40:y=60"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_mp4),
        "-vf",
        vf,
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(final_mp4),
    ]
    print("Running ffmpeg post-processing...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\n{proc.stderr}")
    print(f"Final MP4 rendered at {final_mp4} ({final_mp4.stat().st_size} bytes).")


def upload_to_youtube(video_path: Path, meta: dict) -> str:
    client_id = os.environ["YOUTUBE_CLIENT_ID"].strip()
    client_secret = os.environ["YOUTUBE_CLIENT_SECRET"].strip()
    refresh_token = os.environ["YOUTUBE_REFRESH_TOKEN"].strip()

    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": str(meta["title"])[:100],
            "description": str(meta["description"])[:5000],
            "tags": [str(t) for t in meta.get("tags", [])][:15],
            "categoryId": "26",
            "defaultLanguage": "de",
            "defaultAudioLanguage": "de",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"YouTube upload progress: {int(status.progress() * 100)}%")

    video_id = response["id"]
    short_url = f"https://www.youtube.com/shorts/{video_id}"
    print(f"YouTube upload complete! Video ID: {video_id} | URL: {short_url}")
    return short_url


def main() -> None:
    history = load_history()
    guide_url = pick_target_url(history)
    print(f"Selected guide URL: {guide_url}")

    page_title, page_text = fetch_page_summary(guide_url)
    print(f"Fetched page title: {page_title}")

    meta = generate_script_and_metadata(guide_url, page_title, page_text)
    print(f"Generated title: {meta['title']}")
    print(f"Generated subtitles: {meta['subtitles']}")

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        raw_mp4 = tmp / "raw_veo.mp4"
        ass_path = tmp / "subtitles.ass"
        final_mp4 = tmp / "final_short.mp4"

        generate_veo_video(meta["veo_prompt"], raw_mp4)
        write_ass_subtitles(meta["subtitles"], ass_path, total_duration=8.0)
        render_final_video(raw_mp4, ass_path, final_mp4)
        youtube_url = upload_to_youtube(final_mp4, meta)

    history.append(
        {
            "guide_url": guide_url,
            "youtube_url": youtube_url,
            "title": meta["title"],
            "published_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    save_history(history)
    print(f"Updated {HISTORY_PATH} with {guide_url} -> {youtube_url}")

    send_telegram(
        f"Neuer EcoBack Short veröffentlicht!\n"
        f"Titel: {meta['title']}\n"
        f"YouTube: {youtube_url}\n"
        f"Guide: {guide_url}"
    )


if __name__ == "__main__":
    main()
