#!/usr/bin/env python3
"""Build fast mobile-first YouTube Shorts profile bio hub (site/go.html) & /XX/ short-code redirects.

Served at https://getecoback.com/go (301 -> https://getecoback.com/go.html),
/go-youtube (302 with YouTube campaign tags), and instant static short-code routes
/1.. /18 + /01.. /09 (`site/<num>/index.html`). Uses robots="noindex, follow" so
hub/redirect pages never cannibalize canonical /guide/*.html search rankings.
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent.parent
SITE_DIR = ROOT / "site"
OUT = SITE_DIR / "go.html"
SHORTS_HISTORY = REPO_ROOT / "ecoback_shorts" / "published_history.json"
SHORTS_METRICS = REPO_ROOT / "data" / "ecoback-shorts-metrics.json"
GONE_FILE = ROOT / "tools" / "gone_pages.txt"
CANONICAL = "https://getecoback.com/go.html"
BASE_URL = "https://getecoback.com"
CAMPAIGN_PARAMS = {
    "utm_source": "youtube",
    "utm_medium": "organic_video",
    "utm_campaign": "eco-youtube-bio-01",
}

CARDS = (
    (
        "heizkosten-vergleich",
        "🔥",
        "Heizlüfter, Infrarot oder Klima? (444 € vs. 148 €)",
        "Stromkosten bei gleicher Wärmemenge mit eigenem Strompreis & COP direkt nachrechnen.",
        "/guide/heizkosten-vergleich-rechner.html",
        "eb-hk-calc",
    ),
    (
        "keller-10c",
        "💧",
        "10 °C Keller-Entfeuchter Check",
        "Kompressor vs. Adsorption unter 15 °C — mit echten 10-°C-Prüfwerten und Modellvergleich.",
        "/guide/luftentfeuchter-keller.html",
        "eb-models",
    ),
    (
        "feuchte-entfeuchtung",
        "🌡️",
        "Feuchte & Entfeuchtung (18 °C Schlafzimmer & Keller)",
        "Warum Prospekt-Literwerte täuschen: Taupunkt prüfen und passenden Entfeuchter wählen.",
        "/feuchte-entfeuchtung.html",
        "",
    ),
    (
        "stromkosten",
        "⚡",
        "Stromkosten-Rechner",
        "Watt × Laufzeit × Strompreis: was Entfeuchter, Heizlüfter oder Infrarot pro Tag & Monat kosten.",
        "/guide/stromkosten-rechner.html",
        "",
    ),
    (
        "thermostat-ventil",
        "🌡️",
        "Thermostatventil Kompatibilitäts-Check",
        "M30 × 1,5, Danfoss RA/RAV oder Bridge nötig? Erst Ventil & Zentrale prüfen, dann bestellen.",
        "/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
        "thermostat-start",
    ),
    (
        "infrarot-schreibtisch",
        "🔥",
        "Infrarotheizung am Schreibtisch",
        "Wann 300–600 W mit Steckdosenthermostat sinnvoll sind — und wann sie zur Stromfalle werden.",
        "/guide/infrarotheizung-ratgeber.html",
        "",
    ),
    (
        "thermovorhang-fenster",
        "🪟",
        "Thermovorhang & Fensterabdichtung",
        "Zugluft am Rahmen oder kalte Scheibe? Bahnenbreite messen und Kältebrücken unterscheiden.",
        "/guide/thermovorhang-ratgeber.html",
        "",
    ),
    (
        "koenighaus-p600",
        "🔥",
        "Könighaus P600 Eco (600 W) Check",
        "Echte Stromkosten pro Abend am Schreibtisch mit Steckdosenthermostat bei 29,4–37 ct/kWh.",
        "/guide/koenighaus-p600-eco-infrarotheizung-test.html",
        "",
    ),
    (
        "meaco-dd8l-junior",
        "❄️",
        "Meaco DD8L Junior (10 °C Keller)",
        "Warum Adsorptionsentfeuchter im 8-°C-Keller und Camper Kompressoren schlagen.",
        "/guide/meaco-dd8l-junior-test.html",
        "",
    ),
    (
        "wohnmobil-winter",
        "🚐",
        "Wohnmobil Winter-Feuchtigkeit",
        "Kondenswasser und Schimmel im abgestellten Camper verhindern: Lüften, Salzgranulat & Stromgrenzen.",
        "/guide/wohnmobil-feuchtigkeit-winter.html",
        "",
    ),
)

CURATED_BY_PATH = {path: (cid, icon, title, desc, frag) for cid, icon, title, desc, path, frag in CARDS}


def _tracked_href(path: str, fragment: str, card_id: str) -> str:
    params = dict(CAMPAIGN_PARAMS, utm_content=card_id)
    url = f"{path}?{urllib.parse.urlencode(params)}"
    if fragment:
        url += f"#{fragment}"
    return url


def _load_gone_slugs() -> set[str]:
    gone_slugs: set[str] = set()
    if GONE_FILE.is_file():
        for ln in GONE_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.split("#", 1)[0].strip()
            if s:
                gone_slugs.add(s)
    return gone_slugs


def _icon_for_path(path: str, is_newest: bool = False) -> str:
    if is_newest:
        return "🎬"
    if path in CURATED_BY_PATH:
        return CURATED_BY_PATH[path][1]
    low = path.lower()
    if any(k in low for k in ("heiz", "infrarot", "thermostat")):
        return "🔥"
    if any(k in low for k in ("entfeucht", "feucht", "waesche", "schimmel", "lueften", "fenster")):
        return "💧"
    return "⚡"


def _load_chronological_shorts_entries() -> list[dict]:
    """Load 1-based chronological Shorts entries with deterministic 2-digit `short_code` (`01`..`NN`)."""
    if not SHORTS_HISTORY.is_file():
        return []
    gone_slugs = _load_gone_slugs()
    try:
        data = json.loads(SHORTS_HISTORY.read_text(encoding="utf-8"))
        records = [r for r in (data.get("records") or []) if isinstance(r, dict)]
    except Exception:
        return []

    views_by_vid: dict[str, int] = {}
    status_by_vid: dict[str, str] = {}
    if SHORTS_METRICS.is_file():
        try:
            mdoc = json.loads(SHORTS_METRICS.read_text(encoding="utf-8"))
            for v in (mdoc.get("videos") or []):
                if isinstance(v, dict) and v.get("video_id"):
                    vid = str(v["video_id"]).strip()
                    if isinstance(v.get("views"), int):
                        views_by_vid[vid] = int(v["views"])
                    if v.get("status"):
                        status_by_vid[vid] = str(v["status"])
        except Exception:
            pass

    entries: list[dict] = []
    for idx, rec in enumerate(records, start=1):
        raw_code = str(rec.get("short_code") or "").strip().lstrip("#")
        num = int(raw_code) if raw_code.isdigit() else idx
        short_code = f"{num:02d}"

        guide_url = str(rec.get("guide_url") or "").strip()
        if not guide_url.startswith(f"{BASE_URL}/"):
            continue
        path = urllib.parse.urlsplit(guide_url).path or ""
        if not path or path in {"/", "/index.html", "/go.html"}:
            continue
        slug = Path(path).stem
        if slug in gone_slugs or re.search(r"cbam|eudr", path, re.I):
            continue
        local_html = SITE_DIR / path.lstrip("/")
        if not local_html.is_file():
            continue

        html_txt = local_html.read_text(encoding="utf-8", errors="ignore")
        m_can = re.search(r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']+)["\']', html_txt, re.I)
        canonical_url = m_can.group(1).strip() if m_can else f"{BASE_URL}{path}"

        raw_title = str(rec.get("title") or "").strip()
        clean_title = re.sub(r"#shorts\b", "", raw_title, flags=re.I)
        clean_title = re.sub(r"\s*\|\s*EcoBack.*$", "", clean_title, flags=re.I).strip(" -–·:")
        if not clean_title:
            m_h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_txt, re.I)
            clean_title = re.sub(r"<[^>]+>", "", m_h1.group(1)).strip() if m_h1 else slug

        hook = str(rec.get("opening_hook") or "").strip()
        curated = CURATED_BY_PATH.get(path)
        if hook and not re.search(r"cbam|eudr", hook, re.I):
            desc = hook
        elif curated:
            desc = curated[3]
        else:
            desc = "Direkt zum besprochenen Online-Rechner & Praxis-Check aus dem Short."
        if len(desc) > 115:
            desc = desc[:112].rstrip() + "…"

        vid = str(rec.get("video_id") or "").strip()
        views = views_by_vid.get(vid, 0)
        status = str(rec.get("status") or status_by_vid.get(vid) or "unknown")
        frag = curated[4] if curated else ""

        entries.append(
            {
                "num": num,
                "short_code": short_code,
                "video_id": vid,
                "path": path,
                "fragment": frag,
                "canonical_url": canonical_url,
                "title": clean_title,
                "desc": desc,
                "views": views,
                "status": status,
                "card_id": f"rechner-{short_code}-{slug[:22]}",
            }
        )
    return entries


def _load_latest_shorts_cards(limit: int = 3) -> list[tuple[str, str, str, str, str]]:
    """Return up to `limit` newest unique (card_id, icon, title, desc, path) from published_history.json."""
    entries = _load_chronological_shorts_entries()
    seen_paths: set[str] = set()
    latest: list[tuple[str, str, str, str, str]] = []
    for ent in reversed(entries):
        path = ent["path"]
        if path in seen_paths:
            continue
        seen_paths.add(path)
        icon = "🎬" if len(latest) == 0 else "▶️"
        latest.append((f"latest-{Path(path).stem[:28]}", icon, ent["title"], ent["desc"], path))
        if len(latest) >= limit:
            break
    return latest


def _load_top_winner_cards(
    exclude_paths: set[str], limit: int = 2
) -> tuple[dict[str, int], list[tuple[str, str, str, str, str, int]]]:
    """Return ({guide_path: views}, extra top-winner cards not already in `exclude_paths`)."""
    if not SHORTS_METRICS.is_file():
        return {}, []
    gone_slugs = _load_gone_slugs()

    try:
        doc = json.loads(SHORTS_METRICS.read_text(encoding="utf-8"))
        winners = [w for w in (doc.get("top_winners") or []) if isinstance(w, dict)]
    except Exception:
        return {}, []

    views_by_path: dict[str, int] = {}
    extra_cards: list[tuple[str, str, str, str, str, int]] = []
    for w in winners:
        path = str(w.get("guide_path") or "").strip()
        views = w.get("views")
        if not path or not isinstance(views, int) or views <= 0:
            continue
        views_by_path[path] = max(views_by_path.get(path, 0), views)
        if path in exclude_paths or len(extra_cards) >= limit:
            continue
        slug = Path(path).stem
        if slug in gone_slugs or re.search(r"cbam|eudr", path, re.I):
            continue
        local_html = SITE_DIR / path.lstrip("/")
        if not local_html.is_file():
            continue
        raw_title = str(w.get("title") or "").strip()
        clean_title = re.sub(r"#shorts\b", "", raw_title, flags=re.I)
        clean_title = re.sub(r"\s*\|\s*EcoBack.*$", "", clean_title, flags=re.I).strip(" -–·:") or slug
        desc = f"Meistgesehener Praxis-Check aus unseren @ecobackde Shorts ({views} Aufrufe auf YouTube)."
        extra_cards.append((f"top-{slug[:28]}", "🔥", clean_title, desc, path, views))
    return views_by_path, extra_cards


def render_shortcode_redirect_html(entry: dict) -> str:
    """Render lightweight static instant redirect HTML (`noindex, follow` + `http-equiv=refresh` + `location.replace`)."""
    short_code = entry["short_code"]
    path = entry["path"]
    frag = entry.get("fragment") or ""
    canonical_url = entry["canonical_url"]
    title = entry["title"]
    query = urllib.parse.urlencode(
        {
            "utm_source": "youtube_shorts",
            "utm_medium": "shortcode",
            "utm_campaign": f"rechner_{short_code}",
        }
    )
    target_rel = f"{path}?{query}" + (f"#{frag}" if frag else "")
    js_target = json.dumps(target_rel, ensure_ascii=False)
    return (
        "<!doctype html>\n"
        '<html lang="de">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '<meta name="robots" content="noindex, follow">\n'
        f"<title>Rechner #{escape(short_code)} — Weiterleitung | EcoBack</title>\n"
        f'<link rel="canonical" href="{escape(canonical_url, quote=True)}">\n'
        f'<meta http-equiv="refresh" content="0; url={escape(target_rel, quote=True)}">\n'
        '<link rel="ai-catalog" href="/.well-known/ai-catalog.json">\n'
        f"<script>window.location.replace({js_target});</script>\n"
        "</head>\n"
        '<body style="margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f4f8fb;color:#172531">\n'
        '<main style="max-width:520px;margin:28px auto;padding:0 16px">\n'
        f'<p>Weiterleitung zu <strong>Rechner #{escape(short_code)}</strong>: '
        f'<a href="{escape(target_rel, quote=True)}">{escape(title)} →</a></p>\n'
        "</main>\n"
        '<footer class="eb-footer" style="max-width:520px;margin:24px auto;padding:12px 16px;border-top:1px solid #d8e4ee;font-size:12.5px;color:#526371">'
        '<p class="eco-channel"><a href="https://www.youtube.com/@ecobackde">EcoBack auf YouTube · @ecobackde</a> · '
        '<a href="/go.html">Alle Shorts-Rechner</a> · <a href="/impressum.html">Impressum</a> · '
        '<a href="/datenschutz.html">Datenschutz</a></p></footer>\n'
        "</body>\n"
        "</html>\n"
    )


def write_shortcode_redirects(site_dir: Path = SITE_DIR) -> int:
    """Write `/1/index.html`..`/N/index.html` and zero-padded `/01/index.html`..`/09/index.html`."""
    entries = _load_chronological_shorts_entries()
    written_dirs = 0
    for ent in entries:
        num = int(ent["num"])
        html = render_shortcode_redirect_html(ent)
        dir_names = [str(num), f"{num:02d}"] if num < 10 else [str(num)]
        for dname in dict.fromkeys(dir_names):
            out_file = site_dir / dname / "index.html"
            out_file.parent.mkdir(parents=True, exist_ok=True)
            if not out_file.is_file() or out_file.read_text(encoding="utf-8") != html:
                out_file.write_text(html, encoding="utf-8")
            written_dirs += 1
    return written_dirs


TAG = "getecoback-21"
VERIFIED_SHORTS_PICKS = (
    ("ir600", "B0BWFPKH28", "Könighaus P600 Eco (600 W)", "Infrarot-Zonenwärme am Sitzplatz inkl. Steckdosenthermostat"),
    ("stadler-anna", "B005HGD9J6", "Stadler Form Anna (A-021E)", "Keramik-Heizlüfter (1.200 / 2.000 W) mit Thermostat für kurze Einsätze"),
    ("pm-231-e", "B007459MH6", "Brennenstuhl Primera-Line PM 231 E", "Reale Watt, Taktung & kWh-Kosten direkt an der Steckdose messen"),
    ("meaco-two-12", "B0D2Q8DF1M", "MeacoDry Arete Two 12L", "Wohnraum & Keller · 1,97 L/Tag bei 10 °C / 60 % RH"),
    ("dd8l-junior", "B085D9N28F", "Meaco DD8L Junior", "Adsorption ohne Kompressor · kalter Keller & Camper"),
    ("ttk-53-e", "B08T9HDMCZ", "Trotec TTK 53 E", "Kompressorgerät (240 W) · Räume bis 31 m²"),
    ("fritz-302", "B0G2T5J493", "FRITZ!Smart Thermo 302", "DECT-ULE Heizkörperthermostat für FRITZ!Box"),
    ("tfa-30505501", "B09T3K8HFN", "TFA Thermo-Hygrometer 30.5055.01", "Erst Temperatur & relative Feuchte am Messort prüfen"),
)


def _render_numbered_card(
    ent: dict,
    *,
    is_pinned: bool = False,
    status_pill: str = "",
) -> str:
    short_code = ent["short_code"]
    card_id = ent["card_id"]
    href = escape(_tracked_href(ent["path"], ent.get("fragment") or "", card_id), quote=True)
    cls = "go-card go-card-latest" if is_pinned else "go-card"
    icon = _icon_for_path(ent["path"], is_newest=(status_pill.startswith("NEU")))
    extra_pill = f'<span class="go-new-pill">{escape(status_pill)}</span>' if status_pill else ""
    return (
        f'<a class="{cls}" id="rechner-{escape(short_code, quote=True)}" href="{href}" '
        f'data-go-card="{escape(card_id, quote=True)}" data-rechner-code="{escape(short_code, quote=True)}">'
        f'<span class="go-icon" aria-hidden="true">{icon}</span>'
        f'<span class="go-body">'
        f'<span class="go-badges"><strong class="go-code-badge">Rechner #{escape(short_code)}</strong>{extra_pill}</span>'
        f'<strong class="go-card-title">{escape(ent["title"])}</strong>'
        f'<span>{escape(ent["desc"])}</span>'
        f'</span>'
        f'<span class="go-arrow" aria-hidden="true">→</span></a>'
    )


def render() -> str:
    entries = _load_chronological_shorts_entries()
    newest_num = entries[-1]["num"] if entries else 0

    views_by_path, _ = _load_top_winner_cards(exclude_paths=set(), limit=5)
    for ent in entries:
        ent["max_views"] = max(ent.get("views") or 0, views_by_path.get(ent["path"], 0))
    top_views = max((ent["max_views"] for ent in entries), default=0)

    # Pinned top rail: newest 3 Shorts + top viral winners (>= 200 views), keeping newest #1 and #1 viral winner at top
    newest_three = list(reversed(entries[-3:]))
    pinned_entries: list[dict] = []
    pinned_nums: set[int] = set()
    for ent in newest_three:
        if ent["num"] not in pinned_nums:
            pinned_entries.append(ent)
            pinned_nums.add(ent["num"])

    viral_sorted = sorted(
        [e for e in entries if e["max_views"] >= 150 and e["num"] not in pinned_nums],
        key=lambda e: (-e["max_views"], -e["num"]),
    )
    for ent in viral_sorted[:2]:
        pinned_entries.append(ent)
        pinned_nums.add(ent["num"])

    latest_items: list[str] = []
    for ent in pinned_entries:
        v_cnt = ent["max_views"]
        if ent["num"] == newest_num and v_cnt >= 200 and v_cnt == top_views:
            pill = "NEU · TOP-SHORT"
        elif ent["num"] == newest_num:
            pill = "NEU"
        elif v_cnt >= 200 and v_cnt == top_views:
            pill = f"TOP-SHORT · {v_cnt} Aufrufe"
        elif v_cnt >= 150 and ent not in newest_three:
            pill = f"BELIEBT · {v_cnt} Aufrufe"
        else:
            pill = ""
        latest_items.append(_render_numbered_card(ent, is_pinned=True, status_pill=pill))

    max_code_str = f"{newest_num:02d}" if newest_num else "18"
    latest_block = ""
    if latest_items:
        latest_block = (
            '<section class="go-latest" aria-labelledby="go-latest-title">'
            '<div class="go-picks-head">'
            '<h2 id="go-latest-title">🎬 Neu aus unseren aktuellen Shorts</h2>'
            '<span class="go-ad">Oben angepinnt · 1-Klick</span>'
            "</div>"
            f'<nav class="go-list" aria-label="Aktuelle YouTube Shorts">{"".join(latest_items)}</nav>'
            "</section>"
        )

    # Remaining chronological Shorts cards (every `.go-card` on go.html carries a bold `Rechner #XX` badge!)
    remaining_entries = [e for e in reversed(entries) if e["num"] not in pinned_nums]
    card_items = [_render_numbered_card(ent, is_pinned=False) for ent in remaining_entries]

    pick_items = []
    for pick_id, asin, model_name, use_case in VERIFIED_SHORTS_PICKS:
        amz_url = f"https://www.amazon.de/dp/{asin}?tag={TAG}"
        pick_items.append(
            f'<div class="go-pick">'
            f'<div class="go-pick-txt"><strong>{escape(model_name)}</strong><span>{escape(use_case)}</span></div>'
            f'<a class="go-pick-cta" href="{escape(amz_url, quote=True)}" target="_blank" rel="sponsored nofollow noopener" '
            f'data-go-pick="{escape(pick_id, quote=True)}" data-affiliate-event="affiliate_outbound_click" '
            f'data-store-tag="{TAG}" data-slot="hero" data-slug="{escape(pick_id, quote=True)}">'
            f"Aktuellen Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a>"
            f"</div>"
        )

    code_map_js = json.dumps(
        {
            ent["short_code"]: _tracked_href(ent["path"], ent.get("fragment") or "", ent["card_id"])
            for ent in entries
        },
        ensure_ascii=False,
    )

    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, follow">
<title>Alle Tools &amp; Checks aus unseren Shorts (Rechner #01–#{max_code_str}) | EcoBack</title>
<meta name="description" content="Direkte Links zu den Rechnern #01–#{max_code_str} und Checklisten von @ecobackde: Heizkosten-Vergleich, 10-°C-Kellercheck, Stromkosten &amp; Thermostat-Check.">
<link rel="canonical" href="{CANONICAL}">
<meta property="og:type" content="website">
<meta property="og:title" content="Alle Tools &amp; Checks aus unseren Shorts | EcoBack">
<meta property="og:description" content="Direkt zum passenden Rechner #01–#{max_code_str} aus den @ecobackde YouTube Shorts — kostenlos &amp; ohne Anmeldung.">
<meta property="og:url" content="{CANONICAL}">
<meta name="theme-color" content="#0a4d7a">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>
  :root {{ --brand:#0a4d7a; --accent:#0f6ba8; --bg:#f4f8fb; --card:#ffffff; --line:#d8e4ee; --ink:#172531; --muted:#526371; }}
  * {{ box-sizing:border-box; }}
  html, body {{ margin:0; max-width:100%; overflow-x:hidden; font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); }}
  .go-top {{ background:var(--brand); color:#fff; padding:18px 14px 20px; text-align:center; }}
  .go-brand {{ display:inline-block; color:#fff; text-decoration:none; font-weight:800; font-size:15px; opacity:.94; margin-bottom:6px; }}
  .go-top h1 {{ margin:0 0 6px; font-size:21px; line-height:1.25; }}
  .go-top p {{ margin:0 auto; max-width:46ch; font-size:14px; color:rgba(255,255,255,.9); }}
  .go-jump {{ margin:12px auto 0; max-width:420px; display:flex; gap:8px; align-items:center; justify-content:center; flex-wrap:wrap; }}
  .go-jump input {{ flex:1 1 160px; min-width:0; min-height:44px; padding:8px 12px; border-radius:10px; border:1.5px solid rgba(255,255,255,.4); background:#fff; color:var(--ink); font-size:16px; font-weight:600; }}
  .go-jump button {{ flex:0 0 auto; min-height:44px; padding:8px 14px; border-radius:10px; border:0; background:#facc15; color:#0f172a; font-size:14.5px; font-weight:800; cursor:pointer; }}
  main {{ max-width:560px; margin:0 auto; padding:16px 12px 28px; }}
  .go-latest {{ margin:0 0 18px; padding:13px 12px; background:#eaf4fc; border:1.5px solid #9dc6e6; border-radius:14px; }}
  .go-card-latest {{ border-color:#b8d7ef; }}
  .go-badges {{ display:flex; flex-wrap:wrap; align-items:center; gap:6px; margin-bottom:4px; }}
  .go-code-badge {{ display:inline-flex; align-items:center; padding:2px 8px; border-radius:7px; background:#0a4d7a; color:#facc15; font-size:12px; font-weight:800; letter-spacing:.01em; line-height:1.35; }}
  .go-new-pill {{ display:inline-flex; align-items:center; padding:2px 7px; border-radius:6px; background:#075444; color:#fff; font-size:11px; font-weight:800; line-height:1.35; }}
  .go-picks {{ margin:0 0 18px; padding:13px 12px; background:#fff; border:1px solid var(--line); border-radius:14px; box-shadow:0 2px 6px rgba(10,77,122,.05); }}
  .go-picks-head {{ display:flex; justify-content:space-between; align-items:baseline; gap:6px 10px; flex-wrap:wrap; margin-bottom:9px; }}
  .go-picks-head h2 {{ margin:0; font-size:16px; color:var(--brand); }}
  .go-ad {{ font-size:11.5px; color:var(--muted); }}
  .go-pick-grid {{ display:flex; flex-direction:column; gap:9px; }}
  .go-pick {{ padding:10px 11px; border:1px solid #e3edf5; border-radius:10px; background:#f9fcfe; }}
  .go-pick-txt strong {{ display:block; font-size:14.5px; color:var(--ink); overflow-wrap:anywhere; }}
  .go-pick-txt span {{ display:block; font-size:12.5px; color:var(--muted); margin:2px 0 7px; overflow-wrap:anywhere; }}
  .go-pick-cta {{ display:inline-flex; align-items:center; justify-content:center; width:100%; min-height:44px; padding:8px 11px; border-radius:8px; background:#075444; color:#fff; font-weight:700; font-size:13px; text-decoration:none; text-align:center; line-height:1.3; }}
  .go-pick-cta:hover,.go-pick-cta:focus-visible {{ background:#053f33; outline:none; }}
  .go-picks-disc {{ margin:9px 0 0; font-size:11.5px; color:var(--muted); }}
  .go-section-h {{ margin:0 0 9px; font-size:15.5px; color:var(--brand); }}
  .go-list {{ display:flex; flex-direction:column; gap:10px; }}
  .go-card {{ display:flex; align-items:center; gap:10px; min-height:68px; padding:12px; background:var(--card); border:1px solid var(--line); border-radius:14px; text-decoration:none; color:var(--ink); box-shadow:0 2px 6px rgba(10,77,122,.05); transition:border-color .15s,transform .12s; max-width:100%; }}
  .go-card:hover,.go-card:focus-visible {{ border-color:var(--accent); transform:translateY(-1px); outline:none; }}
  .go-icon {{ flex:0 0 38px; height:38px; border-radius:10px; background:#eaf4fc; display:flex; align-items:center; justify-content:center; font-size:20px; }}
  .go-body {{ flex:1 1 auto; min-width:0; overflow-wrap:anywhere; }}
  .go-card-title {{ display:block; font-size:15px; line-height:1.3; color:var(--brand); margin-bottom:2px; }}
  .go-body > span:last-child {{ display:block; font-size:12.8px; line-height:1.4; color:var(--muted); }}
  .go-arrow {{ flex:0 0 auto; font-weight:800; color:var(--accent); font-size:17px; }}
  .go-more {{ margin-top:18px; display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
  .go-pill {{ display:flex; align-items:center; justify-content:center; min-height:44px; padding:10px 11px; border-radius:11px; background:#fff; border:1px solid var(--line); color:var(--brand); font-weight:700; font-size:13.5px; text-decoration:none; text-align:center; overflow-wrap:anywhere; }}
  .go-pill:hover {{ border-color:var(--accent); }}
  .go-instant {{ margin:0 0 18px; padding:14px 13px; background:#fff; border:1.5px solid var(--accent); border-radius:14px; box-shadow:0 3px 10px rgba(10,77,122,.08); }}
  .go-instant h2 {{ margin:0 0 4px; font-size:16.5px; color:var(--brand); }}
  .go-instant-sub {{ margin:0 0 10px; font-size:13px; color:var(--muted); }}
  .go-presets {{ display:flex; flex-wrap:wrap; gap:7px; margin-bottom:10px; }}
  .go-preset-btn {{ flex:1 1 140px; min-height:44px; padding:7px 10px; border-radius:9px; border:1px solid #b8d7ef; background:#f4f9fd; color:var(--brand); font-size:12.8px; font-weight:700; cursor:pointer; text-align:center; }}
  .go-preset-btn.is-active {{ background:var(--brand); color:#fff; border-color:var(--brand); }}
  .go-ic-grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:8px; margin-bottom:10px; }}
  .go-ic-field label {{ display:block; font-size:11.8px; font-weight:700; color:var(--muted); margin-bottom:3px; }}
  .go-ic-field input {{ width:100%; min-height:44px; padding:6px 9px; border-radius:8px; border:1px solid var(--line); font-size:15px; font-weight:700; color:var(--ink); background:#fff; }}
  .go-ic-res {{ padding:10px 11px; border-radius:10px; background:#eaf4fc; border:1px solid #b8d7ef; font-size:13.8px; line-height:1.45; color:var(--ink); }}
  .go-ic-res strong {{ color:#0a4d7a; font-size:15.5px; }}
  .go-ic-links {{ margin-top:10px; display:grid; grid-template-columns:1fr 1fr; gap:8px; }}
  .go-picks {{ margin:22px 0 0; padding:13px 12px; background:#fff; border:1px solid var(--line); border-radius:14px; box-shadow:0 2px 6px rgba(10,77,122,.05); }}
  .go-note {{ margin:16px 0 0; font-size:12.5px; color:var(--muted); text-align:center; }}
  footer {{ max-width:560px; margin:0 auto; padding:16px 14px 34px; border-top:1px solid var(--line); text-align:center; font-size:12.5px; color:var(--muted); }}
  footer a {{ color:var(--accent); text-decoration:none; }}
  footer a:hover {{ text-decoration:underline; }}
  @media (max-width: 420px) {{
    .go-more, .go-ic-links {{ grid-template-columns:1fr; }}
    .go-ic-grid {{ grid-template-columns:1fr; }}
    .go-card {{ padding:11px 10px; gap:8px; }}
    .go-icon {{ flex:0 0 34px; height:34px; font-size:18px; }}
  }}
</style>
</head>
<body>
<header class="go-top">
  <a class="go-brand" href="/">❄️ EcoBack · @ecobackde</a>
  <h1>Winter-Strom &amp; Entfeuchter sofort nachrechnen</h1>
  <p>Direkt hier mit eigenem <strong>ct/kWh-Tarif</strong> testen — oder deine <strong>Rechner-Nummer (#01–#{max_code_str})</strong> aus dem Short öffnen.</p>
  <form class="go-jump" id="go-code-form" action="/go.html" method="get" novalidate>
    <input id="go-code-input" name="code" type="text" inputmode="numeric" pattern="[0-9# ]*" maxlength="4" placeholder="Rechner-# (z. B. {max_code_str})" aria-label="Rechner-Nummer eingeben">
    <button type="submit">Öffnen →</button>
  </form>
</header>
<main>
  <section class="go-instant" id="go-instant-calc" aria-labelledby="go-ic-title">
    <h2 id="go-ic-title">⚡ 3-Sekunden-Sofortrechner (ohne Anmeldung)</h2>
    <p class="go-instant-sub">Wähle ein Gerät aus dem Video oder trage Watt, Laufzeit &amp; deinen Strompreis ein:</p>
    <div class="go-presets" role="group" aria-label="Geräte-Schnellwahl">
      <button type="button" class="go-preset-btn is-active" data-preset-w="2000" data-preset-h="4" data-preset-mode="heat">🔥 2.000 W Heizlüfter</button>
      <button type="button" class="go-preset-btn" data-preset-w="667" data-preset-h="4" data-preset-mode="cop3">❄️ Split-Klima (COP 3)</button>
      <button type="button" class="go-preset-btn" data-preset-w="240" data-preset-h="8" data-preset-mode="dehum">💧 Keller-Entfeuchter</button>
    </div>
    <div class="go-ic-grid">
      <div class="go-ic-field">
        <label for="go-ic-watt">Aufnahme (Watt)</label>
        <input id="go-ic-watt" type="number" inputmode="numeric" min="10" max="5000" step="10" value="2000">
      </div>
      <div class="go-ic-field">
        <label for="go-ic-hours">Stunden / Tag</label>
        <input id="go-ic-hours" type="number" inputmode="decimal" min="0.5" max="24" step="0.5" value="4">
      </div>
      <div class="go-ic-field">
        <label for="go-ic-ct">Tarif (ct/kWh)</label>
        <input id="go-ic-ct" type="number" inputmode="decimal" min="10" max="80" step="0.5" value="37">
      </div>
    </div>
    <div class="go-ic-res" id="go-ic-out" role="status" aria-live="polite">
      Monat (30 Tage): <strong>88,80 €</strong> · 5-Monats-Winter: <strong>444,00 €</strong><br>
      <span>Vergleich gleiche Wärme mit Split-Klima (COP 3): <strong>148,00 €</strong> → <strong>296,00 €</strong> Ersparnis.</span>
    </div>
    <div class="go-ic-links">
      <a class="go-pill" href="/leaderboard/tco-entfeuchter-2026.html?utm_source=youtube&amp;utm_medium=organic_video&amp;utm_campaign=eco-youtube-bio-01&amp;utm_content=instant-tco-leaderboard" data-go-card="instant-tco-leaderboard">🏆 12 Entfeuchter 3-Jahres-TCO →</a>
      <a class="go-pill" href="/guide/heizkosten-vergleich-rechner.html?utm_source=youtube&amp;utm_medium=organic_video&amp;utm_campaign=eco-youtube-bio-01&amp;utm_content=instant-heizkosten#eb-hk-calc" data-go-card="instant-heizkosten">🔥 Detail-Heizvergleich →</a>
    </div>
  </section>
  {latest_block}
  <h2 class="go-section-h">📐 Alle Shorts-Rechner (#01–#{max_code_str})</h2>
  <nav class="go-list" aria-label="Themen aus den YouTube Shorts">
    {"".join(card_items)}
  </nav>
  <div class="go-more">
    <a class="go-pill" href="/guide/luftentfeuchter-keller.html">💧 10-°C-Keller Entfeuchter</a>
    <a class="go-pill" href="/guide/stromkosten-rechner.html">⚡ Stromkosten-Rechner</a>
    <a class="go-pill" href="/produkte.html">📦 Alle 48 Geräte-Checks</a>
    <a class="go-pill" href="/winter-energiesparen.html">❄️ Winter-Übersicht</a>
  </div>
  <!--EB_GO_VERIFIED--><section class="go-picks" aria-labelledby="go-picks-title">
    <div class="go-picks-head">
      <h2 id="go-picks-title">Geprüfte Geräte aus den Shorts</h2>
      <span class="go-ad">Anzeige · Affiliate-Links *</span>
    </div>
    <div class="go-pick-grid">
      {"".join(pick_items)}
    </div>
    <p class="go-picks-disc">* Als Amazon-Partner verdient EcoBack an qualifizierten Käufen. Herstellerdaten ohne eigene Labortests; maßgeblich sind Preis und Verfügbarkeit beim Händler.</p>
  </section><!--/EB_GO_VERIFIED-->
  <p class="go-note">Unabhängige Orientierung anhand verlinkter Hersteller- und Behördenquellen. Unsere Ratgeber finanzieren sich über gekennzeichnete Affiliate-Links.</p>
</main>
<footer class="eb-footer">
  <p class="eco-channel"><a href="https://www.youtube.com/@ecobackde">EcoBack auf YouTube · @ecobackde</a> · <a href="/">Startseite</a> · <a href="/tools.html">Alle Rechner</a></p>
  <p><a href="/wie-wir-empfehlen.html">Wie wir empfehlen</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/impressum.html">Impressum</a></p>
</footer>
<script>
(function(){{
  var CODE_MAP = {code_map_js};
  var q = new URLSearchParams(location.search);
  var refHost = "";
  try {{ if (document.referrer) refHost = new URL(document.referrer).hostname || ""; }} catch (e) {{}}
  var rawSrc = (q.get("utm_source") || "").toLowerCase();
  var channel = rawSrc === "tiktok" ? "tiktok" : (rawSrc === "youtube" ? "youtube" : (/(^|\\.)tiktok\\.com$/i.test(refHost) ? "tiktok" : (/(^|\\.)(youtube\\.com|youtu\\.be)$/i.test(refHost) ? "youtube" : "bio_direct")));
  var camp = channel === "tiktok" ? "eco-tiktok-bio-01" : "eco-youtube-bio-01";
  var pickSrc = channel === "tiktok" ? "go_tiktok_pick" : "go_shorts_pick";
  if (channel === "tiktok") {{
    document.querySelectorAll("a.go-card[href], .go-ic-links a[href]").forEach(function(a){{
      try {{
        var u = new URL(a.getAttribute("href"), location.origin);
        u.searchParams.set("utm_source", "tiktok");
        u.searchParams.set("utm_medium", "social");
        u.searchParams.set("utm_campaign", "eco-dach-catalog-01");
        a.setAttribute("href", u.pathname + u.search + u.hash);
      }} catch (e) {{}}
    }});
  }}
  var wIn = document.getElementById("go-ic-watt");
  var hIn = document.getElementById("go-ic-hours");
  var cIn = document.getElementById("go-ic-ct");
  var outBox = document.getElementById("go-ic-out");
  var activeMode = "heat";
  function fmtEur(v) {{ return v.toFixed(2).replace(".", ",") + " €"; }}
  function updateInstantCalc() {{
    if (!wIn || !hIn || !cIn || !outBox) return;
    var w = Math.max(1, parseFloat(wIn.value) || 0);
    var h = Math.max(0.1, Math.min(24, parseFloat(hIn.value) || 0));
    var ct = Math.max(1, parseFloat(cIn.value) || 0);
    var dayEur = (w / 1000) * h * (ct / 100);
    var monthEur = dayEur * 30;
    var winterEur = dayEur * 150;
    var extra = "";
    if (activeMode === "dehum") {{
      var threeYr = winterEur * 3;
      extra = "<span>3-Jahres-Stromkosten im Kellerbetrieb (3 × 150 Tage): <strong>" + fmtEur(threeYr) + "</strong>.</span>";
    }} else if (w >= 1000) {{
      var cop3 = winterEur / 3;
      extra = "<span>Gleiche Wärme mit Split-Klima (COP 3): <strong>" + fmtEur(cop3) + "</strong> → <strong>" + fmtEur(winterEur - cop3) + "</strong> Ersparnis.</span>";
    }} else {{
      extra = "<span>Tageskosten bei " + h.toString().replace(".", ",") + " h Laufzeit: <strong>" + fmtEur(dayEur) + " / Tag</strong>.</span>";
    }}
    outBox.innerHTML = "Monat (30 Tage): <strong>" + fmtEur(monthEur) + "</strong> · 5-Monats-Winter: <strong>" + fmtEur(winterEur) + "</strong><br>" + extra;
  }}
  document.querySelectorAll(".go-preset-btn").forEach(function(btn){{
    btn.addEventListener("click", function(){{
      document.querySelectorAll(".go-preset-btn").forEach(function(b){{ b.classList.remove("is-active"); }});
      btn.classList.add("is-active");
      activeMode = btn.getAttribute("data-preset-mode") || "heat";
      if (wIn) wIn.value = btn.getAttribute("data-preset-w") || "2000";
      if (hIn) hIn.value = btn.getAttribute("data-preset-h") || "4";
      updateInstantCalc();
    }});
  }});
  [wIn, hIn, cIn].forEach(function(el){{
    if (el) el.addEventListener("input", updateInstantCalc);
  }});
  function normCode(raw) {{
    var d = String(raw || "").replace(/[^0-9]/g, "");
    if (!d) return "";
    var n = parseInt(d, 10);
    if (!n || n < 1) return "";
    return n < 10 ? ("0" + n) : String(n);
  }}
  function withAuditParams(target) {{
    try {{
      var u = new URL(target, location.origin);
      ["__probe","__ci","ci","qa","__qa","ci_audit"].forEach(function(k) {{
        if (q.has(k)) u.searchParams.set(k, q.get(k) || "1");
      }});
      if (q.get("utm_source") === "verify") u.searchParams.set("utm_source", "verify");
      return u.pathname + u.search + u.hash;
    }} catch (e) {{
      return target;
    }}
  }}
  var jumpParam = normCode(q.get("code") || location.hash);
  if (jumpParam && CODE_MAP[jumpParam]) {{
    window.location.replace(withAuditParams(CODE_MAP[jumpParam]));
    return;
  }}
  var form = document.getElementById("go-code-form");
  var inp = document.getElementById("go-code-input");
  if (form && inp) {{
    form.addEventListener("submit", function(ev){{
      ev.preventDefault();
      var c = normCode(inp.value);
      if (c && CODE_MAP[c]) {{
        send("shortcode_jump", {{c: camp, s: channel, code: c}});
        window.location.assign(withAuditParams(CODE_MAP[c]));
      }} else if (c) {{
        var el = document.getElementById("rechner-" + c);
        if (el) el.scrollIntoView({{behavior: "smooth", block: "center"}});
      }}
    }});
  }}
  function excluded() {{
    if (window.__probe || navigator.webdriver || navigator.doNotTrack === "1" || navigator.globalPrivacyControl === true) return true;
    if (["__probe","__ci","ci","qa","__qa","ci_audit"].some(function(k){{ return q.has(k); }}) || q.get("utm_source") === "verify") return true;
    try {{ if (localStorage.getItem("fleet_ga4_choice_v1") === "denied") return true; }} catch (e) {{ return true; }}
    return false;
  }}
  function send(name, meta) {{
    if (excluded() || !navigator.sendBeacon) return;
    try {{
      navigator.sendBeacon("/api/ev", new Blob([JSON.stringify({{
        n: name,
        p: "/go.html",
        r: refHost,
        m: meta
      }})], {{type: "application/json"}}));
    }} catch (e) {{}}
  }}
  send("page_view", {{c: camp, s: channel}});
  document.querySelectorAll("[data-go-card]").forEach(function(el){{
    el.addEventListener("click", function(){{
      var card = el.getAttribute("data-go-card") || "";
      send("bio_card_click", {{c: camp, s: channel, card: card}});
      if (!excluded() && typeof window.gtag === "function") {{
        window.gtag("event", "bio_card_click", {{card: card, source: channel}});
      }}
    }});
  }});
  document.querySelectorAll("[data-go-pick]").forEach(function(el){{
    el.addEventListener("click", function(){{
      var pick = el.getAttribute("data-go-pick") || "";
      send("affiliate_click", {{source: pickSrc, pick: pick, link_url: el.href}});
      if (!excluded() && typeof window.gtag === "function") {{
        window.gtag("event", "affiliate_click", {{source: pickSrc, link_url: el.href}});
      }}
    }});
  }});
}})();
</script>
</body>
</html>
"""


