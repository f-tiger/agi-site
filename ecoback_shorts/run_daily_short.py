import json
import os
import re
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).resolve().parent
HISTORY_PATH = BASE_DIR / "published_history.json"
BASE_URL = "https://getecoback.com"
PRIORITY_URL = "https://getecoback.com/guide/waesche-trocknen-wohnung.html"


def send_telegram(message: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("Telegram credentials not configured; skipping notification.")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        resp = requests.post(url, json={"chat_id": chat_id, "text": message}, timeout=15)
        resp.raise_for_status()
    except Exception as e:
        print(f"Failed to send Telegram message: {e}")


def load_history() -> dict:
    if HISTORY_PATH.exists():
        return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    return {"published_urls": [], "records": []}


def save_history(history: dict) -> None:
    HISTORY_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def discover_guide_urls() -> list[str]:
    candidates: list[str] = [PRIORITY_URL]
    headers = {"User-Agent": "Mozilla/5.0 (compatible; EcoBackShortsBot/1.0)"}
    try:
        sm = requests.get(f"{BASE_URL}/sitemap.xml", headers=headers, timeout=15)
        if sm.ok:
            root = ET.fromstring(sm.text)
            for loc in root.iter():
                if loc.tag.endswith("loc") and loc.text:
                    u = loc.text.strip()
                    if "/guide/" in u and u not in candidates:
                        candidates.append(u)
    except Exception as e:
        print(f"Sitemap fetch warning: {e}")

    if len(candidates) <= 1:
        try:
            home = requests.get(BASE_URL, headers=headers, timeout=15)
            if home.ok:
                soup = BeautifulSoup(home.text, "html.parser")
                for a in soup.find_all("a", href=True):
                    href = a["href"].strip()
                    if "/guide/" in href:
                        full = href if href.startswith("http") else f"{BASE_URL}{'' if href.startswith('/') else '/'}{href}"
                        if full not in candidates:
                            candidates.append(full)
        except Exception as e:
            print(f"Homepage crawl warning: {e}")
    return candidates


def pick_target_url(published_urls: list[str]) -> str:
    published_set = set(published_urls)
    for url in discover_guide_urls():
        if url not in published_set:
            return url
    raise RuntimeError("No unpublished guide URLs remaining on getecoback.com.")


def fetch_page_summary(url: str) -> tuple[str, str]:
    headers = {"User-Agent": "Mozilla/5.0 (compatible; EcoBackShortsBot/1.0)"}
    resp = requests.get(url, headers=headers, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else url
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    text = re.sub(r"\s+", " ", soup.get_text(separator=" ", strip=True))
    return title, text[:3500]


def generate_script_and_metadata(client: genai.Client, target_url: str, page_title: str, page_summary: str) -> dict:
    prompt = f"""
Du bist ein deutscher Energie- und Haushalts-Content-Stratege für YouTube Shorts.
Zielgruppe: Haushalte in Deutschland mit hohen Winter-Stromkosten und Schimmelproblemen in der Wohnung.
Quell-Artikel:
Titel: {page_title}
URL: {target_url}
Inhalt: {page_summary}

Erstelle ein JSON-Objekt mit genau diesen Feldern:
1. "title": Packender deutscher YouTube-Shorts-Titel (max. 90 Zeichen, muss "#Shorts" enthalten).
2. "description": Deutsche Videobeschreibung mit einer klaren Rechenformel zur Strom-/Geldersparnis, dem Link zur Anleitung ({target_url}) und passenden Hashtags (#Stromsparen #Schimmel #Winter #Shorts).
3. "tags": Liste von 8-12 deutschen SEO-Tags (Strings).
4. "segments": Liste von genau 4 kurzen, prägnanten deutschen Sprecher-/Untertitelsätzen (je max. 7 Wörter, insgesamt für 8 Sekunden Video).
5. "veo_prompt": Detaillierter Prompt auf Englisch für ein 8-sekündiges 9:16-Vertikalvideo im realistischen Stil in einer typisch deutschen Altbau-/Mietwohnung im Winter, mit einem deutschen männlichen Sprecher (German male voiceover), der genau diese 4 Sätze flüssig und überzeugend auf Deutsch spricht.
"""
    resp = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    data = json.loads(resp.text)
    if len(data.get("segments", [])) != 4:
        raise ValueError(f"Expected 4 subtitle segments, got {len(data.get('segments', []))}")
    return data


def generate_veo_video(client: genai.Client, veo_prompt: str, out_path: Path) -> None:
    models_to_try = [
        os.environ.get("VEO_MODEL", "").strip(),
        "veo-3.0-generate-001",
        "veo-3.0-generate-preview",
        "veo-3.0-fast-generate-001",
    ]
    models_to_try = [m for m in models_to_try if m]
    operation = None
    last_err = None
    for model_name in models_to_try:
        try:
            operation = client.models.generate_videos(
                model=model_name,
                prompt=veo_prompt,
                config=types.GenerateVideosConfig(
                    aspect_ratio="9:16",
                    duration_seconds=8,
                ),
            )
            print(f"Started Veo generation with model: {model_name}")
            break
        except Exception as e:
            last_err = e
            print(f"Veo model {model_name} failed: {e}")

    if operation is None:
        raise RuntimeError(f"All Veo models failed: {last_err}")

    while not operation.done:
        time.sleep(10)
        operation = client.operations.get(operation)

    if getattr(operation, "error", None):
        raise RuntimeError(f"Veo generation error: {operation.error}")

    generated = operation.response.generated_videos[0]
    client.files.download(file=generated.video)
    generated.video.save(str(out_path))


def write_ass_subtitles(segments: list[str], ass_path: Path) -> None:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,64,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,340,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    timings = [
        ("0:00:00.00", "0:00:02.00"),
        ("0:00:02.00", "0:00:04.00"),
        ("0:00:04.00", "0:00:06.00"),
        ("0:00:06.00", "0:00:08.00"),
    ]
    lines = [header]
    for (start, end), text in zip(timings, segments):
        clean = text.replace("\n", " ").replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{clean}")
    ass_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_final_video(raw_video: Path, ass_path: Path, final_video: Path) -> None:
    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    vf = (
        f"scale=1080:1920:force_original_aspect_ratio=increase,"
        f"crop=1080:1920,"
        f"ass='{ass_escaped}',"
        f"drawtext=text='getecoback.com':fontfile={font_path}:fontsize=34:"
        f"fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=14:x=w-tw-48:y=60"
    )
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_video),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(final_video),
    ]
    subprocess.run(cmd, check=True)


