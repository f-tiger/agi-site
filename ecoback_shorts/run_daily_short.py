import argparse
import json
import os
import re
import shutil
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

from ecoback_shorts.b2b_dealer_hook_rotator import (
    DEFAULT_B2B_SHORTS_CADENCE,
    build_b2b_dealer_short_payload,
    clamp_b2b_shorts_cadence,
    should_run_b2b_dealer_short,
)
from ecoback_shorts.geo_citation_footer import append_geo_citation_to_description
from ecoback_shorts.creative_packs import CREATIVE_PACKS, pick_creative_index
from ecoback_shorts.hybrid_renderer import VOICE_POOL, render_hybrid_short
from ecoback_shorts.partner_spotlight import (
    record_partner_spotlight,
    select_partner_short_payload,
)
from ecoback_shorts.tiktok_api_publisher import (
    has_tiktok_api_credentials,
    publish_tiktok_pack_dir,
    resolve_tiktok_publish_mode,
)
from ecoback_shorts.tiktok_exporter import export_tiktok_bundle
from ecoback_shorts.video_qa import verify_video_ready_for_publish

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
HISTORY_PATH = BASE_DIR / "published_history.json"
METRICS_PATH = REPO_ROOT / "data" / "ecoback-shorts-metrics.json"
VERIFIED_DPP_BRANDS_PATH = (
    REPO_ROOT / "sites" / "getecoback" / "data" / "verified-dpp-brands.json"
)
BASE_URL = "https://getecoback.com"
BIO_GO_URL = "https://getecoback.com/go"
BIO_GO_YOUTUBE_URL = "https://getecoback.com/go-youtube"
PIPELINE_VERSION = "hybrid-retention-loop-v4"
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
    "au", "nl", "en", "it", "fr", "es", "zh", "uk",
    "agents", "widgets", "workbench", "analytics-assets",
    "member-assets", "workbench-assets", "assets", "tools",
    "data", "docs", "src",
}

EXCLUDED_SLUGS = {
    "index", "go", "404", "impressum", "datenschutz", "privacy", "terms",
    "agb", "kontakt", "about", "ueber-uns", "wie-wir-empfehlen",
    "radar-bestaetigt", "for-agents", "mcp", "creator-kit", "daten",
    "widgets", "members", "fuer-betriebe",
}

ARCHIVED_PATH_RE = re.compile(
    r"cbam|eudr|/agents/|poolrein|poolrobot|maehrob|mährob|rasenrobot|"
    r"3d[-_ ]?(?:druck|print)|familienwerkstatt|fuer-betriebe",
    re.I,
)

MOISTURE_VERTICAL_RE = re.compile(
    r"feuchte-entfeuchtung|luftentfeuchter|adsorptionsentfeuchter|meaco|trotec-ttk|comfee-mddf|"
    r"fenstergummi|rollladenkasten|peltier|granulat|taupunkt|kondenswasser|glassvac|kaercher-wv|"
    r"schimmel|keller|waesche|luftfeucht",
    re.I,
)

WINTER_HIGH_INTENT_RE = re.compile(
    r"feuchte-entfeuchtung|waeschetrockner-oder-luftentfeuchter|heizung-\d+-qm|luftentfeuchter|"
    r"adsorptionsentfeuchter|fenstergummi|rollladenkasten|peltier|glassvac|"
    r"heizluefter|smarte-heizkoerperthermostate|infrarotheizung|heizdecke|"
    r"waermedecke|heizkosten|waesche-trocknen|balkonkraftwerk.*speicher|comfee-mddf|meaco",
    re.I,
)

WINTER_PRIORITY_RE = re.compile(
    r"schimmel|luftentfeuchter|waesche|wäsche|heiz|thermostat|taupunkt|kondenswasser|"
    r"keller|luftfeucht|infrarot|waermedecke|wärmedecke|stromtarif|"
    r"stromverbrauch|strommess|rechner|winter|wohnkosten",
    re.I,
)

SUMMER_PRIORITY_RE = re.compile(
    r"klima|hitze|kuehl|kühl|ventilator|sommer|stromtarif|rechner",
    re.I,
)

# Empirical channel winner benchmark (yGdM8JrY268 #1: 628 views; J95lCNpMt7I #2: 385 views):
# High-Euro winter comparison/calculator pages dramatically beat penny-stakes trivia (23-105 views).
HIGH_EURO_DUEL_RE = re.compile(
    r"vergleich|oder-|vs-|heizkosten|waeschetrockner|stromvergleich|stromkosten-rechner|"
    r"koenighaus|meaco-dd8l|meacodry|trotec-ttk|smarte-heizkoerperthermostate|"
    r"infrarotheizung-ratgeber|luftentfeuchter-keller|heizluefter-stromverbrauch|"
    r"adsorptionsentfeuchter-vs-kompressor|balkonkraftwerk.*speicher|comfee-mddf",
    re.I,
)

LOW_PAIN_MICRO_RE = re.compile(
    r"lichterkette|kuehlschrank-abtauen|backofen|wasserkocher|toaster|standby|"
    r"beheizter-waeschestaender|kaffeemaschine|mikrowelle|spuelmaschine|gluehbirne|led-lampe",
    re.I,
)

# Weighted voice rotation favoring empirical top performers (ConradNeural 317 avg & KatjaNeural 213 avg = 75%)
# while strictly alternating every run to satisfy Gate 4 anti-clone checks.
VOICE_WEIGHTED_CYCLE = [0, 1, 0, 1, 2, 1, 0, 3]

ANGLES = [
    {
        "index": 0,
        "name": "Euro-Schock-Check (Winterrechnung)",
        "instruction": (
            "Format 0 — Euro-Schock-Check: Open in the FIRST 3 WORDS with a concrete winter/annual Euro contrast "
            "(never tiny hourly cents when winter/annual € is derivable from the dossier). "
            "Contrast naive expectation vs. real kWh × 37 ct/kWh bill, and end with a crisp 1-vs-2 debate prompt."
        ),
    },
    {
        "index": 1,
        "name": "Praxis-Duell A vs. B (Entscheidung)",
        "instruction": (
            "Format 1 — Praxis-Duell A vs. B: Pit two concrete household options head-to-head in the first 3 words "
            "(e.g. Kompressor vs. Adsorption, Heizlüfter vs. Split-Klima, Infrarot vs. Heizkörper) with exact Euro/kWh "
            "numbers from the dossier, declare the clear winner boundary, and ask viewers to vote 1 or 2 in comments."
        ),
    },
    {
        "index": 2,
        "name": "Mythos vs. Bauphysik (Typischer Mieter-Fehler)",
        "instruction": (
            "Format 2 — Mythos vs. Bauphysik: Attack 1 expensive German tenant myth or optimistic 30 °C brochure lab claim "
            "in the first 3 words (e.g. 'Prospekt-Lüge:', 'Schimmel-Falle bei 14 °C:'), prove the real physics/Euro cost "
            "from the dossier, and trigger a 1-vs-2 opinion vote in comments."
        ),
    },
    {
        "index": 3,
        "name": "Faktencheck-Grenze (Kauf-Stopp-Regel)",
        "instruction": (
            "Format 3 — Faktencheck-Grenze: Open with a sharp 'Nicht kaufen, bevor du diese Zahl kennst:' threshold "
            "(exact € / °C / % r.F. / Watt limit from the dossier), show when an appliance actually pays off vs. wastes money, "
            "and close with a crisp 1-vs-2 comment vote."
        ),
    },
]

