import argparse
import json
import os
import re
import shutil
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

from ecoback_shorts.hybrid_renderer import VOICE_POOL, render_hybrid_short
from ecoback_shorts.video_qa import verify_video_ready_for_publish

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
HISTORY_PATH = BASE_DIR / "published_history.json"
BASE_URL = "https://getecoback.com"
PIPELINE_VERSION = "hybrid-4scene-32s-v2"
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
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "de-DE,de;q=0.9,en;q=0.8",
}

TEXT_MODELS = [
    ("global", "gemini-3.5-flash"),
    ("global", "gemini-2.5-flash"),
    ("global", "gemini-3.5-flash-lite"),
    ("us-central1", "gemini-2.5-flash"),
]

VIDEO_MODELS = [
    ("us-central1", "veo-3.1-fast-generate-001"),
    ("global", "veo-3.1-fast-generate-001"),
    ("us-central1", "veo-3.1-generate-001"),
    ("global", "veo-3.1-generate-001"),
]

FOREIGN_OR_INTERNAL_DIRS = {
    "au", "nl", "en", "it", "fr", "es", "zh", "uk",
    "agents", "widgets", "workbench", "analytics-assets",
    "member-assets", "workbench-assets", "assets", "tools",
    "data", "docs", "src",
}

EXCLUDED_SLUGS = {
    "index", "404", "impressum", "datenschutz", "privacy", "terms",
    "agb", "kontakt", "about", "ueber-uns", "wie-wir-empfehlen",
    "radar-bestaetigt", "for-agents", "mcp", "creator-kit", "daten",
    "widgets", "members", "fuer-betriebe",
}

ARCHIVED_PATH_RE = re.compile(
    r"cbam|eudr|/agents/|poolrein|poolrobot|maehrob|mährob|rasenrobot|"
    r"3d[-_ ]?(?:druck|print)|familienwerkstatt|fuer-betriebe",
    re.I,
)

WINTER_HIGH_INTENT_RE = re.compile(
    r"waeschetrockner-oder-luftentfeuchter|heizung-\d+-qm|luftentfeuchter|"
    r"heizluefter|smarte-heizkoerperthermostate|infrarotheizung|heizdecke|"
    r"waermedecke|heizkosten|waesche-trocknen|beheizter-waeschestaender",
    re.I,
)

WINTER_PRIORITY_RE = re.compile(
    r"schimmel|luftentfeuchter|waesche|wäsche|heiz|thermostat|taupunkt|"
    r"keller|luftfeucht|infrarot|waermedecke|wärmedecke|stromtarif|"
    r"stromverbrauch|strommess|rechner|winter|wohnkosten",
    re.I,
)

SUMMER_PRIORITY_RE = re.compile(
    r"klima|hitze|kuehl|kühl|ventilator|sommer|stromtarif|rechner",
    re.I,
)

ANGLES = [
    {
        "index": 0,
        "name": "Euro-Kostencheck & Stromrechnung",
        "instruction": (
            "Format 0 — Euro-Kostencheck: Open with a surprising real Euro/kWh household cost contrast. "
            "Walk step-by-step through Watt × reale Laufzeit [h] × Stromtarif [ct/kWh] = Euro-Betrag "
            "and show why viewers should verify their own room size & tariff in the live calculator."
        ),
    },
    {
        "index": 1,
        "name": "Geräte-Duell A vs. B (Praxis-Entscheidung)",
        "instruction": (
            "Format 1 — Geräte-Duell A vs. B: Pit two concrete household approaches or appliance classes "
            "head-to-head using real physical numbers from the page (e.g. Kompressor-Luftentfeuchter vs. "
            "Wärmepumpentrockner, or Infrarotpanel vs. Heizlüfter) and give a clear decision boundary."
        ),
    },
    {
        "index": 2,
        "name": "Datenblatt-Irrtum & Labor-Falle",
        "instruction": (
            "Format 2 — Datenblatt-Irrtum: Expose the gap between optimistic manufacturer lab test conditions "
            "(e.g. 30 °C / 80 % r.F. or ideal insulation) and real DACH winter apartment/cellar conditions, "
            "backed by exact numbers from the dossier."
        ),
    },
    {
        "index": 3,
        "name": "30-Sekunden-Messprotokoll & Richtwerte",
        "instruction": (
            "Format 3 — 30-Sekunden-Messprotokoll: Deliver crisp, save-worthy German engineering corridors "
            "(exact % r.F., °C, W/m², dB(A), or L/Tag sizing threshold) plus how to check verified models "
            "on the page's Schnell-Check."
        ),
    },
]

