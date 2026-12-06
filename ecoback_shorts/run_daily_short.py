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
        "name": "Bauphysik & Risiko-Mechanismus (建筑物理与成因剖析)",
        "instruction": (
            "Angle 0 — Bauphysik & Risiko-Mechanismus (Warnung & Risiko): Explain the concrete "
            "building-physics mechanism behind the risk — e.g. dew point (Taupunkt), cold exterior "
            "wall thermal bridges (Wärmebrücke im Altbau), condensation above 60–65 % r.F., or hidden "
            "24/7 standby load (Grundlast). Emphasize 'Erst messen, dann handeln/kaufen' using a "
            "Hygrometer or Strommessgerät rather than blind purchases."
        ),
    },
    {
        "index": 1,
        "name": "Transparente Praxis-Rechnung (真实工况欧元精算)",
        "instruction": (
            "Angle 1 — Transparente Praxis-Rechnung (Euro-Rechnung & Vergleich): Walk through transparent, "
            "verifiable household math step by step (Leistung [W] × reale Laufzeit [h] × Arbeitspreis "
            "in ct/kWh = Euro-Betrag mit deutschem Dezimalkomma). Contrast real DACH apartment conditions "
            "against optimistic brochure numbers, and invite viewers in DE/AT/CH to enter their own "
            "Strom-/Heiztarif on the page."
        ),
    },
    {
        "index": 2,
        "name": "Datenblatt-Falle & Alltags-Irrtum (铭牌陷阱与误区纠偏)",
        "instruction": (
            "Angle 2 — Datenblatt-Falle & Alltags-Irrtum (Typischer Mieter-Fehler): Expose a widespread "
            "DACH household misconception or manufacturer test-condition trap — e.g. dehumidifiers "
            "tested at 30 °C / 80 % r.F. losing >60 % capacity in a 12 °C cellar, Kipplüften cooling "
            "masonry walls, or Thermostat Stufe 5 myth — and state the exact physically sound 30-second rule."
        ),
    },
    {
        "index": 3,
        "name": "Mess-Protokoll & Richtwert-Check (德国标准走廊与实测自检)",
        "instruction": (
            "Angle 3 — Mess-Protokoll & Richtwert-Check (30-Sekunden-Check): Provide crisp, bookmark-worthy "
            "technical target corridors (Richtwerte: exact % r.F., °C room/surface temperature, Watt/m², "
            "dB(A), or liter/day sizing boundary from the page) so DACH viewers save the Short as a "
            "factual household reference."
        ),
    },
]

AUTHORITY_DOMAIN_LABELS = {
    "umweltbundesamt.de": "Umweltbundesamt (UBA)",
    "verbraucherzentrale.de": "Verbraucherzentrale",
    "destatis.de": "Statistisches Bundesamt (Destatis)",
    "eprel.ec.europa.eu": "EU-Produktdatenbank EPREL",
    "bafa.de": "BAFA",
    "test.de": "Stiftung Warentest",
    "din.de": "DIN-Normung",
    "dwd.de": "Deutscher Wetterdienst (DWD)",
    "danfoss.com": "Danfoss-Herstellerdatenblatt",
    "fritz.com": "AVM FRITZ!-Herstellerangaben",
    "avm.de": "AVM-Herstellerangaben",
    "bosch-home.com": "Bosch-Produktdatenblatt",
    "bsh-group.com": "BSH-Technikunterlagen",
    "meaco.com": "Meaco-Prüfdatenblatt",
    "trotec.de": "Trotec-Technikdatenblatt",
    "karcher.com": "Kärcher-Datenblatt",
}

ALLOWED_UPPER_ACRONYMS = {
    "DIN", "UBA", "BAFA", "EPREL", "EU", "DE", "AT", "CH", "DACH",
    "LED", "BTU", "COP", "SCOP", "SEER", "EAN", "HEPA", "CO2", "UV",
    "AC", "DC", "WC", "PKW", "TV", "PC", "WLAN", "DECT", "IP", "PDF",
}

