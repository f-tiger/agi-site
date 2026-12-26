#!/usr/bin/env python3
"""16:9 Landscape Broadcast Related-Video Hub Producer v2 for @ecobackde.

YouTube Shorts disables clickable links in descriptions and comments. The ONLY official
1-tap clickable conversion path from a Short is linking a landscape Related Video whose
description line 1 contains clickable https://getecoback.com/go-youtube links.

v2 Architecture (ZERO static PPT slides):
  - Scene 1 (~12s): Real 16:9 Vertex AI Veo 3.1 German winter home cinema footage
                    (2 distinct shots) + sleek translucent broadcast lower-third (>65% open video).
  - Scene 2 (~16s): Real 16:9 Playwright live desktop walkthrough of
                    /guide/heizkosten-vergleich-rechner.html (live 37 ct/kWh input & Euro table)
                    framed in a dark-glass broadcast stage over frosted moving Veo backdrop.
  - Scene 3 (~16s): Real 16:9 Playwright live desktop walkthrough of
                    /feuchte-entfeuchtung.html (live 18 °C / 68 % dew-point & Schimmel verdict).
  - Scene 4 (~14s): Real 16:9 Playwright live desktop walkthrough of
                    /go.html (typing #23 into quick-jump bar & highlighting numbered Shorts cards)
                    + prominent clickable-link pointer bar below the browser stage.

Usage:
  PYTHONPATH=. python3 ecoback_shorts/build_hub_video.py --dry-run --allow-fallback --out-dir /tmp/ecoback-hub-video
  PYTHONPATH=. python3 ecoback_shorts/build_hub_video.py --upload --out-dir /tmp/ecoback-short-qa/hub_video
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

from ecoback_shorts.hybrid_renderer import BOLD_FONT, REGULAR_FONT, SAMPLE_RATE, _font, _wrap_lines

REPO_ROOT = Path(__file__).resolve().parent.parent
CAPTURE_DESKTOP_JS = Path(__file__).resolve().parent / "capture_hub_desktop_demo.cjs"

HUB_VOICE = "de-DE-ConradNeural"
FPS = 25
W, H = 1920, 1080

# Exact desktop browser stage placement inside 1920x1080 broadcast studio shell (ZERO caption overlap)
STAGE_X, STAGE_Y = 128, 94
from tools.fleet.youtube_bofu_packager import (
    audit_youtube_title,
    compile_bofu_description,
    format_timestamp_mmss,
    render_creator_bofu_thumbnail_png,
)

STAGE_W, STAGE_H = 1664, 870

HUB_TITLE = "Ich habe 444 € vs. 148 € Heiz- & Entfeuchter-Kosten getestet [2027]"

TOPIC_PRESETS: dict[str, dict[str, object]] = {
    "hub": {
        "title": HUB_TITLE,
        "primary_url": "https://getecoback.com/go-youtube",
        "target_guide_url": "https://getecoback.com/go.html",
        "match_keywords": ["go.html", "tools.html"],
        "primary_cta_line": "📲 ALLE KOSTENLOSEN RECHNER AUS UNSEREN SHORTS (ohne Anmeldung, 100 % kostenlos):",
        "thumb_headline": "444 € vs. 148 €",
        "thumb_subheadline": "ECHTE WINTER-RECHNER",
        "thumb_kicker": "PRAXIS-CHECK 2027",
        "thumb_left": ("HEIZLÜFTER (COP 1)", "444 € / Winter"),
        "thumb_right": ("SPLIT-KLIMA (COP 3)", "148 € / Winter"),
        "chapter_labels": [
            "444 € vs. 148 € Winter-Überblick & Direktlinks",
            "Heizkosten-Vergleich live (37 ct/kWh)",
            "Feuchte, Taupunkt & 10-°C-Keller-Entfeuchter live",
            "Rechner-Nummer direkt ohne Anmeldung starten",
        ],
    },
    "tco_keller_10c": {
        "title": "Ich habe 12 Entfeuchter bei 10 °C (361 € vs. 120 €) getestet [2027]",
        "primary_url": "https://getecoback.com/tco-youtube",
        "target_guide_url": "https://getecoback.com/leaderboard/tco-entfeuchter-2026.html",
        "match_keywords": ["keller", "entfeuchter", "adsorption", "taupunkt", "schimmel", "feucht"],
        "primary_cta_line": "📲 10-°C-KELLER 3-JAHRES-TCO BESTENLISTE (live mit eigenem ct/kWh-Tarif):",
        "thumb_headline": "361 € vs. 120 €",
        "thumb_subheadline": "10 °C KELLER-TCO CHECK",
        "thumb_kicker": "12 GERÄTE GEPRÜFT",
        "thumb_left": ("30-°C-PROSPEKTGERÄT", "361 € / 3 Jahre"),
        "thumb_right": ("10-°C-EFFIZIENZGERÄT", "120 € / 3 Jahre"),
        "chapter_labels": [
            "Warum 30-°C-Prospektdaten im 10-°C-Keller täuschen",
            "Taupunkt, Schimmelgrenze & Adsorption vs. Kompressor",
            "Strompreis-Hebel live mit 37 ct/kWh prüfen",
            "3-Jahres-TCO Bestenliste direkt im Browser öffnen",
        ],
        "scenes": [
            {
                "id": "cinema_hook",
                "mode": "veo_cinema",
                "scenario": None,
                "badge": "10-°C-KELLER TCO-TEST · 12 GERÄTE",
                "url_display": "getecoback.com/tco-youtube",
                "headline": "361 € vs. 120 € im kalten Keller: 12 Entfeuchter geprüft",
                "subline": "Echte 10-°C-Leistung statt 30-°C-Prospekt · Klicklink direkt unten ↓",
                "caption_bar": "3-Jahres-TCO Tabelle (12 Geräte) im 1. Link unter diesem Video ↓",
                "is_cta": False,
                "narration": (
                    "20 Liter pro Tag auf dem Karton — aber im zehn Grad kalten Keller bleiben bei billigen Kompressoren "
                    "oft keine zwei Liter übrig! Wir haben zwölf Luftentfeuchter bei zehn Grad und 37 Cent Strompreis über drei Jahre durchgerechnet."
                ),
            },
            {
                "id": "feuchte",
                "mode": "live_browser",
                "scenario": "feuchte",
                "badge": "SCHRITT 1/3 · TAUPUNKT & 10-°C-GRENZE",
                "url_display": "getecoback.com/feuchte-entfeuchtung.html",
                "headline": "Kompressor ab 12–15 °C vs. Adsorption unter 10 °C",
                "subline": "Raumtemperatur & % RH live prüfen -> Fehlkauf sicher vermeiden",
                "caption_bar": "Unter 10–12 °C bricht Kompressor-Entzug ein -> Taupunkt & Geräteklasse live prüfen",
                "is_cta": False,
                "narration": (
                    "Im Feuchte-Rechner siehst du sofort: Unter zehn bis zwölf Grad vereist ein Standard-Kompressor ständig, "
                    "während ein Adsorptionsgerät durchläuft — ab fünfzehn Grad dreht sich der Stromverbrauch komplett um."
                ),
            },
            {
                "id": "heizkosten",
                "mode": "live_browser",
                "scenario": "heizkosten",
                "badge": "SCHRITT 2/3 · 37 ct/kWh STROMPREIS-HEBEL",
                "url_display": "getecoback.com/guide/heizkosten-vergleich-rechner.html",
                "headline": "361 € Stromfresser vs. 120 € Sparsieger über 3 Winter",
                "subline": "Eigenen ct/kWh-Tarif eintragen -> echte Gesamtkosten sofort ablesen",
                "caption_bar": "241 € Unterschied allein durch Watt pro real entzogenem Liter Wasser",
                "is_cta": False,
                "narration": (
                    "Bei 37 Cent pro Kilowattstunde kostet derselbe trockene Keller über drei Jahre entweder 361 Euro Strom "
                    "oder nur 120 Euro mit einem geprüften 136-Watt-Hygrostat-Gerät."
                ),
            },
            {
                "id": "go_hub",
                "mode": "live_browser",
                "scenario": "go_hub",
                "badge": "SCHRITT 3/3 · LIVE TCO-TABELLE ÖFFNEN",
                "url_display": "getecoback.com/tco-youtube",
                "headline": "Alle 12 Geräte mit eigenem Strompreis live filtern",
                "subline": "Unter dem Video auf „Mehr“ -> 1. Link: getecoback.com/tco-youtube",
                "caption_bar": "↓ 1. Link in der Videobeschreibung: getecoback.com/tco-youtube",
                "is_cta": True,
                "narration": (
                    "Klicke jetzt direkt unter diesem Video auf den ersten Link getecoback.com/tco-youtube, "
                    "trag deine Kellertemperatur ein und vergleiche alle zwölf Modelle kostenlos ohne Anmeldung."
                ),
            },
        ],
    },
    "heizkosten_444_vs_148": {
        "title": "Ich habe Heizlüfter vs. Split-Klima (444 € vs. 148 €) geprüft [2027]",
        "primary_url": "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
        "target_guide_url": "https://getecoback.com/guide/heizkosten-vergleich-rechner.html",
        "match_keywords": ["heiz", "infrarot", "split", "klimaanlage", "btu", "waerme", "homeoffice"],
        "primary_cta_line": "📲 HEIZKOSTEN-VERGLEICHSRECHNER (Heizlüfter vs. Infrarot vs. Split-Klima):",
        "thumb_headline": "444 € vs. 148 €",
        "thumb_subheadline": "COP 1 vs. COP 3 RECHNER",
        "thumb_kicker": "37 ct/kWh LIVE-TEST",
        "thumb_left": ("2.000 W HEIZLÜFTER", "444 € / Winter"),
        "thumb_right": ("SPLIT-KLIMA (COP 3)", "148 € / Winter"),
        "chapter_labels": [
            "444 € vs. 148 € bei gleicher Wärmemenge im Winter",
            "Eigener ct/kWh-Tarif & Heizstunden live im Rechner",
            "Thermostat-Abschaltung & Altbau-Ventil gegen Dauerlauf",
            "Kostenlosen Vergleichsrechner sofort ohne Login nutzen",
        ],
        "scenes": [
            {
                "id": "cinema_hook",
                "mode": "veo_cinema",
                "scenario": None,
                "badge": "WINTER-HEIZKOSTEN 2027 · COP 1 vs. COP 3",
                "url_display": "getecoback.com/go",
                "headline": "444 € Heizlüfter vs. 148 € Split-Klima bei gleicher Wärme",
                "subline": "Reale 1.200 kWh Wärmebedarf mit 37 ct/kWh live nachgerechnet",
                "caption_bar": "Direktlink zum Heizkosten-Rechner im 1. Link unter diesem Video ↓",
                "is_cta": False,
                "narration": (
                    "Spart ein Keramik-Heizlüfter wirklich Strom gegenüber einer Split-Klimaanlage oder Infrarot? "
                    "Wir rechnen exakt dieselben 1.200 Kilowattstunden Wärme bei 37 Cent Strompreis live im Browser durch."
                ),
            },
            {
                "id": "heizkosten",
                "mode": "live_browser",
                "scenario": "heizkosten",
                "badge": "LIVE-RECHNER 1/3 · COP-HEBEL PRÜFEN",
                "url_display": "getecoback.com/guide/heizkosten-vergleich-rechner.html",
                "headline": "COP 1 Direktstrom (444 €) vs. COP 3 Wärmepumpe (148 €)",
                "subline": "Eigenen Tarif & tägliche Stunden eintragen -> 296 € Differenz sehen",
                "caption_bar": "Jedes Direktstrom-Heizgerät hat COP 1 -> erst Wärmepumpe oder Zonenwärme senkt kWh",
                "is_cta": False,
                "narration": (
                    "Im Vergleichsrechner siehst du schwarz auf weiß: Jeder 2.000-Watt-Heizlüfter macht aus einer Kilowattstunde Strom "
                    "genau eine Kilowattstunde Wärme für 444 Euro — mit COP drei sinkt die Rechnung auf 148 Euro."
                ),
            },
            {
                "id": "thermostat",
                "mode": "live_browser",
                "scenario": "thermostat",
                "badge": "LIVE-RECHNER 2/3 · THERMOSTAT & VENTIL",
                "url_display": "getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
                "headline": "Zentralheizung zeitsteuern statt teurem 2.000-W-Dauerlauf",
                "subline": "M30 × 1,5 Gewinde & Nachtabsenkung realistisch prüfen",
                "caption_bar": "Thermostat schaltet am Sollwert ab statt den ganzen Raum mit Direktstrom zu heizen",
                "is_cta": False,
                "narration": (
                    "Und falls du zur Miete ohne Split-Gerät wohnst: Prüfe zuerst Ventilgewinde und Zeitsteuerung an der Zentralheizung "
                    "oder 60-Watt-Zonenwärme am Schreibtisch statt 2.000 Watt Dauerlauf."
                ),
            },
            {
                "id": "go_hub",
                "mode": "live_browser",
                "scenario": "go_hub",
                "badge": "LIVE-RECHNER 3/3 · SOFORT SELBST RECHNEN",
                "url_display": "getecoback.com/go-youtube",
                "headline": "Deinen eigenen ct/kWh-Tarif in 3 Sekunden testen",
                "subline": "1. Link unter diesem Video anklicken -> sofort ohne Anmeldung",
                "caption_bar": "↓ Klicklink direkt in Zeile 1 der Videobeschreibung öffnen",
                "is_cta": True,
                "narration": (
                    "Öffne jetzt den ersten Link direkt unter diesem Video, setze deinen eigenen Stromtarif ein "
                    "und vergleiche Heizlüfter, Infrarot und Split-Klima kostenlos für dein Zimmer."
                ),
            },
        ],
    },
    "thermostat_ventil_2027": {
        "title": "Ich habe 5 smarte Thermostate (180 € vs. 45 €) geprüft [2027]",
        "primary_url": "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
        "target_guide_url": "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
        "match_keywords": ["thermostat", "ventil", "danfoss", "fritz", "tado", "homematic", "nachtabsenkung"],
        "primary_cta_line": "📲 VENTIL-ADAPTER & THERMOSTAT-AMORTISATIONS-CHECK (M30 × 1,5 vs. Danfoss RA):",
        "thumb_headline": "180 € vs. 45 €",
        "thumb_subheadline": "THERMOSTAT & VENTIL CHECK",
        "thumb_kicker": "M30 vs. DANFOSS RA",
        "thumb_left": ("OHNE BRIDGE (DECT)", "ab 1 Heizkörper"),
        "thumb_right": ("STARTER-KIT BRIDGE", "180 € Systempreis"),
        "chapter_labels": [
            "Warum Plastik-Adapter an Altbau-Ventilen oft rutschen",
            "M30 × 1,5 vs. Danfoss RA/RAV live im Ventil-Check",
            "Ehrliche Amortisation mit eigenem Heizkosten-Abschlag",
            "Ventil- & Thermostat-Rechner direkt kostenlos öffnen",
        ],
        "scenes": [
            {
                "id": "cinema_hook",
                "mode": "veo_cinema",
                "scenario": None,
                "badge": "ALTBAU-VENTIL & THERMOSTAT-CHECK 2027",
                "url_display": "getecoback.com/thermostat-check",
                "headline": "5 smarte Heizkörperthermostate: Erst das Ventil prüfen!",
                "subline": "M30 × 1,5 vs. Danfoss RA Metalladapter & echte Amortisation",
                "caption_bar": "Kostenloser Ventil- & Thermostat-Check im 1. Link unter dem Video ↓",
                "is_cta": False,
                "narration": (
                    "Bevor du 180 Euro für smarte Heizkörperthermostate ausgibst, prüfe in dreißig Sekunden dein Ventilgewinde — "
                    "sonst schließt der Stift im Altbau nicht und der Heizkörper heizt nachts heimlich weiter."
                ),
            },
            {
                "id": "thermostat",
                "mode": "live_browser",
                "scenario": "thermostat",
                "badge": "SCHRITT 1/3 · VENTIL & BRIDGE-VERGLEICH",
                "url_display": "getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html",
                "headline": "FRITZ!Box DECT ohne Extra-Bridge vs. Matter-Starter-Kit",
                "subline": "Vorhandenen Router & Ventilbauform vor dem Kauf abgleichen",
                "caption_bar": "Mit vorhandener FRITZ!Box sparst du dir oft eine zusätzliche Funk-Bridge",
                "is_cta": False,
                "narration": (
                    "Im Thermostat-Ratgeber vergleichst du direkt: Hast du bereits eine FRITZ!Box, läuft ein DECT-Thermostat "
                    "komplett ohne Zusatz-Bridge — bei Danfoss-RA-Ventilen sitzt ein Metalladapter dauerhaft fest."
                ),
            },
            {
                "id": "heizkosten",
                "mode": "live_browser",
                "scenario": "heizkosten",
                "badge": "SCHRITT 2/3 · EHRLICHE ERSPARNIS RECHNEN",
                "url_display": "getecoback.com/guide/heizkosten-vergleich-rechner.html",
                "headline": "Reale Heizstunden statt übertriebener 30-%-Werbeversprechen",
                "subline": "Nur echte Abwesenheits-Stunden sparen tatsächlich Heizenergie",
                "caption_bar": "Ehrliche Amortisation in Jahren statt geschönter Hersteller-Prozente",
                "is_cta": False,
                "narration": (
                    "Statt pauschaler dreißig Prozent Werbeversprechen rechnest du mit deinen echten Heizkosten und Abwesenheitszeiten "
                    "aus, ab wie vielen Wintern sich die Anschaffung wirklich bezahlt macht."
                ),
            },
            {
                "id": "go_hub",
                "mode": "live_browser",
                "scenario": "go_hub",
                "badge": "SCHRITT 3/3 · VENTIL-CHECK STARTEN",
                "url_display": "getecoback.com/go-youtube",
                "headline": "Ventil-Typ & passende Modelle direkt unter dem Video prüfen",
                "subline": "1. Link in der Beschreibung anklicken -> 100 % kostenlos",
                "caption_bar": "↓ Direktlink zum Ventil- & Thermostat-Check in Zeile 1 unten",
                "is_cta": True,
                "narration": (
                    "Klicke jetzt auf den ersten Link in der Videobeschreibung, prüfe dein Ventil vor der Bestellung "
                    "und vermeide Fehlkäufe am Heizkörper."
                ),
            },
        ],
    },
    "waesche_trockner_entfeuchter_2027": {
        "title": "Ich habe Trockner vs. Entfeuchter (66 € vs. 37 €) getestet [2027]",
        "primary_url": "https://getecoback.com/guide/waermepumpentrockner-vs-luftentfeuchter-stromkosten-2027.html",
        "target_guide_url": "https://getecoback.com/guide/waermepumpentrockner-vs-luftentfeuchter-stromkosten-2027.html",
        "match_keywords": ["waesche", "trockner", "laundry"],
        "primary_cta_line": "📲 WÄSCHE-STROMKOSTEN-RECHNER 2027 (Trockner vs. Luftentfeuchter pro Ladung):",
        "thumb_headline": "157 € vs. 37 €",
        "thumb_subheadline": "WÄSCHE IM WINTER TROCKNEN",
        "thumb_kicker": "112 LADUNGEN / JAHR",
        "thumb_left": ("ALT-TROCKNER (3,8 kWh)", "157 € / Winter"),
        "thumb_right": ("136-W-ENTFEUCHTER", "37 € + Schimmelschutz"),
        "chapter_labels": [
            "Warum Wäscheständer ohne Entfeuchter Heizwärme & Wände kosten",
            "Taupunkt & Kondenswasser beim Wäschetrocknen in der Wohnung",
            "0,33 € vs. 0,59 € vs. 1,41 € je Ladung bei 37 ct/kWh",
            "Eigenen Wochen-Waschplan kostenlos im Rechner prüfen",
        ],
        "scenes": [
            {
                "id": "cinema_hook",
                "mode": "veo_cinema",
                "scenario": None,
                "badge": "WINTER-WÄSCHETEST 2027 · 37 ct/kWh",
                "url_display": "getecoback.com/waesche-kosten",
                "headline": "Wäsche im Winter trocknen: 157 €, 66 € oder 37 € Strom?",
                "subline": "Alttrockner vs. Wärmepumpentrockner vs. 136-W-Luftentfeuchter",
                "caption_bar": "Rechner pro Wäscheladung im 1. Link direkt unter diesem Video ↓",
                "is_cta": False,
                "narration": (
                    "Zwei Liter Wasser stecken in jeder nassen Waschmaschinenladung! Wir vergleichen bei 37 Cent Strompreis, "
                    "ob Wärmepumpentrockner oder ein 136-Watt-Luftentfeuchter deine Wäsche im Winter günstiger und schimmelfrei trocknet."
                ),
            },
            {
                "id": "feuchte",
                "mode": "live_browser",
                "scenario": "feuchte",
                "badge": "SCHRITT 1/3 · SCHIMMELSCHUTZ AN DER WAND",
                "url_display": "getecoback.com/feuchte-entfeuchtung.html",
                "headline": "2 Liter Wäschefeuchte sicher im Tank statt an der Außenwand",
                "subline": "Kein teures Dauerlüften aufgeheizter Zimmerluft bei Frost",
                "caption_bar": "Geschlossene Tür + Hygrostat-Entfeuchter schützt kalte Zimmerecken vor Kondenswasser",
                "is_cta": False,
                "narration": (
                    "Trocknest du auf dem Ständer ohne Gerät, steigt die Raumfeuchte rasch über siebzig Prozent — "
                    "ein leiser Kompressor-Entfeuchter holt das Wasser für rund dreiunddreißig Cent pro Ladung direkt in den Tank."
                ),
            },
            {
                "id": "heizkosten",
                "mode": "live_browser",
                "scenario": "heizkosten",
                "badge": "SCHRITT 2/3 · JAHRESKOSTEN NACH LADUNGEN",
                "url_display": "getecoback.com/guide/waermepumpentrockner-vs-luftentfeuchter-stromkosten-2027.html",
                "headline": "112 Winterladungen: 37 € Entfeuchter vs. 66 € Wärmepumpe",
                "subline": "Alter Kondenstrockner verbraucht für dieselbe Wäsche 157 €",
                "caption_bar": "Ab 6+ Familienladungen punktet Wärmepumpe bei Tempo, darunter spart der Entfeuchter",
                "is_cta": False,
                "narration": (
                    "Über vier Ladungen pro Woche summiert sich ein alter Kondenstrockner auf 157 Euro pro Winter, "
                    "ein moderner Wärmepumpentrockner auf 66 Euro und der 136-Watt-Entfeuchter auf nur 37 Euro."
                ),
            },
            {
                "id": "go_hub",
                "mode": "live_browser",
                "scenario": "go_hub",
                "badge": "SCHRITT 3/3 · EIGENE LADUNGEN RECHNEN",
                "url_display": "getecoback.com/go-youtube",
                "headline": "Mit deiner eigenen Waschfrequenz & Tarif nachrechnen",
                "subline": "1. Link unter diesem Video öffnen -> sofort ohne Login",
                "caption_bar": "↓ Direktlink zum Wäsche-Stromkosten-Rechner in Zeile 1 unten",
                "is_cta": True,
                "narration": (
                    "Klicke jetzt auf den ersten Link unter diesem Video, trag deine Ladungen pro Woche ein "
                    "und finde die günstigste Lösung für deine Wohnung."
                ),
            },
        ],
    },
    "oekostrom_mieter_2027": {
        "title": "Ich habe 41 ct vs. 28 ct Stromtarife (325 € sparen) geprüft [2027]",
        "primary_url": "https://getecoback.com/guide/oekostrom-wechseln-rechner-mieter.html",
        "target_guide_url": "https://getecoback.com/guide/oekostrom-wechseln-rechner-mieter.html",
        "match_keywords": ["strom", "tarif", "oekostrom", "kwh", "grundversorgung", "balkonkraftwerk"],
        "primary_cta_line": "📲 STROMTARIF-ERSPARNIS-RECHNER FÜR MIETER (Grundversorgung vs. Sondertarif):",
        "thumb_headline": "41 ct vs. 28 ct",
        "thumb_subheadline": "325 € STROM SPAREN 2027",
        "thumb_kicker": "MIETER-TARIFCHECK",
        "thumb_left": ("GRUNDVERSORGUNG", "41 ct/kWh · teuer"),
        "thumb_right": ("12M PREISGARANTIE", "28 ct/kWh · -325 €"),
        "chapter_labels": [
            "41 ct Grundversorgung vs. 28 ct Neuvertrag für Mieter",
            "Was 13 ct/kWh Tarifunterschied bei Heizung & Entfeuchter ausmachen",
            "Grundpreis + Arbeitspreis ehrlich auf Jahres-kWh umrechnen",
            "Tarif-Ersparnis mit eigenem Zählerstand kostenlos prüfen",
        ],
        "scenes": [
            {
                "id": "cinema_hook",
                "mode": "veo_cinema",
                "scenario": None,
                "badge": "MIETER-STROMCHECK 2027 · 41 ct vs. 28 ct",
                "url_display": "getecoback.com/go",
                "headline": "325 € pro Jahr sparen ohne ein einziges neues Gerät",
                "subline": "Grundversorgung (41 ct) vs. 12-Monats-Preisgarantie (28 ct) für Mieter",
                "caption_bar": "Mieter-Stromtarif-Rechner im 1. Link direkt unter diesem Video ↓",
                "is_cta": False,
                "narration": (
                    "Der größte Stromspar-Hebel für Mieter kostet null Euro Anschaffung: Wer noch mit 41 Cent in der Grundversorgung hängt, "
                    "zahlt bei 2.500 Kilowattstunden über 325 Euro im Jahr zu viel!"
                ),
            },
            {
                "id": "heizkosten",
                "mode": "live_browser",
                "scenario": "heizkosten",
                "badge": "SCHRITT 1/3 · TARIF-EFFEKT AUF JEDES GERÄT",
                "url_display": "getecoback.com/guide/heizkosten-vergleich-rechner.html",
                "headline": "28 ct statt 41 ct senkt jede einzelne Gerätestunde um 31 %",
                "subline": "Arbeitspreis + monatlichen Grundpreis ehrlich kombinieren",
                "caption_bar": "Zwei Wochen Kündigungsfrist aus der Grundversorgung — ohne Versorgungsunterbrechung",
                "is_cta": False,
                "narration": (
                    "Mit 28 statt 41 Cent pro Kilowattstunde sinken deine laufenden Kosten für Waschmaschine, Kühlschrank, "
                    "Homeoffice und Luftentfeuchter sofort um fast ein Drittel — bei gesetzlich garantierter lückenloser Versorgung."
                ),
            },
            {
                "id": "feuchte",
                "mode": "live_browser",
                "scenario": "feuchte",
                "badge": "SCHRITT 2/3 · GERÄTEVERBRAUCH GEGENPRÜFEN",
                "url_display": "getecoback.com/feuchte-entfeuchtung.html",
                "headline": "Tarif senken + heimliche Dauerläufer per Hygrostat stoppen",
                "subline": "Beide Hebel zusammen halbieren typische Winter-Stromspitzen",
                "caption_bar": "Erst kWh-Preis senken, dann Dauerläufer im Keller & Bad begrenzen",
                "is_cta": False,
                "narration": (
                    "Kombinierst du den günstigeren Arbeitspreis mit einem Hygrostat-Zielwert im Keller oder Trockenraum, "
                    "schneidest du beide Kostentreiber gleichzeitig ab."
                ),
            },
            {
                "id": "go_hub",
                "mode": "live_browser",
                "scenario": "go_hub",
                "badge": "SCHRITT 3/3 · JAHRESVERBRAUCH EINTRAGEN",
                "url_display": "getecoback.com/go-youtube",
                "headline": "Letzte Stromrechnung nehmen & Jahresersparnis sofort sehen",
                "subline": "1. Link unter diesem Video anklicken -> ohne Anmeldung",
                "caption_bar": "↓ Direktlink zum Mieter-Stromtarif-Rechner in Zeile 1 unten",
                "is_cta": True,
                "narration": (
                    "Öffne jetzt den ersten Link direkt unter diesem Video, gib deinen Jahresverbrauch von der letzten Abrechnung ein "
                    "und prüfe deine genaue Ersparnis in Sekunden."
                ),
            },
        ],
    },
}

HUB_DESCRIPTION = """📲 ALLE KOSTENLOSEN RECHNER AUS UNSEREN SHORTS (ohne Anmeldung, 100 % kostenlos):
https://getecoback.com/go-youtube