# 8 Distinct Visual Archetypes so consecutive Shorts NEVER share the same camera shot
VISUAL_ARCHETYPES = [
    (
        "wattmeter_macro",
        "Close-up macro shot of a digital plug-in electricity power meter (Strommessgerät) plugged into a European Type-F Schuko wall outlet, crisp backlit LCD showing fluctuating Watt numbers, warm indoor lamp bokeh, slow dolly-in, 50mm cinema lens, photorealistic documentary, no human faces, no overlaid graphic text.",
    ),
    (
        "appliance_duel",
        "Clean split-perspective documentary shot inside a bright European utility laundry room: a compact white compressor dehumidifier beside a modern heat-pump dryer drum with folded cotton towels, soft natural morning sidelight, smooth lateral camera slider pan, 35mm cinema lens, no human faces, no text.",
    ),
    (
        "datasheet_caliper",
        "Overhead editorial studio shot on an oak desk: a brushed-aluminum appliance rating plate and technical energy efficiency chart under a glass inspection loupe next to a digital pocket calculator, dramatic warm desk lamp rim light, slow crane push-in, photorealistic, no human faces, no readable words.",
    ),
    (
        "hygrometer_condensation",
        "Macro documentary shot of a sleek digital thermo-hygrometer standing on a stone windowsill next to subtle morning condensation droplets on glass, crisp focus rack from water droplets to the hygrometer sensor housing, cool winter daylight, 85mm macro lens, no human faces, no overlaid text.",
    ),
    (
        "smart_thermostat_dial",
        "Close-up tracking shot of a modern digital programmable radiator thermostat valve mounted on a European panel radiator in a cozy timber-floored apartment, subtle warm convection light, shallow depth of field, smooth slow orbit, photorealistic commercial documentary, no human faces.",
    ),
    (
        "infrared_panel_room",
        "Architectural medium-close shot of a minimalist flat white infrared heating panel on a clean plastered European living-room wall beside an indoor plant and armchair, soft golden winter afternoon sunlight streaming across parquet floor, gentle dolly push, 35mm lens, no human faces.",
    ),
    (
        "cellar_drying_rack",
        "Atmospheric documentary shot of damp winter laundry hanging neatly on a metal drying rack in a cool European basement room while a compact air dehumidifier runs quietly beside it with gentle airflow indicator light, slow tracking camera movement, crisp realistic lighting, no human faces.",
    ),
    (
        "copper_pipe_insulation",
        "Detailed engineering close-up of insulated domestic heating pipes, brass valve fittings, and an analog pressure/temperature gauge in a tidy modern German household utility room, soft key light, smooth slow vertical tilt, documentary cinematography, no human faces.",
    ),
]

AUTHORITY_DOMAIN_LABELS = {
    "umweltbundesamt.de": "Umweltbundesamt (UBA)",
    "verbraucherzentrale.de": "Verbraucherzentrale",
    "destatis.de": "Statistisches Bundesamt",
    "eprel.ec.europa.eu": "EU-Datenbank EPREL",
    "bafa.de": "BAFA",
    "test.de": "Stiftung Warentest",
    "din.de": "DIN-Normung",
    "dwd.de": "Deutscher Wetterdienst",
    "danfoss.com": "Danfoss-Datenblatt",
    "bosch-home.com": "Bosch-Produktdatenblatt",
    "meaco.com": "Meaco-Prüfdatenblatt",
    "trotec.de": "Trotec-Technikdatenblatt",
}

ALLOWED_UPPER_ACRONYMS = {
    "DIN", "UBA", "BAFA", "EPREL", "EU", "DE", "AT", "CH", "DACH",
    "LED", "BTU", "COP", "SCOP", "SEER", "EAN", "HEPA", "CO2", "UV",
    "AC", "DC", "WC", "PKW", "TV", "PC", "WLAN", "DECT", "IP", "PDF",
}

CLICKBAIT_REPLACEMENTS = [
    (re.compile(r"\bSCHOCKIEREND(?:E|ER|ES|EN)?\b", re.I), "Messbar"),
    (re.compile(r"\bUNGLAUBLICH(?:E|ER|ES|EN)?\b", re.I), "Deutlich"),
    (re.compile(r"\bGEHEIMTRICK\b", re.I), "Praxis-Richtwert"),
    (re.compile(r"\bSOFORT REICH\b", re.I), "Kosten senken"),
]


def normalize_german_typography(text: str) -> str:
    raw = str(text or "").strip()
    if not raw:
        return ""
    protected: list[str] = []

    def _stash(match: re.Match) -> str:
        protected.append(match.group(0))
        return f"__URL_TOKEN_{len(protected) - 1}__"

    working = re.sub(r"https?://\S+|#[A-Za-z0-9_ÄÖÜäöüß]+", _stash, raw)
    for pattern, repl in CLICKBAIT_REPLACEMENTS:
        working = pattern.sub(repl, working)

    working = re.sub(
        r"\b(\d{1,3})\.(\d{1,2})(?=\s*(?:€|%|°C|kWh|Wh|W\b|ct\b|Rp\b|L\b|l\b|Liter|m²|qm|dB|Std|h\b|Min))",
        r"\1,\2",
        working,
    )
    working = re.sub(r"(\d)(°C|%|kWh\b|ct/kWh\b|Rp\./kWh\b|€)", r"\1 \2", working)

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
        "📐 Alle Richtwerte, Prüfbedingungen & geprüften Geräte-Vergleiche "
        "zum Nachlesen findest du direkt im Fachratgeber:\n"
        f"👉 {target_url}\n\n"
        "Mehr unabhängige Rechner & Haushalts-Checks: https://getecoback.com"
    )