CLICKBAIT_REPLACEMENTS = [
    (re.compile(r"\bSCHOCKIEREND(?:E|ER|ES|EN)?\b", re.I), "Messbar"),
    (re.compile(r"\bUNGLAUBLICH(?:E|ER|ES|EN)?\b", re.I), "Beachtlich"),
    (re.compile(r"\bGEHEIMTRICK\b", re.I), "Praxis-Richtwert"),
    (re.compile(r"\bSOFORT REICH\b", re.I), "Kosten senken"),
]


def normalize_german_typography(text: str) -> str:
    """Apply authentic DACH typography (comma decimals before units, proper unit spacing, no screaming caps)."""
    raw = str(text or "").strip()
    if not raw:
        return ""

    # Protect URLs and #Shorts hashtags during typographic substitutions
    protected: list[str] = []

    def _stash(match: re.Match) -> str:
        protected.append(match.group(0))
        return f"__URL_TOKEN_{len(protected) - 1}__"

    working = re.sub(r"https?://\S+|#[A-Za-z0-9_ÄÖÜäöüß]+", _stash, raw)

    for pattern, repl in CLICKBAIT_REPLACEMENTS:
        working = pattern.sub(repl, working)

    # Convert decimal point to German decimal comma when followed by 1-2 digits and a unit/currency
    working = re.sub(
        r"\b(\d{1,3})\.(\d{1,2})(?=\s*(?:€|%|°C|kWh|Wh|W\b|ct\b|Rp\b|L\b|l\b|Liter|m²|qm|dB|Std|h\b|Min))",
        r"\1,\2",
        working,
    )
    # Insert standard space between number and unit (e.g. 20°C -> 20 °C, 55% -> 55 %)
    working = re.sub(r"(\d)(°C|%|kWh\b|ct/kWh\b|Rp\./kWh\b|€)", r"\1 \2", working)

    # Demote screaming ALL-CAPS German words (>3 letters) unless known technical acronym
    def _calm_caps(match: re.Match) -> str:
        word = match.group(0)
        if word in ALLOWED_UPPER_ACRONYMS or any(ch.isdigit() for ch in word):
            return word
        return word.capitalize()

    working = re.sub(r"\b[A-ZÄÖÜ]{4,}\b", _calm_caps, working)

    for idx, original in enumerate(protected):
        working = working.replace(f"__URL_TOKEN_{idx}__", original)
    return working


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


