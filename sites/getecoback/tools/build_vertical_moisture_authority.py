#!/usr/bin/env python3
"""Deterministic generator for GetEcoBack's DACH Single-Vertical Moisture Authority:
  1. Flagship Interactive Workbench: /feuchte-entfeuchtung.html (+ .md mirror)
     (Magnus Dew Point + DIN 4108-2 80%-rF Mold Risk + 10°C/20°C 3-Year TCO Matrix + 3-Stage Funnel)
  2. 10 High-Intent Vertical Guides (/guide/<slug>.html + .md mirrors):
     - 5 Exact Model-vs-Model A-vs-B PK comparisons
     - 3 Viral Physics Faktenchecks & surging condensation/mold guides (Peltier/Granulat, Fenstergummi, Rollladenkasten)
     - 2 3-Year Operating-Cost & H13 HEPA Consumable TCO guides

Zero network I/O, zero cookies/Web Storage, 100% UWG § 5 & PartnerNet compliant.
"""
from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import quote_plus

from build_agent_md import to_markdown
from build_visual_diagrams import diagram_figure_html, diagram_image_object

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
MATRIX_PATH = ROOT / "data" / "dehum-tco-matrix-de.json"
BASE = "https://getecoback.com"
CHANNEL = "https://www.youtube.com/@ecobackde"
TAG = "getecoback-21"
PUBLISHED_DATE = "2026-12-16"


def amz_url(asin: str | None = None, query: str | None = None) -> str:
    if asin:
        return f"https://www.amazon.de/dp/{asin}?tag={TAG}"
    assert query, "Either asin or query required"
    return f"https://www.amazon.de/s?k={quote_plus(query)}&tag={TAG}"


def amz_btn(
    label: str,
    slug: str,
    slot: str = "card",
    asin: str | None = None,
    query: str | None = None,
    cls: str = "eb-offer-btn",
) -> str:
    href = amz_url(asin=asin, query=query)
    return (
        f'<a class="{escape(cls)}" href="{escape(href)}" '
        f'rel="sponsored nofollow noopener" '
        f'data-affiliate-event="affiliate_outbound_click" '
        f'data-slot="{escape(slot)}" data-slug="{escape(slug)}">'
        f"{escape(label)} *</a>"
    )