# Topic-Semantic Dual-Camera Blueprints:
# Every entry is (archetype_id, shot_a_hook_prompt, shot_b_midpoint_50pct_macro_prompt).
# Guarantees 100% topic-visual match AND ensures YouTube's t=50% auto-thumbnail is a distinct photorealistic macro scene!
TOPIC_VISUAL_DOMAINS: dict[str, list[tuple[str, str, str]]] = {
    "ventilation_mold": [
        (
            "window_tilt_vs_wide_condensation",
            "Medium architectural shot inside a bright German apartment on a frosty winter morning: a white triple-glazed tilt-and-turn window opened wide as crisp cold air mist meets warm indoor light, timber parquet floor, slow camera dolly-in, 35mm cinema lens, no human faces, no text.",
            "Bright natural-light macro shot on a pale limestone German windowsill: glistening morning condensation water droplets on the lower window pane beside a sleek white thermo-hygrometer sensor housing, crisp winter daylight, shallow depth of field, 85mm macro lens, no human faces, no text.",
        ),
        (
            "exterior_corner_thermal_bridge",
            "Clean documentary medium shot of a German Altbau bedroom corner with a tall casement window, sheer linen curtain gently moving in fresh winter air, soft morning sunbeams across light plaster wall, smooth slider pan, no human faces, no text.",
            "Close-up macro architectural shot of an aluminum window frame rubber gasket seal and gleaming chrome locking cam against frosty outdoor garden bokeh, bright crisp daylight, slow focus pull, 50mm macro lens, no human faces, no text.",
        ),
        (
            "bathroom_steam_mirror_vent",
            "Bright modern European tiled bathroom right after a warm shower: gentle steam clearing as a frosted casement window swings open to crisp morning blue sky, clean natural lighting, smooth gimbal push-in, no human faces, no text.",
            "Macro documentary shot of fine water condensation beads on glossy white ceramic bathroom tiles next to a brushed-steel ventilation grille, bright crisp daylight reflections, 85mm macro lens, no human faces, no text.",
        ),
        (
            "cellar_window_masonry_air",
            "Well-lit European basement hobby room with painted white brick walls and a hopper window letting in bright cool daylight, neat wooden storage shelf, smooth tracking camera motion, 35mm documentary lens, no human faces, no text.",
            "Detailed close-up of a compact white humidity sensor module resting on a rustic oak bench beside a cool masonry wall in bright directional sidelight, shallow depth of field, 50mm cinema lens, no human faces, no text.",
        ),
    ],
    "radiator_thermostat": [
        (
            "thermostat_dial_oak_parquet",
            "Medium-close documentary shot of a modern white European panel radiator beneath a sunlit living-room window with warm oak parquet flooring and an indoor Monstera plant, golden winter sunlight, smooth slider tracking, 35mm lens, no human faces, no text.",
            "Crisp sunlit macro close-up of a brushed-metal M30x1.5 radiator valve collar and minimalist white smart thermostat housing mounted on a clean radiator, warm golden sunbeam bokeh, 85mm macro cinema lens, no human faces, no text.",
        ),
        (
            "thermal_curtain_window_sill",
            "Bright European living room in winter: heavy woven sage-gray thermal fabric curtain hanging cleanly beside a tall double-glazed window with snowy garden light outside, gentle camera push-in, 35mm cinema lens, no human faces, no text.",
            "Macro textile & architecture shot: thick multi-layer thermal curtain weave illuminated by bright winter window sidelight above a white radiator convection grille, crisp tactile texture, 50mm lens, no human faces, no text.",
        ),
        (
            "altbau_ribbed_radiator_sun",
            "Architectural medium shot of a classic white cast-iron ribbed radiator in a high-ceilinged German Altbau apartment with herringbone parquet and bright morning window light, smooth lateral pan, 35mm lens, no human faces, no text.",
            "Macro engineering shot of a gleaming brass radiator bleed valve (Entlüftungsventil) and chrome pipe fitting in crisp natural window sidelight, shallow depth of field, 85mm macro lens, no human faces, no text.",
        ),
        (
            "livingroom_heating_zone_sofa",
            "Inviting bright Scandinavian-German apartment living room: wool throw on a light gray sofa near a clean white wall radiator and sunlit window, soft natural winter daylight, gentle dolly push, 35mm lens, no human faces, no text.",
            "Close-up macro shot of warm rising air shimmer above the top slotted convection fins of a white steel panel radiator bathed in low golden afternoon sun, 85mm lens, no human faces, no text.",
        ),
        (
            "copper_heating_manifold_bright",
            "Clean well-lit modern German domestic utility room showing neatly insulated silver-gray heating pipes and red/blue shutoff valves against a white tiled wall, smooth vertical camera tilt, 35mm documentary lens, no human faces, no text.",
            "Crisp macro engineering close-up of brushed brass heating manifold fittings and foam pipe insulation cross-section under bright studio-clean utility lighting, shallow depth of field, 85mm lens, no human faces, no text.",
        ),
        (
            "hallway_door_draft_stopper",
            "Bright European apartment hallway with a solid white wooden door, oak threshold, and natural daylight streaming across clean floorboards, low-angle smooth slider shot, 35mm cinema lens, no human faces, no text.",
            "Macro detail shot of a precision silicone bottom door draft seal brushing smoothly against warm oak parquet flooring in crisp morning sidelight, 85mm macro lens, no human faces, no text.",
        ),
        (
            "bedroom_night_setback_morning",
            "Airy minimalist German bedroom at sunrise: crisp white duvet, pale wood nightstand, and a white radiator under a bright window overlooking frosty rooftops, gentle camera push-in, 35mm lens, no human faces, no text.",
            "Close-up shot of a sleek matte-white radiator valve head and stone windowsill bathed in cool-to-warm sunrise rim light, shallow depth of field, 50mm cinema lens, no human faces, no text.",
        ),
        (
            "homeoffice_desk_radiator_alcove",
            "Bright tidy German home-office alcove next to a tall window: wooden desk, ceramic mug with gentle steam, and a white panel radiator below the sill, natural morning light, smooth gimbal pan, no human faces, no text.",
            "Macro close-up of a precision room temperature sensor puck standing on a natural birch desk surface with sunlit window bokeh behind, 85mm macro lens, no human faces, no text.",
        ),
    ],
    "laundry_dehumidifier": [
        (
            "laundry_rack_dehumidifier_sunlit",
            "Bright European apartment laundry corner: freshly washed cotton shirts and towels neatly hung on a foldable metal drying rack while a compact white air dehumidifier runs quietly beside it, natural morning window light, smooth slider pan, no human faces, no text.",
            "Crisp macro close-up of a dehumidifier's translucent water collection tank showing clear condensed water rippling gently inside, bright daylight bathroom/utility bokeh, 85mm macro lens, no human faces, no text.",
        ),
        (
            "dryer_vs_dehumidifier_utility",
            "Clean split-perspective documentary shot in a bright German utility laundry room: a modern white heat-pump tumble dryer drum with folded white towels beside a compact portable dehumidifier, crisp daylight, 35mm cinema lens, no human faces, no text.",
            "Macro shot of soft folded white cotton bath towels stacked on an oak laundry counter beside top airflow louvers of a running white dehumidifier gently fluttering a small silk ribbon, bright natural light, 50mm lens, no human faces, no text.",
        ),
        (
            "cold_cellar_dehumidifier_check",
            "Well-lit clean German basement room with whitewashed masonry walls, a compact white adsorption/compressor dehumidifier operating on tiled floor with bright daylight from a high cellar window, smooth dolly push, no human faces, no text.",
            "Macro close-up of a clean white air intake filter grille and condensed water droplet falling inside a transparent dehumidifier reservoir under crisp bright lighting, 85mm macro lens, no human faces, no text.",
        ),
        (
            "heated_drying_rack_apartment",
            "Cozy sunlit European apartment room: damp winter laundry neatly arranged on an aluminum drying rack over warm timber floorboards, soft winter sunbeams through sheer curtains, gentle tracking shot, no human faces, no text.",
            "Macro textile shot of damp woven cotton towel fibers drying in bright warm window sidelight with a sleek white compact humidity sensor nearby, shallow depth of field, 85mm lens, no human faces, no text.",
        ),
    ],
    "electric_spot_heating": [
        (
            "infrared_panel_homeoffice_desk",
            "Bright architectural medium shot of a minimalist flat white infrared heating panel mounted beside a clean German home-office wooden desk with indoor plant and warm winter sunlight, smooth dolly push-in, 35mm lens, no human faces, no text.",
            "Crisp close-up of a sleek white plug-in socket thermostat adapter in a European Schuko wall outlet with warm sunlit oak parquet in the background, shallow depth of field, 50mm macro lens, no human faces, no text.",
        ),
        (
            "ceramic_fan_heater_bathroom",
            "Bright modern European bathroom in morning daylight: a compact white ceramic fan heater standing safely on dry floor tiles near folded bath towels, clean editorial lighting, smooth lateral pan, 35mm lens, no human faces, no text.",
            "Macro engineering close-up of fine honeycomb ceramic heating grille louvers and a braided European power cord plugged into a crisp white wall socket in bright sidelight, 85mm lens, no human faces, no text.",
        ),
        (
            "heated_blanket_sofa_winter",
            "Warm sunlit German living room: a soft fleecy stone-beige electric heated throw draped over an armchair next to a frost-rimmed window and wooden side table with tea cup, smooth camera push, 35mm lens, no human faces, no text.",
            "Macro tactile shot of plush woven fleece blanket texture and a neat braided cord connector resting on a sunlit oak armrest, warm natural daylight bokeh, 85mm macro lens, no human faces, no text.",
        ),
        (
            "frost_guard_garage_camper",
            "Bright tidy European campervan / hobby workshop interior in winter daylight: compact finned electric frost-guard convector mounted cleanly near insulated wall paneling, smooth tracking shot, 35mm lens, no human faces, no text.",
            "Macro close-up of clean powder-coated white convector fins and a rotary mechanical thermostat dial (no numbers) illuminated by crisp cool winter daylight, 85mm macro lens, no human faces, no text.",
        ),
    ],
    "power_tariff_water": [
        (
            "schuko_wattmeter_sunlit_kitchen",
            "Bright modern German kitchen counter in natural morning light: an appliance power plug connected through a sleek white energy monitor adapter in a European Schuko wall socket, smooth slider push-in, 35mm cinema lens, no human faces, no text.",
            "Crisp macro close-up of a European Type-F Schuko plug seated firmly into a white energy meter socket adapter on a light plaster wall with warm sunlit kitchen bokeh, 85mm macro lens, no human faces, no text.",
        ),
        (
            "shower_head_warm_water_flow",
            "Bright sunlit modern European glass shower enclosure: crystal-clear aerated water streams flowing from a brushed-chrome water-saving showerhead with gentle warm mist, high-shutter crisp droplets, 50mm cinema lens, no human faces, no text.",
            "Macro high-speed cinematography of sparkling aerated water droplets emerging from clean silicone nozzles of a chrome eco-showerhead in bright natural bathroom daylight, 85mm macro lens, no human faces, no text.",
        ),
        (
            "fridge_kitchen_efficiency_seal",
            "Bright contemporary German kitchen: a stainless-steel refrigerator door opening slightly to reveal neatly organized glass shelves and crisp LED interior illumination, smooth dolly movement, 35mm lens, no human faces, no text.",
            "Macro close-up of a clean magnetic refrigerator door gasket seal and chilled glass carafe droplets inside bright crisp kitchen daylight, shallow depth of field, 85mm macro lens, no human faces, no text.",
        ),
        (
            "modern_household_meter_cabinet",
            "Bright tidy German utility hallway: clean white electrical distribution cabinet with neat row of miniature circuit breaker switches under soft natural daylight, smooth slider pan, 35mm documentary lens, no human faces, no text.",
            "Macro architectural close-up of neatly aligned DIN-rail breaker toggles and a pulsing optical LED indicator light in bright crisp indoor lighting, shallow depth of field, 85mm lens, no human faces, no text.",
        ),
    ],
    "cooling_summer": [
        (
            "split_ac_bright_attic_room",
            "Sun-drenched German attic apartment living room with skylights: a sleek quiet portable split air conditioner indoor unit circulating cool air while sheer curtains sway gently, 35mm cinema lens, no human faces, no text.",
            "Macro close-up of motorized white air louvers on a modern split cooling unit gently directing cool airflow in bright summer daylight, shallow depth of field, 85mm lens, no human faces, no text.",
        ),
        (
            "window_exhaust_seal_daylight",
            "Bright European apartment casement window fitted neatly with a white textile hot-air seal zip around an air-conditioner exhaust duct against sunny blue sky, smooth tracking shot, 35mm lens, no human faces, no text.",
            "Macro detail shot of a clean zippered white window seal fabric and flexible insulated duct coupling in bright natural sunlight, 85mm macro lens, no human faces, no text.",
        ),
        (
            "tower_fan_bedroom_breeze",
            "Airy sunlit European bedroom: a minimalist white column tower fan standing on light oak parquet as linen curtains billow softly in the breeze, smooth dolly push-in, 35mm lens, no human faces, no text.",
            "Macro close-up of precision aerodynamic fan grille slats with sunlit linen curtain bokeh moving gently behind, bright daylight, 85mm macro lens, no human faces, no text.",
        ),
        (
            "exterior_shading_blinds_sun",
            "Bright German balcony window with external aluminum venetian blinds angled against intense summer sun, keeping the timber-floored interior cool and calm, smooth pan, 35mm lens, no human faces, no text.",
            "Macro architectural shot of sunlit silver exterior blind slats casting crisp geometric light stripes across a cool stone interior windowsill, 85mm lens, no human faces, no text.",
        ),
    ],
}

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


