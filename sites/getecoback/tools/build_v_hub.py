#!/usr/bin/env python3
"""Build dual-funnel mobile Shorts bio landing hub at sites/getecoback/site/v/index.html.

Matches @ecobackde Shorts 2:1 cadence (b2b_shorts_cadence = 3):
  - Top primary zone: 4 B2C winter calculator & selection buttons tagged with
    utm_source=shorts_bio&utm_medium=short_video&utm_campaign=b2c_winter
  - Bottom commercial zone: independent B2B card
    'Für Händler & Importeure — EU-BatterieVO Art. 41 Lieferanten-Check'
    pointing to https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check
    with PLAN_C_IMPORTER attribution.
"""
from __future__ import annotations

from html import escape
from pathlib import Path
import urllib.parse

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "site" / "v" / "index.html"
CANONICAL = "https://getecoback.com/v/"
CHANNEL = "https://www.youtube.com/@ecobackde"

B2C_UTM = {
    "utm_source": "shorts_bio",
    "utm_medium": "short_video",
    "utm_campaign": "b2c_winter",
}

B2C_CARDS = (
    (
        "feuchte-tco-diagnose",
        "💧",
        "Feuchte-, Taupunkt- & 3-Jahres-TCO-Rechner",
        "10-°C-Keller vs. 20-°C-Wohnraum: echte L/24h, Strom- & HEPA-Filterkosten für 12 Modelle.",
        "/feuchte-entfeuchtung.html",
    ),
    (
        "fenstergummi-schimmel",
        "🪟",
        "Fenstergummi-Schimmel & Kondenswasser-Check",
        "70–80 % Isopropanol statt Essig auf EPDM + DIN-4108-2-Schimmelschwelle (12,6 °C).",
        "/guide/schimmel-am-fenstergummi-entfernen.html",
    ),
    (
        "waesche-rechner",
        "👕",
        "Wäsche trocknen: Entfeuchter vs. Trockner Rechner",
        "Kosten pro ~2-Liter-Ladung in kWh & Euro mit deinem eigenen Stromtarif gegenrechnen.",
        "/waeschetrockner-oder-luftentfeuchter.html",
    ),
    (
        "mini-entfeuchter-faktencheck",
        "🔬",
        "Faktencheck: 25-W-Mini-Peltier & 10-°C-Keller",
        "Warum 25-W-Kleingeräte und Granulat an 2 Litern Wäschewasser physikalisch scheitern.",
        "/guide/mini-luftentfeuchter-peltier-granulat-faktencheck.html",
    ),
)

PLAN_C_B2B_URL = (
    "https://siteready.agiscorecard.com/de/lieferanten-batteriepass-check?"
    + urllib.parse.urlencode(
        {
            "utm_source": "getecoback",
            "utm_medium": "shorts_bio",
            "utm_campaign": "art41_bom_check",
            "utm_content": "PLAN_C_IMPORTER",
            "icp": "PLAN_C_IMPORTER",
        }
    )
)


def render() -> str:
    b2c_items = []
    for cid, icon, title, desc, target_path in B2C_CARDS:
        q = urllib.parse.urlencode({**B2C_UTM, "utm_content": cid})
        href = f"{target_path}?{q}"
        b2c_items.append(
            f'<a class="v-btn" href="{escape(href, quote=True)}" data-v-card="{escape(cid, quote=True)}">'
            f'<span class="v-icon" aria-hidden="true">{icon}</span>'
            f'<span class="v-copy"><strong>{escape(title)}</strong><span>{escape(desc)}</span></span>'
            f'<span class="v-arr" aria-hidden="true">→</span>'
            f"</a>"
        )

    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex, follow">
