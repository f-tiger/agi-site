#!/usr/bin/env python3
"""Generate 100% original, UWG- and PartnerNet-compliant German technical SVG diagrams,
visual product spec bars, and ImageObject JSON-LD blocks (zero network I/O, idempotent).

All figures inside every diagram strictly mirror manufacturer-documented values already
verified in sites/getecoback/data/ (zero self-run lab claims, zero 'Testsieger'/'Bester',
zero hardcoded product € offer prices).
"""
from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ASSETS = SITE / "assets"
BASE = "https://getecoback.com"

DIAGRAMS: dict[str, dict[str, str]] = {
    "danfoss-ventil": {
        "filename": "diag-danfoss-ventil-vergleich.svg",
        "title": "Heizkörperventil erkennen: M30 × 1,5 vs. Danfoss RA (23 mm), RAV (34 mm), RAVL (26 mm) & RTL",
        "alt": "Technische Maßzeichnung deutscher Heizkörperventile: M30 x 1,5 Schraubgewinde ohne Adapter, Danfoss RA 23 mm mit 4 Kerben, Danfoss RAV 34 mm mit Stiftverlängerung, Danfoss RAVL 26 mm und inkompatibles RTL-Fußbodenventil.",
        "caption": "Maßvergleich am Ventilflansch: Vor der Thermostat-Bestellung alten Kopf abnehmen und Außendurchmesser sowie Kerben prüfen (Quellen: Danfoss / tado° / AVM Montageunterlagen).",
        "width": "780",
        "height": "340",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 340" width="780" height="340" role="img" aria-labelledby="t-danfoss d-danfoss" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-danfoss">Heizkörperventil-Maßvergleich: M30 × 1,5, Danfoss RA, RAV, RAVL und RTL</title>
  <desc id="d-danfoss">Fünf Ventilprofile im Direktvergleich mit Flanschdurchmesser in Millimetern und Adapterhinweis.</desc>
  <rect width="780" height="340" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="34" font-size="16" font-weight="700" fill="#0f172a">Heizkörperventil-Typenschild &amp; Flanschmaß vor dem Thermostatkauf prüfen</text>
  <text x="24" y="54" font-size="12" fill="#475569">Alten Thermostatkopf abnehmen → Flanschdurchmesser mit Messschieber / Lineal messen → Kerben &amp; Gewinde vergleichen</text>

  <!-- 1: M30 x 1.5 -->
  <g transform="translate(20,76)">
    <rect width="140" height="236" rx="10" fill="#ffffff" stroke="#16a34a" stroke-width="1.5"/>
    <rect x="10" y="10" width="120" height="22" rx="5" fill="#dcfce7"/>
    <text x="70" y="25" text-anchor="middle" font-size="11" font-weight="700" fill="#166534">M30 × 1,5 Standard</text>
    <circle cx="70" cy="92" r="34" fill="#f1f5f9" stroke="#0f172a" stroke-width="2"/>
    <circle cx="70" cy="92" r="28" fill="none" stroke="#64748b" stroke-width="1.5" stroke-dasharray="3,2"/>
    <circle cx="70" cy="92" r="6" fill="#334155"/>
    <line x1="36" y1="138" x2="104" y2="138" stroke="#0f172a" stroke-width="1.5"/>
    <line x1="36" y1="133" x2="36" y2="143" stroke="#0f172a" stroke-width="1.5"/>
    <line x1="104" y1="133" x2="104" y2="143" stroke="#0f172a" stroke-width="1.5"/>
    <text x="70" y="154" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Ø 30 mm Gewinde</text>
    <text x="70" y="174" text-anchor="middle" font-size="11" fill="#334155">Feingewinde außen</text>
    <text x="70" y="194" text-anchor="middle" font-size="11" font-weight="600" fill="#166534">Kein Adapter nötig</text>
    <text x="70" y="212" text-anchor="middle" font-size="10" fill="#64748b">Heimeier · Oventrop*</text>
  </g>

  <!-- 2: Danfoss RA 23mm -->
  <g transform="translate(170,76)">
    <rect width="140" height="236" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.5"/>
    <rect x="10" y="10" width="120" height="22" rx="5" fill="#e0f2fe"/>
    <text x="70" y="25" text-anchor="middle" font-size="11" font-weight="700" fill="#075985">Danfoss RA</text>
    <circle cx="70" cy="92" r="25" fill="#f1f5f9" stroke="#0284c7" stroke-width="2"/>
    <rect x="67" y="63" width="6" height="6" fill="#0284c7"/>
    <rect x="67" y="115" width="6" height="6" fill="#0284c7"/>
    <rect x="41" y="89" width="6" height="6" fill="#0284c7"/>
    <rect x="93" y="89" width="6" height="6" fill="#0284c7"/>
    <circle cx="70" cy="92" r="5" fill="#334155"/>
    <line x1="45" y1="138" x2="95" y2="138" stroke="#0f172a" stroke-width="1.5"/>
    <text x="70" y="154" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Ø ~23 mm Klick</text>
    <text x="70" y="174" text-anchor="middle" font-size="11" fill="#334155">4 Kerben + Ringnut</text>
    <text x="70" y="194" text-anchor="middle" font-size="11" font-weight="600" fill="#0369a1">RA-Adapter (Metall)</text>
    <text x="70" y="212" text-anchor="middle" font-size="10" fill="#64748b">Oft im Set · Messing fester</text>
  </g>

  <!-- 3: Danfoss RAV 34mm -->
  <g transform="translate(320,76)">
    <rect width="140" height="236" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.5"/>
    <rect x="10" y="10" width="120" height="22" rx="5" fill="#e0f2fe"/>
    <text x="70" y="25" text-anchor="middle" font-size="11" font-weight="700" fill="#075985">Danfoss RAV</text>
    <circle cx="70" cy="92" r="37" fill="#f1f5f9" stroke="#0284c7" stroke-width="2"/>
    <rect x="67" y="51" width="6" height="6" fill="#0284c7"/>
    <rect x="67" y="127" width="6" height="6" fill="#0284c7"/>
    <rect x="29" y="89" width="6" height="6" fill="#0284c7"/>
    <rect x="105" y="89" width="6" height="6" fill="#0284c7"/>
    <circle cx="70" cy="92" r="7" fill="#0284c7"/>
    <line x1="33" y1="138" x2="107" y2="138" stroke="#0f172a" stroke-width="1.5"/>
    <text x="70" y="154" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Ø ~34 mm Altbau</text>
    <text x="70" y="174" text-anchor="middle" font-size="11" fill="#334155">Großer Hals + 4 Kerben</text>
    <text x="70" y="194" text-anchor="middle" font-size="11" font-weight="600" fill="#b45309">RAV + Stiftverlängerung</text>
    <text x="70" y="212" text-anchor="middle" font-size="10" fill="#64748b">Lieferumfang je Marke prüfen</text>
  </g>

  <!-- 4: Danfoss RAVL 26mm -->
  <g transform="translate(470,76)">
    <rect width="140" height="236" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.5"/>
    <rect x="10" y="10" width="120" height="22" rx="5" fill="#e0f2fe"/>
    <text x="70" y="25" text-anchor="middle" font-size="11" font-weight="700" fill="#075985">Danfoss RAVL</text>
    <circle cx="70" cy="92" r="29" fill="#f1f5f9" stroke="#0284c7" stroke-width="2"/>
    <rect x="67" y="59" width="6" height="6" fill="#0284c7"/>
    <rect x="67" y="119" width="6" height="6" fill="#0284c7"/>
    <rect x="37" y="89" width="6" height="6" fill="#0284c7"/>
    <rect x="97" y="89" width="6" height="6" fill="#0284c7"/>
    <circle cx="70" cy="92" r="5.5" fill="#334155"/>
    <line x1="41" y1="138" x2="99" y2="138" stroke="#0f172a" stroke-width="1.5"/>
    <text x="70" y="154" text-anchor="middle" font-size="12" font-weight="700" fill="#0f172a">Ø ~26 mm glatt</text>
    <text x="70" y="174" text-anchor="middle" font-size="11" fill="#334155">4 Kerben · Mittelmaß</text>
    <text x="70" y="194" text-anchor="middle" font-size="11" font-weight="600" fill="#0369a1">RAVL-Klemmadapter</text>
    <text x="70" y="212" text-anchor="middle" font-size="10" fill="#64748b">Nicht mit RA 23 mm verwechseln</text>
  </g>

  <!-- 5: RTL / Handrad -->
  <g transform="translate(620,76)">
    <rect width="140" height="236" rx="10" fill="#fff1f2" stroke="#e11d48" stroke-width="1.5"/>
    <rect x="10" y="10" width="120" height="22" rx="5" fill="#ffe4e6"/>
    <text x="70" y="25" text-anchor="middle" font-size="11" font-weight="700" fill="#9f1239">RTL / Handrad</text>
    <circle cx="70" cy="92" r="30" fill="#ffffff" stroke="#e11d48" stroke-width="2"/>
    <line x1="48" y1="70" x2="92" y2="114" stroke="#e11d48" stroke-width="3"/>
    <line x1="92" y1="70" x2="48" y2="114" stroke="#e11d48" stroke-width="3"/>
    <text x="70" y="154" text-anchor="middle" font-size="12" font-weight="700" fill="#9f1239">Nicht umrüsten</text>
    <text x="70" y="174" text-anchor="middle" font-size="11" fill="#881337">Rücklaufbegrenzer</text>
    <text x="70" y="194" text-anchor="middle" font-size="11" font-weight="600" fill="#9f1239">Kein Funk-Thermostat</text>
    <text x="70" y="212" text-anchor="middle" font-size="10" fill="#881337">Fußbodenheizung / Fachbetrieb</text>
  </g>
</svg>""",
    },
    "keller-temperaturkurve": {
        "filename": "diag-keller-entfeuchter-temperaturkurve.svg",
        "title": "Luftentfeuchter im kalten Keller: 10 °C vs. 20 °C vs. 30 °C Entfeuchtungsleistung",
        "alt": "Balken- und Kurvendiagramm der dokumentierten Entfeuchtungsleistung: Ein 12-L-Kompressor-Luftentfeuchter sinkt von 12 L/Tag Nennklasse (30 °C/80 % rF) auf 5,40 L/Tag (20 °C/60 % rF) und 1,97 L/Tag im 10-°C-Keller, während ein Adsorptionsentfeuchter (DD8L Junior / TTR 57 E) bei 5–12 °C ca. 8–9 L/Tag hält.",
        "caption": "Warum „20 Liter/Tag“ im ungeheizten Keller täuscht: Hersteller-Nennwerte gelten meist bei 30 °C / 80 % rF. Unter 12 °C bricht der Kompressor-Entzug stark ein (Quellen: Meaco & Trotec Datenblätter DE).",
        "width": "780",
        "height": "330",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 330" width="780" height="330" role="img" aria-labelledby="t-keller d-keller" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-keller">Luftentfeuchter-Leistungsabfall bei 10 °C Keller vs. 20 °C Wohnraum vs. 30 °C Nennwert</title>
  <desc id="d-keller">Dokumentierte Herstellerwerte in Litern pro 24 Stunden für Kompressor- und Adsorptionsgeräte.</desc>
  <rect width="780" height="330" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="34" font-size="16" font-weight="700" fill="#0f172a">Realer Wasserentzug (L / 24 h): Warum die 30-°C-Kartonangabe im Keller nicht gilt</text>
  <text x="24" y="54" font-size="12" fill="#475569">Dokumentierte Hersteller-Messpunkte bei 60 % rF (Keller / Wohnraum) gegenüber Nennklasse (30 °C / 80 % rF)</text>

  <!-- Grid -->
  <line x1="180" y1="84" x2="730" y2="84" stroke="#e2e8f0" stroke-width="1"/>
  <line x1="180" y1="158" x2="730" y2="158" stroke="#e2e8f0" stroke-width="1"/>
  <line x1="180" y1="232" x2="730" y2="232" stroke="#e2e8f0" stroke-width="1"/>

  <!-- Row 1: 10 C Keller -->
  <text x="24" y="102" font-size="13" font-weight="700" fill="#0f172a">10 °C / 60 % rF</text>
  <text x="24" y="118" font-size="11" fill="#0369a1">Ungeheizter Keller</text>
  <rect x="180" y="88" width="88" height="20" rx="4" fill="#38bdf8"/>
  <text x="276" y="103" font-size="11" font-weight="600" fill="#0f172a">1,97 L/Tag · Kompressor 12L (Arete Two 12L, 111 W)</text>
  <rect x="180" y="113" width="153" height="18" rx="4" fill="#0284c7"/>
  <text x="341" y="126" font-size="11" fill="#334155">3,40 L/Tag · Kompressor 20L (Arete One 20L, 180 W)</text>
  <rect x="180" y="135" width="360" height="18" rx="4" fill="#d97706"/>
  <text x="548" y="148" font-size="11" font-weight="700" fill="#92400e">~8,0 L/Tag · Adsorption (DD8L Junior, 330/650 W)</text>

  <!-- Row 2: 20 C Wohnraum -->
  <text x="24" y="180" font-size="13" font-weight="700" fill="#0f172a">20 °C / 60 % rF</text>
  <text x="24" y="196" font-size="11" fill="#15803d">Wohnraum / Wäsche</text>
  <rect x="180" y="168" width="243" height="20" rx="4" fill="#22c55e"/>
  <text x="431" y="183" font-size="11" font-weight="600" fill="#0f172a">5,40 L/Tag · Kompressor 12L (136 W → effizienter pro Liter)</text>
  <rect x="180" y="194" width="382" height="20" rx="4" fill="#15803d"/>
  <text x="570" y="209" font-size="11" font-weight="600" fill="#0f172a">8,50 L/Tag · Kompressor 20L (216 W)</text>

  <!-- Row 3: 30 C Prospektwert -->
  <text x="24" y="254" font-size="13" font-weight="700" fill="#64748b">30 °C / 80 % rF</text>
  <text x="24" y="270" font-size="11" fill="#64748b">Karton-Nennklasse</text>
  <rect x="180" y="242" width="540" height="22" rx="4" fill="#cbd5e1"/>
  <text x="192" y="257" font-size="11" font-weight="600" fill="#334155">12 L bis 20 L / Tag Nennklasse — kommt in deutschen Kellern im Winter praktisch nie vor</text>

  <rect x="24" y="286" width="732" height="30" rx="6" fill="#eff6ff"/>
  <text x="36" y="305" font-size="11.5" font-weight="600" fill="#1e3a8a">Faustregel nach Datenblatt: Unter 12 °C Dauertemperatur Adsorption prüfen · Ab 15 °C arbeitet der Kompressor deutlich stromsparender pro Liter.</text>
</svg>""",
    },
    "miele-beutel": {
        "filename": "diag-miele-beutel-gn-fjm-tu.svg",
        "title": "Miele Staubsaugerbeutel erkennen: GN (Blau) vs. FJM (Rot) vs. Guard TU / CO",
        "alt": "Schematischer Vergleich der Miele HyClean Staubsaugerbeutel-Halteplatten: GN blau (12421170) für Complete C2/C3 und Classic C1, FJM rot (12421180) für Compact C1/C2, sowie TU (12557060) und CO (12557080) für Guard S1, M1 und L1.",
        "caption": "„Miele C2“ allein reicht nicht: Complete C2 benötigt HyClean GN (12421170), Compact C2 dagegen HyClean FJM (12421180). Neue Guard-Baureihen nutzen TU oder CO (Quelle: Miele Deutschland Teilezuordnung).",
        "width": "780",
        "height": "300",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 300" width="780" height="300" role="img" aria-labelledby="t-miele d-miele" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-miele">Miele Staubsaugerbeutel-Halteplatten: GN, FJM und Guard TU / CO</title>
  <desc id="d-miele">Zuordnung der deutschen Miele-Beuteltypen nach Baureihe am Typenschild.</desc>
  <rect width="780" height="300" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="34" font-size="16" font-weight="700" fill="#0f172a">Miele-Beutel am Typenschild unterscheiden: GN · FJM · Guard TU / CO</text>
  <text x="24" y="54" font-size="12" fill="#475569">Häufigster Fehlkauf: „Complete C2“ (GN) mit „Compact C2“ (FJM) verwechselt — Halteplatten rasten unterschiedlich ein</text>

  <!-- Card 1: GN -->
  <g transform="translate(24,74)">
    <rect width="232" height="202" rx="10" fill="#ffffff" stroke="#2563eb" stroke-width="2"/>
    <rect x="16" y="14" width="76" height="54" rx="6" fill="#dbeafe" stroke="#1d4ed8" stroke-width="2"/>
    <circle cx="54" cy="41" r="14" fill="#1d4ed8"/>
    <text x="106" y="34" font-size="15" font-weight="700" fill="#1e3a8a">HyClean GN</text>
    <text x="106" y="52" font-size="11.5" font-weight="600" fill="#2563eb">Teilenr. 12421170</text>
    <text x="16" y="92" font-size="12" font-weight="700" fill="#0f172a">Passende Baureihen (DE):</text>
    <text x="16" y="112" font-size="11.5" fill="#334155">• Complete C2 &amp; Complete C3</text>
    <text x="16" y="130" font-size="11.5" fill="#334155">• Classic C1</text>
    <text x="16" y="148" font-size="11.5" fill="#334155">• S8000–S8999 (S8), S5, S2</text>
    <text x="16" y="180" font-size="10.5" fill="#1e40af">Kennfarbe Halteplatte: Blau</text>
  </g>

  <!-- Card 2: FJM -->
  <g transform="translate(274,74)">
    <rect width="232" height="202" rx="10" fill="#ffffff" stroke="#dc2626" stroke-width="2"/>
    <rect x="16" y="14" width="76" height="54" rx="6" fill="#fee2e2" stroke="#dc2626" stroke-width="2"/>
    <circle cx="54" cy="41" r="14" fill="#dc2626"/>
    <text x="106" y="34" font-size="15" font-weight="700" fill="#991b1b">HyClean FJM</text>
    <text x="106" y="52" font-size="11.5" font-weight="600" fill="#dc2626">Teilenr. 12421180</text>
    <text x="16" y="92" font-size="12" font-weight="700" fill="#0f172a">Passende Baureihen (DE):</text>
    <text x="16" y="112" font-size="11.5" fill="#334155">• Compact C1 &amp; Compact C2</text>
    <text x="16" y="130" font-size="11.5" fill="#334155">• Complete C1</text>
    <text x="16" y="148" font-size="11.5" fill="#334155">• S6000–S6999 (S6), S4</text>
    <text x="16" y="180" font-size="10.5" fill="#991b1b">Kennfarbe Halteplatte: Rot</text>
  </g>

  <!-- Card 3: Guard TU / CO -->
  <g transform="translate(524,74)">
    <rect width="232" height="202" rx="10" fill="#ffffff" stroke="#0d9488" stroke-width="2"/>
    <rect x="16" y="14" width="76" height="54" rx="6" fill="#ccfbf1" stroke="#0d9488" stroke-width="2"/>
    <rect x="40" y="27" width="28" height="28" rx="6" fill="#0d9488"/>
    <text x="106" y="34" font-size="15" font-weight="700" fill="#115e59">HyClean TU / CO</text>
    <text x="106" y="52" font-size="11" font-weight="600" fill="#0f766e">12557060 · 12557080</text>
    <text x="16" y="92" font-size="12" font-weight="700" fill="#0f172a">Neue Guard-Generation:</text>
    <text x="16" y="112" font-size="11.5" fill="#334155">• TU (12557060): Guard S1 &amp; L1</text>
    <text x="16" y="130" font-size="11.5" fill="#334155">• CO (12557080): Guard M1</text>
    <text x="16" y="148" font-size="11.5" fill="#334155">• ComfortFit-Verriegelung prüfen</text>
    <text x="16" y="180" font-size="10.5" fill="#115e59">Beutellos Boost CX1: kein Beutel</text>
  </g>
</svg>""",
    },
    "entfeuchter-ablauf": {
        "filename": "diag-entfeuchter-ablauf-gefaelle.svg",
        "title": "Luftentfeuchter Dauerablauf im Keller: Tank vs. Schlauch mit Gefälle vs. Kondensatpumpe",
        "alt": "Technische Skizze der drei Entwässerungswege beim Luftentfeuchter: Tankbetrieb mit Schwimmerabschaltung, Schlauchablauf mit durchgehendem Gefälle zum Bodenablauf und Kondensatpumpe für höher gelegene Waschbecken oder Kellerfenster.",
        "caption": "Ein normaler Ablaufschlauch fördert Wasser nur bergab (Schwerkraft). Liegt das Waschbecken höher als der Gerätestutzen, stoppt der Ablauf oder füllt den Tank — dann braucht es ein Modell mit Pumpe oder Aufstellhöhe.",
        "width": "780",
        "height": "290",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 290" width="780" height="290" role="img" aria-labelledby="t-ablauf d-ablauf" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-ablauf">Luftentfeuchter-Entwässerung: Tank, Schwerkraft-Gefälle und Kondensatpumpe</title>
  <desc id="d-ablauf">Drei Einbausituationen im Keller mit Höhenlage des Ablaufs.</desc>
  <rect width="780" height="290" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="34" font-size="16" font-weight="700" fill="#0f172a">Dauerablauf vor dem Kauf klären: Wo liegt dein Abfluss im Keller?</text>
  <text x="24" y="54" font-size="12" fill="#475569">Ohne eingebaute Pumpe darf der Schlauch an keiner Stelle über die Höhe des Geräteauslasses steigen</text>

  <!-- Panel 1: Tank -->
  <g transform="translate(24,72)">
    <rect width="232" height="194" rx="10" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>
    <text x="16" y="26" font-size="13" font-weight="700" fill="#0f172a">1. Interner Wassertank</text>
    <rect x="80" y="46" width="72" height="92" rx="8" fill="#f1f5f9" stroke="#334155" stroke-width="2"/>
    <rect x="88" y="96" width="56" height="34" rx="4" fill="#bae6fd"/>
    <text x="116" y="117" text-anchor="middle" font-size="10.5" font-weight="700" fill="#0369a1">2,5 – 4,8 L</text>
    <text x="16" y="158" font-size="11" fill="#334155">✓ Kein Abfluss nötig · Auto-Stopp</text>
    <text x="16" y="176" font-size="11" fill="#b45309">! Regelmäßig von Hand leeren</text>
  </g>

  <!-- Panel 2: Gravity Slope -->
  <g transform="translate(274,72)">
    <rect width="232" height="194" rx="10" fill="#ffffff" stroke="#16a34a" stroke-width="1.5"/>
    <text x="16" y="26" font-size="13" font-weight="700" fill="#166534">2. Schlauch mit Gefälle</text>
    <rect x="28" y="46" width="64" height="82" rx="7" fill="#f1f5f9" stroke="#334155" stroke-width="2"/>
    <path d="M 92 98 L 188 132" fill="none" stroke="#0284c7" stroke-width="4" stroke-linecap="round"/>
    <rect x="172" y="132" width="38" height="10" rx="2" fill="#475569"/>
    <text x="148" y="106" font-size="10.5" font-weight="700" fill="#166534">stetig bergab ↓</text>
    <text x="16" y="158" font-size="11" fill="#334155">✓ Bodenablauf tiefer als Stutzen</text>
    <text x="16" y="176" font-size="11" fill="#334155">! Schlauch Ø (z. B. 10/12 mm) prüfen</text>
  </g>

  <!-- Panel 3: Pump uphill -->
  <g transform="translate(524,72)">
    <rect width="232" height="194" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.5"/>
    <text x="16" y="26" font-size="13" font-weight="700" fill="#075985">3. Abfluss liegt höher (Waschbecken)</text>
    <rect x="28" y="64" width="64" height="74" rx="7" fill="#f1f5f9" stroke="#334155" stroke-width="2"/>
    <path d="M 92 114 C 130 114, 130 52, 178 52 L 194 64" fill="none" stroke="#0284c7" stroke-width="3.5" stroke-dasharray="6,3"/>
    <rect x="176" y="64" width="38" height="22" rx="4" fill="#e2e8f0" stroke="#475569" stroke-width="1.5"/>
    <text x="136" y="46" font-size="10.5" font-weight="700" fill="#0369a1">Pumpe nötig ↑</text>
    <text x="16" y="158" font-size="11" fill="#334155">✓ Nur mit Kondensatpumpe förderbar</text>
    <text x="16" y="176" font-size="11" fill="#9f1239">✕ Schwerkraftschlauch läuft nicht hoch</text>
  </g>
</svg>""",
    },
    "waesche-kosten": {
        "filename": "diag-waesche-trocknungskosten.svg",
        "title": "Wäsche im Winter trocknen: Wärmepumpentrockner vs. Luftentfeuchter vs. Heizungsluft",
        "alt": "Vergleichsgrafik zur Wäschetrocknung in der Wohnung: Wärmepumpentrockner, Luftentfeuchter im geschlossenen Raum mit Wäschemodus und freies Trocknen ohne Entfeuchtung (Schimmelrisiko ab 60 % relativer Luftfeuchte an kalten Außenwänden).",
        "caption": "Eine Waschladung gibt ca. 1,5–2,5 Liter Wasser an die Raumluft ab. Ohne Entfeuchtung oder Querlüften steigt die Feuchte an kalten Außenwänden rasch über die 60-%-Schimmelschwelle.",
        "width": "780",
        "height": "280",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 280" width="780" height="280" role="img" aria-labelledby="t-waesche d-waesche" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-waesche">Wäschetrocknung im Winter: Stromverbrauch und Raumfeuchte im Vergleich</title>
  <desc id="d-waesche">Drei Trocknungswege im Winter nach Energieeinsatz und Feuchtebelastung für den Wohnraum.</desc>
  <rect width="780" height="280" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="34" font-size="16" font-weight="700" fill="#0f172a">Wäsche trocknen im Winter: Strombedarf pro Ladung &amp; Feuchte-Schutz</text>
  <text x="24" y="54" font-size="12" fill="#475569">Beispielrechnung bei 0,32 €/kWh — exakte Werte hängen von Schleuderdrehzahl, Beladung und Raumtemperatur ab</text>

  <g transform="translate(24,72)">
    <rect width="232" height="184" rx="10" fill="#ffffff" stroke="#16a34a" stroke-width="1.5"/>
    <text x="16" y="26" font-size="13" font-weight="700" fill="#166534">Luftentfeuchter (Wäschemodus)</text>
    <text x="16" y="58" font-size="22" font-weight="800" fill="#0f172a">~0,8 – 1,4 kWh</text>
    <text x="16" y="78" font-size="11.5" fill="#15803d">≈ 0,26 – 0,45 € je Ladung (bei 32 ct)</text>
    <text x="16" y="108" font-size="11" fill="#334155">• Kleiner geschlossener Raum (≥18 °C)</text>
    <text x="16" y="126" font-size="11" fill="#334155">• Schont empfindliche Textilien</text>
    <text x="16" y="144" font-size="11" fill="#334155">• Hält Raumluft aktiv &lt; 60 % rF</text>
    <text x="16" y="168" font-size="10.5" fill="#64748b">Dauer: ca. 4 – 6 Stunden</text>
  </g>

  <g transform="translate(274,72)">
    <rect width="232" height="184" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.5"/>
    <text x="16" y="26" font-size="13" font-weight="700" fill="#075985">Wärmepumpentrockner</text>
    <text x="16" y="58" font-size="22" font-weight="800" fill="#0f172a">~1,3 – 1,9 kWh</text>
    <text x="16" y="78" font-size="11.5" fill="#0369a1">≈ 0,42 – 0,61 € je Vollbeladung</text>
    <text x="16" y="108" font-size="11" fill="#334155">• Kein Wäscheständer im Wohnraum</text>
    <text x="16" y="126" font-size="11" fill="#334155">• 60 cm Stellplatz / Säule nötig</text>
    <text x="16" y="144" font-size="11" fill="#334155">• Kondensator/Flusensieb sauber halten</text>
    <text x="16" y="168" font-size="10.5" fill="#64748b">Dauer: ca. 2 – 3 Stunden</text>
  </g>

  <g transform="translate(524,72)">
    <rect width="232" height="184" rx="10" fill="#fff7ed" stroke="#d97706" stroke-width="1.5"/>
    <text x="16" y="26" font-size="13" font-weight="700" fill="#92400e">Ohne Gerät in der Wohnung</text>
    <text x="16" y="58" font-size="22" font-weight="800" fill="#92400e">+1,5 bis 2,5 L H₂O</text>
    <text x="16" y="78" font-size="11.5" fill="#b45309">Versteckte Heizverluste durch Dauerlüften</text>
    <text x="16" y="108" font-size="11" fill="#334155">• Feuchte schlägt an kalter Wand nieder</text>
    <text x="16" y="126" font-size="11" fill="#334155">• Ab &gt;60 % rF an Wärmebrücken kritisch</text>
    <text x="16" y="144" font-size="11" fill="#334155">• Hygrometer an kältester Außenwand!</text>
    <text x="16" y="168" font-size="10.5" fill="#92400e">Immer mit Hygrometer kontrollieren</text>
  </g>
</svg>""",
    },
    "kaercher-teile": {
        "filename": "diag-kaercher-kartusche-filterbeutel.svg",
        "title": "Kärcher Ersatzteile nach Typenschild: SC 3 / SC 1 Entkalkungskartusche & WD 3 / WD 4 Filterbeutel",
        "alt": "Übersichtsgrafik der deutschen Kärcher-Ersatzteilnummern: SC 3 EasyFix (1.513-650.0) nutzt Kartusche 2.863-018.0, SC 1 Multi (1.516-404.0) nutzt 2.863-104.0; WD 3 V-17/4/20 nutzt KFI 357 (2.863-314.0), WD 4 P V-20/5/22 nutzt KFI 487 (2.863-006.0).",
        "caption": "Gleicher Markenname, unterschiedliche Aufnahme: Vor dem Nachkauf die 8-stellige Kärcher-Gerätenummer (z. B. 1.513-650.0 oder 1.628-130.0) vom Typenschild ablesen.",
        "width": "780",
        "height": "270",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 270" width="780" height="270" role="img" aria-labelledby="t-kaercher d-kaercher" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-kaercher">Kärcher Typenschild-Zuordnung: SC-Entkalkungskartuschen und WD-Filterbeutel</title>
  <desc id="d-kaercher">Vier häufig verwechselte Kärcher-Verbrauchsteile mit exakter Gerätenummer und EAN.</desc>
  <rect width="780" height="270" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="34" font-size="16" font-weight="700" fill="#0f172a">Kärcher-Teilenummer am Typenschild abgleichen (Dampfreiniger &amp; Nass-/Trockensauger)</text>
  <text x="24" y="54" font-size="12" fill="#475569">Achte auf die exakte 1.xxx-xxx.0 Gerätenummer — SC 3 und SC 1 bzw. WD 3 und WD 4 nutzen verschiedene Einsätze</text>

  <g transform="translate(24,72)">
    <rect width="356" height="174" rx="10" fill="#ffffff" stroke="#eab308" stroke-width="2"/>
    <rect x="14" y="12" width="328" height="24" rx="5" fill="#fef9c3"/>
    <text x="24" y="28" font-size="12" font-weight="700" fill="#854d0e">Dampfreiniger: Entkalkungskartuschen</text>
    <text x="20" y="60" font-size="12.5" font-weight="700" fill="#0f172a">SC 3 EasyFix (1.513-650.0)</text>
    <text x="20" y="78" font-size="11.5" fill="#1e293b">→ Kartusche <tspan font-weight="700" fill="#0369a1">2.863-018.0</tspan> · EAN 4054278026213</text>
    <line x1="20" y1="94" x2="336" y2="94" stroke="#e2e8f0"/>
    <text x="20" y="116" font-size="12.5" font-weight="700" fill="#0f172a">SC 1 Multi (1.516-404.0)</text>
    <text x="20" y="134" font-size="11.5" fill="#1e293b">→ Kartusche klein <tspan font-weight="700" fill="#b45309">2.863-104.0</tspan> · EAN 4066529064912</text>
    <text x="20" y="158" font-size="10.5" fill="#64748b">Hinweis: SC 2 EasyFix nutzt Kessel ohne Steckkartusche.</text>
  </g>

  <g transform="translate(400,72)">
    <rect width="356" height="174" rx="10" fill="#ffffff" stroke="#eab308" stroke-width="2"/>
    <rect x="14" y="12" width="328" height="24" rx="5" fill="#fef9c3"/>
    <text x="24" y="28" font-size="12" font-weight="700" fill="#854d0e">Nass-/Trockensauger: Vliesfilterbeutel</text>
    <text x="20" y="60" font-size="12.5" font-weight="700" fill="#0f172a">WD 3 V-17/4/20 (1.628-130.0)</text>
    <text x="20" y="78" font-size="11.5" fill="#1e293b">→ <tspan font-weight="700" fill="#0369a1">KFI 357 (2.863-314.0)</tspan> · EAN 4054278777689</text>
    <line x1="20" y1="94" x2="336" y2="94" stroke="#e2e8f0"/>
    <text x="20" y="116" font-size="12.5" font-weight="700" fill="#0f172a">WD 4 P V-20/5/22 (1.628-270.0)</text>
    <text x="20" y="134" font-size="11.5" fill="#1e293b">→ <tspan font-weight="700" fill="#b45309">KFI 487 (2.863-006.0)</tspan> · EAN 4039784945241</text>
    <text x="20" y="158" font-size="10.5" fill="#64748b">Beim Nasssaugen freier Flüssigkeit Beutel laut Anleitung entnehmen.</text>
  </g>
</svg>""",
    },
    "entfeuchter-tco-bauarten": {
        "filename": "diag-entfeuchter-tco-bauarten.svg",
        "title": "4 Entfeuchtungs-Bauarten im Physik- & Stromverbrauch-Vergleich: Mini-Peltier vs. Granulat vs. Kompressor vs. Adsorption",
        "alt": "Technisches Diagramm der vier Entfeuchtungsklassen: Mini-Peltier (25 W, unter 0,2 L/Tag bei 20 Grad), Calciumchlorid-Granulat (nur für geschlossene Schränke), Kompressor-Luftentfeuchter ab 15 Grad (5,4 bis 8,5 L/Tag bei 136 bis 216 W) und Adsorptionsentfeuchter für kalte Keller unter 12 Grad (5,2 bis 7,4 L/Tag bei 330 bis 443 W).",
        "caption": "Eine einzige 4-kg-Wäscheladung gibt rund 2,0 bis 2,5 Liter Wasser ab. Mini-Peltier-Geräte (25 W) und Granulatboxen schaffen im kühlen Zimmer nur Bruchteile davon; ab 15 °C ist der Kompressor pro Liter am sparsamsten, unter 12 °C hält Adsorption den Entzug ohne Vereisung stabil.",
        "width": "780",
        "height": "330",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 330" width="780" height="330" role="img" aria-labelledby="t-tco d-tco" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-tco">Entfeuchtungs-Bauarten im Physik- und Effizienzvergleich</title>
  <desc id="d-tco">Gegenüberstellung von Mini-Peltier, Granulat, Kompressor und Adsorption bei Wohnraum- und Kellertemperatur.</desc>
  <rect width="780" height="330" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="32" font-size="15.5" font-weight="700" fill="#0f172a">Physik-Check: Welche Bauart schafft real 2,5 Liter Wäsche- oder Kellerfeuchte?</text>
  <text x="24" y="51" font-size="11.5" fill="#475569">Referenzlast: 1 Waschladung ≈ 2,0–2,5 L Wasser · 2 Personen über Nacht ≈ 0,6–0,8 L Wasser</text>

  <!-- Col 1: Peltier -->
  <g transform="translate(20,68)">
    <rect width="174" height="208" rx="10" fill="#fff1f2" stroke="#e11d48" stroke-width="1.8"/>
    <text x="14" y="24" font-size="12.5" font-weight="700" fill="#9f1239">1. Mini-Peltier</text>
    <text x="14" y="41" font-size="10.5" fill="#be123c">23–40 W Thermoelektrik</text>
    <rect x="14" y="56" width="146" height="14" rx="4" fill="#ffe4e6"/>
    <rect x="14" y="56" width="14" height="14" rx="4" fill="#e11d48"/>
    <text x="14" y="86" font-size="11" font-weight="700" fill="#881337">~0,15–0,25 L / 24 h</text>
    <text x="14" y="104" font-size="10.5" fill="#4c0519">• Unter 15 °C kaum Kondensat</text>
    <text x="14" y="122" font-size="10.5" fill="#4c0519">• Für 2,5 L Wäsche zu schwach</text>
    <text x="14" y="140" font-size="10.5" fill="#4c0519">• Hoher kWh-Aufwand je Liter</text>
    <rect x="14" y="168" width="146" height="26" rx="5" fill="#ffe4e6"/>
    <text x="87" y="185" text-anchor="middle" font-size="10.5" font-weight="700" fill="#9f1239">Fehlkauf für Wohnräume</text>
  </g>

  <!-- Col 2: Granulat -->
  <g transform="translate(208,68)">
    <rect width="174" height="208" rx="10" fill="#fffbeb" stroke="#d97706" stroke-width="1.8"/>
    <text x="14" y="24" font-size="12.5" font-weight="700" fill="#92400e">2. Granulat-Box</text>
    <text x="14" y="41" font-size="10.5" fill="#b45309">Calciumchlorid (0 W)</text>
    <rect x="14" y="56" width="146" height="14" rx="4" fill="#fef3c7"/>
    <rect x="14" y="56" width="8" height="14" rx="4" fill="#d97706"/>
    <text x="14" y="86" font-size="11" font-weight="700" fill="#78350f">~0,8–1,2 L pro 1-kg-Tab</text>
    <text x="14" y="104" font-size="10.5" fill="#451a03">• Über mehrere Wochen verteilt</text>
    <text x="14" y="122" font-size="10.5" fill="#451a03">• Gut für Schrank / Auto / Box</text>
    <text x="14" y="140" font-size="10.5" fill="#451a03">• Laufender Nachfüllbedarf</text>
    <rect x="14" y="168" width="146" height="26" rx="5" fill="#fef3c7"/>
    <text x="87" y="185" text-anchor="middle" font-size="10.5" font-weight="700" fill="#92400e">Nur unter 2 m³ Volumen</text>
  </g>

  <!-- Col 3: Kompressor -->
  <g transform="translate(396,68)">
    <rect width="174" height="208" rx="10" fill="#f0fdf4" stroke="#16a34a" stroke-width="2"/>
    <text x="14" y="24" font-size="12.5" font-weight="700" fill="#166534">3. Kompressor</text>
    <text x="14" y="41" font-size="10.5" fill="#15803d">136–260 W · Hygrostat</text>
    <rect x="14" y="56" width="146" height="14" rx="4" fill="#dcfce7"/>
    <rect x="14" y="56" width="132" height="14" rx="4" fill="#16a34a"/>
    <text x="14" y="86" font-size="11" font-weight="700" fill="#14532d">5,4–8,5 L / 24 h (20 °C)</text>
    <text x="14" y="104" font-size="10.5" fill="#14532d">• ~0,6–0,9 kWh je Liter (20 °C)</text>
    <text x="14" y="122" font-size="10.5" fill="#14532d">• Bei 10 °C nur ~2,0–3,4 L/Tag</text>
    <text x="14" y="140" font-size="10.5" fill="#14532d">• Optional mit H13-HEPA</text>
    <rect x="14" y="168" width="146" height="26" rx="5" fill="#dcfce7"/>
    <text x="87" y="185" text-anchor="middle" font-size="10.5" font-weight="700" fill="#166534">Ideal ab 15 °C &amp; Wäsche</text>
  </g>

  <!-- Col 4: Adsorption -->
  <g transform="translate(584,68)">
    <rect width="176" height="208" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="2"/>
    <text x="14" y="24" font-size="12.5" font-weight="700" fill="#1e40af">4. Adsorption</text>
    <text x="14" y="41" font-size="10.5" fill="#1d4ed8">330–650 W · Rotor</text>
    <rect x="14" y="56" width="148" height="14" rx="4" fill="#dbeafe"/>
    <rect x="14" y="56" width="118" height="14" rx="4" fill="#2563eb"/>
    <text x="14" y="86" font-size="11" font-weight="700" fill="#1e3a8a">5,2–7,4 L / 24 h (10 °C)</text>
    <text x="14" y="104" font-size="10.5" fill="#1e3a8a">• Kein Vereisen bei 1–12 °C</text>
    <text x="14" y="122" font-size="10.5" fill="#1e3a8a">• Erwärmt Ausblasluft leicht</text>
    <text x="14" y="140" font-size="10.5" fill="#1e3a8a">• Höherer Wattbedarf ab 18 °C</text>
    <rect x="14" y="168" width="148" height="26" rx="5" fill="#dbeafe"/>
    <text x="88" y="185" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1e40af">Ideal für Keller &lt; 12 °C</text>
  </g>

  <rect x="20" y="288" width="740" height="28" rx="6" fill="#0f172a"/>
  <text x="34" y="306" font-size="11" font-weight="600" fill="#f8fafc">3-Jahres-TCO-Regel: Nicht auf den 30-°C-Kartonwert schauen — Watt pro real entzogenem Liter bei deiner Raumtemperatur entscheidet.</text>
</svg>""",
    },
    "fenstergummi-taupunkt": {
        "filename": "diag-fenstergummi-taupunkt-schimmel.svg",
        "title": "Schimmel am Fenstergummi & Glasrand: DIN 4108-2 Schwelle (12,6 °C / 80 % rF) und Taupunkt (9,3 °C)",
        "alt": "Querschnitt durch Fensterflügel, Randverbund, Silikon-/EPDM-Dichtung und Rollladenkasten: Bei 20 Grad Raumluft und 50 Prozent Luftfeuchte beginnt Schimmelrisiko ab 12,6 Grad Oberflächentemperatur (80 Prozent Oberflächenfeuchte nach DIN 4108-2) und Tropfwasser ab 9,3 Grad Taupunkt.",
        "caption": "Schimmel braucht kein sichtbares Tropfwasser: Schon bei 80 % relativer Feuchte direkt an der kalten Fensterfuge (12,6 °C bei 20 °C / 50 % Raumluft gemäß DIN 4108-2) keimen Sporen. Auf Silikon/EPDM 70–80 % Isopropylalkohol statt Speiseessig nutzen.",
        "width": "780",
        "height": "310",
        "svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 780 310" width="780" height="310" role="img" aria-labelledby="t-fg d-fg" font-family="system-ui,-apple-system,'Segoe UI',Roboto,sans-serif">
  <title id="t-fg">Wärmebrücke am Fenstergummi und Rollladenkasten nach DIN 4108-2</title>
  <desc id="d-fg">Temperaturzonen am Glasrand und Dichtgummi im Vergleich zu Schimmelschwelle und Taupunkt.</desc>
  <rect width="780" height="310" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="24" y="32" font-size="15.5" font-weight="700" fill="#0f172a">Warum Fenstergummi &amp; Glasrand zuerst schimmeln (Beispiel: 20 °C / 50 % rF innen)</text>
  <text x="24" y="51" font-size="11.5" fill="#475569">Außen −2 °C · Kritische 80-%-rF-Schimmelschwelle (DIN 4108-2): 12,6 °C · Kondenswasser-Taupunkt (100 % rF): 9,3 °C</text>

  <!-- Left schematic cross-section -->
  <g transform="translate(24,68)">
    <rect width="340" height="220" rx="10" fill="#ffffff" stroke="#94a3b8" stroke-width="1.5"/>
    <rect x="18" y="18" width="90" height="184" rx="6" fill="#e0f2fe"/>
    <text x="63" y="42" text-anchor="middle" font-size="11.5" font-weight="700" fill="#0369a1">Außen −2 °C</text>
    <!-- Window frame & pane -->
    <rect x="114" y="18" width="44" height="52" rx="4" fill="#cbd5e1" stroke="#475569" stroke-width="1.5"/>
    <text x="136" y="47" text-anchor="middle" font-size="9.5" font-weight="700" fill="#1e293b">Rollladen</text>
    <rect x="124" y="72" width="24" height="82" fill="#bae6fd" stroke="#0284c7" stroke-width="1.5"/>
    <rect x="114" y="154" width="44" height="48" rx="4" fill="#e2e8f0" stroke="#475569" stroke-width="1.5"/>
    <!-- EPDM / Silicone Gasket -->
    <circle cx="156" cy="152" r="9" fill="#dc2626"/>
    <text x="174" y="148" font-size="11" font-weight="700" fill="#991b1b">← Dichtgummi / Randverbund</text>
    <text x="174" y="164" font-size="10.5" fill="#7f1d1d">8,5–11,5 °C = Tropfwasser + Biofilm</text>
    <text x="174" y="96" font-size="11" font-weight="700" fill="#166534">Raummitte: 20,0 °C / 50 % rF</text>
    <text x="174" y="114" font-size="10.5" fill="#334155">Scheibenmitte: ~15–17 °C (trocken)</text>
    <text x="174" y="44" font-size="10.5" font-weight="600" fill="#b45309">← Ungedämmter Kasten: ~11–12 °C</text>
  </g>

  <!-- Right 3-step action card -->
  <g transform="translate(384,68)">
    <rect width="372" height="220" rx="10" fill="#ffffff" stroke="#0f766e" stroke-width="1.8"/>
    <text x="18" y="28" font-size="13" font-weight="700" fill="#115e59">3-Schritte-Protokoll für Mieter &amp; Eigentümer</text>
    <text x="18" y="54" font-size="11.5" font-weight="700" fill="#0f172a">1. Richtig reinigen (kein Speiseessig!):</text>
    <text x="18" y="72" font-size="10.5" fill="#334155">70–80 % Isopropylalkohol auf glattem Gummi/Glasrand (gut lüften, kein Feuer). Poröse tiefschwarze Silikonfuge erneuern.</text>
    <text x="18" y="102" font-size="11.5" font-weight="700" fill="#0f172a">2. Morgens flüssig abziehen statt verdunsten:</text>
    <text x="18" y="120" font-size="10.5" fill="#334155">Tuch oder Akku-Fenstersauger (133/170/280 mm) holt 50–150 ml Wasser sofort von der Scheibe, bevor es wieder in die Luft geht.</text>
    <text x="18" y="150" font-size="11.5" font-weight="700" fill="#0f172a">3. Raumfeuchte unter 55 % rF halten:</text>
    <text x="18" y="168" font-size="10.5" fill="#334155">Min/Max-Hygrometer aufstellen · Stoßlüften 3× 5 Min · Bei Wäsche im Zimmer Kompressor-Entfeuchter mit Hygrostat nutzen.</text>
    <text x="18" y="200" font-size="10" fill="#0f766e">Quellen: Umweltbundesamt Schimmelleitfaden · DIN 4108-2</text>
  </g>
</svg>""",
    },
}