def classify_topic_domain(url: str, title: str = "") -> str:
    """Map any EcoBack landing URL deterministically to its physical household cinematography domain."""
    hay = f"{url} {title}".lower()
    if re.search(r"waeschetrockner|luftentfeuchter|ttk-|waesche|wäsche|trockner|bautrockner|meaco|comfee|pro-breeze", hay):
        return "laundry_dehumidifier"
    if re.search(r"lueften|lüften|schimmel|fenster|taupunkt|feucht|bad-fugen|kleiderschrank", hay):
        return "ventilation_mold"
    if re.search(r"infrarot|heizluefter|heizlüfter|frostwaechter|heizdecke|waermedecke|wärmedecke|homeoffice-warm", hay):
        return "electric_spot_heating"
    if re.search(r"thermostat|heizkoerper|heizkörper|nachtabsenkung|heizung|heizkosten|entlueften|thermovorhang|zugluft", hay):
        return "radiator_thermostat"
    if re.search(r"klima|btu|hitze|ventilator|portasplit|monoblock|kuehl|kühl|pinguino|chillflex|coolizi|epicooler|air-zuma|kraftwerk-smart", hay):
        return "cooling_summer"
    return "power_tariff_water"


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


def default_pinned_comment(target_url: str, has_calculator: bool = True, short_code: str = "") -> str:
    code_hint = f" (Rechner #{short_code})" if short_code else ""
    if has_calculator:
        return (
            f"📐 Den kostenlosen Online-Rechner{code_hint} & die geprüften Geräte aus diesem Short "
            "findest du über den klickbaren Link im @ecobackde Kanalprofil:\n"
            f"👉 {BIO_GO_URL}\n\n"
            f"Direkt zum Fachratgeber: {target_url}"
        )
    return (
        f"📐 Alle Richtwerte & geprüften Geräte-Vergleiche{code_hint} aus diesem Short "
        "findest du über den Link im @ecobackde Kanalprofil:\n"
        f"👉 {BIO_GO_URL}\n\n"
        f"Direkt zum Fachratgeber: {target_url}"
    )


BOFU_PUBLISHED_PATH = Path(__file__).resolve().parent.parent / "data" / "youtube-bofu-published.json"


def resolve_topic_matched_bofu_video_id(
    target_url: str,
    explicit_id: str | None = None,
    *,
    ledger_path: Path | None = None,
) -> str:
    """Resolve the best topic-matched 16:9 BOFU YouTube video ID from data/youtube-bofu-published.json."""
    if explicit_id is not None:
        return str(explicit_id).strip()

    path = ledger_path or BOFU_PUBLISHED_PATH
    records: list[dict] = []
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                records = [
                    r
                    for r in (raw.get("records") or [])
                    if isinstance(r, dict)
                    and re.fullmatch(r"[A-Za-z0-9_-]{6,20}", str(r.get("video_id") or "").strip())
                ]
        except Exception:
            records = []

    if records:
        norm_target = normalize_url(target_url).lower()
        # 1. Exact target_guide_url match (newest record wins)
        for rec in reversed(records):
            rec_guide = normalize_url(str(rec.get("target_guide_url") or "")).lower()
            if rec_guide and rec_guide == norm_target:
                return str(rec["video_id"]).strip()

        # 2. Topic keyword overlap against TOPIC_PRESETS (excluding generic 'hub' unless directly matched)
        try:
            from ecoback_shorts.build_hub_video import TOPIC_PRESETS

            best_vid = ""
            best_score = 0
            for rec in reversed(records):
                t_key = str(rec.get("topic") or "").strip()
                preset = TOPIC_PRESETS.get(t_key) or {}
                kws = [str(k).lower() for k in (preset.get("match_keywords") or []) if str(k).strip()]
                score = sum(1 for kw in kws if kw in norm_target)
                if score > best_score:
                    best_score = score
                    best_vid = str(rec["video_id"]).strip()
            if best_score > 0 and best_vid:
                return best_vid
        except Exception:
            pass

        # 3. Fallback: prefer 'hub' 16:9 bridge video if present, else newest 16:9 BOFU video
        for rec in reversed(records):
            if str(rec.get("topic") or "") == "hub":
                return str(rec["video_id"]).strip()
        return str(records[-1]["video_id"]).strip()

    return os.environ.get("YOUTUBE_RELATED_VIDEO_ID", "").strip()


def ensure_above_fold_description(
    desc: str,
    target_url: str,
    *,
    has_calculator: bool = True,
    short_code: str = "",
    question_lead: str = "",
    related_video_id: str | None = None,
) -> str:
    """Place the UTM-attributed /go-youtube hub, canonical guide, and optional Related Video bridge above the fold."""
    clean = str(desc or "").strip()
    first_lines = "\n".join(clean.splitlines()[:3])
    if BIO_GO_YOUTUBE_URL in first_lines and target_url in clean:
        return clean
    code_tag = f" [Rechner #{short_code}]" if short_code else ""
    lead = (
        f"📲 Kostenloser Rechner{code_tag} & Check aus diesem Short (ohne Anmeldung): {BIO_GO_YOUTUBE_URL}"
        if has_calculator
        else f"📲 Alle Checks{code_tag} & geprüften Geräte aus diesem Short: {BIO_GO_YOUTUBE_URL}"
    )
    header = f"{lead}\n📐 Direkter Fachratgeber: {target_url}"
    rel_vid = resolve_topic_matched_bofu_video_id(target_url, explicit_id=related_video_id)
    if rel_vid and re.fullmatch(r"[A-Za-z0-9_-]{6,20}", rel_vid):
        header = f"{header}\n🎥 Ausführlicher Live-Rechner-Test (klickbare Links): https://www.youtube.com/watch?v={rel_vid}"
    q_clean = re.sub(r"\s+", " ", str(question_lead or "")).strip()
    if q_clean and q_clean.lower() not in clean.lower():
        header = f"{header}\n🔎 Kurz-Antwort: {q_clean}"
    if not clean:
        return header
    return f"{header}\n\n{clean}"


def ensure_beat5_short_code(beats: list[str], short_code: str) -> list[str]:
    """Ensure Beat 5 spoken closer stays snappy (~2.8s), invites 1-vs-2 comments, and states Rechner Nummer XX."""
    out = [str(b).strip() for b in beats if str(b).strip()]
    code = str(short_code or "").strip()
    if not out or not code:
        return out
    last = out[-1]
    bare_num = str(int(code)) if code.isdigit() else code
    has_code = bool(
        re.search(rf"(?:Rechner\s*(?:Nummer|Nr\.?|#)\s*0?{re.escape(bare_num)}\b|\b{re.escape(code)}\b)", last, re.I)
    )
    if has_code and "@ecobackde" in last.lower():
        return out
    out[-1] = f"1 oder 2? Schreib's rein! Rechner Nummer {code} im @ecobackde Profil."
    return out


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


def _load_empirical_shorts_domain_deltas() -> dict[str, int]:
    """Read bounded [-3, +4] domain deltas from data/ecoback-shorts-metrics.json (zero-token RSS metrics)."""
    try:
        from ecoback_shorts.youtube_public_metrics import load_domain_score_deltas

        return load_domain_score_deltas()
    except Exception:
        return {}


