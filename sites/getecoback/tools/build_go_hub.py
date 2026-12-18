#!/usr/bin/env python3
"""Build fast mobile-first YouTube Shorts profile bio hub (site/go.html).

Served at https://getecoback.com/go (301 -> https://getecoback.com/go.html) and
/go-youtube (302 with YouTube campaign tags). Uses robots="noindex, follow" so
it never cannibalizes canonical /guide/*.html search rankings.
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ROOT.parent.parent
OUT = ROOT / "site" / "go.html"
SHORTS_HISTORY = REPO_ROOT / "ecoback_shorts" / "published_history.json"
GONE_FILE = ROOT / "tools" / "gone_pages.txt"
CANONICAL = "https://getecoback.com/go.html"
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


def _tracked_href(path: str, fragment: str, card_id: str) -> str:
    params = dict(CAMPAIGN_PARAMS, utm_content=card_id)
    url = f"{path}?{urllib.parse.urlencode(params)}"
    if fragment:
        url += f"#{fragment}"
    return url


def _load_latest_shorts_cards(limit: int = 3) -> list[tuple[str, str, str, str, str]]:
    """Return up to `limit` newest unique (card_id, icon, title, desc, path) from published_history.json."""
    if not SHORTS_HISTORY.is_file():
        return []
    gone_slugs: set[str] = set()
    if GONE_FILE.is_file():
        for ln in GONE_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.split("#", 1)[0].strip()
            if s:
                gone_slugs.add(s)

    try:
        data = json.loads(SHORTS_HISTORY.read_text(encoding="utf-8"))
        records = [r for r in (data.get("records") or []) if isinstance(r, dict)]
    except Exception:
        return []

    seen_paths: set[str] = set()
    latest: list[tuple[str, str, str, str, str]] = []
    for rec in reversed(records):
        guide_url = str(rec.get("guide_url") or "").strip()
        if not guide_url.startswith("https://getecoback.com/"):
            continue
        path = urllib.parse.urlsplit(guide_url).path or ""
        if not path or path in {"/", "/index.html", "/go.html"} or path in seen_paths:
            continue
        slug = Path(path).stem
        if slug in gone_slugs or re.search(r"cbam|eudr", path, re.I):
            continue
        local_html = ROOT / "site" / path.lstrip("/")
        if not local_html.is_file():
            continue

        raw_title = str(rec.get("title") or "").strip()
        clean_title = re.sub(r"#shorts\b", "", raw_title, flags=re.I)
        clean_title = re.sub(r"\s*\|\s*EcoBack.*$", "", clean_title, flags=re.I).strip(" -–·:")
        if not clean_title:
            html_txt = local_html.read_text(encoding="utf-8", errors="ignore")
            m_h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_txt, re.I)
            clean_title = re.sub(r"<[^>]+>", "", m_h1.group(1)).strip() if m_h1 else slug

        hook = str(rec.get("opening_hook") or "").strip()
        desc = hook if (hook and not re.search(r"cbam|eudr", hook, re.I)) else "Direkt zum besprochenen Online-Rechner & Praxis-Check aus dem aktuellen Short."
        if len(desc) > 115:
            desc = desc[:112].rstrip() + "…"

        seen_paths.add(path)
        card_id = f"latest-{slug[:28]}"
        icon = "🎬" if len(latest) == 0 else "▶️"
        latest.append((card_id, icon, clean_title, desc, path))
        if len(latest) >= limit:
            break
    return latest


SHORTS_METRICS = REPO_ROOT / "data" / "ecoback-shorts-metrics.json"


def _load_top_winner_cards(
    exclude_paths: set[str], limit: int = 1
) -> tuple[dict[str, int], list[tuple[str, str, str, str, str, int]]]:
    """Return ({guide_path: views}, extra top-winner cards not already in `exclude_paths`)."""
    if not SHORTS_METRICS.is_file():
        return {}, []
    gone_slugs: set[str] = set()
    if GONE_FILE.is_file():
        for ln in GONE_FILE.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.split("#", 1)[0].strip()
            if s:
                gone_slugs.add(s)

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
        local_html = ROOT / "site" / path.lstrip("/")
        if not local_html.is_file():
            continue
        raw_title = str(w.get("title") or "").strip()
        clean_title = re.sub(r"#shorts\b", "", raw_title, flags=re.I)
        clean_title = re.sub(r"\s*\|\s*EcoBack.*$", "", clean_title, flags=re.I).strip(" -–·:") or slug
        desc = f"Meistgesehener Praxis-Check aus unseren @ecobackde Shorts ({views} Aufrufe auf YouTube)."
        extra_cards.append((f"top-{slug[:28]}", "🔥", clean_title, desc, path, views))
    return views_by_path, extra_cards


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


def render() -> str:
    latest_shorts = _load_latest_shorts_cards(limit=3)
    latest_paths = {p for _, _, _, _, p in latest_shorts}
    views_by_path, pinned_winners = _load_top_winner_cards(exclude_paths=latest_paths, limit=1)
    for _, _, _, _, p, _ in pinned_winners:
        latest_paths.add(p)

    top_views = max(views_by_path.values(), default=0)
    latest_items = []
    for idx, (card_id, icon, title, desc, path) in enumerate(latest_shorts):
        href = escape(_tracked_href(path, "", card_id), quote=True)
        v_cnt = views_by_path.get(path, 0)
        if idx == 0 and v_cnt >= 200 and v_cnt == top_views:
            badge_tag = '<span class="go-new-pill">NEU · TOP-SHORT</span> '
        elif idx == 0:
            badge_tag = '<span class="go-new-pill">NEU</span> '
        elif v_cnt >= 200 and v_cnt == top_views:
            badge_tag = '<span class="go-new-pill">TOP-SHORT</span> '
        else:
            badge_tag = ""
        latest_items.append(
            f'<a class="go-card go-card-latest" href="{href}" data-go-card="{escape(card_id, quote=True)}">'
            f'<span class="go-icon" aria-hidden="true">{icon}</span>'
            f'<span class="go-body"><strong>{badge_tag}{escape(title)}</strong><span>{escape(desc)}</span></span>'
            f'<span class="go-arrow" aria-hidden="true">→</span></a>'
        )

    for card_id, icon, title, desc, path, _views in pinned_winners:
        href = escape(_tracked_href(path, "", card_id), quote=True)
        latest_items.append(
            f'<a class="go-card go-card-latest" href="{href}" data-go-card="{escape(card_id, quote=True)}">'
            f'<span class="go-icon" aria-hidden="true">{icon}</span>'
            f'<span class="go-body"><strong><span class="go-new-pill">BELIEBT</span> {escape(title)}</strong><span>{escape(desc)}</span></span>'
            f'<span class="go-arrow" aria-hidden="true">→</span></a>'
        )

    latest_block = ""
    if latest_items:
        latest_block = (
            '<section class="go-latest" aria-labelledby="go-latest-title">'
            '<div class="go-picks-head">'
            '<h2 id="go-latest-title">🎬 Neu aus unseren aktuellen Shorts</h2>'
            '<span class="go-ad">1-Klick zum Rechner</span>'
            '</div>'
            f'<nav class="go-list" aria-label="Aktuelle YouTube Shorts">{"".join(latest_items)}</nav>'
            '</section>'
        )

    card_items = []
    for card_id, icon, title, desc, path, frag in CARDS:
        if path in latest_paths:
            continue
        href = escape(_tracked_href(path, frag, card_id), quote=True)
        card_items.append(
            f'<a class="go-card" href="{href}" data-go-card="{escape(card_id, quote=True)}">'
            f'<span class="go-icon" aria-hidden="true">{icon}</span>'
            f'<span class="go-body"><strong>{escape(title)}</strong><span>{escape(desc)}</span></span>'
            f'<span class="go-arrow" aria-hidden="true">→</span></a>'
        )

    pick_items = []
    for pick_id, asin, model_name, use_case in VERIFIED_SHORTS_PICKS:
        amz_url = f"https://www.amazon.de/dp/{asin}?tag={TAG}"
        pick_items.append(
            f'<div class="go-pick">'
            f'<div class="go-pick-txt"><strong>{escape(model_name)}</strong><span>{escape(use_case)}</span></div>'
            f'<a class="go-pick-cta" href="{escape(amz_url, quote=True)}" target="_blank" rel="sponsored nofollow noopener" '
            f'data-go-pick="{escape(pick_id, quote=True)}" data-affiliate-event="affiliate_outbound_click" '
            f'data-store-tag="{TAG}" data-slot="hero_quickpick">'
            f'Aktuellen Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a>'
            f'</div>'
        )

    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, follow">
<title>Alle Tools &amp; Checks aus unseren Shorts | EcoBack</title>
<meta name="description" content="Direkte Links zu den Rechnern und Checklisten von @ecobackde: 10-°C-Kellercheck, Stromkosten-Rechner, Thermostatventil-Check, Infrarot &amp; Wohnmobil.">
<link rel="canonical" href="{CANONICAL}">
<meta property="og:type" content="website">
<meta property="og:title" content="Alle Tools &amp; Checks aus unseren Shorts | EcoBack">
<meta property="og:description" content="Direkt zum passenden Rechner oder Check aus den @ecobackde YouTube Shorts — kostenlos &amp; ohne Anmeldung.">
<meta property="og:url" content="{CANONICAL}">
<meta name="theme-color" content="#0a4d7a">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>
  :root {{ --brand:#0a4d7a; --accent:#0f6ba8; --bg:#f4f8fb; --card:#ffffff; --line:#d8e4ee; --ink:#172531; --muted:#526371; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); }}
  .go-top {{ background:var(--brand); color:#fff; padding:18px 16px 20px; text-align:center; }}
  .go-brand {{ display:inline-block; color:#fff; text-decoration:none; font-weight:800; font-size:15px; opacity:.92; margin-bottom:6px; }}
  .go-top h1 {{ margin:0 0 6px; font-size:22px; line-height:1.25; }}
  .go-top p {{ margin:0 auto; max-width:46ch; font-size:14px; color:rgba(255,255,255,.88); }}
  main {{ max-width:560px; margin:0 auto; padding:16px 14px 28px; }}
  .go-latest {{ margin:0 0 18px; padding:13px 14px; background:#eaf4fc; border:1.5px solid #9dc6e6; border-radius:14px; }}
  .go-card-latest {{ border-color:#b8d7ef; }}
  .go-new-pill {{ display:inline-block; padding:1px 7px; margin-right:5px; border-radius:6px; background:#075444; color:#fff; font-size:11px; font-weight:800; vertical-align:middle; }}
  .go-picks {{ margin:0 0 18px; padding:13px 14px; background:#fff; border:1px solid var(--line); border-radius:14px; box-shadow:0 2px 6px rgba(10,77,122,.05); }}
  .go-picks-head {{ display:flex; justify-content:space-between; align-items:baseline; gap:8px; flex-wrap:wrap; margin-bottom:8px; }}
  .go-picks-head h2 {{ margin:0; font-size:16px; color:var(--brand); }}
  .go-ad {{ font-size:11.5px; color:var(--muted); }}
  .go-pick-grid {{ display:flex; flex-direction:column; gap:9px; }}
  .go-pick {{ padding:10px 11px; border:1px solid #e3edf5; border-radius:10px; background:#f9fcfe; }}
  .go-pick-txt strong {{ display:block; font-size:14.5px; color:var(--ink); }}
  .go-pick-txt span {{ display:block; font-size:12.5px; color:var(--muted); margin:2px 0 7px; }}
  .go-pick-cta {{ display:inline-flex; align-items:center; min-height:40px; padding:6px 11px; border-radius:8px; background:#075444; color:#fff; font-weight:700; font-size:13px; text-decoration:none; }}
  .go-pick-cta:hover,.go-pick-cta:focus-visible {{ background:#053f33; outline:none; }}
  .go-picks-disc {{ margin:9px 0 0; font-size:11.5px; color:var(--muted); }}
  .go-list {{ display:flex; flex-direction:column; gap:11px; }}
  .go-card {{ display:flex; align-items:center; gap:12px; min-height:68px; padding:13px 14px; background:var(--card); border:1px solid var(--line); border-radius:14px; text-decoration:none; color:var(--ink); box-shadow:0 2px 6px rgba(10,77,122,.05); transition:border-color .15s,transform .12s; }}
  .go-card:hover,.go-card:focus-visible {{ border-color:var(--accent); transform:translateY(-1px); outline:none; }}
  .go-icon {{ flex:0 0 40px; height:40px; border-radius:10px; background:#eaf4fc; display:flex; align-items:center; justify-content:center; font-size:21px; }}
  .go-body {{ flex:1 1 auto; min-width:0; }}
  .go-body strong {{ display:block; font-size:15.5px; line-height:1.3; color:var(--brand); margin-bottom:2px; }}
  .go-body span {{ display:block; font-size:13px; line-height:1.4; color:var(--muted); }}
  .go-arrow {{ flex:0 0 auto; font-weight:800; color:var(--accent); font-size:18px; }}
  .go-more {{ margin-top:18px; display:grid; grid-template-columns:1fr 1fr; gap:10px; }}
  .go-pill {{ display:flex; align-items:center; justify-content:center; min-height:46px; padding:10px 12px; border-radius:11px; background:#fff; border:1px solid var(--line); color:var(--brand); font-weight:700; font-size:13.5px; text-decoration:none; text-align:center; }}
  .go-pill:hover {{ border-color:var(--accent); }}
  .go-note {{ margin:16px 0 0; font-size:12.5px; color:var(--muted); text-align:center; }}
  footer {{ max-width:560px; margin:0 auto; padding:16px 14px 34px; border-top:1px solid var(--line); text-align:center; font-size:12.5px; color:var(--muted); }}
  footer a {{ color:var(--accent); text-decoration:none; }}
  footer a:hover {{ text-decoration:underline; }}
</style>
</head>
<body>
<header class="go-top">
  <a class="go-brand" href="/">❄️ EcoBack · @ecobackde</a>
  <h1>Welches Short hast du gerade gesehen?</h1>
  <p>Wähle direkt den passenden Rechner, Check oder das besprochene Gerät — kostenlos, im Browser und ohne Anmeldung.</p>
</header>
<main>
  {latest_block}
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
  <nav class="go-list" aria-label="Themen aus den YouTube Shorts">
    {"".join(card_items)}
  </nav>
  <div class="go-more">
    <a class="go-pill" href="/produkte.html">📦 Alle 48 Geräte-Checks</a>
    <a class="go-pill" href="/winter-energiesparen.html">❄️ Winter-Übersicht</a>
  </div>
  <p class="go-note">Unabhängige Orientierung anhand verlinkter Hersteller- und Behördenquellen. Unsere Ratgeber finanzieren sich über gekennzeichnete Affiliate-Links.</p>
</main>
<footer class="eb-footer">
  <p class="eco-channel"><a href="https://www.youtube.com/@ecobackde">EcoBack auf YouTube · @ecobackde</a> · <a href="/">Startseite</a> · <a href="/tools.html">Alle Rechner</a></p>
  <p><a href="/wie-wir-empfehlen.html">Wie wir empfehlen</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/impressum.html">Impressum</a></p>
</footer>
<script>
(function(){{
  var q = new URLSearchParams(location.search);
  var refHost = "";
  try {{ if (document.referrer) refHost = new URL(document.referrer).hostname || ""; }} catch (e) {{}}
  var rawSrc = (q.get("utm_source") || "").toLowerCase();
  var channel = rawSrc === "tiktok" ? "tiktok" : (rawSrc === "youtube" ? "youtube" : (/(^|\\.)tiktok\\.com$/i.test(refHost) ? "tiktok" : (/(^|\\.)(youtube\\.com|youtu\\.be)$/i.test(refHost) ? "youtube" : "bio_direct")));
  var camp = channel === "tiktok" ? "eco-tiktok-bio-01" : "eco-youtube-bio-01";
  var pickSrc = channel === "tiktok" ? "go_tiktok_pick" : "go_shorts_pick";
  if (channel === "tiktok") {{
    document.querySelectorAll("a.go-card[href]").forEach(function(a){{
      try {{
        var u = new URL(a.getAttribute("href"), location.origin);
        u.searchParams.set("utm_source", "tiktok");
        u.searchParams.set("utm_medium", "social");
        u.searchParams.set("utm_campaign", "eco-dach-catalog-01");
        a.setAttribute("href", u.pathname + u.search + u.hash);
      }} catch (e) {{}}
    }});
  }}
  function excluded() {{
    if (window.__probe || navigator.webdriver || navigator.doNotTrack === "1" || navigator.globalPrivacyControl === true) return true;
    if (["__probe","__ci","ci","qa","__qa"].some(function(k){{ return q.has(k); }}) || q.get("utm_source") === "verify") return true;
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
    html = render()
    if OUT.exists():
        prev = OUT.read_text(encoding="utf-8", errors="ignore")
        m_tail = re.search(r"(<!--EB_TRACK-->[\s\S]*?)</body>", prev)
        if m_tail and "<!--EB_TRACK-->" not in html:
            html = html.replace("</body>", f"{m_tail.group(1)}</body>", 1)
    if not OUT.exists() or OUT.read_text(encoding="utf-8") != html:
        OUT.write_text(html, encoding="utf-8")
    print(f"build_go_hub: wrote {OUT.relative_to(ROOT)} ({len(CARDS)} Shorts cards)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
