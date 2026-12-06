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

# Force 100% Vertex AI Application Default Credentials (consume GCP credits; never API key quota)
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

ECOBACK_SITE_DIRS = [
    REPO_ROOT / "sites" / "getecoback" / "site",
    REPO_ROOT / "sites" / "getecoback" / "public",
    REPO_ROOT / "sites" / "getecoback",
]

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

FOREIGN_OR_INTERNAL_DIRS = {
    "au",
    "nl",
    "en",
    "it",
    "fr",
    "es",
    "zh",
    "uk",
    "agents",
    "widgets",
    "workbench",
    "analytics-assets",
    "member-assets",
    "workbench-assets",
    "assets",
    "tools",
    "data",
    "docs",
    "src",
}

EXCLUDED_SLUGS = {
    "index",
    "404",
    "impressum",
    "datenschutz",
    "privacy",
    "terms",
    "agb",
    "kontakt",
    "about",
    "ueber-uns",
    "wie-wir-empfehlen",
    "radar-bestaetigt",
    "for-agents",
    "mcp",
    "creator-kit",
    "daten",
    "widgets",
    "members",
    "fuer-betriebe",
}

ARCHIVED_PATH_RE = re.compile(
    r"cbam|eudr|/agents/|poolrein|poolrobot|maehrob|mährob|rasenrobot|"
    r"3d[-_ ]?(?:druck|print)|familienwerkstatt|fuer-betriebe",
    re.I,
)

WINTER_PRIORITY_RE = re.compile(
    r"schimmel|luftentfeuchter|waesche|wäsche|heiz|thermostat|fenster|taupunkt|"
    r"keller|luftfeucht|luftbefeuchter|infrarot|waermedecke|wärmedecke|"
    r"stromtarif|stromverbrauch|strommess|rechner|winter|wohnkosten|ersatzfilter",
    re.I,
)

SUMMER_PRIORITY_RE = re.compile(
    r"klima|hitze|kuehl|kühl|ventilator|balkonkraftwerk|sommer|stromtarif|rechner",
    re.I,
)

ANGLES = [
    {
        "index": 0,
        "name": "Warnung & Risiko (痛点警示型)",
        "instruction": (
            "Angle 0 — Warnung & Risiko (Pain-Point Warning): Focus on hidden apartment risks "
            "such as mold growth (Schimmel), window condensation (Kondenswasser), or shock utility "
            "bills (Nachzahlung). Emphasize diagnosing/measuring scientifically BEFORE buying hardware."
        ),
    },
    {
        "index": 1,
        "name": "Euro-Rechnung & Vergleich (省钱算账型)",
        "instruction": (
            "Angle 1 — Euro-Rechnung & Vergleich (Concrete Euro Math): Walk through a crisp, realistic "
            "German electricity/heating cost calculation in Euros (kWh × German ct/kWh tariff) and "
            "invite viewers to calculate their own room/tariff numbers with the free tool/guide."
        ),
    },
    {
        "index": 2,
        "name": "Typischer Mieter-Fehler (反常识避坑型)",
        "instruction": (
            "Angle 2 — Typischer Mieter-Fehler (Counter-Intuitive Mistake): Call out the #1 common "
            "habit mistake most German tenants/homeowners make on this topic and show the 30-second "
            "correct fix."
        ),
    },
    {
        "index": 3,
        "name": "30-Sekunden-Check (快速自查标准型)",
        "instruction": (
            "Angle 3 — 30-Sekunden-Check (Threshold Self-Check): Give concrete German threshold numbers "
            "(exact % relative humidity, °C room temperature, or Wattage/liter sizing rule) so viewers "
            "can check their own home in 30 seconds and verify details in the guide."
        ),
    },
]