def _commercial_tier_score(
    url: str,
    html_text: str = "",
    month: int | None = None,
    empirical_domain_deltas: dict[str, int] | None = None,
) -> tuple[int, int, str]:
    """Rank high-converting winter calculator + /dp/ money pages FIRST while hard-purging penny-stakes trivia."""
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
        points += 6
    if has_calc:
        points += 8
    elif html_text:
        # Avoid dull text-only articles (like clipped non-calculator guides) whenever calculator pages are eligible
        points -= 8
    if MOISTURE_VERTICAL_RE.search(url) and not summer_only:
        points += 6
    dom = classify_topic_domain(url)
    if is_winter:
        if WINTER_HIGH_INTENT_RE.search(url) and not summer_only:
            points += 6
        elif WINTER_PRIORITY_RE.search(url) and not summer_only:
            points += 2
        elif summer_only:
            points -= 10
        if HIGH_EURO_DUEL_RE.search(url) and not summer_only:
            points += 6
        if LOW_PAIN_MICRO_RE.search(url):
            points -= 18
        # Empirical @ecobackde Shorts winter distribution (2026-12-25 RSS/GA4/D1 audit):
        # radiator_thermostat (289.2 avg, max 628) & ventilation_mold (196.0 avg, max 230)
        # crush power_tariff_water (23.0 avg) & penny-stakes laundry trivia (66-105 views).
        if not summer_only:
            if dom == "radiator_thermostat":
                points += 5
            elif dom == "ventilation_mold":
                points += 4
            elif dom == "power_tariff_water":
                points -= 4
    else:
        if SUMMER_PRIORITY_RE.search(url):
            points += 4

    if empirical_domain_deltas and not (is_winter and summer_only):
        raw_delta = empirical_domain_deltas.get(dom, 0)
        if isinstance(raw_delta, int):
            points += max(-3, min(4, raw_delta))

    return (-points, 0 if (has_dp and has_calc) else (1 if has_dp else 2), url)


def discover_landing_urls() -> list[str]:
    scored: list[tuple[tuple[int, int, str], str]] = []
    site_root = _resolve_local_site_root()
    empirical_deltas = _load_empirical_shorts_domain_deltas()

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
            scored.append((_commercial_tier_score(url, html_text, empirical_domain_deltas=empirical_deltas), url))

    scored.sort(key=lambda item: item[0])
    unique = list(dict.fromkeys(u for _, u in scored))
    return unique or [f"{BASE_URL}/waeschetrockner-oder-luftentfeuchter.html"]


# Topic families: two Shorts in a row never come from the same family, and the last 3
# physical domains are cooled down, so viewers see e.g. heating -> humidity -> costs.
TOPIC_FAMILIES: dict[str, str] = {
    "radiator_thermostat": "heating",
    "electric_spot_heating": "heating",
    "laundry_dehumidifier": "humidity",
    "ventilation_mold": "humidity",
    "power_tariff_water": "costs",
    "cooling_summer": "cooling",
}
DOMAIN_COOLDOWN = 3
SERIES_STEM_LOOKBACK = 12

# Rotating search-first German YouTube Shorts title formulas (concrete € number in first 40 chars).
TITLE_FORMULAS: list[dict] = [
    {"id": "viewer_question", "instruction": "Target exact German YouTube Search query with a concrete Euro figure in the FIRST 40 chars (e.g. \"Luftentfeuchter frisst 0,37€/kWh? So sparst du 140€ im Winter #stromsparen\")."},
    {"id": "number_first", "instruction": "Lead with the verified Euro figure + unit + search keyword inside the FIRST 40 chars (e.g. \"140€ im Winter sparen: Luftentfeuchter bei 0,37€/kWh #stromsparen\")."},
    {"id": "duel", "instruction": "Frame as a high-intent search duel with Euro numbers inside the FIRST 40 chars (e.g. \"Heizlüfter 266€ vs. Infrarot 60€ bei 0,37€/kWh #stromsparen\")."},
    {"id": "myth_check", "instruction": "Correct a costly search misconception with Euro contrast in the FIRST 40 chars (e.g. \"0,37€/kWh Trockner-Falle: 66€ vs. 37€ pro Winter #stromsparen\")."},
    {"id": "how_to_check", "instruction": "Practical search-first check with Euro savings in the FIRST 40 chars (e.g. \"327€ Strom sparen als Mieter? Tarif-Check 2027 #stromsparen\")."},
    {"id": "situation_scene", "instruction": "Concrete German room/appliance search query + Euro figure in the FIRST 40 chars (e.g. \"2 kWh Speicher ohne Förderung: 151€/Jahr bei 0,37€ #balkonkraftwerk\")."},
]


def format_search_first_title(raw_title: str, euro_hook: str = "", hashtag: str = "#stromsparen") -> str:
    """Ensure a German YouTube Shorts title places concrete Euro numbers within the first 40 chars."""
    title = re.sub(r"\s+", " ", str(raw_title or "")).strip()
    tag = hashtag if str(hashtag).startswith("#") else f"#{hashtag}"
    if euro_hook and not re.search(r"€|eur", title[:40], re.I):
        title = f"{euro_hook.strip()} — {title}"
    # Remove trailing generic #Shorts if replacing with search-intent hashtag
    if "#" not in title:
        title = f"{title} {tag}"
    if len(title) > 95:
        head = title[: 95 - len(tag) - 1].rstrip(" ,.;:-")
        title = f"{head} {tag}"
    return title


def series_stem(url: str) -> str:
    """URL slug without numbers: heizung-20-qm and heizung-30-qm share the stem 'heizung-qm'."""
    slug = Path(urlparse(str(url or "")).path).stem.lower()
    stem = re.sub(r"\d+", "", slug)
    return re.sub(r"-{2,}", "-", stem).strip("-")