def load_history() -> dict:
    if not HISTORY_PATH.exists():
        return {"published_urls": [], "records": []}
    try:
        raw = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {"published_urls": [], "records": []}

    if isinstance(raw, dict):
        pub_urls = [normalize_url(u) for u in (raw.get("published_urls") or []) if isinstance(u, str) and u.strip()]
        records = [r for r in (raw.get("records") or []) if isinstance(r, dict)]
        if not pub_urls and records:
            pub_urls = [normalize_url(r.get("guide_url") or "") for r in records if r.get("guide_url")]
        return {"published_urls": pub_urls, "records": records}
    return {"published_urls": [], "records": []}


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
        return False
    parts = [p for p in rel_path.split("/") if p]
    if not parts:
        return False
    first_seg = parts[0].lower()
    if first_seg in FOREIGN_OR_INTERNAL_DIRS:
        return False
    stem = Path(parts[-1]).stem.lower()
    if stem in EXCLUDED_SLUGS or any(seg.lower() in EXCLUDED_SLUGS for seg in parts[:-1]):
        return False
    if ARCHIVED_PATH_RE.search(rel_path):
        return False
    allowed_shape = first_seg in {"guide", "rechner", "tools", "kategorie"} or (
        len(parts) == 1 and parts[0].endswith(".html")
    )
    if not allowed_shape:
        return False

    if html_content is not None:
        if re.search(r'http-equiv=["\']refresh["\']', html_content, re.I):
            return False
        if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+content=["\'][^"\']*noindex', html_content, re.I):
            return False
        if "<h1" not in html_content.lower():
            return False
        lang_match = re.search(r'<html\b[^>]*\blang=["\']([^"\']+)["\']', html_content, re.I)
        if lang_match and not lang_match.group(1).lower().startswith("de"):
            return False
    return True


def _commercial_tier_score(url: str, html_text: str = "", month: int | None = None) -> tuple[int, int, str]:
    """Rank high-converting money pages (Amazon.de /dp/ASIN Schnell-Checks + live calculators) FIRST."""
    now_month = month if month is not None else datetime.now(timezone.utc).month
    is_winter = now_month in {10, 11, 12, 1, 2, 3}
    summer_only = bool(re.search(r"btu|klima|hitze|kuehl|kühl|sommer", url, re.I))

    has_dp = bool(re.search(r'amazon\.de/(?:[^"\'>]+/)?dp/[A-Z0-9]{10}', html_text, re.I))
    has_schnellcheck = "schnellcheck" in html_text.lower()
    has_calc = bool(
        re.search(r'type=["\'](?:number|range)["\']|inputmode=["\'](?:decimal|numeric)["\']', html_text, re.I)
    )

    points = 0
    if has_dp or has_schnellcheck:
        points += 5
    if has_calc:
        points += 4
    if is_winter:
        if WINTER_HIGH_INTENT_RE.search(url) and not summer_only:
            points += 5
        elif WINTER_PRIORITY_RE.search(url) and not summer_only:
            points += 2
        elif summer_only:
            points -= 6
    else:
        if SUMMER_PRIORITY_RE.search(url):
            points += 4

    # Higher points sort first (negated), then calculator/guide preference
    return (-points, 0 if has_dp else 1, url)


def discover_landing_urls() -> list[str]:
    scored: list[tuple[tuple[int, int, str], str]] = []
    site_root = _resolve_local_site_root()

    if site_root is not None:
        sitemap_urls: set[str] = set()
        local_sitemap = site_root / "sitemap.xml"
        if local_sitemap.is_file():
            try:
                root = ET.fromstring(local_sitemap.read_text(encoding="utf-8", errors="ignore"))
                for elem in root.iter():
                    if elem.tag.endswith("loc") and elem.text:
                        sitemap_urls.add(normalize_url(elem.text.strip()))
            except Exception:
                pass

        for html_file in sorted(site_root.rglob("*.html")):
            rel = html_file.relative_to(site_root).as_posix()
            url = normalize_url(f"{BASE_URL}/{rel}")
            try:
                html_text = html_file.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if not is_valid_landing_url(url, html_text):
                continue
            if sitemap_urls and url not in sitemap_urls:
                continue
            scored.append((_commercial_tier_score(url, html_text), url))

    scored.sort(key=lambda item: item[0])
    unique = list(dict.fromkeys(u for _, u in scored))
    return unique or [f"{BASE_URL}/waeschetrockner-oder-luftentfeuchter.html"]