# Mapping of existing flagship German guides -> diagram keys + insertion anchor regex
GUIDE_DIAGRAM_MOUNTS: list[tuple[str, str, str]] = [
    ("guide/smarte-heizkoerperthermostate-lohnen-sich.html", "danfoss-ventil", r'(<h2[^>]*>[^<]*Ventil[^<]*</h2>)'),
    ("guide/luftentfeuchter-ratgeber.html", "keller-temperaturkurve", r'(<h2[^>]*>[^<]*(?:Bauarten|Einsatz|kaufen|Keller)[^<]*</h2>)'),
    ("guide/luftentfeuchter-keller.html", "entfeuchter-ablauf", r'(<h2[^>]*>[^<]*(?:Ablauf|Keller|Entfeuchter)[^<]*</h2>)'),
    ("waeschetrockner-oder-luftentfeuchter.html", "waesche-kosten", r'(<h2[^>]*>)'),
]


def diagram_figure_html(key: str) -> str:
    d = DIAGRAMS[key]
    src = f"/assets/{d['filename']}"
    return (
        f'<!--EB_TECH_DIAGRAM:{key}-->'
        f'<figure class="eb-tech-diagram" id="diagram-{escape(key)}" style="margin:1.5rem 0;padding:1rem;background:#f8fafc;border:1px solid #cbd5e1;border-radius:12px">'
        f'<img src="{escape(src)}" alt="{escape(d["alt"])}" width="{d["width"]}" height="{d["height"]}" '
        f'loading="lazy" decoding="async" style="width:100%;height:auto;display:block;border-radius:8px">'
        f'<figcaption style="margin-top:.65rem;font-size:.88rem;color:#475569;line-height:1.45">'
        f'<strong>Technische Übersicht:</strong> {escape(d["caption"])}</figcaption>'
        f'</figure>'
        f'<!--/EB_TECH_DIAGRAM:{key}-->'
    )