<title>EcoBack Winter-Tools &amp; Schnellwahl | @ecobackde</title>
<meta name="description" content="Direkt zu den 4 Winter-Rechnern und Auswahlhilfen aus den @ecobackde Kurzvideos sowie zum EU-BatterieVO Art. 41 Lieferanten-Check für Händler.">
<link rel="canonical" href="{CANONICAL}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/winter-cro.css">
<style>
*{{box-sizing:border-box}}
body{{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f8fafc;color:#0f172a;line-height:1.45}}
.v-wrap{{max-width:560px;margin:0 auto;padding:20px 16px 28px}}
.v-head{{text-align:center;margin-bottom:18px}}
.v-pill{{display:inline-block;background:#dcfce7;color:#065f46;border:1px solid #065f46;border-radius:999px;padding:3px 11px;font-size:.76rem;font-weight:700}}
.v-head h1{{margin:10px 0 6px;font-size:1.38rem;line-height:1.25;color:#0f172a}}
.v-head p{{margin:0;font-size:.88rem;color:#475569}}
.v-stack{{display:flex;flex-direction:column;gap:11px;margin:16px 0 26px}}
.v-btn{{display:flex;align-items:center;gap:12px;min-height:68px;padding:13px 15px;background:#ffffff;border:1.5px solid #cbd5e1;border-radius:14px;text-decoration:none;color:#0f172a;box-shadow:0 2px 8px rgba(15,23,42,.04)}}
.v-btn:hover{{border-color:#065f46;background:#f4fbf8}}
.v-btn:focus-visible{{outline:3px solid #d97706;outline-offset:2px}}
.v-icon{{font-size:1.45rem;flex:0 0 auto}}
.v-copy{{flex:1 1 auto;display:flex;flex-direction:column;gap:3px}}
.v-copy strong{{font-size:.97rem;color:#0f172a;line-height:1.28}}
.v-copy span{{font-size:.81rem;color:#475569;line-height:1.35}}
.v-arr{{font-weight:800;color:#065f46;font-size:1.1rem;flex:0 0 auto}}
.v-b2b{{background:#f0fdf4;border:2px solid #065f46;border-radius:16px;padding:18px;margin-top:8px}}
.v-b2b-badge{{display:inline-block;background:#dcfce7;color:#065f46;border:1px solid #065f46;border-radius:999px;padding:3px 10px;font-size:.73rem;font-weight:700;margin-bottom:8px}}
.v-b2b h2{{margin:0 0 8px;font-size:1.04rem;line-height:1.35;color:#0f172a}}
.v-b2b p{{margin:0 0 12px;font-size:.85rem;color:#1e293b;line-height:1.45}}
.v-b2b-cta{{display:inline-flex;align-items:center;justify-content:center;width:100%;min-height:46px;padding:10px 16px;background:#065f46;color:#ffffff;border-radius:10px;font-weight:700;font-size:.89rem;text-decoration:none;text-align:center}}
.v-b2b-cta:hover{{background:#047857}}
.v-foot{{max-width:560px;margin:0 auto;padding:16px;border-top:1px solid #e2e8f0;font-size:.78rem;color:#475569;text-align:center}}
.v-foot a{{color:#0f4c81;text-decoration:none}}
</style>
</head>
<body>
<main class="v-wrap">
  <header class="v-head">
    <span class="v-pill">❄️ EcoBack Deutschland · @ecobackde</span>
    <h1>Feuchte, Taupunkt &amp; Entfeuchter-TCO in 30 Sekunden</h1>
    <p>Wähle das Thema aus dem aktuellen Kurzvideo — kostenlos und ohne Anmeldung im Browser.</p>
  </header>

  <nav class="v-stack" aria-label="Winter-Rechner und Auswahlhilfen">
    {"".join(b2c_items)}
  </nav>

  <aside id="ecoback-b2b-art41-supplier-check" class="v-b2b" lang="de" aria-labelledby="v-b2b-heading">
    <span class="v-b2b-badge">EU-Batterieverordnung (EU) 2023/1542 · Pflicht ab 18.02.2027</span>
    <h2 id="v-b2b-heading">Für Händler &amp; Importeure — EU-BatterieVO Art. 41 Lieferanten-Check</h2>
    <p>Für Solarteure, E-Bike-Händler &amp; Importeure: Prüfen Sie 1–10 Batterie- und LMT-Marken kostenlos vor Container-Bestellung auf GS1-QR (Art. 13 Abs. 6), digitalen Batteriepass (Art. 77) &amp; § 14 BFSG — inkl. dreisprachigem PO-Bestellzusatz.</p>
    <a class="v-b2b-cta" href="{escape(PLAN_C_B2B_URL, quote=True)}" rel="noopener">Lieferanten-BOM jetzt kostenlos auf Art. 41 prüfen →</a>
  </aside>
</main>
<footer class="v-foot">
  <p><a href="/">Startseite</a> · <a href="/tools.html">Alle Rechner</a> · <a href="/impressum.html">Impressum</a> · <a href="/datenschutz.html">Datenschutz</a></p>
  <p class="eco-channel"><a href="{CHANNEL}">EcoBack auf YouTube · @ecobackde</a></p>
</footer>
<script defer src="/assets/winter-cro.js"></script>
</body>
</html>
"""


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    html = render()
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