VERTICAL_GUIDES: list[dict[str, object]] = [
    {
        "slug": "meacodry-arete-two-vs-arete-one-vergleich",
        "title": "MeacoDry Arete Two vs. Arete One im Vergleich | EcoBack",
        "desc": "MeacoDry Arete Two 12L und Arete One 12L/20L im Direktvergleich: 136 W vs. 151 W, 10-°C-Entzugswerte, DC-Wäscheklappe, App und H13-HEPA-Filter.",
        "h1": "MeacoDry Arete Two vs. Arete One: Lohnt sich der Aufpreis für Wäsche & Wohnraum?",
        "lead": "Beide Baureihen kombinieren Kompressor-Entfeuchter und optionalen H13-HEPA-Filter im wandnahen Gehäuse — doch beim DC-Lüfter, der schwenkbaren Wäscheklappe und der Stromaufnahme bei 20 °C unterscheiden sich One und Two messbar.",
        "diagram": "entfeuchter-tco-bauarten",
        "calc": {
            "id": "calc-arete-duell",
            "param": "einsatz",
            "title": "30-Sekunden-Auswahl: Arete One oder Arete Two?",
            "label": "Wofür nutzt du das Gerät überwiegend?",
            "options": [
                ("waesche_wohnraum", "Wäsche trocknen im Wohnraum / Schlafzimmer (ab 16 °C)", "Empfehlung: MeacoDry Arete Two 12L (136 W bei 20 °C / 60 % rF, schwenkbare Wäscheklappe, zusätzliche hohe DC-Lüfterstufe und LCD-Feuchteanzeige)."),
                ("einfach_ohne_app", "Schlafzimmer / Zimmer feuchtefrei halten ohne App-Schnickschnack", "Empfehlung: MeacoDry Arete One 12L (151 W Nennaufnahme, identische 35–38 dB(A) Geräuschklasse, Ein-Tasten-Automatik auf 55 % rF ohne WLAN-Modul)."),
                ("keller_und_grosse_waesche", "Große Familienwäsche oder kühlerer Waschkeller (12–16 °C, großer Tank)", "Empfehlung: MeacoDry Arete One 20L (4,8-L-Tank statt 2,5 L, dokumentierte 8,5 L/Tag bei 20 °C und 3,4 L/Tag bei 10 °C sowie nachrüstbare Kondensatpumpe)."),
            ],
        },
        "hero_offers": [
            ("meaco-two-12", "MeacoDry Arete Two 12L (136 W · DC-Lüfter)", "5,40 L/Tag bei 20 °C / 60 % rF · 1,97 L/Tag bei 10 °C · Wäscheklappe & App.", "B0D2Q8DF1M", None),
            ("meaco-one-12", "MeacoDry Arete One 12L (Klassiker ohne App)", "151 W Nennaufnahme · 35–38 dB(A) · 2,5-L-Tank & 6h-Wäscheprogramm.", "B09W36HZC7", None),
            ("meaco-one-20", "MeacoDry Arete One 20L (4,8-L-Tank)", "8,5 L/Tag (20 °C) · 3,4 L/Tag (10 °C) · 216 W · für große Haushalte.", "B093TK2M7F", None),
        ],
        "table_caption": "Herstellerdaten im Direktvergleich: MeacoDry Arete Two 12L vs. Arete One 12L vs. Arete One 20L",
        "table_headers": ["Merkmal", "Arete Two 12L", "Arete One 12L", "Arete One 20L"],
        "table_rows": [
            ["Aufnahme (20 °C / 60 % rF)", "136 W (5,40 L/24h)", "151 W Nennwert", "216 W (8,50 L/24h)"],
            ["Prüfpunkt 10 °C / 60 % rF", "1,97 L/24h bei 111 W", "nicht separat ausgewiesen", "3,40 L/24h bei 180 W"],
            ["Wassertank & Schlauchadapter", "2,5 L · Adapter im Deckel", "2,5 L · Adapter im Deckel", "4,8 L · Adapter + Pumpenoption"],
            ["Lüfter & Wäscheklappe", "DC-Motor (3 Stufen + Klappe)", "2 Stufen, feste Lamelle", "2 Stufen, feste Lamelle"],
            ["H13-HEPA-Filtergröße", "10L/12L-Baugröße", "10L/12L-Baugröße (identisch)", "20L/25L-Baugröße (größer!)"],
        ],
        "sections": [
            ("1. Wo spart der Arete Two tatsächlich Strom?", [
                "Auf dem Papier wirken beide 12-Liter-Modelle fast gleich groß. Der entscheidende technische Unterschied steckt im Gleichstrom-Lüftermotor (DC) und der verstellbaren Ausblasklappe des Arete Two: Bei 20 °C und 60 % relativer Feuchte weist die deutsche Meaco-Datentabelle für den Arete Two 12L 5,40 Liter pro Tag bei 136 Watt aus, während der Arete One 12L mit 151 Watt Nennaufnahme geführt wird.",
                "Über drei Winterperioden mit jeweils 900 Betriebsstunden macht allein die Differenz von 15 Watt rund 40 kWh aus — wichtiger im Alltag ist jedoch die dritte Lüfterstufe des Arete Two, die trockene Luft gezielt schräg unter den Wäscheständer bläst und die Trocknungszeit pro Waschladung verkürzt.",
            ]),
            ("2. Wann ist der Arete One 12L oder 20L die klügere Wahl?", [
                "Wenn du kein WLAN-Modul im Gerät möchtest und lediglich ein Schlafzimmer oder Arbeitszimmer bei 55 % Zielfeuchte hältst, liefert der Arete One 12L dieselbe niedrige Geräuschkulisse (35 bis 38 dB(A)) und nutzt exakt dieselben H13-HEPA-Ersatzfilter wie der Arete Two 12L.",
                "Trocknest du regelmäßig zwei Maschinen Familienwäsche hintereinander oder steht das Gerät in einem kühleren Waschkeller um 12 bis 15 °C, stößt der 2,5-Liter-Tank beider 12L-Geräte schnell an seine Grenze. Hier spielt der Arete One 20L seinen 4,8-Liter-Tank und den dokumentierten 10-°C-Entzugswert von 3,4 Litern pro Tag aus.",
            ]),
        ],
        "stage3_bundle": [
            ("tfa-305055", "Stufe 1 · TFA Thermo-Hygrometer 30.5055.01", "Erst Feuchte an der kältesten Wand messen, bevor der Entfeuchter unnötig läuft.", "B09T3K8HFN", None),
            ("meaco-hepa-12l", "Stufe 3 · Original H13-HEPA-Filter 10L/12L (3er-Pack)", "Passend für Arete One 10L/12L UND Arete Two 10L/12L (nicht für 20L/25L!).", None, "MeacoDry Arete One Two 10L 12L H13 HEPA Filter 3er Pack"),
        ],
        "faqs": [
            ("Passen die H13-HEPA-Filter des MeacoDry Arete One auch in den Arete Two?", "Ja, solange die Literklasse übereinstimmt: Arete One 10L/12L und Arete Two 10L/12L nutzen dasselbe Filterformat. Die größeren 20L- und 25L-Modelle benötigen hingegen das größere 20L/25L-Filtermaß."),
            ("Funktioniert der MeacoDry Arete Two komplett ohne App und WLAN?", "Ja. Alle Kernfunktionen wie Ziel-Luftfeuchtigkeit, Smart-Humidity-Automatik und der 6-Stunden-Wäschemodus lassen sich vollständig über die Tasten und das Display direkt am Gerät bedienen."),
        ],
        "sources": [
            ("Meaco Deutschland — Arete Two 12L technische Daten", "https://www.meaco.de/produkt/luftentfeuchter-meaco-arete-two-12-l/"),
            ("Meaco Deutschland — Arete One 12L Produktseite", "https://www.meaco.de/produkt/meacodry-arete-one-12l-luftentfeuchter-und-luftreiniger/"),
            ("EcoBack 3-Jahres-TCO- & Taupunkt-Rechner", "/feuchte-entfeuchtung.html"),
        ],
    },
    {
        "slug": "adsorptionsentfeuchter-vs-kompressor-keller",
        "title": "Adsorptionsentfeuchter vs. Kompressor im Keller | EcoBack",
        "desc": "Ab welcher Kellertemperatur schlägt Adsorption den Kompressor? 10-°C-Entzugswerte (Meaco DD8L vs. Arete 20L), Strombedarf je Liter und Vereisungsgrenze.",
        "h1": "Adsorptionsentfeuchter vs. Kompressor: Die 12-°C-Grenze im ungeheizten Keller",
        "lead": "Ein „20-Liter“-Kompressor schafft diesen Wert nur bei 30 °C und 80 % Luftfeuchte. Im 8 bis 11 °C kalten Altbaukeller vereist sein Verdampfer — während ein Adsorptionsrotor konstant weiterzieht, aber mehr Watt aufnimmt.",
        "diagram": "keller-temperaturkurve",
        "calc": {
            "id": "calc-keller-bauart",
            "param": "kellertemp",
            "title": "Kellertemperatur-Check: Kompressor oder Adsorption?",
            "label": "Wie warm ist dein Keller in den feuchten Monaten tatsächlich?",
            "options": [
                ("unter_12c", "Dauerhaft unter 12 °C (ungeheizter Altbaukeller / Garage / Winterlager)", "Klare Wahl: Adsorptionsentfeuchter (Meaco DD8L Junior oder Trotec TTR 57 E). Kein Kompressor-Vereisen, konstanter Wasserentzug ab 1 °C; Hygrostat auf 55–60 % rF begrenzt die Laufzeit."),
                ("12_bis_15c", "Übergangsbereich 12 bis 15 °C (halberdkeller / Heizungsnähe)", "Grenzbereich: Steigt der Raum selten unter 12 °C, spart ein kräftiger Kompressor mit dokumentiertem 10-°C-Wert (MeacoDry Arete One 20L: 3,4 L/Tag bei 180 W) langfristig Strom gegenüber 330–650 W Adsorption."),
                ("ab_16c", "Beheizter Wohnkeller / Waschkeller ab 16 °C", "Klare Wahl: Kompressor-Entfeuchter (z. B. MeacoDry Arete Two 12L oder Trotec TTK 53 E). Ab 16 °C entzieht der Kompressor pro Kilowattstunde rund doppelt so viel Wasser wie ein Adsorptionsgerät."),
            ],
        },
        "hero_offers": [
            ("dd8l-junior", "Meaco DD8L Junior (Adsorption < 12 °C)", "330 / 650 W ohne Kompressor · stabiler Entzug bei 1–12 °C · inkl. Ablaufschlauch.", "B085D9N28F", None),
            ("ttr-57-e", "Trotec TTR 57 E (Adsorption · 5-L-Tank)", "Adsorptionsrotor ab 1 °C · großer 5,0-L-Wassertank für unbeheizte Lagerräume.", "B07KQ7XJ43", None),
            ("meaco-one-20", "MeacoDry Arete One 20L (Kompressor ab 12–15 °C)", "3,4 L/Tag bei 10 °C / 180 W · 8,5 L/Tag bei 20 °C / 216 W · 4,8-L-Tank.", "B093TK2M7F", None),
        ],
        "table_caption": "Physik- & Stromvergleich bei 10 °C vs. 20 °C Raumtemperatur (60 % rF)",
        "table_headers": ["Kriterium", "Adsorption (z. B. DD8L Junior)", "Kompressor (z. B. Arete One 20L)"],
        "table_rows": [
            ["Funktionsprinzip", "Trockenmittel-Rotor + internes Heizelement", "Kältemittel-Verdampfer (wie Kühlschrank)"],
            ["Entzug bei 10 °C / 60 % rF", "Konstant hoch (~5–7,4 L/24h ohne Abtaupause)", "Stark gedrosselt (3,4 L/24h; kleine 12L-Geräte < 2 L)"],
            ["Entzug bei 20 °C / 60 % rF", "~5,2–7,5 L/24h bei 330–650 W", "8,5 L/24h bei nur 216 W (deutlich effizienter)"],
            ["Strombedarf je Liter (10 °C)", "~1,1–1,5 kWh je Liter (dafür schneller fertig)", "~1,2–1,4 kWh je Liter wegen langer Laufzeit"],
            ["Strombedarf je Liter (20 °C)", "~1,2–1,6 kWh je Liter", "~0,60 kWh je Liter (halbierter Stromverbrauch)"],
        ],
        "sections": [
            ("1. Warum die 30-°C-Kartonangabe im deutschen Keller in die Irre führt", [
                "Fast alle Hersteller drucken die maximale Entfeuchtungsleistung bei 30 °C und 80 % relativer Luftfeuchte groß auf den Karton. Bei 10 °C Kellerluft enthält ein Kubikmeter Luft bei 65 % Feuchte jedoch nur rund 6,1 Gramm Wasserdampf statt 24 Gramm im Tropenlabor.",
                "Sinkt die Verdampferlamelle eines Kompressorgeräts im 10-°C-Keller unter 0 °C, gefriert das Kondenswasser sofort zu Eis. Das Gerät muss den Kompressor abschalten und per Lüfter abtauen — in dieser Zeit verbraucht es Strom, entzieht aber null Milliliter Wasser.",
            ]),
            ("2. Der wirtschaftliche Kipppunkt zwischen 12 °C und 15 °C", [
                "Unterhalb von 12 °C Dauertemperatur gewinnt der Adsorptionsentfeuchter trotz 330 bis 650 Watt Leistungsaufnahme, weil er die Zielfeuchte von 55 % rasch erreicht und per Hygrostat abschaltet. Außerdem erwärmt seine Ausblasluft die kalte Kellerecke leicht und senkt dort die relative Oberflächenfeuchte.",
                "Liegt dein Keller ganzjährig bei 15 °C oder höher (etwa durch Heizungsrohre oder im Sommer bei schwüler Außenluft), schlägt das Pendel klar zugunsten des Kompressors um: Ein sparsamer Kompressor benötigt bei 20 °C nur rund 0,6 kWh Strom pro Liter Wasser.",
            ]),
        ],
        "stage3_bundle": [
            ("tp357", "Stufe 1 · ThermoPro TP357 Bluetooth-Hygrometer", "7 Tage Kellertemperatur-Minimum per App prüfen, bevor du die Bauart wählst.", "B093PT1NL1", None),
            ("pm-231-e", "Stufe 3 · Brennenstuhl PM 231 E Strommessgerät", "Wochenverbrauch in kWh am Keller-Stromkreis exakt überwachen.", "B007459MH6", None),
        ],
        "faqs": [
            ("Verbraucht ein Adsorptionsentfeuchter im kalten Keller automatisch mehr Strom pro Woche?", "Pro Betriebsstunde nimmt er mit 330 bis 650 Watt mehr Leistung auf als ein kleiner Kompressor. Unter 10 bis 12 Grad erreicht er die Ziel-Luftfeuchtigkeit jedoch viel schneller und schaltet dann in die Pause, während ein vereisender Kompressor stundenlang fast ohne Wasserentzug durchläuft."),
            ("Kann ich im Sommer denselben Keller einfach durch Fensteröffnen trocknen?", "Vorsicht vor Sommerkondensation: Wenn draußen 24 Grad und 70 Prozent Feuchte herrschen, liegt der Außentaupunkt bei über 18 Grad. Strömt diese Luft an eine 13 Grad kühle Kellerwand, schlägt sich sofort neues Wasser an den Wänden nieder."),
        ],
        "sources": [
            ("Meaco Deutschland — DD8L Junior Adsorptionsentfeuchter", "https://www.meaco.de/produkt/luftentfeuchter-meaco-dd8l-junior/"),
            ("Trotec Deutschland — Adsorptionsluftentfeuchter TTR 57 E", "https://de.trotec.com/shop/adsorptionsluftentfeuchter-ttr-57-e.html"),
            ("EcoBack Keller-Ratgeber & DD8L-Pro-Prüftabelle", "/guide/luftentfeuchter-keller.html"),
        ],
    },
    {
        "slug": "comfee-mddf-16den7-vs-meaco-arete-vergleich",
        "title": "Comfee MDDF-16DEN7 vs. Meaco Arete im Vergleich | EcoBack",
        "desc": "Comfee MDDF-16DEN7/20DEN7 gegen MeacoDry Arete One & Two: 30-°C-Nennwert vs. 20-°C-Realentzug, Lautstärke in dB(A), Wattaufnahme und 3-Jahres-Strom.",
        "h1": "Comfee MDDF-16DEN7 / 20DEN7 vs. MeacoDry Arete: Günstiger Einstieg oder 3-Jahres-Sparer?",
        "lead": "Comfee lockt mit niedrigem Anschaffungsaufwand in der 16- und 20-Liter-Klasse, während Meaco niedrigere Wattwerte (136–151 W statt ~270 W), leisere Lüfter und dokumentierte 20-°C-/10-°C-Entzugsdaten bietet. Wir rechnen nach, ab wie vielen Betriebsstunden der Stromverbrauch kippt.",
        "diagram": "entfeuchter-tco-bauarten",
        "calc": {
            "id": "calc-comfee-meaco",
            "param": "nutzung",
            "title": "3-Jahres-Nutzungsprofil: Comfee MDDF oder Meaco Arete?",
            "label": "Wie oft läuft der Entfeuchter bei dir pro Jahr?",
            "options": [
                ("dauer_schlaf_waesche", "Regelmäßig im Wohn-/Schlafbereich oder 3× pro Woche für Wäsche (> 600 Std./Jahr)", "Empfehlung: MeacoDry Arete Two 12L oder One 20L. Mit 35–40 dB(A) spürbar wohnraumtauglicher als 46–49 dB(A), und rund 120 W geringere Leistungsaufnahme spart bei 0,37 €/kWh jedes Jahr spürbar Strom."),
                ("saison_abstellraum", "Nur gelegentlich bei Feuchtespitzen im Hauswirtschaftsraum (< 250 Std./Jahr, ab 16 °C)", "Empfehlung: Comfee MDDF-16DEN7 oder MDDF-20DEN7. Bei wenigen Jahresstunden fällt die höhere Wattaufnahme kaum ins Gewicht; 3-Liter-Tank, Hygrostat und Auto-Restart decken Gelegenheitsbetrieb solide ab."),
                ("keller_unter_15c", "Kühler Keller unter 15 °C", "Wichtige Grenze: Für Comfee MDDF liegen keine dokumentierten 10-°C-Entzugswerte vor. Prüfe für 12–15 °C den MeacoDry Arete One 20L (3,4 L/Tag @ 10 °C) oder unter 12 °C den Meaco DD8L Junior."),
            ],
        },
        "hero_offers": [
            ("comfee-mddf16", "Comfee MDDF-16DEN7-WF (16L-Nennklasse)", "3,0-L-Tank · Hygrostat & Auto-Restart · solide für warme Nebenräume ab 16 °C.", "B07MQ2MFGC", None),
            ("comfee-mddf20", "Comfee MDDF-20DEN7 (20L-Basis ohne WLAN)", "EAN 4048164103010 · 3,0-L-Tank · Timer & Dauerablauf-Anschluss.", "B07KJX6RDK", None),
            ("meaco-two-12", "MeacoDry Arete Two 12L (136 W · ≤38 dB(A))", "Dokumentierte 5,4 L/Tag bei 20 °C · sehr leise für Wohnraum & Wäsche.", "B0D2Q8DF1M", None),
        ],
        "table_caption": "Datenblatt-Vergleich: Comfee MDDF-16DEN7 / 20DEN7 vs. MeacoDry Arete Two 12L",
        "table_headers": ["Prüfpunkt", "Comfee MDDF-16DEN7 / 20DEN7", "MeacoDry Arete Two 12L"],
        "table_rows": [
            ["Nennklasse (30 °C / 80 % rF)", "16 L bzw. 20 L / 24 h", "12 L / 24 h"],
            ["Belegter Wert 20 °C / 60 % rF", "nicht im Datenblatt ausgewiesen", "5,40 L / 24 h bei 136 W"],
            ["Belegter Wert 10 °C / 60 % rF", "nicht belegt", "1,97 L / 24 h bei 111 W"],
            ["Leistungsaufnahme & Schalldruck", "~270–360 W · ca. 46–49 dB(A)", "136 W (20 °C) · 35–38 dB(A)"],
            ["Luftreiniger-Option", "Waschbares Staubsieb", "Staubsieb + optionaler H13-HEPA-Filter"],
        ],
        "sections": [
            ("1. Lautstärke im Wohnraum: Warum 8 bis 10 dB(A) Welten bedeuten", [
                "In der Akustik entspricht eine Zunahme um rund 10 dB(A) annähernd einer Verdopplung der empfundenen Lautstärke. Mit 46 bis 49 dB(A) klingen die Comfee-MDDF-Modelle ähnlich wie ein älterer Kühlschrank mit kräftigem Lüfter — im geschlossenen Bad oder Hauswirtschaftsraum völlig unproblematisch, im Schlafzimmer oder Homeoffice aber deutlich hörbar.",
                "Die Arete-Baureihe arbeitet auf kleiner Stufe mit 35 dB(A) und auf hoher Stufe mit 38 bis 40 dB(A) und lässt sich dank rückseitiger Luftführung direkt vor eine Wand stellen.",
            ]),
            ("2. Stromrechnung über 3 Jahre bei 37 ct/kWh", [
                "Läuft ein Entfeuchter von Oktober bis März an 150 Tagen jeweils 6 Stunden (mit ~75 % Kompressor-Laufanteil = 675 Vollstunden pro Jahr), verbraucht ein 136-W-Gerät rund 92 kWh/Jahr, ein 270-W-Gerät hingegen rund 182 kWh/Jahr.",
                "Bei 0,37 €/kWh summiert sich diese Differenz über drei Jahre auf rund 270 kWh bzw. rund 100 Euro Stromkosten — wer häufig Wäsche in der Wohnung trocknet, holt einen höheren Kaufpreis oft allein über den Stromzähler wieder herein.",
            ]),
        ],
        "stage3_bundle": [
            ("pm-231-e", "Stufe 1 · Brennenstuhl PM 231 E Energiekostenmesser", "Reale Wattaufnahme und Taktung am eigenen Standort nachmessen.", "B007459MH6", None),
            ("kondensatschlauch-10mm", "Stufe 3 · Kondensatschlauch für Dauerablauf", "Passenden Schlauchdurchmesser laut Stutzenmaß wählen (Schlauch liegt oft nicht bei).", None, "Comfee Kondensatschlauch 12mm MDDF"),
        ],
        "faqs": [
            ("Worin unterscheiden sich Comfee MDDF-20DEN7 und MDDF-20DEN7-WF?", "Das Kürzel WF kennzeichnet laut deutschem Comfee-Katalog die WLAN-Variante mit App-Anbindung (EAN 4048164103485), während die Basisversion ohne WF (EAN 4048164103010) lokal über das Bedienfeld mit Timer und Hygrostat gesteuert wird."),
            ("Kann ich den Meaco Arete auch ohne teure HEPA-Filter betreiben?", "Ja. Im Lieferumfang sitzt ein auswaschbares Staubgitter. Wenn es dir rein ums Entfeuchten und Wäschetrocknen geht, lässt du den H13-HEPA-Filter weg — das spart Folgekosten und erhöht sogar den Luftdurchsatz."),
        ],
        "sources": [
            ("Comfee Deutschland — MDDF-20DEN7 Produktdaten", "https://www.feelcomfee.com/de/produkte/klimatisieren-heizen/mddf-20den7"),
            ("Meaco Deutschland — Arete Two 12L Datenblatt", "https://www.meaco.de/produkt/luftentfeuchter-meaco-arete-two-12-l/"),
            ("EcoBack 3-Jahres-TCO-Rechner", "/feuchte-entfeuchtung.html"),
        ],
    },
    {
        "slug": "trotec-ttk-32-e-vs-ttk-53-e-vs-ttk-66-e",
        "title": "Trotec TTK 32 E vs. TTK 53 E vs. TTK 66 E Check | EcoBack",
        "desc": "Trotec TTK 32 E (15 m²), TTK 53 E (31 m²) und TTK 66 E (50 m²) vergleichen: Leistungsaufnahme in Watt, Tankgröße, Schlauchanschluss und Raumgrenzen.",
        "h1": "Trotec TTK 32 E vs. TTK 53 E vs. TTK 66 E: Welche Größe passt zu deinem Raum?",
        "lead": "Innerhalb der Trotec-TTK-E-Serie liegen Raumempfehlung (15 bis 50 m²), Wassertank (2,1 bis 5,5 Liter) und Leistungsaufnahme (240 bis 440 Watt) weit auseinander. Ein zu großes Gerät taktet im kleinen Bad unnötig, ein zu kleiner Tank stoppt nachts im Waschkeller.",
        "diagram": "entfeuchter-ablauf",
        "calc": {
            "id": "calc-trotec-ttk",
            "param": "raumgroesse",
            "title": "Trotec-Größenwahl nach Fläche & Tankbedarf",
            "label": "Welche Raumgröße (ab 15 °C) willst du entfeuchten?",
            "options": [
                ("bis_15qm", "Kleines Bad, Gästezimmer oder Abstellraum bis 15 m² (37 m³)", "Passende Stufe: Trotec TTK 32 E (250 W Nennaufnahme, 2,1-L-Tank + Schlauchanschluss, sehr kompaktes Gehäuse)."),
                ("16_bis_31qm", "Wohnzimmer, Trockenraum oder beheizter Keller von 16 bis 31 m²", "Passende Stufe: Trotec TTK 53 E (240 W Nennaufnahme, besonders großer 5,5-L-Wassertank — ideal wenn kein Bodenablauf vorhanden ist)."),
                ("32_bis_50qm", "Großer offener Raum oder hoher Feuchteanfall von 32 bis 50 m² (125 m³)", "Passende Stufe: Trotec TTK 66 E (440 W Nennaufnahme, bis 24 L/24h Nennklasse, Wäschetrocknungs-Modus, 3,0-L-Tank + Dauerablauf)."),
            ],
        },
        "hero_offers": [
            ("ttk-32-e", "Trotec TTK 32 E (bis 15 m² · 250 W)", "2,1-L-Tank + Schlauchstutzen · kompakte Bauform für kleine Räume.", "B087CSSVP9", None),
            ("ttk-53-e", "Trotec TTK 53 E (bis 31 m² · 5,5-L-Tank)", "240 W Nennaufnahme · extra großer 5,5-L-Tank gegen nächtlichen Voll-Stopp.", "B07KJX6RDK", None),
            ("ttk-66-e", "Trotec TTK 66 E (bis 50 m² · 24-L-Klasse)", "440 W Leistungsreserve · Komfort- & Wäschemodus für große Flächen ab 15 °C.", "B06Y5PTJFN", None),
        ],
        "table_caption": "Herstellerangaben der drei Trotec-Kompressormodelle im Vergleich",
        "table_headers": ["Merkmal", "TTK 32 E", "TTK 53 E", "TTK 66 E"],
        "table_rows": [
            ["Empfohlene Raumgröße (Trotec)", "bis 15 m² / 37 m³", "bis 31 m² / 78 m³", "bis 50 m² / 125 m³"],
            ["Nennklasse (30 °C / 80 % rF)", "bis 14 L / 24 h", "bis 16 L / 24 h", "bis 24 L / 24 h"],
            ["Nennleistungsaufnahme", "250 W", "240 W", "440 W"],
            ["Wassertank-Volumen", "2,1 Liter", "5,5 Liter", "3,0 Liter"],
            ["Dauerablauf per Schlauch", "Ja (Schwerkraft-Gefälle)", "Ja (Schwerkraft-Gefälle)", "Ja (Schwerkraft-Gefälle)"],
        ],
        "sections": [
            ("1. Überraschend im Datenblatt: Warum der TTK 53 E den größten Tank hat", [
                "Viele Käufer erwarten beim stärksten Modell automatisch den größten Wassertank. Tatsächlich besitzt der mittlere TTK 53 E mit 5,5 Litern fast doppelt so viel Tankvolumen wie der stärkere TTK 66 E (3,0 Liter) und mehr als doppelt so viel wie der TTK 32 E (2,1 Liter).",
                "Hast du keinen Bodenabfluss im Raum und trocknest über Nacht Wäsche, verhindert der 5,5-Liter-Tank des TTK 53 E, dass die Schwimmerabschaltung das Gerät nach wenigen Stunden stoppt.",
            ]),
            ("2. Wichtige Einsatzgrenze: Alle drei TTK-E-Modelle sind Kompressorgeräte", [
                "Alle drei Modelle arbeiten mit Kompressor und Kältemittel. Für beheizte Wohnräume, Bäder und mindestens 15 °C warme Keller passt dieses Prinzip optimal.",
                "Sinkt dein Keller im Januar dauerhaft auf 8 bis 11 °C, wechsle innerhalb der Marke lieber auf den Adsorptionsentfeuchter Trotec TTR 57 E — er verzichtet auf den vereisungsanfälligen Kältekreis.",
            ]),
        ],
        "stage3_bundle": [
            ("tfa-305055", "Stufe 1 · TFA Thermo-Hygrometer 30.5055.01", "Zielfeuchte (50–55 % rF) unabhängig vom internen Gerätesensor im Raum gegenprüfen.", "B09T3K8HFN", None),
            ("trotec-schlauch", "Stufe 3 · Trotec Kondensatschlauch für Dauerablauf", "Für unbeaufsichtigten Betrieb mit stetigem Gefälle zum Bodenabfluss.", None, "Trotec Kondensatschlauch 10mm TTK"),
        ],
        "faqs": [
            ("Liegt der Ablaufschlauch bei Trotec TTK 32 E oder TTK 66 E immer im Karton?", "Der Schlauchanschlussstutzen ist am Gerät vorhanden, ein passender PVC-Drainageschlauch muss je nach Händlerpaket oft separat mitbestellt werden. Prüfe den Lieferumfang im Angebot und achte auf durchgehendes Gefälle."),
            ("Was tun, wenn der Keller kälter als 12 °C ist?", "Unter 12 Grad verlieren Kompressorgeräte der TTK-Reihe durch Abtaupausen stark an Tagesleistung. Dort arbeitet ein Adsorptionsentfeuchter wie der Trotec TTR 57 E oder Meaco DD8L Junior zuverlässiger."),
        ],
        "sources": [
            ("Trotec Deutschland — Luftentfeuchter TTK 32 E", "https://de.trotec.com/shop/luftentfeuchter-ttk-32-e.html"),
            ("Trotec Deutschland — Luftentfeuchter TTK 53 E", "https://de.trotec.com/shop/luftentfeuchter-ttk-53-e.html"),
            ("Trotec Deutschland — Luftentfeuchter TTK 66 E", "https://de.trotec.com/shop/luftentfeuchter-ttk-66-e.html"),
        ],
    },
    {
        "slug": "kaercher-wv-vs-bosch-glassvac-kondenswasser",
        "title": "Kärcher WV vs. Bosch GlassVAC bei Kondenswasser | EcoBack",
        "desc": "Fenstersauger gegen Kondenswasser am Morgen: Kärcher WV 2/3/8 (170 & 280 mm) gegen Bosch GlassVAC (133 & 266 mm) für Sprossenfenster und Altbau prüfen.",
        "h1": "Kärcher WV 2 / WV 3 vs. Bosch GlassVAC: Welcher Fenstersauger zieht Kondenswasser randnah ab?",
        "lead": "Wer morgens 100 Milliliter Schwitzwasser von den Schlafzimmerfenstern abzieht, spart seinem Raum genau diese Verdunstungslast. Doch bei schmalen Altbau- oder Sprossenfenstern scheitert eine 280-mm-Standarddüse sofort.",
        "diagram": "fenstergummi-taupunkt",
        "calc": {
            "id": "calc-fenstersauger-duell",
            "param": "glasbreite",
            "title": "Düsenbreiten-Check für deine Fensterscheiben",
            "label": "Wie breit ist dein schmalstes lichtes Glasfeld zwischen den Rahmenleisten?",
            "options": [
                ("unter_170mm", "Schmale Sprossenfenster / Glasausschnitte von 145 bis 175 mm", "Klare Wahl: Bosch GlassVAC Set (06008B7000) — enthält ab Werk die schmale 133-mm- UND die 266-mm-Saugdüse. Kärchers schmale Düse misst 170 mm und klemmt unter 175 mm."),
                ("180_bis_275mm", "Mittlere Altbauflügel oder Oberlichter von 180 bis 275 mm", "Beide passend: Bosch GlassVAC Set (133/266 mm) oder Kärcher WV 3 Comfort Precision+ (1.633-698.0, enthält 170-mm- und 280-mm-Düse). Beim Basis-WV-2 mit nur 280 mm müsstest du quer abziehen."),
                ("standard_ab_300mm", "Normale Dreh-Kipp-Fenster & Balkontüren ab 300 mm Glasbreite", "Freie Wahl nach Haptik & Tank: Kärcher WV 3 / WV 8 (280 mm Arbeitsbreite, wechselbare Lippen) oder Bosch GlassVAC Set (266 mm mit Wischerblatt-Gummitechnik, sehr kompakte Bauhöhe am unteren Fensterbrett)."),
            ],
        },
        "hero_offers": [
            ("bosch-glassvac-set", "Bosch GlassVAC Set (06008B7000 · 133 & 266 mm)", "Zwei Saugköpfe im Set · kompakt am unteren Fensterbrett · ideal auch für Sprossen.", "B079GW7H9V", None),
            ("kaercher-wv3-precision", "Kärcher WV 3 Comfort Precision+ (170 & 280 mm)", "1.633-698.0 · schmale 170-mm-Düse + 280-mm-Hauptdüse im deutschen Set.", "B0GVFRTKKL", None),
            ("tfa-305055", "TFA Thermo-Hygrometer 30.5055.01 (Ursachen-Check)", "Prüfen, ob nach dem Abziehen + Stoßlüften die Feuchte unter 55 % rF bleibt.", "B09T3K8HFN", None),
        ],
        "table_caption": "Deutsche Paket- & Düsenbreiten: Bosch GlassVAC vs. Kärcher WV-Serie",
        "table_headers": ["Modell & Teilenummer", "Enthaltene Düsenbreiten", "Schmutzwassertank", "Besonderheit am Winterfenster"],
        "table_rows": [
            ["Bosch GlassVAC Set (06008B7000)", "133 mm + 266 mm", "100 ml", "Kürzestes Gehäuse beim Aufsetzen auf tiefe Innenfensterbänke"],
            ["Kärcher WV 2 Plus Multi (1.633-662.0)", "280 mm (170 mm separat: 2.633-605.0)", "100 ml", "Klassiker für breite Standardscheiben"],
            ["Kärcher WV 3 Comfort Precision+ (1.633-698.0)", "170 mm + 280 mm", "150 ml", "Größerer 150-ml-Tank für viele beschlagene Fenster am Stück"],
            ["Kärcher WV 8 Signature Line (1.633-785.0)", "170 mm + 280 mm", "150 ml", "Lange Akkulaufzeit mit Minutenanzeige"],
        ],
        "sections": [
            ("1. Warum flüssiges Abziehen hundertmal weniger Energie braucht als Wegheizen", [
                "Um 100 Milliliter Kondenswasser auf der kalten Fensterscheibe wieder in die Raumluft zu verdampfen, werden rund 68 Wattstunden Verdampfungswärme aus Fenster und Raumluft entzogen — und der Wasserdampf schlägt sich in der nächsten Nacht sofort wieder am kalten Glasrand nieder.",
                "Ein Akku-Fenstersauger saugt dieselben 100 Milliliter in einer Minute flüssig in den Tank (unter 1 Wattstunde Akkustrom), sodass du das Wasser direkt im Ausguss entsorgst.",
            ]),
            ("2. Die typische Falle auf der unteren Fensterbank", [
                "Beim Abziehen von oben nach unten stößt das untere Geräteende irgendwann auf das innere Fensterbrett, bevor die Gummilippe die untere Silikonfuge erreicht.",
                "Bei tiefen Altbau-Fensterbänken punktet der kürzere Korpus des Bosch GlassVAC — oder du ziehst die letzten fünf Zentimeter über der Dichtung waagerecht von links nach rechts ab und tupfst die Eckfuge kurz mit einem trockenen Mikrofasertuch nach.",
            ]),
        ],
        "stage3_bundle": [
            ("kaercher-170mm-duese", "Zubehör · Kärcher Schmale Saugdüse 170 mm (2.633-605.0)", "Nachrüstdüse für vorhandene WV-2-Besitzer mit schmalen Fensterflügeln (nicht bloß Ersatzlippe!).", None, "Kärcher Saugdüse schmal 170 mm 2.633-605.0"),
            ("tp50", "Stufe 1 · ThermoPro TP50 Min/Max-Hygrometer", "Nacht-Spitzenwert der Luftfeuchte im Schlafzimmer kontrollieren.", "B0G1M6TKD4", None),
        ],
        "faqs": [
            ("Ersetzt ein Fenstersauger das Lüften oder einen Luftentfeuchter?", "Er entfernt das bereits ausgefallene Schwitzwasser schnell von der Scheibe, senkt aber nicht die Feuchte in Wänden und Möbeln. Zeigt das Hygrometer tagsüber dauerhaft über 60 Prozent an, musst du zusätzlich gezielt stoßlüften oder elektrisch entfeuchten."),
            ("Darf ich den Fenstersauger unter 0 °C im ungeheizten Schuppen laden?", "Nein. Lithium-Ionen-Akkus dürfen laut Herstelleranleitungen von Bosch und Kärcher nicht bei Frost geladen werden; lagere und lade das Gerät im frostfreien Innenraum."),
        ],
        "sources": [
            ("Bosch DIY Deutschland — GlassVAC Set 06008B7000", "https://www.bosch-diy.com/de/de/p/glassvac-06008b7000"),
            ("EcoBack Millimeter-Düsenbreiten-Prüfer", "/produkte.html#fenstersauger-duesenbreite"),
            ("Schimmel am Fenstergummi entfernen & vermeiden", "/guide/schimmel-am-fenstergummi-entfernen.html"),
        ],
    },
    {
        "slug": "mini-luftentfeuchter-peltier-granulat-faktencheck",
        "title": "Mini-Luftentfeuchter & Granulat im Physik-Check | EcoBack",
        "desc": "Faktencheck zu 25-W-Mini-Peltier-Entfeuchtern und Calciumchlorid-Granulatboxen: Warum 0,2 Liter pro Tag gegen 2,5 Liter Wäschefeuchte physikalisch scheitern.",
        "h1": "Faktencheck Mini-Luftentfeuchter (Peltier) & Granulat: Warum 25-Watt-Boxen im Winterzimmer scheitern",
        "lead": "In Social-Media-Anzeigen versprechen handtellergroße Mini-Entfeuchter (oft 23 bis 40 Watt Peltier-Technik) und Granulatboxen trockene Zimmer und schimmelfreie Wäscheecken. Eine einfache Wasserbilanz zeigt vor dem Kauf, wo die physikalische Grenze liegt.",
        "diagram": "entfeuchter-tco-bauarten",
        "calc": {
            "id": "calc-peltier-faktencheck",
            "param": "feuchtequelle",
            "title": "Wasserbilanz-Prüfer: Reicht Granulat / Mini-Peltier oder braucht es Kompressor / Adsorption?",
            "label": "Welches Volumen und welche Feuchtequelle hast du?",
            "options": [
                ("waesche_oder_wohnraum", "Wohn-/Schlafzimmer (12–35 m²) oder Wäscheständer in der Wohnung (~2,0–2,5 L Wasser)", "Physik-Befund: Mini-Peltier (~0,15–0,25 L/Tag) und Granulat (~0,05 L/Tag) sind um Faktor 10 bis 30 zu schwach. Du brauchst Stoßlüften oder ab 15 °C einen Kompressor-Entfeuchter mit Hygrostat (z. B. 12L-Klasse mit ~5,4 L/Tag bei 20 °C)."),
                ("kalter_keller", "Unbeheizter Keller unter 12 °C mit Muffgeruch (> 65 % rF)", "Physik-Befund: Ein Peltier-Plättchen vereist oder kondensiert unter 15 °C fast gar nichts mehr. Hier hilft nur Taupunkt-gerechtes Lüften im Winter oder ein Adsorptionsentfeuchter (Meaco DD8L Junior / Trotec TTR 57 E)."),
                ("kleiderschrank_auto", "Geschlossener Kleiderschrank, Umzugsbox oder abgestelltes Auto (< 2 m³ Luftvolumen)", "Sinnvolle Nische für Granulat: In einem kleinen, geschlossenen Volumen ohne laufenden Luftaustausch hält eine stromlose Calciumchlorid-Box (450 g – 1 kg) die Luft wochenlang trocken."),
            ],
        },
        "hero_offers": [
            ("tfa-305055", "1. Erst messen: TFA Thermo-Hygrometer 30.5055.01", "Prüfe, ob deine Luftfeuchte überhaupt dauerhaft über 60 % rF liegt.", "B09T3K8HFN", None),
            ("meaco-two-12", "2. Echter Wohnraum-Entfeuchter: MeacoDry Arete Two 12L", "5,40 L/Tag bei 20 °C / 60 % rF (136 W) — rund 25× stärker als ein 25-W-Mini-Peltier.", "B0D2Q8DF1M", None),
            ("dd8l-junior", "3. Für Keller unter 12 °C: Meaco DD8L Junior", "Adsorption ohne Kompressor für kalte Kellerräume & Winterlager.", "B085D9N28F", None),
        ],
        "table_caption": "Reale Wasserbilanz im deutschen Winterhaushalt: Feuchteeintrag vs. Geräteklassen",
        "table_headers": ["Geräteklasse / Quelle", "Typische Wassermenge pro 24 h", "Leistungsaufnahme", "Ehrliches Einsatzurteil"],
        "table_rows": [
            ["Feuchteeintrag: 1 Waschladung (4–5 kg)", "+ 2,0 bis 2,5 Liter Wasser", "—", "Muss per Lüften oder Entfeuchter abgeführt werden"],
            ["Feuchteeintrag: 2 Personen über Nacht (8 h)", "+ 0,5 bis 0,8 Liter Atem-/Hautfeuchte", "—", "Sammelt sich ohne Lüften an kalten Fenstern"],
            ["Mini-Peltier-Gerät (Thermoelektrik)", "0,10 bis 0,25 Liter (bei 20 °C noch weniger!)", "23 – 40 W Dauerlauf", "Für Zimmer & Wäsche physikalisch ungeeignet"],
            ["Calciumchlorid-Granulatbox (1 kg Tab)", "~0,8 bis 1,2 Liter über mehrere Wochen", "0 W (Nachfülltabs)", "Nur für Schrank, Tresor, Bootspolsterbox oder Auto"],
            ["Kompressor-Entfeuchter (12L–20L Klasse)", "5,4 bis 8,5 Liter (real bei 20 °C / 60 % rF)", "136 – 216 W mit Stopp", "Richtige Bauart für Wohnraum & Wäsche ab 15 °C"],
        ],
        "sections": [
            ("1. Drei Warnsignale bei viralen Mini-Entfeuchter-Anzeigen", [
                "Immer wieder tauchen im Herbst stark beworbene Direktvertriebs-Mini-Entfeuchter unter wechselnden Kunstnamen auf. Erkennst du diese drei Muster im Kleingedruckten, spare dir die Retoure: Erstens steht auf dem Netzteil 9 V oder 12 V bei 22 bis 40 Watt (sicheres Zeichen für ein winziges Peltier-Element ohne Kältemittelkompressor).",
                "Zweitens wird die Tagesleistung in Millilitern angegeben („bis zu 250 ml/Tag“ — und selbst das gilt nur bei 30 °C und 80 % Tropenfeuchte). Drittens fehlt ein echter Hygrostat, sodass der kleine Lüfter 24 Stunden am Tag durchläuft und pro tatsächlich gesammeltem Liter Wasser ein Vielfaches an Strom verbraucht wie ein richtiger Kompressor-Entfeuchter.",
            ]),
            ("2. Wann stromloses Granulat sinnvoll ist — und wann eine Kostenfalle", [
                "Calciumchlorid-Salz zieht Wasserdampf chemisch an und tropft als Salzlake in eine Auffangschale. Ein 450-g- oder 1-kg-Stein nimmt insgesamt rund einen halben bis ganzen Liter Wasser auf und ist danach verbraucht.",
                "Wolltest du damit pro Woche nur zwei Wäscheladungen (4 bis 5 Liter Wasser) auffangen, müsstest du jede Woche vier bis fünf Nachfüllsteine verbrauchen. In einem geschlossenen Kleiderschrank an einer kühlen Außenwand oder im abgemeldeten Saisonauto ist eine gut stehende Granulatbox dagegen ein nützlicher kleiner Helfer.",
            ]),
        ],
        "stage3_bundle": [
            ("wenko-granulat", "Nischen-Lösung (< 2 m³ Schrank/Auto) · Wenko Feuchtigkeitskiller 1000 g", "Nur für geschlossene Schränke oder PKW — kippsicher aufstellen, Salzlake nicht verschütten!", None, "Wenko Feuchtigkeitskiller 1000g 50270100"),
            ("pm-231-e", "Strom-Faktencheck · Brennenstuhl PM 231 E", "Misst sofort, ob ein Altgerät dauerhaft Watt zieht ohne abzuschalten.", "B007459MH6", None),
        ],
        "faqs": [
            ("Warum sammelt mein kleiner 25-Watt-Entfeuchter im 17 °C kühlen Schlafzimmer fast kein Wasser?", "Peltier-Elemente erzeugen nur eine kleine Temperaturdifferenz auf einer winzigen Kühlfläche. Unter 18 Grad und unter 65 Prozent Luftfeuchtigkeit wird der Taupunkt an dieser Fläche kaum noch unterschritten — das Gerät bewegt dann fast nur Luft."),
            ("Was mache ich zuerst, bevor ich überhaupt ein elektrisches Gerät kaufe?", "Stelle für drei Tage ein digitales Thermo-Hygrometer nahe der kältesten Außenwand auf und lüfte dreimal täglich 5 Minuten quer. Bleibt die Feuchte damit unter 55 bis 60 Prozent, brauchst du gar keinen Entfeuchter zu kaufen."),
        ],
        "sources": [
            ("Umweltbundesamt — Leitfaden zur Vorbeugung und Sanierung von Schimmelbefall", "https://www.umweltbundesamt.de/publikationen/leitfaden-zur-vorbeugung-erfassung-sanierung-von"),
            ("Verbraucherzentrale — Luftentfeuchter und richtiges Lüften im Winter", "https://www.verbraucherzentrale.de/wissen/energie/heizen-und-warmwasser/heizen-und-lueften-so-geht-es-richtig-10426"),
            ("EcoBack 3-Jahres-TCO- & Bauarten-Rechner", "/feuchte-entfeuchtung.html"),
        ],
    },
    {
        "slug": "schimmel-am-fenstergummi-entfernen",
        "title": "Schimmel am Fenstergummi entfernen & stoppen | EcoBack",
        "desc": "Schwarze Punkte an Fensterdichtung und Silikonfuge: 70–80 % Isopropylalkohol statt Essig, DIN-4108-2-Taupunkt (12,6 °C) und Kondenswasser-Ursachen.",
        "h1": "Schimmel am Fenstergummi & Silikon entfernen: Warum Essig schadet und 12,6 °C die kritische Grenze ist",
        "lead": "Schwarze Stockflecken sitzen im Winter fast immer unten an der Gummidichtung und in der Glasecke. Dort treffen ablaufendes Kondenswasser, Hautfett/Staub und die kälteste Wärmebrücke des Fensters aufeinander.",
        "diagram": "fenstergummi-taupunkt",
        "calc": {
            "id": "calc-fenstergummi",
            "param": "befund",
            "title": "Befund-Check an deiner Fensterdichtung",
            "label": "Wie sieht die betroffene Stelle am Fenster aktuell aus?",
            "options": [
                ("oberflaechlich_gummi", "Abwischbarer Belag auf glattem EPDM-Gummi oder Kunststoffrahmen (< 0,5 m²)", "Sofortmaßnahme: Mit Handschuhen und 70–80 % Isopropylalkohol (oder Brennspiritus) bei weit geöffnetem Fenster feucht abnehmen, Tuch entsorgen. Kein Speiseessig! Danach morgens Kondenswasser abziehen und Raumfeuchte unter 55 % rF halten."),
                ("tief_im_silikon", "Schwarze Punkte sitzen tief IN der elastischen Silikonfuge am Glasrand (nicht abwischbar)", "Wichtig: Ist das Myzel in das Sanitär-/Fenstersilikon eingewachsen, erreicht Alkohol nur die Oberfläche. Oberflächlich desinfizieren, Ursache (Kondenswasser) abstellen und in Mietwohnungen die Hausverwaltung zur fachgerechten Fugenerneuerung informieren."),
                ("laibung_wand_gross", "Pelziger Befall an Tapete / Fensterlaibung oder Fläche größer als 0,5 m²", "Stopp — keine Eigenversuche mit Hausmitteln oder Trockenbürsten (Sporenflug!). Gemäß Umweltbundesamt-Leitfaden Befall über 0,5 m² fachlich abklären und Vermieter schriftlich mit Messprotokoll benachrichtigen."),
            ],
        },
        "hero_offers": [
            ("tfa-305055", "Stufe 1 · TFA Thermo-Hygrometer 30.5055.01", "Morgendliches Feuchte-Maximum und Taupunkt-Risiko am Fenster messen.", "B09T3K8HFN", None),
            ("bosch-glassvac-set", "Stufe 2 · Bosch GlassVAC Akku-Fenstersauger Set", "Schwitzwasser morgens in 60 Sek. von Scheibe & unterem Glasrand absaugen.", "B079GW7H9V", None),
            ("meaco-two-12", "Bei dauerhaft > 60 % rF · MeacoDry Arete Two 12L", "Senkt die Raumfeuchte beim Wäschetrocknen leise unter die Kondensationsgrenze.", "B0D2Q8DF1M", None),
        ],
        "table_caption": "Reinigungsmittel & Maßnahmen am Fenstergummi im Faktencheck (UBA-Leitfaden)",
        "table_headers": ["Mittel / Methode", "Wirkung auf Gummi & Laibung", "Empfehlung"],
        "table_rows": [
            ["70–80 % Isopropylalkohol (Isopropanol)", "Tötet oberflächliche Pilzzellen auf glattem Gummi/Kunststoff ohne Chlor-Geruch", "Ja — Fenster öffnen, Handschuhe tragen, Zündquellen fernhalten!"],
            ["70 % Ethylalkohol / Spiritus", "Vergleichbare Oberflächendesinfektion auf glatten nicht-porösen Teilen", "Ja — erst an unauffälliger Rahmenstelle Materialverträglichkeit testen"],
            ["Haushaltsessig / Essigessenz", "Wird von kalkhaltigem Putz neutralisiert und hinterlässt organische Nährstoffe", "Nein — laut Umweltbundesamt & Verbraucherzentrale bei Schimmel meiden"],
            ["Chlorbleiche im Schlafzimmer", "Bleicht Silikon optisch hell, belastet aber Atemluft und Dichtgummi", "Im Wohn-/Schlafraum vermeiden; tief befallene Silikonfuge besser erneuern"],
        ],
        "sections": [
            ("1. Warum 70–80 % Isopropylalkohol besser wirkt als 99,9 % Reinalkohol", [
                " Ein häufiger Praxisfehler ist unverdünnter 99-%-Alkohol: Er verdunstet zu schnell und koaguliert die äußere Zellwand der Sporen, ohne tief genug in die Pilzzelle einzudringen. Die 70-bis-80-prozentige Lösung mit Wasseranteil wirkt zuverlässiger durch die Zellmembran.",
                "Achte zwingend auf Arbeitsschutz: Isopropanol ist leicht entzündlich. Nur auf kleinen Flächen bei geöffnetem Fenster ohne Kerzen, Gastherme oder Funken anwenden und Einwegtücher im verschlossenen Beutel entsorgen.",
            ]),
            ("2. Die Bauphysik dahinter: DIN 4108-2 (12,6 °C) und der Randverbund", [
                "Selbst bei modernen Isolierglasfenstern ist der metallische oder Kunststoff-Abstandhalter am unteren Glasrand (Randverbund) der kälteste Punkt. Hat dein Schlafzimmer 20 °C und 55 % Luftfeuchte, liegt der Taupunkt bei 10,7 °C — und schon unter 13,9 °C Oberflächentemperatur überschreitet die Grenzschicht am Gummi 80 % relative Feuchte (Schimmelwachstumsgrenze nach DIN 4108-2).",
                "Wer den schwarzen Belag entfernt, aber nachts bei geschlossener Tür und zugezogenem Vorhang weiterhin 65 % Luftfeuchte aufstaut, sieht nach drei Wochen neue Punkte. Halte 5 bis 10 cm Luftspalt hinter dichten Vorhängen frei, ziehe morgendliches Tropfwasser sofort ab und halte die Raumfeuchte im Winter bei 45 bis 55 %.",
            ]),
        ],
        "stage3_bundle": [
            ("tesamoll-p", "Zugluft-Check · tesamoll P-Profil EPDM-Dichtung", "Nur für ausgehärtete Zugluft-Spalte (2–5 mm) — Entwässerungsschlitze im unteren Außenrahmen niemals zukleben!", "B000QB00YE", None),
            ("bosch-ir-temp", "Oberflächen-Check · Bosch UniversalTemp Infrarot-Thermometer", "Misst sekundenschnell, ob Glasrand oder Ecke unter 12,6 °C fällt.", None, "Bosch UniversalTemp Infrarot-Thermometer 0603683100"),
        ],
        "faqs": [
            ("Warum wird von Essig gegen Schimmel am Fenster abgeraten?", "Speiseessig enthält organische Bestandteile, die neuen Schimmelsporen als Nährboden dienen können, und wird an angrenzendem mineralischem Putz sofort neutralisiert. Fachstellen wie das Umweltbundesamt raten auf glatten Flächen zu 70- bis 80-prozentigem Alkohol."),
            ("Muss ich Schimmel an der Silikonfuge als Mieter selbst erneuern?", "Oberflächliches Abwischen von Kondenswasser und normale Pflege gehören zum Mieteralltag. Das Herausschneiden und Neuverfugen poröser Glasfalz-Silikonfugen ist hingegen ein Eingriff ins Bauteil — kläre dies vorab mit dem Vermieter."),
        ],
        "sources": [
            ("Umweltbundesamt — Schimmel im Haus: Antworten auf die wichtigsten Fragen", "https://www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/schimmel"),
            ("Verbraucherzentrale — Schimmel in der Wohnung entfernen und vorbeugen", "https://www.verbraucherzentrale.de/wissen/umwelt-haushalt/wohnen/schimmel-in-der-wohnung-7027"),
            ("EcoBack Live-Taupunkt- & DIN-4108-2-Rechner", "/feuchte-entfeuchtung.html"),
        ],
    },
    {
        "slug": "kondenswasser-rollladenkasten-daemmen",
        "from_queue": True,
        "title": "Kondenswasser & Zugluft am Rollladenkasten lösen | EcoBack",
        "desc": "Wärmebrücke alter Rollladenkasten: Taupunkt und 80-%-Schimmelschwelle an der Revisionsklappe prüfen, mieterfreundlich abdichten und Raumfeuchte senken.",
        "h1": "Kondenswasser & Schimmel am Rollladenkasten: Wärmebrücke messen und ohne Umbau entschärfen",
        "lead": "In Bestandsbauten vor 1995 trennt oft nur ein dünnes Sperrholzbrett (Revisionsdeckel) das 20 °C warme Zimmer vom eiskalten Rollladenkasten. Sinkt die Kastenfläche innen unter 12,6 °C, drohen Stockflecken über dem Fenstersturz — noch bevor ein Tropfen sichtbar wird.",
        "diagram": "fenstergummi-taupunkt",
        "calc": {
            "id": "calc-rollladenkasten",
            "param": "symptom",
            "title": "Diagnose am Rollladenkasten (Eigentum vs. Mietwohnung)",
            "label": "Was beobachtest du über dem Fenster?",
            "options": [
                ("zugluft_fuge", "Spürbare kalte Zugluft aus Gurtdurchführung oder Revisionsdeckel-Fuge", "Schritt 1 (auch für Mieter rückbaubar): Gurtdurchführung mit Bürstendichtung versehen und umlaufende Deckelfuge zugluftdicht schließen — feuchtwarme Zimmerluft darf nicht IN den kalten Kasten strömen und dort auskondensieren!"),
                ("kalte_oberflaeche", "Deckel/Sturz ist eiskalt (< 13 °C), dunkle Schatten oder Stockflecken an der Tapete", "Schritt 2: Oberflächentemperatur per IR-Thermometer und Raumfeuchte per Hygrometer protokollieren. Raumfeuchte konsequent unter 50–55 % rF halten; als Eigentümer Kasten innen mit passendem Neopor-/PUR-Dämmkeil nachrüsten (Freigang des aufgewickelten Panzers vorher messen!)."),
                ("nass_bei_regen", "Feuchte tritt nur nach Schlagregen auf (unabhängig vom Frost)", "Stopp — kein reines Kondensationsproblem! Äußere Einlauftrichter, Putzanschluss oder Rollladenkasten-Entwässerung durch Fachbetrieb bzw. Hausverwaltung auf Wassereintritt prüfen lassen."),
            ],
        },
        "hero_offers": [
            ("tfa-305055", "Stufe 1 · TFA Thermo-Hygrometer 30.5055.01", "Raumfeuchte überwachen: Bei ≤ 50 % rF sinkt die 80-%-Schimmelschwelle auf 12,6 °C.", "B09T3K8HFN", None),
            ("tesamoll-p", "Zugluft-Stopp · tesamoll P-Profil Dichtung", "Dichtet Fugen am inneren Revisionsdeckel gegen feuchtwarme Raumluft ab.", "B000QB00YE", None),
            ("meaco-two-12", "Feuchtespitzen senken · MeacoDry Arete Two 12L", "Hält Altbau-Schlafzimmer mit Wäsche zuverlässig unter 55 % Zielfeuchte.", "B0D2Q8DF1M", None),
        ],
        "table_caption": "Kritische Oberflächentemperatur am Rollladenkasten nach DIN 4108-2 (bei 20 °C Raumluft)",
        "table_headers": ["Raumluftfeuchte bei 20 °C", "80-%-Schimmelschwelle (DIN 4108-2)", "100-%-Taupunkt (Tropfwasser)", "Praxisbedeutung am ungedämmten Kasten (ca. 11–13 °C)"],
        "table_rows": [
            ["45 % rF (trockener Winterraum)", "11,1 °C", "7,8 °C", "Meist schimmelfrei trotz kühlem Kastendeckel"],
            ["50 % rF (Richtwert)", "12,6 °C", "9,3 °C", "Grenzwertig an ungedämmten Altbaukästen"],
            ["60 % rF (Schlafzimmer / Wäsche)", "15,5 °C", "12,0 °C", "Akute Schimmel- und Kondenswassergefahr am Sturz!"],
            ["65 % rF (ohne Stoßlüften)", "16,8 °C", "13,2 °C", "Flüssiges Schwitzwasser an Kastendeckel und Gurtband"],
        ],
        "sections": [
            ("1. Der wichtigste Baufehler beim Nachdämmen: Platz für den aufgewickelten Rollladen", [
                "Bevor ein Rollladenkasten innen mit flexiblen Dämmmatten (Neopor/EPS/PUR) ausgekleidet wird, muss der Rollladen komplett hochgezogen werden! Nur bei voll aufgewickeltem Panzer siehst du, wie viele Millimeter Restspalt im Kasten tatsächlich frei bleiben.",
                "Klemmt der Panzer an einer zu dicken Matte, blockiert die Welle oder der Motor überhitzt. Oft reichen bereits 13 bis 20 mm passgenaue Wärmedämmung plus eine luftdichte Anlage an der Raumseite, um die innere Oberflächentemperatur von 11 °C auf über 15 °C anzuheben.",
            ]),
            ("2. Was Mieter sofort ohne Öffnen des Kastens tun dürfen", [
                "Als Mieter solltest du den verschraubten oder übertapezierten Rollladenkasten nicht eigenmächtig aufbrechen, da Beschädigungen am Gurtwickler oder Putz teuer werden können. Dokumentiere stattdessen Raumtemperatur, Luftfeuchte und Sturztemperatur über eine Woche.",
                "Zwei sofort wirksame Hebel liegen komplett in deiner Hand: Erstens Zugluft am Gurtauslass per aufsteckbarer Gurtdurchführungs-Bürste reduzieren, zweitens die Raumluftfeuchte im Winter von 60 % auf 48 bis 52 % senken — allein das verschiebt die Schimmelgrenze um über 3 Grad nach unten.",
            ]),
        ],
        "stage3_bundle": [
            ("bosch-ir-temp", "Wärmebrücken-Check · Bosch UniversalTemp IR-Thermometer", "Vergleicht Wandmitte (z. B. 18 °C) direkt mit dem Rollladenkasten-Deckel (z. B. 11,5 °C).", None, "Bosch UniversalTemp Infrarot-Thermometer 0603683100"),
            ("tp357", "7-Tage-Nachweis · ThermoPro TP357 Bluetooth-Logger", "Lückenlose Temperatur- & Feuchtekurve für das Gespräch mit Vermieter oder Energieberater.", "B093PT1NL1", None),
        ],
        "faqs": [
            ("Warum bildet sich Schimmel genau oberhalb des Fensters am Rollladenkasten?", "Alte Aufsatz- und Einbaurollladenkästen unterbrechen das gedämmte Mauerwerk. Über den dünnen Revisionsdeckel kühlt die Innenwand dort im Winter oft auf 10 bis 13 Grad ab, sodass dort zuerst 80 Prozent Oberflächenfeuchte überschritten werden."),
            ("Darf ich die äußeren Schlitzöffnungen des Rollladenkastens ausschäumen?", "Auf keinen Fall! Der nasse Rollladenpanzer muss nach außen abtrocknen und frei laufen können. Gedämmt und luftdicht angeschlossen wird ausschließlich die dem Wohnraum zugewandte Innenseite des Kastens."),
        ],
        "sources": [
            ("Verbraucherzentrale Energieberatung — Wärmebrücken und Rollladenkästen dämmen", "https://www.verbraucherzentrale-energieberatung.de/"),
            ("Umweltbundesamt — Schimmelleitfaden & DIN 4108-2 Grundlagen", "https://www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/schimmel"),
            ("EcoBack Taupunkt- & Oberflächenfeuchte-Rechner", "/feuchte-entfeuchtung.html"),
        ],
    },
    {
        "slug": "luftentfeuchter-stromkosten-3-jahre-tco",
        "title": "Luftentfeuchter Stromkosten & 3-Jahres-Rechnung | EcoBack",
        "desc": "Was kostet ein Luftentfeuchter über 3 Jahre bei 37 ct/kWh? 136 W vs. 270 W vs. 440 W im kWh-Rechner inklusive Hygrostat-Taktung und Filterfolgekosten.",
        "h1": "Luftentfeuchter Stromkosten über 3 Jahre (TCO): Warum Watt allein ohne Liter/Tag täuscht",
        "lead": "Bei deutschen Haushaltsstrompreisen um 37 ct/kWh übersteigen die dreijährigen Stromkosten eines Luftentfeuchters oft seinen Kaufpreis. Entscheidend ist nicht die kleinste Wattzahl auf dem Karton, sondern Kilowattstunden pro real entzogenem Liter Wasser.",
        "diagram": "entfeuchter-tco-bauarten",
        "calc": {
            "id": "calc-3jahre-tco",
            "param": "geraeteklasse",
            "title": "Schnellrechnung (37 ct/kWh · 150 Tage × 6 Std./Jahr mit 75 % Hygrostat-Laufanteil)",
            "label": "Welche Leistungsaufnahme steht auf dem Typenschild?",
            "options": [
                ("sparsam_136w", "Effizienter 12L-DC-Kompressor (136 W, z. B. MeacoDry Arete Two 12L)", "3-Jahres-Strombedarf: ~275 kWh ≈ rund 102 Euro über 3 Jahre (ca. 34 Euro/Jahr) bei ~5,4 L/Tag Kapazität im 20-°C-Wohnraum."),
                ("standard_260w", "Standard-Kompressor 16–20L (250–270 W, z. B. Comfee MDDF-16 / Trotec TTK 32 E)", "3-Jahres-Strombedarf: ~547 kWh ≈ rund 202 Euro über 3 Jahre (ca. 67 Euro/Jahr) — rund 100 Euro Mehrverbrauch gegenüber der 136-W-Klasse bei gleicher Laufzeit."),
                ("adsorption_330w", "Adsorptionsentfeuchter Stufe 1 im kalten Keller (330 W, z. B. Meaco DD8L Junior)", "3-Jahres-Strombedarf: ~668 kWh ≈ rund 247 Euro über 3 Jahre — im 8-°C-Keller dennoch wirtschaftlich, weil er nicht vereist und viel früher abschaltet."),
            ],
        },
        "hero_offers": [
            ("pm-231-e", "Stufe 1 · Brennenstuhl PM 231 E Strommessgerät", "Echte kWh samt Hygrostat-Pausen direkt an deiner Steckdose erfassen.", "B007459MH6", None),
            ("meaco-two-12", "Niedrigste 20-°C-Stromlast · MeacoDry Arete Two 12L", "136 W bei 20 °C / 60 % rF · Smart-Humidity-Abschaltung spart Leerlauf-Watt.", "B0D2Q8DF1M", None),
            ("meaco-one-20", "Effizient für große Lasten · MeacoDry Arete One 20L", "216 W für 8,5 L/Tag bei 20 °C (~0,61 kWh je Liter Wasser).", "B093TK2M7F", None),
        ],
        "table_caption": "3-Jahres-Strombilanz bei 0,37 €/kWh (Referenz: 675 aktive Kompressorstunden pro Jahr)",
        "table_headers": ["Gerätebeispiel / Bauart", "Aufnahme", "kWh in 3 Jahren", "Stromkosten (3 Jahre @ 0,37 €)", "Spezifischer Aufwand (20 °C)"],
        "table_rows": [
            ["MeacoDry Arete Two 12L (Kompressor)", "136 W", "275 kWh", "rund 102 €", "~0,60 kWh pro Liter Wasser"],
            ["MeacoDry Arete One 20L (Kompressor)", "216 W", "437 kWh", "rund 162 €", "~0,61 kWh pro Liter Wasser"],
            ["Standard-16L-Kompressor (270 W)", "270 W", "547 kWh", "rund 202 €", "20-°C-Literwert meist unbelegt"],
            ["Trotec TTK 66 E (50-m²-Klasse)", "440 W", "891 kWh", "rund 330 €", "Kürzere Laufzeit dank hoher Leistung"],
            ["Mini-Peltier (25 W Dauerlauf 24/7!)", "25 W ohne Stopp", "328 kWh (bei 180 Tagen × 24h)", "rund 121 €", "> 3,0 kWh pro Liter Wasser!"],
        ],
        "sections": [
            ("1. Der größte Denkfehler: Dauer-Lüfterlauf nach Erreichen der Zielfeuchte", [
                "Manche älteren oder sehr einfachen Luftentfeuchter schalten am Hygrostat zwar den Kompressor ab, lassen den 30-Watt-Lüfter aber 24 Stunden am Tag weiterlaufen. Allein 30 Watt Dauerlüfter fressen in sechs Wintermonaten 130 kWh (knapp 50 Euro) für reine Luftumwälzung!",
                "Achte beim Kauf auf eine echte Intervall-Automatik (wie Meacos Smart-Humidity-Modus: Gerät schläft nach Erreichen des Zielwerts komplett und prüft nur einmal pro Stunde für wenige Minuten die Raumluft).",
            ]),
            ("2. Versteckte Folgekosten: Wann der HEPA-Filter Strom kostet", [
                "Kombigeräte mit optionalem H13-HEPA-Filter bieten echten Mehrwert für Allergiker. Ein dichter H13-Filter erhöht jedoch den Luftwiderstand: Beim reinen Wäschetrocknen verlängert ein zugesetzter HEPA-Filter die Laufzeit pro Waschladung.",
                "Praxis-Tipp zur TCO-Senkung: Im feuchten Wäschekeller ohne Allergiebedarf nur das auswaschbare Staubschutzsieb einsetzen — das spart drei HEPA-Filterpakete über drei Jahre und holt maximalen Luftstrom aus jedem Watt.",
            ]),
        ],
        "stage3_bundle": [
            ("tfa-305055", "Kontroll-Sensor · TFA Thermo-Hygrometer 30.5055.01", "Verhindert Übertrocknung auf 40 % rF — jedes unnötige Prozent unter 50 % kostet massiv Strom!", "B09T3K8HFN", None),
            ("tapo-p110", "Smart-Messsteckdose · TP-Link Tapo P110", "Tages- und Monatskurve des Entfeuchters bequem in der App ablesen (Auto-Restart beachten).", None, "TP-Link Tapo P110 WLAN Steckdose"),
        ],
        "faqs": [
            ("Auf welche Ziel-Luftfeuchtigkeit sollte ich den Hygrostat einstellen, um Strom zu sparen?", "Im Winter reichen in Wohnräumen 50 bis 55 Prozent relative Luftfeuchte völlig aus, im kühlen Keller oft 55 bis 60 Prozent. Wer 40 Prozent einstellt, zwingt den Kompressor in den Dauerlauf und verdoppelt schnell seine Stromrechnung."),
            ("Wo kann ich meine exakten Betriebsstunden und meinen eigenen Stromtarif durchrechnen?", "Nutze unseren interaktiven 3-Jahres-TCO-Rechner unter /feuchte-entfeuchtung.html — dort stellst du Tarif, Stunden, Tage und Kellertemperatur für alle 12 Modelle live ein."),
        ],
        "sources": [
            ("BDEW — Strompreisanalyse Haushalte Deutschland", "https://www.bdew.de/service/daten-und-grafiken/bdew-strompreisanalyse/"),
            ("EcoBack Interaktiver 3-Jahres-TCO-Rechner für 12 Modelle", "/feuchte-entfeuchtung.html"),
            ("Wäschetrockner oder Luftentfeuchter Kostenrechner", "/waeschetrockner-oder-luftentfeuchter.html"),
        ],
    },
    {
        "slug": "meaco-arete-hepa-filter-wechselintervall-kosten",
        "title": "Meaco Arete H13 HEPA-Filter: Größe, Wechsel & Wäsche | EcoBack",
        "desc": "MeacoDry Arete One & Two H13-HEPA-Filter richtig zuordnen: 10L/12L vs. 20L/25L Baugröße, 4-Monats-Intervall und warum im Wäschemodus das Staubsieb spart.",
        "h1": "MeacoDry Arete H13 HEPA-Filter: Richtige Größe (10/12L vs. 20/25L), Wechselintervall & Wäsche-Trick",
        "lead": "Der häufigste Zubehör-Fehlkauf bei der Meaco-Arete-Serie ist die Verwechslung der beiden Gehäusegrößen: Ein 10L/12L-Filter fällt im 20L/25L-Rahmen durch, und ein feucht gewordener HEPA-Filter darf niemals mit Wasser ausgewaschen werden.",
        "diagram": "entfeuchter-tco-bauarten",
        "calc": {
            "id": "calc-arete-filter",
            "param": "modell",
            "title": "Typenschild-Zuordnung für MeacoDry Arete Ersatzfilter",
            "label": "Welches Arete-Modell steht auf deinem Typenschild?",
            "options": [
                ("arete_10_12", "MeacoDry Arete One 10L / 12L ODER Arete Two 10L / 12L", "Passende Filtergröße: Kleines Format „Arete 10L / 12L H13 HEPA“ (oder Aktivkohle-Einsatz 10L/12L). One und Two nutzen in derselben Literklasse denselben Filterrahmen."),
                ("arete_20_25", "MeacoDry Arete One 20L / 25L ODER Arete Two 20L / 25L", "Passende Filtergröße: Großes Format „Arete 20L / 25L H13 HEPA“. Nicht kompatibel mit 10L/12L und nicht kompatibel mit älteren Meaco Low-Energy Platinum 12L/20L Modellen!"),
                ("nur_waesche_keller", "Ich nutze den Arete ausschließlich für Kellerfeuchte oder Wäsche (keine Luftreinigung nötig)", "Kein Nachkauf nötig: Belasse einfach den serienmäßigen, abwaschbaren Kunststoff-Staubvorfilter im Schieberahmen und sauge ihn alle 2 Wochen trocken ab — maximaler Luftstrom, null Filterkosten!"),
            ],
        },
        "hero_offers": [
            ("meaco-hepa-12l", "Original-Größe 10L/12L · Arete One & Two H13 HEPA (3er-Pack)", "Exakt für Arete One 10L/12L und Arete Two 10L/12L — Wechsel ca. alle 4 Monate im Kombi-Betrieb.", None, "MeacoDry Arete One Two 10L 12L H13 HEPA Filter 3er Pack"),
            ("meaco-hepa-20l", "Original-Größe 20L/25L · Arete One & Two H13 HEPA (3er-Pack)", "Größeres Rahmenmaß für Arete One 20L/25L und Arete Two 20L/25L.", None, "MeacoDry Arete One Two 20L 25L H13 HEPA Filter 3er Pack"),
            ("meaco-two-12", "Hauptgerät · MeacoDry Arete Two 12L", "Kombinierter Entfeuchter & Luftreiniger mit separatem AP-Luftreinigermodus.", "B0D2Q8DF1M", None),
        ],
        "table_caption": "Filter-Kompatibilität & Pflegeplan der MeacoDry-Arete-Baureihen",
        "table_headers": ["Gerätegruppe", "H13-HEPA-Format", "Vorfilter-Staubsieb", "Wechsel- & Pflegehinweis"],
        "table_rows": [
            ["Arete One 10L & 12L / Arete Two 10L & 12L", "Arete 10L/12L H13 HEPA", "Fest im Schieberahmen (trocken absaugen)", "HEPA ca. alle 4 Monate (wenn dunkelgrau); niemals nass abspülen!"],
            ["Arete One 20L & 25L / Arete Two 20L & 25L", "Arete 20L/25L H13 HEPA", "Fest im Schieberahmen (trocken absaugen)", "Größere Filterfläche; nicht mit 10L/12L oder Platinum verwechseln"],
            ["Ältere Meaco 12L / 20L Low Energy Platinum", "Eigenes trapezförmiges Platinum-Format", "Separates Gitter", "Arete-Filter passen hier mechanisch NICHT!"],
        ],
        "sections": [
            ("1. Warum ein verstaubtes Vorfiltersieb den Kompressor vereisen lässt", [
                "Vor dem optionalen H13-HEPA-Filter sitzt bei jedem Arete ein feinmaschiges Staubschutzsieb im seitlichen Schieberahmen. Beim Wäschetrocknen setzen sich dort schnell Textilflusen ab.",
                "Sinkt dadurch der Luftstrom, kühlt der Verdampfer im Geräteinneren zu stark ab, vereist unnötig früh und der Stromverbrauch pro Liter steigt. Sauge das Staubsieb im Wäschebetrieb alle zwei Wochen vorsichtig mit der Polsterdüse des Staubsaugers ab.",
            ]),
            ("2. H13-HEPA oder Aktivkohle — wann welcher Einsatz Sinn ergibt", [
                "Der weiße H13-HEPA-Filter hält Feinstaub, Pollen, Hausstaubmilben-Allergene und Schimmelsporen zurück (ideal im Schlafzimmer oder im reinen Luftreiniger-Modus im Frühling).",
                "Riecht das Gerät nach längerer Pause muffig, prüfe immer zuerst Tank, Schwimmer und ein trocken gelagertes Filtervlies — ein feucht gewordener, verschmutzter HEPA-Filter muss ersetzt statt gewaschen werden, da Wasser die feinen Fasern verklebt.",
            ]),
        ],
        "stage3_bundle": [
            ("tfa-305055", "Raumkontrolle · TFA Thermo-Hygrometer 30.5055.01", "Prüfen, ob im Frühling vom Entfeuchtungs- in den reinen AP-Luftreinigermodus gewechselt werden kann.", "B09T3K8HFN", None),
            ("meaco-kohle-12l", "Geruchs-Option · Meaco Arete Aktivkohlefilter 10L/12L", "Optionaler Kohlefilter-Einsatz anstelle des H13-HEPA gegen Küchengerüche (mindert keine Luftfeuchte).", None, "MeacoDry Arete Aktivkohlefilter 10L 12L"),
        ],
        "faqs": [
            ("Darf ich den weißen H13-HEPA-Filter des Meaco Arete unter fließendem Wasser auswaschen?", "Nein, auf keinen Fall. Das H13-Filtermedium ist nicht waschbar — Wasser zerstört die Faserstruktur und begünstigt Geruchs- und Keimbildung. Nur das Kunststoff-Staubgitter des Schieberahmens darf gereinigt und vollständig getrocknet wieder eingesetzt werden."),
            ("Wie erkenne ich ohne Stundenzähler, wann der H13-Filter gewechselt werden muss?", "Meaco gibt im regelmäßigen Kombi-Betrieb rund vier Monate als Richtwert an. Sichtkontrolle: Hat sich das ursprünglich reinweiße Vlies auf der Ansaugseite durchgehend dunkelgrau verfärbt, steht der Wechsel an."),
        ],
        "sources": [
            ("Meaco Deutschland — Arete Serie & Zubehörhinweise", "https://www.meaco.de/"),
            ("EcoBack Ersatzfilter- & Pflege-Übersicht", "/ersatzfilter.html"),
            ("MeacoDry Arete Two vs. Arete One Vergleich", "/guide/meacodry-arete-two-vs-arete-one-vergleich.html"),
        ],
    },
]