def diagram_image_object(key: str) -> dict[str, object]:
    d = DIAGRAMS[key]
    return {
        "@type": "ImageObject",
        "@id": f"{BASE}/assets/{d['filename']}#image",
        "url": f"{BASE}/assets/{d['filename']}",
        "contentUrl": f"{BASE}/assets/{d['filename']}",
        "name": d["title"],
        "caption": d["caption"],
        "inLanguage": "de-DE",
        "width": int(d["width"]),
        "height": int(d["height"]),
        "encodingFormat": "image/svg+xml",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@type": "Organization", "name": "EcoBack", "url": f"{BASE}/"},
    }


def extract_spec_chips_and_bars(product: dict[str, object]) -> str:
    """Extract strictly source-backed facts (W, L, mm, bar, g/min, kg, connectivity, ASIN status)
    into clean visual gauges & badges — zero invented ratings or prices."""
    text = f"{product.get('variant', '')} {product.get('facts', '')} {product.get('limit', '')}"
    bars: list[tuple[str, str, int, str]] = []
    chips: list[str] = []

    m_watt = re.search(r"\b(\d{2,4}(?:[.,]\d+)?)\s*(?:W\b|Watt\b)", text)
    if m_watt:
        w_val = float(m_watt.group(1).replace(".", "").replace(",", ".")) if "." in m_watt.group(1) and len(m_watt.group(1)) >= 5 else float(m_watt.group(1).replace(",", "."))
        pct = max(12, min(100, int(round((w_val / 2400.0) * 100))))
        bars.append(("Nennleistung", f"{m_watt.group(1)} W", pct, "#0284c7"))

    m_db = re.search(r"\b(\d{2}(?:[.,]\d+)?)\s*dB", text)
    if m_db:
        db_val = float(m_db.group(1).replace(",", "."))
        pct = max(15, min(100, int(round(((db_val - 25.0) / 45.0) * 100))))
        bars.append(("Geräuschangabe", f"{m_db.group(1)} dB(A)", pct, "#0d9488"))

    m_vol = re.search(r"\b(\d+(?:[.,]\d+)?)\s*(?:Liter|l\b|L\b|ml\b)", text)
    if m_vol:
        unit = "ml" if "ml" in m_vol.group(0) else "L"
        val_raw = float(m_vol.group(1).replace(",", "."))
        liters = val_raw / 1000.0 if unit == "ml" else val_raw
        pct = max(14, min(100, int(round(min(liters / 25.0, 1.0) * 100))))
        bars.append(("Volumen / Tank", f"{m_vol.group(1)} {unit}", pct, "#2563eb"))

    m_mm = re.search(r"\b(\d{2,3})\s*mm\b", text)
    if m_mm:
        chips.append(f"Maß: {m_mm.group(1)} mm")
    m_bar = re.search(r"\b(\d+(?:[.,]\d+)?)\s*bar\b", text, re.I)
    if m_bar:
        chips.append(f"Dampfdruck: {m_bar.group(1)} bar")
    m_kg = re.search(r"\b(\d+(?:[.,]\d+)?)\s*kg\b", text)
    if m_kg:
        chips.append(f"Kapazität/Gewicht: {m_kg.group(1)} kg")
    if re.search(r"App|WLAN|Bluetooth|Display|LED", text, re.I):
        chips.append("Anzeige / Steuerung dokumentiert")
    if product.get("asin"):
        chips.append("Direkte Produktseite geprüft")
    else:
        chips.append("Exakte Typenschild-Suche")

    bar_html = "".join(
        f'<div class="pc-spec-bar"><div class="pc-spec-bar-top"><span>{escape(lbl)}</span><strong>{escape(val)}</strong></div>'
        f'<div class="pc-spec-track" aria-hidden="true"><span style="width:{pct}%;background:{col}"></span></div></div>'
        for lbl, val, pct, col in bars[:2]
    )
    chip_html = "".join(f'<span class="pc-spec-chip">{escape(c)}</span>' for c in chips[:3])
    if not bar_html and not chip_html:
        return ""
    return f'<div class="pc-spec-visual" data-spec-visual>{bar_html}<div class="pc-spec-chips">{chip_html}</div></div>'