def normalize_url(url: str) -> str:
    raw = str(url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    path = parsed.path or "/"
    if path != "/" and path.endswith("/index.html"):
        path = path[: -len("index.html")]
    elif path == "/index.html":
        path = "/"
    return f"{BASE_URL}{path}" if path.startswith("/") else f"{BASE_URL}/{path}"


def extract_video_id(youtube_url_or_id: str) -> str:
    val = str(youtube_url_or_id or "").strip()
    if not val:
        return ""
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([A-Za-z0-9_-]{6,})", val)
    return m.group(1) if m else val


def default_pinned_comment(target_url: str) -> str:
    return (
        "💡 Alle Zahlen, Spartipps & den kostenlosen Rechner zum Video "
        f"findest du direkt hier im Guide:\n👉 {target_url}\n\n"
        "Mehr Tools gegen hohe Energiekosten: https://getecoback.com"
    )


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


def load_history() -> dict:
    """Load published_history.json with full backward compatibility for list or dict schemas."""
    if not HISTORY_PATH.exists():
        return {"published_urls": [], "records": []}
    try:
        raw = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Warning: failed to parse {HISTORY_PATH} ({exc}); starting fresh.")
        return {"published_urls": [], "records": []}

    records: list[dict] = []
    published_urls: list[str] = []

    if isinstance(raw, list):
        for idx, item in enumerate(raw):
            if isinstance(item, dict):
                g_url = normalize_url(item.get("guide_url") or item.get("url") or "")
                yt_url = str(item.get("youtube_url") or "").strip()
                vid = str(item.get("video_id") or extract_video_id(yt_url)).strip()
                rec = {
                    "video_id": vid,
                    "youtube_url": yt_url or (f"https://www.youtube.com/shorts/{vid}" if vid else ""),
                    "guide_url": g_url,
                    "title": str(item.get("title") or "").strip(),
                    "angle_index": int(item.get("angle_index", 0) or 0),
                    "comment_id": item.get("comment_id"),
                    "published_at": str(item.get("published_at") or ""),
                }
                records.append(rec)
                if g_url:
                    published_urls.append(g_url)
            elif isinstance(item, str) and item.strip():
                published_urls.append(normalize_url(item))
    elif isinstance(raw, dict):
        raw_urls = raw.get("published_urls", [])
        raw_records = raw.get("records", [])
        if isinstance(raw_urls, list):
            for u in raw_urls:
                if isinstance(u, str) and u.strip():
                    published_urls.append(normalize_url(u))
        if isinstance(raw_records, list):
            for item in raw_records:
                if not isinstance(item, dict):
                    continue
                g_url = normalize_url(item.get("guide_url") or item.get("url") or "")
                yt_url = str(item.get("youtube_url") or "").strip()
                vid = str(item.get("video_id") or extract_video_id(yt_url)).strip()
                rec = {
                    "video_id": vid,
                    "youtube_url": yt_url or (f"https://www.youtube.com/shorts/{vid}" if vid else ""),
                    "guide_url": g_url,
                    "title": str(item.get("title") or "").strip(),
                    "angle_index": int(item.get("angle_index", 0) or 0),
                    "comment_id": item.get("comment_id"),
                    "published_at": str(item.get("published_at") or ""),
                }
                records.append(rec)

        # Ensure any record URL not yet reflected in published_urls is preserved in order
        if not published_urls and records:
            published_urls = [r["guide_url"] for r in records if r.get("guide_url")]

    return {"published_urls": published_urls, "records": records}


def save_history(history: dict) -> None:
    payload = {
        "published_urls": list(history.get("published_urls", [])),
        "records": list(history.get("records", [])),
    }
    HISTORY_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _resolve_local_site_root() -> Path | None:
    for candidate in ECOBACK_SITE_DIRS:
        if candidate.is_dir() and ((candidate / "guide").is_dir() or (candidate / "sitemap.xml").is_file()):
            return candidate
    return None


def is_valid_landing_url(url: str, html_content: str | None = None) -> bool:
    norm = normalize_url(url)
    if not norm.startswith(BASE_URL):
        return False
    rel_path = urlparse(norm).path.lstrip("/")
    if not rel_path:
        return False  # Exclude root homepage index.html from daily product/guide rotation

    parts = [p for p in rel_path.split("/") if p]
    if not parts:
        return False

    first_seg = parts[0].lower()
    if first_seg in FOREIGN_OR_INTERNAL_DIRS:
        return False

    stem = Path(parts[-1]).stem.lower()
    if stem in EXCLUDED_SLUGS:
        return False
    if any(seg.lower() in EXCLUDED_SLUGS for seg in parts[:-1]):
        return False
    if ARCHIVED_PATH_RE.search(rel_path):
        return False

    # Accept German guides, calculators, tools, categories, or root functional HTML pages
    allowed_shape = (
        first_seg in {"guide", "rechner", "tools", "kategorie"}
        or (len(parts) == 1 and parts[0].endswith(".html"))
    )
    if not allowed_shape:
        return False

    if html_content is not None:
        if re.search(r'http-equiv=["\']refresh["\']', html_content, re.I):
            return False
        if re.search(
            r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'][^"\']*noindex',
            html_content,
            re.I,
        ):
            return False
        if "<h1" not in html_content.lower():
            return False
        lang_match = re.search(r'<html\b[^>]*\blang=["\']([^"\']+)["\']', html_content, re.I)
        if lang_match and not lang_match.group(1).lower().startswith("de"):
            return False

    return True


def _seasonal_sort_key(url: str, month: int | None = None) -> tuple[int, int, str]:
    now_month = month if month is not None else datetime.now(timezone.utc).month
    is_winter_season = now_month in {10, 11, 12, 1, 2, 3}
    if is_winter_season:
        summer_only = bool(re.search(r"btu|klima|hitze|kuehl|kühl|sommer", url, re.I))
        is_seasonal_hit = 0 if (WINTER_PRIORITY_RE.search(url) and not summer_only) else (2 if summer_only else 1)
    else:
        is_seasonal_hit = 0 if SUMMER_PRIORITY_RE.search(url) else 1
    is_guide_or_calc = 0 if ("/guide/" in url or "rechner" in url or "werkstatt" in url) else 1
    return (is_seasonal_hit, is_guide_or_calc, url)


def discover_landing_urls() -> list[str]:
    discovered: list[str] = []
    site_root = _resolve_local_site_root()

    if site_root is not None:
        sitemap_Urls: set[str] = set()
        local_sitemap = site_root / "sitemap.xml"
        if local_sitemap.is_file():
            try:
                root = ET.fromstring(local_sitemap.read_text(encoding="utf-8", errors="ignore"))
                for elem in root.iter():
                    if elem.tag.endswith("loc") and elem.text:
                        sitemap_Urls.add(normalize_url(elem.text.strip()))
            except Exception as exc:
                print(f"Local sitemap parse warning: {exc}")

        for html_file in sorted(site_root.rglob("*.html")):
            rel = html_file.relative_to(site_root).as_posix()
            url = normalize_url(f"{BASE_URL}/{rel}")
            try:
                html_text = html_file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if not is_valid_landing_url(url, html_text):
                continue
            # If local sitemap.xml exists, cross-check that the page is published in sitemap
            if sitemap_Urls and url not in sitemap_Urls:
                continue
            discovered.append(url)
    else:
        print("Local sites/getecoback directory not found; falling back to live sitemap & homepage...")
        try:
            resp = requests.get(f"{BASE_URL}/sitemap.xml", headers=HTTP_HEADERS, timeout=20)
            if resp.ok:
                root = ET.fromstring(resp.text)
                for elem in root.iter():
                    if elem.tag.endswith("loc") and elem.text:
                        loc = normalize_url(elem.text.strip())
                        if is_valid_landing_url(loc):
                            discovered.append(loc)
        except Exception as exc:
            print(f"Live sitemap fetch warning: {exc}")

        if not discovered:
            try:
                resp = requests.get(BASE_URL, headers=HTTP_HEADERS, timeout=20)
                if resp.ok:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    for a in soup.find_all("a", href=True):
                        href = a["href"].strip()
                        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                            continue
                        full = href if href.startswith("http") else f"{BASE_URL}/{href.lstrip('/')}"
                        norm = normalize_url(full)
                        if is_valid_landing_url(norm):
                            discovered.append(norm)
            except Exception as exc:
                print(f"Live homepage crawl warning: {exc}")

    unique = list(dict.fromkeys(discovered))
    unique.sort(key=_seasonal_sort_key)

    if PRIORITY_URL in unique:
        unique.remove(PRIORITY_URL)
        unique.insert(0, PRIORITY_URL)
    elif not unique:
        return [BASE_URL]

    return unique


def _chronological_published_urls(history: dict) -> list[str]:
    records = history.get("records", []) if isinstance(history, dict) else []
    pub_urls = history.get("published_urls", []) if isinstance(history, dict) else []

    rec_urls = [
        normalize_url(r.get("guide_url") or r.get("url") or "")
        for r in records
        if isinstance(r, dict) and (r.get("guide_url") or r.get("url"))
    ]
    if not pub_urls:
        return rec_urls
    if not rec_urls:
        return [normalize_url(u) for u in pub_urls if u]

    # Merge any legacy published_urls that predate detailed records, followed by chronological records
    rec_set = set(rec_urls)
    prefix = [normalize_url(u) for u in pub_urls if u and normalize_url(u) not in rec_set]
    return prefix + rec_urls if len(rec_urls) >= len(pub_urls) else [normalize_url(u) for u in pub_urls if u]


def pick_next_target(history: dict, candidates: list[str] | None = None) -> tuple[str, int, int, list[str]]:
    """Return (target_url, pub_count, angle_index, previous_titles)."""
    all_candidates = candidates if candidates is not None else discover_landing_urls()
    if not all_candidates:
        return BASE_URL, 0, 0, []

    events = _chronological_published_urls(history)
    pub_counts: dict[str, int] = {}
    last_pos: dict[str, int] = {}
    for pos, u in enumerate(events):
        pub_counts[u] = pub_counts.get(u, 0) + 1
        last_pos[u] = pos

    recent_6 = set(events[-6:]) if events else set()
    if len(all_candidates) >= 7:
        eligible = [u for u in all_candidates if u not in recent_6]
        if not eligible:
            eligible = list(all_candidates)
    else:
        eligible = list(all_candidates)

    cand_order = {u: idx for idx, u in enumerate(all_candidates)}
    eligible.sort(
        key=lambda u: (
            pub_counts.get(u, 0),      # 1. Minimum published count (finish Round 1 before Round 2)
            last_pos.get(u, -1),       # 2. Longest time since last publish (-1 = never published)
            cand_order.get(u, 99999),  # 3. Seasonal German intent priority
        )
    )

    chosen = eligible[0]
    count = pub_counts.get(chosen, 0)
    angle_index = count % 4

    records = history.get("records", []) if isinstance(history, dict) else []
    previous_titles = [
        str(r.get("title")).strip()
        for r in records
        if isinstance(r, dict)
        and normalize_url(r.get("guide_url") or r.get("url") or "") == chosen
        and str(r.get("title") or "").strip()
    ]
    return chosen, count, angle_index, previous_titles


def _parse_html_summary(html: str) -> tuple[str, str, str]:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "EcoBack Spartipp"
    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    if meta_tag and meta_tag.get("content"):
        meta_desc = str(meta_tag["content"]).strip()

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()

    container = soup.find("main") or soup.find("article") or soup.body or soup
    paragraphs = [
        re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        for p in container.find_all(["h1", "h2", "h3", "p", "li", "td", "dd"])
    ]
    core_text = " ".join(p for p in paragraphs if len(p) >= 12)
    if not core_text:
        core_text = re.sub(r"\s+", " ", container.get_text(" ", strip=True))
    return title, meta_desc, core_text[:3500]


def _find_local_html_for_url(url: str) -> Path | None:
    site_root = _resolve_local_site_root()
    rel_path = urlparse(normalize_url(url)).path.lstrip("/")
    if not rel_path:
        rel_path = "index.html"
    elif rel_path.endswith("/"):
        rel_path = f"{rel_path}index.html"

    candidates: list[Path] = []
    if site_root is not None:
        candidates.append(site_root / rel_path)
        if not rel_path.endswith(".html"):
            candidates.append(site_root / f"{rel_path}.html")
            candidates.append(site_root / rel_path / "index.html")

    for extra_dir in ECOBACK_SITE_DIRS:
        candidates.append(extra_dir / rel_path)

    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def fetch_page_summary(url: str) -> tuple[str, str, str]:
    """Read local sites/getecoback HTML first; fall back to live HTTP with browser User-Agent."""
    local_file = _find_local_html_for_url(url)
    if local_file is not None:
        try:
            html_text = local_file.read_text(encoding="utf-8", errors="ignore")
            print(f"Loaded local HTML from repository: {local_file.relative_to(REPO_ROOT)}")
            return _parse_html_summary(html_text)
        except Exception as exc:
            print(f"Local HTML read warning for {local_file}: {exc}")

    try:
        resp = requests.get(url, headers=HTTP_HEADERS, timeout=25)
        resp.raise_for_status()
        print(f"Fetched live HTML for {url}")
        return _parse_html_summary(resp.text)
    except Exception as exc:
        print(f"Live HTTP fetch failed for {url} ({exc}); using URL topic fallback...")
        path_part = urlparse(url).path.lstrip("/")
        slug_topic = Path(path_part).stem.replace("-", " ").strip() or "Energie sparen im Haushalt"
        return (
            f"EcoBack Ratgeber: {slug_topic}",
            f"Praktischer deutscher Ratgeber und Rechner zu {slug_topic} auf getecoback.com.",
            (
                f"Praktischer deutscher Spartipp zum Thema '{slug_topic}' auf getecoback.com ({url}). "
                "Zeigt konkrete Maßnahmen, Messwerte und Rechnungen, um in einer deutschen Wohnung "
                "Strom, Heizkosten und Schimmelrisiko zu senken."
            ),
        )


def generate_script_and_metadata(
    target_url: str,
    page_title: str,
    meta_desc: str,
    page_text: str,
    angle_index: int = 0,
    previous_titles: list[str] | None = None,
) -> dict:
    angle = ANGLES[angle_index % len(ANGLES)]
    history_block = ""
    if previous_titles:
        joined = "\n".join(f"  - {t}" for t in previous_titles)
        history_block = f"""
IMPORTANT ANTI-DUPLICATION REQUIREMENT:
This landing page was covered in earlier videos with these titles:
{joined}
Your new title, opening 2-second hook, spoken German lines, and visual camera shots MUST be 100% distinct from all previous versions above!
"""

    prompt = f"""
You are a high-retention German home energy & money-saving YouTube Shorts creator for getecoback.com.
Based on this German landing page:
URL: {target_url}
Title: {page_title}
Meta Description: {meta_desc}
Core Content: {page_text}

MANDATORY VIRAL ANGLE FOR THIS VIDEO:
{angle['instruction']}
{history_block}
Return ONLY a valid JSON object (no markdown fences) with these exact keys:
- "title": Catchy German YouTube Shorts title matching the mandatory angle above and including "#Shorts" (max 95 chars).
- "description": Engaging German description delivering concrete value/Euro savings math or check steps, including the exact link {target_url} AND https://getecoback.com.
- "tags": Array of 6-10 relevant German tags (e.g. "Energiesparen", "Stromsparen", "Schimmel", "Heizkosten", "Shorts", "Haushaltstipps").
- "subtitles": Array of exactly 4 concise, punchy German spoken sentences (max 8 words each) timed for an 8-second voiceover rhythm.
- "veo_prompt": Detailed English prompt for an 8-second photorealistic 9:16 vertical video inside a modern German apartment showing close-up interior/device/meter/window details (NO human faces to avoid safety filters), crisp natural lighting, realistic textures, AND a calm, clear German male off-screen voiceover speaking the exact 4 German subtitle sentences verbatim within 8 seconds.
- "pinned_comment": 1-2 natural, idiomatic German sentences matching this video's angle with a clear CTA that MUST include the exact full URL {target_url}.
"""
    last_err = None
    for loc, model_name in TEXT_MODELS:
        try:
            print(f"Trying text generation with {model_name} in {loc} (Angle {angle['index']}: {angle['name']})...")
            client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.75,
                    response_mime_type="application/json",
                ),
            )
            raw = (response.text or "").strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
            data = json.loads(raw)

            subs = data.get("subtitles")
            if not isinstance(subs, list) or len(subs) < 1:
                raise ValueError("Missing subtitles in JSON response")
            data["subtitles"] = [str(s).strip() for s in subs[:4] if str(s).strip()]
            if not data["subtitles"]:
                raise ValueError("Empty subtitles after normalization")

            title = str(data.get("title") or "EcoBack Spartipp").strip()
            if "#shorts" not in title.lower():
                suffix = " #Shorts"
                title = f"{title[: 95 - len(suffix)].rstrip()}{suffix}"
            else:
                title = title[:95]
            data["title"] = title

            desc = str(data.get("description") or "").strip()
            if target_url not in desc:
                desc = f"{desc}\n\n👉 Zum kompletten Ratgeber & Rechner: {target_url}".strip()
            if "getecoback.com" not in desc:
                desc = f"{desc}\nMehr Spartools: {BASE_URL}".strip()
            data["description"] = desc

            pinned = str(data.get("pinned_comment") or "").strip()
            if not pinned or target_url not in pinned:
                pinned = default_pinned_comment(target_url)
            data["pinned_comment"] = pinned

            if not str(data.get("veo_prompt") or "").strip():
                raise ValueError("Missing veo_prompt in JSON response")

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


