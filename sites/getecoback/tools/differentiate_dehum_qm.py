#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Differentiate the 5 boilerplate luftentfeuchter-<N>-qm guides (10, 15, 25, 30, 40 m²).

Note: luftentfeuchter-20-qm.html is intentionally excluded because it already
owns the bespoke interactive #eb-moisture-choice decision flow.

Each remaining room size gets a genuinely distinct building-physics and usage
angle derived strictly from verified manufacturer specs in data/winter-products-de.json
and arithmetic at 0,30 €/kWh (no fabricated lab claims, no static purchase prices,
no UWG superlatives).

Idempotent, marker-delimited injector (<!--EB_DEHUM_DIFF-->...<!--/EB_DEHUM_DIFF-->).
Runs before build_onpage.py so the TOC and CRO entry reflect the differentiated headings.

Run: python3 tools/differentiate_dehum_qm.py --selftest
     python3 tools/differentiate_dehum_qm.py
"""
from __future__ import annotations

import argparse
import glob
import html as htmllib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
GUIDE = os.path.join(SITE, "guide")
TAG = "getecoback-21"
MARK, MARK_END = "<!--EB_DEHUM_DIFF-->", "<!--/EB_DEHUM_DIFF-->"
DESC_MAX, TITLE_MAX = 165, 70


def dp_url(asin: str) -> str:
    return f"https://www.amazon.de/dp/{asin}?tag={TAG}"


def visible(s: str) -> str:
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


ANGLES = {
    10: {
        "title": "Luftentfeuchter für 10 m²: Bad, WC & enge Kammern (2026)",
        "desc": (
            "10 m² (25 m³) brauchen meist 10–12 L/Tag Nennklasse. Warum im Innenbad erst "
            "Abluft, IPX4-Schutzbereich und reale 20-°C-Werte zählen."
        ),
        "og_title": "Luftentfeuchter für 10 m²: Innenbad & Abstellkammer",
        "og_desc": "Stoßfeuchte nach dem Duschen, Schutzbereiche im Bad und Stromkosten bei 151 W.",
        "h1": "Luftentfeuchter für 10 m²: Innenbad, WC und enge Nebenräume",
        "sub": (
            "Rund 25 m³ Raumvolumen: Bei dieser Größe begrenzt selten die Literzahl das Ergebnis, "
            "sondern Spritzwasserzone, Stellplatz und Abluft."
        ),
        "lead": (
            "Zehn Quadratmeter gehören fast immer zu einem innenliegenden Bad, einem Gäste-WC oder "
            "einer schmalen Abstellkammer. Nach einer heißen Dusche steigt die Luftfeuchte dort "
            "binnen Minuten sprunghaft an. Bevor ein Gerät einzieht, klärt sich hier erst eine "
            "Vorfrage: Reicht der vorhandene Abluftventilator mit Nachlaufzeit — und darf am "
            "gewünschten Platz überhaupt ein elektrisches Gerät stehen?"
        ),
        "tldr": (
            "Für geschlossene 10 m² genügt meist eine kompakte <strong>10–12-Liter-Klasse</strong> "
            "mit Hygrostat. Im Bad zählen zuerst Abluft, freie Ansaugwege und die Herstellerfreigabe "
            "für Feuchträume. Ein 151-W-Kompaktgerät liegt bei 0,30 €/kWh bei rund 0,05 € pro Stunde."
        ),
        "h2_sizing": "25 m³ Luftvolumen: warum Stoßfeuchte anders wirkt als Dauerfeuchte",
        "p_sizing": [
            (
                "Bei 2,50 m Deckenhöhe fasst ein 10-m²-Raum lediglich 25 m³ Luft. Eine einzelne "
                "Dusche gibt dennoch so viel Wasserdampf ab, dass Spiegel und kühle Fliesen sofort "
                "beschlagen. Ein 10- bis 12-Liter-Kompressor trägt diese Nennangabe jedoch für "
                "30 °C und 80 % relative Feuchte. Im normalen Wohn- oder Badklima um 20 °C sinkt "
                "der reale Wasserentzug deutlich — beim MeacoDry Arete Two 12L liegen die "
                "Herstellerwerte beispielsweise bei 5,40 L pro Tag (20 °C / 60 % RH)."
            ),
            (
                "Genau deshalb hilft im kleinen Innenbad eine zweistufige Reihenfolge: Zuerst "
                "Duschwände abziehen und die Abluft laufen lassen, damit das flüssige Wasser gar "
                "nicht erst verdunstet. Bleibt das Hygrometer danach dauerhaft über 60 %, übernimmt "
                "ein kompaktes Gerät den Rest. Grundlagen zu Messbedingungen: "
                "<a href=\"/guide/luftentfeuchter-ratgeber.html\">Luftentfeuchter-Ratgeber</a>."
            ),
        ],
        "h2_rec": "Kompaktgerät für 10 m²: Schutzbereich & Aufstellung im Bad",
        "badge": "Kompaktklasse · 10–12 L Nennwert",
        "rec_model": "MeacoDry Arete One 10L",
        "rec_asin": "B0DW3WTH21",
        "rec_slug": "meaco-one-10",
        "rec_p": (
            "Für enge Nebenräume und kleine Bäder außerhalb der Spritzwasserzonen ist ein "
            "<strong>kompakter 10-Liter-Kompressor</strong> mit 2,5-L-Tank und Hygrostat "
            "(zum Beispiel der MeacoDry Arete One 10L mit 151 W Nennaufnahme) leichter "
            "unterzubringen als breite 20-Liter-Gehäuse. Wir testen nicht selbst; entscheidend "
            "bleiben die konkreten Freigaben in der Bedienungsanleitung."
        ),
        "pro": "✓ Schmale Stellfläche &nbsp; ✓ Schaltet am Zielwert selbst ab",
        "con": "✕ Feuchtraum-Schutzbereiche (DIN VDE) vor Aufstellung prüfen",
        "h2_cost": "151 W im Kurzbetrieb: Stromrechnung für kleine Räume",
        "p_cost": (
            "Mit 151 W Nennaufnahme verbraucht ein kleines Kompressorgerät bei 0,30 €/kWh genau "
            "<strong>0,05 € pro Betriebsstunde</strong> (151 ÷ 1.000 × 0,30 €). Läuft der Entfeuchter "
            "nach dem Duschen zweimal täglich je eine Stunde bis zur 55-%-Abschaltung, summiert "
            "sich das auf 0,10 € am Tag oder rund 3,00 € im Monat. Mit eigenem Arbeitspreis "
            "nachrechnen: <a href=\"/guide/stromkosten-rechner.html\">Stromkosten-Rechner</a>."
        ),
        "h2_extra": "Checkliste fürs fensterlose Bad vor dem Kauf",
        "p_extra": [
            (
                "Prüfe zuerst den elektrischen Schutzbereich rund um Dusche und Badewanne. Eine "
                "aufgedruckte Schutzart wie IPX4 ersetzt keine fachgerechte Beurteilung von "
                "Abstand, FI-Schutzschalter und Herstellerfreigabe — im Zweifel entscheidet die "
                "Elektrofachkraft."
            ),
            (
                "Achte außerdem auf den Luftweg: Steht das Gerät press zwischen Waschmaschine und "
                "Wand, staut sich feuchte Luft am Ansauggitter und der eingebaute Feuchtesensor "
                "schaltet zu früh ab. Bei Schimmel in Silikonfugen hilft zusätzlich "
                "<a href=\"/guide/schimmel-bad-fugen.html\">Schimmel in den Badfugen einordnen</a>."
            ),
        ],
        "faqs": [
            (
                "Reicht ein 10-Liter-Entfeuchter für ein fensterloses 10-m²-Bad?",
                "Für ein 10-m²-Bad genügt die 10- bis 12-Liter-Nennklasse meist aus, sofern nach dem "
                "Duschen zuerst Duschwände abgezogen und die Abluft genutzt werden. Prüfe vorab die "
                "Herstellerfreigabe für Feuchträume.",
            ),
            (
                "Was kostet ein kompakter 151-W-Entfeuchter pro Stunde?",
                "Bei 0,30 €/kWh Rechenbasis ergibt 151 W rund 0,05 € je voller Betriebsstunde. Durch "
                "die Hygrostat-Abschaltung bleibt der Monatsverbrauch im Kurzbetrieb meist niedrig.",
            ),
            (
                "Darf ein elektrischer Luftentfeuchter direkt neben der Dusche stehen?",
                "Nein, Spritzwasser- und Schutzbereiche im Bad sind strikt einzuhalten. Ob ein "
                "konkretes Gerät im Bad betrieben werden darf, stehen in der Anleitung und klärt im "
                "Zweifel eine Elektrofachkraft.",
            ),
            (
                "Warum hilft eine Granulatbox im feuchten Innenbad kaum?",
                "Salzgranulat nimmt Feuchtigkeit sehr langsam auf und fängt kurzfristige Dampfspitzen "
                "nach dem Duschen nicht ab. Ein Hygrometer zeigt schnell, ob die Feuchte über Stunden "
                "hoch bleibt.",
            ),
        ],
        "cta_text": "<strong>Kompakte 10–12-L-Entfeuchter auf Amazon.de prüfen</strong> — auf schmale Bauform, Hygrostat und Feuchtraum-Hinweise achten:",
        "cta_asin": "B0DW3WTH21",
        "cta_slug": "meaco-one-10",
        "related": [
            ("/guide/schimmel-bad-fugen.html", "Schimmel in den Badfugen: Mörtel oder Silikon? →"),
            ("/guide/luftentfeuchter-granulat-oder-elektrisch.html", "Granulat oder elektrisch — was hilft wirklich? →"),
            ("/guide/luftfeuchtigkeit-richtig-messen.html", "Luftfeuchtigkeit richtig messen →"),
        ],
    },
    15: {
        "title": "Luftentfeuchter für 15 m²: Schlaf- & Arbeitszimmer (2026)",
        "desc": (
            "15 m² (37,5 m³) brauchen leise 12-L-Technik statt Dauerlärm am Bett. "
            "Schallpegel unter 38 dB(A), Tageslauf-Strategie und 136-W-Stromkosten."
        ),
        "og_title": "Luftentfeuchter für 15 m²: Schlafzimmer & Homeoffice",
        "og_desc": "Warum im 15-m²-Schlafzimmer Lautstärke, Nachtfeuchte und Tagesbetrieb wichtiger sind als 20 L Nennwert.",
        "h1": "Luftentfeuchter für 15 m²: Leiser Betrieb im Schlaf- oder Arbeitszimmer",
        "sub": (
            "Rund 37,5 m³ Luftvolumen: In Schlafräumen entscheidet nicht die maximale "
            "Literleistung, sondern ob das Gerät tagsüber leise genug vorentfeuchtet."
        ),
        "lead": (
            "Fünfzehn Quadratmeter sind im deutschen Bestand das klassische Schlafzimmer, "
            "Kinderzimmer oder Homeoffice. Typisches Muster im Winter: Morgens stehen Tropfen "
            "am unteren Fensterrand, weil über acht Schlafstunden Atemfeuchte bei geschlossener "
            "Tür zusammenkommt. Wer jetzt einfach ein kräftiges 20-Liter-Gerät kauft, merkt "
            "schnell das eigentliche Problem dieser Raumgröße — bei 46 bis 50 dB(A) schläft "
            "kaum jemand ruhig daneben."
        ),
        "tldr": (
            "Für 15 m² im Wohn- oder Schlafbereich passt eine <strong>leise 12-Liter-Klasse</strong> "
            "mit niedrigem Schalldruck (unter 38–40 dB(A)) und abschaltbarer LED-Anzeige. "
            "Bei 136 W (MeacoDry Arete Two 12L bei 20 °C / 60 % RH) kostet eine Stunde 0,04 €."
        ),
        "h2_sizing": "37,5 m³ im Schlafzimmer: tagsüber entfeuchten statt nachts neben dem Bett",
        "p_sizing": [
            (
                "Ein 15-m²-Zimmer hält bei 2,50 m Deckenhöhe 37,5 m³ Luft. Morgendliches "
                "Stoßlüften tauscht feuchte Raumluft gegen kalte, absolut trockenere Winterluft — "
                "reicht das bei kalten Außenwänden oder hoher Grundfeuchte nicht aus, senkt ein "
                "Entfeuchter das Ausgangsniveau bereits am Nachmittag auf 45 bis 50 % relative "
                "Feuchte."
            ),
            (
                "Der Vorteil dieser Tageslauf-Strategie: Du gewinnst über Nacht einen Feuchtepuffer "
                "und musst den Kompressor beim Schlafen gar nicht laufen lassen. Im Homeoffice "
                "zählt derselbe Faktor für Telefonate: Schalldruckangaben nur vergleichen, wenn "
                "beide Hersteller denselben Messabstand nennen. Zur Ursachenprüfung am Fenster: "
                "<a href=\"/guide/fenster-beschlagen-innen.html\">Fenster beschlagen innen</a>."
            ),
        ],
        "h2_rec": "12-Liter-Leisetreter für 15 m²: worauf im Schlafraum zu achten ist",
        "badge": "Leise Wohnraumklasse · 12 L Nennwert",
        "rec_model": "MeacoDry Arete Two 12L",
        "rec_asin": "B0D2Q8DF1M",
        "rec_slug": "meaco-two-12",
        "rec_p": (
            "Für Schlaf- und Arbeitszimmer um 15 m² überzeugt ein <strong>12-Liter-Kompressor "
            "mit dokumentierten 20-°C-Daten</strong>: Der MeacoDry Arete Two 12L nennt 5,40 L/24h "
            "bei 136 W Leistungsaufnahme (20 °C / 60 % RH) und einen 2,5-L-Tank. Achte auf "
            "Nachtmodus mit abgedunkeltem Display und stabilem Stand, damit kein Brummen über "
            "Holzdielen übertragen wird."
        ),
        "pro": "✓ Niedrige Leistungsaufnahme (136 W) &nbsp; ✓ Display dimmbar im Nachtbetrieb",
        "con": "✕ Kompressorbrummen bleibt in absolut stillen Räumen hörbar",
        "h2_cost": "136 W Leistungsaufnahme: realistische Winterkosten für 15 m²",
        "p_cost": (
            "Bei 136 W und 0,30 €/kWh kostet eine Stunde unter Volllast genau "
            "<strong>0,04 €</strong> (136 ÷ 1.000 × 0,30 €). Drei Stunden Vorentfeuchtung am "
            "Nachmittag schlagen damit mit 0,12 € pro Tag oder 3,60 € in 30 Wintertagen zu "
            "Buche — deutlich günstiger als ein 300-W-Altgerät im Dauerbetrieb. Zum Vergleich "
            "bei längerer Laufzeit: <a href=\"/guide/luftentfeuchter-dauerbetrieb-stromkosten.html\">"
            "Dauerbetrieb-Stromkosten</a>."
        ),
        "h2_extra": "Kalte Außenwand hinter dem Schrank nicht übersehen",
        "p_extra": [
            (
                "In 15-m²-Schlafzimmern steht oft ein großer Kleiderschrank direkt an der "
                "Außenwand. Selbst wenn das Hygrometer am Nachttisch 54 % anzeigt, kühlt die Luft "
                "hinter dem Schrank stärker ab und überschreitet dort schneller die 80-%-Grenze "
                "an der Wandoberfläche."
            ),
            (
                "Rücke Möbel an Außenwänden mindestens 5 bis 10 cm ab und miss direkt in der "
                "kältesten Ecke. Mehr dazu: <a href=\"/guide/schimmel-kleiderschrank.html\">"
                "Schimmel im Kleiderschrank vermeiden</a> und "
                "<a href=\"/guide/richtig-lueften-im-winter.html\">Richtig lüften im Winter</a>."
            ),
        ],
        "faqs": [
            (
                "Kann ein Luftentfeuchter im 15-m²-Schlafzimmer nachts durchlaufen?",
                "Technisch ja, aber selbst leise Geräte um 35 bis 38 dB(A) bleiben in ruhigen "
                "Nächten hörbar. Praktischer ist es, das Zimmer tagsüber auf rund 48 % zu senken "
                "und das Gerät nachts auszuschalten.",
            ),
            (
                "Welche Literklasse passt für ein 15-m²-Schlaf- oder Arbeitszimmer?",
                "Meist eine leise 10- bis 12-Liter-Klasse mit Hygrostat. Wichtiger als hohe "
                "30-°C-Prospektwerte sind belegte Entzugsdaten bei 20 °C / 60 % RH und geringer "
                "Schalldruck.",
            ),
            (
                "Was kostet der Betrieb mit 136 W bei 0,30 €/kWh?",
                "Eine volle Stunde kostet 0,04 €. Drei Stunden tägliche Vorentfeuchtung ergeben "
                "rund 0,12 € pro Tag beziehungsweise 3,60 € pro Monat.",
            ),
            (
                "Reicht ein Luftentfeuchter bei Kondenswasser am Schlafzimmerfenster?",
                "Er senkt die Raumluftfeuchte zuverlässig, ersetzt aber weder morgendliches "
                "Stoßlüften noch das Abwischen stehender Tropfen an kalten Scheibenrändern.",
            ),
        ],
        "cta_text": "<strong>Leise 12-L-Entfeuchter für 15 m² auf Amazon.de prüfen</strong> — auf Schalldruck, Nachtmodus und 20-°C-Werte achten:",
        "cta_asin": "B0D2Q8DF1M",
        "cta_slug": "meaco-two-12",
        "related": [
            ("/guide/fenster-beschlagen-innen.html", "Fenster beschlagen von innen: Taupunkt prüfen →"),
            ("/guide/schimmel-kleiderschrank.html", "Schimmel im Kleiderschrank: Ursache hinter der Wand →"),
            ("/guide/richtig-lueften-im-winter.html", "Richtig lüften im Winter →"),
        ],
    },
    25: {
        "title": "Luftentfeuchter für 25 m²: Wohnzimmer & Wäscheständer (2026)",
        "desc": (
            "25 m² (62,5 m³) mit Wäschetrocknen brauchen eher 4,8-L-Tank oder Schlauch "
            "als ein Mini-Gerät. 20-L-Klasse, 216-W-Stromkosten und Tank-Rechnung."
        ),
        "og_title": "Luftentfeuchter für 25 m²: Wohnraum & Wäsche",
        "og_desc": "Tankvolumen, Schlauchablauf mit Gefälle und 216-W-Stromkosten für 25 m² Wohn- oder Waschraum.",
        "h1": "Luftentfeuchter für 25 m²: Tankgröße, Wäsche und Dauerablauf richtig planen",
        "sub": (
            "Rund 62,5 m³ Raumvolumen: Sobald in diesem Raum regelmäßig Wäsche trocknet, "
            "entscheidet das Tankvolumen über deinen Alltag."
        ),
        "lead": (
            "Fünfundzwanzig Quadratmeter sind die typische Größe eines Wohnzimmers oder eines "
            "mittelgroßen Waschkellers. Hier kippt die Kaufentscheidung weg vom kompakten "
            "10-Liter-Gehäuse: Nicht nur das größere Luftvolumen von 62,5 m³ zählt, sondern die "
            "zusätzliche Feuchtelast durch nasse Wäsche, Kochen oder mehrere Personen. Ein zu "
            "kleiner 2-Liter-Tank stoppt mitten im Trocknungsdurchgang, obwohl die Wäsche noch "
            "klamm ist."
        ),
        "tldr": (
            "Für 25 m² — besonders mit Wäscheständer — lohnt die <strong>20-Liter-Nennklasse</strong> "
            "mit großem Tank (3,0 bis 4,8 L) oder Schlauchablauf. Der MeacoDry Arete One 20L "
            "entzieht laut Hersteller 8,5 L/24h bei 20 °C / 60 % RH (216 W = 0,06 € pro Stunde)."
        ),
        "h2_sizing": "62,5 m³ plus nasse Wäsche: warum der 2-Liter-Tank hier nervt",
        "p_sizing": [
            (
                "Eine geschleuderte Waschmaschinenladung trägt je nach Schleuderdrehzahl noch "
                "mehrere Liter Restwasser in den Raum. Während ein 12-Liter-Gerät bei reinem "
                "Wohnraumbetrieb genügt, läuft es bei zwei Wäscheständern pro Woche deutlich länger "
                "und füllt kleine Tanks schneller bis zur Abschaltgrenze."
            ),
            (
                "Mit einem 4,8-Liter-Tank (wie beim MeacoDry Arete One 20L) oder einem "
                "angeschlossenen Kondensatschlauch mit durchgängigem Gefälle läuft ein "
                "Trocknungszyklus ohne Unterbrechung durch. Wer zusätzlich einen "
                "Wärmepumpentrockner besitzt, rechnet erst nach: "
                "<a href=\"/waeschetrockner-oder-luftentfeuchter.html\">Wäschetrockner oder "
                "Luftentfeuchter vergleichen</a>."
            ),
        ],
        "h2_rec": "20-Liter-Klasse für 25 m²: Tankgröße gegen Stellfläche abwägen",
        "badge": "20-L-Klasse · Großer Tank & Wäschemodus",
        "rec_model": "MeacoDry Arete One 20L",
        "rec_asin": "B093TK2M7F",
        "rec_slug": "meaco-one-20",
        "rec_p": (
            "Für 25 m² Wohnraum oder Waschkeller kombiniert der <strong>MeacoDry Arete One 20L</strong> "
            "einen 4,8-Liter-Tank mit dokumentierten 8,5 L/24h bei 20 °C / 60 % RH (216 W) und "
            "≤40 dB(A) laut Datenblatt. Wer eine günstigere 20-Liter-Standardklasse mit 3,0-L-Tank "
            "und Timer prüft, findet als Alternative den Comfee MDDF-20DEN7 — dort fehlen jedoch "
            "vergleichbare Hersteller-Entzugsdaten für 20 °C / 60 % RH."
        ),
        "pro": "✓ 4,8-L-Tank für ganze Wäscheladungen &nbsp; ✓ Belegte 20-°C- und 10-°C-Daten",
        "con": "✕ Höheres Gewicht und größerer Platzbedarf als 10–12-L-Geräte",
        "h2_cost": "216 W im Wäsche- und Wohnbetrieb: was ein 6-Stunden-Durchgang kostet",
        "p_cost": (
            "Bei 216 W Aufnahme und 0,30 €/kWh liegt eine volle Betriebsstunde bei "
            "<strong>0,06 €</strong> (216 ÷ 1.000 × 0,30 € = 0,0648 €). Ein geschlossener "
            "6-Stunden-Wäschedurchgang verbraucht 1,30 kWh und kostet damit 0,39 € — bei "
            "0,35 €/kWh sind es 0,45 €. Miss bei Bedarf den realen Verbrauch inklusive "
            "Hygrostatpausen mit einem Steckdosenmessgerät nach. Mehr: "
            "<a href=\"/guide/waesche-trocknen-wohnung.html\">Wäsche in der Wohnung trocknen</a>."
        ),
        "h2_extra": "Schlauchablauf im Waschkeller: Gefälle statt Knick",
        "p_extra": [
            (
                "Soll der Entfeuchter im 25-m²-Waschkeller unbeaufsichtigt laufen, reicht die "
                "Angabe „Schlauchanschluss“ allein nicht: Kondenswasser fließt ohne eingebaute "
                "Pumpe nur durch Schwerkraft ab. Der Schlauch braucht durchgehendes Gefälle bis "
                "zum Bodenablauf oder tiefer stehenden Kanister."
            ),
            (
                "Liegt der Abfluss höher als der Auslassstutzen am Gerät, hilft nur ein Podest "
                "oder ein Modell mit integrierter Kondensatpumpe. Prüfe auch die Temperatur: "
                "Fällt der Waschkeller im Winter unter 12 °C, lies zuerst "
                "<a href=\"/guide/luftentfeuchter-keller.html\">Keller-Entfeuchter nach Temperatur</a>."
            ),
        ],
        "faqs": [
            (
                "Welche Leistungsklasse ist für 25 m² mit Wäschetrocknen sinnvoll?",
                "Eine 20-Liter-Nennklasse mit mindestens 3 bis 4,8 Litern Tankvolumen oder "
                "Schlauchanschluss. Sie bewältigt die zusätzliche Feuchte einer ganzen "
                "Wäscheladung ohne ständiges Tankleeren.",
            ),
            (
                "Was kostet ein 6-Stunden-Wäschedurchgang bei 216 W?",
                "Bei 216 W und 0,30 €/kWh ergeben 6 Stunden rund 1,30 kWh beziehungsweise 0,39 € "
                "(bei 0,35 €/kWh sind es 0,45 €).",
            ),
            (
                "Reicht ein 12-Liter-Gerät für 25 m² ohne Wäschetrocknen?",
                "In einem normal beheizten 25-m²-Wohnzimmer ohne zusätzliche Wäschelast kann ein "
                "effizientes 12-Liter-Gerät ausreichen, läuft aber länger als ein 20-Liter-Modell.",
            ),
            (
                "Brauche ich für 25 m² zwingend einen Ablaufschlauch?",
                "Im Wohnzimmer genügt ein 4- bis 5-Liter-Tank meist völlig. Im Waschkeller spart "
                "ein Schlauch mit durchgehendem Gefälle das tägliche Ausgießen.",
            ),
        ],
        "cta_text": "<strong>20-L-Entfeuchter mit großem Tank auf Amazon.de prüfen</strong> — auf 20-°C-Entzugsdaten, Tankvolumen und Schlauchoption achten:",
        "cta_asin": "B093TK2M7F",
        "cta_slug": "meaco-one-20",
        "related": [
            ("/waeschetrockner-oder-luftentfeuchter.html", "Wäschetrockner oder Luftentfeuchter: kWh-Rechner →"),
            ("/guide/waesche-trocknen-wohnung.html", "Wäsche in der Wohnung trocknen ohne Schimmel →"),
            ("/guide/luftentfeuchter-dauerbetrieb-stromkosten.html", "Luftentfeuchter im Dauerbetrieb: Stromkosten →"),
        ],
    },
    30: {
        "title": "Luftentfeuchter für 30 m²: Offener Wohnbereich & Flur (2026)",
        "desc": (
            "30 m² (75 m³) liegen selten hinter vier geschlossenen Wänden. Warum offene "
            "Türen die Leistung verwässern, 20–25-L-Wahl und Luftzirkulation."
        ),
        "og_title": "Luftentfeuchter für 30 m²: Offener Wohnbereich",
        "og_desc": "Luftaustausch über offene Türen, gezielte Raumtrennung und 20–25-L-Geräte für 30 m².",
        "h1": "Luftentfeuchter für 30 m²: Warum offene Grundrisse die Regel aushebeln",
        "sub": (
            "Rund 75 m³ Volumen — aber nur bei geschlossener Tür. Im offenen Wohn-Ess-Bereich "
            "zieht der Entfeuchter sonst die Feuchte aus Küche und Flur ständig nach."
        ),
        "lead": (
            "Dreißig Quadratmeter gehören in modernen Wohnungen fast nie zu einem einzelnen, "
            "abgeschlossenen Zimmer, sondern zu einem offenen Wohn- und Essbereich mit "
            "Übergang zur Küche oder zum Flur. Das erklärt die häufigste Enttäuschung in "
            "dieser Größenklasse: Das Gerät läuft stundenlang, der Tank füllt sich — aber das "
            "Hygrometer sinkt kaum unter 60 %, weil über offene Durchgänge permanent feuchte "
            "Luft nachströmt."
        ),
        "tldr": (
            "Für 30 m² passt eine <strong>20–25-Liter-Nennklasse</strong> mit starkem Luftdurchsatz "
            "und großem Tank (ab 4,8 L). Entscheidend im offenen Grundriss: Beim gezielten "
            "Entfeuchten Türen zu Bad und Schlafzimmer schließen und das Gerät mittig aufstellen."
        ),
        "h2_sizing": "75 m³ nominal — aber 120 m³ real, sobald Küche und Flur offen stehen",
        "p_sizing": [
            (
                "Rechnerisch entsprechen 30 m² bei 2,50 m Deckenhöhe 75 m³ Luft. Steht die "
                "Verbindung zu einem 12-m²-Flur und einer offenen 10-m²-Küche dauerhaft offen, "
                "arbeitet der Entfeuchter faktisch gegen 52 m² (130 m³) und zusätzlich gegen "
                "Kochdampf."
            ),
            (
                "Zwei Konsequenzen daraus: Erstens lieber zur 20- bis 25-Liter-Klasse greifen "
                "statt ein 12-Liter-Gerät am Limit laufen zu lassen; zweitens Türen zu besonders "
                "feuchten oder kalten Nebenräumen schließen, damit das Gerät nicht dauerhaft fremde "
                "Luftmassen trocknen muss. Bei stagnierendem Tank lohnt zudem "
                "<a href=\"/guide/luftentfeuchter-zieht-kein-wasser.html\">Luftentfeuchter zieht "
                "kein Wasser — Ursachen prüfen</a>."
            ),
        ],
        "h2_rec": "20–25-Liter-Gerät für 30 m²: Luftumwälzung schlägt reinen Literwert",
        "badge": "Großer Wohnbereich · 20–25 L Nennwert",
        "rec_model": "MeacoDry Arete One 25L",
        "rec_asin": "B09477NMMJ",
        "rec_slug": "meaco-one-25",
        "rec_p": (
            "Für große Wohn-Ess-Bereiche um 30 m² bieten <strong>20- bis 25-Liter-Modelle mit "
            "4,8-L-Tank</strong> (wie MeacoDry Arete One 20L oder die größere 25L-Variante) "
            "genug Luftumwälzung, um auch entfernte Außenecken mitzuerfassen. Wichtig: "
            "Aufstellort frei wählen (mindestens 20 bis 30 cm Abstand zu Wänden und Sofa) und "
            "mit einem zweiten Hygrometer an der kältesten Ecke gegenprüfen."
        ),
        "pro": "✓ Höhere Luftumwälzung für tiefe Räume &nbsp; ✓ 4,8-L-Tank seltener leeren",
        "con": "✕ Bei offenen Durchgängen steigt die Laufzeit deutlich an",
        "h2_cost": "Stromverbrauch im offenen Raum: warum geschlossene Türen bares Geld sparen",
        "p_cost": (
            "Ein 20-Liter-Kompressor um 216 W kostet bei 0,30 €/kWh rund <strong>0,06 € pro "
            "Stunde</strong> (bei 300 W sind es 0,09 € pro Stunde). Der Kostenhebel liegt im "
            "30-m²-Grundriss nicht in 20 Watt Geräteunterschied, sondern in der Laufzeit: "
            "Schaltet der Hygrostat nach 3 Stunden ab (0,19 €), kostet das weniger als die "
            "Hälfte von 8 Stunden Dauerlauf gegen eine offene Küche (0,52 €). Zur genauen "
            "Messung: <a href=\"/guide/stromkosten-rechner.html\">Stromkosten-Rechner</a>."
        ),
        "h2_extra": "Zwei Messpunkte im 30-m²-Raum decken stille Feuchtenester auf",
        "p_extra": [
            (
                "In langgestreckten Wohnbereichen zeigt der Gerätesensor am Standort oft schon "
                "52 % an, während am sieben Meter entfernten Erkerfenster noch 66 % herrschen. "
                "Platziere den Entfeuchter daher nicht in einer Nische, sondern möglichst nahe an "
                "der Hauptfeuchtequelle."
            ),
            (
                "Entsteht beim Kochen viel Wasserdampf, hilft zuerst eine laufende "
                "Dunstabzugshaube oder kurzes Querlüften. Ergänzend zur Schimmelprävention: "
                "<a href=\"/guide/luftentfeuchter-gegen-schimmel.html\">Luftentfeuchter gegen "
                "Schimmel — Grenzen und Wirkung</a>."
            ),
        ],
        "faqs": [
            (
                "Welche Entfeuchtergröße passt für einen offenen 30-m²-Wohnbereich?",
                "Plane 20 bis 25 Liter/Tag Nennklasse mit großem Tank (ab etwa 4 bis 5 Litern) "
                "ein. Wenn Küche oder Flur dauerhaft offen anschließen, zählt faktisch die "
                "verbundene Gesamtfläche.",
            ),
            (
                "Warum fällt die Luftfeuchte im 30-m²-Raum trotz Entfeuchter kaum?",
                "Häufig strömt über offene Türen feuchte Luft aus Flur, Bad oder Küche nach, oder "
                "das Gerät steht in einer Ecke ohne freie Luftzirkulation.",
            ),
            (
                "Was kostet der Betrieb im 30-m²-Wohnbereich pro Stunde?",
                "Bei 216 bis 300 W Leistungsaufnahme und 0,30 €/kWh ergeben sich 0,06 bis 0,09 € "
                "je voller Betriebsstunde. Mit geschlossenen Türen erreicht der Hygrostat sein "
                "Ziel deutlich schneller.",
            ),
            (
                "Ein großes 25-L-Gerät oder zwei kleine 10-L-Geräte für 30 m²?",
                "Für einen zusammenhängenden 30-m²-Raum ist ein einzelnes 20–25-L-Gerät meist "
                "praktischer und wartungsärmer. Zwei Geräte lohnen erst bei getrennten Zimmern "
                "mit geschlossenen Türen.",
            ),
        ],
        "cta_text": "<strong>20–25-L-Entfeuchter für große Wohnbereiche auf Amazon.de prüfen</strong> — auf Luftdurchsatz, Tankvolumen und Hygrostat achten:",
        "cta_asin": "B09477NMMJ",
        "cta_slug": "meaco-one-25",
        "related": [
            ("/guide/luftentfeuchter-zieht-kein-wasser.html", "Luftentfeuchter zieht kein Wasser — woran es liegt →"),
            ("/guide/luftentfeuchter-gegen-schimmel.html", "Luftentfeuchter gegen Schimmel — hilft das wirklich? →"),
            ("/guide/luftentfeuchter-ratgeber.html", "Luftentfeuchter-Ratgeber: 10 °C vs. 20 °C Vergleich →"),
        ],
    },
    40: {
        "title": "Luftentfeuchter für 40 m²: Altbau, Hobbyraum & 12-°C-Grenze (2026)",
        "desc": (
            "40 m² (100–112 m³): Bei hohen Altbau-Decken oder unbeheizten Großräumen "
            "entscheidet die Temperatur zwischen 25-L-Kompressor und Adsorption. Kosten & Ablauf."
        ),
        "og_title": "Luftentfeuchter für 40 m²: Großer Altbau & Hobbyraum (112 m³)",
        "og_desc": "Kompressor vs. Adsorption unter 12 °C, 112 m³ Altbau-Volumen und Dauerablauf für 40 m².",
        "h1": "Luftentfeuchter für 40 m²: Wenn Raumtemperatur und Deckenhöhe entscheiden",
        "sub": (
            "100 m³ bei Standarddecke, 112 m³ im hohen Altbau — und in unbeheizten Räumen unter 12 °C "
            "bricht jeder Kompressor massiv ein. Erst messen, dann Bauart festlegen."
        ),
        "lead": (
            "Vierzig Quadratmeter sind selten ein normales Schlafzimmer, sondern fast immer "
            "ein großer Altbau-Wohnraum mit 2,80 bis 3,20 m Deckenhöhe, ein ausgebauter Hobbyraum "
            "oder ein unbeheizter Nutzbereich. Genau hier versagt die einfache Quadratmeter-Tabelle: "
            "Zwischen einem 20 °C warmen Altbau-Zimmer und einem 9 °C kalten Natursteinraum "
            "liegen nicht nur andere Literwerte, sondern zwei völlig verschiedene Gerätetypen."
        ),
        "tldr": (
            "Für 40 m² ab 15 °C Raumtemperatur passt ein <strong>25-Liter-Kompressor</strong> "
            "mit Dauerablauf. Bleibt der Großraum im Winter dauerhaft unter 10–12 °C, entzieht ein "
            "<strong>Adsorptionsentfeuchter</strong> (z. B. Meaco DD8L Junior, 330/650 W) "
            "zuverlässiger als vereisende Verdichtergeräte."
        ),
        "h2_sizing": "100 bis 112 m³ und die 12-°C-Schwelle: Kompressor oder Adsorption?",
        "p_sizing": [
            (
                "40 m² bei 2,80 m Altbau-Deckenhöhe bedeuten 112 m³ Luftvolumen — mehr als das "
                "Vierfache eines 10-m²-Bads. Gleichzeitig entscheidet die Temperatur über die "
                "Technik: Selbst ein starker 20-Liter-Kompressor wie der MeacoDry Arete One 20L "
                "fällt laut Herstellerdaten von 8,5 L/24h (bei 20 °C / 60 % RH) auf 3,4 L/24h bei "
                "10 °C / 60 % RH ab und taut bei noch kälteren Werten häufig ab."
            ),
            (
                "In unbeheizten Kellern zwischen 5 und 12 °C arbeiten Adsorptionsentfeuchter ohne "
                "Kühlmittel-Kompressor stabiler — sie ziehen allerdings mehr Strom (beim Meaco DD8L "
                "Junior 330 W in Stufe 1 bis 650 W in Stufe 2) und geben spürbare Abwärme an den "
                "Keller ab. Detailvergleich: <a href=\"/guide/luftentfeuchter-keller.html\">"
                "Luftentfeuchter für den Keller</a>."
            ),
        ],
        "h2_rec": "Zwei Wege für 40 m²: beheizter Altbau vs. unbeheizter Großraum",
        "badge": "Großraum & Altbau · 25 L oder Adsorption",
        "rec_model": "Meaco DD8L Junior Adsorptionsentfeuchter",
        "rec_asin": "B085D9N28F",
        "rec_slug": "dd8l-junior",
        "rec_p": (
            "Ist dein 40-m²-Raum auf mindestens 15 °C temperiert, arbeitet ein großer "
            "<strong>25-Liter-Kompressor</strong> (wie der MeacoDry Arete One 25L) "
            "energiesparender je entzogenem Liter. Bleibt der Raum dagegen dauerhaft unter 12 °C, "
            "ist ein <strong>Adsorptionsgerät mit Schlauchanschluss</strong> (z. B. Meaco DD8L "
            "Junior) die robustere Alternative gegen Vereisung."
        ),
        "pro": "✓ Entzieht auch bei 5–12 °C stabil &nbsp; ✓ Schlauchanschluss für Dauerbetrieb",
        "con": "✕ Höhere Leistungsaufnahme (330–650 W) als Kompressoren bei 20 °C",
        "h2_cost": "Stromkosten bei 40 m²: Kompressor (180–300 W) gegen Adsorption (330–650 W)",
        "p_cost": (
            "Bei 0,30 €/kWh kostet ein Kompressor im 10-°C-Betrieb mit 180 W rund "
            "<strong>0,05 € pro Stunde</strong> (bei 300 W: 0,09 €/h), holt in eiskalten "
            "Räumen aber weniger Wasser aus der Luft. Ein Adsorptionsgerät liegt bei 330 W "
            "bei <strong>0,10 € pro Stunde</strong> und bei 650 W bei <strong>0,20 € pro "
            "Stunde</strong>. Miss vor Dauerbetrieb unbedingt, ob die Feuchte aus der Luft "
            "stammt oder aus dem Mauerwerk nachdrückt — gegen aufsteigende Nässe hilft kein "
            "Entfeuchter der Welt. Mehr: <a href=\"/guide/schimmel-im-keller-entfernen.html\">"
            "Feuchte und Schimmel im Untergeschoss einordnen</a>."
        ),
        "h2_extra": "Baufeuchte ausschließen & Sommer-Lüftungsfalle im 40-m²-Großraum vermeiden",
        "p_extra": [
            (
                "Salzausblühungen, abplatzender Putz oder nasse Sockelleisten deuten auf "
                "defekte Außenabdichtung oder Leitungsschäden hin. Ein Entfeuchter bekämpft dann "
                "nur das Symptom bei hohen Stromkosten — hier braucht es zuerst eine bauliche "
                "Diagnose."
            ),
            (
                "Zweite Hauptursache in großen unbeheizten Räumen ist falsches Lüften an schwülen Tagen: "
                "Warme Außenluft kondensiert sofort an kalten Wänden. Prüfe vor dem Öffnen "
                "der Fenster den Taupunkt: <a href=\"/guide/keller-lueften-sommer.html#taupunkt\">"
                "Taupunkt-Rechner für kühle Räume</a>."
            ),
        ],
        "faqs": [
            (
                "Welcher Luftentfeuchter passt für einen 40-m²-Raum unter 12 °C?",
                "Unter 10 bis 12 °C verliert ein Kompressor deutlich an Entzugsleistung. Ein "
                "Adsorptionsentfeuchter mit Schlauchanschluss arbeitet bei diesen Temperaturen "
                "stabiler, verbraucht aber 330 bis 650 W.",
            ),
            (
                "Was kostet ein Entfeuchter für 40 m² an Strom pro Stunde?",
                "Bei 0,30 €/kWh liegt ein Kompressor (180–300 W) bei 0,05 bis 0,09 € pro Stunde, "
                "ein Adsorptionsgerät (330–650 W) bei 0,10 bis 0,20 € pro Stunde. Mit Hygrostat "
                "läuft das Gerät nur bis zur Zielfeuchte.",
            ),
            (
                "Reicht ein einzelnes Gerät für 40 m² im Altbau mit hohen Decken?",
                "Bei einem offenen 40-m²-Raum bis 112 m³ reicht meist ein kräftiges 25-L-Gerät "
                "bei guter Luftzirkulation. Sind mehrere Nebenräume durch Türen getrennt, "
                "erreicht ein einzelnes Gerät die Nachbarzimmer nicht zuverlässig.",
            ),
            (
                "Hilft ein Luftentfeuchter bei Hitze und Schwüle im 40-m²-Wohnraum?",
                "Gegen die Raumtemperatur nicht — er gibt sogar etwas Abwärme ab. Gegen drückende "
                "Schwüle schon, weil trockenere Luft bei gleicher Temperatur spürbar angenehmer "
                "wirkt als 70 % relative Feuchte.",
            ),
        ],
        "cta_text": "<strong>Leistungsstarke Entfeuchter für 40 m² &amp; Altbau auf Amazon.de prüfen</strong> — je nach Temperatur 25-L-Kompressor oder Adsorption wählen:",
        "cta_asin": "B085D9N28F",
        "cta_slug": "dd8l-junior",
        "related": [
            ("/guide/luftentfeuchter-keller.html", "Luftentfeuchter für den Keller: 10 °C vs. 20 °C →"),
            ("/guide/keller-lueften-sommer.html", "Keller richtig lüften: Taupunkt-Rechner →"),
            ("/guide/schimmel-im-keller-entfernen.html", "Schimmel im Keller: Ursache und Grenzen →"),
            ("/it/guide/deumidificatore-40-mq.html", "Diese Seite auf Italienisch →"),
        ],
    },
}


def render_body(qm: int, a: dict) -> str:
    rec_url = dp_url(a["rec_asin"])
    cta_url = dp_url(a["cta_asin"])
    p_sizing = "\n  ".join(f"<p>{p}</p>" for p in a["p_sizing"])
    p_extra = "\n  ".join(f"<p>{p}</p>" for p in a["p_extra"])
    faqs = "\n  ".join(f"<p><strong>{q}</strong><br>{ans}</p>" for q, ans in a["faqs"])
    rel = "\n    ".join(f'<a href="{u}">{lbl}</a>' for u, lbl in a["related"])
    return f"""
  <h2>{a['h2_sizing']}</h2>
  {p_sizing}

  <h2>{a['h2_rec']}</h2>
  <div class="rec">
    <span class="badge">{a['badge']}</span>
    <p style="margin:6px 0 0;font-size:11.5px;color:#7a8b98;">Anzeige · Affiliate-Link — für dich derselbe Preis</p>
    <p style="margin:8px 0 4px;">{a['rec_p']}</p>
    <p style="margin:4px 0 8px;font-size:13.5px;"><span style="color:#177245;">{a['pro']}</span> &nbsp; <span style="color:#9a3412;">{a['con']}</span></p>
    <a style="display:inline-block;background:#f59e0b;color:#1a2733;font-weight:800;padding:9px 16px;border-radius:8px;text-decoration:none;font-size:14px;" href="{rec_url}" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="{TAG}" data-slot="card" data-slug="{a['rec_slug']}">{a['rec_model']}: Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a>
  </div>

  <h2>{a['h2_cost']}</h2>
  <p>{a['p_cost']}</p>

  <h2>{a['h2_extra']}</h2>
  {p_extra}

  <h2>Häufige Fragen</h2>
  {faqs}

  <div class="cta-box">
    <p style="margin-bottom:6px;">{a['cta_text']}</p>
    <p style="margin:0 0 12px;font-size:11.5px;color:#7a8b98;">Anzeige · Affiliate-Link — für dich derselbe Preis</p>
    <a class="btn" href="{cta_url}" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="{TAG}" data-slot="card" data-slug="{a['cta_slug']}">Aktuellen Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a>
  </div>

  <div class="related">
    <strong>Weitere Ratgeber</strong>
    {rel}
  </div>