def main() -> int:
    redirect_count = write_shortcode_redirects(SITE_DIR)
    html = render()
    if OUT.exists():
        prev = OUT.read_text(encoding="utf-8", errors="ignore")
        preserved_parts = []
        for m_ext in re.finditer(
            r'<script\b[^>]*\bsrc="(?:/analytics-assets/consent\.mjs[^"]*|/assets/winter-cro\.js|/eco-engagement\.mjs[^"]*)"[^>]*></script>',
            prev,
        ):
            tag = m_ext.group(0)
            if tag not in html and tag not in preserved_parts:
                preserved_parts.append(tag)
        if preserved_parts:
            html = html.replace("</body>", "\n" + "\n".join(preserved_parts) + "\n</body>", 1)
    assert "<!--EB_TRACK-->" not in html, "go.html must not embed unguarded duplicate EB_TRACK"
    assert html.count('send("page_view", {c: camp, s: channel})') == 1, "go.html must contain exactly 1 inline page_view beacon"
    if not OUT.exists() or OUT.read_text(encoding="utf-8") != html:
        OUT.write_text(html, encoding="utf-8")
    entries = _load_chronological_shorts_entries()
    print(
        f"build_go_hub: wrote {OUT.relative_to(ROOT)} "
        f"({len(entries)} numbered Rechner #XX cards, {redirect_count} static /<num>/index.html redirects)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
