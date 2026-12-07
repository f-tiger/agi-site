#!/usr/bin/env python3
"""Inject contextual winter handoff callouts on December /api/top winners.

Bridges winter-active AC and campervan visitors to immediate cold-season tasks
and adds an above-the-fold quick jump to the 10 °C model comparison on
luftentfeuchter-keller.html while keeping #ablauf-vor-kauf and all non-purchase
guidance intact.

Wrapped in <!--EB_WINTER_HANDOFF-->...<!--/EB_WINTER_HANDOFF--> so:
1. Re-runs are 100% idempotent.
2. build_agent_md.py automatically strips the commercial callout from .md mirrors.
3. check_adlabel.py verifies Werbekennzeichnung ("Anzeige ·") on any affiliate link.
"""
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
GUIDE = SITE / "guide"
MARKER_RE = re.compile(r"\n?<!--EB_WINTER_HANDOFF-->.*?<!--/EB_WINTER_HANDOFF-->\n?", re.S)

BOX_STYLE = (
    "background:#f3f8fc;border:1px solid #c9dff0;border-left:4px solid #0f6ba8;"
    "border-radius:12px;padding:14px 16px;margin:16px 0;font-size:14.5px;line-height:1.55;color:#1a2733;"
)

EN_WINTER_AC_CALLOUT = (
    f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Winter heating and humidity check" style="{BOX_STYLE}">'
    '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">❄️ Visiting in winter? Compare zone heating &amp; indoor laundry drying</strong>'
    '<p style="margin:0 0 6px;">Off-season portable AC research often overlaps with cold-season room heating or window condensation. Compare kWh running costs before buying a winter appliance:</p>'
    '<p style="margin:0;">'
    '🔥 <a href="/en/guide/electric-heater-40-sqm.html" style="font-weight:700;">Electric heater sizing &amp; kWh cost (40 m²) →</a> · '
    '💧 <a href="/en/guide/dehumidifier-20-sqm.html" style="font-weight:700;">Dehumidifier sizing (20 m²) →</a> · '
    '👕 <a href="/en/guide/dehumidifier-drying-clothes-cost.html" style="font-weight:700;">Drying clothes indoors: cost calculator →</a></p>'
    '</aside><!--/EB_WINTER_HANDOFF-->\n'
)