⏱️ Kapitel / Key Moments:
00:00 444 € vs. 148 € Winter-Überblick & Direktlinks
00:12 Heizkosten-Vergleich live (37 ct/kWh)
00:28 Feuchte, Taupunkt & 10-°C-Keller-Entfeuchter live
00:44 Rechner-Nummer direkt ohne Anmeldung starten

🔗 Direkte Rechner-Links aus dem Live-Test (klickbar):
• 3-Jahres-TCO Bestenliste (12 Luftentfeuchter): https://getecoback.com/tco-youtube
• Heizlüfter, Infrarot oder Split-Klima (444 € vs. 148 €): https://getecoback.com/guide/heizkosten-vergleich-rechner.html
• Feuchte, Taupunkt & 10-°C-Keller-Entfeuchter live: https://getecoback.com/feuchte-entfeuchtung.html
• Smarte Heizkörperthermostate & Ventil-Check (M30 x 1,5): https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html
• Stromkosten-Rechner mit eigenem Tarif (ct/kWh): https://getecoback.com/guide/stromkosten-rechner.html

Transparenz: Alle Berechnungen nutzen echte DACH-Tarife (ct/kWh), Bauphysik-Richtwerte und reale Raumtemperaturen statt geschönter 30-°C-Prospektdaten.
"""

VEO_16X9_PROMPTS = [
    (
        "hub_veo_winter_radiator",
        "Photorealistic editorial 16:9 architectural shot of a bright German Altbau living room on a crisp winter morning: "
        "a clean white cast-iron radiator beneath a tall frosted casement window, warm golden sunlight across herringbone oak parquet, "
        "sheer linen curtain softly illuminated, ultra-smooth slow dolly push-in, 35mm cinema lens, natural daylight, "
        "no people, no faces, no text, no watermarks.",
    ),
    (
        "hub_veo_modern_home_desk",
        "Photorealistic 16:9 documentary shot of a minimalist sunlit German apartment interior in winter: "
        "a sleek modern white split heat-pump wall unit near a bright window overlooking frosty European rooftops, "
        "warm oak table and ceramic mug in foreground, gentle smooth lateral slider pan, 35mm cinema lens, "
        "no people, no faces, no text, no logos, no watermarks.",
    ),
]

HUB_SCENES = [
    {
        "id": "cinema_hook",
        "mode": "veo_cinema",
        "scenario": None,
        "badge": "ECOBACK LIVE-TEST · DE · AT · CH",
        "url_display": "getecoback.com/go",
        "headline": "444 € vs. 148 € im Winter: 3 Rechner live im Test",
        "subline": "Ohne Anmeldung, mit eigenem ct/kWh-Tarif · Klicklink direkt unten ↓",
        "caption_bar": "Alle kostenlosen Rechner aus den Shorts im 1. Link unter diesem Video ↓",
        "is_cta": False,
        "narration": (
            "Willkommen bei EcoBack! In YouTube Shorts lassen sich Links leider nicht direkt anklicken. "
            "Deshalb zeige ich dir hier in 60 Sekunden live im Browser unsere drei wichtigsten kostenlosen Winter-Rechner — "
            "mit direkt klickbarem Link genau unter diesem Video."
        ),
    },
    {
        "id": "heizkosten",
        "mode": "live_browser",
        "scenario": "heizkosten",
        "badge": "LIVE-TEST 1/3 · HEIZKOSTEN-VERGLEICH",
        "url_display": "getecoback.com/guide/heizkosten-vergleich-rechner.html",
        "headline": "Heizlüfter, Infrarot oder Split-Klima mit eigenem Tarif",
        "subline": "37 ct/kWh eingeben -> echte Winterkosten sofort vergleichen",
        "caption_bar": "Tarif in ct/kWh eintragen -> Heizlüfter (444 €) vs. Split-Klima (148 €) live vergleichen",
        "is_cta": False,
        "narration": (
            "Rechner eins: der Heizkosten-Vergleich. Du gibst einfach deinen eigenen Strompreis ein — hier 37 Cent pro Kilowattstunde — "
            "wählst die täglichen Heizstunden und siehst sofort die echten Winterkosten: 444 Euro beim Heizlüfter gegenüber 148 Euro mit einer Split-Klima."
        ),
    },
    {
        "id": "feuchte",
        "mode": "live_browser",
        "scenario": "feuchte",
        "badge": "LIVE-TEST 2/3 · FEUCHTE & TAUPUNKT-CHECK",
        "url_display": "getecoback.com/feuchte-entfeuchtung.html",
        "headline": "Taupunkt, Schimmelrisiko & 10-°C-Keller-Entfeuchter",
        "subline": "18 °C & 68 % live eingeben -> ehrliche Bauphysik statt 30-°C-Prospekt",
        "caption_bar": "18 °C & 68 % eingeben -> Taupunkt, Schimmelrisiko & echte 10-°C-Entfeuchter-Kosten sofort prüfen",
        "is_cta": False,
        "narration": (
            "Rechner zwei: der Feuchte- und Entfeuchter-Check. Trage Raumtemperatur und Luftfeuchte ein — etwa 18 Grad und 68 Prozent — "
            "und prüfe sofort Taupunkt, Schimmelrisiko an kalten Wänden sowie ehrliche Stromkosten statt geschönter 30-Grad-Prospektdaten."
        ),
    },
    {
        "id": "go_hub",
        "mode": "live_browser",
        "scenario": "go_hub",
        "badge": "LIVE-TEST 3/3 · ALLE SHORTS-RECHNER (#23)",
        "url_display": "getecoback.com/go-youtube",
        "headline": "Rechner-Nummer aus dem Short eingeben & sofort starten",
        "subline": "Tippe unter diesem Video auf „Mehr“ -> 1. Link: getecoback.com/go-youtube",
        "caption_bar": "↓ Unter dem Video auf „Mehr“ tippen -> 1. Link: getecoback.com/go-youtube",
        "is_cta": True,
        "narration": (
            "Und auf getecoback.com/go-youtube findest du alle Rechner aus unseren Shorts nach Nummer sortiert — "
            "einfach Nummer 23 eintippen und direkt losrechnen. Tippe jetzt unter diesem Video auf Mehr und klicke auf den ersten Link."
        ),
    },
]

# Backward-compatible alias for unit tests & external callers
HUB_SLIDES = HUB_SCENES


def _fit_font(
    d: ImageDraw.ImageDraw,
    text: str,
    font_path: Path,
    max_width: int,
    max_size: int,
    min_size: int = 18,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    size = max_size
    font = _font(font_path, size)
    while size > min_size and d.textlength(text, font=font) > max_width:
        size -= 2
        font = _font(font_path, size)
    return font


def _fit_bold_font(
    d: ImageDraw.ImageDraw,
    text: str,
    max_width: int,
    max_size: int,
    min_size: int = 18,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    return _fit_font(d, text, BOLD_FONT, max_width, max_size, min_size)


def _draw_progress_dots(
    d: ImageDraw.ImageDraw,
    active_idx: int,
    total: int,
    start_x: int,
    cy: int,
) -> None:
    for i in range(total):
        cx = start_x + i * 32
        fill = (250, 204, 21, 255) if i == active_idx else (148, 163, 184, 175)
        r = 10 if i == active_idx else 8
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=fill)


def render_cinema_lower_third_png(scene: dict, idx: int, out_png: Path) -> None:
    """Render transparent 1920x1080 broadcast overlay for Scene 1 Veo footage (>65% open video)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Top sleek emerald broadcast hairline
    d.rectangle((0, 0, W, 10), fill=(16, 185, 129, 255))

    # Top-left live test badge (strictly clear of right brand badge at x=1516)
    badge = str(scene["badge"]).strip()
    f_badge = _fit_bold_font(d, badge, max_width=1300, max_size=24, min_size=18)
    badge_w = min(1360, int(d.textlength(badge, font=f_badge)) + 58)
    d.rounded_rectangle((64, 38, 64 + badge_w, 94), radius=28, fill=(250, 204, 21, 245))
    d.text((93, 52), badge, font=f_badge, fill=(15, 23, 42, 255))

    # Top-right compact brand pill
    brand = str(scene.get("url_display") or "getecoback.com/go").strip()
    f_brand = _fit_bold_font(d, brand, max_width=300, max_size=24, min_size=18)
    d.rounded_rectangle((1516, 38, 1856, 94), radius=28, fill=(11, 22, 40, 225), outline=(56, 189, 248, 220), width=2)
    bw = d.textlength(brand, font=f_brand)
    d.text((1516 + (340 - bw) / 2, 52), brand, font=f_brand, fill=(255, 255, 255, 255))

    # Bottom sleek translucent broadcast lower-third (leaves y=110..770 completely open!)
    box_l, box_t, box_r, box_b = 64, 792, 1856, 1020
    d.rounded_rectangle((box_l, box_t, box_r, box_b), radius=28, fill=(11, 22, 40, 220), outline=(16, 185, 129, 210), width=3)
    d.rounded_rectangle((box_l + 18, box_t + 26, box_l + 30, box_b - 26), radius=6, fill=(16, 185, 129, 255))

    head = str(scene["headline"]).strip()
    f_head = _fit_bold_font(d, head, max_width=1510, max_size=48, min_size=28)
    d.text((box_l + 56, box_t + 36), head, font=f_head, fill=(255, 255, 255, 255))

    sub = str(scene["subline"]).strip()
    f_sub = _fit_font(d, sub, REGULAR_FONT, max_width=1510, max_size=30, min_size=20)
    d.text((box_l + 56, box_t + 114), sub, font=f_sub, fill=(186, 230, 253, 255))

    # Clean highlight badge on lower-third right + chapter dots
    d.rounded_rectangle((1644, box_t + 36, 1816, box_t + 82), radius=18, fill=(6, 78, 59, 240))
    f_pill = _font(BOLD_FONT, 22)
    p_txt = "LIVE-DEMO"
    pw = d.textlength(p_txt, font=f_pill)
    d.text((1644 + (172 - pw) / 2, box_t + 47), p_txt, font=f_pill, fill=(110, 231, 183, 255))
    _draw_progress_dots(d, idx, len(HUB_SCENES), start_x=1680, cy=box_t + 144)

    im.save(out_png)