def upload_to_youtube(video_path: Path, metadata: dict) -> str:
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": metadata["title"][:100],
            "description": metadata["description"],
            "tags": metadata.get("tags", []),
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
        _, response = request.next_chunk()
    video_id = response["id"]
    return f"https://www.youtube.com/shorts/{video_id}"


def main() -> None:
    target_url = ""
    try:
        history = load_history()
        target_url = pick_target_url(history.get("published_urls", []))
        page_title, page_summary = fetch_page_summary(target_url)

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        metadata = generate_script_and_metadata(client, target_url, page_title, page_summary)

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            raw_video = tmp / "raw.mp4"
            ass_path = tmp / "subtitles.ass"
            final_video = tmp / "final.mp4"

            generate_veo_video(client, metadata["veo_prompt"], raw_video)
            write_ass_subtitles(metadata["segments"], ass_path)
            render_final_video(raw_video, ass_path, final_video)

            shorts_url = upload_to_youtube(final_video, metadata)

        now_iso = datetime.now(timezone.utc).isoformat()
        history.setdefault("published_urls", []).append(target_url)
        history.setdefault("records", []).append(
            {
                "url": target_url,
                "youtube_url": shorts_url,
                "title": metadata["title"],
                "published_at": now_iso,
            }
        )
        save_history(history)

        send_telegram(
            f"✅ EcoBack Daily Short published!\n"
            f"🎬 Shorts: {shorts_url}\n"
            f"🔗 Guide: {target_url}\n"
            f"📝 Title: {metadata['title']}"
        )
        print(f"Success: {shorts_url}")
    except Exception as exc:
        send_telegram(
            f"❌ EcoBack Daily Short failed!\n"
            f"🔗 Target: {target_url or 'N/A'}\n"
            f"⚠️ Error: {exc}"
        )
        raise


if __name__ == "__main__":
    main()
