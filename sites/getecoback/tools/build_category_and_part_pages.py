#!/usr/bin/env python3
"""Generate 12 standalone German product-category pages (/produkte/<kategorie>.html)
and 15 standalone German nameplate/spare-part & high-intent troubleshooting guides
(/guide/<slug>.html), plus their clean non-commercial .md mirrors (zero network I/O).

Complies 100% with:
  - check_meta.py (title <= 70 chars, meta description 120-165 chars)
  - check_faq_parity.py (FAQPage JSON-LD matches visible <details> verbatim)
  - check_adlabel.py (every EB_* affiliate block carries 'Anzeige ·')
  - verify_getecoback.py (0 UWG Testsieger/Bester, 0 static € product prices,
    0 star ratings, 100% tag=getecoback-21 + sponsored nofollow noopener +
    data-affiliate-event + data-slot + data-slug, 0 Web Storage / cookies)
"""
from __future__ import annotations

import argparse
import datetime as dt
from html import escape
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from build_agent_md import to_markdown
from build_product_catalog import eligible, load as load_catalog
from build_visual_diagrams import diagram_figure_html, diagram_image_object, extract_spec_chips_and_bars
from product_category_comparison import render_comparison
from product_category_tools import render_tool

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://getecoback.com"
CHANNEL = "https://www.youtube.com/@ecobackde"
PUBLISHED_DATE = "2026-12-16"