def render_browser_stage_overlay_png(scene: dict, idx: int, out_png: Path) -> None:
    """Render transparent 1920x1080 broadcast studio shell framing the 1664x870 live browser stage.

    The exact live browser region (x=128..1792, y=94..964) stays 100% transparent (alpha=0)
    so zero text or UI chrome ever covers the real interactive EcoBack calculator!
    """
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    is_cta = bool(scene.get("is_cta"))

    # Top emerald hairline
    d.rectangle((0, 0, W, 8), fill=(16, 185, 129, 255))

    # Top-left chapter pill (strictly bounded within x=128..1056 so >=36px gap before URL bar at x=1092)
    badge = str(scene["badge"]).strip()
    f_badge = _fit_bold_font(d, badge, max_width=870, max_size=24, min_size=18)
    badge_w = min(928, int(d.textlength(badge, font=f_badge)) + 56)
    badge_bg = (16, 185, 129, 250) if is_cta else (250, 204, 21, 250)
    badge_fg = (255, 255, 255, 255) if is_cta else (15, 23, 42, 255)
    d.rounded_rectangle((STAGE_X, 20, STAGE_X + badge_w, 74), radius=27, fill=badge_bg)
    d.text((STAGE_X + 28, 34), badge, font=f_badge, fill=badge_fg)

    # Top-right sleek browser URL bar pill (x=1092..1792)
    url_l, url_r = 1092, STAGE_X + STAGE_W
    d.rounded_rectangle((url_l, 20, url_r, 74), radius=27, fill=(15, 23, 42, 238), outline=(56, 189, 248, 210), width=2)
    d.ellipse((url_l + 20, 40, url_l + 34, 54), fill=(16, 185, 129, 255))
    url_txt = str(scene["url_display"]).strip()
    f_url = _fit_font(d, url_txt, REGULAR_FONT, max_width=(url_r - url_l - 72), max_size=22, min_size=16)
    d.text((url_l + 48, 35), url_txt, font=f_url, fill=(226, 232, 240, 255))

    # Subtle glowing frame bezel strictly OUTSIDE the 1664x870 live browser window (interior remains 100% alpha=0!)
    frame_color = (16, 185, 129, 235) if is_cta else (56, 189, 248, 215)
    d.rounded_rectangle(
        (STAGE_X - 5, STAGE_Y - 5, STAGE_X + STAGE_W + 4, STAGE_Y + STAGE_H + 4),
        radius=4,
        fill=(0, 0, 0, 0),
        outline=frame_color,
        width=4,
    )
    im.paste((0, 0, 0, 0), (STAGE_X, STAGE_Y, STAGE_X + STAGE_W, STAGE_Y + STAGE_H))

    # Bottom broadcast caption / CTA dock (y=980..1058, 16px clear below browser stage at y=964)
    dock_l, dock_t, dock_r, dock_b = STAGE_X, 980, STAGE_X + STAGE_W, 1058
    if is_cta:
        d.rounded_rectangle((dock_l, dock_t, dock_r, dock_b), radius=24, fill=(6, 78, 59, 245), outline=(250, 204, 21, 255), width=3)
    else:
        d.rounded_rectangle((dock_l, dock_t, dock_r, dock_b), radius=24, fill=(11, 22, 40, 242), outline=(51, 65, 85, 230), width=2)
        d.rounded_rectangle((dock_l + 16, dock_t + 16, dock_l + 26, dock_b - 16), radius=5, fill=(16, 185, 129, 255))

    cap = str(scene["caption_bar"]).strip()
    cap_x = dock_l + (32 if is_cta else 44)
    cap_max_w = (dock_r - 178) - cap_x
    f_cap = _fit_bold_font(d, cap, max_width=cap_max_w, max_size=30, min_size=18)
    bbox = d.textbbox((0, 0), cap, font=f_cap)
    th = bbox[3] - bbox[1]
    ty = dock_t + (dock_b - dock_t - th) / 2 - bbox[1]
    d.text((cap_x, ty), cap, font=f_cap, fill=(255, 255, 255, 255))

    _draw_progress_dots(d, idx, len(HUB_SCENES), start_x=dock_r - 138, cy=(dock_t + dock_b) // 2)
    im.save(out_png)


def render_hub_slide_png(scene: dict, idx: int, out_png: Path) -> None:
    """Render appropriate 1920x1080 broadcast overlay PNG (kept for API compatibility)."""
    if scene.get("mode") == "veo_cinema":
        render_cinema_lower_third_png(scene, idx, out_png)
    else:
        render_browser_stage_overlay_png(scene, idx, out_png)


def generate_veo_16x9_clip(prompt: str, out_path: Path, label: str = "Hub 16:9") -> bool:
    """Generate silent 16:9 HD photorealistic B-roll via Vertex AI Veo 3.1 (ADC OIDC)."""
    try:
        from google import genai
        from google.genai import types
        from ecoback_shorts.run_daily_short import PROJECT_ID, VIDEO_MODELS
    except Exception as exc:
        print(f"Veo import unavailable ({exc}); skipping {label}")
        return False

    # Enforce Vertex AI ADC credentials (never accidentally hit API-key endpoint)
    os.environ.pop("GEMINI_API_KEY", None)
    os.environ.pop("GOOGLE_API_KEY", None)

    for loc, model_name in VIDEO_MODELS:
        try:
            print(f"Generating {label} silent Veo 16:9 B-roll with {model_name} ({loc})...")
            video_client = genai.Client(vertexai=True, project=PROJECT_ID, location=loc)
            try:
                operation = video_client.models.generate_videos(
                    model=model_name,
                    prompt=prompt,
                    config=types.GenerateVideosConfig(
                        aspect_ratio="16:9",
                        number_of_videos=1,
                        duration_seconds=8,
                        generate_audio=False,
                    ),
                )
            except Exception:
                operation = video_client.models.generate_videos(
                    model=model_name,
                    prompt=prompt,
                    config=types.GenerateVideosConfig(
                        aspect_ratio="16:9",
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


def capture_live_desktop_browser(scenario: str, dur_sec: float, out_dir: Path) -> Path | None:
    """Record a real 1664x870 Playwright desktop browser walkthrough of sites/getecoback/site."""
    if not CAPTURE_DESKTOP_JS.is_file():
        print(f"Desktop capture script missing: {CAPTURE_DESKTOP_JS}")
        return None
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "node",
        str(CAPTURE_DESKTOP_JS),
        f"--scenario={scenario}",
        f"--out={out_dir}",
        f"--duration={dur_sec:.2f}",
    ]
    res = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Playwright desktop capture failed for {scenario}: {res.stderr.strip()[:400]}")
        return None
    meta_path = out_dir / "hub_capture.json"
    if not meta_path.is_file():
        return None
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    vid = Path(meta.get("videoPath") or "")
    if vid.is_file() and vid.stat().st_size > 25_000:
        print(f"Captured real live desktop browser walkthrough ({scenario}): {vid} ({meta.get('frameCount')} frames, {meta.get('interactions')} interactions)")
        return vid
    return None


def _render_offline_cinema_fallback_mp4(dur_sec: float, out_mp4: Path) -> None:
    """Animated warm sunlit architectural gradient fallback ONLY for offline --dry-run tests."""
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "lavfi",
            "-i", (
                f"color=c=#1e3a5f:s={W}x{H}:r={FPS}:d={dur_sec:.3f},"
                "geq=r='clip(24+32*sin(X/280+T*0.45)+28*cos(Y/240),0,255)':"
                "g='clip(58+38*sin(X/310+T*0.35)+24*sin(Y/260),0,255)':"
                "b='clip(92+45*cos(X/340-T*0.40)+22*sin(Y/220),0,255)'"
            ),
            "-vf", "format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an",
            str(out_mp4),
        ],
        check=True,
    )