def title_skeleton(title: str) -> str:
    """Normalised title pattern for near-duplicate detection (numbers, brand tail, hashtags removed)."""
    t = str(title or "").lower()
    t = re.sub(r"#\w+|\|\s*ecoback", " ", t)
    t = re.sub(r"\d+(?:[.,]\d+)?", "#", t)
    t = re.sub(r"[^\w#äöüß ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def find_title_near_duplicate(title: str, recent_titles: list[str], threshold: float = 0.6) -> str:
    """Return the recent title that the new title too closely repeats, or ''."""
    import difflib

    new_sk = title_skeleton(title)
    new_head = " ".join(new_sk.split()[:3])
    new_label = title_skeleton(str(title).split(":", 1)[0]) if ":" in str(title) else ""
    for old in recent_titles:
        old_sk = title_skeleton(old)
        if not old_sk:
            continue
        if difflib.SequenceMatcher(None, new_sk, old_sk).ratio() >= threshold:
            return old
        if new_head and new_head == " ".join(old_sk.split()[:3]):
            return old
        if new_label and ":" in str(old) and new_label == title_skeleton(str(old).split(":", 1)[0]):
            return old
    return ""


def pick_title_formula_index(seq: int, recent_formula_ids: list[str]) -> int:
    n = len(TITLE_FORMULAS)
    for offset in range(n):
        idx = (seq + offset) % n
        if TITLE_FORMULAS[idx]["id"] not in recent_formula_ids[-3:]:
            return idx
    return seq % n


def load_unavailable_video_ids(metrics_path: Path = METRICS_PATH) -> set[str]:
    """Return video_ids marked status == 'unavailable' in data/ecoback-shorts-metrics.json."""
    if not metrics_path.is_file():
        return set()
    try:
        doc = json.loads(metrics_path.read_text(encoding="utf-8"))
    except Exception:
        return set()
    out: set[str] = set()
    for row in (doc.get("videos") or []):
        if isinstance(row, dict) and str(row.get("status") or "").strip().lower() == "unavailable":
            vid = str(row.get("video_id") or "").strip()
            if vid:
                out.add(vid)
    for row in (doc.get("guide_stats") or {}).values():
        if isinstance(row, dict) and str(row.get("status") or "").strip().lower() == "unavailable":
            vid = str(row.get("video_id") or "").strip()
            if vid:
                out.add(vid)
    return out


def is_record_unavailable(rec: dict, unavailable_ids: set[str] | None = None) -> bool:
    """True when a history record or its public metrics entry is marked status == 'unavailable'."""
    if str(rec.get("status") or "").strip().lower() == "unavailable":
        return True
    vid = str(rec.get("video_id") or "").strip()
    if vid and unavailable_ids and vid in unavailable_ids:
        return True
    return False


def pick_next_production_plan(
    history: dict,
    candidates: list[str] | None = None,
    *,
    unavailable_video_ids: set[str] | None = None,
) -> dict:
    """Select next high-intent URL using live-only deduplication (`live_pub_counts`) & deterministic `short_code`."""
    all_candidates = candidates if candidates is not None else discover_landing_urls()
    unavail_ids = load_unavailable_video_ids() if unavailable_video_ids is None else set(unavailable_video_ids)
    records = [r for r in (history.get("records") or []) if isinstance(r, dict)]
    live_records = [r for r in records if not is_record_unavailable(r, unavail_ids)]

    if records:
        live_pub_urls = [normalize_url(r.get("guide_url") or "") for r in live_records if r.get("guide_url")]
    else:
        live_pub_urls = [normalize_url(u) for u in (history.get("published_urls") or []) if u]

    live_pub_counts: dict[str, int] = {}
    last_pos: dict[str, int] = {}
    for pos, u in enumerate(live_pub_urls):
        live_pub_counts[u] = live_pub_counts.get(u, 0) + 1
        last_pos[u] = pos

    recent_12 = set(live_pub_urls[-12:]) if live_pub_urls else set()
    eligible = [u for u in all_candidates if u not in recent_12] if len(all_candidates) > 12 else list(all_candidates)
    if not eligible:
        eligible = list(all_candidates)

    def _rec_domain(rec: dict) -> str:
        return str(rec.get("topic_domain") or "") or classify_topic_domain(
            str(rec.get("guide_url") or ""), str(rec.get("title") or "")
        )

    recent_domains = [_rec_domain(r) for r in live_records[-DOMAIN_COOLDOWN:]]
    last_domain = recent_domains[-1] if recent_domains else ""
    last_family = TOPIC_FAMILIES.get(last_domain, "") if last_domain else ""
    recent_stems = {series_stem(u) for u in live_pub_urls[-SERIES_STEM_LOOKBACK:]}
    last_head = series_stem(live_pub_urls[-1]).split("-")[0] if live_pub_urls else ""
    is_winter = datetime.now(timezone.utc).month in {10, 11, 12, 1, 2, 3}

    cooling_cache: dict[str, bool] = {}

    def _is_cooling_page(u: str, dom: str) -> bool:
        if dom == "cooling_summer":
            return True
        if MOISTURE_VERTICAL_RE.search(u) or WINTER_HIGH_INTENT_RE.search(u):
            return False
        if u not in cooling_cache:
            verdict = False
            local = _find_local_html_for_url(u)
            if local is not None:
                raw_html = local.read_text(encoding="utf-8", errors="ignore")
                # Inspect only title + main article body (never global nav/footer/search JSON)
                m_main = re.search(r"<main\b[^>]*>([\s\S]*?)</main>", raw_html, re.I)
                text = (m_main.group(1) if m_main else raw_html).lower()
                text = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>|<nav[\s\S]*?</nav>", " ", text)
                cool = len(re.findall(r"klimaanlage|klimager[aä]t|mobile klima|btu", text))
                warm = len(re.findall(r"heizung|heizl[uü]fter|heizk[oö]rper|entfeucht|adsorption|keller|trockn|schimmel|infrarot|taupunkt", text))
                verdict = cool > max(6, warm)
            cooling_cache[u] = verdict
        return cooling_cache[u]

    def _diverse_enough(u: str, level: int) -> bool:
        dom = classify_topic_domain(u)
        if level <= 3 and is_winter and _is_cooling_page(u, dom):
            return False  # no air-conditioning Shorts in the heating season
        if level <= 2 and series_stem(u) in recent_stems:
            return False  # no "same page, different m²" sequels (heizung-20-qm -> heizung-30-qm)
        if level <= 1 and last_family and TOPIC_FAMILIES.get(dom, dom) == last_family:
            return False  # never two Shorts in a row from one topic family
        if level == 0 and dom in recent_domains:
            return False  # cool down the last 3 physical domains
        if level == 0 and last_head and series_stem(u).split("-")[0] == last_head:
            return False  # e.g. no infrarotheizung-* right after another infrarotheizung-* page
        return True

    for level in range(5):
        diverse = [u for u in eligible if level == 4 or _diverse_enough(u, level)]
        if diverse:
            eligible = diverse
            break

    cand_rank = {u: idx for idx, u in enumerate(all_candidates)}
    eligible.sort(
        key=lambda u: (
            live_pub_counts.get(u, 0),
            1 if (last_domain and classify_topic_domain(u) == last_domain) else 0,
            cand_rank.get(u, 99999),
            last_pos.get(u, -1),
        )
    )
    chosen_url = eligible[0]
    topic_domain = classify_topic_domain(chosen_url)

    seq = len(records)
    short_code = f"{seq + 1:02d}"
    last_angle = records[-1].get("angle_index") if records else None
    angle_index = (seq + 1) % len(ANGLES)
    if last_angle is not None and angle_index == int(last_angle):
        angle_index = (angle_index + 1) % len(ANGLES)

    last_creative = records[-1].get("creative_index") if records else None
    creative_index = pick_creative_index(seq, last_creative)

    last_voice = records[-1].get("voice") if records else None
    voice_index = VOICE_WEIGHTED_CYCLE[seq % len(VOICE_WEIGHTED_CYCLE)] % len(VOICE_POOL)
    if last_voice and VOICE_POOL[voice_index] == last_voice:
        voice_index = (voice_index + 1) % len(VOICE_POOL)

    # Select topic-matched Dual-Shot pair (Shot A Hook + Shot B 50% Midpoint Macro), deduplicated against recent 8 Shorts
    domain_pairs = TOPIC_VISUAL_DOMAINS.get(topic_domain) or TOPIC_VISUAL_DOMAINS["power_tariff_water"]
    used_recent_archetypes = {r.get("visual_archetype") for r in records[-8:] if r.get("visual_archetype")}
    chosen_pair = domain_pairs[seq % len(domain_pairs)]
    for offset in range(len(domain_pairs)):
        cand_pair = domain_pairs[(seq + offset) % len(domain_pairs)]
        if cand_pair[0] not in used_recent_archetypes:
            chosen_pair = cand_pair
            break

    recent_titles = [str(r.get("title") or "").strip() for r in records[-12:] if r.get("title")]
    recent_formulas = [str(r.get("title_formula") or "") for r in records if r.get("title_formula")]
    title_formula_index = pick_title_formula_index(seq, recent_formulas)

    return {
        "target_url": chosen_url,
        "topic_domain": topic_domain,
        "short_code": short_code,
        "pub_count": live_pub_counts.get(chosen_url, 0),
        "live_pub_counts": dict(live_pub_counts),
        "angle_index": angle_index,
        "creative_index": creative_index,
        "title_formula_index": title_formula_index,
        "voice_index": voice_index,
        "score_index": seq % 4,
        "visual_archetype_id": chosen_pair[0],
        "visual_archetype_prompt": chosen_pair[1],
        "visual_midpoint_prompt": chosen_pair[2],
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
        txt = re.sub(r"Bei Amazon\.de prüfen.*|Aktuellen Preis.*", "", txt, flags=re.I).strip()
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
    shot_a_seed = plan["visual_archetype_prompt"]
    shot_b_seed = plan["visual_midpoint_prompt"]

    evidence_lines: list[str] = []
    if dossier.get("cited_authorities"):
        evidence_lines.append("CITED AUTHORITIES: " + ", ".join(dossier["cited_authorities"]))
    if dossier.get("structured_specs"):
        evidence_lines.append("PAGE SPECS & SCHNELL-CHECK DATA:\n  - " + "\n  - ".join(dossier["structured_specs"]))
    if dossier.get("faqs"):
        evidence_lines.append("PAGE FAQs:\n  - " + "\n  - ".join(dossier["faqs"]))

    formula = TITLE_FORMULAS[int(plan.get("title_formula_index") or 0) % len(TITLE_FORMULAS)]
    anti_dup_block = f"TITLE & COLD-OPEN FORMULA FOR THIS EPISODE (mandatory): {formula['instruction']}\n"
    if recent_titles:
        banned_openings = sorted({" ".join(str(t).replace("#Shorts", "").split(":")[0].split()[:4]) for t in recent_titles})
        anti_dup_block += (
            "RECENTLY PUBLISHED TITLES ON THIS CHANNEL (YOUR NEW TITLE, HOOK & NUMBERS ANGLE MUST BE COMPLETELY DISTINCT):\n"
            + "\n".join(f"  - {t}" for t in recent_titles)
            + "\nNEVER reuse these title openings or their sentence pattern (also not with other numbers/rooms): "
            + " | ".join(f'"{b}"' for b in banned_openings if b)
            + "\nAvoid the stock pattern \"<Thema>: Die teure …-Falle\"."
        )

    retry_block = f"\nPREVIOUS QA CRITIC REJECTION TO FIX IMMEDIATELY:\n{qa_retry_feedback}\n" if qa_retry_feedback else ""

    short_code = str(plan.get("short_code") or "").strip()
    prompt = f"""
You are a top German YouTube Shorts retention director (WISO / Marktcheck / Quarks meets high-APV vertical storytelling) producing a razor-sharp **20–24 second** Short for @ecobackde (getecoback.com) engineered for **>100% APV loop replays & 3%+ comment/like engagement**.

SOURCE LANDING PAGE DOSSIER (100% FACTUAL GROUNDING — DO NOT INVENT NUMBERS):
- URL: {target_url}
- Short Code on /go: Rechner #{short_code or "01"}
- Physical Topic Domain: {plan['topic_domain']}
- Title: {dossier['title']}
- Meta: {dossier['meta_desc']}
- Live Interactive Calculator on Page: {"Yes" if dossier.get("has_calculator") else "No"}
- Verified Schnell-Check Device Comparison on Page: {"Yes" if dossier.get("has_schnellcheck") else "No"}
{chr(10).join(evidence_lines)}
- Core Text: {dossier['core_text']}

MANDATORY SHOW FORMAT FOR THIS EPISODE:
{angle['instruction']}

PROVEN CHANNEL WINNER BENCHMARK (@ecobackde #1 Short: 444 € vs. 148 € Winter-Vergleich = 628 Views vs. tiny-cent Shorts = 23–105 Views):
- ALWAYS anchor the hook and `midpoint_badge_hero` on the **LARGEST concrete winter / monthly / annual Euro difference** supported by the dossier (e.g. "444 € vs. 148 €", "296 € verschenkt", "140 € pro Winter"). NEVER lead with vague percentages ("6 % vs. 1 %") or tiny pennies if a larger Euro total is factually derivable from the dossier!
- Write crisp, natural spoken High German — ZERO stiff agency clichés, ZERO cringe slang like "fette Ersparnis", ZERO filler transitions.
- Every episode MUST include a crisp, polarizing **1-vs-2 viewer debate** (`comment_poll_question`, `poll_option_1`, `poll_option_2`) so German tenants actually comment "1" or "2" + their tariff!

{anti_dup_block}
{retry_block}

22-SECOND 5-BEAT HIGH-VELOCITY LOOP SCRIPT (TARGET 19–25s, >95% APV):
Write EXACTLY 5 ultra-punchy spoken High German sentences ("beats"), each **7–11 words** (max 82 characters per beat, **38–56 words total** so brisk neural speech lands cleanly in 19–24s!). Write numbers and units as digits ("444 €", "14 °C", "55 %", "240 W", "37 ct/kWh"):
- Beat 1 (0–4.0s Cold Open over Shot A): Immediate thumb-stopping Euro shock, warning, or direct duel in the FIRST 3 WORDS (e.g. "444 € weg — nur für die falsche Zusatzheizung?").
- Beat 2 (4.0–8.5s Punch-In Trap): Expose the #1 costly tenant mistake or brochure lab lie in one sharp sentence.
- Beat 3 (8.5–13.5s Midpoint 50% Hero Proof over Shot B): Drop the verified dossier comparison with exact German Euro/physical numbers.
- Beat 4 (13.5–18.5s Proof & Personal Gap): Point to the live cost check on screen and name the 1 variable (Stromtarif in ct/kWh, m², oder Altbau) that changes the viewer's own bill.
- Beat 5 (18.5–22.0s Rapid 1-vs-2 Comment Vote + Loop Bridge): One fast breath (~8–11 words) asking viewers to comment 1 or 2 AND naming `@ecobackde` + `Rechner Nummer {short_code or "01"}` (e.g. "1 oder 2 — schreib's rein! Rechner Nummer {short_code or "01"} im @ecobackde Profil.").

Return ONLY valid JSON with these exact keys:
- "title": Search-first German YouTube Short title with concrete Euro contrast in the FIRST 40 characters (e.g. "444€ vs. 148€: Heizlüfter oder Klima im Winter? #stromsparen", max 92 chars).
- "hook_headline": Ultra-punchy 4–7 word scroll-stopper (max 52 chars, e.g. "444 € vs. 148 €: Teurer Heiz-Fehler?").
- "midpoint_badge_kicker": Short uppercase kicker for the 50% thumbnail focal badge (max 24 chars, e.g. "WINTER-STROMKOSTEN").
- "midpoint_badge_hero": Giant 3–5 word mobile-legible hero contrast for YouTube's 50% auto-thumbnail (max 22 chars, e.g. "148 € statt 444 €" or "Ab 12,6 °C Schimmel").
- "card_heading": Short label of the live tool on /go (max 44 chars, e.g. "Heizkosten-Vergleich pro Winter").
- "card_left_label": Uppercase badge for Trap/Option 1 (max 22 chars, e.g. "OPTION 1 · HEIZLÜFTER").
- "card_left_value": Short bold metric for Trap/Option 1 (max 22 chars, e.g. "444 € pro Winter").
- "card_left_sub": 1-line explanation for Trap/Option 1 (max 72 chars).
- "card_right_label": Uppercase badge for Reality/Option 2 (max 22 chars, e.g. "OPTION 2 · KLIMA COP 3").
- "card_right_value": Short bold verified metric for Option 2 (max 22 chars, e.g. "148 € pro Winter").
- "card_right_sub": 1-line transparent physical/tariff basis (max 74 chars).
- "comment_poll_question": Crisp 3–6 word debate question for Scene 4 (max 42 chars, e.g. "Was nutzt du im Winter?").
- "poll_option_1": Short punchy label for Choice 1 (max 20 chars, e.g. "Heizlüfter / Strom").
- "poll_option_2": Short punchy label for Choice 2 (max 20 chars, e.g. "Split-Klima / COP 3").
- "authority_note": Short source line (e.g. "Basis: Verbraucherzentrale & Prüfdaten · getecoback.com").
- "ui_demo_heading": 4–6 word header above Scene 3 proof/calculator card.
- "takeaway_headline": 4–6 word takeaway headline.
- "takeaway_bullets": Array of EXACTLY 2 ultra-crisp German proof rules (each 6–9 words with concrete numbers/units).
- "beats": Array of EXACTLY 5 spoken German sentences (7–11 words each, max 82 chars per beat, 38–56 words total, digits + units, zero clickbait ALL-CAPS).
- "veo_prompt": Photorealistic silent 9:16 Shot A cinematography prompt tightly matching this episode's topic based on: "{shot_a_seed}" (no human faces, no text).
- "veo_prompt_b": Photorealistic silent 9:16 Shot B macro cinematography prompt (DIFFERENT focal length & framing from Shot A, bright high-contrast subject for YouTube's 50% thumbnail) based on: "{shot_b_seed}" (no human faces, no text).
- "description": Search-rich German YouTube description summarizing the Euro/bauphysik numbers + clean direct link to the matching calculator {target_url} + 1-tap hub {BIO_GO_YOUTUBE_URL}.
- "tags": Array of 10 precise German DACH search tags including "Shorts" and "stromsparen".
- "pinned_comment": Helpful 2-sentence German debate starter asking viewers to vote 1 or 2 + clean direct link to {target_url} and {BIO_GO_URL} (Rechner #{short_code or "01"}).
"""

    last_err = None
    dup_fallback = None
    for loc, model_name in TEXT_MODELS * 2:
        try:
            client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            resp = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.55,
                    response_mime_type="application/json",
                ),
            )
            raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (resp.text or "").strip(), flags=re.DOTALL).strip()
            data = json.loads(raw)

            beats = [normalize_german_typography(str(b)) for b in (data.get("beats") or []) if str(b).strip()]
            if len(beats) not in (5, 6):
                raise ValueError(f"Expected 5 spoken beats, got {len(beats)}")
            beats = ensure_beat5_short_code(beats[:5], short_code)
            total_words = sum(len(b.split()) for b in beats)
            if total_words < 32:
                raise ValueError(f"Script too short ({total_words} words < 32); rejecting to guarantee >=18s Short")
            if total_words > 76:
                raise ValueError(f"Script too verbose ({total_words} words > 76); rejecting to keep tight 19-25s high-APV loop")
            data["beats"] = beats

            for key in (
                "hook_headline", "midpoint_badge_kicker", "midpoint_badge_hero",
                "card_heading", "card_left_label", "card_left_value",
                "card_left_sub", "card_right_label", "card_right_value", "card_right_sub",
                "comment_poll_question", "poll_option_1", "poll_option_2",
                "authority_note", "ui_demo_heading", "takeaway_headline",
            ):
                data[key] = normalize_german_typography(str(data.get(key) or ""))

            if not data.get("midpoint_badge_hero"):
                data["midpoint_badge_hero"] = data.get("card_right_value") or "Praxis-Richtwert"

            bullets = [normalize_german_typography(str(x)) for x in (data.get("takeaway_bullets") or []) if str(x).strip()]
            if bullets:
                data["takeaway_bullets"] = bullets[:3]

            title = normalize_german_typography(str(data.get("title") or "EcoBack Praxis-Check"))
            if "#shorts" not in title.lower():
                title = f"{title[:84].rstrip()} #Shorts"
            data["title"] = title[:95]
            dup_of = find_title_near_duplicate(data["title"], recent_titles) or find_title_near_duplicate(
                str(data.get("hook_headline") or ""), recent_titles, threshold=0.7
            )
            if dup_of:
                if dup_fallback is None:
                    dup_fallback = data
                prompt += (
                    f"\nREJECTED DRAFT: your title/hook '{data['title']}' repeats the recent title '{dup_of}'. "
                    f"Write a completely different title and hook_headline following the episode formula.\n"
                )
                raise ValueError(f"Title near-duplicate of recent Short: {dup_of!r}")
            data["title_formula"] = formula["id"]

            desc = normalize_german_typography(str(data.get("description") or ""))
            data["description"] = ensure_above_fold_description(
                desc,
                target_url,
                has_calculator=bool(dossier.get("has_calculator")),
                short_code=short_code,
                question_lead=normalize_german_typography(str(data.get("hook_headline") or "")),
            )

            pinned = normalize_german_typography(str(data.get("pinned_comment") or ""))
            if not pinned or (BIO_GO_URL not in pinned and target_url not in pinned):
                pinned = default_pinned_comment(
                    target_url,
                    has_calculator=bool(dossier.get("has_calculator")),
                    short_code=short_code,
                )
            data["pinned_comment"] = pinned

            tail_guard = " Silent photorealistic 9:16 vertical European cinematography, bright natural daylight, no human faces, no on-screen text."
            data["veo_prompt"] = (str(data.get("veo_prompt") or shot_a_seed).strip() + tail_guard)
            data["veo_prompt_b"] = (str(data.get("veo_prompt_b") or shot_b_seed).strip() + tail_guard)
            data["format_name"] = angle["name"]
            data["topic_domain"] = plan["topic_domain"]
            data["guide_url"] = target_url
            data["short_code"] = short_code
            return data
        except Exception as exc:
            print(f"Script generation attempt failed ({model_name} @ {loc}): {exc}")
            last_err = exc
    if dup_fallback is not None:
        # Every draft resembled a recent title; publishing beats skipping the day, but log it loudly.
        print(f"WARNING: title diversity not reached after all attempts; using best draft: {dup_fallback.get('title')}")
        dup_fallback["title_formula"] = formula["id"]
        return dup_fallback
    raise RuntimeError(f"All text models failed: {last_err}")