def pick_next_production_plan(history: dict, candidates: list[str] | None = None) -> dict:
    """Select next high-intent URL while strictly rotating Format Angle, Voice, Visual Archetype & Musical Score."""
    all_candidates = candidates if candidates is not None else discover_landing_urls()
    records = [r for r in (history.get("records") or []) if isinstance(r, dict)]
    pub_urls = [normalize_url(r.get("guide_url") or "") for r in records if r.get("guide_url")]
    if not pub_urls:
        pub_urls = [normalize_url(u) for u in (history.get("published_urls") or []) if u]

    pub_counts: dict[str, int] = {}
    last_pos: dict[str, int] = {}
    for pos, u in enumerate(pub_urls):
        pub_counts[u] = pub_counts.get(u, 0) + 1
        last_pos[u] = pos

    recent_12 = set(pub_urls[-12:]) if pub_urls else set()
    eligible = [u for u in all_candidates if u not in recent_12] if len(all_candidates) > 12 else list(all_candidates)
    if not eligible:
        eligible = list(all_candidates)

    cand_rank = {u: idx for idx, u in enumerate(all_candidates)}
    eligible.sort(
        key=lambda u: (
            pub_counts.get(u, 0),
            cand_rank.get(u, 99999),
            last_pos.get(u, -1),
        )
    )
    chosen_url = eligible[0]

    # Global rotation guarantees consecutive Shorts NEVER lock onto Angle 0!
    seq = len(records)
    last_angle = records[-1].get("angle_index") if records else None
    angle_index = (seq + 1) % len(ANGLES)
    if last_angle is not None and angle_index == int(last_angle):
        angle_index = (angle_index + 1) % len(ANGLES)

    # Rotate neural German voice so consecutive Shorts never share the exact same narrator
    last_voice = records[-1].get("voice") if records else None
    voice_index = seq % len(VOICE_POOL)
    if last_voice and VOICE_POOL[voice_index] == last_voice:
        voice_index = (voice_index + 1) % len(VOICE_POOL)

    # Rotate visual archetype so consecutive Shorts never share the same Veo opening shot
    used_recent_archetypes = {r.get("visual_archetype") for r in records[-3:] if r.get("visual_archetype")}
    arch_index = seq % len(VISUAL_ARCHETYPES)
    for offset in range(len(VISUAL_ARCHETYPES)):
        cand_idx = (arch_index + offset) % len(VISUAL_ARCHETYPES)
        if VISUAL_ARCHETYPES[cand_idx][0] not in used_recent_archetypes:
            arch_index = cand_idx
            break

    recent_titles = [str(r.get("title") or "").strip() for r in records[-8:] if r.get("title")]

    return {
        "target_url": chosen_url,
        "pub_count": pub_counts.get(chosen_url, 0),
        "angle_index": angle_index,
        "voice_index": voice_index,
        "score_index": seq % 4,
        "visual_archetype_id": VISUAL_ARCHETYPES[arch_index][0],
        "visual_archetype_prompt": VISUAL_ARCHETYPES[arch_index][1],
        "recent_titles": recent_titles,
    }


def _find_local_html_for_url(url: str) -> Path | None:
    site_root = _resolve_local_site_root()
    rel_path = urlparse(normalize_url(url)).path.lstrip("/") or "index.html"
    if rel_path.endswith("/"):
        rel_path += "index.html"
    candidates: list[Path] = []
    if site_root is not None:
        candidates.extend([site_root / rel_path, site_root / f"{rel_path}.html", site_root / rel_path / "index.html"])
    for c in candidates:
        if c.is_file():
            return c
    return None


