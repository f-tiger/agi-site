#!/usr/bin/env python3
"""Generate getecoback.com's 12-Model 3-Year Dehumidifier TCO Leaderboard.

Built strictly from sites/getecoback/data/dehum-tco-matrix-de.json with:
- Transparent BDEW 0,37 EUR/kWh 3-year operating electricity formula (interactive zero-storage sliders)
- Honest 10 C manufacturer reporting (missing_reason_10c preserved verbatim; zero fabricated specs)
- Strict UWG § 5 compliance (zero Testsieger/Bester, zero hardcoded product prices, zero stars)
- Compliant Amazon.de /dp/<ASIN>?tag=getecoback-21 links (rel="sponsored nofollow noopener", data-affiliate-event, data-slot="card", data-slug)
- Zero Web Storage / cookies, zero rel="noreferrer", zero DOM after </footer>
"""
from __future__ import annotations

import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "dehum-tco-matrix-de.json"
OUT_PATH = ROOT / "site" / "leaderboard" / "tco-entfeuchter-2026.html"
CANONICAL = "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html"

DEFAULT_HOURS_PER_DAY = 6
DEFAULT_DAYS_PER_YEAR = 180
DEFAULT_YEARS = 3
DEFAULT_HOURS_3YR = DEFAULT_HOURS_PER_DAY * DEFAULT_DAYS_PER_YEAR * DEFAULT_YEARS  # 3240 h


def _esc(val: object) -> str:
    return html.escape(str(val if val is not None else ""), quote=True)


def _de_num(val: float, decimals: int = 1) -> str:
    return f"{val:.{decimals}f}".replace(".", ",")