def _render_offline_browser_fallback_mp4(scene: dict, dur_sec: float, out_mp4: Path, work_dir: Path) -> None:
    """Clean animated mock browser card ONLY for offline local --dry-run tests without Playwright."""
    im = Image.new("RGB", (STAGE_W, STAGE_H), (248, 250, 252))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, STAGE_W, 74), fill=(15, 23, 42))
    d.text((36, 22), f"EcoBack Live-Rechner · {scene['url_display']}", font=_font(BOLD_FONT, 26), fill=(255, 255, 255))
    d.rounded_rectangle((48, 114, STAGE_W - 48, 300), radius=24, fill=(236, 253, 245), outline=(16, 185, 129), width=4)
    d.text((88, 146), scene["headline"], font=_fit_bold_font(d, scene["headline"], STAGE_W - 180, 44, 24), fill=(6, 78, 59))
    d.text((88, 218), scene["subline"], font=_fit_font(d, scene["subline"], REGULAR_FONT, STAGE_W - 180, 30, 18), fill=(30, 41, 59))
    d.rounded_rectangle((48, 340, STAGE_W - 48, STAGE_H - 54), radius=24, fill=(255, 255, 255), outline=(203, 213, 225), width=3)
    d.text((88, 386), "OFFLINE-PREVIEW (CI nutzt echte Playwright Chromium Live-Browser-Aufnahme)", font=_font(BOLD_FONT, 28), fill=(100, 116, 139))
    png = work_dir / f"fallback_{scene['id']}.png"
    im.save(png)
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            "-loop", "1", "-framerate", str(FPS), "-t", f"{dur_sec:.3f}", "-i", str(png),
            "-vf", f"scale={STAGE_W}:{STAGE_H},fps={FPS},format=yuv420p",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-an",
            str(out_mp4),
        ],
        check=True,
    )