def render_vertical_guide(spec: dict[str, object]) -> tuple[str, str]:
    slug = str(spec["slug"])
    route = f"/guide/{slug}.html"
    canonical = f"{BASE}{route}"
    title = str(spec["title"])
    desc = str(spec["desc"])
    faqs: list[tuple[str, str]] = list(spec["faqs"])  # type: ignore[arg-type]
    diag_key = str(spec["diagram"])
    calc: dict[str, object] = dict(spec["calc"])  # type: ignore[arg-type]
    options: list[tuple[str, str, str]] = list(calc["options"])  # type: ignore[arg-type]

    select_opts = "".join(
        f'<option value="{escape(val)}">{escape(lbl)}</option>'
        for val, lbl, _ in options
    )
    answers_map = {val: ans for val, _, ans in options}
    default_ans = options[0][2]
    answers_json = json.dumps(answers_map, ensure_ascii=False).replace("</", "<\\/")

    hero_cards = "".join(
        f'<div class="eb-offer-card">'
        f'<div><strong>{escape(lbl)}</strong><p class="eb-offer-note">{escape(note)}</p></div>'
        f'<div>{amz_btn("Preis & Verfügbarkeit auf Amazon.de prüfen", pslug, slot="hero", asin=asin, query=qry)}'
        f"<small>Herstellerdaten &amp; Raumgrenzen vor Kauf abgleichen.</small></div>"
        f"</div>"
        for pslug, lbl, note, asin, qry in spec["hero_offers"]  # type: ignore[union-attr]
    )
    hero_html = (
        f'<!--EB_VERTICAL_HERO--><section class="eb-kurz-auswahl" aria-label="Geprüfte 3-Stufen-Auswahl">'
        f'<p class="eb-ad-kicker"><small>Anzeige · Affiliate-Links *</small></p>'
        f"<h2>Geprüfte Auswahl nach Temperatur &amp; Einsatzzweck</h2>"
        f'<div class="eb-offer-grid">{hero_cards}</div>'
        f"<p style=\"margin-top:10px;font-size:12px;color:#526977\">* Affiliate-Links zu Amazon.de: Für dich ändert sich der Preis nicht.</p>"
        f"</section><!--/EB_VERTICAL_HERO-->"
    )

    diag_html = diagram_figure_html(diag_key)

    t_headers = "".join(f'<th scope="col">{escape(str(h))}</th>' for h in spec["table_headers"])  # type: ignore[union-attr]
    t_rows = "".join(
        "<tr>" + "".join(
            (f'<th scope="row">{escape(str(cell))}</th>' if idx == 0 else f"<td>{escape(str(cell))}</td>")
            for idx, cell in enumerate(row)
        ) + "</tr>"
        for row in spec["table_rows"]  # type: ignore[union-attr]
    )

    body_sections = "".join(
        f"<h2>{escape(str(sh))}</h2>" + "".join(f"<p>{escape(str(p))}</p>" for p in paras)
        for sh, paras in spec["sections"]  # type: ignore[union-attr]
    )

    bundle_cards = "".join(
        f'<div class="eb-offer-card">'
        f'<div><strong>{escape(lbl)}</strong><p class="eb-offer-note">{escape(note)}</p></div>'
        f'<div>{amz_btn("Auf Amazon.de prüfen", pslug, slot="inline", asin=asin, query=qry)}</div>'
        f"</div>"
        for pslug, lbl, note, asin, qry in spec["stage3_bundle"]  # type: ignore[union-attr]
    )
    bundle_html = (
        f'<!--EB_VERTICAL_BUNDLE--><section class="eb-inline-box" aria-label="Mess- und Pflege-Ergänzung">'
        f'<p class="eb-ad-kicker"><small>Anzeige · Affiliate-Links *</small></p>'
        f"<h2>Mess-Pflicht &amp; Zubehör gegen Fehlkäufe</h2>"
        f'<div class="eb-offer-grid">{bundle_cards}</div>'
        f"</section><!--/EB_VERTICAL_BUNDLE-->"
    )

    faq_html = "".join(
        f'<details class="eb-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faqs
    )
    sources_li = "".join(
        f'<li><a href="{escape(str(u))}">{escape(str(lbl))}</a></li>'
        for lbl, u in spec["sources"]  # type: ignore[union-attr]
    )

    graph_nodes: list[dict[str, object]] = [
        {
            "@type": "BreadcrumbList",
            "@id": canonical + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "EcoBack", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Feuchte & Entfeuchtung", "item": BASE + "/feuchte-entfeuchtung.html"},
                {"@type": "ListItem", "position": 3, "name": str(spec["h1"]), "item": canonical},
            ],
        },
        {
            "@type": "Article",
            "@id": canonical + "#article",
            "headline": str(spec["h1"]),
            "description": desc,
            "url": canonical,
            "inLanguage": "de-DE",
            "datePublished": PUBLISHED_DATE,
            "dateModified": PUBLISHED_DATE,
            "author": {"@type": "Organization", "name": "EcoBack Redaktion", "url": BASE + "/ueber-uns.html"},
            "publisher": {"@type": "Organization", "name": "EcoBack", "url": BASE + "/", "sameAs": [CHANNEL]},
        },
        {
            "@type": "FAQPage",
            "@id": canonical + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
        diagram_image_object(diag_key),
    ]
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph_nodes}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    calc_id = escape(str(calc["id"]))
    calc_param = escape(str(calc["param"]))

    html = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc, quote=True)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="text/markdown" href="{BASE}/guide/{escape(slug)}.md">