def escape_ass_text(text: str) -> str:
    """Escape ASS override characters while preserving German umlauts (äöüßÄÖÜ) and € symbols."""
    cleaned = str(text or "").replace("\r", " ").replace("\n", " ")
    cleaned = cleaned.replace("\\", "\\\\").replace("{", "(").replace("}", ")")
    return re.sub(r"\s+", " ", cleaned).strip()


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
        clean = escape_ass_text(text)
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


def build_youtube_credentials() -> Credentials:
    client_id = os.environ["YOUTUBE_CLIENT_ID"].strip()
    client_secret = os.environ["YOUTUBE_CLIENT_SECRET"].strip()
    refresh_token = os.environ["YOUTUBE_REFRESH_TOKEN"].strip()
    if not (client_id and client_secret and refresh_token):
        raise RuntimeError("Missing YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN")

    # Pass scopes=None so refresh works seamlessly with both youtube.upload-only tokens
    # and tokens upgraded with youtube.force-ssl for commentThreads.insert.
    creds = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=None,
    )
    creds.refresh(Request())
    return creds


def get_youtube_service(creds: Credentials):
    if not creds.valid or creds.expired:
        creds.refresh(Request())
    return build("youtube", "v3", credentials=creds)


def upload_to_youtube(youtube, video_path: Path, meta: dict) -> tuple[str, str]:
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
    return video_id, short_url