def _trim_silence(samples: np.ndarray, threshold: float = 0.008, keep_ms: int = 45) -> np.ndarray:
    idx = np.where(np.abs(samples) > threshold)[0]
    if len(idx) == 0:
        return samples
    pad = int(SAMPLE_RATE * keep_ms / 1000.0)
    s0 = max(0, int(idx[0]) - pad)
    s1 = min(len(samples), int(idx[-1]) + pad)
    return samples[s0:s1]


async def _synth_scene_audio(texts: list[str], work_dir: Path) -> list[Path]:
    import edge_tts

    paths: list[Path] = []
    for i, txt in enumerate(texts):
        mp3 = work_dir / f"scene_{i}.mp3"
        await edge_tts.Communicate(txt, HUB_VOICE, rate="+6%").save(str(mp3))
        paths.append(mp3)
    return paths


def _build_broadcast_audio_mix(
    audio_chunks: list[np.ndarray],
    scene_starts: list[float],
    work_dir: Path,
) -> Path:
    """Combine German narration with subtle ducked electric-piano broadcast bed + scene-cut ticks."""
    narration = np.concatenate(audio_chunks).astype(np.float32)
    total_samples = len(narration)
    total_dur = total_samples / SAMPLE_RATE

    # Warm, unobtrusive German editorial broadcast bed (C-minor/Eb-major pentatonic pulse)
    music = np.zeros(total_samples, dtype=np.float32)
    notes = [261.63, 311.13, 392.00, 349.23, 293.66, 349.23, 466.16, 392.00]
    beat_len = 60.0 / 104.0
    for i, t0 in enumerate(np.arange(0.0, total_dur, beat_len / 2.0)):
        idx0 = int(t0 * SAMPLE_RATE)
        n = min(int(0.55 * SAMPLE_RATE), total_samples - idx0)
        if n <= 0:
            break
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
        freq = float(notes[i % len(notes)])
        tone = 0.018 * (np.sin(2 * np.pi * freq * t) + 0.16 * np.sin(4 * np.pi * freq * t)) * np.exp(-6.5 * t)
        music[idx0 : idx0 + n] += tone
        if i % 2 == 0:
            kn = min(int(0.14 * SAMPLE_RATE), total_samples - idx0)
            kt = np.arange(kn, dtype=np.float32) / SAMPLE_RATE
            kf = 88.0 * np.exp(-16.0 * kt) + 44.0
            music[idx0 : idx0 + kn] += (0.024 * np.sin(2 * np.pi * np.cumsum(kf) / SAMPLE_RATE) * np.exp(-18.0 * kt)).astype(np.float32)

    # Crisp 60ms transition whoosh/tick at each scene cut
    sfx = np.zeros(total_samples, dtype=np.float32)
    for st_s in scene_starts[1:]:
        idx_cut = max(0, int(round((st_s - 0.05) * SAMPLE_RATE)))
        sn = min(int(0.065 * SAMPLE_RATE), total_samples - idx_cut)
        if sn > 10:
            st_t = np.arange(sn, dtype=np.float32) / SAMPLE_RATE
            sweep_f = 320.0 + 740.0 * (st_t / 0.065)
            sfx[idx_cut : idx_cut + sn] += (
                0.036 * np.sin(2 * np.pi * np.cumsum(sweep_f) / SAMPLE_RATE) * np.sin(np.pi * st_t / 0.065)
            ).astype(np.float32)

    win = max(1, int(0.08 * SAMPLE_RATE))
    env = np.convolve(np.abs(narration), np.ones(win, dtype=np.float32) / win, mode="same")
    duck = np.where(env > 0.014, 0.25, 0.78).astype(np.float32)
    t_axis = np.arange(total_samples, dtype=np.float32) / SAMPLE_RATE
    fade = np.minimum(1.0, np.minimum(t_axis / 0.08, np.maximum(0.0, (total_dur - t_axis) / 0.14)))

    mixed = np.clip((narration * 0.96 + music * duck + sfx) * fade, -0.97, 0.97)
    master_wav = work_dir / "hub_master.wav"
    sf.write(master_wav, mixed, SAMPLE_RATE)
    return master_wav