<link rel="alternate" hreflang="de" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(desc, quote=True)}">
<meta property="og:url" content="{canonical}">
<script type="application/ld+json">{ld_json}</script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; color: #1a2733; line-height: 1.65; background: #f7fafc; }}
  .wrap {{ max-width: 780px; margin: 0 auto; padding: 0 20px; }}
  header.g-hero {{ background: linear-gradient(135deg, #064e3b, #0f4c81); color: #fff; padding: 36px 0 30px; }}
  header.g-hero a {{ color: rgba(255,255,255,.9); font-size: 14px; text-decoration: none; }}
  header.g-hero h1 {{ font-size: clamp(24px, 4vw, 34px); line-height: 1.2; margin: 12px 0 10px; }}
  header.g-hero p {{ color: rgba(255,255,255,.92); font-size: 16.5px; }}
  article {{ padding: 30px 0 36px; }}
  article h2 {{ font-size: 21px; margin: 28px 0 10px; color: #0f2937; }}
  article p {{ margin-bottom: 14px; color: #26333d; }}
  article ul {{ margin: 0 0 16px 22px; }}
  article li {{ margin-bottom: 7px; }}
  a {{ color: #0b5d8a; }}
  .table-wrap {{ overflow-x: auto; margin: 12px 0 20px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14.5px; background: #fff; }}
  caption {{ text-align: left; font-weight: 700; padding: 8px 0; color: #0f2937; }}
  th, td {{ border: 1px solid #d7e2ea; padding: 10px 12px; text-align: left; vertical-align: top; }}
  thead th {{ background: #eaf2f7; font-weight: 700; }}
  .eb-calc-box {{ background: #ecfdf5; border: 1.5px solid #6ee7b7; border-radius: 12px; padding: 18px; margin: 18px 0 22px; }}
  .eb-calc-box h2 {{ margin-top: 0; font-size: 19px; color: #064e3b; }}
  .eb-calc-box label {{ display: block; font-weight: 700; font-size: 14px; margin-bottom: 8px; }}
  .eb-calc-box select {{ width: 100%; min-height: 44px; padding: 10px 12px; font: inherit; border: 1px solid #059669; border-radius: 8px; background: #fff; color: #1a2733; }}
  .eb-calc-out {{ margin-top: 12px; padding: 13px 14px; background: #fff; border-left: 4px solid #059669; border-radius: 8px; font-weight: 600; }}
  .eb-calc-actions {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 10px; }}
  .eb-share-btn {{ min-height: 44px; padding: 7px 14px; border: 1px solid #065f46; border-radius: 7px; background: #fff; color: #065f46; font: inherit; font-size: 13.5px; font-weight: 700; cursor: pointer; }}
  .eb-kurz-auswahl, .eb-inline-box {{ margin: 20px 0; padding: 16px; background: #fff; border: 1px solid #cbdbe5; border-radius: 12px; }}
  .eb-kurz-auswahl h2, .eb-inline-box h2 {{ margin-top: 4px; }}
  .eb-ad-kicker {{ margin-bottom: 6px; color: #526977; }}
  .eb-offer-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 12px; margin-top: 10px; }}
  .eb-offer-card {{ padding: 14px; border: 1px solid #d5e3ec; border-radius: 10px; background: #f9fcfe; display: flex; flex-direction: column; justify-content: space-between; }}
  .eb-offer-note {{ font-size: 13.5px; margin: 6px 0 10px; color: #38505e; }}
  .eb-offer-btn {{ display: inline-flex; align-items: center; justify-content: center; min-height: 44px; padding: 8px 12px; background: #065f46; color: #fff !important; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none; text-align: center; }}
  .eb-offer-card small {{ display: block; margin-top: 8px; font-size: 11.5px; color: #566d7a; line-height: 1.4; }}
  .eb-faq-item {{ background: #fff; border: 1px solid #d7e2ea; border-radius: 9px; padding: 12px 14px; margin-bottom: 10px; }}
  .eb-faq-item summary {{ font-weight: 700; cursor: pointer; }}
  .eb-faq-item p {{ margin: 10px 0 0; }}
  footer.g-foot {{ background: #0f2937; color: #cbd5e1; padding: 26px 0; font-size: 13.5px; margin-top: 24px; }}
  footer.g-foot a {{ color: #93c5fd; text-decoration: none; }}
</style>
</head>
<body>
<header class="g-hero">
  <div class="wrap">
    <nav aria-label="Breadcrumb"><p><a href="/">EcoBack</a> › <a href="/feuchte-entfeuchtung.html">Feuchte &amp; Entfeuchtung</a> › <span>{escape(str(spec["h1"]))}</span></p></nav>
    <h1>{escape(str(spec["h1"]))}</h1>
    <p>{escape(str(spec["lead"]))}</p>
    <p style="margin-top:10px;font-size:13px;opacity:.9">Werbung · Produktlinks zu Amazon.de sind Affiliate-Links (*). Keine eigenen Labortests · Stand: <time datetime="{PUBLISHED_DATE}">16.12.2026</time></p>
  </div>
</header>
<main class="wrap">
  <article>
    <section class="eb-calc-box" id="{calc_id}" data-prefill-param="{calc_param}">
      <h2>{escape(str(calc["title"]))}</h2>
      <form data-stateful-calc>
        <label for="{calc_id}-sel">{escape(str(calc["label"]))}</label>
        <select id="{calc_id}-sel" name="{calc_param}">{select_opts}</select>
      </form>
      <div class="eb-calc-out" role="status" aria-live="polite" data-calc-verdict>{escape(default_ans)}</div>
      <div class="eb-calc-actions">
        <button type="button" class="eb-share-btn" data-copy-calc-link>Ergebnis-Link kopieren</button>
        <a href="/feuchte-entfeuchtung.html" style="font-size:13.5px;font-weight:700">→ Zum 12-Modelle-3-Jahres-TCO-Rechner</a>
        <span data-copy-status role="status" style="font-size:13px;color:#065f46"></span>
      </div>
    </section>

    {hero_html}
    {diag_html}

    <h2>Direktvergleich &amp; Herstellerdaten</h2>
    <div class="table-wrap">
      <table>
        <caption>{escape(str(spec["table_caption"]))}</caption>
        <thead><tr>{t_headers}</tr></thead>
        <tbody>{t_rows}</tbody>
      </table>
    </div>

    {body_sections}
    {bundle_html}

    <h2 id="haeufige-fragen">Häufige Fragen</h2>
    {faq_html}

    <h2>Quellen &amp; weiterführende Feuchte-Werkzeuge</h2>
    <ul>
      {sources_li}
      <li><a href="/feuchte-entfeuchtung.html">Interaktiver Feuchte-, Taupunkt- &amp; 3-Jahres-TCO-Rechner (alle 12 Modelle)</a></li>
      <li><a href="/guide/luftentfeuchter-keller.html">Luftentfeuchter für kalte Keller (10 °C vs. 20 °C &amp; Kondensatablauf)</a></li>
      <li><a href="/waeschetrockner-oder-luftentfeuchter.html">Wäsche trocknen: Luftentfeuchter gegen Wärmepumpentrockner Rechner</a></li>
    </ul>
  </article>
</main>
<footer class="g-foot">
  <div class="wrap">
    <p>* Als Amazon-Partner verdient EcoBack an qualifizierten Käufen. Für dich ändert sich der Preis nicht.</p>
    <p style="margin-top:8px"><a href="/">Startseite</a> · <a href="/feuchte-entfeuchtung.html">Feuchte &amp; TCO-Rechner</a> · <a href="/tools.html">Alle Rechner</a> · <a href="/wie-wir-empfehlen.html">Methodik</a> · <a href="{CHANNEL}" rel="noopener">YouTube (@ecobackde)</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/impressum.html">Impressum</a></p>
  </div>
</footer>
<script>
(function(){{
  var answers = {answers_json};
  var box = document.getElementById("{calc_id}");
  if (!box) return;
  var param = box.getAttribute("data-prefill-param");
  var sel = box.querySelector("select");
  var out = box.querySelector("[data-calc-verdict]");
  var btn = box.querySelector("[data-copy-calc-link]");
  var st = box.querySelector("[data-copy-status]");
  function apply(val, pushUrl) {{
    if (!answers[val]) return;
    sel.value = val;
    out.textContent = answers[val];
    if (pushUrl && window.history && history.replaceState) {{
      var u = new URL(window.location.href);
      u.searchParams.set(param, val);
      history.replaceState(null, "", u.pathname + u.search + u.hash);
    }}
  }}
  var initVal = new URLSearchParams(window.location.search).get(param);
  if (initVal && answers[initVal]) apply(initVal, false);
  sel.addEventListener("change", function() {{ apply(sel.value, true); }});
  if (btn) {{
    btn.addEventListener("click", function() {{
      var u = new URL(window.location.href);
      u.searchParams.set(param, sel.value);
      var shareText = out.textContent + " — Prüflink: " + u.toString();
      if (navigator.clipboard && navigator.clipboard.writeText) {{
        navigator.clipboard.writeText(shareText).then(function() {{
          st.textContent = "Prüfergebnis + Direktlink kopiert!";
        }}, function() {{ st.textContent = u.toString(); }});
      }} else {{
        st.textContent = u.toString();
      }}
    }});
  }}
}})();
</script>
</body>
</html>
"""
    md = to_markdown(html, route, "de")
    if re.search(r"https?://(?:www\.)?amazon\.|tag=getecoback-21", md, re.I):
        raise ValueError(f"Merchant link leaked into {route} markdown")
    return html, md


def render_flagship_workbench(matrix: dict[str, object]) -> tuple[str, str]:
    route = "/feuchte-entfeuchtung.html"
    canonical = f"{BASE}{route}"
    title = "Feuchte-Diagnose, Taupunkt & Entfeuchter 3-Jahres-TCO | EcoBack"
    desc = "Taupunkt und Schimmelrisiko nach DIN 4108-2 berechnen, 12 Luftentfeuchter bei 10 °C vs. 20 °C sowie Strom- und HEPA-Filterkosten über 3 Jahre vergleichen."
    h1 = "Feuchte-, Taupunkt- & Luftentfeuchter-3-Jahres-TCO-Diagnose (DACH)"
    models: list[dict[str, object]] = list(matrix["models"])  # type: ignore[arg-type]

    faqs = [
        (
            "Ab welcher Oberflächentemperatur droht Schimmel am Fenster oder an der Außenwand?",
            "Nach DIN 4108-2 beginnt kritisches Schimmelpilzwachstum bereits ab 80 Prozent relativer Luftfeuchte direkt an der Bauteiloberfläche — nicht erst bei sichtbarem Tropfwasser (100 Prozent Taupunkt). Bei 20 Grad Raumtemperatur und 50 Prozent Luftfeuchte liegt diese 80-Prozent-Schwelle bei 12,6 Grad Oberflächentemperatur.",
        ),
        (
            "Warum unterscheiden sich 30-°C-Kartonwerte und echte 10-°C-Kellerwerte so stark?",
            "Kalte Luft speichert physikalisch viel weniger Wasserdampf, und unter 12 Grad vereist der Verdampfer klassischer Kompressor-Luftentfeuchter regelmäßig. Ein Gerät der 12-Liter-Klasse entzieht bei 10 Grad und 60 Prozent Luftfeuchte oft nur rund 2 Liter pro Tag, während ein Adsorptionsentfeuchter ohne Kompressor konstant weiterarbeitet.",
        ),
        (
            "Warum sind 25-Watt-Mini-Peltier-Entfeuchter für Wäsche und Wohnräume ungeeignet?",
            "Eine einzige Waschmaschinenladung gibt rund 2,0 bis 2,5 Liter Wasser an den Raum ab. Thermoelektrische Mini-Peltier-Geräte schaffen bei Wohnraumtemperatur meist weniger als 0,25 Liter pro 24 Stunden und verbrauchen im Dauerlauf pro Liter Wasser mehr Strom als ein geregelter Kompressor-Entfeuchter.",
        ),
    ]

    # Static fallback rows (rendered even without JavaScript!)
    static_rows = []
    for m in models:
        mid = str(m["id"])
        mname = str(m["name"])
        tech_lbl = "Adsorption · ab 1 °C" if m["tech"] == "adsorption" else f"Kompressor · ab {m['min_recommended_temp_c']} °C"
        l20 = f"{str(m['l_24h_20c_60rh']).replace('.', ',')} L/24h (20 °C)" if m["l_24h_20c_60rh"] else f"nicht belegt (Karton: {int(float(str(m['nominal_l_24h_30c_80rh'])))} L @ 30 °C)"
        l10 = f"{str(m['l_24h_10c_60rh']).replace('.', ',')} L/24h (10 °C)" if m["l_24h_10c_60rh"] else "nicht belegt"
        watts = int(m["watts_20c_60rh"])  # type: ignore[arg-type]
        kwh_3y = round((watts * 0.72 / 1000.0) * 6 * 150 * 3)
        eur_3y = round(kwh_3y * 0.37)
        btn = amz_btn("Verfügbarkeit auf Amazon.de", mid, slot="calc", asin=m.get("asin"), query=m.get("query"), cls="fw-amz-btn")  # type: ignore[arg-type]
        static_rows.append(
            f"<tr>"
            f"<td><strong>{escape(mname)}</strong><br><small>{escape(tech_lbl)} · Tank {str(m['tank_l']).replace('.', ',')} L</small></td>"
            f"<td>{escape(l20)}<br><small>10 °C: {escape(l10)}</small></td>"
            f"<td>{watts} W</td>"
            f"<td><strong>rund {eur_3y} € Strom</strong><br><small>{kwh_3y} kWh / 3 J. (@ 0,37 €)</small></td>"
            f"<td>{escape(str(m['ideal_use']))}</td>"
            f"<td>{btn}</td>"
            f"</tr>"
        )
    static_tbody = "".join(static_rows)

    pk_cards = "".join(
        f'<a class="fw-pk-card" href="/guide/{escape(str(g["slug"]))}.html">'
        f'<strong>{escape(str(g["h1"]))}</strong>'
        f'<span>{escape(str(g["desc"]))}</span>'
        f"</a>"
        for g in VERTICAL_GUIDES
    )

    faq_html = "".join(
        f'<details class="eb-faq-item" style="background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:13px 15px;margin-bottom:10px">'
        f'<summary style="font-weight:700;cursor:pointer">{escape(q)}</summary>'
        f'<p style="margin:10px 0 0;color:#334155">{escape(a)}</p></details>'
        for q, a in faqs
    )

    models_json = json.dumps(models, ensure_ascii=False).replace("</", "<\\/")
    diag_tco = diagram_figure_html("entfeuchter-tco-bauarten")
    diag_fg = diagram_figure_html("fenstergummi-taupunkt")

    graph_nodes: list[dict[str, object]] = [
        {
            "@type": "BreadcrumbList",
            "@id": canonical + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "EcoBack", "item": BASE + "/"},
                {"@type": "ListItem", "position": 2, "name": "Feuchte, Taupunkt & 3-Jahres-TCO", "item": canonical},
            ],
        },
        {
            "@type": "WebApplication",
            "@id": canonical + "#webapp",
            "name": h1,
            "url": canonical,
            "applicationCategory": "UtilitiesApplication",
            "operatingSystem": "All",
            "inLanguage": "de-DE",
            "description": desc,
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
            "publisher": {"@type": "Organization", "name": "EcoBack", "url": BASE + "/", "sameAs": [CHANNEL]},
        },
        {
            "@type": "FAQPage",
            "@id": canonical + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
        diagram_image_object("entfeuchter-tco-bauarten"),
        diagram_image_object("fenstergummi-taupunkt"),
    ]
    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph_nodes}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    html = f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc, quote=True)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="text/markdown" href="{BASE}/feuchte-entfeuchtung.md">
<link rel="alternate" hreflang="de" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(desc, quote=True)}">
<meta property="og:url" content="{canonical}">
<link rel="stylesheet" href="/assets/feuchte-workbench.css">
<script type="application/ld+json">{ld_json}</script>
</head>
<body style="margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f8fafc;color:#0f172a;line-height:1.6">
<header class="fw-hero">
  <div class="fw-wrap">
    <nav aria-label="Breadcrumb" style="margin-bottom:10px;font-size:13.5px"><a href="/" style="color:#a7f3d0;text-decoration:none">EcoBack</a> › <span>Feuchte, Taupunkt &amp; 3-Jahres-TCO</span></nav>
    <span class="fw-eyebrow">DACH Spezial-Diagnose · DIN 4108-2 · 10 °C vs. 20 °C Herstellerdaten · 0 Cookies</span>
    <h1>{escape(h1)}</h1>
    <p>Prüfe zuerst Taupunkt, 80-%-Schimmelschwelle und Lüftungswirkung für dein Zimmer oder deinen Keller — und vergleiche anschließend 12 dokumentierte Luftentfeuchter nach echter Entzugsleistung und 3-Jahres-Stromkosten statt nach 30-°C-Kartonwerten.</p>
    <p style="margin-top:10px;font-size:12.8px;opacity:.88">Werbung · Produktlinks zu Amazon.de sind Affiliate-Links (*). Für dich bleibt der Preis gleich · Stand: <time datetime="{PUBLISHED_DATE}">16.12.2026</time></p>
  </div>
</header>

<main class="fw-wrap" id="feuchte-workbench-app" style="padding-top:10px;padding-bottom:36px">
  <div class="fw-grid-2">
    <section class="fw-panel" aria-labelledby="fw-dew-h">
      <h2 id="fw-dew-h">1. Magnus-Taupunkt &amp; DIN-4108-2-Schimmelcheck</h2>
      <p class="fw-panel-sub">Gib deine Messwerte vom Hygrometer und der kältesten Stelle (Fenstergummi, Laibung oder Kellerwand) ein.</p>
      <div class="fw-fields">
        <div class="fw-field"><label for="fw-room-t">Raumtemperatur (°C)</label><input id="fw-room-t" type="number" step="0.5" min="-5" max="40" value="20"></div>
        <div class="fw-field"><label for="fw-room-rh">Raumluftfeuchte (% rF)</label><input id="fw-room-rh" type="number" step="1" min="10" max="99" value="62"></div>
        <div class="fw-field"><label for="fw-surf-t">Fenstergummi / Wand (°C)</label><input id="fw-surf-t" type="number" step="0.5" min="-10" max="35" value="11.5"></div>
        <div class="fw-field"><label for="fw-out-t">Außentemperatur (°C)</label><input id="fw-out-t" type="number" step="0.5" min="-25" max="40" value="5"></div>
        <div class="fw-field"><label for="fw-out-rh">Außenfeuchte (% rF)</label><input id="fw-out-rh" type="number" step="1" min="10" max="100" value="82"></div>
      </div>
      <div class="fw-kpis">
        <div class="fw-kpi"><span>Taupunkt innen (100 %)</span><strong id="fw-kpi-dp">12,5 °C</strong></div>
        <div class="fw-kpi"><span>80-%-Schimmelgrenze</span><strong id="fw-kpi-t80">16,1 °C</strong></div>
        <div class="fw-kpi"><span>Feuchte an Oberfläche</span><strong id="fw-kpi-srh">100 % rF</strong></div>
        <div class="fw-kpi"><span>Taupunkt außen</span><strong id="fw-kpi-outdp">2,1 °C</strong></div>
      </div>
      <div class="fw-verdict" id="fw-dew-verdict" data-risk="high" role="status" aria-live="polite">
        <p id="fw-dew-text" style="margin:0;font-size:14.2px;font-weight:600">Bei 20 °C / 62 % rF liegt der Taupunkt bei 12,5 °C und die 80-%-Schimmelschwelle bei 16,1 °C. An einer 11,5 °C kalten Fensterfuge fällt flüssiges Kondenswasser aus — Stoßlüften bei 5 °C Außenluft trocknet den Raum effektiv.</p>
      </div>
    </section>

    <section class="fw-panel" aria-labelledby="fw-tco-h">
      <h2 id="fw-tco-h">2. Bauart- &amp; 3-Jahres-Stromkosten-Konfigurator</h2>
      <p class="fw-panel-sub">Wähle deine Temperaturzone und deinen Arbeitspreis (BDEW-Referenz 2026: 0,37 €/kWh) — die Tabelle unten sortiert sich sofort um.</p>
      <div class="fw-fields">
        <div class="fw-field" style="grid-column:1/-1">
          <label for="fw-zone">Einsatzort &amp; Raumtemperatur</label>
          <select id="fw-zone">
            <option value="wohnraum">Wohnraum / Schlafzimmer ab 16 °C</option>
            <option value="waesche">Wäsche trocknen in der Wohnung (18–21 °C)</option>
            <option value="uebergang">Kühler Waschkeller / Treppenhaus (12–15 °C)</option>
            <option value="keller_kalt">Unbeheizter Altbaukeller / Garage unter 12 °C</option>
          </select>
        </div>
        <div class="fw-field"><label for="fw-tariff">Strompreis (€/kWh)</label><input id="fw-tariff" type="number" step="0.01" min="0.10" max="1.20" value="0.37"></div>
        <div class="fw-field"><label for="fw-hours">Stunden pro Tag</label><input id="fw-hours" type="number" step="0.5" min="1" max="24" value="6"></div>
        <div class="fw-field"><label for="fw-days">Tage pro Jahr</label><input id="fw-days" type="number" step="10" min="20" max="365" value="150"></div>
      </div>
      <label class="fw-check-row" for="fw-hepa">
        <input id="fw-hepa" type="checkbox">
        <span>H13-HEPA-Luftreinigerfilter ganzjährig mitnutzen (statt reinem Staubsieb-Modus)</span>
      </label>
      <div class="fw-verdict" role="status" aria-live="polite">
        <p id="fw-tco-summary" style="margin:0;font-size:14.2px;font-weight:600">Ergebnis ab 15 °C Raumtemperatur: Sparsame Kompressoren mit dokumentiertem 20-°C-Prüfpunkt (MeacoDry Arete Two 12L, 136 W) halbieren die 3-Jahres-Stromkosten gegenüber Adsorptionsgeräten.</p>
      </div>
      <div class="fw-actions">
        <button type="button" class="fw-btn-share" id="fw-copy-link">Diagnose-Link mit meinen Werten kopieren</button>
        <span id="fw-copy-status" role="status" style="font-size:13px;font-weight:700;color:#065f46"></span>
      </div>
    </section>
  </div>

  <!--EB_WORKBENCH_MATRIX-->
  <section aria-labelledby="fw-matrix-h">
    <p style="margin:10px 0 4px;color:#475569"><small>Anzeige · Affiliate-Links zu Amazon.de *</small></p>
    <h2 id="fw-matrix-h" style="font-size:22px;margin:0 0 6px">12 geprüfte Luftentfeuchter nach Realentzug &amp; 3-Jahres-Strombedarf</h2>
    <p style="margin:0 0 10px;color:#475569;font-size:14.5px">Wo Hersteller keinen 10-°C- oder 20-°C-Prüfpunkt veröffentlichen, bleibt das Feld ehrlich als „nicht belegt“ markiert — kein Schätzen aus 30-°C-Prospektwerten.</p>
    <div class="fw-table-wrap">
      <table class="fw-table">
        <caption>Modellvergleich für Deutschland, Österreich &amp; Schweiz (sortiert nach deiner gewählten Temperaturzone)</caption>
        <thead>
          <tr>
            <th scope="col">Modell &amp; Bauart</th>
            <th scope="col">Belegter Entzug (60 % rF)</th>
            <th scope="col">Aufnahme</th>
            <th scope="col">3-Jahres-Strom (Schätzung)</th>
            <th scope="col">Aufwand / Einsatz</th>
            <th scope="col">Angebot prüfen *</th>
          </tr>
        </thead>
        <tbody id="fw-tco-tbody">
          {static_tbody}
        </tbody>
      </table>
    </div>
  </section>
  <!--/EB_WORKBENCH_MATRIX-->

  {diag_tco}

  <!--EB_WORKBENCH_3STAGE-->
  <section id="drei-stufen-set" aria-labelledby="fw-stage-h" style="margin-top:28px">
    <p style="margin:0 0 4px;color:#475569"><small>Anzeige · Affiliate-Links zu Amazon.de *</small></p>
    <h2 id="fw-stage-h" style="font-size:22px;margin:0 0 6px">Das 3-Stufen-Praxis-Set gegen Fehlkäufe &amp; Rücksendungen</h2>
    <p style="margin:0 0 12px;color:#475569;font-size:14.5px">90 % aller Entfeuchter-Fehlkäufe entstehen, weil ohne Hygrometer-Messung die falsche Geräteklasse (Mini-Peltier, vereisender Kompressor im 9-°C-Keller oder fehlender Ablaufschlauch) bestellt wird.</p>
    <div class="fw-stage-grid">
      <article class="fw-stage-card">
        <div>
          <span class="fw-stage-step">Stufe 1 · Mess-Pflicht vor Gerätekauf</span>
          <h3>Raumfeuchte &amp; Kälteecke 3 Tage messen</h3>
          <p>Stelle ein Min/Max-Hygrometer nahe der kältesten Außenwand (nicht auf die Heizung!) auf. Bleibt der Wert mit Stoßlüften unter 55 % rF, sparst du dir den Entfeuchter komplett.</p>
        </div>
        <div class="fw-cta-stack">
          {amz_btn("TFA 30.5055.01 Min/Max auf Amazon.de", "tfa-305055", slot="card", asin="B09T3K8HFN", cls="fw-amz-btn")}
          {amz_btn("ThermoPro TP357 Bluetooth-Logger", "tp357", slot="card", asin="B093PT1NL1", cls="fw-amz-btn fw-amz-btn-sec")}
        </div>
      </article>

      <article class="fw-stage-card">
        <div>
          <span class="fw-stage-step">Stufe 2 · Passendes Hauptgerät nach °C</span>
          <h3>Ab 15 °C Kompressor · Unter 12 °C Adsorption</h3>
          <p>Für Wohnraum &amp; Wäsche ab 15 °C liefert der 136-W-Kompressor den günstigsten Literpreis. Im ungeheizten Keller unter 12 °C verhindert Adsorption Abtaupausen. Für reines Scheiben-Schwitzwasser morgens reicht oft der Akku-Fenstersauger.</p>
        </div>
        <div class="fw-cta-stack">
          {amz_btn("Ab 15 °C: MeacoDry Arete Two 12L", "meaco-two-12", slot="card", asin="B0D2Q8DF1M", cls="fw-amz-btn")}
          {amz_btn("Keller < 12 °C: Meaco DD8L Junior", "dd8l-junior", slot="card", asin="B085D9N28F", cls="fw-amz-btn fw-amz-btn-sec")}
        </div>
      </article>

      <article class="fw-stage-card">
        <div>
          <span class="fw-stage-step">Stufe 3 · Dauerablauf, Scheibe &amp; Stromkontrolle</span>
          <h3>Tank-Stopps und versteckte Watt vermeiden</h3>
          <p>Mit Kondensatschlauch zum Bodenablauf läuft der Kellerbetrieb ohne tägliches Eimertragen. Morgendliches Fensterschwitzwasser zieht der GlassVAC in 60 Sek. flüssig ab.</p>
        </div>
        <div class="fw-cta-stack">
          {amz_btn("Bosch GlassVAC Set (133 & 266 mm)", "bosch-glassvac-set", slot="card", asin="B079GW7H9V", cls="fw-amz-btn")}
          {amz_btn("Brennenstuhl PM 231 E Strommesser", "pm-231-e", slot="card", asin="B007459MH6", cls="fw-amz-btn fw-amz-btn-sec")}
        </div>
      </article>
    </div>
  </section>
  <!--/EB_WORKBENCH_3STAGE-->

  {diag_fg}

  <section id="modell-duelle" aria-labelledby="fw-pk-h" style="margin-top:28px">
    <h2 id="fw-pk-h" style="font-size:22px;margin:0 0 6px">Vertiefte Modell-Duelle (A vs. B), Faktenchecks &amp; Praxisleitfäden</h2>
    <p style="margin:0 0 12px;color:#475569;font-size:14.5px">Alle 10 Spezialanalysen unserer DACH-Feuchteredaktion — inklusive exakter Teilenummern, DIN-4108-2-Tabellen und ohne erfundene Testnoten:</p>
    <div class="fw-pk-grid">
      {pk_cards}
    </div>
  </section>

  <section aria-labelledby="fw-faq-h" style="margin-top:24px">
    <h2 id="fw-faq-h" style="font-size:21px;margin:0 0 12px">Häufige Fragen zu Taupunkt, DIN 4108-2 &amp; 3-Jahres-Kosten</h2>
    {faq_html}
  </section>
</main>

<footer style="background:#0f172a;color:#cbd5e1;padding:26px 0;font-size:13.5px">
  <div class="fw-wrap">
    <p>* Als Amazon-Partner verdient EcoBack an qualifizierten Käufen. Für dich ändert sich der Preis nicht.</p>
    <p style="margin-top:8px"><a href="/" style="color:#93c5fd">Startseite</a> · <a href="/guide/luftentfeuchter-keller.html" style="color:#93c5fd">Keller-Entfeuchter</a> · <a href="/waeschetrockner-oder-luftentfeuchter.html" style="color:#93c5fd">Wäsche-Rechner</a> · <a href="/widgets.html" style="color:#93c5fd">Kostenlose Rechner-Widgets</a> · <a href="{CHANNEL}" rel="noopener" style="color:#93c5fd">YouTube (@ecobackde)</a> · <a href="/datenschutz.html" style="color:#93c5fd">Datenschutz</a> · <a href="/impressum.html" style="color:#93c5fd">Impressum</a></p>
  </div>
</footer>
<script id="fw-models-data" type="application/json">{models_json}</script>
<script defer src="/assets/feuchte-workbench.js"></script>
</body>
</html>
"""
    md = to_markdown(html, route, "de")
    if re.search(r"https?://(?:www\.)?amazon\.|tag=getecoback-21", md, re.I):
        raise ValueError("Merchant link leaked into /feuchte-entfeuchtung.md")
    return html, md


def build_all(root: Path = ROOT) -> dict[str, object]:
    matrix = json.loads((root / "data/dehum-tco-matrix-de.json").read_text(encoding="utf-8"))
    site_dir = root / "site"
    guide_dir = site_dir / "guide"
    guide_dir.mkdir(parents=True, exist_ok=True)

    wb_html, wb_md = render_flagship_workbench(matrix)
    (site_dir / "feuchte-entfeuchtung.html").write_text(wb_html, encoding="utf-8")
    (site_dir / "feuchte-entfeuchtung.md").write_text(wb_md, encoding="utf-8")

    built_guides: list[str] = []
    for spec in VERTICAL_GUIDES:
        slug = str(spec["slug"])
        g_html, g_md = render_vertical_guide(spec)
        (guide_dir / f"{slug}.html").write_text(g_html, encoding="utf-8")
        (guide_dir / f"{slug}.md").write_text(g_md, encoding="utf-8")
        built_guides.append(slug)

    return {
        "workbench": "/feuchte-entfeuchtung.html",
        "vertical_guides_built": len(built_guides),
        "slugs": built_guides,
    }


def selftest() -> None:
    matrix = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    assert len(matrix["models"]) == 12
    forbidden_price_re = re.compile(r"(?:\bab|\bca\.|Preis:|UVP:?)\s*\d[\d.,]*(?:\s*[–-]\s*\d[\d.,]*)?\s*(?:€|&euro;|EUR)\b", re.I)

    wb_h, wb_m = render_flagship_workbench(matrix)
    assert len("Feuchte-Diagnose, Taupunkt & Entfeuchter 3-Jahres-TCO | EcoBack") <= 70
    assert "Testsieger" not in wb_h and "Bester" not in wb_h
    assert not forbidden_price_re.search(wb_h), "Forbidden offer-price pattern in workbench"
    assert "amazon." not in wb_m

    seen_slugs = set()
    for spec in VERTICAL_GUIDES:
        slug = str(spec["slug"])
        assert slug not in seen_slugs, slug
        seen_slugs.add(slug)
        title = str(spec["title"])
        desc = str(spec["desc"])
        assert len(title) <= 70, f"{slug} title too long ({len(title)}): {title}"
        assert 120 <= len(desc) <= 162, f"{slug} desc len {len(desc)}: {desc}"
        gh, gm = render_vertical_guide(spec)
        assert "Testsieger" not in gh and "Bester" not in gh, slug
        assert not forbidden_price_re.search(gh), f"Forbidden offer-price pattern in {slug}"
        assert "amazon." not in gm, slug


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args()
    selftest()
    if not args.selftest:
        print(json.dumps(build_all(args.root), ensure_ascii=False))