def post_guide_comment(
    youtube,
    video_id: str,
    target_url: str,
    pinned_comment: str = "",
) -> str | None:
    """Attempt to post a top-level German guide CTA comment; strictly fault-isolated (never raises)."""
    enabled = os.environ.get("ENABLE_AUTO_COMMENT", "true").strip().lower()
    if enabled in {"0", "false", "no", "off"}:
        print("ENABLE_AUTO_COMMENT is disabled; skipping top-level guide comment.")
        return None

    comment_text = str(pinned_comment or "").strip()
    if not comment_text or target_url not in comment_text:
        comment_text = default_pinned_comment(target_url)

    print(f"Waiting 8s for YouTube backend indexing before posting comment on {video_id}...")
    time.sleep(8)

    try:
        resp = (
            youtube.commentThreads()
            .insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": comment_text[:9500],
                            }
                        },
                    }
                },
            )
            .execute()
        )
        comment_id = resp.get("id")
        print(f"Successfully posted German guide comment on {video_id} (comment_id={comment_id}).")
        return comment_id
    except Exception as exc:
        msg = str(exc)
        if "insufficientPermissions" in msg or "403" in msg:
            print(
                f"Auto-comment skipped (non-fatal): current YOUTUBE_REFRESH_TOKEN lacks "
                f"'youtube.force-ssl' scope or comments are restricted ({exc})."
            )
        else:
            print(f"Auto-comment failed (non-fatal, upload unaffected): {exc}")
        return None