def extract_page_dossier(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else "EcoBack Fachratgeber"
    meta_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
    meta_desc = str(meta_tag["content"]).strip() if (meta_tag and meta_tag.get("content")) else ""

    has_calculator = bool(
        soup.find("input", attrs={"type": re.compile(r"^(?:number|range)$", re.I)})
        or soup.find("input", attrs={"inputmode": re.compile(r"decimal|numeric", re.I)})
    )
    has_schnellcheck = bool(soup.select(".schnellcheck, .schnellcheck-card"))

    faqs: list[str] = []
    for script_tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw_ld = (script_tag.string or script_tag.get_text() or "").strip()
        if not raw_ld:
            continue
        try:
            parsed_ld = json.loads(raw_ld)
            nodes = parsed_ld if isinstance(parsed_ld, list) else (parsed_ld.get("@graph", [parsed_ld]) if isinstance(parsed_ld, dict) else [])
            for node in nodes:
                if isinstance(node, dict) and node.get("@type") == "FAQPage":
                    for ent in node.get("mainEntity", [])[:4]:
                        q = re.sub(r"\s+", " ", str(ent.get("name") or "")).strip()
                        a = re.sub(r"<[^>]+>", " ", str((ent.get("acceptedAnswer") or {}).get("text") or ""))
                        a = re.sub(r"\s+", " ", a).strip()
                        if q and a:
                            faqs.append(f"F: {q} -> A: {a[:220]}")
        except Exception:
            continue

    cited_authorities: list[str] = []
    for link in soup.find_all("a", href=True):
        href = str(link["href"]).strip().lower()
        if href.startswith("https://"):
            host = urlparse(href).hostname or ""
            for dom_suffix, label in AUTHORITY_DOMAIN_LABELS.items():
                if (host == dom_suffix or host.endswith("." + dom_suffix)) and label not in cited_authorities:
                    cited_authorities.append(label)

    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()
    container = soup.find("main") or soup.find("article") or soup.body or soup

    structured_specs: list[str] = []
    for card in container.select(".schnellcheck-card")[:4]:
        txt = re.sub(r"\s+", " ", card.get_text(" ", strip=True))
        txt = re.sub(r"Bei Amazon\.de prüfen.*", "", txt, flags=re.I).strip()
        if txt:
            structured_specs.append(f"Schnell-Check Modell: {txt[:190]}")

    for table in container.find_all("table")[:3]:
        for tr in table.find_all("tr")[:5]:
            cells = [re.sub(r"\s+", " ", c.get_text(" ", strip=True)) for c in tr.find_all(["th", "td"])[:5]]
            cells = [c for c in cells if c and "amazon" not in c.lower()]
            if len(cells) >= 2:
                structured_specs.append(" | ".join(cells)[:180])
                if len(structured_specs) >= 12:
                    break

    paragraphs = [re.sub(r"\s+", " ", p.get_text(" ", strip=True)) for p in container.find_all(["h1", "h2", "h3", "p", "li"])]
    core_text = " ".join(p for p in paragraphs if len(p) >= 15)[:3600]

    return {
        "title": title,
        "meta_desc": meta_desc,
        "has_calculator": has_calculator,
        "has_schnellcheck": has_schnellcheck,
        "cited_authorities": cited_authorities[:6],
        "structured_specs": structured_specs[:12],
        "faqs": faqs[:4],
        "core_text": core_text,
    }


def fetch_page_dossier(url: str) -> dict:
    local_file = _find_local_html_for_url(url)
    if local_file is not None:
        return extract_page_dossier(local_file.read_text(encoding="utf-8", errors="ignore"))
    resp = requests.get(url, headers=HTTP_HEADERS, timeout=25)
    resp.raise_for_status()
    return extract_page_dossier(resp.text)


def generate_script_and_metadata(
    plan: dict,
    dossier: dict,
    qa_retry_feedback: str = "",
) -> dict:
    target_url = plan["target_url"]
    angle = ANGLES[plan["angle_index"] % len(ANGLES)]
    recent_titles = plan.get("recent_titles") or []
    visual_seed = plan["visual_archetype_prompt"]

    evidence_lines: list[str] = []
    if dossier.get("cited_authorities"):
        evidence_lines.append("CITED AUTHORITIES: " + ", ".join(dossier["cited_authorities"]))
    if dossier.get("structured_specs"):
        evidence_lines.append("PAGE SPECS & SCHNELL-CHECK DATA:\n  - " + "\n  - ".join(dossier["structured_specs"]))
    if dossier.get("faqs"):
        evidence_lines.append("PAGE FAQs:\n  - " + "\n  - ".join(dossier["faqs"]))

    anti_dup_block = ""
    if recent_titles:
        anti_dup_block = (
            "RECENTLY PUBLISHED TITLES ON THIS CHANNEL (YOUR NEW TITLE & OPENING HOOK MUST BE COMPLETELY DISTINCT):\n"
            + "\n".join(f"  - {t}" for t in recent_titles)
        )

    retry_block = f"\nPREVIOUS QA CRITIC REJECTION TO FIX IMMEDIATELY:\n{qa_retry_feedback}\n" if qa_retry_feedback else ""

    prompt = f"""
You are the executive producer of a high-retention 32-second German science & consumer-protection YouTube Shorts series (ARD Quarks / Marktcheck standard) for getecoback.com.

SOURCE LANDING PAGE DOSSIER (100% FACTUAL GROUNDING — DO NOT INVENT NUMBERS):
- URL: {target_url}
- Title: {dossier['title']}
- Meta: {dossier['meta_desc']}
- Live Interactive Calculator on Page: {"Yes" if dossier.get("has_calculator") else "No"}
- Verified Schnell-Check Device Comparison on Page: {"Yes" if dossier.get("has_schnellcheck") else "No"}
{chr(10).join(evidence_lines)}
- Core Text: {dossier['core_text']}

MANDATORY SHOW FORMAT FOR THIS EPISODE:
{angle['instruction']}

{anti_dup_block}
{retry_block}

32-SECOND 6-BEAT SPOKEN GERMAN SCRIPT ARCHITECTURE (CRITICAL FOR WATCH TIME & RETENTION):
Write EXACTLY 6 crisp spoken High German sentences ("beats"), each 10–15 words (max 105 characters per beat, ~68–88 words total so the neural narrator speaks for ~30–36 seconds). Write numbers and units with digits (e.g. "250 W", "0,70 €", "35 ct/kWh", "18 %") so on-screen captions highlight them in gold:
- Beat 1 (Scene 1 Hook, ~0–5s): Immediate counter-intuitive contrast question or concrete Euro/Watt shock in the first 3 words.
- Beat 2 (Scene 2 Problem/Trap, ~5–10s): Explain the typical household misconception or brochure lab test trap.
- Beat 3 (Scene 2 Verified Math, ~10–15s): Give the exact physical comparison or Euro/kWh calculation with German decimal commas.
- Beat 4 (Scene 3 Live Tool Demo A, ~15–21s): Narrate what viewers see right now in the live getecoback.com calculator / parameter check on screen.
- Beat 5 (Scene 3 Live Tool Demo B, ~21–27s): Point out the side-by-side device comparison / sizing threshold shown on the page.
- Beat 6 (Scene 4 30s Rule & CTA, ~27–33s): State one crisp 30-second household rule and invite viewers to test their own room & tariff at getecoback punkt com.

Return ONLY valid JSON with these exact keys:
- "title": Distinct German YouTube Short title matching the format, ending with "#Shorts" (max 90 chars, German comma decimals).
- "hook_headline": Short punchy 5–9 word top banner headline for Scene 1 (e.g. "250 W vs. 2.000 W: Wer frisst im Winter mehr Strom?").
- "card_heading": Title for Scene 2 Split Infographic (max 52 chars).
- "card_left_label": Uppercase badge for Top Red/Rose Trap Box (max 28 chars, e.g. "HERSTELLER-LABOR (30 °C)").
- "card_left_value": Big bold number/metric for Trap Box (max 26 chars, e.g. "20,0 L/Tag Prospektwert").
- "card_left_sub": 1-sentence explanation for Trap Box (max 95 chars).
- "card_right_label": Uppercase badge for Bottom Emerald Verified Box (max 30 chars, e.g. "REALER KELLER / WOHNUNG").
- "card_right_value": Big bold verified number/Euro math (max 26 chars, e.g. "0,70 € je Trocknung (2 kWh)").
- "card_right_sub": 1-sentence transparent math assumption (max 95 chars).
- "authority_note": Short source line (e.g. "Basis: Verbraucherzentrale & Herstellerdaten · getecoback.com").
- "ui_demo_heading": 5–9 word header above the Scene 3 live browser recording.
- "takeaway_headline": 4–8 word title for Scene 4 summary card.
- "takeaway_bullets": Array of EXACTLY 3 concise German takeaway rules (each 7–11 words, with concrete numbers/units).
- "beats": Array of EXACTLY 6 spoken German sentences (10–15 words each, max 105 chars per sentence, digits + units, zero clickbait caps).
- "veo_prompt": Photorealistic silent 9:16 cinematography prompt based on this mandatory visual archetype (do NOT include speech, voiceover, or overlaid text): "{visual_seed}"
- "description": Rich German YouTube description summarizing the physical math + direct link {target_url} and {BASE_URL}.
- "tags": Array of 10 precise German DACH tags including "Shorts".
- "pinned_comment": Helpful 2-sentence engineering note containing {target_url}.
"""

    last_err = None
    for loc, model_name in TEXT_MODELS:
        try:
            client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.6,
                    response_mime_type="application/json",
                ),
            )
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip(), flags=re.DOTALL).strip()
            data = json.loads(raw)

            beats = [normalize_german_typography(str(b)) for b in (data.get("beats") or []) if str(b).strip()]
            if len(beats) != 6:
                raise ValueError(f"Expected 6 beats, got {len(beats)}")
            total_words = sum(len(b.split()) for b in beats)
            if total_words < 50:
                raise ValueError(f"Script too short ({total_words} words < 50); rejecting to guarantee >=28s Short")
            if total_words > 120:
                raise ValueError(f"Script too verbose ({total_words} words > 120); rejecting to keep brisk 30-42s Short")
            data["beats"] = beats

            for key in (
                "hook_headline", "card_heading", "card_left_label", "card_left_value",
                "card_left_sub", "card_right_label", "card_right_value", "card_right_sub",
                "authority_note", "ui_demo_heading", "takeaway_headline",
            ):
                data[key] = normalize_german_typography(str(data.get(key) or ""))

            bullets = [normalize_german_typography(str(x)) for x in (data.get("takeaway_bullets") or []) if str(x).strip()]
            if len(bullets) >= 3:
                data["takeaway_bullets"] = bullets[:3]

            title = normalize_german_typography(str(data.get("title") or "EcoBack Praxis-Check"))
            if "#shorts" not in title.lower():
                title = f"{title[:86].rstrip()} #Shorts"
            data["title"] = title[:95]

            desc = normalize_german_typography(str(data.get("description") or ""))
            if target_url not in desc:
                desc = f"{desc}\n\n📐 Kostenloser Online-Rechner & Fachratgeber:\n{target_url}\n{BASE_URL}".strip()
            data["description"] = desc

            pinned = normalize_german_typography(str(data.get("pinned_comment") or ""))
            if not pinned or target_url not in pinned:
                pinned = default_pinned_comment(target_url, has_calculator=bool(dossier.get("has_calculator")))
            data["pinned_comment"] = pinned

            veo_p = str(data.get("veo_prompt") or visual_seed).strip()
            veo_p += " Silent photorealistic 9:16 vertical cinematography, natural European lighting, no human faces, no on-screen text."
            data["veo_prompt"] = veo_p
            data["format_name"] = angle["name"]
            data["guide_url"] = target_url
            return data
        except Exception as exc:
            print(f"Script generation attempt failed ({model_name} @ {loc}): {exc}")
            last_err = exc
    raise RuntimeError(f"All text models failed: {last_err}")