def generate_silent_veo_clip(veo_prompt: str, out_path: Path, label: str = "Clip A") -> bool:
    """Generate pure visual 9:16 B-roll via Vertex AI Veo (`generate_audio=False`, consuming GCP credits)."""
    for loc, model_name in VIDEO_MODELS:
        try:
            print(f"Generating {label} silent Veo 9:16 B-roll with {model_name} ({loc})...")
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
                print(f"Waiting 12s for Veo {label}...")
                time.sleep(12)
                operation = video_client.operations.get(operation)

            if getattr(operation, "error", None):
                raise RuntimeError(f"Veo error: {operation.error}")

            result = getattr(operation, "result", None) or getattr(operation, "response", None)
            vids = getattr(result, "generated_videos", None) or []
            if not vids or not getattr(vids[0].video, "video_bytes", None):
                raise RuntimeError("Empty Veo video_bytes")

            out_path.write_bytes(vids[0].video.video_bytes)
            print(f"Veo {label} saved ({out_path.stat().st_size} bytes).")
            return True
        except Exception as exc:
            print(f"Veo {label} model {model_name} ({loc}) failed: {exc}")
    return False


# Keep legacy alias so external callers/imports never break
def generate_silent_veo_hook(veo_prompt: str, out_path: Path) -> bool:
    return generate_silent_veo_clip(veo_prompt, out_path, label="Scene 1 Hook")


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