def render_html() -> str:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    rate = float(data.get("bdew_tariff_eur_per_kwh", 0.37))
    models = list(data.get("models") or [])
    physics_classes = list(data.get("physics_factcheck_classes") or [])

    # Sort deterministically by lowest 3-year operating kWh / electricity cost at 20 C / 60 % rF
    ranked = sorted(
        models,
        key=lambda m: (int(m.get("watts_20c_60rh") or 9999), str(m.get("id") or "")),
    )

    rows_html = []
    js_models = []
    for idx, m in enumerate(ranked, 1):
        mid = str(m["id"])
        name = str(m["name"])
        tech = "Kompressor" if m.get("tech") == "compressor" else "Adsorption"
        watts = int(m["watts_20c_60rh"])
        kwh_3yr = (watts / 1000.0) * DEFAULT_HOURS_3YR
        eur_3yr = kwh_3yr * rate
        l_nom = m.get("nominal_l_24h_30c_80rh")
        l_20 = m.get("l_24h_20c_60rh")
        l_10 = m.get("l_24h_10c_60rh")
        miss_10 = m.get("missing_reason_10c")
        noise = m.get("noise_db_max")
        min_t = m.get("min_recommended_temp_c")
        asin = str(m["asin"])
        src = str(m["source"])
        checked = str(m["checked"])

        cell_20 = f"{_de_num(float(l_20), 2)} L/24h" if l_20 is not None else "nicht angegeben"
        if l_10 is not None:
            cell_10 = f"<strong>{_de_num(float(l_10), 2)} L/24h</strong>"
        else:
            cell_10 = f"<span class=\"tco-miss\">nicht belegt</span><br><small>{_esc(miss_10 or '')}</small>"

        rows_html.append(
            f"<tr data-model-id=\"{_esc(mid)}\" data-watts=\"{watts}\">"
            f"<td><strong>{idx}</strong></td>"
            f"<td><strong>{_esc(name)}</strong><br><small>{_esc(m.get('ideal_use', ''))}</small><br>"
            f"<small>Herstellerquelle: <a href=\"{_esc(src)}\" rel=\"noopener\">{_esc(m.get('brand', ''))} Datenblatt</a> (gepr&uuml;ft {_esc(checked)})</small></td>"
            f"<td><span class=\"tco-pill {'tco-ads' if m.get('tech') == 'adsorption' else 'tco-komp'}\">{tech}</span><br><small>ab {min_t} &deg;C &middot; max. {noise} dB</small></td>"
            f"<td><strong>{watts} W</strong></td>"
            f"<td>{_de_num(float(l_nom), 1)} L/24h</td>"
            f"<td>{cell_20}</td>"
            f"<td>{cell_10}</td>"
            f"<td class=\"tco-kwh\" data-kwh-cell>{round(kwh_3yr)} kWh</td>"
            f"<td class=\"tco-cost\" data-cost-cell><strong>{round(eur_3yr)} EUR</strong></td>"
            f"<td><a class=\"tco-amz\" href=\"https://www.amazon.de/dp/{_esc(asin)}?tag=getecoback-21\" "
            f"target=\"_blank\" rel=\"sponsored nofollow noopener\" "
            f"data-affiliate-event=\"affiliate_outbound_click\" data-slot=\"card\" data-slug=\"{_esc(mid)}\">"
            f"Bei Amazon.de ansehen*</a></td>"
            f"</tr>"
        )
        js_models.append({"id": mid, "watts": watts})

    physics_cards = "\n".join(
        f"<div class=\"tco-card\"><h3>{_esc(p['label'])}</h3>"
        f"<p><strong>Typischer Entzug:</strong> {_de_num(float(p['typical_l_24h_20c']), 2)} L/24h (20 &deg;C) &middot; "
        f"{_de_num(float(p['typical_l_24h_10c']), 2)} L/24h (10 &deg;C) &middot; {int(p['watts'])} W</p>"
        f"<p>{_esc(p['physics_limit'])}</p></div>"
        for p in physics_classes
    )

    dataset_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Dataset",
                "name": "3-Jahres-Stromkosten- & TCO-Vergleichsmatrix fuer 12 Luftentfeuchter in Deutschland (2026)",
                "description": (
                    "Transparente 3-Jahres-Stromkostenrechnung (BDEW-Referenz 0,37 EUR/kWh, 3.240 Betriebsstunden) "
                    "fuer 12 verifizierte Kompressor- und Adsorptions-Luftentfeuchter inklusive 10-Grad-Pruefpunkt-Transparenz."
                ),
                "url": CANONICAL,
                "inLanguage": "de-DE",
                "datePublished": "2026-12-22",
                "dateModified": "2026-12-22",
                "license": "https://creativecommons.org/licenses/by/4.0/",
                "creator": {"@type": "Organization", "name": "EcoBack", "url": "https://getecoback.com/"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "EcoBack", "item": "https://getecoback.com/"},
                    {"@type": "ListItem", "position": 2, "name": "Entfeuchter 3-Jahres-TCO-Matrix 2026", "item": CANONICAL},
                ],
            },
        ],
    }

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Luftentfeuchter 3-Jahres-TCO-Matrix 2026 (12 Modelle) | EcoBack</title>
<meta name="description" content="3-Jahres-Stromkosten fuer 12 Kompressor- und Adsorptions-Luftentfeuchter in Deutschland (BDEW 0,37 EUR/kWh, DIN 4108-2, ehrliche 10-Grad-Nachweise).">
<link rel="canonical" href="{CANONICAL}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="alternate" type="application/rss+xml" title="EcoBack Ratgeber" href="/feed.xml">
<link rel="stylesheet" href="/analytics-assets/consent.css?v=9fff07b5cc70">
<meta property="og:type" content="website">
<meta property="og:title" content="Luftentfeuchter 3-Jahres-Stromkosten-Matrix 2026 — EcoBack">
<meta property="og:description" content="12 verifizierte Luftentfeuchter im transparenten 3-Jahres-Stromkostenvergleich mit BDEW-Tarifschieber und 10-Grad-Pruefpunkt-Check.">
<meta property="og:url" content="{CANONICAL}">
<script type="application/ld+json">{json.dumps(dataset_ld, ensure_ascii=False)}</script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; color: #1a2733; line-height: 1.6; background: #f7fafc; }}
  .eb-nav {{ position: sticky; top: 0; z-index: 100; background: #0a4d7a; }}
  .eb-nav-in {{ max-width: 1120px; margin: 0 auto; padding: 10px 20px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px 16px; }}
  .eb-nav a {{ text-decoration: none; }}
  .eb-logo {{ color: #fff; font-weight: 800; font-size: 18px; }}
  .eb-links {{ display: flex; gap: 14px; flex-wrap: wrap; align-items: center; }}
  .eb-links a {{ color: rgba(255,255,255,.92); font-size: 14px; }}
  .eb-links a.eb-nav-tools {{ background: #f59e0b; color: #1a2733; font-weight: 800; padding: 5px 12px; border-radius: 8px; }}
  .hero {{ background: linear-gradient(135deg, #0f6ba8, #0a4d7a); color: #fff; padding: 34px 20px 30px; }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 0 20px; }}
  .hero h1 {{ font-size: clamp(24px, 4vw, 34px); margin: 10px 0 8px; }}
  .hero p {{ color: rgba(255,255,255,.92); max-width: 820px; }}
  .crumb {{ font-size: 13px; color: rgba(255,255,255,.85); }}
  .crumb a {{ color: #fff; text-decoration: underline; }}
  main {{ padding: 26px 0 36px; }}
  .controls {{ background: #fff; border: 1px solid #d9e4ec; border-radius: 14px; padding: 18px 20px; margin: 0 0 22px; display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; }}
  .controls label {{ display: block; font-weight: 700; font-size: 14px; color: #0a4d7a; margin-bottom: 6px; }}
  .controls input[type="range"] {{ width: 100%; accent-color: #0f6ba8; }}
  .controls .hint {{ font-size: 12.5px; color: #526370; margin-top: 4px; }}
  .tbl-wrap {{ overflow-x: auto; background: #fff; border: 1px solid #d9e4ec; border-radius: 14px; }}
  table {{ width: 100%; border-collapse: collapse; min-width: 880px; font-size: 13.5px; }}
  th, td {{ padding: 11px 12px; text-align: left; border-bottom: 1px solid #e7eff4; vertical-align: top; }}
  th {{ background: #f0f6fa; color: #0a4d7a; font-weight: 800; font-size: 12.5px; text-transform: uppercase; letter-spacing: .02em; }}
  .tco-pill {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11.5px; font-weight: 700; }}
  .tco-komp {{ background: #e6f4ea; color: #1e6b38; }}
  .tco-ads {{ background: #e8f1fb; color: #0a4d7a; }}
  .tco-miss {{ color: #8c4a00; font-weight: 700; }}
  .tco-cost {{ white-space: nowrap; color: #0a4d7a; }}
  .tco-kwh {{ white-space: nowrap; }}
  .tco-amz {{ display: inline-block; background: #f59e0b; color: #1a2733; font-weight: 800; padding: 7px 11px; border-radius: 8px; text-decoration: none; font-size: 12.5px; white-space: nowrap; }}
  .tco-amz:hover {{ background: #e08c05; }}
  .tco-note {{ background: #fff; border: 1px solid #d9e4ec; border-left: 4px solid #0f6ba8; border-radius: 10px; padding: 14px 16px; margin: 18px 0; font-size: 13.5px; color: #2b3a47; }}
  .tco-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 16px; margin: 16px 0 24px; }}
  .tco-card {{ background: #fff; border: 1px solid #d9e4ec; border-radius: 12px; padding: 16px 18px; }}
  .tco-card h3 {{ font-size: 16px; color: #0a4d7a; margin-bottom: 6px; }}
  .tco-card p {{ font-size: 13.5px; color: #364754; margin-bottom: 8px; }}
  .tco-share-bar {{ grid-column: 1 / -1; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; padding-top: 10px; border-top: 1px solid #e7eff4; }}
  .tco-share-btn {{ display: inline-flex; align-items: center; justify-content: center; min-height: 44px; padding: 9px 14px; border-radius: 8px; border: 0; background: #0f6ba8; color: #fff; font-weight: 800; font-size: 13.5px; cursor: pointer; }}
  .tco-share-btn:hover {{ background: #0a4d7a; }}
  .tco-share-link {{ display: inline-flex; align-items: center; min-height: 44px; padding: 8px 12px; border-radius: 8px; border: 1.5px solid #0f6ba8; color: #0a4d7a; font-weight: 700; font-size: 13.5px; text-decoration: none; }}
  .tco-share-status {{ font-size: 12.5px; color: #0a4d7a; font-weight: 700; }}
  h2 {{ font-size: 21px; color: #0a4d7a; margin: 26px 0 10px; }}
  a {{ color: #0f6ba8; }}
  .eb-footer {{ background: #0a2a40; color: #cdd9e3; padding: 32px 20px 26px; margin-top: 32px; }}
  .eb-footer-in {{ max-width: 1120px; margin: 0 auto; display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 22px; }}
  .eb-footer-in strong {{ color: #fff; display: block; margin-bottom: 8px; font-size: 15px; }}
  .eb-footer-in a {{ color: #cdd9e3; text-decoration: none; display: block; margin: 5px 0; font-size: 14px; }}
  .eb-footer-legal {{ max-width: 1120px; margin: 22px auto 0; border-top: 1px solid #1c3d54; padding-top: 14px; font-size: 13px; color: #8ea6b6; }}
</style>
</head>
<body>
<nav class="eb-nav"><div class="eb-nav-in"><a class="eb-logo" href="/">EcoBack</a><div class="eb-links"><a href="/produkte.html">Produkte</a><a href="/winter-energiesparen.html">Winter-Check</a><a href="/kategorie/luftqualitaet.html">Luftqualit&auml;t</a><a href="/kategorie/heizen.html">Heizen</a><a href="/kategorie/klimaanlagen.html">Klimaanlagen</a><a class="eb-nav-tools" href="/tools.html">Rechner &amp; Tools</a></div></div></nav>

<header class="hero">
  <div class="wrap">
    <p class="crumb"><a href="/">Startseite</a> / Entfeuchter 3-Jahres-Stromkosten-Matrix 2026</p>
    <h1>Luftentfeuchter 3-Jahres-Stromkosten-Matrix 2026 (12 Modelle)</h1>
    <p>Offengelegte Betriebskosten-Rangliste fuer Deutschland auf Basis der Hersteller-Nennaufnahme (20 &deg;C / 60 % rF) und des BDEW-Referenzwerts (37,0 ct/kWh). Ohne versteckte Laborwertungen, ohne erfundene 10-&deg;C-Werte und ohne Produkt-Listenpreise.</p>
  </div>
</header>

<main class="wrap">
  <div class="tco-note">
    <strong>Transparenz &amp; Formel:</strong> Standard-Szenario = <strong>{DEFAULT_HOURS_PER_DAY} Std./Tag &times; {DEFAULT_DAYS_PER_YEAR} Tage/Jahr &times; {DEFAULT_YEARS} Jahre = {DEFAULT_HOURS_3YR} Betriebsstunden</strong>. Formel: <code>kWh = (Watt / 1000) &times; Betriebsstunden</code>, <code>Stromkosten = kWh &times; Strompreis</code>. Die Tabelle zeigt ausschliesslich berechnete Strombetriebskosten (keine Kaufpreise). Links mit * sind Amazon-Affiliate-Links (<code>getecoback-21</code>), ohne Einfluss auf Sortierung oder Herstellerdaten.
  </div>

  <section class="controls" aria-label="Stromkosten-Parameter anpassen">
    <div>
      <label for="tco-ct">Strompreis: <span id="tco-ct-val">37</span> ct/kWh</label>
      <input id="tco-ct" type="range" min="20" max="55" step="1" value="37">
      <div class="hint">BDEW-Haushaltsreferenz 2026: 37 ct/kWh (frei anpassbar).</div>
    </div>
    <div>
      <label for="tco-h">Laufzeit pro Tag: <span id="tco-h-val">6</span> Std./Tag</label>
      <input id="tco-h" type="range" min="1" max="16" step="1" value="6">
      <div class="hint">Bei 180 Feuchte-Tagen/Jahr ueber 3 Jahre (<span id="tco-total-h">{DEFAULT_HOURS_3YR}</span> Std. gesamt).</div>
    </div>
    <div>
      <label for="tco-filter">Technik filtern</label>
      <select id="tco-filter" style="width:100%;padding:8px 10px;border:1px solid #cbd8e2;border-radius:8px;font-size:14px;">
        <option value="all">Alle 12 Modelle anzeigen</option>
        <option value="compressor">Nur Kompressor (Wohnraum ab 15 &deg;C)</option>
        <option value="adsorption">Nur Adsorption (kalter Keller 1–12 &deg;C)</option>
      </select>
      <div class="hint">Kompressoren vereisen unter 15 &deg;C haeufiger; Adsorption bleibt kaeltestabil.</div>
    </div>
    <div class="tco-share-bar">
      <button type="button" id="tco-share-btn" class="tco-share-btn">TCO-Ergebnis-Link kopieren</button>
      <button type="button" id="tco-reddit-md-btn" class="tco-share-link" style="background:transparent;cursor:pointer;font-family:inherit;">Als Reddit-Tabelle kopieren (Markdown)</button>
      <a class="tco-share-link" href="/widgets.html">7 einbettbare Rechner-Widgets (iframe) &rarr;</a>
      <span id="tco-share-status" class="tco-share-status" role="status" aria-live="polite"></span>
    </div>
  </section>

  <h2>1. Rangliste nach 3-Jahres-Strombedarf ({len(ranked)} verifizierte Modelle)</h2>
  <div class="tbl-wrap">
    <table id="tco-table">
      <thead>
        <tr>
          <th>Rang</th>
          <th>Modell &amp; Einsatzbereich</th>
          <th>Technik</th>
          <th>Leistung</th>
          <th>Nennleistung (30&deg;C/80%)</th>
          <th>20 &deg;C / 60 %</th>
          <th>10 &deg;C / 60 % (Transparenz)</th>
          <th>3-Jahres-kWh</th>
          <th>3-Jahres-Strom</th>
          <th>Pr&uuml;fen*</th>
        </tr>
      </thead>
      <tbody>
        {"".join(rows_html)}
      </tbody>
    </table>
  </div>

  <h2>2. Physik-Realit&auml;tscheck: Warum Mini-Peltier &amp; Granulat keine Raum-Entfeuchter ersetzen</h2>
  <p>Nach DIN 4108-2 beginnt kritisches Schimmelrisiko ab 80 % relativer Luftfeuchte an kalten Oberfl&auml;chen (bei 20 &deg;C / 50 % rF ab 12,6 &deg;C Wandtemperatur). Die beiden folgenden Ger&auml;teklassen taugen physikalisch nicht fuer bewohnte R&auml;ume oder W&auml;sche:</p>
  <div class="tco-grid">
    {physics_cards}
  </div>

  <h2>3. Weiterf&uuml;hrende Rechner &amp; offene Schnittstellen</h2>
  <div class="tco-note">
    <p>Vertiefung: <a href="/guide/luftentfeuchter-keller.html">Luftentfeuchter f&uuml;r den kalten Keller</a> &middot; <a href="/guide/luftentfeuchter-ratgeber.html">Entfeuchter-Auswahlhilfe</a> &middot; <a href="/guide/luftentfeuchter-gegen-schimmel.html">Luftentfeuchter gegen Schimmel</a> &middot; <a href="/widgets.html">7 einbettbare Rechner-Widgets (iframe)</a> &middot; <a href="/tools.html">Alle interaktiven Rechner</a> &middot; <a href="/for-agents.html">MCP &amp; Agent-Schnittstellen</a> &middot; <a href="/.well-known/agent-card.json">A2A Agent Card</a> &middot; <a href="/SKILL.md">SKILL.md</a>.</p>
  </div>
</main>

<footer class="eb-footer">
  <div class="eb-footer-in">
    <div><strong>EcoBack</strong><a href="/">Startseite</a><a href="/tools.html">Alle Rechner</a><a href="/produkte.html">Produktvergleich</a></div>
    <div><strong>Feuchte &amp; Klima</strong><a href="/guide/luftentfeuchter-keller.html">Keller entfeuchten</a><a href="/guide/luftentfeuchter-gegen-schimmel.html">Schimmel vermeiden</a><a href="/kategorie/luftqualitaet.html">Luftqualit&auml;t</a></div>
    <div><strong>Rechtliches &amp; Daten</strong><a href="/wie-wir-empfehlen.html">Methodik</a><a href="/ueber-uns.html">&Uuml;ber uns</a><a href="/datenschutz.html">Datenschutz</a><a href="/impressum.html">Impressum</a></div>
  </div>
  <div class="eb-footer-legal">
    * Anzeige / Affiliate-Links: Als Amazon-Partner verdienen wir an qualifizierten Verk&auml;ufen. Keine eigenen Labortests; alle technischen Daten stammen direkt aus verlinkten Herstellerbl&auml;ttern (Stand 2026-12-22).
  </div>
</footer>
<script>
(function () {{
  var ct = document.getElementById('tco-ct');
  var ctVal = document.getElementById('tco-ct-val');
  var hrs = document.getElementById('tco-h');
  var hrsVal = document.getElementById('tco-h-val');
  var totH = document.getElementById('tco-total-h');
  var filt = document.getElementById('tco-filter');
  var shareBtn = document.getElementById('tco-share-btn');
  var redditMdBtn = document.getElementById('tco-reddit-md-btn');
  var shareStatus = document.getElementById('tco-share-status');
  var rows = Array.prototype.slice.call(document.querySelectorAll('#tco-table tbody tr'));
  function clampInt(raw, lo, hi, fallback) {{
    var n = parseInt(String(raw || ''), 10);
    if (!isFinite(n)) return fallback;
    return Math.max(lo, Math.min(hi, n));
  }}
  function shareUrl() {{
    var q = new URLSearchParams();
    q.set('ct', String(ct ? ct.value : '37'));
    q.set('h', String(hrs ? hrs.value : '6'));
    q.set('tech', String(filt ? filt.value : 'all'));
    return '{CANONICAL}?' + q.toString();
  }}
  function buildRedditMarkdown() {{
    var ctNum = ct ? ct.value : '37';
    var hNum = hrs ? hrs.value : '6';
    var totalHours = Number(hNum) * {DEFAULT_DAYS_PER_YEAR} * {DEFAULT_YEARS};
    var visible = rows.filter(function (tr) {{ return tr.style.display !== 'none'; }}).slice(0, 6);
    var lines = [
      '| Rang | Modell | Technik | Aufnahme | 3-Jahres-kWh | 3-Jahres-Strom (' + ctNum + ' ct/kWh) |',
      '| ---: | :--- | :--- | ---: | ---: | ---: |'
    ];
    visible.forEach(function (tr, idx) {{
      var tds = tr.querySelectorAll('td');
      var modelEl = tds[1] ? tds[1].querySelector('strong') : null;
      var techEl = tds[2] ? tds[2].querySelector('.tco-pill') : null;
      var wattsTxt = tds[3] ? tds[3].textContent.trim() : '';
      var kwhTxt = tds[7] ? tds[7].textContent.trim() : '';
      var costTxt = tds[8] ? tds[8].textContent.trim() : '';
      var nameTxt = (modelEl ? modelEl.textContent : '').replace(/\\|/g, '/').trim();
      var techTxt = (techEl ? techEl.textContent : '').replace(/\\|/g, '/').trim();
      lines.push('| ' + (idx + 1) + ' | ' + nameTxt + ' | ' + techTxt + ' | ' + wattsTxt + ' | ' + kwhTxt + ' | **' + costTxt + '** |');
    }});
    lines.push('');
    lines.push('_Rechnung: ' + hNum + ' Std./Tag × {DEFAULT_DAYS_PER_YEAR} Tage × {DEFAULT_YEARS} Jahre = ' + totalHours + ' Betriebsstunden bei ' + ctNum + ' ct/kWh (EcoBack 3-Jahres-Stromkosten-Matrix 2026, CC BY 4.0)_');
    return lines.join('\\n');
  }}
  function recalc() {{
    var eurPerKwh = Number(ct.value) / 100;
    var totalHours = Number(hrs.value) * {DEFAULT_DAYS_PER_YEAR} * {DEFAULT_YEARS};
    ctVal.textContent = ct.value;
    hrsVal.textContent = hrs.value;
    totH.textContent = String(totalHours);
    var mode = filt.value;
    rows.forEach(function (tr) {{
      var w = Number(tr.getAttribute('data-watts') || '0');
      var isAds = !!tr.querySelector('.tco-ads');
      var show = mode === 'all' || (mode === 'adsorption' && isAds) || (mode === 'compressor' && !isAds);
      tr.style.display = show ? '' : 'none';
      var kwh = Math.round((w / 1000) * totalHours);
      var eur = Math.round(((w / 1000) * totalHours) * eurPerKwh);
      var kCell = tr.querySelector('[data-kwh-cell]');
      var cCell = tr.querySelector('[data-cost-cell]');
      if (kCell) kCell.textContent = kwh + ' kWh';
      if (cCell) cCell.innerHTML = '<strong>' + eur + ' EUR</strong>';
    }});
  }}
  if (ct && hrs && filt) {{
    try {{
      var sp = new URLSearchParams(window.location.search);
      if (sp.has('ct')) ct.value = String(clampInt(sp.get('ct'), 20, 55, 37));
      if (sp.has('h')) hrs.value = String(clampInt(sp.get('h'), 1, 16, 6));
      var t = sp.get('tech');
      if (t === 'all' || t === 'compressor' || t === 'adsorption') filt.value = t;
    }} catch (e) {{}}
    recalc();
    ct.addEventListener('input', recalc);
    hrs.addEventListener('input', recalc);
    filt.addEventListener('change', recalc);
  }}
  if (shareBtn) {{
    shareBtn.addEventListener('click', function () {{
      var u = shareUrl();
      function done() {{
        if (shareStatus) shareStatus.textContent = 'Kopiert: ' + u;
        if (typeof gtag === 'function') {{
          try {{ gtag('event', 'share', {{ method: 'copy', src: 'tco_leaderboard' }}); }} catch (e) {{}}
        }}
      }}
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(u).then(done).catch(function () {{
          if (shareStatus) shareStatus.textContent = u;
        }});
      }} else if (shareStatus) {{
        shareStatus.textContent = u;
      }}
    }});
  }}
  if (redditMdBtn) {{
    redditMdBtn.addEventListener('click', function () {{
      var md = buildRedditMarkdown();
      function doneMd() {{
        if (shareStatus) shareStatus.textContent = 'Reddit-Markdown-Tabelle kopiert (Top ' + Math.min(6, rows.length) + ' Modelle)!';
        if (typeof gtag === 'function') {{
          try {{ gtag('event', 'share', {{ method: 'copy_reddit_markdown', src: 'tco_leaderboard' }}); }} catch (e) {{}}
        }}
      }}
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(md).then(doneMd).catch(function () {{
          if (shareStatus) shareStatus.textContent = 'Kopieren fehlgeschlagen — bitte Browser-Berechtigung pruefen.';
        }});
      }} else if (shareStatus) {{
        shareStatus.textContent = 'Zwischenablage im Browser nicht verfuegbar.';
      }}
    }});
  }}
}})();
</script>
<script type="module" src="/analytics-assets/consent.mjs?v=9fff07b5cc70" data-ga4-id="G-E2V0Q9SJ9V" data-ga4-host="getecoback.com" data-ga4-page="{CANONICAL}" data-ga4-title="Luftentfeuchter 3-Jahres-TCO-Matrix 2026 (12 Modelle) | EcoBack"></script>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    rendered = render_html()
    if "--check" in argv:
        if not OUT_PATH.exists() or OUT_PATH.read_text(encoding="utf-8") != rendered:
            print("::error::tco-entfeuchter-2026.html drifted; run python3 tools/build_tco_leaderboard.py")
            return 1
        print("build_tco_leaderboard --check: OK")
        return 0
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(rendered, encoding="utf-8")
    print(f"wrote {OUT_PATH} ({len(rendered)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