def generate_silent_veo_hook(veo_prompt: str, out_path: Path) -> bool:
    """Generate pure visual 9:16 B-roll for Scene 1 (`generate_audio=False` so Veo never mumbles speech)."""
    for loc, model_name in VIDEO_MODELS:
        try:
            print(f"Generating Scene 1 silent Veo 9:16 hook with {model_name} ({loc})...")
            video_client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            try:
                operation = video_client.models.generate_videos(
                    model=model_name,
                    prompt=veo_prompt,
                    config=types.GenerateVideosConfig(
                        aspect_ratio="9:16",
                        number_of_videos=1,
                        duration_seconds=6,
                        generate_audio=False,
                    ),
                )
            except Exception:
                operation = video_client.models.generate_videos(
                    model=model_name,
                    prompt=veo_prompt,
                    config=types.GenerateVideosConfig(
                        aspect_ratio="9:16",
                        number_of_videos=1,
                        duration_seconds=8,
                    ),
                )

            while not operation.done:
                print("Waiting 12s for Veo Scene 1 hook...")
                time.sleep(12)
                operation = video_client.operations.get(operation)

            if getattr(operation, "error", None):
                raise RuntimeError(f"Veo error: {operation.error}")

            result = getattr(operation, "result", None) or getattr(operation, "response", None)
            vids = getattr(result, "generated_videos", None) or []
            if not vids or not getattr(vids[0].video, "video_bytes", None):
                raise RuntimeError("Empty Veo video_bytes")

            out_path.write_bytes(vids[0].video.video_bytes)
            print(f"Scene 1 Veo hook saved ({out_path.stat().st_size} bytes).")
            return True
        except Exception as exc:
            print(f"Veo model {model_name} ({loc}) failed: {exc}")
    return False