def default_pinned_comment(target_url: str, has_calculator: bool = True) -> str:
    if has_calculator:
        return (
            "📐 Alle Messwerte, Rechenschritte & den kostenlosen Online-Rechner "
            "(eigenen Tarif in ct/kWh bzw. Rp./kWh eintragen) findest du hier:\n"
            f"👉 {target_url}\n\n"
            "Unabhängige Rechner & Prüfprotokolle für den Haushalt: https://getecoback.com"
        )
    return (
        "📐 Alle Richtwerte, Prüfbedingungen & die vollständige Checkliste "
        "zum Nachlesen findest du direkt im Fachratgeber:\n"
        f"👉 {target_url}\n\n"
        "Mehr unabhängige Rechner & Haushalts-Checks: https://getecoback.com"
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


def extract_page_dossier(html: str) -> dict:
    """Extract structured technical evidence (tables, dl specs, JSON-LD FAQs, cited DACH authorities, calculator presence)."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "EcoBack Fachratgeber"
    meta_desc = ""
    meta_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    if meta_tag and meta_tag.get("content"):
        meta_desc = str(meta_tag["content"]).strip()

    # 1. Detect interactive calculator inputs on the page
    has_calculator = bool(
        soup.find("input", attrs={"type": re.compile(r"^(?:number|range)$", re.I)})
        or soup.find("input", attrs={"inputmode": re.compile(r"decimal|numeric", re.I)})
    )

    # 2. Extract JSON-LD FAQPage Q&A pairs before stripping <script> tags
    faqs: list[str] = []
    for script_tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw_ld = (script_tag.string or script_tag.get_text() or "").strip()
        if not raw_ld:
            continue
        try:
            parsed_ld = json.loads(raw_ld)
            nodes = (
                parsed_ld
                if isinstance(parsed_ld, list)
                else (parsed_ld.get("@graph", [parsed_ld]) if isinstance(parsed_ld, dict) else [])
            )
            for node in nodes:
                if isinstance(node, dict) and node.get("@type") == "FAQPage":
                    for ent in node.get("mainEntity", [])[:4]:
                        q = re.sub(r"\s+", " ", str(ent.get("name") or "")).strip()
                        ans_obj = ent.get("acceptedAnswer") or {}
                        a = re.sub(r"<[^>]+>", " ", str(ans_obj.get("text") or ""))
                        a = re.sub(r"\s+", " ", a).strip()
                        if q and a:
                            faqs.append(f"F: {q} -> A: {a[:220]}")
        except Exception:
            continue

    # 3. Extract cited European / German institutional & manufacturer datasheet authorities
    cited_authorities: list[str] = []
    for link in soup.find_all("a", href=True):
        href = str(link["href"]).strip().lower()
        if not href.startswith("https://"):
            continue
        host = urlparse(href).hostname or ""
        for dom_suffix, label in AUTHORITY_DOMAIN_LABELS.items():
            if host == dom_suffix or host.endswith("." + dom_suffix):
                if label not in cited_authorities:
                    cited_authorities.append(label)

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()

    container = soup.find("main") or soup.find("article") or soup.body or soup

    # 4. Extract structured comparison tables & <dl> measurement condition pairs
    structured_specs: list[str] = []
    for table in container.find_all("table")[:3]:
        headers = [re.sub(r"\s+", " ", th.get_text(" ", strip=True)) for th in table.find_all("th")[:5]]
        for tr in table.find_all("tr")[:5]:
            cells = [re.sub(r"\s+", " ", c.get_text(" ", strip=True)) for c in tr.find_all(["th", "td"])[:5]]
            cells = [c for c in cells if c and "amazon" not in c.lower()]
            if len(cells) >= 2 and cells != headers:
                structured_specs.append(" | ".join(cells)[:180])
                if len(structured_specs) >= 10:
                    break
        if len(structured_specs) >= 10:
            break

    for dl in container.find_all("dl")[:4]:
        dts = dl.find_all("dt")
        dds = dl.find_all("dd")
        for dt_el, dd_el in zip(dts, dds):
            k = re.sub(r"\s+", " ", dt_el.get_text(" ", strip=True))
            v = re.sub(r"\s+", " ", dd_el.get_text(" ", strip=True))
            if k and v and len(structured_specs) < 14:
                structured_specs.append(f"{k}: {v[:140]}")

    paragraphs = [
        re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        for p in container.find_all(["h1", "h2", "h3", "p", "li"])
    ]
    core_text = " ".join(p for p in paragraphs if len(p) >= 15)
    if not core_text:
        core_text = re.sub(r"\s+", " ", container.get_text(" ", strip=True))

    return {
        "title": title,
        "meta_desc": meta_desc,
        "has_calculator": has_calculator,
        "cited_authorities": cited_authorities[:6],
        "structured_specs": structured_specs[:12],
        "faqs": faqs[:4],
        "core_text": core_text[:3200],
    }


def _parse_html_summary(html: str) -> tuple[str, str, str]:
    d = extract_page_dossier(html)
    return d["title"], d["meta_desc"], d["core_text"]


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


def fetch_page_dossier(url: str) -> dict:
    """Read local sites/getecoback HTML first into a structured engineering dossier; fall back to live HTTP."""
    local_file = _find_local_html_for_url(url)
    if local_file is not None:
        try:
            html_text = local_file.read_text(encoding="utf-8", errors="ignore")
            print(f"Loaded local HTML from repository: {local_file.relative_to(REPO_ROOT)}")
            return extract_page_dossier(html_text)
        except Exception as exc:
            print(f"Local HTML read warning for {local_file}: {exc}")

    try:
        resp = requests.get(url, headers=HTTP_HEADERS, timeout=25)
        resp.raise_for_status()
        print(f"Fetched live HTML for {url}")
        return extract_page_dossier(resp.text)
    except Exception as exc:
        print(f"Live HTTP fetch failed for {url} ({exc}); using URL topic fallback...")
        path_part = urlparse(url).path.lstrip("/")
        slug_topic = Path(path_part).stem.replace("-", " ").strip() or "Energie sparen im Haushalt"
        has_calc = "rechner" in path_part.lower() or "werkstatt" in path_part.lower()
        return {
            "title": f"EcoBack Fachratgeber: {slug_topic}",
            "meta_desc": f"Sachlicher Praxis-Ratgeber zu {slug_topic} für Haushalte in Deutschland, Österreich und der Schweiz.",
            "has_calculator": has_calc,
            "cited_authorities": [],
            "structured_specs": [],
            "faqs": [],
            "core_text": (
                f"Sachlicher deutscher Fachratgeber zum Thema '{slug_topic}' auf getecoback.com ({url}). "
                "Erklärt bauphysikalische Zusammenhänge, realistische Messwerte und nachvollziehbare "
                "kWh-Rechnungen für Wohnungen im DACH-Raum."
            ),
        }


def fetch_page_summary(url: str) -> tuple[str, str, str]:
    d = fetch_page_dossier(url)
    return d["title"], d["meta_desc"], d["core_text"]


def generate_script_and_metadata(
    target_url: str,
    page_title: str,
    meta_desc: str,
    page_text: str,
    angle_index: int = 0,
    previous_titles: list[str] | None = None,
    dossier: dict | None = None,
) -> dict:
    angle = ANGLES[angle_index % len(ANGLES)]
    has_calculator = bool(dossier.get("has_calculator")) if isinstance(dossier, dict) else ("rechner" in target_url)
    authorities = (dossier.get("cited_authorities") or []) if isinstance(dossier, dict) else []
    specs = (dossier.get("structured_specs") or []) if isinstance(dossier, dict) else []
    faqs = (dossier.get("faqs") or []) if isinstance(dossier, dict) else []

    evidence_sections: list[str] = []
    if authorities:
        evidence_sections.append("VERIFIED AUTHORITIES CITED ON THIS PAGE:\n  - " + ", ".join(authorities))
    if specs:
        evidence_sections.append("VERIFIED TECHNICAL TABLES & SPECS ON THIS PAGE:\n  - " + "\n  - ".join(specs))
    if faqs:
        evidence_sections.append("VERIFIED USER FAQs ON THIS PAGE:\n  - " + "\n  - ".join(faqs))
    evidence_block = ("\n" + "\n\n".join(evidence_sections) + "\n") if evidence_sections else ""

    history_block = ""
    if previous_titles:
        joined = "\n".join(f"  - {t}" for t in previous_titles)
        history_block = f"""
IMPORTANT ANTI-DUPLICATION REQUIREMENT:
This landing page was covered in earlier videos with these titles:
{joined}
Your new title, opening 2-second hook, spoken German lines, and visual camera shots MUST be 100% distinct from all previous versions above!
"""

    cta_surface_desc = (
        "den kostenlosen Online-Rechner (eigene Werte/Tarife in ct/kWh bzw. Rp./kWh eingeben)"
        if has_calculator
        else "die vollständige Prüf-Checkliste und alle Datenblatt-Vergleiche im Fachratgeber"
    )

    prompt = f"""
You are a senior German building-physics & household-energy science editor ("Wissenschafts- & Verbraucherschutz-Redaktion" in the tradition of ARD/ZDF Quarks, Marktcheck, Verbraucherzentrale, and Energiesparkommissar) producing high-trust YouTube Shorts for viewers across the DACH region (Germany, Austria, Switzerland) on getecoback.com.

SOURCE LANDING PAGE DOSSIER (GROUND ALL FACTS HERE — ZERO HALLUCINATION):
URL: {target_url}
Title: {page_title}
Meta Description: {meta_desc}
Interactive Calculator Present: {"Yes" if has_calculator else "No (Editorial Check & Datasheet Guide)"}
{evidence_block}
Core Editorial Text: {page_text}

MANDATORY EDITORIAL ANGLE FOR THIS SHORT:
{angle['instruction']}
{history_block}
STRICT DACH QUALITY & CREDIBILITY RULES (CRITICAL FOR EUROPEAN GERMAN-SPEAKING AUDIENCES):
1. SACHLICHKEIT STATT CLICKBAIT: DACH viewers hate American tabloid hype! NEVER use screaming caps or clickbait words ("SCHOCKIEREND", "UNGLAUBLICH", "GEHEIMTRICK", "NIEMAND WEISS DAS"). Win retention with sharp technical precision, surprising physical cause-and-effect, and concrete numbers.
2. HARD ENGINEERING SUBSTANCE: Include at least ONE exact physical figure or transparent calculation from the page dossier above (e.g. % r.F., °C Taupunkt/Prüfpunkt, Watt, kWh, L/Tag at 10 °C vs. 30 °C, ct/kWh). NEVER invent fake Euro savings guarantees or unverified product prices.
3. IDIOMATIC HOCHDEUTSCH & GERMAN TYPOGRAPHY: Write crisp, natural Standard High German (understandable in DE, AT, CH; respectful "Du"-Ansprache). Use authentic technical terms (Stoßlüften, Kipplüften, Wärmebrücke, Taupunkt, Grundlast, Arbeitspreis, Thermostatventil, Typenschild) and German decimal commas ("12,6 °C", "0,35 €", "3,4 L/Tag", never English decimal dots). Avoid clumsy Anglicisms.
4. 4-BEAT 8-SECOND SCRIPT ARCHITECTURE ("subtitles" array of EXACTLY 4 sentences, 5–8 words each, ~42–55 characters max per sentence so a calm narrator speaks all 4 cleanly in 8.0 seconds):
   - Beat 1 (0–2s, Präziser Aufhänger): Sharp technical question, counter-intuitive contrast, or concrete measurement hook.
   - Beat 2 (2–4s, Ursache / Prüfbedingung): The physical reason (Bauphysik) or spec-sheet boundary.
   - Beat 3 (4–6s, Konkreter Zahlenbeleg): Exact figure, threshold, or kWh/Euro math from the dossier.
   - Beat 4 (6–8s, Sachliche Praxis-Regel): Clear 30-second action rule / pointer to {cta_surface_desc}.

Return ONLY a valid JSON object (no markdown fences) with these exact keys:
- "title": Sachlicher, neugierig machender deutscher Fachtitel passend zum Winkel, inkl. "#Shorts" am Ende (max 92 Zeichen, deutsches Dezimalkomma falls Zahl enthalten).
- "description": Strukturierte, fachlich fundierte deutsche Beschreibung (1. Kernaussage & physikalischer Hintergrund, 2. Konkretes Zahlen-/Messbeispiel mit transparenter Annahme, 3. Hinweis auf {cta_surface_desc}: {target_url} sowie {BASE_URL}). Relevant für Haushalte in Deutschland, Österreich & der Schweiz.
- "tags": Array of 8-12 precise German DACH tags (e.g. "Bauphysik", "Energiesparen", "Stromverbrauch", "Schimmelprävention", "Heizkosten", "Verbraucherschutz", "Altbau", "Haushaltstipps", "Shorts").
- "subtitles": Array of EXACTLY 4 crisp spoken German sentences following the 4-Beat architecture above (each 5-8 words, German comma decimals, zero clickbait).
- "veo_prompt": Detailed English cinematography & audio prompt for an 8-second photorealistic 9:16 vertical documentary clip set inside an authentic Central European / German apartment (specify authentic DACH details: European white tilt-and-turn Drehkippfenster with triple glazing & rubber seal, white ribbed panel radiator Flachheizkörper with numbered Thermostatkopf 1-5, plastered masonry wall or oak parquet, Type-F Schuko socket or digital thermo-hygrometer — NO US sash windows, NO US NEMA outlets, NO human faces), natural Central European daylight, 50mm macro lens shallow depth of field, paired with a calm, authoritative, accent-free Standard High German (Hochdeutsch) public-broadcaster male science narrator speaking the exact 4 German subtitle sentences verbatim at a measured documentary pace within 8 seconds.
- "pinned_comment": 1-2 sachliche, hilfreiche Sätze im Ingenieurs-/Fachredaktions-Ton (ohne Werbe-Floskeln), die einen konkreten Prüfpunkt nennen und direkt auf {cta_surface_desc} verweisen — MUSS exakt die vollständige URL {target_url} enthalten.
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
                    temperature=0.55,
                    response_mime_type="application/json",
                ),
            )
            raw = (response.text or "").strip()
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
            data = json.loads(raw)

            subs = data.get("subtitles")
            if not isinstance(subs, list) or len(subs) < 4:
                raise ValueError("Expected 4 spoken German subtitle sentences in JSON response")
            norm_subs = [normalize_german_typography(str(s)) for s in subs[:4] if str(s).strip()]
            if len(norm_subs) < 4:
                raise ValueError("Empty subtitle sentence after normalization")
            if not any(
                re.search(r"\d|\b(?:prozent|grad|watt|euro|liter|stunde|minuten?|taupunkt|hygrometer)\b", s, re.I)
                for s in norm_subs
            ):
                raise ValueError("Subtitles lack concrete numerical/technical evidence; retrying")
            data["subtitles"] = norm_subs

            title = normalize_german_typography(str(data.get("title") or "EcoBack Praxis-Check"))
            if "#shorts" not in title.lower():
                suffix = " #Shorts"
                title = f"{title[: 95 - len(suffix)].rstrip()}{suffix}"
            else:
                title = title[:95]
            data["title"] = title

            desc = normalize_german_typography(str(data.get("description") or ""))
            if target_url not in desc:
                label = "Zum kostenlosen Rechner & Fachratgeber" if has_calculator else "Zum vollständigen Fachratgeber & Prüfprotokoll"
                desc = f"{desc}\n\n📐 {label}:\n{target_url}".strip()
            if "getecoback.com" not in desc:
                desc = f"{desc}\nWeitere unabhängige Haushalts-Checks: {BASE_URL}".strip()
            data["description"] = desc

            pinned = normalize_german_typography(str(data.get("pinned_comment") or ""))
            if not pinned or target_url not in pinned:
                pinned = default_pinned_comment(target_url, has_calculator=has_calculator)
            data["pinned_comment"] = pinned

            veo_prompt = str(data.get("veo_prompt") or "").strip()
            if not veo_prompt:
                raise ValueError("Missing veo_prompt in JSON response")
            spoken_joined = " ".join(norm_subs)
            if "Hochdeutsch" not in veo_prompt and "German" not in veo_prompt:
                veo_prompt += (
                    f" Calm, authoritative Standard High German (Hochdeutsch) documentary male voiceover "
                    f"speaking verbatim: \"{spoken_joined}\""
                )
            if "no human faces" not in veo_prompt.lower():
                veo_prompt += (
                    " Authentic Central European German apartment architecture (tilt-and-turn Drehkippfenster, "
                    "Type-F Schuko socket, plastered masonry wall), documentary macro lens, no human faces."
                )
            data["veo_prompt"] = veo_prompt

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