def _compose_scene1_cinema(
    veo_clips: list[Path],
    overlay_png: Path,
    dur_sec: float,
    out_mp4: Path,
    work_dir: Path,
    cover_png: Path | None = None,
) -> None:
    """Compose Scene 1: optional 0.55s high-contrast cover card (403 thumbnail fallback) + 2 real 16:9 Veo shots."""
    raw_bg = work_dir / "scene1_bg.mp4"
    if len(veo_clips) >= 2:
        half = dur_sec / 2.0
        p1 = work_dir / "s1_a.mp4"
        p2 = work_dir / "s1_b.mp4"
        for src, dst, seg_d in ((veo_clips[0], p1, half), (veo_clips[1], p2, dur_sec - half)):
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-stream_loop", "-1", "-i", str(src),
                    "-t", f"{seg_d:.3f}",
                    "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS},format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
                    str(dst),
                ],
                check=True,
            )
        cat = work_dir / "s1_cat.txt"
        cat.write_text(f"file '{p1.resolve()}'\nfile '{p2.resolve()}'\n", encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(cat), "-c:v", "copy", str(raw_bg)],
            check=True,
        )
    elif len(veo_clips) == 1:
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-stream_loop", "-1", "-i", str(veo_clips[0]),
                "-t", f"{dur_sec:.3f}",
                "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},fps={FPS},format=yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
                str(raw_bg),
            ],
            check=True,
        )
    else:
        _render_offline_cinema_fallback_mp4(dur_sec, raw_bg)

    if cover_png is not None and cover_png.is_file():
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(raw_bg),
                "-loop", "1", "-framerate", str(FPS), "-t", f"{dur_sec:.3f}", "-i", str(overlay_png),
                "-loop", "1", "-framerate", str(FPS), "-t", "0.60", "-i", str(cover_png),
                "-filter_complex",
                f"[0:v][1:v]overlay=0:0:shortest=1[base];"
                f"[2:v]scale={W}:{H}:flags=lanczos[cov];"
                f"[base][cov]overlay=0:0:enable='lt(t,0.55)',format=yuv420p[v]",
                "-map", "[v]", "-t", f"{dur_sec:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
                str(out_mp4),
            ],
            check=True,
        )
    else:
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(raw_bg),
                "-loop", "1", "-framerate", str(FPS), "-t", f"{dur_sec:.3f}", "-i", str(overlay_png),
                "-filter_complex", "[0:v][1:v]overlay=0:0:shortest=1,format=yuv420p[v]",
                "-map", "[v]", "-t", f"{dur_sec:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
                str(out_mp4),
            ],
            check=True,
        )