def build_youtube_credentials() -> Credentials:
    creds = Credentials(
        token=None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"].strip(),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=os.environ["YOUTUBE_CLIENT_ID"].strip(),
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"].strip(),
        scopes=None,
    )
    creds.refresh(Request())
    return creds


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
        _, response = request.next_chunk()
    vid = response["id"]
    return vid, f"https://www.youtube.com/shorts/{vid}"


def post_guide_comment(youtube, video_id: str, target_url: str, pinned_comment: str, has_calculator: bool) -> str | None:
    if os.environ.get("ENABLE_AUTO_COMMENT", "true").strip().lower() in {"0", "false", "no", "off"}:
        return None
    time.sleep(6)
    try:
        resp = (
            youtube.commentThreads()
            .insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {"textOriginal": (pinned_comment or default_pinned_comment(target_url, has_calculator))[:9500]}
                        },
                    }
                },
            )
            .execute()
        )
        return resp.get("id")
    except Exception as exc:
        print(f"Auto-comment skipped (non-fatal): {exc}")
        return None


def produce_and_verify_one_short(
    history: dict,
    candidates: list[str],
    qa_artifact_dir: Path,
    *,
    dry_run: bool = False,
    offline_demo_meta: dict | None = None,
) -> tuple[Path, dict, dict, dict]:
    """Produce 1 complete 30-36s 4-scene Short and enforce all 6 Pre-Publish QA Gates (with up to 2 auto-repairs)."""
    plan = pick_next_production_plan(history, candidates)
    dossier = fetch_page_dossier(plan["target_url"])
    print(
        f"Selected Money-Page Target: {plan['target_url']}\n"
        f"  Format #{plan['angle_index']}: {ANGLES[plan['angle_index']]['name']}\n"
        f"  Voice: {VOICE_POOL[plan['voice_index']]} | Visual Archetype: {plan['visual_archetype_id']}"
    )

    qa_artifact_dir.mkdir(parents=True, exist_ok=True)
    feedback = ""
    last_qa: dict = {}

    for attempt in range(1, 3):
        print(f"\n--- Production & 6-Gate QA Attempt {attempt}/2 ---")
        if offline_demo_meta is not None:
            meta = dict(offline_demo_meta)
            meta.setdefault("format_name", ANGLES[plan["angle_index"]]["name"])
            meta.setdefault("guide_url", plan["target_url"])
        else:
            meta = generate_script_and_metadata(plan, dossier, qa_retry_feedback=feedback)

        meta["angle_index"] = plan["angle_index"]
        meta["voice"] = VOICE_POOL[plan["voice_index"]]
        meta["visual_archetype"] = plan["visual_archetype_id"]

        work_dir = Path(tempfile.mkdtemp(prefix=f"ecoback_short_try{attempt}_"))
        try:
            raw_veo = work_dir / "raw_veo.mp4"
            has_veo = False
            if offline_demo_meta is None:
                has_veo = generate_silent_veo_hook(meta["veo_prompt"], raw_veo)

            final_mp4 = qa_artifact_dir / "final_short.mp4"
            render_info = render_hybrid_short(
                meta=meta,
                target_url=plan["target_url"],
                angle_index=plan["angle_index"],
                voice_index=plan["voice_index"],
                score_index=plan["score_index"],
                work_dir=work_dir,
                final_mp4=final_mp4,
                raw_veo_mp4=raw_veo if has_veo else None,
            )

            qa_report = verify_video_ready_for_publish(
                video_path=final_mp4,
                meta=meta,
                history=history,
                out_dir=qa_artifact_dir,
                scene_boundaries=render_info["scene_boundaries"],
                enable_gemini_critic=(offline_demo_meta is None),
                project_id=PROJECT_ID,
            )
            last_qa = qa_report
            print(
                f"QA Gate Verdict (Attempt {attempt}): passed={qa_report['passed']} | "
                f"duration={qa_report['duration_sec']}s | score={qa_report['overall_qa_score']}/10 | "
                f"issues={qa_report['blocking_issues']}"
            )
            if qa_report["passed"]:
                return final_mp4, meta, plan, qa_report

            feedback = "; ".join(qa_report.get("blocking_issues") or ["Improve visual clarity and script length"])
            # Rotate voice & visual archetype on retry
            plan["voice_index"] = (plan["voice_index"] + 1) % len(VOICE_POOL)
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    raise RuntimeError(
        f"PRE-PUBLISH QA GATE BLOCKED UPLOAD after 2 attempts! Refusing to publish sub-standard video. "
        f"Issues: {last_qa.get('blocking_issues')}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="EcoBack 30-36s 4-Scene Hybrid YouTube Shorts Producer with 6-Gate QA")
    parser.add_argument("--dry-run", action="store_true", help="Render and run all QA gates without uploading to YouTube")
    parser.add_argument("--offline-sample", action="store_true", help="Render local sample using deterministic script without Vertex API")
    parser.add_argument("--qa-dir", type=Path, default=Path(os.environ.get("QA_ARTIFACT_DIR", "/tmp/ecoback-short-qa")))
    args = parser.parse_args()

    dry_run = args.dry_run or os.environ.get("DRY_RUN", "").strip() in {"1", "true"}
    batch_count = max(1, min(2, int(os.environ.get("BATCH_COUNT", "1") or "1")))
    candidates = discover_landing_urls()
    history = load_history()

    offline_meta = None
    if args.offline_sample:
        offline_meta = {
            "title": "Smarte Heizkörperthermostate: 30 % Werbung vs. echte Ersparnis #Shorts",
            "hook_headline": "30 % Heizkosten sparen mit Smart-Thermostaten — stimmt die Rechnung?",
            "card_heading": "Werbewert vs. reale Mietwohnung im Winter",
            "card_left_label": "HERSTELLER-WERBUNG (IDEALFALL)",
            "card_left_value": "Bis zu 30 % Ersparnis",
            "card_left_sub": "Gilt nur bei vorher dauerhaft offenen Ventilen ohne Nachtabsenkung.",
            "card_right_label": "REALER ALLTAG (GUTER HEIZER)",
            "card_right_value": "5–12 % = ca. 70–140 €/Jahr",
            "card_right_sub": "Bei 1.200 € Heizkosten amortisieren sich 3 Ventile oft nach 1–2 Wintern.",
            "authority_note": "Prüfdaten: Fritz!DECT 302, Bosch II & Danfoss M30 × 1,5 · getecoback.com",
            "ui_demo_heading": "Eigenes Ventil & Amortisation live im Online-Rechner prüfen",
            "takeaway_headline": "Der 30-Sekunden-Check vor dem Thermostat-Kauf",
            "takeaway_bullets": [
                "Erst Ventilgewinde prüfen: M30 × 1,5 passt meist ohne Adapter.",
                "Bei Fritz!Box spart DECT-ULE eine zusätzliche Smart-Home-Bridge.",
                "Amortisation mit eigenen Heizkosten im Online-Rechner gegenprüfen.",
            ],
            "beats": [
                "Smarte Heizkörperthermostate versprechen bis zu 30 % weniger Heizkosten — doch wann rechnet sich der Umbau wirklich?",
                "Der hohe Werbewert gilt nur, wenn Heizkörper bisher Tag und Nacht ungebremst durchliefen.",
                "Wer ohnehin mitdenkt, spart realistisch 5 bis 12 %, also rund 95 € pro Winter.",
                "Im kostenlosen Amortisations-Rechner auf getecoback punkt com trägst du deine Heizkosten und Heizkörperanzahl direkt ein.",
                "Darunter zeigt der Schnell-Check sofort, ob M30-Ventile wie Fritz!DECT 302 ohne Bridge passen.",
                "Prüfe dein Ventil und deine echte Ersparnis in 30 Sekunden kostenlos auf getecoback punkt com.",
            ],
            "description": "Smarte Heizkörperthermostate: Ventil prüfen & echte Amortisation berechnen: https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
            "tags": ["Smarte Thermostate", "Heizkosten sparen", "Heizkörperthermostat", "Fritz DECT 302", "Energiesparen", "Shorts"],
            "pinned_comment": "📐 Direkt zum kostenlosen Ventil- & Amortisations-Rechner: https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
        }

    creds = None if dry_run else build_youtube_credentials()

    for idx in range(batch_count):
        item_qa_dir = args.qa_dir / f"short_{idx + 1}"
        final_mp4, meta, plan, qa_report = produce_and_verify_one_short(
            history=history,
            candidates=candidates,
            qa_artifact_dir=item_qa_dir,
            dry_run=dry_run,
            offline_demo_meta=offline_meta,
        )

        if dry_run:
            print(f"DRY-RUN COMPLETE & ALL QA GATES PASSED: {final_mp4} | Contact sheet: {qa_report['contact_sheet_path']}")
            continue

        youtube = build("youtube", "v3", credentials=creds)
        video_id, youtube_url = upload_to_youtube(youtube, final_mp4, meta)
        comment_id = post_guide_comment(
            youtube=youtube,
            video_id=video_id,
            target_url=plan["target_url"],
            pinned_comment=meta.get("pinned_comment", ""),
            has_calculator=True,
        )

        published_at = datetime.now(timezone.utc).isoformat()
        history.setdefault("published_urls", []).append(plan["target_url"])
        history.setdefault("records", []).append(
            {
                "video_id": video_id,
                "youtube_url": youtube_url,
                "guide_url": plan["target_url"],
                "title": meta["title"],
                "opening_hook": meta["beats"][0],
                "angle_index": plan["angle_index"],
                "format_name": meta.get("format_name"),
                "voice": meta.get("voice"),
                "visual_archetype": plan["visual_archetype_id"],
                "duration_sec": qa_report["duration_sec"],
                "qa_score": qa_report["overall_qa_score"],
                "pipeline_version": PIPELINE_VERSION,
                "comment_id": comment_id,
                "published_at": published_at,
            }
        )
        save_history(history)
        print(f"PUBLISHED VERIFIED 30s+ SHORT: {youtube_url} (duration={qa_report['duration_sec']}s, QA={qa_report['overall_qa_score']}/10)")


if __name__ == "__main__":
    import sys
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    main()