def inject_image_object_into_ld(html: str, key: str) -> str:
    img_obj = diagram_image_object(key)
    img_id = img_obj["@id"]
    if str(img_id) in html:
        return html

    def _patch(m: re.Match[str]) -> str:
        try:
            payload = json.loads(m.group(2))
        except Exception:
            return m.group(0)
        if isinstance(payload, dict) and isinstance(payload.get("@graph"), list):
            payload["@graph"].append(img_obj)
            ser = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            return f"{m.group(1)}{ser}{m.group(3)}"
        return m.group(0)

    return re.sub(
        r'(<script\s+type=["\']application/ld\+json["\']\s*>)(.*?)(</script>)',
        _patch,
        html,
        count=1,
        flags=re.S | re.I,
    )


def mount_on_flagship_guides(site_dir: Path = SITE) -> dict[str, object]:
    ASSETS.mkdir(parents=True, exist_ok=True)
    written_svgs = 0
    for meta in DIAGRAMS.values():
        out_path = ASSETS / meta["filename"]
        content = meta["svg"].strip() + "\n"
        if not out_path.exists() or out_path.read_text(encoding="utf-8") != content:
            out_path.write_text(content, encoding="utf-8")
            written_svgs += 1

    mounted_pages = 0
    for rel_path, key, anchor_pat in GUIDE_DIAGRAM_MOUNTS:
        fp = site_dir / rel_path
        if not fp.is_file():
            continue
        raw = fp.read_text(encoding="utf-8")
        fig = diagram_figure_html(key)
        block_re = re.compile(rf"<!--EB_TECH_DIAGRAM:{re.escape(key)}-->.*?<!--/EB_TECH_DIAGRAM:{re.escape(key)}-->", re.S)
        if block_re.search(raw):
            updated = block_re.sub(lambda _: fig, raw)
        else:
            m = re.search(anchor_pat, raw, flags=re.I)
            if not m:
                m = re.search(r"(<h2\b[^>]*>)", raw, flags=re.I)
            if not m:
                continue
            updated = raw[: m.start()] + fig + "\n" + raw[m.start() :]
        updated = inject_image_object_into_ld(updated, key)
        if updated != raw:
            fp.write_text(updated, encoding="utf-8")
            mounted_pages += 1

    return {"svgs_total": len(DIAGRAMS), "svgs_updated": written_svgs, "guides_mounted": mounted_pages}


def selftest() -> None:
    for k, meta in DIAGRAMS.items():
        assert meta["svg"].startswith("<svg"), k
        assert "Testsieger" not in meta["svg"] and "Bester" not in meta["svg"], k
        fig = diagram_figure_html(k)
        assert f'src="/assets/{meta["filename"]}"' in fig, k
        obj = diagram_image_object(k)
        assert obj["@type"] == "ImageObject", k
    sample_bar = extract_spec_chips_and_bars({
        "variant": "1.513-650.0 · 1900 W · 3,5 bar · 1,0 Liter",
        "facts": "App und LED Anzeige",
        "limit": "",
        "asin": "B08L73QL1V",
    })
    assert "1900 W" in sample_bar and "Direkte Produktseite geprüft" in sample_bar


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--site", type=Path, default=SITE)
    args = ap.parse_args()
    selftest()
    if not args.selftest:
        print(json.dumps(mount_on_flagship_guides(args.site), ensure_ascii=False))