def _compose_browser_stage_scene(
    backdrop_src: Path | None,
    browser_mp4: Path,
    overlay_png: Path,
    dur_sec: float,
    out_mp4: Path,
) -> None:
    """Composite frosted Veo backdrop + crisp 1664x870 live browser stage + broadcast chrome overlay."""
    if backdrop_src is not None and backdrop_src.is_file():
        bg_in = ["-stream_loop", "-1", "-i", str(backdrop_src)]
        bg_filter = (
            f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"fps={FPS},boxblur=24:4,eq=brightness=-0.24:saturation=0.72[bg];"
        )
    else:
        bg_in = ["-f", "lavfi", "-i", f"color=c=#0b1628:s={W}x{H}:r={FPS}:d={dur_sec:.3f}"]
        bg_filter = "[0:v]format=yuv420p[bg];"

    fc = (
        f"{bg_filter}"
        f"[1:v]scale={STAGE_W}:{STAGE_H}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={STAGE_W}:{STAGE_H},fps={FPS}[br];"
        f"[bg][br]overlay={STAGE_X}:{STAGE_Y}:shortest=0[staged];"
        f"[staged][2:v]overlay=0:0:shortest=1,format=yuv420p[v]"
    )
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y",
            *bg_in,
            "-stream_loop", "-1", "-i", str(browser_mp4),
            "-loop", "1", "-framerate", str(FPS), "-t", f"{dur_sec:.3f}", "-i", str(overlay_png),
            "-filter_complex", fc,
            "-map", "[v]", "-t", f"{dur_sec:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-an",
            str(out_mp4),
        ],
        check=True,
    )


def _build_qa_contact_sheet(
    final_mp4: Path,
    scene_intervals: list[tuple[str, float, float]],
    out_sheet: Path,
    out_thumb: Path,
) -> dict:
    """Extract 8 frames (2 per scene) into a crisp 2x4 QA contact sheet with non-overlapping tile headers."""
    cell_w, cell_h, hdr_h = 960, 540, 38
    sheet = Image.new("RGB", (cell_w * 2, (cell_h + hdr_h) * 4), (11, 22, 40))
    d = ImageDraw.Draw(sheet)
    f_lbl = _font(BOLD_FONT, 22)

    luma_stats: list[dict] = []
    with tempfile.TemporaryDirectory(prefix="hub_qa_") as tmp:
        tdir = Path(tmp)
        frame_idx = 0
        for s_idx, (sid, st, en) in enumerate(scene_intervals):
            for frac in (0.28, 0.76):
                ts = max(0.15, min(en - 0.15, st + (en - st) * frac))
                fp = tdir / f"q_{frame_idx}.jpg"
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", "-q:v", "2", str(fp)],
                    check=True,
                )
                with Image.open(fp) as im:
                    rgb = im.convert("RGB")
                    arr = np.asarray(rgb, dtype=np.float32)
                    luma = float(np.mean(arr))
                    std = float(np.std(arr))
                    luma_stats.append({"scene": sid, "ts": round(ts, 2), "mean_luma": round(luma, 1), "std": round(std, 1)})
                    if s_idx == 0 and frac < 0.5:
                        rgb.resize((1280, 720), Image.Resampling.LANCZOS).save(out_thumb, quality=92)
                    tile = rgb.resize((cell_w, cell_h), Image.Resampling.LANCZOS)
                col = frame_idx % 2
                row = frame_idx // 2
                ox = col * cell_w
                oy = row * (cell_h + hdr_h)
                d.rectangle((ox, oy, ox + cell_w, oy + hdr_h), fill=(15, 23, 42))
                tag = f"S{s_idx + 1} · {sid} @ {ts:.1f}s (luma={luma:.0f}, std={std:.0f})"
                d.text((ox + 16, oy + 7), tag, font=f_lbl, fill=(250, 204, 21))
                sheet.paste(tile, (ox, oy + hdr_h))
                frame_idx += 1

    sheet.save(out_sheet, quality=90)
    min_std = min(x["std"] for x in luma_stats) if luma_stats else 0.0
    if min_std < 8.0:
        raise RuntimeError(f"QA Gate failed: detected flat/blank scene in Hub video (min_std={min_std:.1f})")
    return {"frames": luma_stats, "min_std": round(min_std, 1), "contact_sheet": str(out_sheet), "thumbnail": str(out_thumb)}


def build_dynamic_chapters(scene_starts: list[float], topic: str = "hub") -> tuple[str, list[dict]]:
    """Build YouTube/Google Key-Moments chapter block guaranteed to start at 00:00."""
    preset = TOPIC_PRESETS.get(topic, TOPIC_PRESETS["hub"])
    labels = list(preset["chapter_labels"])  # type: ignore[arg-type]
    defaults = [0.0, 14.0, 32.0, 48.0]
    chapters: list[dict] = []
    lines: list[str] = []
    prev = -10
    for i, lbl in enumerate(labels):
        st = scene_starts[i] if i < len(scene_starts) else defaults[min(i, len(defaults) - 1)]
        sec = 0 if i == 0 else max(prev + 10, int(round(st)))
        ts = "00:00" if i == 0 else format_timestamp_mmss(sec)
        clean_lbl = str(lbl).strip()
        chapters.append({"index": i, "start_sec": sec, "timestamp": ts, "label": clean_lbl})
        lines.append(f"{ts} {clean_lbl}")
        prev = sec
    return "\n".join(lines), chapters


def build_hub_description(scene_starts: list[float], topic: str = "hub") -> str:
    """Build clickable above-the-fold YouTube description with exact 00:00 native video chapters."""
    preset = TOPIC_PRESETS.get(topic, TOPIC_PRESETS["hub"])
    _, chapters_meta = build_dynamic_chapters(scene_starts, topic=topic)
    return compile_bofu_description(
        lead_cta_line=str(preset["primary_cta_line"]),
        primary_url=str(preset["primary_url"]),
        chapters=chapters_meta,
        tool_links=[
            ("3-Jahres-TCO Bestenliste (12 Luftentfeuchter)", "https://getecoback.com/tco-youtube"),
            ("Heizkosten-Vergleich live (37 ct/kWh)", "https://getecoback.com/guide/heizkosten-vergleich-rechner.html"),
            ("Feuchte, Taupunkt & 10-°C-Entfeuchter live", "https://getecoback.com/feuchte-entfeuchtung.html"),
            ("Alle Shorts-Rechner nach Nummer (#23, #22 ...)", "https://getecoback.com/go-youtube"),
            ("Smarte Heizkörperthermostate & Ventil-Check (M30 x 1,5)", "https://getecoback.com/guide/smarte-heizkoerperthermostate-lohnen-sich.html"),
            ("Stromkosten-Rechner mit eigenem Tarif (ct/kWh)", "https://getecoback.com/guide/stromkosten-rechner.html"),
        ],
        methodology_note=(
            "Alle Berechnungen nutzen echte DACH-Tarife (ct/kWh), Bauphysik-Richtwerte "
            "und reale Raumtemperaturen statt geschönter 30-°C-Prospektdaten."
        ),
    )


def render_topic_bofu_thumbnail(out_png: Path, topic: str = "hub") -> dict:
    """Render high-contrast 1280x720 Creator-Style BOFU thumbnail for the selected topic preset."""
    preset = TOPIC_PRESETS.get(topic, TOPIC_PRESETS["hub"])
    left_lbl, left_val = preset["thumb_left"]  # type: ignore[misc]
    right_lbl, right_val = preset["thumb_right"]  # type: ignore[misc]
    return render_creator_bofu_thumbnail_png(
        {
            "hero_number": str(preset["thumb_headline"]),
            "headline": str(preset["thumb_subheadline"]),
            "badge_tag": str(preset["thumb_kicker"]),
            "analyst_tag": "ECOBACK LAB · DE",
            "left_label": str(left_lbl),
            "left_val": str(left_val),
            "right_label": str(right_lbl),
            "right_val": str(right_val),
        },
        out_png,
    )