# Category-specific SEO metadata, companion €10-€25 anti-return accessory, diagram, and verbatim FAQs
CATEGORY_META: dict[str, dict[str, object]] = {
    "luftreiniger": {
        "title": "Luftreiniger vergleichen: CADR, Raumgröße & Filter | EcoBack",
        "desc": "Luftreiniger für Deutschland nach Raumgröße (CADR m³/h), Lautstärke und Original-Ersatzfilter vergleichen: 4 dokumentierte Modelle mit Rechner.",
        "companion": ("tfa-305055", "TFA Thermo-Hygrometer 30.5055.01", "B09T3K8HFN", "Raumfeuchte parallel prüfen: Gegen feuchte Wände hilft kein HEPA-Filter, sondern Lüften oder Entfeuchten."),
        "faqs": [
            ("Hilft ein Luftreiniger gegen Schimmel durch hohe Luftfeuchtigkeit?", "Ein HEPA-Luftreiniger filtert Sporen und Feinstaub aus der Luft, senkt aber nicht die relative Luftfeuchtigkeit. Liegt die Feuchte dauerhaft über 60 Prozent, muss zuerst die Feuchteursache per Hygrometer, Lüften oder Luftentfeuchter gelöst werden."),
            ("Welche CADR-Luftleistung brauche ich für mein Zimmer?", "Multipliziere Fläche mal Deckenhöhe mal gewünschte Luftwechsel pro Stunde. Ein Raum mit 20 Quadratmetern und 2,5 Metern Höhe hat 50 Kubikmeter Volumen; für vier Luftwechsel pro Stunde sind rund 200 Kubikmeter pro Stunde nötig."),
        ],
    },
    "ventilatoren": {
        "title": "Ventilatoren vergleichen: Watt, Lautstärke & Kosten | EcoBack",
        "desc": "Stand- und Tischventilatoren nach Leistungsaufnahme in Watt, Schwenkbereich und Schlafzimmer-Eignung vergleichen — inklusive Stromkosten-Rechner.",
        "companion": ("pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Reale Wattaufnahme auf niedriger Schlafstufe direkt an der Steckdose nachmessen."),
        "faqs": [
            ("Senkt ein Ventilator die Raumtemperatur?", "Nein. Ein Ventilator bewegt die Luft und kühlt die Haut durch Verdunstung, ändert aber die Lufttemperatur im geschlossenen Raum nicht. Wenn niemand im Raum ist, kann er ausgeschaltet bleiben."),
            ("Was verbraucht ein moderner Gleichstrom-Ventilator im Sommer?", "Je nach Stufe liegen viele Geräte zwischen 3 und 35 Watt. Mit dem Stromkosten-Rechner auf dieser Seite rechnest du deine tägliche Laufzeit direkt mit deinem Arbeitspreis hoch."),
        ],
    },
    "hygrometer": {
        "title": "Thermo-Hygrometer im Vergleich: Messort & Min/Max | EcoBack",
        "desc": "Digitale Thermo-Hygrometer für Keller, Schlafzimmer und Mietwohnung vergleichen: Min/Max-Speicher, Aufstellort an der Außenwand und Abweichungs-Check.",
        "companion": ("tfa-305055", "TFA Dostmann 30.5055.01 Einzelgerät", "B09T3K8HFN", "Zweites Messgerät für den gleichzeitigen Vergleich zwischen Raummitte und kältester Außenwand."),
        "faqs": [
            ("Wo stelle ich das Hygrometer im Zimmer richtig auf?", "Stelle es nicht direkt auf die Heizung und nicht in pralle Sonne. Für Schimmelvorsorge zählt die Messung nahe der kältesten Außenwand oder Raumecke, weil die relative Luftfeuchte dort höher liegt als in der warmen Raummitte."),
            ("Warum zeigen zwei Hygrometer nebeneinander unterschiedliche Werte?", "Übliche Haushalts-Sensoren haben oft eine Toleranz von plus/minus 3 bis 5 Prozentpunkten. Lege beide Geräte für zwei Stunden nebeneinander in denselben Raum, um den Versatz vor der Beurteilung zu kennen."),
        ],
    },
    "dampfreiniger": {
        "title": "Dampfreiniger vergleichen: Tank, Druck & Kartusche | EcoBack",
        "desc": "Kärcher Dampfreiniger nach Aufheizzeit, Kessel- oder Tankprinzip, Bodenfreigabe und passender Entkalkungskartusche (2.863-018.0 vs. 2.863-104.0) prüfen.",
        "diagram": "kaercher-teile",
        "companion_sku": ("kaercher-kartusche-28630180", "Kärcher Entkalkungskartusche 2.863-018.0", "Kärcher Entkalkungskartusche 2.863-018.0", "Passend für SC 3 EasyFix (1.513-650.0) — vorab prüfen, ob bereits eine Kartusche im Karton liegt."),
        "faqs": [
            ("Darf ich geöltes Parkett oder Laminat mit dem Dampfreiniger reinigen?", "Prüfe vorab zwingend die Freigabe des Bodenherstellers. Unversiegeltes Holz, geöltes Parkett und viele Klick-Laminate sind empfindlich gegen heißen Dampf und Feuchte in den Fugen."),
            ("Welche Entkalkungskartusche passt in den Kärcher SC 3 EasyFix?", "Für den deutschen SC 3 EasyFix mit der Gerätenummer 1.513-650.0 führt Kärcher die Kartusche 2.863-018.0 (EAN 4054278026213). Der kleinere SC 1 Multi nutzt dagegen 2.863-104.0."),
        ],
    },
    "fenstersauger": {
        "title": "Fenstersauger vergleichen: Düsenbreite 133–280 mm | EcoBack",
        "desc": "Kärcher und Bosch Fenstersauger nach Saugdüsenbreite (133 mm bis 280 mm für Sprossenfenster), Tankgröße und passenden Ersatzlippen vergleichen.",
        "companion": ("tfa-305055", "TFA Thermo-Hygrometer 30.5055.01", "B09T3K8HFN", "Kommt Kondenswasser täglich innen wieder, Raumfeuchte und Scheibentemperatur am Morgen gegenprüfen."),
        "faqs": [
            ("Welche Düsenbreite passt bei schmalen Sprossenfenstern?", "Miss die engste lichte Glasbreite zwischen den Rahmenleisten. Liegt das freie Glasfeld unter 170 Millimetern, passt unter den vier verglichenen Paketen nur der schmale 133-mm-Kopf aus dem Bosch GlassVAC Set 06008B7000."),
            ("Löst ein Fenstersauger dauerhaft beschlagene Fenster im Winter?", "Er nimmt vorhandenes Kondenswasser schnell von der Scheibe, beseitigt aber nicht die Ursache in der Raumluft. Kontrolliere zusätzlich Luftfeuchte und Lüftungsverhalten."),
        ],
    },
    "nass-trockensauger": {
        "title": "Nass-/Trockensauger im Vergleich: Behälter & KFI | EcoBack",
        "desc": "Kärcher WD Nass-/Trockensauger für Keller, Werkstatt und Garage vergleichen: Gerätesteckdose, Behältervolumen und KFI-357 / KFI-487 Filterbeutel.",
        "diagram": "kaercher-teile",
        "companion_sku": ("kaercher-kfi-357", "Kärcher Vliesfilterbeutel KFI 357 (2.863-314.0)", "Kärcher KFI 357 2.863-314.0 Vliesfilterbeutel", "Ersatzbeutel für WD 3 V-17/4/20 (1.628-130.0) — beim Nasssaugen Beutel laut Anleitung entnehmen."),
        "faqs": [
            ("Passen dieselben Filterbeutel in Kärcher WD 3 und WD 4?", "Nein. Für den WD 3 V-17/4/20 (1.628-130.0) listet Kärcher den KFI 357 (2.863-314.0), für den WD 4 P V-20/5/22 (1.628-270.0) dagegen den KFI 487 (2.863-006.0)."),
            ("Darf ich mit eingesetztem Vliesfilterbeutel Wasser aufsaugen?", "Nein. Beim Aufsaugen freier Flüssigkeiten verlangen die Anleitungen beider Geräte, den Vliesfilterbeutel vorher herauszunehmen."),
        ],
    },
    "bodenstaubsauger": {
        "title": "Bodenstaubsauger im Vergleich: Miele Guard & Bosch | EcoBack",
        "desc": "Beutelstaubsauger für Parkett und Teppich vergleichen: Miele Guard S1/M1/L1 und Bosch Serie 2 inklusive Beutelkosten-Rechner und GN/FJM/TU-Zuordnung.",
        "diagram": "miele-beutel",
        "companion_sku": ("miele-tu-12557060", "Miele HyClean Pure TU Staubsaugerbeutel (12557060)", "Miele HyClean Pure TU 12557060 Staubsaugerbeutel", "Originalbeutel für Miele Guard S1 und Guard L1 — für Guard M1 stattdessen CO (12557080) prüfen."),
        "faqs": [
            ("Welcher Beutel passt in Miele Complete C2, Compact C2 und Guard?", "Complete C2 und C3 nutzen HyClean GN (12421170), Compact C1 und C2 nutzen HyClean FJM (12421180). Die neuen Guard S1 und L1 nutzen HyClean Pure TU (12557060), Guard M1 nutzt CO (12557080)."),
            ("Was kosten Staubsaugerbeutel und Filter pro Jahr?", "Mit dem Folgekosten-Rechner auf dieser Seite berechnest du aus Beutelwechsel-Intervall und Packungspreis deine jährlichen Verbrauchskosten vor dem Gerätekauf."),
        ],
    },
    "heizluefter": {
        "title": "Keramik-Heizlüfter im Vergleich: Watt & Kosten | EcoBack",
        "desc": "Keramik-Heizlüfter für kurzzeitige Zonenwärme vergleichen: Leistungsstufen bis 2.000 Watt, 16-A-Stromkreisgrenze und exakter Stromkosten-Rechner.",
        "companion": ("pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Tatsächliche Taktung und kWh am Thermostat messen, bevor der Heizlüfter täglich läuft."),
        "faqs": [
            ("Eignet sich ein 2.000-Watt-Heizlüfter als Dauerheizung?", "Für dauerhaftes Beheizen ganzer Wohnräume ist direkter Heizstrom wegen des hohen kWh-Preises meist unwirtschaftlich. Sinnvoll ist ein Heizlüfter vor allem für kurze, gezielte Aufheizphasen mit Thermostat."),
            ("Darf ich einen Heizlüfter an einer Mehrfachsteckdose betreiben?", "Viele Hersteller schließen Mehrfachsteckdosen und Verlängerungskabel in der Anleitung ausdrücklich aus, da bis zu 2.000 Watt Dauerlast Kontakte überhitzen können. Stecke das Gerät direkt in eine geeignete Wandsteckdose."),
        ],
    },
    "waeschetrockner": {
        "title": "Wärmepumpentrockner vergleichen: kWh, Ablauf, Säule | EcoBack",
        "desc": "Bosch Wärmepumpentrockner nach Zyklusverbrauch, Kondensatablauf-Set (WTZ1110) und Wasch-Trocken-Säule (WTZ27400 / WTZ27410) vergleichen.",
        "diagram": "waesche-kosten",
        "companion": ("pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "kWh pro Trockengang im Alltag messen — zugesetzte Siebe erhöhen Laufzeit und Strombedarf messbar."),
        "faqs": [
            ("Wärmepumpentrockner oder Luftentfeuchter zum Wäschetrocknen?", "Ein Luftentfeuchter im kleinen geschlossenen Raum braucht oft rund 0,8 bis 1,4 kWh pro Ladung und schont empfindliche Kleidung, benötigt aber Platz für den Wäscheständer. Ein Wärmepumpentrockner spart den Ständer im Wohnraum bei etwa 1,3 bis 1,9 kWh."),
            ("Was ist der Unterschied zwischen Bosch WTZ27400 und WTZ27410?", "Beide sind Verbindungssätze für passende Bosch-Wasch-Trocken-Säulen: Der WTZ27400 besitzt eine ausziehbare Ablage, der WTZ27410 ist die Ausführung ohne Auszug."),
        ],
    },
    "wasserkocher": {
        "title": "Wasserkocher im Vergleich: Mindestmenge & Temperatur | EcoBack",
        "desc": "Wasserkocher von Braun und Severin nach Mindestfüllmenge (ab 0,25 L), Temperaturstufen und realem Strombedarf pro Tasse vergleichen.",
        "companion": ("pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Prüfen, wie viel Strom zu große Füllmengen über das Jahr tatsächlich kosten."),
        "faqs": [
            ("Wie viel Strom spart genaues Abmessen beim Wasserkocher?", "Das Erhitzen von 1,5 Litern statt 0,3 Litern verbraucht rund fünfmal so viel elektrische Energie. Eine gut ablesbare Ein-Tassen-Markierung verhindert unnötige Überfüllung im Alltag."),
            ("Wann lohnen sich einstellbare Temperaturstufen wie 70 oder 80 °C?", "Für grünen Tee, Filterkaffee oder Wärmflaschen muss das Wasser nicht bis 100 Grad kochen. Niedrigere Zieltemperaturen verkürzen die Heizzeit und senken die Temperaturdifferenz."),
        ],
    },
    "heissluftfritteusen": {
        "title": "Heißluftfritteusen vergleichen: 1 vs. 2 Zonen | EcoBack",
        "desc": "Ninja und Tefal Heißluftfritteusen nach Einzelraum vs. Dual-Zone, Garraumvolumen, Nischenhöhe unter Hängeschränken und Sync-Zeitplanung prüfen.",
        "companion": ("pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Stromverbrauch einer Wochenladung im Vergleich zum Vorheizen des großen Backofens messen."),
        "faqs": [
            ("Wann ist eine große Einzelkammer sinnvoller als zwei getrennte Schubladen?", "Zwei Zonen erlauben unterschiedliche Temperaturen und Zeiten für Hauptgericht und Beilage gleichzeitig. Für breite Auflaufformen oder ein großes Stück am Stück bietet eine durchgehende Kammer wie beim FlexDrawer mehr nutzbare Breite."),
            ("Wie viel Freiraum braucht eine Heißluftfritteuse auf der Arbeitsplatte?", "Hinten und oben tritt heißer Dampf aus. Prüfe neben Breite und Tiefe der Stellfläche immer den vom Hersteller geforderten Abstand zu Hängeschränken und Rückwand."),
        ],
    },
    "kontaktgrills": {
        "title": "Kontaktgrills im Vergleich: Plattenmaß & Reinigung | EcoBack",
        "desc": "Kontaktgrills nach abnehmbaren spülmaschinengeeigneten Grillplatten, Aufklappfunktion, Leistungsaufnahme und Stellfläche in der Küche vergleichen.",
        "companion": ("pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Anschlusswert und Aufheizverbrauch am eigenen Küchenstromkreis kontrollieren."),
        "faqs": [
            ("Worauf sollte ich bei der Reinigung eines Kontaktgrills zuerst achten?", "Abnehmbare Grillplatten mit eigener Fettauffangschale erleichtern die Reinigung erheblich. Fest verbaute Platten dürfen nur im abgekühlten, ausgesteckten Zustand feucht abgewischt werden."),
            ("Wie prüfe ich vor dem Kauf, ob der Kontaktgrill unter den Hängeschrank passt?", "Miss nicht nur das geschlossene Gehäuse, sondern auch die maximale Höhe mit vollständig aufgeklapptem Oberteil sowie den Sicherheitsabstand für aufsteigende Hitze."),
        ],
    },
}


# 15 standalone /guide/<slug>.html specifications (5 nameplate spare-part hubs + 10 expansion-queue items)
STANDALONE_GUIDES: list[dict[str, object]] = [
    # --- 5 Nameplate & Spare-Part Compatibility Hubs ---
    {
        "slug": "miele-staubsaugerbeutel-gn-oder-fjm",
        "from_queue": False,
        "cluster": "luftqualitaet",
        "title": "Miele Staubsaugerbeutel GN, FJM oder TU? Typenschild-Check",
        "desc": "Miele Complete C2/C3 braucht GN (12421170), Compact C1/C2 braucht FJM (12421180), Guard S1/M1/L1 nutzt TU oder CO: Modell sofort am Typenschild zuordnen.",
        "h1": "Miele Staubsaugerbeutel: GN, FJM, TU oder CO am Typenschild erkennen",
        "lead": "„Miele C2“ allein führt fast jeden zweiten Nachkauf in die Irre: Complete C2 benötigt die blaue Halteplatte GN, Compact C2 die rote Halteplatte FJM, und die Guard-Reihe nutzt TU oder CO.",
        "diagram": "miele-beutel",
        "calc": {
            "id": "miele-bag-calc",
            "title": "Interaktiver Miele-Typenschild-Prüfer (GN / FJM / TU / CO)",
            "param": "serie",
            "label": "Baureihe laut Typenschild an der Unterseite wählen",
            "options": [
                ("complete-c2-c3", "Complete C2 / Complete C3 / Classic C1 / S8 / S5 / S2", "HyClean Pure GN (Teilenr. 12421170, blaue Halteplatte). Prüfe vorab, ob Abluftfilter oder HEPA-Kassette separat verbaut ist."),
                ("compact-c1-c2", "Compact C1 / Compact C2 / Complete C1 / S6 / S4", "HyClean Pure FJM (Teilenr. 12421180, rote Halteplatte). Nicht kompatibel mit GN-Packungen."),
                ("guard-s1-l1", "Guard S1 / Guard L1 (ab HS22)", "HyClean Pure TU (Teilenr. 12557060) mit ComfortFit-Halteplatte. Lifetime-Motorschutzfilter laut Anleitung nicht durch falsche Beilage ersetzen."),
                ("guard-m1", "Guard M1", "HyClean Pure CO (Teilenr. 12557080). Vor Bestellung vollständige Modellnummer mit dem Miele-Teilekatalog abgleichen."),
                ("boost-cx1", "Boost CX1 (beutellos)", "Kein Staubsaugerbeutel! Beutelloses System mit Staubbehälter, Feinstaubfilter CX FSF und Abluftfilter SF-HA 60."),
                ("nur-c2", "Ich weiß nur „Miele C2“ ohne Zusatz", "Stopp — noch nicht bestellen! Dreh das Gerät um: Steht auf dem silbernen Typenschild Complete C2 (= GN) oder Compact C2 (= FJM)?"),
            ],
        },
        "table_caption": "Dokumentierte Miele-Beuteltypen für Deutschland",
        "table_headers": ["Miele-Baureihe am Typenschild", "Passender Beuteltyp", "Miele-Teilenummer", "Wichtige Verwechslungsgefahr"],
        "table_rows": [
            ["Complete C2, Complete C3, Classic C1, S8, S5, S2", "HyClean Pure GN (Blau)", "12421170 / XXL 12498270", "Passt nicht in Compact C2 oder Complete C1"],
            ["Compact C1, Compact C2, Complete C1, S6, S4", "HyClean Pure FJM (Rot)", "12421180", "Rote Halteplatte ist schmaler als GN"],
            ["Guard S1, Guard L1", "HyClean Pure TU", "12557060", "Neue ComfortFit-Führung beachten"],
            ["Guard M1", "HyClean Pure CO", "12557080", "Nicht mit Guard S1/L1 (TU) mischen"],
        ],
        "sections": [
            ("Warum „Miele C2“ ohne Zusatz zweideutig ist", "Auf der Oberseite vieler Gehäuse steht gut sichtbar „Complete C2“ oder „Compact C2“, im Alltag merken sich Haushalte aber oft nur „C2“. Die beiden Baureihen nutzen unterschiedliche Staubraumgeometrien. Eine falsch eingesetzte Halteplatte schließt die Sperrklinke nicht sauber oder bläst Staub in den Motorraum."),
            ("Beiliegende Ablufteinlage vs. HEPA AirClean Kassette", "Standard-Packungen enthalten neben vier Beuteln meist ein zuschneidbares AirClean-Abluftvlies für das Filtergitter. Ist in deinem Staubsauger stattdessen eine feste HEPA-AirClean-Kassette eingesetzt, bleibt das beiliegende dünne Vlies ungenutzt — ersetze eine HEPA-Kassette nicht ungeprüft durch das Standardgitter, wenn Allergiker im Haushalt leben."),
        ],
        "offers": [
            ("sku", "miele-gn-12421170", "Miele HyClean Pure GN (12421170)", "Miele HyClean Pure GN 12421170 Staubsaugerbeutel", "Für Complete C2 / C3 & Classic C1", "hero"),
            ("sku", "miele-fjm-12421180", "Miele HyClean Pure FJM (12421180)", "Miele HyClean Pure FJM 12421180 Staubsaugerbeutel", "Für Compact C1 / C2 & Complete C1", "hero"),
            ("sku", "miele-tu-12557060", "Miele HyClean Pure TU (12557060)", "Miele HyClean Pure TU 12557060 Staubsaugerbeutel", "Für neue Guard S1 & Guard L1", "hero"),
        ],
        "sources": [
            ("https://www.miele.de/de/m/die-neue-guard-baureihe-auf-einen-blick-7424.htm", "Miele Deutschland: Guard-Baureihenübersicht & Beutelzuordnung"),
            ("https://www.verbraucherzentrale.de/wissen/umwelt-haushalt", "Verbraucherzentrale: Haushalt & Gerätepflege"),
        ],
        "faqs": [
            ("Welcher Beutel gehört in den Miele Complete C2 und Complete C3?", "Beide Baureihen benötigen den Miele HyClean GN (aktuelle Teilenummer 12421170, Vorteilspack XXL 12498270) mit blauer Halteplatte."),
            ("Welcher Beutel gehört in den Miele Compact C2?", "Der Compact C2 nutzt den kleineren Miele HyClean FJM (Teilenummer 12421180) mit roter Halteplatte."),
            ("Kann ich volle Miele-Einwegbeutel entleeren und wiederverwenden?", "Nein. Einweg-Vliesbeutel setzen ihre Feinstaubporen im Betrieb zu; beim Ausleeren leidet die Filterwirkung und der Luftstrom bleibt gedrosselt."),
        ],
    },
    {
        "slug": "kaercher-sc3-sc1-entkalkungskartusche",
        "from_queue": False,
        "cluster": "energie-sparen",
        "title": "Kärcher SC 3 & SC 1 Entkalkungskartusche: Teilenummer prüfen",
        "desc": "Kärcher SC 3 EasyFix (1.513-650.0) benötigt Kartusche 2.863-018.0, SC 1 Multi (1.516-404.0) dagegen 2.863-104.0: Teilenummern & EAN am Typenschild prüfen.",
        "h1": "Kärcher Entkalkungskartusche zuordnen: SC 3 EasyFix vs. SC 1 Multi",
        "lead": "Unter dem Begriff „Kärcher Entkalkungskartusche“ tauchen zwei verschieden große Einsätze auf. Entscheidend ist die achtstellige Gerätenummer (1.xxx-xxx.0) auf dem Typenschild.",
        "diagram": "kaercher-teile",
        "calc": {
            "id": "kaercher-sc-calc",
            "title": "Kärcher-Dampfreiniger Kartuschen-Check",
            "param": "scmodel",
            "label": "Modell & Gerätenummer vom Typenschild wählen",
            "options": [
                ("sc3-easyfix", "SC 3 EasyFix (1.513-650.0)", "Passende Kartusche: 2.863-018.0 (EAN 4054278026213). Hinweis: Beim Neugerät liegt bereits eine Kartusche im Karton — erst bei Wechselanzeige nachkaufen."),
                ("sc1-multi", "SC 1 Multi (1.516-404.0)", "Passende kleine Kartusche: 2.863-104.0 (EAN 4066529064912). Die große 2.863-018.0 passt hier mechanisch nicht."),
                ("sc2-sc4", "SC 2 EasyFix oder SC 4 EasyFix (Druckkessel)", "Keine Steck-Entkalkungskartusche! Diese Kesselgeräte werden laut Anleitung periodisch im ausgeschalteten Kessel entkalkt."),
            ],
        },
        "table_caption": "Kärcher Dampfreiniger-Entkalkung nach Gerätenummer (DE)",
        "table_headers": ["Modell", "Gerätenummer", "Passendes Ersatzteil", "EAN"],
        "table_rows": [
            ["Kärcher SC 3 EasyFix", "1.513-650.0", "Entkalkungskartusche 2.863-018.0", "4054278026213"],
            ["Kärcher SC 1 Multi", "1.516-404.0", "Entkalkungskartusche klein 2.863-104.0", "4066529064912"],
            ["Kärcher SC 2 / SC 4 EasyFix", "Kesselsystem", "Keine Steckkartusche (Kesselentkalkung)", "—"],
        ],
        "sections": [
            ("Wann ein Nachkauf gar nicht nötig ist", "Beim deutschen SC 3 EasyFix (1.513-650.0) gehört laut Lieferumfang bereits eine Entkalkungskartusche zum Neugerät. Solange die Kartuschen-Kontrollleuchte keinen Wechsel anfordert, muss kein Vorrat bestellt werden. Nach dem Einsetzen einer neuen Kartusche muss der Reset-Knopf gemäß Anleitung gedrückt werden, damit das Zählwerk neu startet."),
            ("Wasserhärte am Gerät richtig hinterlegen", "Durchlauferhitzer-Dampfreiniger wie der SC 3 berechnen die Standzeit der Kartusche über die eingestellte örtliche Wasserhärte. Ist ab Werk eine zu hohe Härtestufe aktiv, meldet sich die Wechselanzeige unnötig früh — den Härtebereich der eigenen Stadtwerke findest du auf der Jahreswasserrechnung."),
        ],
        "offers": [
            ("sku", "kaercher-28630180", "Kärcher Kartusche 2.863-018.0", "Kärcher Entkalkungskartusche 2.863-018.0", "Für SC 3 EasyFix (1.513-650.0)", "hero"),
            ("sku", "kaercher-28631040", "Kärcher Kartusche klein 2.863-104.0", "Kärcher Entkalkungskartusche 2.863-104.0", "Für SC 1 Multi (1.516-404.0)", "hero"),
            ("dp", "kaercher-sc4-easyfix", "Kärcher SC 4 EasyFix (Kessel ohne Kartuschen-Folgekosten)", "B0CGF9DJND", "Alternative mit abnehmbarem Wassertank & Kesselentkalkung", "card"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/umwelt-haushalt", "Verbraucherzentrale: Kalk & Wasserhärte im Haushalt"),
        ],
        "faqs": [
            ("Welche Entkalkungskartusche gehört in den Kärcher SC 3 EasyFix?", "Für die deutsche Ausführung 1.513-650.0 ist die Entkalkungskartusche 2.863-018.0 (EAN 4054278026213) vorgesehen."),
            ("Passt die SC-3-Kartusche auch in den Kärcher SC 1 Multi?", "Nein. Der kompakte SC 1 Multi (1.516-404.0) benötigt die kleinere Kartusche 2.863-104.0 (EAN 4066529064912)."),
            ("Braucht der Kärcher SC 2 EasyFix eine Entkalkungskartusche?", "Nein, der SC 2 EasyFix arbeitet mit einem geschlossenen Heizkessel ohne Steckkartusche."),
        ],
    },
    {
        "slug": "kaercher-wd3-wd4-filterbeutel",
        "from_queue": False,
        "cluster": "luftqualitaet",
        "title": "Kärcher WD 3 & WD 4 Filterbeutel: KFI 357 oder KFI 487?",
        "desc": "Kärcher WD 3 V-17/4/20 nutzt Vliesfilterbeutel KFI 357 (2.863-314.0), WD 4 P V-20/5/22 nutzt KFI 487 (2.863-006.0): Typenschild-Abgleich & Nasssaug-Regel.",
        "h1": "Kärcher Filterbeutel KFI 357 vs. KFI 487: Welcher passt in WD 3 und WD 4?",
        "lead": "Obwohl WD 3 und WD 4 optisch ähnlich wirken, sitzen Ansaugstutzen und Halteflansch unterschiedlich: KFI 357 und KFI 487 sind nicht gegeneinander austauschbar.",
        "diagram": "kaercher-teile",
        "calc": {
            "id": "kaercher-wd-calc",
            "title": "Kärcher WD-Typenschild & Einsatz-Prüfer",
            "param": "wdcase",
            "label": "Gerät & geplante Aufgabe wählen",
            "options": [
                ("wd3-trocken", "WD 3 V-17/4/20 (1.628-130.0) · Trockenschmutz / Staub", "Passender Vliesfilterbeutel: KFI 357 (Teilenr. 2.863-314.0, EAN 4054278777689, 4er-Pack)."),
                ("wd4-trocken", "WD 4 P V-20/5/22 (1.628-270.0) · Trockenschmutz / Werkstatt", "Passender Vliesfilterbeutel: KFI 487 (Teilenr. 2.863-006.0, EAN 4039784945241, 4er-Pack). passt auch zu vielen WD 5 / WD 6 Varianten laut Liste."),
                ("nasssaugen", "WD 3 oder WD 4 · Freies Wasser / ausgelaufene Flüssigkeit", "Keinen Beutel einsetzen! Vor dem Nasssaugen freier Flüssigkeit Vliesfilterbeutel laut Anleitung entnehmen."),
            ],
        },
        "table_caption": "Vliesfilterbeutel-Zuordnung für deutsche Kärcher WD-Modelle",
        "table_headers": ["Modell am Typenschild", "Gerätenummer", "Vliesfilterbeutel", "Teilenummer & EAN"],
        "table_rows": [
            ["WD 3 V-17/4/20", "1.628-130.0", "KFI 357 (4 Stück)", "2.863-314.0 · EAN 4054278777689"],
            ["WD 4 P V-20/5/22", "1.628-270.0", "KFI 487 (4 Stück)", "2.863-006.0 · EAN 4039784945241"],
        ],
        "sections": [
            ("Trocken-, Feucht- und Nasssaugen sauber trennen", "Leicht feuchte Blumenerde zählt in den Kärcher-Unterlagen noch nicht als stehende Flüssigkeit. Sobald jedoch Pfützen, Waschmaschinen-Restwasser oder Kellerwasser gesaugt werden, weicht ein eingesetzter Beutel durch oder verstopft den Luftstrom — hier wird der Beutel vorher ausgebaut und der Behälter nach dem Einsatz ausgespült und getrocknet."),
            ("Patronenfilter vs. Flachfaltenfilter nicht mit dem Beutel verwechseln", "Der Vliesfilterbeutel fängt den Grobschmutz im Behälter auf, während oben am Motorkopf im WD 3 ein runder Patronenfilter und im WD 4 eine ausklappbare Flachfaltenfilter-Kassette sitzt. Beide Bauteile haben eigene Teilenummern."),
        ],
        "offers": [
            ("sku", "kaercher-kfi357", "Kärcher Vliesfilterbeutel KFI 357 (2.863-314.0)", "Kärcher KFI 357 2.863-314.0 Vliesfilterbeutel", "Für WD 3 V-17/4/20 (1.628-130.0)", "hero"),
            ("sku", "kaercher-kfi487", "Kärcher Vliesfilterbeutel KFI 487 (2.863-006.0)", "Kärcher KFI 487 2.863-006.0 Vliesfilterbeutel", "Für WD 4 P V-20/5/22 (1.628-270.0)", "hero"),
            ("dp", "kaercher-wd3-v17420", "Kärcher WD 3 V-17/4/20 Komplettgerät", "B0GC6MPDLY", "17-L-Behälter · 1.000 W (1.628-130.0)", "inline"),
            ("dp", "kaercher-wd4p-v20522", "Kärcher WD 4 P V-20/5/22 mit Gerätesteckdose", "B0CRVVJ7L9", "20-L-Behälter · Elektrowerkzeug-Steckdose (1.628-270.0)", "inline"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/umwelt-haushalt", "Verbraucherzentrale: Gerätepflege & Ersatzteile"),
        ],
        "faqs": [
            ("Welcher Filterbeutel passt in den Kärcher WD 3 V-17/4/20?", "In das Modell 1.628-130.0 gehört der Vliesfilterbeutel KFI 357 mit der Teilenummer 2.863-314.0."),
            ("Welcher Filterbeutel passt in den Kärcher WD 4 P V-20/5/22?", "In das Modell 1.628-270.0 gehört der Vliesfilterbeutel KFI 487 mit der Teilenummer 2.863-006.0."),
            ("Muss der Filterbeutel beim Wassersaugen raus?", "Ja, beim Aufsaugen von Flüssigkeiten muss der Vliesfilterbeutel vorab aus dem Behälter genommen werden."),
        ],
    },
    {
        "slug": "kaffeevollautomat-wasserfilter-zuordnung",
        "from_queue": False,
        "cluster": "energie-sparen",
        "title": "Kaffeevollautomat-Wasserfilter: AquaClean, Intenza & DLSC002",
        "desc": "Welcher Wasserfilter passt in Philips (CA6903/10), Siemens EQ.6 (17008835), Bosch VeroCafe (TCZ7003) oder De’Longhi Magnifica S (DLSC002)? E-Nr.-Schnellcheck.",
        "h1": "Kaffeevollautomat-Wasserfilter nach Typenschild zuordnen",
        "lead": "AquaClean, BRITA Intenza und De’Longhi-Steckfilter haben völlig unterschiedliche Tankaufnahmen. Prüfe vor der Bestellung die vollständige E-Nr. inklusive Schrägstrich-Index.",
        "calc": {
            "id": "coffee-filter-calc",
            "title": "Wasserfilter-Zuordnung nach Marke & E-Nummer",
            "param": "maschine",
            "label": "Kaffeevollautomat laut Typenschild wählen",
            "options": [
                ("philips-ep22", "Philips Series 2200 (EP2220/10 · EP2231/40)", "AquaClean CA6903/10 (Einzelfilter) oder CA6903/22 (Doppelpack). Vor dem Einsetzen Filter 5 Sekunden schütteln, 30 Sekunden kopfüber wässern und im Menü aktivieren."),
                ("siemens-eq6", "Siemens EQ.6 plus s300 / s400 (TE653501DE/13 · TE654509DE/12)", "Siemens BRITA Intenza 17008835 (1 Stück) oder 17008836 (3 Stück). Aromaring an der Filterunterseite auf örtliche Wasserhärte A/B/C drehen."),
                ("bosch-verocafe", "Bosch VeroCafe (TIE20301)", "Bosch BRITA Intenza TCZ7003 (1 Stück) oder TCZ7033 (3er-Pack)."),
                ("delonghi-ecam", "De’Longhi Magnifica S (ECAM22.110.B)", "De’Longhi Wasserfilter DLSC002. Tankaufnahme vor dem Eindrücken mit Wasser füllen, damit keine Luftblase die Pumpe blockiert."),
                ("weiches-wasser", "Weiches Leitungswasser (< 7 °dH laut Wasserwerk)", "Oft kein Tankfilter nötig: Stattdessen Wasserhärte-Stufe 1 im Gerätemenü hinterlegen und nur nach Anzeige regulär entkalken."),
            ],
        },
        "table_caption": "Geprüfte Wasserfilter-Teilenummern nach deutschem Gerätemodell",
        "table_headers": ["Gerät & E-Nr.", "Original-Filterkennung", "Mehrpack-Kennung", "Wichtiger Einbauhinweis"],
        "table_rows": [
            ["Philips EP2220/10, EP2231/40", "AquaClean CA6903/10", "CA6903/22", "Im Menü aktivieren, beim Entkalken vorher entnehmen"],
            ["Siemens TE653501DE/13, TE654509DE/12", "17008835", "17008836 (3er)", "Index hinter dem Schrägstrich am Typenschild prüfen"],
            ["Bosch VeroCafe TIE20301", "TCZ7003", "TCZ7033 (3er)", "Aromaring auf Wasserhärte einstellen"],
            ["De’Longhi ECAM22.110.B", "DLSC002", "SER3017 / Mehrfachpack", "Vor dem Einstecken entlüften, max. 2 Monate Standzeit"],
        ],
        "sections": [
            ("Warum ein Filter das Entkalken nicht komplett ersetzt", "Ein Tankfilter reduziert Kalk und geschmacksstörende Stoffe im Brühwasser, hat aber eine begrenzte Ionenaustauscher-Kapazität und eine hygienische Standzeit von meist rund zwei Monaten. Vor jedem Entkalkungsprogramm muss die Filterpatrone aus dem Wassertank genommen werden, damit kein Entkalker ins Filtergranulat gelangt."),
            ("E-Nummer hinter der Servicetür ablesen", "Bei Siemens- und Bosch-Vollautomaten klebt das Typenschild oft hinter der Brühgruppen-Servicetür oder unter dem Wassertank. Notiere auch den zweistelligen Index hinter dem Schrägstrich (z. B. /12 oder /13)."),
        ],
        "offers": [
            ("sku", "philips-ca6903", "Philips AquaClean CA6903/10", "Philips AquaClean CA6903/10 Wasserfilter", "Für Philips EP2220/10 & AquaClean-Serie", "hero"),
            ("sku", "siemens-17008835", "Siemens BRITA Intenza 17008835", "Siemens TZ70003 17008835 Brita Intenza Wasserfilter", "Für Siemens EQ.6 plus (E-Nr. abgleichen)", "hero"),
            ("sku", "delonghi-dlsc002", "De’Longhi Wasserfilter DLSC002", "DeLonghi DLSC002 Wasserfilter ECAM", "Für De’Longhi Magnifica S ECAM", "hero"),
        ],
        "sources": [
            ("https://acc.philips.de/c-p/CA6903_10/kalk-und-wasserfilter", "Philips Deutschland: AquaClean CA6903/10 Produktunterlagen"),
            ("https://www.verbraucherzentrale.de/wissen/lebensmittel/trinkwasser", "Verbraucherzentrale: Trinkwasser & Wasserfilter"),
        ],
        "faqs": [
            ("Welcher Wasserfilter passt in den Siemens EQ.6 plus s300 und s400?", "Für die geprüften Ausführungen TE653501DE/13 und TE654509DE/12 führt Siemens den BRITA Intenza unter 17008835 (Einzelpack) und 17008836 (Dreierpack)."),
            ("Muss ich den Wasserfilter vor dem Entkalken herausnehmen?", "Ja. Fast alle Hersteller verlangen, die Filterpatrone vor dem Einfüllen der Entkalkungslösung aus dem Tank zu entfernen."),
            ("Passt Philips AquaClean CA6903/10 in ältere Saeco-Intenza-Tanks?", "Nein, nur Geräte mit dem AquaClean-Aufkleber am Wassertank unterstützen die CA6903-Aufnahme und Filterzählung."),
        ],
    },
    {
        "slug": "bosch-waeschesaeule-wtz27400-wtz27410",
        "from_queue": False,
        "cluster": "energie-sparen",
        "title": "Bosch WTZ27400 oder WTZ27410? Verbindungssatz-Check",
        "desc": "Wasch-Trocken-Säule sicher stapeln: Unterschied zwischen Bosch WTZ27400 (mit Auszug) und WTZ27410 (ohne Auszug) sowie Arbeitsplattentiefe über 55 cm prüfen.",
        "h1": "Bosch Wasch-Trocken-Säule: WTZ27400 vs. WTZ27410 vor der Montage prüfen",
        "lead": "Ein Wärmepumpentrockner gehört niemals lose auf die Waschmaschine. Welcher Verbindungssatz passt, entscheidet sich an der Korpustiefe der unteren Waschmaschine und der E-Nummer.",
        "calc": {
            "id": "stacking-calc",
            "title": "Schnellcheck: Passt der Bosch-Verbindungssatz?",
            "param": "tiefe",
            "label": "Deckel-/Arbeitsplattentiefe der unteren 60-cm-Bosch-Waschmaschine",
            "options": [
                ("standard-auszug", "Über 55 cm Tiefe · Wäschekorb-Ablage gewünscht", "Bosch WTZ27400 (mit ausziehbarer Arbeitsplatte, Traglast laut Anleitung beachten). Vor Bestellung E-Nr. beider Geräte in der Bosch-Zubehörliste gegenprüfen."),
                ("standard-ohne", "Über 55 cm Tiefe · Keine Auszugsablage nötig", "Bosch WTZ27410 (fester Zwischenbaurahmen ohne Auszug — baut flacher und hat keine bewegliche Schublade vor der Tür)."),
                ("slim-fremd", "Slimline-Waschmaschine (< 55 cm Tiefe) oder Fremdmarke", "Warte mit der Bestellung! Auf schmalen Slim-Waschmaschinen stehen Standard-Trockner hinten über — hier nur ausdrücklich vom Hersteller freigegebene Sondersätze nutzen."),
            ],
        },
        "table_caption": "Bosch Verbindungssätze für 60-cm-Wärmepumpentrockner (z. B. WQG241001)",
        "table_headers": ["Zubehörnummer", "Ausführung", "Voraussetzung unten", "Montagehinweis"],
        "table_rows": [
            ["Bosch WTZ27400", "Mit ausziehbarer Ablage", "Passende 60-cm-Bosch-Waschmaschine (> 55 cm Tiefe)", "Wird mit dem Deckel der Waschmaschine verschraubt"],
            ["Bosch WTZ27410", "Ohne Auszug", "Passende 60-cm-Bosch-Waschmaschine (> 55 cm Tiefe)", "Kompakter Rahmen ohne Auszugsschiene"],
        ],
        "sections": [
            ("Reihenfolge in der Säule: Waschmaschine immer unten", "Eine gefüllte Waschmaschine ist deutlich schwerer und entwickelt beim Schleudern mit 1.400 Umdrehungen hohe dynamische Kräfte. Deshalb steht zwingend die Waschmaschine auf dem festen Boden und der leichtere Trockner oben im verschraubten Rahmen."),
            ("Raumhöhe und Kondensatablauf vor dem Hochheben planen", "Rechne Waschmaschinenhöhe plus Rahmenhöhe plus Trocknerhöhe plus einige Zentimeter Montagefreiheit nach oben. Wenn der obere Wassertank für kleinere Personen schwer erreichbar wäre, prüfe vor dem Aufsetzen gleich den direkten Kondensatablaufschlauch (z. B. WTZ1110 je nach Modell)."),
        ],
        "offers": [
            ("sku", "bosch-wtz27400", "Bosch WTZ27400 Verbindungssatz mit Auszug", "Bosch WTZ27400 Verbindungssatz mit Auszug", "Mit ausziehbarer Wäschekorb-Ablage", "hero"),
            ("sku", "bosch-wtz27410", "Bosch WTZ27410 Verbindungssatz ohne Auszug", "Bosch WTZ27410 Verbindungssatz", "Fester Rahmen ohne Auszug", "hero"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/energie/strom-sparen", "Verbraucherzentrale: Haushaltsgroßgeräte sicher und effizient betreiben"),
        ],
        "faqs": [
            ("Worin unterscheiden sich Bosch WTZ27400 und WTZ27410?", "Der WTZ27400 besitzt eine ausziehbare Ablageplatte für den Wäschekorb, während der WTZ27410 ein fester Verbindungsrahmen ohne Auszug ist."),
            ("Kann ich den Trockner ohne Rahmen auf eine Antirutschmatte stellen?", "Nein. Beim Schleudern kann ein ungesicherter Trockner wandern und kippen; Hersteller schreiben einen verschraubten oder formschlüssig freigegebenen Verbindungssatz vor."),
            ("Darf der Trockner unten und die Waschmaschine oben stehen?", "Nein, die schwerere und stark vibrierende Waschmaschine muss immer unten auf festem Untergrund stehen."),
        ],
    },

    # --- 10 High-Intent Expansion-Queue Guides (marked built in data/expansion-queue.json) ---
    {
        "slug": "danfoss-ventil-adapter-erkennen",
        "from_queue": True,
        "cluster": "heizen",
        "title": "Danfoss-Ventil erkennen: RA (23 mm), RAV (34 mm) oder RAVL?",
        "desc": "Welcher Danfoss-Adapter passt auf deinen Heizkörper? RA (23 mm), RAV (34 mm) und RAVL (26 mm) mit Lineal messen, von M30×1,5 unterscheiden und Fehlkauf vermeiden.",
        "h1": "Danfoss-Ventil erkennen: RA, RAV oder RAVL in 60 Sekunden messen",
        "lead": "Wenn das neue smarte Heizkörperthermostat nicht aufschraubbar ist, sitzt darunter meist ein Danfoss-Klemmventil ohne Außengewinde. Drei Millimetermaße entscheiden über den richtigen Adapter.",
        "diagram": "danfoss-ventil",
        "calc": {
            "id": "danfoss-size-calc",
            "title": "Interaktiver Ventil-Flansch-Rechner (Millimeter → Adaptertyp)",
            "param": "flansch",
            "label": "Gemessener Außendurchmesser am blanken Metallhals (ohne alten Kopf)",
            "options": [
                ("m30", "30 mm mit sichtbarem Außengewinde", "Standard M30 × 1,5 mm (z. B. Heimeier). FRITZ!Smart Thermo 302, tado° X und Homematic IP passen direkt ohne Adapter."),
                ("ra23", "ca. 23 mm glatter Hals mit 4 Kerben + umlaufender Nut", "Danfoss RA (häufigstes Danfoss-Ventil). Benötigt RA-Adapter — ein Messing-Adapter sitzt dauerhaft spielfreier als weiche Kunststoffringe."),
                ("ravl26", "ca. 26 mm glatter Hals mit 4 Kerben", "Danfoss RAVL (mittlere Baugröße). Benötigt RAVL-Adapter; vor dem Kauf prüfen, ob er deinem Thermostat-Set beiliegt."),
                ("rav34", "ca. 34 mm breiter Hals mit 4 Kerben (oft Altbau)", "Danfoss RAV. Benötigt großen RAV-Adapter PLUS die kleine Stiftverlängerung auf dem Ventilstößel, sonst schließt das Ventil nicht!"),
                ("rtl", "Fußboden-Rücklaufventil / Bezeichnung RTL oder FJVR", "Nicht umrüsten! Ein RTL-Ventil regelt die Wassertemperatur der Fußbodenheizung und darf nicht durch ein Raumluft-Funkthermostat ersetzt werden."),
            ],
        },
        "table_caption": "Die vier wichtigsten Ventilanschlüsse in deutschen Wohnungen",
        "table_headers": ["Ventiltyp", "Flansch-Ø außen", "Erkennungsmerkmal", "Benötigter Adapter"],
        "table_rows": [
            ["Standard M30 × 1,5", "ca. 30 mm", "Feines Schraubgewinde außen", "Kein Adapter (Direktmontage)"],
            ["Danfoss RA", "ca. 23 mm", "Glatter Hals, 4 Kerben, Ringnut", "Danfoss-RA-Adapter (Metall empfohlen)"],
            ["Danfoss RAVL", "ca. 26 mm", "Glatter Hals, 4 Kerben", "Danfoss-RAVL-Adapter"],
            ["Danfoss RAV", "ca. 34 mm", "Breiter Hals, 4 Kerben, tiefer Stift", "Danfoss-RAV-Adapter + Stiftverlängerung"],
        ],
        "sections": [
            ("Warum Plastikadapter im Winter oft Fehler E1 / F1 oder leere Batterien auslösen", "Viele Smart-Thermostate legen einfache Kunststoff-Klemmringe für Danfoss RA bei. Sitzt die Klemmschraube minimal schief oder gibt der Kunststoff bei 65 °C Vorlauftemperatur nach, drückt der Stellmotor das Thermostat vom Ventil statt den Stift nach innen — die Heizung bleibt warm und der Motor zieht die Batterien leer. Ein massiver Messing-Adapter von Danfoss RA auf M30 × 1,5 löst dieses Spiel dauerhaft."),
            ("Stiftgängigkeit vor dem Aufsetzen prüfen", "Drücke den kleinen Metallstift in der Ventilmitte vorsichtig mit der flachen Seite eines Löffels oder Münzrandes 2 bis 3 Millimeter hinein: Er muss federnd von selbst zurückkommen. Klemmt der Stift fest, niemals mit einer Zange herausziehen ( er kann aus der Dichtung springen)."),
        ],
        "offers": [
            ("dp", "danfoss-adapter-set", "Metall-Ventiladapter Danfoss RA auf M30 × 1,5", "B0H9Y22N91", "Spielfreier Messing-Sitz für Danfoss RA (23 mm)", "hero"),
            ("dp", "fritz-302", "FRITZ!Smart Thermo 302 (DECT ULE)", "B0G2T5J493", "Direkt für FRITZ!Box ohne Zusatz-Bridge (M30 + RA-Adapter)", "hero"),
            ("dp", "tado-x-head", "tado° Smartes Heizkörper-Thermostat X", "B0CWPHPNFG", "Matter/Thread inkl. 6 Ventiladaptern (RA, RAV, RAVL)", "hero"),
        ],
        "sources": [
            ("https://support.tado.com/de/collections/1979438-installieren-von-tado-fur-die-heizung", "tado° Kompatibilitäts- & Ventiladapter-Unterlagen"),
            ("https://assets.danfoss.com/documents/latest/215970/AB433044178502de-DE0102.pdf", "Danfoss Datenblatt & Ventilgeometrie (PDF)"),
        ],
        "faqs": [
            ("Wie unterscheide ich Danfoss RA, RAV und RAVL ohne Messschieber?", "Halte ein Lineal oder eine 2-Euro-Münze ( knapp 26 mm Durchmesser) vor den Ventilflansch: RA ist mit 23 mm deutlich schmaler als die Münze, RAVL mit 26 mm fast gleich breit, und RAV mit 34 mm deutlich breiter."),
            ("Warum schließt mein Heizkörper trotz montiertem Danfoss-RAV-Adapter nicht?", "Beim großen 34-mm-RAV-Ventil liegt der Ventilstift tiefer. Fehlt die mitgelieferte kleine Kunststoff-Stiftverlängerung auf dem Metallstift, erreicht der Thermostatmotor den Schließpunkt nicht."),
            ("Darf ich als Mieter den Thermostatkopf selbst abschrauben?", "Ja. Beim Abschrauben des Thermostatkopfes tritt kein Heizungswasser aus, weil dahinter das geschlossene Ventil mit dem Federstift sitzt. Bewahre die alten Köpfe für den Auszug auf."),
        ],
    },
    {
        "slug": "luftentfeuchter-schlauch-anschliessen",
        "from_queue": True,
        "cluster": "luftqualitaet",
        "title": "Luftentfeuchter-Schlauch anschließen: Ø, Gefälle & Pumpe",
        "desc": "Dauerablauf am Luftentfeuchter leckfrei anschließen: 10/12 mm Schlauchdurchmesser, durchgehendes Gefälle zum Bodenablauf und wann eine Kondensatpumpe nötig ist.",
        "h1": "Luftentfeuchter-Schlauch anschließen: Durchmesser, Gefälle und häufige Fehler",
        "lead": "Fast jeder Keller-Luftentfeuchter hat hinten eine Schlauchöffnung — doch ohne durchgehendes Gefälle läuft das Wasser trotzdem in den Tank oder tropft am Stutzen.",
        "diagram": "entfeuchter-ablauf",
        "calc": {
            "id": "hose-slope-calc",
            "title": "Dauerablauf-Prüfer: Reicht Schwerkraft oder brauchst du eine Pumpe?",
            "param": "ablauf",
            "label": "Wo befindet sich der Abfluss im Verhältnis zum Schlauchstutzen am Gerät?",
            "options": [
                ("bodenablauf", "Bodenablauf liegt tiefer als der Gerätestutzen (stetiges Gefälle)", "Schwerkraft-Schlauch funktioniert! Schlauch ohne Bauch oder Aufwärtsschleife kürzen und Stutzen-Außendurchmesser (meist 10–12 mm, bei Meaco Arete Gartenschlauch-Adapter im Deckel!) prüfen."),
                ("waschbecken-hoch", "Waschbecken oder Kellerfenster liegt höher als das Gerät", "Normaler Ablaufschlauch funktioniert NICHT bergauf! Entweder Gerät kippsicher erhöht aufstellen (nur wenn Abfluss dann komplett tiefer liegt) oder eine externe Kondensatpumpe nutzen."),
                ("kein-abfluss", "Kein Abfluss im Kellerraum vorhanden", "Im Tankbetrieb arbeiten: Modell mit großem Tank (z. B. 4,8 L) und zuverlässiger Schwimmer-Vollabschaltung wählen."),
            ],
        },
        "table_caption": "Typische Schlauchanschlüsse verbreiteter Luftentfeuchter in Deutschland",
        "table_headers": ["Modellreihe", "Ablauf-Besonderheit laut Anleitung", "Schwerkraft oder Pumpe?"],
        "table_rows": [
            ["MeacoDry Arete One / Two (10L–25L)", "Integrierter Adapter im Tankdeckel für Standard-Gartenschlauch (12,5 mm / 1/2 Zoll)", "Schwerkraft (Arete-Zubehörpumpe optional nachrüstbar)"],
            ["Trotec TTK-Kompressorreihe", "Rückseitiger Steckstutzen (je nach Modell meist 10–12 mm Innendurchmesser in Anleitung prüfen)", "Schwerkraft (stetiges Gefälle Pflicht)"],
            ["Meaco DD8L Junior (Adsorption)", "Seitlicher Schlauchanschluss für Dauerbetrieb im kalten Keller", "Schwerkraft — Schlauch darf nicht abknicken"],
        ],
        "sections": [
            ("Die drei häufigsten Ursachen, warum trotz Schlauch der Tank vollläuft", "Erstens: Ein zu langer Schlauch liegt in einer Welle auf dem Boden — schon ein Luftpolster im aufsteigenden Bogen blockiert das drucklose Tropfwasser. Zweitens: Am Auslass wurde ein Gummistopfen oder Vorstanzdeckel nicht vollständig geöffnet. Drittens: Das Gerät steht leicht nach vorn geneigt statt waagerecht."),
            ("Frostschutz am Schlauchende bedenken", "Führt ein Ablaufschlauch in einen ungeheizten Außenbereich, friert stehendes Kondenswasser bei Minusgraden zu und staut das Wasser zurück ins Gerät. Verlege den Ablauf ausschließlich frostfrei im Innenraum."),
        ],
        "offers": [
            ("dp", "meaco-two-12", "MeacoDry Arete Two 12L (inkl. Gartenschlauch-Adapter)", "B0D2Q8DF1M", "Kein Spezialschlauch nötig — nutzt Standard-1/2-Zoll-Schlauchstück", "hero"),
            ("sku", "trotec-schlauch-10mm", "Kondensatschlauch 10/12 mm (Stutzenmaß vorab prüfen)", "Trotec Kondensatschlauch 10mm TTK", "Passenden Innendurchmesser in der Geräteanleitung ablesen", "inline"),
            ("dp", "tfa-305055", "TFA Thermo-Hygrometer 30.5055.01", "B09T3K8HFN", "Zielwert 50–55 % rF im Keller kontrollieren, statt endlos durchlaufen zu lassen", "inline"),
        ],
        "sources": [
            ("https://www.meaco.com/pages/faqs", "Meaco: Hinweise zu Gartenschlauch-Adapter und Dauerablauf"),
            ("https://www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/schimmel", "Umweltbundesamt: Feuchte & Schimmel vermeiden"),
        ],
        "faqs": [
            ("Welchen Schlauchdurchmesser braucht ein Luftentfeuchter?", "Es gibt kein Einheitsmaß: Viele Geräte nutzen 10 oder 12 Millimeter Innendurchmesser, während die Meaco-Arete-Baureihe einen Adapter für gewöhnlichen 12,5-mm-Gartenschlauch mitbringt. Lies das exakte Maß in der Anleitung deines Modells ab."),
            ("Kann ein normaler Luftentfeuchter das Wasser nach oben ins Waschbecken drücken?", "Nein, ohne integrierte oder externe Kondensatpumpe läuft das Wasser ausschließlich durch Schwerkraft nach unten."),
            ("Warum tropft Wasser neben dem Schlauchstutzen heraus?", "Sitzt der Schlauch zu locker auf dem Kunststoffstutzen, sichere ihn mit einer kleinen Schlauchschelle und kürze ihn so, dass kein Zuggewicht am Stutzen reißt."),
        ],
    },
    {
        "slug": "luftentfeuchter-vereist-im-keller",
        "from_queue": True,
        "cluster": "luftqualitaet",
        "title": "Luftentfeuchter vereist im Keller: 12-°C-Grenze & Abhilfe",
        "desc": "Warum Kompressor-Luftentfeuchter im kalten Keller unter 12 °C vereisen und kaum Wasser ziehen: Abtauautomatik verstehen und Kompressor mit Adsorption vergleichen.",
        "h1": "Luftentfeuchter vereist im Keller: Wann Abtauen normal ist und wann die Bauart falsch ist",
        "lead": "Wenn die Kühlrippen im Winter weiß zufrieren und das Gerät ständig in den Abtaumodus schaltet, ist selten das Kältemittel defekt — meistens ist der Keller schlicht zu kalt für einen Kompressor.",
        "diagram": "keller-temperaturkurve",
        "calc": {
            "id": "frost-cellar-calc",
            "title": "Keller-Temperatur-Diagnose: Vereisung einordnen",
            "param": "kellertemp",
            "label": "Gemessene Dauertemperatur im Kellerraum im Winter",
            "options": [
                ("unter10", "Unter 10 °C (ungeheizter Altbaukeller / Garage)", "Kompressor-Entfeuchter verbringen hier den Großteil der Laufzeit mit Abtauen (z. B. nur ~1,97 L/Tag beim 12L-Gerät bei 10 °C). Für echten Trocknungsbedarf Adsorptionsentfeuchter ohne Kältekreislauf wählen."),
                ("10bis15", "10 °C bis 15 °C (kühler Übergangsbereich)", "Grenzbereich: Luftfilter auf Staub prüfen und 20–30 cm Wandabstand einhalten. Nur Kompressormodelle mit dokumentiertem 10-°C-Messpunkt oder Adsorptionsgerät nutzen."),
                ("ueber16", "Über 16 °C — Gerät vereist trotzdem stark", "Nicht normal! Zuerst Staubfilter reinigen (Luftmangel kühlt den Verdampfer unter 0 °C). Bleibt das Eis bei sauberem Filter in warmem Raum, Gerät ausschalten und Kundendienst prüfen (Verdacht auf Kältemittelverlust)."),
            ],
        },
        "table_caption": "Kompressor vs. Adsorption im kühlen Keller nach Herstellerdaten",
        "table_headers": ["Bauart & Referenzmodell", "Entzug bei 10 °C / 60 % rF", "Leistungsaufnahme", "Vereisungsverhalten"],
        "table_rows": [
            ["Kompressor 12L (MeacoDry Arete Two 12L)", "1,97 L / 24 h", "111 W (bei 10 °C)", "Häufige Abtauphasen unter 12 °C normal"],
            ["Kompressor 20L (MeacoDry Arete One 20L)", "3,40 L / 24 h", "180 W (bei 10 °C)", "Abtauautomatik aktiv, besser ab 15 °C"],
            ["Adsorption (Meaco DD8L Junior)", "ca. 8,0 L / 24 h stabil", "330 W / 650 W", "Kein Kompressor → kein Vereisen bis ca. 1–5 °C"],
            ["Adsorption (Trotec TTR 57 E)", "bis ca. 9,0 L / 24 h Klasse", "bis 730 W", "Rotortechnik für kalte Keller & Garagen"],
        ],
        "sections": [
            ("Erste Sofortprüfung am vorhandenen Gerät: Staubfilter und Wandabstand", "Bevor du ein neues Gerät kaufst, zieh das Ansauggitter ab: Ein zugesetzter Staubfilter halbiert den Luftstrom über die kalten Lamellen. Dadurch fällt die Oberflächentemperatur am Verdampfer selbst bei 17 °C Raumtemperatur unter den Gefrierpunkt. Reinige den Filter trocken oder nach Anleitung und stelle das Gerät frei mit mindestens 20 bis 30 cm Abstand zur Wand auf."),
            ("Warum ein Adsorptionsentfeuchter mehr Watt zieht, im 8-°C-Keller aber kürzer läuft", "Ein Adsorptionsgerät regeneriert sein Trockenrad thermisch (ca. 330 bis 730 Watt), gibt die Wärme als leicht erwärmte Trockenluft in den Keller ab und verliert keine Stunde durch Abtauen. Mit einem Hygrostat-Zielwert von 55 % rF schaltet es nach erreichter Trocknung wieder ab."),
        ],
        "offers": [
            ("dp", "dd8l-junior", "Meaco DD8L Junior Adsorptionsentfeuchter", "B085D9N28F", "Spezialist für kalte Keller unter 12 °C ohne Vereisen", "hero"),
            ("dp", "ttr-57-e", "Trotec TTR 57 E Adsorptionsluftentfeuchter", "B07KQ7XJ43", "Rotor-Entfeuchter für ungeheizte Kellerräume & Garagen", "hero"),
            ("dp", "tp357", "ThermoPro TP357 Bluetooth Thermo-Hygrometer", "B093PT1NL1", "Kellertemperatur & Feuchteverlauf per Bluetooth prüfen", "inline"),
        ],
        "sources": [
            ("https://blog.meaco.com/", "Meaco Fachbeiträge: Kompressor vs. Adsorption bei niedrigen Temperaturen"),
            ("https://www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/schimmel", "Umweltbundesamt: Schimmelleitfaden & Raumklima"),
        ],
        "faqs": [
            ("Ab welcher Temperatur vereist ein Kompressor-Luftentfeuchter?", "Unter etwa 15 °C Raumtemperatur liegen die Kühlrippen im Gerät unter 0 °C, sodass Kondenswasser anfriert. Unter 10 bis 12 °C sinkt die Netto-Entfeuchtungsleistung dadurch stark ab."),
            ("Darf ich Eis an den Kühlrippen mechanisch abkratzen?", "Nein, niemals mit spitzen Gegenständen oder Heißluft an den Lamellen arbeiten — die dünnen Kältemittelleitungen können sofort leckschlagen. Gerät ausschalten und bei Raumtemperatur abtauen lassen."),
            ("Warum vereist mein Luftentfeuchter obwohl das Zimmer 19 °C warm ist?", "Prüfe zuerst den Ansaug-Luftfilter auf Staub und die Luftauslassklappe. Vereist er trotz sauberem Filter im warmen Raum sofort an einer Ecke, deutet das meist auf Kältemittelmangel hin."),
        ],
    },
    {
        "slug": "heizoel-oder-strom-zuheizen-rechner",
        "from_queue": True,
        "cluster": "heizen",
        "title": "Gas/Heizöl oder Strom zuheizen? Einzelraum-Kostenvergleich",
        "desc": "Rechnet sich elektrisches Zuheizen im Homeoffice gegenüber Gas oder Heizöl? Ehrliche kWh-Rechnung: 2.000-W-Raumheizer vs. 80-W-Heizdecke & 600-W-Infrarot.",
        "h1": "Heizöl, Gas oder Strom: Wann sich elektrisches Zuheizen rechnet — und wann es teuer wird",
        "lead": "Eine Kilowattstunde Haushaltsstrom kostet in Deutschland meist das Drei- bis Vierfache einer Kilowattstunde aus Gas oder Heizöl. Sparen kann Strom deshalb nur über die kleinere beheizte Zone, nie über den gleichen Raum.",
        "calc": {
            "id": "zuheizen-calc",
            "title": "Zonenwärme vs. Raumheizung: 4-Stunden-Homeoffice-Vergleich",
            "param": "zone",
            "label": "Wie möchtest du 4 Stunden am Schreibtisch überbrücken (Beispiel 0,32 €/kWh Strom)?",
            "options": [
                ("heizdecke-80w", "Körpernahe Wärme: Heizdecke / Fußwärmer (~80 W, taktend ~50 W)", "Verbrauch in 4 h: ca. 0,20 bis 0,32 kWh (≈ 0,06 – 0,10 €). Wirtschaftlichste Lösung, wenn die Zentralheizung auf 17–18 °C Grundtemperatur abgesenkt bleibt."),
                ("ir-600w", "Gerichtetes Infrarotpaneel am Schreibtisch (600 W mit Thermostat)", "Volllast 4 h = 2,4 kWh (≈ 0,77 € bei 32 ct/kWh), mit Steckdosenthermostat getaktet oft 1,2–1,6 kWh. Sinnvoll für 1 Arbeitsplatz, nicht als Dauerheizung für die ganze Wohnung."),
                ("heizluefter-2000w", "2.000-W-Heizlüfter zum Hochheizen des ganzen Zimmers", "Volllast 4 h = bis zu 8,0 kWh (≈ 2,56 € pro Vormittag!). Fast immer deutlich teurer als der normale Heizkörper mit Gas oder Heizöl."),
            ],
        },
        "table_caption": "Energievergleich für 4 Stunden Nutzung bei 0,32 €/kWh Strom vs. 0,11 €/kWh Gas/Öl-Wärme",
        "table_headers": ["Szenario", "Typische Leistung", "Energie in 4 Stunden", "Richtwert Kosten (Beispieltarif)"],
        "table_rows": [
            ["Heizdecke am Arbeitsplatz", "60 – 100 W (getaktet)", "ca. 0,2 – 0,35 kWh Strom", "ca. 0,06 – 0,11 €"],
            ["Infrarotpaneel am Platz (mit Thermostat)", "600 W (getaktet ~60 %)", "ca. 1,4 kWh Strom", "ca. 0,45 €"],
            ["Heizlüfter ganzer Raum", "2.000 W (getaktet ~65 %)", "ca. 5,2 kWh Strom", "ca. 1,66 €"],
            ["Zentralheizung 1 Zimmer +3 K (Gas/Öl)", "ca. 800 W Wärmebedarf", "ca. 3,2 kWh Brennstoff", "ca. 0,35 €"],
        ],
        "sections": [
            ("Der häufigste Rechenfehler: 1 Liter Heizöl enthält ca. 9,8 kWh Heizwert", "Wer 1,00 Euro pro Liter Heizöl zahlt, zahlt inklusive Anlagenverlusten grob 11 bis 13 Cent pro Kilowattstunde Wärme. Bei 32 Cent Strompreis müsste man also die komplette Wohnung drei Grad kühler lassen und nur den eigenen Sitzplatz gezielt mit wenigen Hundert Watt erwärmen, damit unterm Strich überhaupt eine Ersparnis entsteht."),
            ("Schimmelgrenze bei abgesenkter Grundheizung beachten", "Kühle Wohnräume im Winter nicht unter 16 °C aus und behalte die relative Luftfeuchte an Außenwänden mit einem Hygrometer unter 60 Prozent — sonst frisst ein Feuchteschaden jede Heizkostenersparnis sofort auf."),
        ],
        "offers": [
            ("dp", "pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Echten kWh-Verbrauch deines Zuheizers über 1 Woche messen", "hero"),
            ("dp", "ir600", "Könighaus Infrarotheizung 600 W (P-Serie)", "B0BWFPKH28", "Gezielte Strahlungswärme am Arbeitsplatz (mit Thermostat kombinieren)", "hero"),
            ("dp", "steckdosen-thermostat", "Brennenstuhl Steckdosenthermostat", "B0193J499Q", "Schaltet Infrarotpaneel bei erreichter Zieltemperatur automatisch ab", "inline"),
        ],
        "sources": [
            ("https://www.co2online.de/energie-sparen/heizenergie-sparen/", "co2online: Heizkosten & elektrisches Zuheizen im Vergleich"),
            ("https://www.verbraucherzentrale.de/wissen/energie/heizen-und-warmwasser", "Verbraucherzentrale: Heizen mit Strom als Zusatzheizung"),
        ],
        "faqs": [
            ("Ist Heizen mit Strom billiger als mit Heizöl oder Gas?", "Pro Kilowattstunde Wärme ist Netzstrom fast immer deutlich teurer als Gas oder Heizöl. Elektrische Wärme spart nur dann Geld, wenn statt eines ganzen Raumes kurzzeitig nur der Körper oder Arbeitsplatz mit kleiner Wattzahl gewärmt wird."),
            ("Wie viel kWh steckt in einem Liter Heizöl EL?", "Ein Liter Heizöl Extra Leicht hat einen Heizwert von rund 9,8 Kilowattstunden; je nach Kesselwirkungsgrad kommen davon etwa 8 bis 9,3 kWh im Raum an."),
            ("Wie weit darf ich ungenutzte Räume absenken?", "Fachstellen wie Verbraucherzentrale und Umweltbundesamt raten im Winter meist zu mindestens 16 °C Grundtemperatur bei geschlossenen Türen zu wärmeren Nachbarräumen."),
        ],
    },
    {
        "slug": "heizluefter-riecht-verbrannt",
        "from_queue": True,
        "cluster": "heizen",
        "title": "Heizlüfter riecht verbrannt: Staub oder Defekt? Sicherheits-Check",
        "desc": "Heizlüfter riecht nach dem Einschalten verbrannt oder nach Plastik? Staub nach Sommerpause sicher von Kabelschaden und Überhitzung unterscheiden.",
        "h1": "Heizlüfter riecht verbrannt: Harmloser Hausstaub oder gefährlicher Defekt?",
        "lead": "Beim ersten Einschalten im Herbst riechen viele Heizlüfter kurz streng. Entscheidend ist, ob Hausstaub am Heizelement verdampft oder ob Kunststoff, Stecker und Lüftermotor betroffen sind.",
        "calc": {
            "id": "smell-triage-calc",
            "title": "Sicherheits-Diagnose nach Geruch & Beobachtung",
            "param": "symptom",
            "label": "Was genau beobachtest du am Gerät?",
            "options": [
                ("rauch-plastik", "Sichtbarer Rauch, verschmorter Plastikgeruch, heißer Stecker oder langsamer Lüfter", "SOFORT AUSSCHALTEN & Netzstecker ziehen! Gerät nicht öffnen und nicht weiterbetreiben — Brandgefahr durch Lagerschaden, Kontaktwiderstand oder schmelzendes Gehäuse."),
                ("herbst-staub", "Kurzer staubiger Geruch nach monatelanger Pause, Lüfter läuft frei, Stecker bleibt kühl", "Ausstecken, vollständig abkühlen lassen und Ansauggitter außen vorsichtig trocken absaugen. Verschwindet der Geruch nach wenigen Minuten am offenen Fenster unter Aufsicht nicht, Betrieb einstellen."),
                ("neugeraet", "Fabrikneues Gerät in den ersten 10–15 Betriebsminuten", "Produktionsrückstände können laut vielen Herstelleranleitungen beim allerersten Aufheizen kurz ausdampfen — nur bei geöffnetem Fenster unter Aufsicht testen. Bei Rauch oder Steckerwärme sofort abbrechen."),
            ],
        },
        "table_caption": "Prüfreihenfolge bei Geruch am Heizlüfter (immer zuerst Stecker ziehen bei Unsicherheit)",
        "table_headers": ["Anzeichen", "Wahrscheinliche Ursache", "Richtige Reaktion"],
        "table_rows": [
            ["Stecker oder Steckdose wird heiß / verfärbt", "Übergangswiderstand oder Mehrfachsteckdose überlastet", "Sofort ausstecken, Wandsteckdose vom Elektriker prüfen lassen"],
            ["Lüfterrad dreht gar nicht oder schleift", "Motorlager blockiert → Heizelement überhitzt", "Nicht weiter nutzen, keine Eigenreparatur am Hochvoltgerät"],
            ["Kurzer Staubgeruch zum Saisonstart", "Hausstaub auf Keramik-/Drahtregister", "Abgekühlt & ausgesteckt Ansauggitter außen absaugen"],
        ],
        "sections": [
            ("Warum Mehrfachsteckdosen eine häufige Geruchsquelle sind", "Ein 2.000-Watt-Heizlüfter zieht fast 9 Ampere Dauerstrom. Alte oder billige Steckdosenleisten erwärmen sich an den Federkontakten stark und riechen fischig oder nach verschmortem Kunststoff — der Geruch kommt dann aus der Leiste, nicht aus dem Heizer. Betreibe Heizlüfter immer direkt an einer intakten Wandsteckdose."),
            ("Keramik-PTC vs. offener Glühdraht", "Offene Heizdrähte werden punktuell deutlich heißer als selbstregelnde Keramik-Heizelemente (PTC), weshalb Staubpartikel auf Glühdrähten schneller versengen. Trotzdem gilt auch bei Keramikheizern: Staubgitter vor jeder Heizsaison trocken reinigen und Gerät staubgeschützt einlagern."),
        ],
        "offers": [
            ("dp", "pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Leistungsaufnahme prüfen (direkt in Wandsteckdose bis max. 3.680 W)", "inline"),
            ("sku", "stadler-anna-keramik", "Stadler Form Anna Keramik-Heizlüfter", "Stadler Form Anna Keramik Heizlüfter", "Keramik-PTC-Heizelement mit Kippschutz & Thermostat", "hero"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/energie/heizen-und-warmwasser", "Verbraucherzentrale: Sicherer Umgang mit elektrischen Direktheizgeräten"),
        ],
        "faqs": [
            ("Wie lange darf ein Heizlüfter nach der Sommerpause nach Staub riechen?", "Nach dem äußeren Absaugen des abgekühlten, ausgesteckten Gitters sollte ein leichter Staubgeruch bei offenem Fenster innerhalb weniger Minuten merklich abklingen. Hält er an oder wird stechend, zieh sofort den Stecker."),
            ("Darf ich das Gehäuse aufschrauben, um innen Staub zu entfernen?", "Nein. Öffne kein netzbetriebenes Heizgerät — beschädigte Isolierungen oder falsch sitzende Temperaturbegrenzer erzeugen akute Stromschlag- und Brandgefahr."),
            ("Warum riecht es fischig in der Nähe der Steckdose?", "Ein fischiger, beißender Geruch an Steckdosen oder Steckern ist ein klassisches Warnsignal für überhitzenden Duroplast-Kunststoff durch schmorende Kontakte: sofort Stromkreis abschalten."),
        ],
    },
    {
        "slug": "waermepumpentrockner-filter-reinigen-stromverbrauch",
        "from_queue": True,
        "cluster": "energie-sparen",
        "title": "Wärmepumpentrockner dauert ewig: Sieb, Kondensator & kWh",
        "desc": "Wärmepumpentrockner trocknet schlecht oder läuft 4 Stunden? Flusensieb, Sockelfilter und Wärmetauscher prüfen und den Mehrverbrauch in kWh nachmessen.",
        "h1": "Wärmepumpentrockner braucht immer länger: Filterpflege und Stromverbrauch prüfen",
        "lead": "Anders als alte Ablufttrockner arbeitet ein Wärmepumpentrockner mit niedrigen Prozesstemperaturen und empfindlichem Luftkreislauf. Setzen sich feine Waschmittelreste im Sieb ab, steigen Laufzeit und kWh-Verbrauch deutlich.",
        "diagram": "waesche-kosten",
        "calc": {
            "id": "dryer-drift-calc",
            "title": "Mehrverbrauch-Rechner bei verlängerten Trockengängen",
            "param": "mehrkwh",
            "label": "Gemessener Mehrverbrauch pro Ladung bei 150 Trockengängen im Jahr (0,32 €/kWh)",
            "options": [
                ("sauber", "Normalzustand (~1,5 kWh / Ladung, Siebe & Lamellen frei)", "Jahresverbrauch bei 150 Ladungen: ca. 225 kWh (≈ 72 €/Jahr bei 32 ct/kWh). Flusensieb nach jedem Durchgang reinigen."),
                ("plus05", "+0,5 kWh Mehrverbrauch je Ladung (Siebporen durch Weichspülerfilm zu)", "Mehrkosten: +75 kWh/Jahr (≈ +24 € jedes Jahr) plus deutlich längere Programmlaufzeit. Flusensieb unter warmem Wasser mit weicher Bürste auf Durchlässigkeit testen!"),
                ("plus10", "+1,0 kWh Mehrverbrauch oder feuchte Wäsche (Sockel/Wärmetauscher dicht)", "Mehrkosten: +150 kWh/Jahr (≈ +48 €/Jahr) und Kompressor-Dauerbelastung. Untere Wartungsklappe und Feuchtesensor in der Trommel gemäß Anleitung reinigen."),
            ],
        },
        "table_caption": "Drei Engstellen im Wärmepumpentrockner (gemäß Bosch WTH / WQG Pflegeprinzip)",
        "table_headers": ["Bauteil", "Empfohlenes Intervall", "Unsichtbare Fehlerquelle"],
        "table_rows": [
            ["Zweiteiliges Tür-Flusensieb", "Nach jedem Trockengang", "Weichspüler-Film macht das feine Gewebe wasserundurchlässig — Wassertropfentest machen!"],
            ["Feuchtesensor-Metallstreifen (in der Trommel)", "Alle paar Wochen", "Kalk-/Weichspülerbelag meldet „trocken“ zu früh oder verfälscht die Restzeit"],
            ["Untere Wartungsklappe / Wärmetauscher", "Nach Geräteanzeige / Anleitung", "Verbogene Lamellen oder feuchte Flusenmatte bremsen den Wärmeübergang"],
        ],
        "sections": [
            ("Der 5-Sekunden-Wassertest am Flusensieb", "Ein Flusensieb kann optisch völlig fusselfrei aussehen und trotzdem kaum noch Luft durchlassen: Halte das herausgenommene Sieb waagerecht unter den Wasserhahn. Steht das Wasser wie in einer Schale auf dem feinen Netz, haben Waschmittel und Weichspüler die Poren versiegelt. Reinige es mit warmem Wasser und einer weichen Spülbürste und setze es erst vollständig getrocknet wieder ein."),
            ("Aufstellraum im Winter nicht zu kalt werden lassen", "Steht der Wärmepumpentrockner in einem 6 °C kalten Waschkeller, dauert die Aufwärmphase des geschlossenen Wärmepumpenkreises erheblich länger. Beachte die Mindest-Raumtemperatur in der Bedienungsanleitung (oft ab ca. 5 bis 10 °C aufwärts, optimal 15–25 °C)."),
        ],
        "offers": [
            ("dp", "pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Vorher/Nachher-kWh einer Trocknerladung nach der Siebreinigung messen", "hero"),
            ("sku", "bosch-wqg235d00", "Bosch Serie 6 Wärmepumpentrockner WQG235D00", "Bosch WQG235D00 Waermepumpentrockner", "8 kg Wärmepumpentrockner mit EasyClean-Filter", "card"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/energie/strom-sparen", "Verbraucherzentrale: Wäschetrockner sparsam nutzen & pflegen"),
            ("https://www.co2online.de/energie-sparen/strom-sparen/", "co2online: Stromverbrauch von Wäschetrocknern"),
        ],
        "faqs": [
            ("Warum bricht mein Wärmepumpentrockner zu früh ab, obwohl die Wäsche noch klamm ist?", "Meist liegt ein dünner Kalk- oder Weichspülerbelag auf den beiden Metall-Feuchtesensoren vorn innen unter der Trommelöffnung. Wische die Sensorflächen mit einem leicht feuchten Tuch ohne Scheuermittel ab."),
            ("Darf ich die Aluminiumlamellen unten am Wärmetauscher mit einer harten Bürste schrubben?", "Sei extrem vorsichtig: Die dünnen Metalllamellen verbiegen sehr leicht. Nutze nur die in der Anleitung deines Modells freigegebene weiche Reinigungsmethode in Lamellenrichtung."),
            ("Senkt starkes Schleudern in der Waschmaschine den Trocknerstrom?", "Ja, ganz erheblich: Wäsche mit 1.400 statt 800 Umdrehungen enthält deutlich weniger Restwasser, was Trocknungszeit und Stromverbrauch pro Ladung spürbar reduziert."),
        ],
    },
    {
        "slug": "fritz-smart-thermo-302-batterie-leer",
        "from_queue": True,
        "cluster": "heizen",
        "title": "FRITZ!Smart Thermo 302 Batterie schnell leer: 5 Ursachen",
        "desc": "FRITZ!Smart Thermo 302 (DECT 302) meldet nach wenigen Wochen leere Batterien? Ventilsitz, Danfoss-Adapterspiel, Batteriespannung (1,5 V AA) und Stellwege prüfen.",
        "h1": "FRITZ!Smart Thermo 302 Batterie schnell leer: Die 5 häufigsten Ursachen am Heizkörper",
        "lead": "Das E-Paper-Display und DECT ULE sind extrem sparsam — leeren sich die drei AA-Batterien trotzdem in wenigen Wochen, arbeitet fast immer der Stellmotor gegen einen mechanischen Fehler am Ventil.",
        "diagram": "danfoss-ventil",
        "calc": {
            "id": "fritz302-batt-calc",
            "title": "Schnelldiagnose für hohen Batterieverbrauch am FRITZ! 302",
            "param": "ursache",
            "label": "Welche Beobachtung trifft auf deinen Heizkörper zu?",
            "options": [
                ("akku-12v", "Wiederaufladbare 1,2-V-NiMH-Akkus statt 1,5-V-Alkaline-Batterien eingelegt", "Häufigster Fehlalarm! NiMH-Akkus starten bei ~1,25 V statt 1,5 V — die Batteriewarnung schlägt deshalb viel zu früh an. AVM sieht 3 × AA 1,5 V Alkaline-Mignon-Zellen vor."),
                ("danfoss-plastik", "Montiert auf Danfoss-RA-Ventil mit Kunststoffadapter", "Rutscht der Plastikring minimal oder sitzt schräg, fährt der Motor bei jeder Kalibrierung mit Maximalkraft bis in den Anschlag. Auf festen Messing-RA-Adapter umrüsten und Montagefahrt neu starten."),
                ("schwergaengig", "Heizkörper brummt beim Stellen oder Ventilstift klemmt", "Thermostat abnehmen und Ventilstift auf leichten Federweg (2–3 mm) prüfen. Ein schwergängiges Altventil kostet bei jedem Schaltzyklus ein Vielfaches an Motorstrom."),
            ],
        },
        "table_caption": "Prüfliste bei vorzeitiger Batteriemeldung am FRITZ!Smart Thermo 302",
        "table_headers": ["Prüfpunkt", "Soll-Zustand", "Typischer Stromfresser"],
        "table_rows": [
            ["Zellentyp (3 × AA)", "3 neue 1,5-V-Alkaline-Batterien gleichen Typs", "1,2-V-Akkus oder gemischte Alt-/Neuzellen"],
            ["Adapter & Überwurfmutter", "Fest und plan am Ventilflansch verschraubt", "Wackelnder Kunststoff-RA-Adapter → Dauer-Nachregeln"],
            ["Schaltplan in der FRITZ!Box", "2–4 sinnvolle Heizzeiten pro Tag", "Zu häufige große Temperatursprünge im Stundentakt"],
        ],
        "sections": [
            ("Warum ein einziger Millimeter Adapterspiel die Laufzeit halbiert", "Bei der Adaptierfahrt vermisst der FRITZ!Smart Thermo 302 den exakten Öffnungs- und Schließpunkt des Ventilstifts. Gibt ein Kunststoffadapter unter dem Druck der Ventilfeder leicht nach, stimmt der gespeicherte Endpunkt nach wenigen Tagen nicht mehr: Der Stellmotor drückt immer wieder nach, bis die Batterien einbrechen."),
            ("Fenster-auf-Erkennung und Zugluft prüfen", "Hängt der Heizkörper direkt unter einem dauerhaft gekippten Fenster, erkennt der Temperatursensor ständig kalte Fallluft und fährt das Ventil im Wechsel zu und wieder auf. Kurzes Stoßlüften spart sowohl Heizenergie als auch Stellfahrten."),
        ],
        "offers": [
            ("dp", "danfoss-adapter-set", "Massiver Messing-Adapter Danfoss RA auf M30 × 1,5", "B0H9Y22N91", "Verhindert Adapterspiel und unnötige Stellfahrten an RA-Ventilen", "hero"),
            ("dp", "fritz-302", "AVM FRITZ!Smart Thermo 302", "B0G2T5J493", "Ersatz- oder Zusatzregler für FRITZ!Box mit DECT-Basis", "hero"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/energie/heizen-und-warmwasser", "Verbraucherzentrale: Smarte Heizkörperthermostate richtig montieren & nutzen"),
        ],
        "faqs": [
            ("Darf ich 1,2-Volt-Akkus im FRITZ!Smart Thermo 302 verwenden?", "Wiederaufladbare 1,2-V-NiMH-Akkus haben von Anfang an eine niedrigere Zellenspannung als 1,5-V-Alkaline-Batterien, wodurch die Batterie-leer-Anzeige deutlich früher auslöst und das Drehmoment am strengen Ventil sinken kann."),
            ("Muss ich nach einem Adapterwechsel die Montagefahrt wiederholen?", "Ja. Jede Änderung am Adapter oder Sitz verändert den Hubweg in Millimetern — führe nach dem Festziehen immer die erneute Anpassungsfahrt am Regler aus."),
            ("Braucht der FRITZ!Smart Thermo 302 eine eigene Smart-Home-Bridge?", "Nein, er funkt per DECT ULE direkt mit einer vorhandenen FRITZ!Box mit integrierter DECT-Basis."),
        ],
    },
    {
        "slug": "steckdosenthermostat-infrarotheizung-einstellen",
        "from_queue": True,
        "cluster": "heizen",
        "title": "Steckdosenthermostat für Infrarotheizung richtig einstellen",
        "desc": "Infrarotheizung mit Steckdosenthermostat regeln: Richtiger Messort ohne Eigenwärme-Stau, 16-A-Schaltlast (max. 3.500 W) und realistische Zieltemperatur.",
        "h1": "Steckdosenthermostat für Infrarotheizung einstellen: Messort, Schaltlast & Taktung",
        "lead": "Ohne Thermostat läuft ein 600-Watt-Infrarotpaneel ungebremst durch. Sitzt das Steckdosenthermostat jedoch direkt unter dem heißen Paneel, schaltet es viel zu früh wieder ab.",
        "calc": {
            "id": "ir-thermostat-calc",
            "title": "Schaltlast- & Stromkreis-Check (16 A / 230 V Haushaltskreis)",
            "param": "irwatt",
            "label": "Gesamtleistung der am Steckdosenthermostat angeschlossenen Infrarotheizung",
            "options": [
                ("300-600w", "300 W bis 600 W (einzelnes Schreibtisch- oder Badpaneel)", "ca. 1,3 – 2,6 A Stromaufnahme: Hohe Reserve an einer regulären 16-A-Wandsteckdose (3.500 W Orientierungsgrenze). Ideal für ein einzelnes Steckdosenthermostat."),
                ("800-1200w", "800 W bis 1.200 W (großes Wand- oder Deckenpaneel)", "ca. 3,5 – 5,2 A: Ausschließlich direkt in eine Wandsteckdose stecken (keine Mehrfachleiste) und maximale Ohmsche Schaltlast des Thermostats (meist max. 3.500/3.680 W) prüfen."),
                ("ueber2000w", "Mehrere Paneele zusammen über 2.000 W an einem Kreis", "Vorsicht: Keine zwei Paneele über Verteilerstecker an ein einzelnes Steckdosenthermostat hängen! Gleichzeitige Verbraucher am selben 16-A-Sicherungsautomaten (z. B. Wasserkocher/Föhn) mitzählen."),
            ],
        },
        "table_caption": "Drei Einstellregeln für sauberes Takten am Steckdosenthermostat",
        "table_headers": ["Einstellung", "Empfohlene Praxis", "Häufiger Fehler"],
        "table_rows": [
            ["Position des Fühlers", "Frei im Raum außerhalb des direkten Strahlungskegels, nicht direkt über/unter dem Paneel", "Steckdose sitzt 10 cm unter dem Paneel → Stauwärme verfälscht Messung"],
            ["Zieltemperatur Zonenwärme", "19 – 20 °C Luftziel (Strahlungswärme wirkt am Körper bereits wärmer)", "24 °C eingestellt → Paneel läuft stundenlang ohne Pause auf 100 %"],
            ["Wiederanlauf-Verhalten", "Prüfen, dass das Paneel keinen elektronischen Taster hat, der nach Stromtrennung auf Standby fällt", "Paneel mit Soft-Touch ohne Memory bleibt nach dem ersten Abschalten kalt"],
        ],
        "sections": [
            ("Wichtig vor dem Kauf: Hat dein Infrarotpaneel einen mechanischen Ein-Zustand?", "Ein Zwischenstecker-Thermostat schaltet die 230-Volt-Zuleitung komplett ein und aus. Das funktioniert nur mit Infrarotpaneelen ohne eigene Elektronik oder mit echter Memory-Funktion nach Spannungsunterbrechung (wie klassischen Könighaus-Standardpaneelen). Geräte, die nach jedem Einstecken erst einen Knopf am Rahmen verlangen, wachen nach der ersten Pause nicht wieder auf."),
            ("Lufttemperatur vs. gefühlte Strahlungswärme", "Ein Steckdosenthermostat misst die Lufttemperatur an der Wandsteckdose, während das Infrarotpaneel vor allem angestrahlte Oberflächen und Personen erwärmt. Sitzt du 1,2 Meter vor dem Paneel, spürst du die Wärme bereits nach wenigen Minuten, auch wenn die Raumluft an der Wand erst bei 19 °C liegt."),
        ],
        "offers": [
            ("dp", "steckdosen-thermostat", "Brennenstuhl Steckdosenthermostat", "B0193J499Q", "Zwischenstecker-Regler für Paneele ohne integrierte Elektronik", "hero"),
            ("dp", "ir600", "Könighaus Infrarotheizung 600 W", "B0BWFPKH28", "Direkt über externes Steckdosenthermostat schaltbar", "hero"),
            ("dp", "pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Tatsächliche Einschaltdauer (kWh/Tag) kontrollieren", "inline"),
        ],
        "sources": [
            ("https://www.verbraucherzentrale.de/wissen/energie/heizen-und-warmwasser", "Verbraucherzentrale: Infrarotheizung & Regelung einordnen"),
        ],
        "faqs": [
            ("Funktioniert jedes Infrarotpaneel an einem externen Steckdosenthermostat?", "Nur Paneele, die sofort wieder heizen, sobald der Strom an der Steckdose eingeschaltet wird. Modelle mit bereits eingebautem Funk-Empfänger sollten über ihren eigenen Systemthermostat geregelt werden."),
            ("Warum schaltet das Steckdosenthermostat alle 3 Minuten aus und wieder ein?", "Sitzt die Steckdose direkt unter oder hinter dem Paneel, erhitzt sich die Wand lokal sehr schnell und kühlt ebenso rasch wieder ab. Nutze dann ein Funk-Thermostat-Set mit frei aufstellbarem Raumfühler."),
            ("Darf ich eine Verlängerungsschnur zwischen Steckdosenthermostat und Heizung stecken?", "Prüfe zwingend die Sicherheitsvorgaben beider Hersteller: Viele Heizgeräte-Anleitungen untersagen Verlängerungskabel und Mehrfachsteckdosen wegen Überhitzungsgefahr."),
        ],
    },
    {
        "slug": "trockene-heizungsluft-unter-30-prozent",
        "from_queue": True,
        "cluster": "luftqualitaet",
        "title": "Trockene Heizungsluft unter 30 %: Messen & richtig befeuchten",
        "desc": "Relative Luftfeuchtigkeit im Winter unter 30 %? Warum kalte Außenluft beim Aufheizen trocken wird, Messfehler ausschließen und Verdunster hygienisch wählen.",
        "h1": "Trockene Heizungsluft unter 30 %: Erst Messort prüfen, dann Befeuchter-Bauart wählen",
        "lead": "Wenn das Hygrometer bei Frost draußen plötzlich 26 oder 28 % anzeigt, liegt das an reiner Physik: Kalte Winterluft trägt kaum Wasserdampf und fällt beim Aufwärmen auf 21 °C stark in der relativen Feuchte.",
        "calc": {
            "id": "dry-air-calc",
            "title": "Raumfeuchte-Einordnung im deutschen Winter (20–21 °C Wohnraum)",
            "param": "rhband",
            "label": "Gemessene relative Luftfeuchtigkeit in der Raummitte (fern vom Heizkörper)",
            "options": [
                ("unter30", "Dauerhaft unter 30 % rF über mehrere Frosttage", "Sehr trockene Raumluft (Schleimhäute, Holzparkett & Musikinstrumente beachten). Zuerst prüfen, ob Fenster dauergekippt sind (Dauerlüften trocknet im Frost extrem aus!); danach ggf. Kaltverdunster mit Hygrostat auf 40–45 % begrenzen."),
                ("30bis40", "30 % bis 40 % rF an kalten Wintertagen", "An strengen Frosttagen in gut gelüfteten Wohnungen häufig normal und bauphysikalisch unkritisch gegen Schimmel. Oft genügen kurzes Stoßlüften statt Kippfenster und leicht reduzierte Überheizung."),
                ("40bis60", "40 % bis 60 % rF", "Idealer Orientierungsbereich im Wohnraum — kein Luftbefeuchter nötig! Über 55–60 % an kalten Außenwänden steigt im Altbau bereits das Kondensat- und Schimmelrisiko."),
            ],
        },
        "table_caption": "Befeuchter-Bauarten nach Hygieneaufwand und Überfeuchtungsrisiko",
        "table_headers": ["Bauart", "Funktionsprinzip", "Wichtigste Grenze im Alltag"],
        "table_rows": [
            ["Kaltverdunster (Filtermatte)", "Lüfter führt Raumluft durch feuchte Verdunstermatte", "Selbstbegrenzend, kein weißer Kalknebel — Filtermatten regelmäßig wechseln"],
            ["Ultraschall-Vernebler", "Zerstäubt Wassertröpfchen samt gelöstem Kalk in die Luft", "Bei hartem Leitungswasser feiner weißer Kalkstaub; hohe Wasserhygiene-Disziplin nötig"],
            ["Nasse Schale auf Heizkörper", "Offenes stehendes warmes Wasser", "Geringe Leistung, aber Keimrisiko bei stehendem lauwarmem Wasser"],
        ],
        "sections": [
            ("Vorsicht im Altbau: Warum 45 % im Winter sicherer sind als 55 %", "Wer im Januar einen Luftbefeuchter unkontrolliert auf 55 oder 60 Prozent hochregelt, riskiert an ungedämmten Außenwänden und Fensterlaibungen sofort Tauwasser: Luft mit 21 °C und 55 % rF hat einen Taupunkt von rund 11,6 °C — jede kältere Fensterecke wird nass. Ein Zielbereich von 40 bis maximal 45 Prozent an Frosttagen schont die Atemwege, ohne die Bausubstanz zu gefährden."),
            ("Kippfenster-Falle bei Minusgraden", "Ein dauerhaft gekipptes Schlafzimmerfenster tauscht bei −2 °C ununterbrochen feuchte Innenluft gegen extrem trockene Außenluft (weniger als 4 Gramm Wasser pro Kubikmeter). Schließe gekippte Fenster und lüfte stattdessen 2- bis 3-mal täglich kurz für 5 Minuten quer."),
        ],
        "offers": [
            ("dp", "tfa-305055", "TFA Thermo-Hygrometer 30.5055.01", "B09T3K8HFN", "Zuerst echten Tagesverlauf fernab der Heizung messen", "hero"),
            ("sku", "stadler-oskar-little", "Stadler Form Oskar little Kaltverdunster", "Stadler Form Oskar little Luftbefeuchter", "Verdunsterprinzip ohne Kalknebel (Ersatzkassetten O-030 einplanen)", "hero"),
        ],
        "sources": [
            ("https://www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/innenraumluft", "Umweltbundesamt: Innenraumluft & Luftfeuchtigkeit"),
            ("https://www.verbraucherzentrale.de/wissen/energie/heizen-und-warmwasser/richtig-heizen-und-lueften-so-geht-es-effizient-10426", "Verbraucherzentrale: Richtig heizen und lüften im Winter"),
        ],
        "faqs": [
            ("Ab wann ist Heizungsluft im Winter wirklich zu trocken?", "Fällt die relative Luftfeuchtigkeit fernab vom Heizkörper über mehrere Tage unter etwa 30 Prozent, empfinden viele Menschen trockene Schleimhäute oder gereizte Augen; für Massivholz und Parkett nennen Hersteller oft 40 bis 60 Prozent als Wohlfühlband."),
            ("Warum zeigt mein Hygrometer auf dem Fensterbrett über der Heizung 20 % an?", "Direkt im aufsteigenden Warmluftstrom über dem Heizkörper ist die Luft mehrere Grad wärmer als im Raum und dadurch lokal viel trockener. Miss in etwa 1 bis 1,5 Metern Höhe an einer Innenwand oder in der Raummitte."),
            ("Darf ich ätherische Öle direkt in den Wassertank eines Luftbefeuchters geben?", "Nur wenn der Hersteller ein eigenes Duftfach ausdrücklich dafür vorsieht — direkt im Tank greifen Öle oft den Kunststoff an und verkleben Verdunstermatten."),
        ],
    },
    {
        "slug": "standby-stromfresser-messen-checkliste",
        "from_queue": True,
        "cluster": "energie-sparen",
        "title": "Standby-Stromfresser messen: 7-Tage-Checkliste & Watt-Rechner",
        "desc": "1 Watt Dauerlast = 8,76 kWh pro Jahr: Versteckte Standby-Stromfresser (Router-Zubehör, TV-Soundbar, Gaming-PC, Zirkulation) mit Messgerät finden & hochrechnen.",
        "h1": "Standby-Stromfresser im Haushalt messen: Die 7-Tage-Checkliste mit echter Watt-Formel",
        "lead": "Moderne EU-Neugeräte dürfen im reinen Aus-Zustand oft nur 0,5 Watt ziehen — doch Netzwerk-Bereitschaft, Schnellstart-Modi am Fernseher und alte Netzteile summieren sich schnell auf 30 bis 80 Watt Dauerlast.",
        "calc": {
            "id": "standby-watt-calc",
            "title": "Dauerlast-Hochrechner (1 W × 8.760 h = 8,76 kWh/Jahr)",
            "param": "dauerwatt",
            "label": "Am Steckdosenmessgerät abgelesene Ruheleistung (24/7 Dauerbetrieb bei 0,32 €/kWh)",
            "options": [
                ("2w", "1 bis 3 Watt (moderner Einzel-Standby)", "ca. 8,8 – 26,3 kWh/Jahr (≈ 2,80 – 8,40 €/Jahr). Eine eigene Funksteckdose verbraucht selbst ~0,5–1 W und lohnt sich hier kaum."),
                ("15w", "15 Watt (TV mit Schnellstart + Soundbar / Spielekonsole im Instant-On)", "ca. 131 kWh/Jahr (≈ 42 €/Jahr allein fürs Nichtstun). Im Gerätemenü Schnellstart / Netzwerk-Wakeup deaktivieren oder schaltbare Leiste nutzen!"),
                ("45w", "45 Watt (alter AV-Receiver, NAS, Aquarium-/Zirkulations- oder Server-Ecke)", "ca. 394 kWh/Jahr (≈ 126 €/Jahr). Zeitsteuerung prüfen oder mit 24-Stunden-kWh-Messung (taktende Geräte!) verifizieren."),
            ],
        },
        "table_caption": "Welche Geräte du schalten darfst — und welche NICHT vom Netz getrennt werden sollten",
        "table_headers": ["Gerätegruppe", "Typischer Befund", "Schaltbare Steckerleiste sinnvoll?"],
        "table_rows": [
            ["TV-Ecke, Monitor, Drucker, PC-Peripherie", "Oft 10 – 25 W Summe trotz „Aus“", "Ja — nach regulärem Herunterfahren komplett trennen"],
            ["OLED-Fernseher direkt nach dem Ausschalten", "Führt im Standby kurze Pixel-Regeneration aus", "Erst 15–30 Min. nach Nutzung oder nur per Eco-Menü sparen (Anleitung beachten!)"],
            ["Tintenstrahldrucker & WLAN-Hauptrouter", "Drucker spült bei jedem Kaltstart Tinte; Router hält Festnetz/Smart-Home", "Nein — beim Tintenstrahler kostet die Spültinte mehr als 1 Watt Standby"],
        ],
        "sections": [
            ("Einzelwert (Watt) vs. 24-Stunden-Arbeit (kWh) bei taktenden Geräten", "Bei Kühlschrank, Gefriertruhe oder Luftentfeuchter genügt kein kurzer Blick auf die Watt-Anzeige: Steht der Kompressor gerade still, zeigt das Display 1 Watt, fünf Minuten später 90 Watt. Lass das Energiemessgerät bei taktenden Geräten immer mindestens 24 bis 72 Stunden am Stück mitzählen und rechne die abgelesenen Kilowattstunden hoch."),
            ("Die Faustformel im Kopf: Jedes Dauer-Watt kostet rund 2,80 bis 3,20 Euro im Jahr", "Ein Jahr hat 8.760 Stunden (365 × 24). Ein einziges Watt Dauerverbrauch entspricht exakt 8,76 Kilowattstunden pro Jahr. Bei einem Strompreis von 32 Cent pro kWh sind das rund 2,80 Euro jährlich pro Watt."),
        ],
        "offers": [
            ("dp", "pm-231-e", "Brennenstuhl Energiemessgerät PM 231 E", "B007459MH6", "Misst auch kleine Standby-Lasten & kumulierte kWh direkt an der Steckdose", "hero"),
            ("sku", "brennenstuhl-ecoline-6", "Brennenstuhl Eco-Line 6-fach Steckdosenleiste mit Schalter", "Brennenstuhl Eco-Line 6-fach 1159540376", "Trennt PC- oder TV-Peripherie mit einem Fuß-/Handschalter", "hero"),
        ],
        "sources": [
            ("https://www.umweltbundesamt.de/umwelttipps-fuer-den-alltag/elektrogeraete/standby", "Umweltbundesamt: Standby-Verluste erkennen und vermeiden"),
            ("https://www.co2online.de/energie-sparen/strom-sparen/", "co2online: Stromfresser im Haushalt finden"),
        ],
        "faqs": [
            ("Wie viel kostet 1 Watt Standby im Jahr?", "1 Watt über 8.760 Jahresstunden ergibt 8,76 kWh. Multipliziert mit beispielsweise 0,32 €/kWh kostet jedes Dauer-Watt rund 2,80 Euro im Jahr."),
            ("Darf ich meinen OLED-Fernseher abends sofort per Steckerleiste stromlos schalten?", "Prüfe die Anleitung des Herstellers: Viele OLED-Geräte starten kurz nach dem Ausschalten per Fernbedienung einen automatischen Panel-Pflegezyklus im Standby, der durch sofortiges Trennen vom Strom unterbrochen wird."),
            ("Verbraucht ein Handyladegerät ohne angeschlossenes Smartphone viel Strom?", "Moderne Marken-USB-Netzteile liegen unbelastet meist unter 0,1 bis 0,3 Watt (unter 1 Euro pro Jahr); alte schwere Trafonetzteile können dagegen mehrere Watt dauerhaft in Wärme umwandeln."),
        ],
    },
]


def _amz_link(kind: str, slug: str, label: str, target: str, note: str, slot: str) -> str:
    if kind == "dp":
        url = f"https://www.amazon.de/dp/{target}?tag=getecoback-21"
        sub = "Anzeige · Geprüfte Produktseite auf Amazon.de (*). Für dich bleibt der Preis gleich."
    else:
        url = "https://www.amazon.de/s?" + urlencode({"k": target, "tag": "getecoback-21"})
        sub = "Anzeige · Exakte Modell-/Teilesuche auf Amazon.de (*). Teilenummer am Angebot abgleichen."
    return (
        f'<div class="eb-offer-card">'
        f'<strong>{escape(label)}</strong>'
        f'<p class="eb-offer-note">{escape(note)}</p>'
        f'<a class="eb-offer-btn" href="{escape(url, quote=True)}" target="_blank" '
        f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
        f'data-slot="{escape(slot)}" data-slug="{escape(slug)}">'
        f'Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a>'
        f'<small>{sub}</small></div>'
    )


def render_category_page(category: dict[str, object], data: dict[str, object], today: dt.date) -> tuple[str, str]:
    cid = str(category["id"])
    meta = CATEGORY_META[cid]
    route = f"/produkte/{cid}.html"
    canonical = BASE + route
    title = str(meta["title"])
    desc = str(meta["desc"])
    assert len(title) <= 70, f"{cid} title too long: {len(title)}"
    assert 110 <= len(desc) <= 165, f"{cid} desc len {len(desc)}"

    esc = lambda v: escape(str(v), quote=True)
    prods = [p for p in data["products"] if p["category"] == cid]
    cards = []
    for product in prods:
        if eligible(product, data, today):
            asin = product.get("asin")
            if asin:
                url = f"https://www.amazon.de/dp/{asin}?tag=getecoback-21"
                merchant = (
                    f'<!--EB_CAT_OFFER--><p class="pc-commerce"><a href="{esc(url)}" target="_blank" '
                    f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
                    f'data-slot="card" data-slug="{esc(product["id"])}">'
                    f'Produktseite auf Amazon.de prüfen *</a>'
                    f'<small>Anzeige · Geprüfte Produktseite. Genaue Variante und Lieferumfang beim Händler abgleichen.</small></p><!--/EB_CAT_OFFER-->'
                )
            else:
                url = "https://www.amazon.de/s?" + urlencode({"k": product["query"], "tag": "getecoback-21"})
                merchant = (
                    f'<!--EB_CAT_OFFER--><p class="pc-commerce"><a href="{esc(url)}" target="_blank" '
                    f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
                    f'data-slot="card" data-slug="{esc(product["id"])}">'
                    f'Exakte Modellsuche auf Amazon.de *</a>'
                    f'<small>Anzeige · Modellsuche nach Typenschild. Genaue Variante beim Händler prüfen.</small></p><!--/EB_CAT_OFFER-->'
                )
        else:
            merchant = '<p class="pc-commerce pc-paused">Händlersuche pausiert: Quellenprüfung wird aktualisiert.</p>'

        spec_visual = extract_spec_chips_and_bars(product)
        spec_block = f"<!--EB_SPEC_VISUAL-->{spec_visual}<!--/EB_SPEC_VISUAL-->" if spec_visual else ""
        compare_toggle = (
            f'<!--EB_COMPARE_UI--><label class="pc-compare-toggle" hidden>'
            f'<input type="checkbox" data-compare-check data-compare-id="{esc(product["id"])}" '
            f'data-compare-name="{esc(product["name"])}" data-compare-role="{esc(product["role"])}" '
            f'data-compare-limit="{esc(product["limit"][:140])}"> Vergleichen</label><!--/EB_COMPARE_UI-->'
        )
        cards.append(
            f'<section class="pc-card" id="produkt-{esc(product["id"])}" data-product-card data-category="{esc(cid)}">'
            f'<div class="pc-card-top"><h3>{esc(product["name"])}</h3>{compare_toggle}</div>'
            f'<p class="pc-brand">{esc(product["brand"])} · {esc(product["variant"])}</p>'
            f'{spec_block}<p><strong>Aufgabe:</strong> {esc(product["role"])}</p><p>{esc(product["facts"])}</p>'
            f'<p class="pc-limit"><strong>Vor dem Kauf:</strong> {esc(product["limit"])}</p>'
            f'<p class="pc-source">Quelle: <a href="{esc(product["source"])}" target="_blank" rel="noopener">{esc(product["source_label"])}</a> · '
            f'geprüft am <time datetime="{esc(product["checked"])}">{dt.date.fromisoformat(product["checked"]).strftime("%d.%m.%Y")}</time>.</p>'
            f'{merchant}</section>'
        )

    comparison = render_comparison(cid, data["products"], category.get("buying_guide"))
    tool = render_tool(cid)
    diag_key = meta.get("diagram")
    diag_html = diagram_figure_html(str(diag_key)) if diag_key else ""

    companion_html = ""
    if "companion" in meta:
        c_slug, c_name, c_asin, c_note = meta["companion"]  # type: ignore[misc]
        companion_html = (
            f'<!--EB_COMPANION_CARD--><aside class="pc-method" aria-label="Passendes Mess- und Prüfzubehör">'
            f'<h2>Vor oder mit dem Kauf mitprüfen</h2>'
            f'{_amz_link("dp", c_slug, c_name, c_asin, c_note, "inline")}'
            f'</aside><!--/EB_COMPANION_CARD-->'
        )
    elif "companion_sku" in meta:
        c_slug, c_name, c_q, c_note = meta["companion_sku"]  # type: ignore[misc]
        companion_html = (
            f'<!--EB_COMPANION_CARD--><aside class="pc-method" aria-label="Passendes Original-Verbrauchsteil">'
            f'<h2>Passendes Verbrauchsteil nach Typenschild</h2>'
            f'{_amz_link("sku", c_slug, c_name, c_q, c_note, "inline")}'
            f'</aside><!--/EB_COMPANION_CARD-->'
        )

    faqs: list[tuple[str, str]] = meta["faqs"]  # type: ignore[assignment]
    faq_html = "".join(
        f"<details style=\"margin:.75rem 0;padding:.85rem 1rem;background:#fff;border:1px solid #c6d8e2;border-radius:9px\">"
        f"<summary style=\"font-weight:700;cursor:pointer\">{escape(q)}</summary>"
        f"<p style=\"margin:.6rem 0 0\">{escape(a)}</p></details>"
        for q, a in faqs
    )

    sibling_links = "".join(
        f'<a href="/produkte/{esc(c["id"])}.html"{(" aria-current=\"page\"" if c["id"] == cid else "")}>{esc(c["name"])}</a>'
        for c in data["categories"]
    )

    css_v = hashlib.sha256((SITE / "assets/product-catalog.css").read_bytes()).hexdigest()[:12]
    mjs_v = hashlib.sha256((SITE / "assets/product-catalog.mjs").read_bytes()).hexdigest()[:12]
    tool_v = hashlib.sha256((SITE / "assets/product-category-tools.mjs").read_bytes()).hexdigest()[:12]

    graph_nodes: list[dict[str, object]] = [
        {
            "@type": "CollectionPage",
            "@id": canonical + "#webpage",
            "name": title,
            "description": desc,
            "url": canonical,
            "inLanguage": "de-DE",
            "datePublished": PUBLISHED_DATE,
            "dateModified": PUBLISHED_DATE,
            "isPartOf": {"@type": "WebSite", "name": "EcoBack", "url": BASE + "/"},
            "publisher": {"@type": "Organization", "name": "EcoBack", "url": BASE + "/", "sameAs": [CHANNEL]},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(prods),
                "itemListElement": [
                    {"@type": "ListItem", "position": idx, "name": p["name"], "url": canonical + "#produkt-" + p["id"]}
                    for idx, p in enumerate(prods, 1)
                ],
            },
        },
        {
            "@type": "FAQPage",
            "@id": canonical + "#faq",
            "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                for q, a in faqs
            ],
        },
    ]
    if diag_key:
        graph_nodes.append(diagram_image_object(str(diag_key)))

    ld_json = json.dumps({"@context": "https://schema.org", "@graph": graph_nodes}, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    compare_tray = (
        '<!--EB_COMPARE_UI--><aside class="pc-compare-tray" data-compare-tray aria-label="Modell-Direktvergleich" hidden>'
        '<div class="pc-compare-tray-head"><strong data-compare-count>Direktvergleich</strong>'
        '<button type="button" data-compare-clear>Auswahl leeren</button></div>'
        '<div class="pc-compare-cols" data-compare-cols></div></aside><!--/EB_COMPARE_UI-->'
    )

    html = f"""<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(desc, quote=True)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="text/markdown" href="{BASE}/produkte/{esc(cid)}.md">
<link rel="alternate" hreflang="de" href="{canonical}">
<meta property="og:type" content="website"><meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(desc, quote=True)}"><meta property="og:url" content="{canonical}">
<link rel="stylesheet" href="/assets/product-catalog.css?v={css_v}">
<style>.eb-offer-card{{padding:14px 16px;background:#fff;border:1px solid #bcd2de;border-radius:10px;margin-top:10px}}.eb-offer-note{{margin:6px 0 10px;font-size:14px;color:#38505e}}.eb-offer-btn{{display:inline-flex;align-items:center;min-height:44px;padding:8px 14px;background:#075f88;color:#fff!important;border-radius:8px;font-weight:700;text-decoration:none}}.eb-offer-card small{{display:block;margin-top:8px;font-size:12px;color:#526977}}</style>
<script type="module" src="/assets/product-catalog.mjs?v={mjs_v}"></script>
<script type="module" src="/assets/product-category-tools.mjs?v={tool_v}"></script>
<script type="application/ld+json">{ld_json}</script></head><body>
<main class="pc-page"><article data-product-directory>
<header class="pc-header"><p><a href="/">EcoBack</a> / <a href="/produkte.html">Produkte</a> / {esc(category["name"])}</p>
<h1>{esc(category["name"])}: Modelle, Rechner &amp; Kaufgrenzen</h1>
<p class="pc-lead">{esc(category["intro"])}</p>
<p class="pc-no-purchase"><strong>Vorhandenes weiter nutzen?</strong> {esc(category["no_purchase"])}</p>
<p class="pc-disclosure">Werbung · Als Amazon-Partner verdient EcoBack an qualifizierten Käufen (*). Keine eigenen Labortests — dokumentierte Herstellerangaben für Deutschland, geprüft am <time datetime="{PUBLISHED_DATE}">16.12.2026</time>.</p>
</header>
<p class="pc-buyer-routes"><a href="#pc-tool-{esc(cid)}">1. Mit eigenen Maßen prüfen ↓</a> <a href="#modelle-{esc(cid)}">2. Alle {len(prods)} Modelle vergleichen ↓</a> <a href="/produkte.html">Alle 12 Produktgruppen →</a></p>
<form class="pc-filters" id="product-filters" role="search" hidden>
<label for="product-query">Innerhalb von {esc(category["name"])} filtern<input id="product-query" type="search" maxlength="100" autocomplete="off" placeholder="Modell, Marke oder Merkmal filtern"></label>
<label for="product-category">Produktgruppe<select id="product-category"><option value="{esc(cid)}">{esc(category["name"])}</option></select></label>
<button type="reset">Filter zurücksetzen</button>
<p class="pc-filter-note">Lokale Browser-Filterung ohne Datenübertragung. Hake bis zu 3 Karten für den Direktvergleich unten an.</p>
<p id="product-filter-empty" hidden>Kein Treffer für diesen Suchbegriff.</p>
</form>
<p id="product-filter-status" role="status" aria-live="polite">{len(prods)} dokumentierte Modelle in {esc(category["name"])}.</p>
{diag_html}
<section class="pc-category" id="kategorie-{esc(cid)}" data-product-category="{esc(cid)}">
{tool}
{comparison}
<h2 class="pc-model-heading" id="modelle-{esc(cid)}">{esc(category["name"])}: {len(prods)} konkrete Modelle im Detail</h2>
<div class="pc-grid">{"".join(cards)}</div>
</section>
{companion_html}
<section class="pc-method" id="haeufige-fragen">
<h2>Häufige Fragen zu {esc(category["name"])}</h2>
{faq_html}
</section>
<nav class="pc-categories" aria-label="Weitere Produktgruppen">{sibling_links}</nav>
{compare_tray}
</article></main>
<footer class="pc-footer"><a href="/">Startseite</a> · <a href="/produkte.html">Alle Produkte</a> · <a href="/tools.html">Alle Rechner</a> · <a href="/wie-wir-empfehlen.html">Methodik</a> · <a href="{CHANNEL}" rel="noopener">EcoBack auf YouTube</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/impressum.html">Impressum</a></footer>
</body></html>
"""
    md = to_markdown(html, route, "de")
    if re.search(r"https?://(?:www\.)?amazon\.|tag=getecoback-21", md, re.I):
        raise ValueError(f"Merchant link leaked into {route} markdown")
    return html, md


def render_guide_page(spec: dict[str, object]) -> tuple[str, str]:
    slug = str(spec["slug"])
    route = f"/guide/{slug}.html"
    canonical = BASE + route
    title = str(spec["title"])
    desc = str(spec["desc"])
    assert len(title) <= 70, f"{slug} title len {len(title)} > 70"
    assert 115 <= len(desc) <= 165, f"{slug} desc len {len(desc)} out of [115, 165]"

    calc = spec["calc"]  # type: ignore[assignment]
    opts_data = calc["options"]  # type: ignore[index]
    select_opts = "".join(f'<option value="{escape(k)}">{escape(lbl)}</option>' for k, lbl, _ in opts_data)
    answers_map = {k: ans for k, _, ans in opts_data}
    answers_json = json.dumps(answers_map, ensure_ascii=False).replace("</", "<\\/")
    default_ans = opts_data[0][2]

    diag_key = spec.get("diagram")
    diag_html = diagram_figure_html(str(diag_key)) if diag_key else ""

    offers: list[tuple[str, str, str, str, str, str]] = spec["offers"]  # type: ignore[assignment]
    hero_offers = [o for o in offers if o[5] == "hero"]
    inline_offers = [o for o in offers if o[5] != "hero"]

    hero_html = ""
    if hero_offers:
        cards_h = "".join(_amz_link(*o) for o in hero_offers)
        hero_html = (
            f'<!--EB_GUIDE_HERO--><section class="eb-kurz-auswahl" aria-label="Schnellauswahl nach Prüfergebnis">'
            f'<p class="eb-ad-kicker"><small>Anzeige · Geprüfte Modell- &amp; Teilezuordnung (*)</small></p>'
            f'<h2>Passende Auswahl nach deinem Prüfergebnis</h2>'
            f'<div class="eb-offer-grid">{cards_h}</div>'
            f'</section><!--/EB_GUIDE_HERO-->'
        )

    inline_html = ""
    if inline_offers:
        cards_i = "".join(_amz_link(*o) for o in inline_offers)
        inline_html = (
            f'<!--EB_GUIDE_INLINE--><aside class="eb-inline-box" aria-label="Ergänzendes Prüfzubehör">'
            f'<p class="eb-ad-kicker"><small>Anzeige · Sinnvolles Mess- &amp; Montagezubehör (*)</small></p>'
            f'<div class="eb-offer-grid">{cards_i}</div>'
            f'</aside><!--/EB_GUIDE_INLINE-->'
        )

    t_headers = "".join(f'<th scope="col">{escape(h)}</th>' for h in spec["table_headers"])  # type: ignore[union-attr]
    t_rows = "".join(
        "<tr>" + "".join(
            f'<th scope="row">{escape(cell)}</th>' if i == 0 else f"<td>{escape(cell)}</td>"
            for i, cell in enumerate(row)
        ) + "</tr>"
        for row in spec["table_rows"]  # type: ignore[union-attr]
    )

    body_sections = "".join(
        f"<h2>{escape(sh)}</h2><p>{escape(sp)}</p>"
        for sh, sp in spec["sections"]  # type: ignore[union-attr]
    )

    sources_li = "".join(
        f'<li><a href="{escape(u, quote=True)}" target="_blank" rel="noopener">{escape(lbl)}</a></li>'
        for u, lbl in spec["sources"]  # type: ignore[union-attr]
    )

    faqs: list[tuple[str, str]] = spec["faqs"]  # type: ignore[assignment]
    faq_html = "".join(
        f'<details class="eb-faq-item"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
        for q, a in faqs
    )

    graph_nodes: list[dict[str, object]] = [
        {
            "@type": "Article",
            "@id": canonical + "#article",
            "headline": str(spec["h1"]),
            "description": desc,
            "mainEntityOfPage": canonical,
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
    ]
    if diag_key:
        graph_nodes.append(diagram_image_object(str(diag_key)))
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
  header.g-hero {{ background: linear-gradient(135deg, #0d5c8c, #083e61); color: #fff; padding: 36px 0 30px; }}
  header.g-hero a {{ color: rgba(255,255,255,.88); font-size: 14px; text-decoration: none; }}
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
  .eb-calc-box {{ background: #eaf4fa; border: 1px solid #b7d3e6; border-radius: 12px; padding: 18px; margin: 18px 0 22px; }}
  .eb-calc-box h2 {{ margin-top: 0; font-size: 19px; }}
  .eb-calc-box label {{ display: block; font-weight: 700; font-size: 14px; margin-bottom: 8px; }}
  .eb-calc-box select {{ width: 100%; min-height: 44px; padding: 10px 12px; font: inherit; border: 1px solid #89aec4; border-radius: 8px; background: #fff; color: #1a2733; }}
  .eb-calc-out {{ margin-top: 12px; padding: 13px 14px; background: #fff; border-left: 4px solid #0b5d8a; border-radius: 8px; font-weight: 600; }}
  .eb-calc-actions {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-top: 10px; }}
  .eb-share-btn {{ min-height: 40px; padding: 7px 13px; border: 1px solid #0b5d8a; border-radius: 7px; background: #fff; color: #0b5d8a; font: inherit; font-size: 13.5px; font-weight: 700; cursor: pointer; }}
  .eb-kurz-auswahl, .eb-inline-box {{ margin: 20px 0; padding: 16px; background: #fff; border: 1px solid #cbdbe5; border-radius: 12px; }}
  .eb-kurz-auswahl h2 {{ margin-top: 4px; }}
  .eb-ad-kicker {{ margin-bottom: 6px; color: #526977; }}
  .eb-offer-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 220px), 1fr)); gap: 12px; margin-top: 10px; }}
  .eb-offer-card {{ padding: 14px; border: 1px solid #d5e3ec; border-radius: 10px; background: #f9fcfe; display: flex; flex-direction: column; justify-content: space-between; }}
  .eb-offer-note {{ font-size: 13.5px; margin: 6px 0 10px; color: #38505e; }}
  .eb-offer-btn {{ display: inline-flex; align-items: center; justify-content: center; min-height: 44px; padding: 8px 12px; background: #0b5d8a; color: #fff !important; border-radius: 8px; font-weight: 700; font-size: 14px; text-decoration: none; text-align: center; }}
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
    <p><a href="/">EcoBack</a> · <a href="/produkte.html">Produkte &amp; Typenschild-Checks</a></p>
    <h1>{escape(str(spec["h1"]))}</h1>
    <p>{escape(str(spec["lead"]))}</p>
    <p style="margin-top:10px;font-size:13px;opacity:.88">Werbung · Einige Links sind Amazon-Affiliate-Links (*). Keine eigenen Labortests · Stand: <time datetime="{PUBLISHED_DATE}">16.12.2026</time></p>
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
        <span data-copy-status role="status" style="font-size:13px;color:#065f46"></span>
      </div>
    </section>

    {hero_html}
    {diag_html}

    <h2>Direktvergleich &amp; Zuordnungstabelle</h2>
    <div class="table-wrap">
      <table>
        <caption>{escape(str(spec["table_caption"]))}</caption>
        <thead><tr>{t_headers}</tr></thead>
        <tbody>{t_rows}</tbody>
      </table>
    </div>

    {body_sections}
    {inline_html}

    <h2 id="haeufige-fragen">Häufige Fragen</h2>
    {faq_html}

    <h2>Quellen &amp; weiterführende Prüfwerkzeuge</h2>
    <ul>
      {sources_li}
      <li><a href="/produkte.html">Alle 12 Haushaltsgeräte-Kategorien &amp; Ersatzteil-Zuordnungen</a></li>
      <li><a href="/tools.html">Alle kostenlosen Raumklima- und Stromkosten-Rechner</a></li>
    </ul>
  </article>
</main>
<footer class="g-foot">
  <div class="wrap">
    <p>* Als Amazon-Partner verdient EcoBack an qualifizierten Käufen. Für dich ändert sich der Preis nicht.</p>
    <p style="margin-top:8px"><a href="/">Startseite</a> · <a href="/produkte.html">Produkte</a> · <a href="/tools.html">Rechner</a> · <a href="/wie-wir-empfehlen.html">Methodik</a> · <a href="{CHANNEL}" rel="noopener">YouTube (@ecobackde)</a> · <a href="/datenschutz.html">Datenschutz</a> · <a href="/impressum.html">Impressum</a></p>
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


def build_all(root: Path = ROOT, today: dt.date | None = None) -> dict[str, object]:
    today = today or dt.datetime.now(dt.timezone.utc).date()
    data = load_catalog(root / "data/product-catalog.json")
    cat_dir = root / "site/produkte"
    cat_dir.mkdir(parents=True, exist_ok=True)
    guide_dir = root / "site/guide"
    guide_dir.mkdir(parents=True, exist_ok=True)

    cat_count = 0
    for cat in data["categories"]:
        html, md = render_category_page(cat, data, today)
        hp = cat_dir / f"{cat['id']}.html"
        mp = cat_dir / f"{cat['id']}.md"
        if not hp.exists() or hp.read_text(encoding="utf-8") != html:
            hp.write_text(html, encoding="utf-8")
        if not mp.exists() or mp.read_text(encoding="utf-8") != md:
            mp.write_text(md, encoding="utf-8")
        cat_count += 1

    guide_count = 0
    built_queue_slugs: list[str] = []
    for spec in STANDALONE_GUIDES:
        html, md = render_guide_page(spec)
        slug = str(spec["slug"])
        hp = guide_dir / f"{slug}.html"
        mp = guide_dir / f"{slug}.md"
        if not hp.exists() or hp.read_text(encoding="utf-8") != html:
            hp.write_text(html, encoding="utf-8")
        if not mp.exists() or mp.read_text(encoding="utf-8") != md:
            mp.write_text(md, encoding="utf-8")
        guide_count += 1
        if spec.get("from_queue"):
            built_queue_slugs.append(slug)

    return {
        "category_pages": cat_count,
        "standalone_guides": guide_count,
        "built_from_queue": built_queue_slugs,
    }


def selftest() -> None:
    data = load_catalog(ROOT / "data/product-catalog.json")
    assert set(CATEGORY_META) == {c["id"] for c in data["categories"]}
    for c in data["categories"]:
        h, m = render_category_page(c, data, dt.date(2026, 12, 16))
        assert "Testsieger" not in h and "Bester" not in h
        assert "amazon." not in m
    for spec in STANDALONE_GUIDES:
        h, m = render_guide_page(spec)
        assert "Testsieger" not in h and "Bester" not in h
        assert "amazon." not in m


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--today", type=lambda s: dt.date.fromisoformat(s))
    args = ap.parse_args()
    selftest()
    if not args.selftest:
        print(json.dumps(build_all(args.root, args.today), ensure_ascii=False))