def parse_batch_count() -> int:
    raw = os.environ.get("BATCH_COUNT", "1").strip()
    try:
        val = int(raw)
    except ValueError:
        val = 1
    return max(1, min(3, val))


def main() -> None:
    batch_count = parse_batch_count()
    candidates = discover_landing_urls()
    print(f"Discovered {len(candidates)} valid EcoBack landing pages | BATCH_COUNT={batch_count}")

    creds = build_youtube_credentials()
    history = load_history()

    for idx in range(batch_count):
        print(f"\n=== Processing Short {idx + 1}/{batch_count} ===")
        target_url, pub_count, angle_index, previous_titles = pick_next_target(history, candidates)
        angle_info = ANGLES[angle_index]
        round_num = pub_count + 1
        print(
            f"Selected URL: {target_url} | Round {round_num} (prev count={pub_count}) | "
            f"Angle {angle_index}: {angle_info['name']}"
        )

        page_title, meta_desc, page_text = fetch_page_summary(target_url)
        print(f"Loaded page summary: {page_title}")

        meta = generate_script_and_metadata(
            target_url=target_url,
            page_title=page_title,
            meta_desc=meta_desc,
            page_text=page_text,
            angle_index=angle_index,
            previous_titles=previous_titles,
        )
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
            youtube = get_youtube_service(creds)
            video_id, youtube_url = upload_to_youtube(youtube, final_mp4, meta)
            comment_id = post_guide_comment(
                youtube=youtube,
                video_id=video_id,
                target_url=target_url,
                pinned_comment=meta.get("pinned_comment", ""),
            )

        published_at = datetime.now(timezone.utc).isoformat()
        history.setdefault("published_urls", []).append(target_url)
        history.setdefault("records", []).append(
            {
                "video_id": video_id,
                "youtube_url": youtube_url,
                "guide_url": target_url,
                "title": meta["title"],
                "angle_index": angle_index,
                "comment_id": comment_id,
                "published_at": published_at,
            }
        )
        save_history(history)
        print(f"Saved {HISTORY_PATH}: {target_url} -> {youtube_url} (comment_id={comment_id})")

        comment_status = f"✅ {comment_id}" if comment_id else "⏭️ übersprungen (kein force-ssl / eingeschränkt)"
        send_telegram(
            f"Neuer EcoBack Short veröffentlicht! ({idx + 1}/{batch_count})\n"
            f"Titel: {meta['title']}\n"
            f"YouTube: {youtube_url}\n"
            f"Guide: {target_url}\n"
            f"Runde / Winkel: Runde {round_num} · #{angle_index} {angle_info['name']}\n"
            f"Kommentar: {comment_status}"
        )

        if batch_count > 1 and idx < batch_count - 1:
            print("Sleeping 15s before next batch item...")
            time.sleep(15)


if __name__ == "__main__":
    main()