SHORT_MIN_DURATION_SEC = 16.0
SHORT_TARGET_MAX_DURATION_SEC = 28.5
SHORT_HARD_MAX_DURATION_SEC = 31.5
SHORT_EXPECTED_WIDTH = 1080
SHORT_EXPECTED_HEIGHT = 1920


def assert_short_video_format(video_path: Path) -> dict:
    """Physical ffprobe gate: abort upload if non-vertical (width >= height), wrong resolution, or duration outside 16.0-31.5s."""
    vp = Path(video_path)
    if not vp.is_file():
        raise RuntimeError(f"SHORT_FORMAT_ABORT: video file not found: {vp}")
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height:format=duration",
            "-of",
            "json",
            str(vp),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"SHORT_FORMAT_ABORT: ffprobe failed ({proc.returncode}): {proc.stderr.strip()[:300]}")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError(f"SHORT_FORMAT_ABORT: no video stream detected in {vp}")
    width = int(streams[0].get("width") or 0)
    height = int(streams[0].get("height") or 0)
    duration = float((data.get("format") or {}).get("duration") or 0.0)

    errors: list[str] = []
    if width >= height:
        errors.append(f"horizontal/square aspect ratio ({width}x{height}; width must be < height)")
    if (width, height) != (SHORT_EXPECTED_WIDTH, SHORT_EXPECTED_HEIGHT):
        errors.append(f"unexpected resolution ({width}x{height}; required {SHORT_EXPECTED_WIDTH}x{SHORT_EXPECTED_HEIGHT})")
    if duration < SHORT_MIN_DURATION_SEC:
        errors.append(f"duration too short ({duration:.2f}s < {SHORT_MIN_DURATION_SEC:.1f}s)")
    if duration > SHORT_HARD_MAX_DURATION_SEC:
        errors.append(f"duration too long ({duration:.2f}s > {SHORT_HARD_MAX_DURATION_SEC:.1f}s hard cap; target {SHORT_MIN_DURATION_SEC:.0f}-{SHORT_TARGET_MAX_DURATION_SEC:.0f}s)")

    if errors:
        raise RuntimeError(f"SHORT_FORMAT_ABORT for {vp.name}: " + "; ".join(errors))

    return {
        "passed": True,
        "width": width,
        "height": height,
        "duration_sec": round(duration, 2),
        "target_window": f"{SHORT_MIN_DURATION_SEC:.1f}-{SHORT_TARGET_MAX_DURATION_SEC:.1f}s",
    }