def wrap_german_subtitle(text: str, max_line_chars: int = 26) -> str:
    """Split longer German subtitles at the most balanced word boundary using ASS \\N line break."""
    clean = escape_ass_text(text)
    if len(clean) <= max_line_chars or " " not in clean:
        return clean

    words = clean.split(" ")
    if len(words) < 2:
        return clean

    best_idx = 1
    best_diff = 10**9
    for split_at in range(1, len(words)):
        left = " ".join(words[:split_at])
        right = " ".join(words[split_at:])
        # Keep unit tokens attached to their preceding number (e.g., "20 °C", "55 %", "1,8 kWh")
        if re.match(r"^(?:°C|%|€|kWh|Wh|W|ct|ct/kWh|Rp\.|L|L/Tag|dB\(A\))\b", right):
            continue
        diff = abs(len(left) - len(right))
        if diff < best_diff:
            best_diff = diff
            best_idx = split_at

    return " ".join(words[:best_idx]) + r"\N" + " ".join(words[best_idx:])


def compute_speech_timings(subtitles: list[str], total_duration: float = 8.0) -> list[tuple[float, float]]:
    """Weight subtitle intervals by spoken German syllable/digit length (digits take extra syllables in German)."""
    if not subtitles:
        return []
    count = len(subtitles)
    if count == 1:
        return [(0.0, total_duration)]

    weights: list[float] = []
    for sub in subtitles:
        plain = re.sub(r"\s+", " ", str(sub or "")).strip()
        digit_bonus = len(re.findall(r"\d", plain)) * 3.5
        unit_bonus = len(re.findall(r"%|°C|€|kWh", plain)) * 3.0
        weights.append(max(12.0, len(plain) + digit_bonus + unit_bonus))

    total_w = sum(weights)
    raw_durs = [total_duration * (w / total_w) for w in weights]
    clamped = [min(2.65, max(1.30, d)) for d in raw_durs]
    scale = total_duration / sum(clamped)
    final_durs = [d * scale for d in clamped]

    intervals: list[tuple[float, float]] = []
    cursor = 0.0
    for idx, dur in enumerate(final_durs):
        start = cursor
        end = total_duration if idx == count - 1 else (cursor + dur)
        intervals.append((start, end))
        cursor = end
    return intervals