def build_hub_video(
    out_dir: Path,
    *,
    allow_fallback: bool = False,
    offline: bool = False,
    topic: str = "hub",
) -> dict:
    """Render the complete v2 1920x1080 Broadcast Cinema + Live Browser 16:9 BOFU MP4."""
    if topic not in TOPIC_PRESETS:
        raise ValueError(f"Unknown topic {topic!r}; choose from {sorted(TOPIC_PRESETS)}")
    preset = TOPIC_PRESETS[topic]
    title_str = str(preset["title"])
    title_audit = audit_youtube_title(title_str, fmt="long_form_bofu")
    if not title_audit["passed"]:
        raise RuntimeError(f"BOFU title failed Grizzle audit: {title_audit}")

    out_dir.mkdir(parents=True, exist_ok=True)
    mp4_name = "ecoback_related_hub_16x9.mp4" if topic == "hub" else f"ecoback_bofu_{topic}_16x9.mp4"
    final_mp4 = out_dir / mp4_name
    qa_sheet = out_dir / "hub_qa_contact_sheet.jpg"
    thumb_jpg = out_dir / "hub_thumb.jpg"
    bofu_thumb_png = out_dir / "ecoback_hub_thumbnail_1280x720.png"
    render_topic_bofu_thumbnail(bofu_thumb_png, topic=topic)

    with tempfile.TemporaryDirectory(prefix="ecoback_hub_v2_") as tmp:
        wdir = Path(tmp)

        # 1. Synthesize crisp German narration for all 4 scenes so visual durations match speech 1:1
        active_scenes: list[dict] = list(preset.get("scenes") or HUB_SCENES)  # type: ignore[arg-type]
        mp3s = asyncio.run(_synth_scene_audio([s["narration"] for s in active_scenes], wdir))
        audio_chunks: list[np.ndarray] = []
        scene_durs: list[float] = []
        scene_starts: list[float] = []
        cursor = 0.0

        for idx, mp3 in enumerate(mp3s):
            wav = wdir / f"scene_{idx}.wav"
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ac", "1", "-ar", str(SAMPLE_RATE), str(wav)],
                check=True,
            )
            samples, _ = sf.read(wav, dtype="float32")
            samples = _trim_silence(samples)
            lead = np.zeros(int((0.28 if idx == 0 else 0.22) * SAMPLE_RATE), dtype="float32")
            tail = np.zeros(int((0.55 if idx == len(mp3s) - 1 else 0.38) * SAMPLE_RATE), dtype="float32")
            chunk = np.concatenate([lead, samples, tail])
            dur = len(chunk) / SAMPLE_RATE
            scene_starts.append(cursor)
            scene_durs.append(dur)
            audio_chunks.append(chunk)
            cursor += dur

        total_dur = cursor

        # 2. Generate real 16:9 Vertex AI Veo 3.1 footage (2 distinct German winter home shots)
        veo_clips: list[Path] = []
        if not offline:
            for label, prompt in VEO_16X9_PROMPTS:
                vp = wdir / f"{label}.mp4"
                if generate_veo_16x9_clip(prompt, vp, label=label):
                    veo_clips.append(vp)
        if not veo_clips and not allow_fallback:
            raise RuntimeError(
                "Aborting Hub video build: Vertex AI Veo 16:9 generation failed and --allow-fallback is not set. "
                "Check GCP Workload Identity auth in daily_ecoback_short.yml."
            )

        # 3. Record 3 real Playwright live desktop browser walkthroughs + compose all 4 segments
        seg_paths: list[Path] = []
        scene_modes: dict[str, str] = {}
        live_browser_scenes = 0
        scene_intervals: list[tuple[str, float, float]] = []

        for idx, (scene, dur, st) in enumerate(zip(active_scenes, scene_durs, scene_starts)):
            overlay_png = wdir / f"overlay_{idx}.png"
            seg_mp4 = wdir / f"seg_{idx}.mp4"
            scene_intervals.append((scene["id"], st, st + dur))

            if scene["mode"] == "veo_cinema":
                render_cinema_lower_third_png(scene, idx, overlay_png)
                _compose_scene1_cinema(veo_clips, overlay_png, dur, seg_mp4, wdir, cover_png=bofu_thumb_png)
                scene_modes[scene["id"]] = f"veo_16x9_x{len(veo_clips)}" if veo_clips else "offline_fallback"
            else:
                render_browser_stage_overlay_png(scene, idx, overlay_png)
                captured = None if offline else capture_live_desktop_browser(
                    str(scene["scenario"]),
                    dur + 0.4,
                    wdir / f"cap_{scene['id']}",
                )
                if captured is not None:
                    live_browser_scenes += 1
                    browser_clip = captured
                    scene_modes[scene["id"]] = "playwright_live_browser"
                elif allow_fallback:
                    browser_clip = wdir / f"fallback_browser_{scene['id']}.mp4"
                    _render_offline_browser_fallback_mp4(scene, dur, browser_clip, wdir)
                    scene_modes[scene["id"]] = "offline_fallback"
                else:
                    raise RuntimeError(
                        f"Aborting Hub video build: Playwright live browser capture failed for '{scene['scenario']}' "
                        "and --allow-fallback is not set."
                    )

                backdrop = veo_clips[(idx - 1) % len(veo_clips)] if veo_clips else None
                _compose_browser_stage_scene(backdrop, browser_clip, overlay_png, dur, seg_mp4)

            seg_paths.append(seg_mp4)

        if not allow_fallback and live_browser_scenes < 3:
            raise RuntimeError(f"Expected 3 real live browser scenes, got {live_browser_scenes}")

        # 4. Mix broadcast narration + ducked music bed + scene-cut ticks & mux final 1920x1080 MP4
        master_wav = _build_broadcast_audio_mix(audio_chunks, scene_starts, wdir)
        concat_txt = wdir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.resolve()}'" for p in seg_paths) + "\n", encoding="utf-8")
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(master_wav),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=9",
                "-movflags", "+faststart",
                str(final_mp4),
            ],
            check=True,
        )

    if not (35.0 <= total_dur <= 90.0):
        raise RuntimeError(f"Hub video duration out of range: {total_dur:.2f}s")

    qa = _build_qa_contact_sheet(final_mp4, scene_intervals, qa_sheet, thumb_jpg)
    _, chapters_meta = build_dynamic_chapters(scene_starts, topic=topic)

    meta = {
        "pipeline_version": "hub-v2-veo-live-browser-bofu",
        "topic": topic,
        "video_path": str(final_mp4),
        "contact_sheet_path": str(qa_sheet),
        "thumbnail_path": str(bofu_thumb_png),
        "veo_frame_thumbnail_path": str(thumb_jpg),
        "baked_intro_cover_sec": 0.55,
        "width": W,
        "height": H,
        "duration_sec": round(total_dur, 2),
        "veo_used": len(veo_clips) > 0,
        "veo_clip_count": len(veo_clips),
        "live_browser_scenes": live_browser_scenes,
        "scene_modes": scene_modes,
        "qa": qa,
        "title": title_str,
        "title_audit": title_audit,
        "chapters": chapters_meta,
        "description": build_hub_description(scene_starts, topic=topic),
        "scene_starts": [round(s, 2) for s in scene_starts],
        "tags": ["Energiesparen", "Heizkosten sparen", "Stromkosten Rechner", "Luftentfeuchter", "EcoBack"],
    }
    (out_dir / "hub_video_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return meta


def upload_hub_video(meta: dict) -> tuple[str, str]:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from ecoback_shorts.run_daily_short import build_youtube_credentials

    creds = build_youtube_credentials()
    youtube = build("youtube", "v3", credentials=creds)
    body = {
        "snippet": {
            "title": meta["title"][:100],
            "description": meta["description"][:5000],
            "tags": meta["tags"][:15],
            "categoryId": "26",
            "defaultLanguage": "de",
            "defaultAudioLanguage": "de",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(meta["video_path"], mimetype="video/mp4", chunksize=-1, resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    vid = resp["id"]

    # Best-effort custom thumbnail upload; baked 0.55s intro cover guarantees crisp visual hook even on HTTP 403
    thumb = Path(meta.get("thumbnail_path") or "")
    if thumb.is_file():
        mime = "image/png" if thumb.suffix.lower() == ".png" else "image/jpeg"
        try:
            youtube.thumbnails().set(
                videoId=vid,
                media_body=MediaFileUpload(str(thumb), mimetype=mime),
            ).execute()
            print(f"Uploaded custom 16:9 BOFU thumbnail for {vid}")
        except Exception as exc:
            print(
                f"Non-fatal: custom thumbnail upload skipped ({exc}); "
                "baked 0.55s Creator-Style cover intro is active inside MP4 stream."
            )

    return vid, f"https://www.youtube.com/watch?v={vid}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Build (and optionally upload) v2 16:9 Veo + Live-Browser BOFU Hub/Search Video")
    parser.add_argument("--out-dir", type=Path, default=Path("/tmp/ecoback-hub-video"))
    parser.add_argument("--topic", choices=sorted(TOPIC_PRESETS), default="hub", help="BOFU topic preset (hub or single-topic search video)")
    parser.add_argument("--dry-run", action="store_true", help="Render only; do not upload to YouTube")
    parser.add_argument("--upload", action="store_true", help="Upload rendered 16:9 video to YouTube (requires Veo + 3 live browser scenes)")
    parser.add_argument("--allow-fallback", action="store_true", help="Allow offline/fallback visuals (only for local dry-run tests)")
    parser.add_argument("--offline", action="store_true", help="Skip Vertex AI Veo & Playwright (implies --allow-fallback, forbids --upload)")
    args = parser.parse_args()

    if args.offline and args.upload and not args.dry_run:
        raise SystemExit("ERROR: --offline cannot be combined with --upload")

    allow_fb = bool(args.allow_fallback or args.offline)
    meta = build_hub_video(args.out_dir, allow_fallback=allow_fb, offline=args.offline, topic=args.topic)
    print(
        f"Rendered v2 16:9 BOFU Video ({args.topic}): {meta['video_path']} "
        f"({meta['duration_sec']}s, veo_clips={meta['veo_clip_count']}, live_browser_scenes={meta['live_browser_scenes']})"
    )
    if args.upload and not args.dry_run:
        vid, url = upload_hub_video(meta)
        print(f"PUBLISHED 16:9 BOFU VIDEO ({args.topic}): {url} (set repo var YOUTUBE_RELATED_VIDEO_ID={vid} and link as Related Video in YouTube Studio)")


if __name__ == "__main__":
    main()