def upload_to_youtube(youtube, video_path: Path, meta: dict) -> tuple[str, str]:
    # Physical pre-upload gate: NEVER upload horizontal or >28s Shorts
    assert_short_video_format(video_path)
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
                            "snippet": {"textOriginal": (pinned_comment or default_pinned_comment(target_url, has_calculator))[:9500]}
                        },
                    }
                },
            )
            .execute()
        )
        return resp.get("id")
    except Exception as exc:
        msg = str(exc)
        if "insufficientPermissions" in msg or "403" in msg:
            print("Auto-comment info: YOUTUBE_REFRESH_TOKEN is upload-only scope; mobile conversion routed via @ecobackde bio link getecoback.com/go.")
        else:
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
    """Produce 1 complete 24-29s Dual-Veo Cinema Short and enforce all 6 Pre-Publish QA Gates (with auto-repair)."""
    plan = pick_next_production_plan(history, candidates)
    dossier = fetch_page_dossier(plan["target_url"])
    print(
        f"Selected Money-Page Target: {plan['target_url']}\n"
        f"  Topic Domain: {plan['topic_domain']} | Format #{plan['angle_index']}: {ANGLES[plan['angle_index']]['name']}\n"
        f"  Voice: {VOICE_POOL[plan['voice_index']]} | Dual-Shot Pair: {plan['visual_archetype_id']}"
    )

    qa_artifact_dir.mkdir(parents=True, exist_ok=True)
    feedback = ""
    last_qa: dict = {}

    for attempt in range(1, 3):
        print(f"\n--- Production & 6-Gate Anti-Clone QA Attempt {attempt}/2 ---")
        if offline_demo_meta is not None:
            meta = dict(offline_demo_meta)
            meta.setdefault("format_name", ANGLES[plan["angle_index"]]["name"])
            meta.setdefault("topic_domain", plan["topic_domain"])
            meta.setdefault("guide_url", plan["target_url"])
            meta["short_code"] = str(plan.get("short_code") or "")
            if meta.get("beats"):
                meta["beats"] = ensure_beat5_short_code(list(meta["beats"]), meta["short_code"])
        else:
            meta = generate_script_and_metadata(plan, dossier, qa_retry_feedback=feedback)

        meta["angle_index"] = plan["angle_index"]
        meta["voice"] = VOICE_POOL[plan["voice_index"]]
        meta["visual_archetype"] = plan["visual_archetype_id"]
        meta["topic_domain"] = plan["topic_domain"]
        meta["short_code"] = str(plan.get("short_code") or "")

        work_dir = Path(tempfile.mkdtemp(prefix=f"ecoback_short_try{attempt}_"))
        try:
            raw_veo_a = work_dir / "raw_veo_a.mp4"
            raw_veo_b = work_dir / "raw_veo_b.mp4"
            has_veo_a = False
            has_veo_b = False
            if offline_demo_meta is None:
                has_veo_a = generate_silent_veo_clip(meta["veo_prompt"], raw_veo_a, label="Clip A (Hook)")
                has_veo_b = generate_silent_veo_clip(meta["veo_prompt_b"], raw_veo_b, label="Clip B (50% Midpoint Macro)")

            final_mp4 = qa_artifact_dir / "final_short.mp4"
            render_info = render_hybrid_short(
                meta=meta,
                target_url=plan["target_url"],
                angle_index=plan["angle_index"],
                creative_index=plan.get("creative_index"),
                voice_index=plan["voice_index"],
                score_index=plan["score_index"],
                work_dir=work_dir,
                final_mp4=final_mp4,
                raw_veo_mp4=raw_veo_a if has_veo_a else None,
                raw_veo_b_mp4=raw_veo_b if has_veo_b else None,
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
                f"thumb_dhash={qa_report.get('thumb_dhash')} | issues={qa_report['blocking_issues']}"
            )
            if qa_report["passed"]:
                tk_pack_dir = qa_artifact_dir / "tiktok_pack"
                tk_manifest = export_tiktok_bundle(
                    meta=meta,
                    target_url=plan["target_url"],
                    angle_index=plan["angle_index"],
                    render_info=render_info,
                    work_dir=work_dir,
                    out_pack_dir=tk_pack_dir,
                )
                qa_report["tiktok_pack"] = tk_manifest
                print(
                    f"TikTok DE (@ecobackde) Ready-Pack exported: {tk_pack_dir} | "
                    f"cover='{tk_manifest['cover_hook']}' ({tk_manifest['cover_hook_word_count']}w) | "
                    f"caption={tk_manifest['caption_char_count']} chars"
                )
                return final_mp4, meta, plan, qa_report

            feedback = "; ".join(qa_report.get("blocking_issues") or ["Improve visual contrast and tighten 5-beat script"])
            plan["voice_index"] = (plan["voice_index"] + 1) % len(VOICE_POOL)
            domain_pairs = TOPIC_VISUAL_DOMAINS.get(plan["topic_domain"]) or TOPIC_VISUAL_DOMAINS["power_tariff_water"]
            alt_pair = domain_pairs[(attempt + len(history.get("records") or [])) % len(domain_pairs)]
            plan["visual_archetype_id"] = alt_pair[0]
            plan["visual_archetype_prompt"] = alt_pair[1]
            plan["visual_midpoint_prompt"] = alt_pair[2]
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    raise RuntimeError(
        f"PRE-PUBLISH QA GATE BLOCKED UPLOAD after 2 attempts! Refusing to publish sub-standard video. "
        f"Issues: {last_qa.get('blocking_issues')}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="EcoBack 24-29s Dual-Veo Cinema YouTube Shorts Producer with 6-Gate Anti-Clone QA")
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
            "title": "360 € vs. 95 €: Lohnen sich smarte Thermostate im Winter? #stromsparen #Shorts",
            "hook_headline": "360 € Werbung vs. 95 € echte Ersparnis!",
            "midpoint_badge_kicker": "REALE WINTER-ERSPARNIS",
            "midpoint_badge_hero": "95 € statt 360 €",
            "card_heading": "Thermostatventil- & Amortisations-Check",
            "card_left_label": "PROSPEKT-VERSPRECHEN",
            "card_left_value": "360 € (30 % Werbung)",
            "card_left_sub": "Nur wenn Heizkörper vorher Tag und Nacht voll offen liefen.",
            "card_right_label": "REALER MIET-ALLTAG",
            "card_right_value": "95 €/Winter (8 %)",
            "card_right_sub": "Bei 1.200 € Heizkosten nach rund 1 bis 2 Wintern bezahlt.",
            "comment_poll_question": "Smarte Thermostate — sinnvoll oder Hype?",
            "poll_option_1": "Bleibe analog",
            "poll_option_2": "Smart lohnt sich",
            "authority_note": "Prüfdaten: Fritz!DECT 302, Bosch II & M30 × 1,5 · getecoback.com",
            "ui_demo_heading": "Echte Amortisation & Ventil live prüfen",
            "takeaway_headline": "Erst Gewinde prüfen, dann sparen",
            "takeaway_bullets": [
                "M30 × 1,5 passt auf 80 % aller Ventile ohne Adapter.",
                "Bei 1.200 € Heizkosten rechnen sich 3 Ventile nach 1–2 Wintern.",
            ],
            "beats": [
                "360 € weniger Heizkosten durch smarte Thermostate — oder reine Prospekt-Falle?",
                "Der Werbewert gilt nur, wenn deine Heizung bisher rund um die Uhr durchlief.",
                "Im normalen Miet-Alltag sparst du realistisch rund 95 € pro Winter.",
                "Ob sich der Wechsel bei deinen Quadratmetern lohnt, siehst du direkt im Kosten-Check.",
                "1 oder 2 — schreib's rein! Rechner Nummer 23 im @ecobackde Profil.",
            ],
            "description": (
                "Smarte Heizkörperthermostate: Ventil prüfen & echte Amortisation berechnen.\n\n"
                f"📲 Alle Rechner aus den Shorts: {BIO_GO_URL}\n"
                "📐 Direkt zum Ratgeber: https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html"
            ),
            "tags": ["Smarte Thermostate", "Heizkosten sparen", "Heizkörperthermostat", "Fritz DECT 302", "Energiesparen", "Shorts"],
            "pinned_comment": f"📲 1 oder 2? Schreib deine Wahl rein! Rechner im @ecobackde Profil: {BIO_GO_URL}",
        }

    creds = None if dry_run else build_youtube_credentials()

    b2b_cadence = clamp_b2b_shorts_cadence(
        os.environ.get("B2B_SHORTS_CADENCE", DEFAULT_B2B_SHORTS_CADENCE)
    )

    for idx in range(batch_count):
        partner_payload = select_partner_short_payload(
            VERIFIED_DPP_BRANDS_PATH,
            slot_index=idx,
            max_partner_slots_per_day=1,
            history_path=HISTORY_PATH,
        )
        run_index = len(history.get("records") or []) + idx + 1
        item_qa_dir = args.qa_dir / f"short_{idx + 1}"
        final_mp4, meta, plan, qa_report = produce_and_verify_one_short(
            history=history,
            candidates=candidates,
            qa_artifact_dir=item_qa_dir,
            dry_run=dry_run,
            offline_demo_meta=offline_meta,
        )
        plan_category = str(plan.get("topic_domain") or "")
        plan_target_url = str(plan.get("target_url") or BASE_URL)
        use_b2b_dealer_hook = should_run_b2b_dealer_short(
            run_index,
            cadence=b2b_cadence,
            is_partner_slot=(partner_payload is not None),
            category=plan_category,
            slug_or_url=plan_target_url,
        )
        if partner_payload is not None and should_run_b2b_dealer_short(
            b2b_cadence,
            cadence=b2b_cadence,
            is_partner_slot=False,
            category=plan_category,
            slug_or_url=plan_target_url,
        ):
            meta["video_overlay_label"] = partner_payload["video_overlay_label"]
            meta["pinned_comment"] = partner_payload["pinned_comment"]
            meta["partner_spotlight"] = partner_payload
            geo_payload = dict(partner_payload)
            geo_payload.setdefault("is_partner_spotlight", True)
            geo_payload.setdefault("calculator_url", plan_target_url)
            geo_payload.setdefault("topic_domain", plan_category)
        else:
            if use_b2b_dealer_hook:
                b2b_payload = build_b2b_dealer_short_payload(
                    run_index,
                    category=plan_category,
                    slug_or_url=plan_target_url,
                )
                meta["b2b_dealer_hook"] = b2b_payload
                meta["pinned_comment"] = b2b_payload["pinned_comment"]
                existing_desc = str(meta.get("description") or "").rstrip()
                meta["description"] = (
                    f"{existing_desc}\n\n{b2b_payload['description_block_de']}"
                    if existing_desc
                    else b2b_payload["description_block_de"]
                )
            geo_payload = {
                "is_partner_spotlight": False,
                "calculator_url": plan_target_url,
                "topic_domain": plan_category,
                "slug": plan_target_url,
                "title": str(meta.get("title") or ""),
            }

        meta["description"] = append_geo_citation_to_description(
            meta.get("description", ""),
            geo_payload,
            fallback_on_negative_icp=True,
        )

        if dry_run:
            print(
                f"DRY-RUN COMPLETE & ALL 6 QA GATES PASSED: {final_mp4}\n"
                f"  Contact sheet: {qa_report['contact_sheet_path']}\n"
                f"  50% Midpoint thumb: {qa_report.get('midpoint_thumb_path')} (dHash={qa_report.get('thumb_dhash')})"
            )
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

        tiktok_pub_info: dict = {}
        if (
            os.environ.get("ENABLE_TIKTOK_API_PUBLISH", "true").strip().lower() not in {"0", "false", "no", "off"}
            and has_tiktok_api_credentials()
        ):
            try:
                tk_mode = resolve_tiktok_publish_mode(default="auto")
                tiktok_pub_info = publish_tiktok_pack_dir(item_qa_dir / "tiktok_pack", mode=tk_mode)
                print(
                    f"TIKTOK API PUBLISHED (@ecobackde): mode={tiktok_pub_info.get('mode')} | "
                    f"status={tiktok_pub_info.get('status')} | publish_id={tiktok_pub_info.get('publish_id')}"
                )
            except Exception as tk_exc:
                print(f"TikTok API publish skipped/failed (non-fatal; Ready-Pack artifact preserved): {tk_exc}")

        published_at = datetime.now(timezone.utc).isoformat()
        history.setdefault("published_urls", []).append(plan["target_url"])
        record_entry = {
            "video_id": video_id,
            "youtube_url": youtube_url,
            "guide_url": plan["target_url"],
            "short_code": str(plan.get("short_code") or ""),
            "topic_domain": plan["topic_domain"],
            "title": meta["title"],
            "opening_hook": meta["beats"][0],
            "angle_index": plan["angle_index"],
            "creative_index": plan.get("creative_index"),
            "creative_pack": CREATIVE_PACKS[int(plan.get("creative_index") or 0) % len(CREATIVE_PACKS)]["id"],
            "title_formula": meta.get("title_formula"),
            "format_name": meta.get("format_name"),
            "voice": meta.get("voice"),
            "visual_archetype": plan["visual_archetype_id"],
            "duration_sec": qa_report["duration_sec"],
            "qa_score": qa_report["overall_qa_score"],
            "thumb_dhash": qa_report.get("thumb_dhash"),
            "thumb_rgb": qa_report.get("thumb_rgb"),
            "pipeline_version": PIPELINE_VERSION,
            "comment_id": comment_id,
            "published_at": published_at,
        }
        if tiktok_pub_info:
            record_entry["tiktok_publish_id"] = tiktok_pub_info.get("publish_id")
            record_entry["tiktok_publish_mode"] = tiktok_pub_info.get("mode")
            record_entry["tiktok_publish_status"] = tiktok_pub_info.get("status")
        if partner_payload is not None:
            record_entry["is_partner_spotlight"] = True
            record_entry["partner_gtin14"] = partner_payload["gtin14"]
            record_entry["video_overlay_label"] = partner_payload["video_overlay_label"]
            record_partner_spotlight(HISTORY_PATH, partner_payload, published_at=published_at)
        history.setdefault("records", []).append(record_entry)
        save_history(history)
        print(
            f"PUBLISHED VERIFIED CINEMA SHORT: {youtube_url} "
            f"(duration={qa_report['duration_sec']}s, QA={qa_report['overall_qa_score']}/10, dHash={qa_report.get('thumb_dhash')})"
        )


if __name__ == "__main__":
    import sys
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    main()