def write_ass_subtitles(subtitles: list[str], ass_path: Path, total_duration: float = 8.0) -> None:
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,DejaVu Sans,60,&H0000FFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,70,70,340,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    intervals = compute_speech_timings(subtitles, total_duration=total_duration)
    for (start_sec, end_sec), text in zip(intervals, subtitles):
        start = format_ass_time(start_sec)
        end = format_ass_time(end_sec)
        wrapped = wrap_german_subtitle(text)
        lines.append(f"Dialogue: 0,{start},{end},Default,,0,0,0,,{wrapped}")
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
    base_cmd = [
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
    ]
    # Apply broadcast EBU/Shorts loudness target (-15 LUFS) for crisp German voiceover clarity,
    # falling back cleanly if the raw clip has no audio stream or filter support.
    cmd_loudnorm = base_cmd + [
        "-af",
        "loudnorm=I=-15:TP=-1.5:LRA=11",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(final_mp4),
    ]
    cmd_plain = base_cmd + [
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(final_mp4),
    ]
    print("Running ffmpeg post-processing (1080x1920 + ASS + badge + broadcast loudnorm)...")
    proc = subprocess.run(cmd_loudnorm, capture_output=True, text=True)
    if proc.returncode != 0:
        print("Retrying ffmpeg without loudnorm audio filter...")
        proc = subprocess.run(cmd_plain, capture_output=True, text=True)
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
    has_calculator: bool = True,
) -> str | None:
    """Attempt to post a top-level German guide CTA comment; strictly fault-isolated (never raises)."""
    enabled = os.environ.get("ENABLE_AUTO_COMMENT", "true").strip().lower()
    if enabled in {"0", "false", "no", "off"}:
        print("ENABLE_AUTO_COMMENT is disabled; skipping top-level guide comment.")
        return None

    comment_text = str(pinned_comment or "").strip()
    if not comment_text or target_url not in comment_text:
        comment_text = default_pinned_comment(target_url, has_calculator=has_calculator)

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

        dossier = fetch_page_dossier(target_url)
        print(
            f"Loaded page dossier: {dossier['title']} | calculator={dossier['has_calculator']} | "
            f"specs={len(dossier['structured_specs'])} | authorities={dossier['cited_authorities']}"
        )

        meta = generate_script_and_metadata(
            target_url=target_url,
            page_title=dossier["title"],
            meta_desc=dossier["meta_desc"],
            page_text=dossier["core_text"],
            angle_index=angle_index,
            previous_titles=previous_titles,
            dossier=dossier,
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
                has_calculator=bool(dossier.get("has_calculator")),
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