CALLOUTS: dict[str, str] = {
    "midea-portasplit-ausverkauft-alternativen.html": (
        f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Winter-Hinweis Heizen und Angebot" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">❄️ Im Winter hier? Wärmepumpen-Heizmodus &amp; Original-EAN prüfen</strong>'
        '<p style="margin:0 0 8px;">Die originale Midea PortaSplit (EAN <code>4048164116478</code>) arbeitet als Luft-Luft-Wärmepumpe auch zum Übergangs- und Zonenheizen. '
        'Rechne vorab gegen Gas oder Direktstrom und beachte Abtauzyklen bei Frost:</p>'
        '<p style="margin:0;">'
        '🔥 <a href="/guide/klimaanlage-mit-heizfunktion.html" style="font-weight:700;">Klimaanlage zum Heizen nutzen →</a> · '
        '🧮 <a href="/guide/heizkosten-vergleich-rechner.html" style="font-weight:700;">Heizkosten-Vergleichsrechner →</a> · '
        '📦 <a href="/guide/midea-portasplit-kaufen.html#portasplit-original-angebot" style="font-weight:700;">Original-Angebot (EAN 4048164116478) direkt prüfen →</a></p>'
        '</aside><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "klimaanlage-wann-kaufen.html": (
        f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Winter-Check Heizen und Raumklima" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">❄️ Jetzt im Winter relevant: Heizen per Split-Klimagerät &amp; Kälteschutz</strong>'
        '<p style="margin:0 0 6px;">Wenn du in der Nebensaison vergleichst, prüfe auch, ob ein Gerät mit Wärmepumpen-Heizfunktion in der Übergangszeit Heizkosten spart — '
        'oder ob an kalten Fenstern und im Keller zuerst Dämmung und Entfeuchtung zählen:</p>'
        '<p style="margin:0;">'
        '🔥 <a href="/guide/klimaanlage-mit-heizfunktion.html" style="font-weight:700;">Klimaanlage mit Heizfunktion →</a> · '
        '🪟 <a href="/guide/thermovorhang-ratgeber.html" style="font-weight:700;">Thermovorhang am kalten Fenster →</a> · '
        '💧 <a href="/guide/luftentfeuchter-keller.html" style="font-weight:700;">10-°C-Keller-Entfeuchter prüfen →</a></p>'
        '</aside><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "was-bedeutet-btu.html": (
        f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Winter-Hinweis BTU und Heizleistung" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">❄️ BTU im Winter umrechnen? Heizleistung (kW) &amp; Wärmepumpen-Check</strong>'
        '<p style="margin:0 0 6px;">9.000 BTU/h entsprechen rund 2,6 kW, 12.000 BTU/h rund 3,5 kW thermischer Leistung. Wenn du ein Klimagerät mit Wärmepumpe zum Übergangs- oder Zonenheizen prüfst, vergleiche vorab Strombedarf und Geräteklasse:</p>'
        '<p style="margin:0;">'
        '🔥 <a href="/guide/klimaanlage-mit-heizfunktion.html" style="font-weight:700;">Klimaanlage mit Heizfunktion (Wärmepumpe) →</a> · '
        '🧮 <a href="/guide/heizkosten-vergleich-rechner.html" style="font-weight:700;">Heizkosten-Vergleichsrechner →</a> · '
        '📦 <a href="/guide/midea-portasplit-kaufen.html#portasplit-original-angebot" style="font-weight:700;">Midea PortaSplit (Heiz- &amp; Kühlbetrieb) prüfen →</a></p>'
        '</aside><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "mobile-klimaanlage-ueberwintern.html": (
        f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Nächster Schritt für Fenster und Keller im Winter" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">❄️ Klimagerät eingelagert? Fenster gegen Kälte schützen &amp; Lagerraum trocken halten</strong>'
        '<p style="margin:0 0 6px;">Nach dem Abbau der Fensterabdichtung zieht es an alten Rahmen oft kalt herein — und im kühlen Keller entscheidet die Raumtemperatur (10–15 °C), ob der Lagerort wirklich trocken bleibt:</p>'
        '<p style="margin:0;">'
        '🪟 <a href="/guide/thermovorhang-ratgeber.html" style="font-weight:700;">Thermovorhang &amp; Zugluft am Fenster prüfen →</a> · '
        '💧 <a href="/guide/luftentfeuchter-keller.html" style="font-weight:700;">Luftentfeuchter für kalte Keller (10-°C-Check) →</a></p>'
        '</aside><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "fensterabdichtung-selber-bauen.html": (
        f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Winter-Lösung für kalte Fenster und Kondenswasser" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">❄️ Fenster im Winter kalt oder beschlagen?</strong>'
        '<p style="margin:0 0 6px;">Eine Sommer-Abluftplatte ersetzt keine Wärmedämmung. Gegen Kälteabstrahlung an geschlossenen Fenstern und zu hohe Winter-Luftfeuchte helfen zwei gezielte Checks:</p>'
        '<p style="margin:0;">'
        '🪟 <a href="/guide/thermovorhang-ratgeber.html" style="font-weight:700;">Thermovorhang gegen kalte Fensterflächen →</a> · '
        '💧 <a href="/guide/luftentfeuchter-keller.html" style="font-weight:700;">Feuchte &amp; Keller-Entfeuchter unter 15 °C prüfen →</a></p>'
        '</aside><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "klimaanlage-wohnmobil.html": (
        f'<!--EB_WINTER_HANDOFF--><aside class="eb-winter-handoff" aria-label="Wohnmobil im Winter trocken halten" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:4px;">🚐 Camper im Winterlager oder beim Wintercamping?</strong>'
        '<p style="margin:0 0 6px;">In der kalten Jahreszeit sind Kondenswasser an Kältebrücken und Polsterschimmel das größere Risiko im Wohnmobil — '
        'was ohne Landstrom wirklich funktioniert und wann Granulat reicht:</p>'
        '<p style="margin:0;">'
        '💧 <a href="/guide/wohnmobil-feuchtigkeit-winter.html" style="font-weight:700;">Wohnmobil im Winter vor Feuchtigkeit &amp; Schimmel schützen →</a></p>'
        '</aside><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "luftentfeuchter-keller.html": (
        f'<!--EB_WINTER_HANDOFF--><nav class="eb-winter-handoff" aria-label="Schnellsprung 10-Grad-Modellvergleich" style="{BOX_STYLE}">'
        '<strong style="display:block;color:#0a4d7a;margin-bottom:6px;">⚡ Schnellzugriff für kalte Keller (10–15 °C):</strong>'
        '<div style="display:flex;flex-wrap:wrap;gap:8px;">'
        '<a href="#eb-models" style="display:inline-flex;align-items:center;min-height:42px;padding:7px 14px;border-radius:8px;background:#0a4d7a;color:#fff;font-weight:800;text-decoration:none;">Direkt zum 10-°C-Modellvergleich ↓</a>'
        '<a href="#kaelte-pruefwerte" style="display:inline-flex;align-items:center;min-height:42px;padding:7px 13px;border-radius:8px;background:#fff;border:1px solid #0f6ba8;color:#0a4d7a;font-weight:700;text-decoration:none;">10-°C-Prüfwerte lesen ↓</a>'
        '<a href="#ablauf-vor-kauf" style="display:inline-flex;align-items:center;min-height:42px;padding:7px 13px;border-radius:8px;background:#fff;border:1px solid #9ab5c9;color:#1a2733;font-weight:700;text-decoration:none;">Schlauchablauf vor Kauf prüfen ↓</a>'
        '</div></nav><!--/EB_WINTER_HANDOFF-->\n'
    ),
    "en/guide/best-portable-air-conditioner-italy.html": EN_WINTER_AC_CALLOUT,
    "en/guide/best-portable-air-conditioner-europe-heatwave.html": EN_WINTER_AC_CALLOUT,
}


def inject_one(filename: str, block: str) -> bool:
    path = (SITE / filename) if "/" in filename else (GUIDE / filename)
    if not path.exists():
        raise FileNotFoundError(path)
    original = path.read_text(encoding="utf-8")
    cleaned = MARKER_RE.sub("\n", original)

    if filename == "luftentfeuchter-keller.html":
        # Place right below the first intro paragraph inside <article>, before <!--EB_CATALOG_ENTRY-->
        anchor = "<!--EB_CATALOG_ENTRY-->"
        if anchor not in cleaned:
            raise ValueError(f"Missing {anchor} in {filename}")
        updated = cleaned.replace(anchor, block + "  " + anchor, 1)
    else:
        # Place right before <!--EB_TOC--> so it sits immediately below the intro/Kurzantwort
        anchor = "<!--EB_TOC-->"
        if anchor not in cleaned:
            raise ValueError(f"Missing {anchor} in {filename}")
        updated = cleaned.replace(anchor, block + "  " + anchor, 1)

    if updated != original:
        path.write_text(updated, encoding="utf-8")
        return True
    return False


def main() -> int:
    changed = 0
    for filename, block in CALLOUTS.items():
        if inject_one(filename, block):
            changed += 1
    print(f"build_winter_handoff: {len(CALLOUTS)} high-traffic guides checked, {changed} updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