"""


def sub_once(s: str, pat: str, repl: str, label: str, path: str) -> str:
    out, n = re.subn(pat, lambda _: repl, s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"differentiate_dehum_qm: {os.path.basename(path)}: expected 1 match for {label}, got {n}")
    return out


def apply_page(s: str, qm: int, a: dict, path: str = "<mem>") -> str:
    body = render_body(qm, a)

    s = sub_once(s, r"<title>.*?</title>", f"<title>{a['title']}</title>", "title", path)
    s = sub_once(s, r'<meta name="description" content=".*?">',
                 f'<meta name="description" content="{a["desc"]}">', "description", path)
    s = sub_once(s, r'<meta property="og:title" content=".*?">',
                 f'<meta property="og:title" content="{a["og_title"]}">', "og:title", path)
    s = sub_once(s, r'<meta property="og:description" content=".*?">',
                 f'<meta property="og:description" content="{a["og_desc"]}">', "og:description", path)

    extra_pattern = (
        r"(?:<!--CRO:entry-->.*?<!--/CRO:entry-->)?"
        r"(?:\s*<!--EB_SCHNELLCHECK-->.*?<!--/EB_SCHNELLCHECK-->)?"
        r"(?:\s*<!--EB_KURZ_AUSWAHL-->.*?<!--/EB_KURZ_AUSWAHL-->)?"
    )
    entry = re.search(rf"</h1>({extra_pattern})", s, re.S)
    decision = entry[1] if entry else ""
    s = sub_once(
        s,
        rf"<h1>[^<]*</h1>{extra_pattern}\s*<p>.*?</p>",
        f"<h1>{a['h1']}</h1>{decision}\n    <p>{a['sub']}</p>",
        "h1 + subline",
        path,
    )
    s = sub_once(
        s,
        r'<div class="tldr">.*?</div>',
        f'<div class="tldr"><strong>Kurz gesagt:</strong> {a["tldr"]}</div>',
        "tldr",
        path,
    )

    m_lead = re.search(r"<!--/EB_UPDATED-->\s*\n?\s*<p>.*?</p>", s, re.S)
    if not m_lead:
        raise SystemExit(f"differentiate_dehum_qm: {os.path.basename(path)}: lead paragraph not found")
    s = s[: m_lead.start()] + f"<!--/EB_UPDATED-->\n  <p>{a['lead']}</p>" + s[m_lead.end() :]

    # Preserve existing heading IDs so subsequent runs stay idempotent with build_onpage.py
    if MARK in s and MARK_END in s:
        start = s.index(MARK)
        end = s.index(MARK_END) + len(MARK_END)
        existing_region = s[start:end]
        ids = {
            text: hid
            for _lvl, hid, text in re.findall(r'<h([23]) id="([^"]+)">(.*?)</h[23]>', existing_region, re.S)
        }
        body = re.sub(
            r"<h([23])>(.*?)</h\1>",
            lambda m: (f'<h{m.group(1)} id="{ids[m.group(2)]}">{m.group(2)}</h{m.group(1)}>' if m.group(2) in ids else m.group(0)),
            body,
            flags=re.S,
        )
        s = s[:start] + MARK + body + MARK_END + s[end:]
    else:
        # Locate start right after EB_VIDEO / EB_EXPLAINER / EB_MODELS
        anchor_pos = -1
        for marker in ("<!--/EB_VIDEO-->", "<!--/EB_EXPLAINER-->", "<!--/EB_MODELS-->"):
            idx = s.find(marker)
            if idx != -1:
                anchor_pos = max(anchor_pos, idx + len(marker))
        if anchor_pos < 0:
            raise SystemExit(f"differentiate_dehum_qm: {os.path.basename(path)}: body start anchor not found")

        # Locate end right before EB_CATNEW / EB_RELATED / CRO:equipment / </article>
        tail_candidates = []
        for end_marker in ("<!--EB_CATNEW-->", "<!--EB_RELATED-->", "<!--CRO:equipment-->", "</article>"):
            pos = s.find(end_marker, anchor_pos)
            if pos != -1:
                tail_candidates.append(pos)
        if not tail_candidates:
            raise SystemExit(f"differentiate_dehum_qm: {os.path.basename(path)}: body end anchor not found")
        end_pos = min(tail_candidates)
        existing_region = s[anchor_pos:end_pos]
        ids = {
            text: hid
            for _lvl, hid, text in re.findall(r'<h([23]) id="([^"]+)">(.*?)</h[23]>', existing_region, re.S)
        }
        body = re.sub(
            r"<h([23])>(.*?)</h\1>",
            lambda m: (f'<h{m.group(1)} id="{ids[m.group(2)]}">{m.group(2)}</h{m.group(1)}>' if m.group(2) in ids else m.group(0)),
            body,
            flags=re.S,
        )
        s = s[:anchor_pos] + "\n" + MARK + body + MARK_END + "\n" + s[end_pos:]

    def fix_ld(m: re.Match) -> str:
        d = json.loads(m.group(1))
        for node in d.get("@graph", [d]):
            if node.get("@type") == "Article":
                node["headline"] = a["title"]
                node["description"] = a["desc"]
            elif node.get("@type") == "FAQPage":
                node["mainEntity"] = [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": visible(ans).strip()},
                    }
                    for q, ans in a["faqs"]
                ]
        return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False) + "</script>"

    s, n = re.subn(r'<script type="application/ld\+json">(\{.*?"@graph".*?\})</script>', fix_ld, s, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"differentiate_dehum_qm: {os.path.basename(path)}: @graph JSON-LD not found")
    assert f"{qm} m²" in a["title"], "title must keep the room size"
    return s


STUB = """<!DOCTYPE html><html lang="de"><head><title>OLD</title>
<meta name="description" content="OLD">
<meta property="og:title" content="OLD"><meta property="og:description" content="OLD">
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[
{"@type":"Article","headline":"OLD","description":"OLD"},
{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":"OLD","acceptedAnswer":{"@type":"Answer","text":"OLD"}}]}]}</script>
</head><body><header><div class="wrap"><a href="/">x</a><h1>OLD H1</h1>
    <p>OLD SUB</p></div></header><div class="wrap"><article><!--EB_UPDATED--><p>badge</p><!--/EB_UPDATED-->
  <p>OLD LEAD</p>
  <div class="tldr">OLD TLDR</div>
<!--EB_MODELS--><div>shelf</div><!--/EB_MODELS-->
<!--EB_EXPLAINER--><div>ex</div><!--/EB_EXPLAINER-->
  <h2>OLD H2</h2><p>old</p>
<!--EB_RELATED--><div>rel</div><!--/EB_RELATED-->
</article></div></body></html>"""


def selftest() -> int:
    ok = True

    def ck(cond: bool, msg: str) -> None:
        nonlocal ok
        if not cond:
            print(f"❌ selftest: {msg}")
            ok = False

    ck(set(ANGLES) == {10, 15, 25, 30, 40}, f"unexpected room sizes: {sorted(ANGLES)}")

    def strip_n(x: str) -> str:
        return re.sub(r"\d+([.,]\d+)?", "#", x)

    hardcoded_price_re = re.compile(r"(?:\bab|\bca\.|Preis:|UVP:?)\s*\d[\d.,]*(?:\s*[–-]\s*\d[\d.,]*)?\s*(?:€|&euro;|EUR)\b", re.I)

    for qm, a in ANGLES.items():
        ck(len(a["title"]) <= TITLE_MAX, f"{qm} m²: title {len(a['title'])} > {TITLE_MAX}")
        ck(len(a["desc"]) <= DESC_MAX, f"{qm} m²: desc {len(a['desc'])} > {DESC_MAX}")
        ck(f"{qm} m²" in a["title"], f"{qm} m²: title must keep room size")
        rendered = render_body(qm, a)
        v = visible(rendered + " " + a["title"] + " " + a["desc"] + " " + a["lead"] + " " + a["tldr"])
        ck(not re.search(r"\b(?:Testsieger|Bester)\b", v, re.I), f"{qm} m²: UWG forbidden word")
        ck(not hardcoded_price_re.search(v), f"{qm} m²: hardcoded ab/ca. € phrase found")
        for blk in re.findall(r'<div class="(?:rec|cta-box)">.*?</div>', rendered, re.S):
            ck("Anzeige" in blk, f"{qm} m²: affiliate block missing Anzeige label")

    for field in ("title", "desc", "h1", "h2_sizing", "h2_rec", "h2_cost", "h2_extra", "lead", "tldr"):
        seen = {}
        for qm, a in ANGLES.items():
            key = strip_n(a[field])
            if key in seen:
                ck(False, f"{field}: {qm} m² and {seen[key]} m² share template copy")
            seen[key] = qm

    once = apply_page(STUB, 15, ANGLES[15])
    twice = apply_page(once, 15, ANGLES[15])
    ck(once == twice, "second run must be idempotent")
    ck("<!--EB_EXPLAINER-->" in once and "<!--EB_RELATED-->" in once, "must preserve EB_EXPLAINER and EB_RELATED")
    vtxt = visible(once)
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', once, re.S).group(1))
    faq = [n for n in ld["@graph"] if n["@type"] == "FAQPage"][0]
    ck(len(faq["mainEntity"]) == 4, "4 FAQ entries expected in JSON-LD")
    for it in faq["mainEntity"]:
        ck(it["name"] in vtxt, f"FAQ question not visible: {it['name'][:50]}")
        ck(" ".join(it["acceptedAnswer"]["text"].split()) in vtxt, f"FAQ answer not verbatim: {it['name'][:50]}")
    ck(once.count("<h2>") >= 4, "needs >=4 h2 for TOC")
    ck("OLD LEAD" not in vtxt and "OLD TLDR" not in vtxt and "OLD H1" not in once, "old copy must be replaced")

    try:
        apply_page(STUB.replace("<!--/EB_EXPLAINER-->", "").replace("<!--/EB_MODELS-->", ""), 15, ANGLES[15])
        ck(False, "missing body start anchor must fail loudly")
    except SystemExit:
        pass

    print("✅ differentiate_dehum_qm selftest passed" if ok else "")
    return 0 if ok else 1


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())

    n = 0
    for qm, a in sorted(ANGLES.items()):
        path = os.path.join(GUIDE, f"luftentfeuchter-{qm}-qm.html")
        if not os.path.exists(path):
            continue
        s = open(path, encoding="utf-8").read()
        new = apply_page(s, qm, a, path)
        if new != s:
            open(path, "w", encoding="utf-8").write(new)
            n += 1
    print(
        f"differentiate_dehum_qm: {n} page(s) rewritten, "
        f"{len(glob.glob(os.path.join(GUIDE, 'luftentfeuchter-*-qm.html')))} in the family"
    )


if __name__ == "__main__":
    main()
