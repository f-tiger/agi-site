#!/usr/bin/env python3
"""
Batch-generate 15 high-intent German long-tail calculator/comparison pages on getecoback.com.

Groups:
  A (5): Winter appliance & electricity-rate switch (Amazon.de /dp/ winter slots + Stromwechsel CPA slot)
  B (5): >2 kWh balcony storage ROI post-subsidy
  C (5): 2027 EU Battery Passport QR check (funneling merchants to https://www.siteready-eu.com/)

Uses existing getecoback.com static HTML layout, CSS, GA4 (G-E2V0Q9SJ9V), and JSON-LD (zero UI framework changes).
"""
from __future__ import annotations

import html
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
GUIDE_DIR = SITE / "guide"
DATE_ISO = "2026-12-24"
DATE_DE = "24. Dezember 2026"
BASE_URL = "https://getecoback.com"

# Reference template to borrow exact EcoBack navigation, styles, footer & tracking chrome
REF_PAGE = GUIDE_DIR / "duschen-kosten-rechner.html"


def extract_chrome() -> tuple[str, str, str, str, str]:
    raw = REF_PAGE.read_text(encoding="utf-8")
    eb_style = re.search(r'(<style id="eb-chrome">.*?</style>)', raw, re.S)
    eb_nav = re.search(r'(<!--EB_NAV-->.*?<!--/EB_NAV-->)', raw, re.S)
    eb_footer = re.search(r'(<!--EB_FOOTER-->.*?<!--/EB_FOOTER-->)', raw, re.S)
    eb_track = re.search(r'(<!--EB_TRACK-->.*?<!--/EB_TRACK-->)', raw, re.S)
    consent_css = re.search(r'(<link rel="stylesheet" href="/analytics-assets/consent\.css[^"]*">)', raw)
    consent_js = re.search(r'src="(/analytics-assets/consent\.mjs[^"]*)"', raw)
    return (
        eb_style.group(1) if eb_style else "",
        eb_nav.group(1) if eb_nav else "",
        eb_footer.group(1) if eb_footer else "",
        eb_track.group(1) if eb_track else "",
        (consent_css.group(1) if consent_css else "") + "|" + (consent_js.group(1) if consent_js else "/analytics-assets/consent.mjs"),
    )


PAGES: list[dict] = [
    # --- GROUP A: 5 Winter appliance & electricity-rate switch pages ---
    {
        "slug": "luftentfeuchter-stromkosten-berechnen-2027",
        "group": "A",
        "category_name": "Luftqualität",
        "category_href": "/kategorie/luftqualitaet.html",
        "title": "Luftentfeuchter Stromkosten berechnen 2027 (0,37 €/kWh)",
        "meta_desc": "Was kostet ein Luftentfeuchter im Winter 2027 pro Tag, Monat und Saison bei 0,37 €/kWh? Sofort-Rechner mit Laufzeit, Wattzahl und Stromtarif-Vergleich.",
        "h1": "Luftentfeuchter Stromkosten berechnen 2027",
        "lead": "Mit realistischer Wattzahl, Laufzeit und deinem aktuellen Arbeitspreis (z. B. 0,37 €/kWh) berechnest du sofort die echten Monats- und Winterkosten — inklusive Stromtarif-Wechselpotenzial.",
        "calc_type": "appliance_kwh",
        "calc_title": "Sofort-Rechner: Luftentfeuchter-Stromkosten 2027",
        "calc_defaults": {"w1": 240, "h1": 6, "days": 150, "price": 0.37, "alt_price": 0.29},
        "calc_labels": ("Leistungsaufnahme (Watt)", "Laufzeit pro Tag (Stunden)", "Heiztage pro Winter", "Aktueller Strompreis (€/kWh)", "Vergleichstarif (€/kWh)"),
        "intro_p": "Viele Kompressor-Luftentfeuchter verbrauchen real 180–320 Watt im Dauerlauf. Bei 240 W, 6 Stunden täglich und 0,37 €/kWh entstehen 0,53 € pro Tag bzw. rund 80 € pro Winter (150 Tage). Ein Wechsel auf einen 0,29-€/kWh-Tarif senkt allein den Betrieb dieses Geräts um über 17 € — auf den gesamten Haushalt gerechnet (3.500 kWh) sogar um 280 € pro Jahr.",
        "table_rows": [
            ("180 W · 4 h/Tag", "0,72 kWh", "0,27 €", "40 € / Winter"),
            ("240 W · 6 h/Tag", "1,44 kWh", "0,53 €", "80 € / Winter"),
            ("350 W · 10 h/Tag (Keller)", "3,50 kWh", "1,30 €", "194 € / Winter"),
        ],
        "table_headers": ("Betriebsprofil", "Strom/Tag", "Kosten bei 0,37 €", "150 Wintertage"),
        "faqs": [
            ("Wie viel Strom verbraucht ein Luftentfeuchter in 24 Stunden?", "Ein 240-Watt-Gerät im Dauerlauf braucht bis zu 5,76 kWh/Tag (~2,13 € bei 0,37 €/kWh). Mit Hygrostat-Abschaltung halbiert sich der reale Verbrauch oft auf 2,0–3,0 kWh."),
            ("Wann lohnt sich ein Stromanbieterwechsel 2027?", "Sobald dein Arbeitspreis über 0,33 €/kWh liegt oder du noch in der teuren Grundversorgung bist, bringt ein Wechsel auf ca. 0,27–0,30 €/kWh sofort spürbare Entlastung."),
        ],
    },
    {
        "slug": "heizluefter-vs-infrarotheizung-kosten-037-cent",
        "group": "A",
        "category_name": "Heizen",
        "category_href": "/kategorie/heizen.html",
        "title": "Heizlüfter vs. Infrarotheizung Kosten bei 0,37 €/kWh",
        "meta_desc": "Direktvergleich Heizlüfter (2000 W) gegen Infrarotheizung (450 W) bei 0,37 €/kWh: Stromkosten pro Stunde, Monat und Winter exakt durchrechnen.",
        "h1": "Heizlüfter vs. Infrarotheizung: Kosten bei 0,37 €/kWh",
        "lead": "Beide wandeln Strom 1:1 in Wärme um — doch die gezielte Strahlungswärme einer 450-W-Infrarotplatte gegen einen 2.000-W-Heizlüfter verändert deine Winterrechnung drastisch.",
        "calc_type": "compare_watts",
        "calc_title": "Kostenvergleich: Heizlüfter vs. Infrarotheizung",
        "calc_defaults": {"w1": 2000, "w2": 450, "hours": 3, "days": 120, "price": 0.37},
        "calc_labels": ("Heizlüfter Leistung (W)", "Infrarotheizung Leistung (W)", "Nutzung pro Tag (h)", "Tage pro Winter", "Strompreis (€/kWh)"),
        "intro_p": "Physikalisch liefert jede Elektro-Direktheizung pro kWh Strom eine kWh Wärme (COP 1,0). Der Unterschied liegt in der Nutzung: Ein 2.000-W-Heizlüfter kostet bei 0,37 €/kWh rund 0,74 €/Stunde (266 € im Winter bei 3 h/Tag). Eine gezielt ausgerichtete 450-W-Infrarotheizung am Schreibtisch braucht nur 0,17 €/Stunde (60 € im Winter).",
        "table_rows": [
            ("Heizlüfter 2.000 W", "2,00 kWh/h", "0,74 €/h", "266 € / Winter (3 h/Tag)"),
            ("Ölradiator 1.500 W", "1,50 kWh/h", "0,56 €/h", "200 € / Winter (3 h/Tag)"),
            ("Infrarotpanel 450 W", "0,45 kWh/h", "0,17 €/h", "60 € / Winter (3 h/Tag)"),
        ],
        "table_headers": ("Gerätetyp", "Verbrauch", "Kosten bei 0,37 €", "120 Tage × 3 h"),
        "faqs": [
            ("Ist eine Infrarotheizung sparsamer als ein Heizlüfter?", "Nur durch geringere Nennleistung und punktuelle Erwärmung von Körpern statt Luftvolumen. Pro erzeugter Kilowattstunde Wärme sind beide gleich teuer."),
            ("Wie messe ich den realen Verbrauch an der Steckdose?", "Mit einem geeichten Steckdosen-Messgerät wie dem Brennenstuhl PM 231 E siehst du sofort Taktung, kWh und echte Euro-Kosten."),
        ],
    },
    {
        "slug": "oekostrom-wechseln-rechner-mieter",
        "group": "A",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "Ökostrom wechseln Rechner für Mieter 2027",
        "meta_desc": "Als Mieter Ökostrom wechseln und 2027 bis zu 350 € sparen: Arbeitspreis, Grundpreis und Kündigungsfrist sofort im Rechner prüfen.",
        "h1": "Ökostrom wechseln: Rechner für Mieter 2027",
        "lead": "Mieter brauchen keine Zustimmung des Vermieters für den Stromtarifwechsel. Vergleiche deinen aktuellen Vertrag (oder die Grundversorgung) mit einem echten Ökostromtarif.",
        "calc_type": "tariff_switch",
        "calc_title": "Stromwechsel-Ersparnis-Rechner (Mieter 2027)",
        "calc_defaults": {"kwh": 2800, "old_ct": 39.5, "old_base": 15.0, "new_ct": 28.9, "new_base": 12.5},
        "calc_labels": ("Jahresverbrauch (kWh)", "Alter Arbeitspreis (ct/kWh)", "Alter Grundpreis (€/Monat)", "Neuer Arbeitspreis (ct/kWh)", "Neuer Grundpreis (€/Monat)"),
        "intro_p": "Ein durchschnittlicher 2-Personen-Mieterhaushalt verbraucht etwa 2.500 bis 3.000 kWh pro Jahr. Wer von 39,5 ct/kWh (Grundversorgung) auf 28,9 ct/kWh wechselt, spart allein über den Arbeitspreis 297 € pro Jahr — zuzüglich 30 € Ersparnis beim Grundpreis.",
        "table_rows": [
            ("1 Person (1.500 kWh)", "158 €/Jahr", "188 €/Jahr (inkl. Grundpreis)", "37 ct → 29 ct"),
            ("2 Personen (2.800 kWh)", "297 €/Jahr", "327 €/Jahr (inkl. Grundpreis)", "39,5 ct → 28,9 ct"),
            ("4 Personen (4.200 kWh)", "420 €/Jahr", "456 €/Jahr (inkl. Grundpreis)", "38 ct → 28 ct"),
        ],
        "table_headers": ("Haushalt", "Arbeitspreis-Differenz", "Gesamtersparnis ca.", "Beispiel-Tarifsprung"),
        "faqs": [
            ("Kann ich als Mieter meinen Stromanbieter selbst wechseln?", "Ja. Solange du einen eigenen Stromzähler und Vertrag hast, entscheidet allein der Mieter — der Vermieter muss nicht zustimmen."),
            ("Wie lang ist die Kündigungsfrist in der Grundversorgung?", "In der gesetzlichen Grundversorgung gilt eine Kündigungsfrist von nur 2 Wochen; eine Stromunterbrechung ist gesetzlich ausgeschlossen."),
        ],
    },
    {
        "slug": "waermepumpentrockner-vs-luftentfeuchter-stromkosten-2027",
        "group": "A",
        "category_name": "Luftqualität",
        "category_href": "/kategorie/luftqualitaet.html",
        "title": "Wärmepumpentrockner vs. Luftentfeuchter Stromkosten 2027",
        "meta_desc": "Wäsche im Winter günstig trocknen: Wärmepumpentrockner vs. Luftentfeuchter bei 0,37 €/kWh pro Ladung und Jahr exakt vergleichen.",
        "h1": "Wärmepumpentrockner vs. Luftentfeuchter: Stromkosten 2027",
        "lead": "Welche Methode trocknet deine Wäsche im kalten Winter am günstigsten und verhindert zugleich Schimmel an Außenwänden? Rechne mit deiner echten Ladungszahl pro Woche.",
        "calc_type": "compare_kwh_load",
        "calc_title": "Rechner: Trocknungskosten pro Ladung & Jahr",
        "calc_defaults": {"k1": 1.6, "k2": 0.9, "loads_wk": 4, "weeks": 28, "price": 0.37},
        "calc_labels": ("Wärmepumpentrockner (kWh/Ladung)", "Luftentfeuchter (kWh/Ladung)", "Ladungen pro Woche", "Winterwochen/Jahr", "Strompreis (€/kWh)"),
        "intro_p": "Ein moderner Wärmepumpentrockner braucht rund 1,4–1,9 kWh pro voller Ladung (0,52–0,70 € bei 0,37 €/kWh). Ein effizienter Kompressor-Luftentfeuchter im geschlossenen Bad oder Trockenraum liegt bei 0,8–1,2 kWh je Trockengang und entzieht nebenbei der Raumluft überschüssige Feuchte gegen Schimmelbildung.",
        "table_rows": [
            ("Kondenstrockner alt (3,8 kWh)", "1,41 € / Ladung", "157 € / Winter", "Sehr hoch"),
            ("Wärmepumpentrockner (1,6 kWh)", "0,59 € / Ladung", "66 € / Winter", "Gering"),
            ("Luftentfeuchter (0,9 kWh)", "0,33 € / Ladung", "37 € / Winter", "Sehr gering + Raumschutz"),
        ],
        "table_headers": ("Trockenmethode", "Kosten (0,37 €/kWh)", "112 Ladungen/Winter", "Feuchterisiko"),
        "faqs": [
            ("Lohnt sich ein Luftentfeuchter statt Trockner für Schimmel-Prävention?", "Ja, wenn du regelmäßig auf dem Wäscheständer trocknest: Der Entfeuchter schützt Wände vor Kondenswasser und ersetzt das teure Stoßlüften beheizter Luft."),
            ("Wann ist ein Wärmepumpentrockner bequemer?", "Bei großen Familien mit mehr als 6 Ladungen pro Woche verkürzt ein Wärmepumpentrockner die Trockenzeit von 6–10 Stunden auf 2–3 Stunden."),
        ],
    },
    {
        "slug": "grundversorgung-strom-kuendigen-ersparnis-rechner-2027",
        "group": "A",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "Grundversorgung Strom kündigen: Ersparnis-Rechner 2027",
        "meta_desc": "Noch in der Grundversorgung? Berechne sofort deinen jährlichen Aufpreis gegenüber Sondertarifen und nutze die 2-Wochen-Kündigungsfrist 2027.",
        "h1": "Grundversorgung Strom kündigen: Ersparnis-Rechner 2027",
        "lead": "Millionen Haushalte zahlen stillschweigend 8–15 ct/kWh zu viel in der Ersatz- oder Grundversorgung. Prüfe deinen genauen Jahresverlust in 10 Sekunden.",
        "calc_type": "tariff_switch",
        "calc_title": "Rechner: Was kostet mich die Grundversorgung 2027?",
        "calc_defaults": {"kwh": 3500, "old_ct": 41.0, "old_base": 16.5, "new_ct": 28.5, "new_base": 12.9},
        "calc_labels": ("Jahresverbrauch (kWh)", "Grundversorgung (ct/kWh)", "Grundversorgung Grundpreis (€/M)", "Sondertarif (ct/kWh)", "Sondertarif Grundpreis (€/M)"),
        "intro_p": "Bei 3.500 kWh Jahresverbrauch schlägt eine Differenz zwischen 41,0 ct/kWh (Grundversorgung) und 28,5 ct/kWh (Neuvertrag mit 12 Monaten Preisgarantie) mit 437,50 € allein beim Arbeitspreis zu Buche — inklusive niedrigerem Grundpreis fast 481 € pro Jahr.",
        "table_rows": [
            ("2.000 kWh / Jahr", "820 € + 198 €", "570 € + 155 €", "293 € Ersparnis"),
            ("3.500 kWh / Jahr", "1.435 € + 198 €", "998 € + 155 €", "481 € Ersparnis"),
            ("5.000 kWh / Jahr", "2.050 € + 198 €", "1.425 € + 155 €", "668 € Ersparnis"),
        ],
        "table_headers": ("Verbrauch", "Grundversorgung (41 ct)", "Sondertarif (28,5 ct)", "Jährliche Differenz"),
        "faqs": [
            ("Übernimmt der neue Anbieter die Kündigung?", "Ja. Du erteilst bei Vertragsschluss das Mandat, der neue Versorger kündigt deine Grundversorgung fristgerecht innerhalb von 14 Tagen."),
            ("Worauf sollte ich beim Tarifvergleich 2027 achten?", "Wähle 12 Monate eingeschränkte Preisgarantie, keine Vorauskasse, keine Paketpreise und kurze Verlängerung (max. 1 Monat)."),
        ],
    },

    # --- GROUP B: 5 >2kWh balcony storage ROI pages (post-subsidy) ---
    {
        "slug": "balkonkraftwerk-2kwh-speicher-amortisation-ohne-foerderung",
        "group": "B",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "Balkonkraftwerk 2 kWh Speicher: Amortisation ohne Förderung",
        "meta_desc": "Lohnt sich ein 2 kWh Balkonkraftwerk-Speicher 2027 ohne Förderung? Exakter ROI-Rechner mit Zyklen, Eigenverbrauch und Strompreis (0,37 €/kWh).",
        "h1": "Balkonkraftwerk 2 kWh Speicher: Amortisation ohne Förderung 2027",
        "lead": "Ohne kommunalen Zuschuss entscheidet allein deine abendliche Grundlast über die Amortisationszeit eines 2-kWh-LiFePO4-Speichers. Rechne mit deinem echten Kaufpreis und Stromtarif.",
        "calc_type": "battery_roi",
        "calc_title": "ROI-Rechner: 2 kWh Balkonkraftwerk-Speicher",
        "calc_defaults": {"cap_kwh": 2.0, "cost_eur": 790, "cycles": 240, "eff_pct": 85, "price": 0.37},
        "calc_labels": ("Speicherkapazität (kWh)", "Anschaffungspreis (€)", "Vollzyklen pro Jahr", "System-Wirkungsgrad (%)", "Strompreis (€/kWh)"),
        "intro_p": "Ein 2-kWh-Speicher für rund 790 € schafft bei typischer Balkonkraftwerk-Leistung (800 Wp–1.600 Wp Modulen) etwa 220–260 Vollzyklen pro Jahr. Mit 85 % Round-Trip-Effizienz werden ca. 408 kWh jährlich zusätzlich selbst genutzt — das spart bei 0,37 €/kWh rund 151 €/Jahr (Amortisation ca. 5,2 Jahre ohne Förderung).",
        "table_rows": [
            ("2,0 kWh · 690 €", "240 Zyklen · 85 %", "151 € / Jahr", "4,6 Jahre"),
            ("2,0 kWh · 790 €", "240 Zyklen · 85 %", "151 € / Jahr", "5,2 Jahre"),
            ("2,0 kWh · 990 €", "220 Zyklen · 82 %", "134 € / Jahr", "7,4 Jahre"),
        ],
        "table_headers": ("Speicher & Preis", "Nutzungsannahme", "Ersparnis (0,37 €)", "Amortisation"),
        "faqs": [
            ("Ab wie viel kWh gilt die EU-Batterieverordnung 2027 für Speicher?", "Stationäre Speicher ab 2 kWh gelten nach Verordnung (EU) 2023/1542 als Industriebatterien und benötigen ab 18. Februar 2027 einen digitalen Batteriepass per QR-Code."),
            ("Rechnet sich ein 2 kWh Speicher bei 0,29 €/kWh noch?", "Bei günstigerem Stromtarif verlängert sich die Amortisation um 1–2 Jahre — wichtig bleibt ein Kaufpreis unter 400 €/kWh."),
        ],
    },
    {
        "slug": "vde-0126-95-balkonkraftwerk-speicher-regeln-2027",
        "group": "B",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "VDE 0126-95 Balkonkraftwerk Speicher Regeln 2027",
        "meta_desc": "VDE 0126-95 Stecker-Solargeräte-Norm & 2027 Regeln für Balkonkraftwerke mit >2 kWh Speicher: 800 W Einspeisung, 2000 Wp Modulleistung und Prüf-Check.",
        "h1": "VDE 0126-95: Balkonkraftwerk & Speicher Regeln 2027",
        "lead": "Welche Leistungsgrenzen gelten 2027 für Steckersolargeräte mit Speicher? Prüfe Einspeiseleistung, Modulgrenze, Stecker-Anforderungen und Batteriepass-Pflicht auf einen Blick.",
        "calc_type": "battery_roi",
        "calc_title": "Ertrags- & Regel-Check: 800 VA Wechselrichter + Speicher",
        "calc_defaults": {"cap_kwh": 2.56, "cost_eur": 890, "cycles": 230, "eff_pct": 84, "price": 0.37},
        "calc_labels": ("Speicherkapazität (kWh)", "Gesamtpreis Speicher (€)", "Vollzyklen pro Jahr", "Wirkungsgrad (%)", "Strompreis (€/kWh)"),
        "intro_p": "Die Steckersolar-Praxis unterscheidet klar zwischen Wechselrichter-Einspeiseleistung (800 VA), Modulleistung (je nach Norm-/Gesetzesstand für steckerfertige Solargeräte typ. 960 Wp–2.000 Wp) und Speicherkapazität. Wer über 2 kWh Speicherkapazität geht, sollte neben der Marktstammdatenregister-Anmeldung auch auf den ab 18.02.2027 verpflichtenden EU-Batteriepass achten.",
        "table_rows": [
            ("800 VA Einspeiselimit", "Wechselrichter-Ausgang", "Gesetzliches Steckersolar-Limit", "Pflicht"),
            ("Batteriepass (>2 kWh)", "Ab 18.02.2027", "EU 2023/1542 Art. 77", "Hersteller/Importeur"),
            ("MaStR-Registrierung", "Innerhalb 1 Monat", "Bundesnetzagentur online", "Betreiber"),
        ],
        "table_headers": ("Prüfpunkt", "Grenzwert / Stichtag", "Rechtsgrundlage", "Verantwortlich"),
        "faqs": [
            ("Muss ein Balkonkraftwerk mit Speicher im Marktstammdatenregister angemeldet werden?", "Ja. Sowohl das Steckersolargerät als auch der dazugehörige Stromspeicher müssen vereinfacht im MaStR eingetragen werden."),
            ("Gilt für 2,56 kWh Speicher ab 2027 eine QR-Code-Pflicht?", "Ja. Über 2 kWh fällt das Modul unter die Industriebatterie-Pflichten der EU-Batterieverordnung mit QR-Link zum digitalen Batteriepass."),
        ],
    },
    {
        "slug": "balkonkraftwerk-3kwh-vs-5kwh-speicher-kosten-vergleich",
        "group": "B",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "Balkonkraftwerk 3 kWh vs. 5 kWh Speicher Kosten-Vergleich",
        "meta_desc": "3 kWh oder 5 kWh Erweiterungsakku am Balkonkraftwerk? Lohnt sich der Aufpreis ohne Förderung 2027? Direkter Amortisations-Rechner.",
        "h1": "Balkonkraftwerk 3 kWh vs. 5 kWh Speicher: Kosten-Vergleich",
        "lead": "Größere Speicher senken den Euro-Preis pro kWh — aber nur volle Zyklen zahlen den Aufpreis zurück. Vergleiche 3 kWh gegen 5 kWh anhand deiner echten Nachtlast.",
        "calc_type": "compare_batteries",
        "calc_title": "Vergleichsrechner: 3 kWh vs. 5 kWh Speicher",
        "calc_defaults": {"cap1": 3.0, "cost1": 990, "cyc1": 210, "cap2": 5.0, "cost2": 1490, "cyc2": 150, "price": 0.37},
        "calc_labels": ("Speicher A (kWh)", "Preis A (€)", "Zyklen A/Jahr", "Speicher B (kWh)", "Preis B (€)", "Zyklen B/Jahr", "Strompreis (€/kWh)"),
        "intro_p": "Mit einem klassischen 800-W-Balkonkraftwerk schafft ein 5-kWh-Speicher im Jahresmittel deutlich weniger Vollzyklen als ein 3-kWh-Akku, weil an Herbst- und Wintertagen nicht genug Solarüberschuss zum Vollladen entsteht. Erst bei 1.600–2.000 Wp Modulleistung und hoher Nachtlast (>350 W) zieht der 5-kWh-Speicher gleich.",
        "table_rows": [
            ("3,0 kWh · 990 € (330 €/kWh)", "210 Zyklen · 84 %", "196 €/Jahr", "5,1 Jahre"),
            ("5,0 kWh · 1.490 € (298 €/kWh)", "150 Zyklen · 84 %", "233 €/Jahr", "6,4 Jahre"),
            ("5,0 kWh · 1.490 € (großes Modulfeld)", "200 Zyklen · 84 %", "311 €/Jahr", "4,8 Jahre"),
        ],
        "table_headers": ("Konfiguration", "Reale Nutzung", "Ersparnis (0,37 €)", "Amortisation"),
        "faqs": [
            ("Kann man einen 2 kWh Speicher später mit Erweiterungsakkus auf 5 kWh ausbauen?", "Ja, viele LiFePO4-Systeme sind modular. Achte darauf, dass der Erweiterungsakku dasselbe BMS-Protokoll unterstützt und ab 2027 einen eigenen EU-Batteriepass-QR-Code trägt."),
            ("Wann sind 5 kWh sinnvoller als 3 kWh?", "Wenn dein Haushalt nachts kontinuierlich >300 W zieht (z. B. Aquarium, Server, Wärmepumpe, E-Bike-Ladung abends) und du 4 Module installiert hast."),
        ],
    },
    {
        "slug": "lifepo4-erweiterungsakku-balkonkraftwerk-bms-rechner",
        "group": "B",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "LiFePO4 Erweiterungsakku & BMS-Verlust Rechner 2027",
        "meta_desc": "Berechne nutzbare kWh, Entladetiefe (DoD), BMS-Eigenverbrauch und Euro-Rendite deines LiFePO4-Erweiterungsakkus am Balkonkraftwerk.",
        "h1": "LiFePO4 Erweiterungsakku: BMS-Verlust & Nutzkapazität berechnen",
        "lead": "Auf dem Datenblatt stehen 2,0 kWh — real nutzbar sind nach Entladetiefe, BMS-Eigenverbrauch und Wechselrichter-Verlusten oft nur 1,5 kWh. Rechne realistisch.",
        "calc_type": "battery_roi",
        "calc_title": "Netto-Nutzkapazität & ROI-Rechner (LiFePO4 + BMS)",
        "calc_defaults": {"cap_kwh": 2.048, "cost_eur": 549, "cycles": 250, "eff_pct": 80, "price": 0.37},
        "calc_labels": ("Nennkapazität Erweiterung (kWh)", "Preis Erweiterungsakku (€)", "Zusatz-Vollzyklen/Jahr", "Effektive Effizienz inkl. BMS (%)", "Strompreis (€/kWh)"),
        "intro_p": "Ein Erweiterungsakku mit 2.048 Wh Nennkapazität unterliegt bei 10–15 % BMS-/Standby- und Wandlungsverlusten sowie 90 % empfohlener Entladetiefe (DoD) einer realen Netto-Abgabe von ca. 1,64 kWh pro Zyklus. Erst die Netto-Rechnung zeigt, ob der Zusatzakku seine Kosten innerhalb der Garantiezeit einspielt.",
        "table_rows": [
            ("2,048 kWh Nennwert", "100 % Datenblatt", "Brutto-Speicher", "Basis"),
            ("90 % DoD (Schutzreserve)", "1,843 kWh", "Im Akku verfügbar", "-10 %"),
            ("80 % Gesamtwirkungsgrad", "1,638 kWh", "Real im Hausnetz", "-20 %"),
        ],
        "table_headers": ("Stufe", "Kapazität/Zyklus", "Wirkung", "Verlustanteil"),
        "faqs": [
            ("Braucht ein LiFePO4-Erweiterungsakku mit geteiltem BMS einen Batteriepass?", "Nach Verordnung (EU) 2023/1542 entscheidet die Gesamtkapazität des in Verkehr gebrachten Energiespeichersystems: Über 2 kWh ist ab Februar 2027 ein Batteriepass erforderlich."),
            ("Wie lange hält ein LiFePO4-Akku real?", "Typische Marken-Zellen liefern 4.000–6.000 Zyklen bis 80 % Restkapazität — in der Praxis begrenzt meist die Elektronik/Garantie (10 Jahre) die Nutzungsdauer."),
        ],
    },
    {
        "slug": "balkonkraftwerk-speicher-winter-ertrag-strompreis-037",
        "group": "B",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "Balkonkraftwerk Speicher Winter-Ertrag bei 0,37 €/kWh",
        "meta_desc": "Wie viel Strom liefert ein Balkonkraftwerk-Speicher von November bis Februar? Winter-Ertrags- und Frostschutz-Rechner bei 0,37 €/kWh.",
        "h1": "Balkonkraftwerk Speicher im Winter: Realer Ertrag bei 0,37 €/kWh",
        "lead": "Zwischen November und Februar erzeugt ein Balkonkraftwerk nur 12–18 % seines Jahresertrags. Rechne ehrlich durch, was dein Speicher im Winter tatsächlich einspart.",
        "calc_type": "winter_solar",
        "calc_title": "Winter-Ertragsrechner (Nov–Feb, 120 Tage)",
        "calc_defaults": {"wp": 1600, "yield_factor": 0.14, "self_use_pct": 85, "price": 0.37},
        "calc_labels": ("Installierte Modulleistung (Wp)", "Winter-Anteil am Jahresertrag (0.12–0.18)", "Eigenverbrauch durch Speicher (%)", "Strompreis (€/kWh)"),
        "intro_p": "Bei 1.600 Wp Modulleistung und einem Jahresertrag von rund 1.440 kWh fallen in den vier Wintermonaten (Nov–Feb) lediglich ca. 200 kWh an — oft komplett direkt von Kühlschrank und Router verbraucht. Der Speicher spielt seinen großen Vorteil von März bis Oktober aus.",
        "table_rows": [
            ("800 Wp (2 Module)", "~100 kWh (Nov–Feb)", "~37 € Gesamtwert", "Oft kaum Speicherladung"),
            ("1.600 Wp (4 Module)", "~200 kWh (Nov–Feb)", "~74 € Gesamtwert", "Teilweise Speicherladung"),
            ("2.000 Wp steil (60°)", "~270 kWh (Nov–Feb)", "~100 € Gesamtwert", "Beste Winter-Ausbeute"),
        ],
        "table_headers": ("Modulfeld", "Ertrag Nov–Feb", "Wert bei 0,37 €/kWh", "Speicher-Effekt"),
        "faqs": [
            ("Darf ein LiFePO4-Speicher bei Frost auf dem Balkon geladen werden?", "Ohne integrierte Akku-Heizung sperrt das BMS das Laden bei unter 0 °C, um Zellschäden (Lithium-Plating) zu vermeiden. Ein keller- oder witterungsgeschützter Standort erhöht den Winter-Ertrag."),
            ("Wie viel Prozent der Jahresersparnis liefert der Winter?", "Nur etwa 12–18 %. Den Großteil deiner Amortisation verdienen Balkonkraftwerk und Speicher zwischen März und Oktober."),
        ],
    },

    # --- GROUP C: 5 German 2027 EU Battery QR check pages (funnel to siteready-eu.com) ---
    {
        "slug": "eu-batteriepass-2027-qr-code-pflicht-ebike-haendler",
        "group": "C",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "EU-Batteriepass 2027: QR-Code-Pflicht für E-Bike-Händler",
        "meta_desc": "Ab 18. Februar 2027 gilt die EU-Batteriepass-Pflicht für alle LMT-E-Bike-Akkus ohne 2-kWh-Ausnahme. Checkliste & Live-Prüfer für Shopify/WooCommerce.",
        "h1": "EU-Batteriepass 2027: QR-Code-Pflicht für E-Bike-Händler",
        "lead": "Pedelec-, E-Bike-, E-Scooter- und Lastenrad-Akkus (LMT) unterliegen ab dem 18. Februar 2027 der strengen Batteriepass-Pflicht nach Verordnung (EU) 2023/1542 — auch unter 2 kWh.",
        "calc_type": "dpp_deadline",
        "calc_title": "Schnell-Check: Ist mein E-Bike-Shop ab 18.02.2027 betroffen?",
        "calc_defaults": {"skus": 12, "unit_price": 450, "cny_days": 44},
        "calc_labels": ("Anzahl betroffener Akku-SKUs", "Ø Verkaufswert pro Akku (€)", "Tage bis CNY-Druckfreeze (06.02.2027)"),
        "intro_p": "Anders als reine Gerätebatterien haben LMT-Traktionsakkus (Light Means of Transport) KEINE 2-kWh-Bagatellgrenze. Schon ein 500-Wh-Pedelec-Akku benötigt ab 18.02.2027 einen maschinenlesbaren GS1-Digital-Link-QR-Code (/01/{GTIN-14}/21/{Serial}) ohne Tracking-Cookies oder GA4 auf der Pass-Seite (TDDDG § 25).",
        "table_rows": [
            ("LMT E-Bike / Pedelec Akku", "Ab 0 Wh (keine Grenze)", "18.02.2027", "GS1 /01/ QR-Code Pflicht"),
            ("CO2-Fußabdruck-Anzeige (Zeile 17)", "Laut EU-Leitfaden Dez. 2026", "Verschoben", "Aktuell noch nicht nötig"),
            ("Lieferketten-Sorgfaltspflicht", "EU-Anpassung Dez. 2026", "August 2027", "Vorhandene Specs genügen"),
        ],
        "table_headers": ("Prüfgegenstand", "Geltungsbereich", "Stichtag", "Bedeutung für Händler"),
        "faqs": [
            ("Benötigt ein 500 Wh E-Bike-Akku wirklich einen EU-Batteriepass?", "Ja. Für LMT-Batterien nach Art. 77 der Verordnung (EU) 2023/1542 existiert keine 2-kWh-Ausnahme."),
            ("Wann muss das Verpackungsdruck-Layout eingefroren sein?", "Für asiatische Lieferketten liegt der praktische CNY-Druckfreeze vor dem 6. Februar 2027 — druckfertige CMYK-K100-QR-Codes müssen vorher unter einer stabilen eigenen Domain (id.ihrshop.de) fixiert sein."),
        ],
        "siteready_cta": True,
    },
    {
        "slug": "batterieverordnung-2027-balkonkraftwerk-speicher-ab-2kwh",
        "group": "C",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "Batterieverordnung 2027: Balkonkraftwerk-Speicher ab 2 kWh",
        "meta_desc": "Verordnung (EU) 2023/1542 für Balkonkraftwerk- und Heimspeicher ab 2 kWh: Pflichtdaten, QR-Code-Zollcheck & Live-Domain-Test vor dem 18.02.2027.",
        "h1": "Batterieverordnung 2027: Balkonkraftwerk-Speicher ab 2 kWh",
        "lead": "Sobald ein Balkonkraftwerk- oder LiFePO4-Heimspeicher mehr als 2 kWh Kapazität besitzt, gilt er als Industriebatterie. Ohne funktionierenden /01/ GS1-QR-Endpunkt drohen Zollstopp und Verkaufsverbot.",
        "calc_type": "dpp_deadline",
        "calc_title": "Risiko-Rechner: Lieferwert ohne gültigen /01/ Batteriepass-QR",
        "calc_defaults": {"skus": 6, "unit_price": 890, "cny_days": 44},
        "calc_labels": ("Anzahl Speicher-SKUs (>2 kWh)", "Ø Warenwert pro Speicher (€)", "Tage bis CNY-Druckfreeze (06.02.2027)"),
        "intro_p": "Viele Händler verkaufen 2,048 kWh, 2,56 kWh, 3 kWh oder 5 kWh LiFePO4-Speicher über Shopify oder WooCommerce. In unserer Benchmark-Stichprobe (n=202 EU-KMU-Shops) fehlte bei 100 % ein aktiver GS1-Digital-Link-Endpunkt (/01/). Dank EU-Leitfaden Dezember 2026 sind CO2-Fußabdruck-Anzeige (Zeile 17) und Lieferketten-Sorgfaltspflicht auf August 2027 verschoben — vorhandene Datenblätter reichen sofort aus.",
        "table_rows": [
            ("2,56 kWh LiFePO4 Speicher", "> 2 kWh Industriebatterie", "18.02.2027", "Batteriepass Pflicht"),
            ("5,12 kWh Heimspeicher", "> 2 kWh Industriebatterie", "18.02.2027", "Batteriepass Pflicht"),
            ("Standard-Shop (/01/ Check)", "HTTP 404 im Shop", "Sofort prüfbar", "CNAME-Lock id.domain.de"),
        ],
        "table_headers": ("Produktklasse", "Einstufung", "Frist", "Status"),
        "faqs": [
            ("Zählen modulare Erweiterungsakkus zur 2-kWh-Grenze?", "Ja, maßgeblich ist die Nennkapazität der in Verkehr gebrachten Batterieeinheit bzw. des gekoppelten Speichersystems über 2 kWh."),
            ("Kann ich den QR-Code auf einer eigenen Subdomain einfrieren?", "Ja. Mit einem CNAME-Eintrag (z. B. id.ihrshop.de) bleibt die gedruckte Karton-URL dauerhaft stabil, selbst wenn Sie später das Shop-System wechseln."),
        ],
        "siteready_cta": True,
    },
    {
        "slug": "gs1-digital-link-01-batteriepass-shopify-woocommerce",
        "group": "C",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "GS1 Digital Link /01/ Batteriepass für Shopify & WooCommerce",
        "meta_desc": "Warum Shopify & WooCommerce standardmäßig HTTP 404 unter /01/{GTIN-14} liefern — und wie Sie TDDDG-§25-konforme Batteriepass-Seiten ohne Cookies ausliefern.",
        "h1": "GS1 Digital Link /01/: Batteriepass in Shopify & WooCommerce",
        "lead": "Standard-Shopthemes senden Analytics-Cookies und blockieren /01/-Routen. So erfüllen Sie GS1 Digital Link + TDDDG § 25 (Zero Cookies, Zero GA4) vor dem 18. Februar 2027.",
        "calc_type": "dpp_deadline",
        "calc_title": "Readiness-Check: SKU-Umfang für Shop-Integration",
        "calc_defaults": {"skus": 25, "unit_price": 320, "cny_days": 44},
        "calc_labels": ("Aktive Akku- & Speicher-SKUs", "Ø Netto-Warenkorb (€)", "Tage bis CNY-Druckfreeze (06.02.2027)"),
        "intro_p": "Ein konformer Batteriepass-Endpunkt unter https://id.ihrshop.de/01/{GTIN-14}/21/{Serial} muss sowohl für Verbraucher (HTML) als auch für Zoll- und Marktüberwachungsbehörden (maschinenlesbares JSON) erreichbar sein — strikt ohne Set-Cookie, ohne Werbepixel und ohne externes Tracking (TDDDG § 25).",
        "table_rows": [
            ("Shopify OS 2.0", "Kein natives /01/-Routing", "Subdomain CNAME empfohlen", "Zero-Cookie nötig"),
            ("WooCommerce", "Theme lädt oft GA4/Pixel", "Isolierte Edge-Route nötig", "Zero-Cookie nötig"),
            ("Druckdaten (CMYK K100)", "EPS/SVG/PDF-Vektor", "Bis 06.02.2027 einfrieren", "Sofort druckbar"),
        ],
        "table_headers": ("Plattform", "Standard-Lücke", "Empfohlene Lösung", "Datenschutz"),
        "faqs": [
            ("Warum darf auf der Batteriepass-Seite kein Google Analytics laufen?", "Pflichtinformationen nach EU-Batterieverordnung dürfen laut TDDDG § 25 und Datenschutzgrundsätzen nicht mit Tracking-Cookies oder Einwilligungsbannern verknüpft werden."),
            ("Wie prüfe ich, ob mein Shop schon /01/ ausliefert?", "Testen Sie https://ihrshop.de/01/ oder nutzen Sie den kostenlosen Live-Scanner auf siteready-eu.com."),
        ],
        "siteready_cta": True,
    },
    {
        "slug": "lmt-pedelec-akku-batteriepass-ohne-2kwh-ausnahme-2027",
        "group": "C",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "LMT Pedelec-Akku Batteriepass ohne 2-kWh-Ausnahme 2027",
        "meta_desc": "Warum E-Bike-, E-Scooter- und Lastenrad-Akkus unter 2 kWh trotzdem ab 18.02.2027 einen digitalen Batteriepass mit QR-Code brauchen.",
        "h1": "LMT Pedelec-Akku: Batteriepass ohne 2-kWh-Ausnahme (2027)",
        "lead": "Das häufigste Missverständnis im deutschen Fahrradhandel: „Unser Akku hat nur 720 Wh, also gilt die 2-kWh-Grenze nicht.“ Falsch — für LMT-Batterien gibt es keinerlei Untergrenze.",
        "calc_type": "dpp_deadline",
        "calc_title": "LMT-Compliance-Rechner für Fachhändler & Importeure",
        "calc_defaults": {"skus": 18, "unit_price": 590, "cny_days": 44},
        "calc_labels": ("LMT-Akku-SKUs (E-Bike/Scooter/Cargo)", "Ø Akku-Verkaufspreis (€)", "Tage bis CNY-Druckfreeze (06.02.2027)"),
        "intro_p": "Verordnung (EU) 2023/1542 unterscheidet zwischen Gerätebatterien, Industriebatterien (>2 kWh) und LMT-Batterien (Light Means of Transport: E-Bike, Pedelec, E-Scooter, S-Pedelec, Lastenrad). LMT-Batterien unterliegen ab dem 18. Februar 2027 unabhängig von Wh oder kg der Batteriepass-Pflicht.",
        "table_rows": [
            ("Pedelec-Akku 500 Wh", "LMT-Traktionsbatterie", "Pflicht ab 18.02.2027", "Keine Ausnahme"),
            ("Lastenrad-Akku 1.000 Wh", "LMT-Traktionsbatterie", "Pflicht ab 18.02.2027", "Keine Ausnahme"),
            ("E-Scooter-Akku 360 Wh", "LMT-Traktionsbatterie", "Pflicht ab 18.02.2027", "Keine Ausnahme"),
        ],
        "table_headers": ("Akkutyp", "Kategorie EU 2023/1542", "Stichtag", "2-kWh-Regel"),
        "faqs": [
            ("Gilt die Pflicht auch für Ersatzakkus und Nachrüstkits?", "Ja. Jeder einzeln in Verkehr gebrachte LMT-Akku benötigt eine eindeutige Kennzeichnung und einen abrufbaren Batteriepass-QR-Code."),
            ("Reichen vorhandene Hersteller-Datenblätter für den QR-Start?", "Ja. Durch die EU-Dezember-2026-Verschiebung von Zeile 17 (CO2-Fußabdruck) und Sorgfaltspflichten (Aug. 2027) genügt der technische Basis-Datensatz."),
        ],
        "siteready_cta": True,
    },
    {
        "slug": "eu-batteriepass-cmyk-qr-code-druckdaten-zoll-check-2027",
        "group": "C",
        "category_name": "Energie sparen",
        "category_href": "/kategorie/energie-sparen.html",
        "title": "EU-Batteriepass CMYK QR-Code Druckdaten & Zoll-Check 2027",
        "meta_desc": "Druckfertige CMYK K100 QR-Codes für Verpackungen vor dem 06.02.2027 (CNY-Freeze) erstellen und EU-Zoll-Cutoff am 18.02.2027 absichern.",
        "h1": "EU-Batteriepass: CMYK-QR-Code Druckdaten & Zoll-Check 2027",
        "lead": "Vor dem chinesischen Neujahr (6. Februar 2027) schließen Karton- und Etikettendruckereien ihre Läufe. So frieren Sie Ihren stabilen id.<domain>-QR-Code rechtzeitig im Vektorformat ein.",
        "calc_type": "dpp_deadline",
        "calc_title": "Container- & Drucklauf-Check (CNY-Freeze 06.02.2027)",
        "calc_defaults": {"skus": 8, "unit_price": 750, "cny_days": 44},
        "calc_labels": ("Offene Produktions-SKUs", "Ø Stückwert im Container (€)", "Tage bis CNY-Druckfreeze (06.02.2027)"),
        "intro_p": "Ein RGB-Screenshot aus einem Online-QR-Generator verschwimmt im Offsetdruck und verletzt oft die GS1-Ruhezone (Quiet Zone). Für den EU-Zoll am 18. Februar 2027 benötigen Importeure reine CMYK-K100-Vektor-QR-Codes (EPS/SVG/PDF), die auf eine feste eigene Subdomain (id.ihrshop.de) zeigen — per $79 Self-Serve CNAME-Lock in wenigen Minuten einrichtbar.",
        "table_rows": [
            ("RGB-PNG-Screenshot", "Risiko: unscharf beim Druck", "Ungeeignet", "Fehleranfällig"),
            ("CMYK K100 Vektor (EPS/SVG)", "Schwarzer Kanal ohne Passerfehler", "Empfohlen", "Zollsicher"),
            ("Eigene Domain (id.domain.de)", "URL überlebt Shop-Wechsel", "CNAME-Lock $79", "Langfristig stabil"),
        ],
        "table_headers": ("Dateiformat / Routing", "Druckverhalten", "Bewertung", "EU-Zoll"),
        "faqs": [
            ("Warum ist id.ihrshop.de besser als ein Drittanbieter-Kurzlink?", "Wenn ein Drittanbieter-Dienst sein Preismodell ändert oder abgeschaltet wird, werden alle gedruckten Batteriekartons ungültig. Eine eigene CNAME-Subdomain gehört dauerhaft Ihnen."),
            ("Wie schnell kann ich meinen Status prüfen?", "Geben Sie Ihre Domain direkt auf siteready-eu.com ein — die Prüfung auf /01/ GS1-Routing und BFSG-DOM-Status läuft live ohne Login."),
        ],
        "siteready_cta": True,
    },
]


def render_calculator_html(page: dict) -> tuple[str, str]:
    ctype = page["calc_type"]
    d = page["calc_defaults"]
    labels = page["calc_labels"]
    fid = f"calc-{page['slug'][:18]}"

    if ctype == "appliance_kwh":
        fields = [
            ("w1", labels[0], d["w1"], "1", "10", "5000"),
            ("h1", labels[1], d["h1"], "0.5", "0.5", "24"),
            ("days", labels[2], d["days"], "1", "1", "365"),
            ("price", labels[3], d["price"], "0.01", "0.05", "2"),
            ("alt_price", labels[4], d["alt_price"], "0.01", "0.05", "2"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var w=+f.w1.value||0,h=+f.h1.value||0,d=+f.days.value||0,p=+f.price.value||0,a=+f.alt_price.value||0;
var kwhDay=w/1000*h,costDay=kwhDay*p,costSeason=costDay*d,altSeason=kwhDay*d*a,saveSeason=Math.max(0,costSeason-altSeason),saveHh=Math.max(0,3500*(p-a));
o.innerHTML='<strong>Tag:</strong> '+kwhDay.toFixed(2).replace('.',',')+' kWh = <b>'+costDay.toFixed(2).replace('.',',')+' €</b> · <strong>Saison:</strong> <b>'+costSeason.toFixed(0)+' €</b> · <strong>Mit Vergleichstarif:</strong> '+altSeason.toFixed(0)+' € (Gerät spart <b>'+saveSeason.toFixed(0)+' €</b>; Haushalt 3.500 kWh spart ca. <b>'+saveHh.toFixed(0)+' €/Jahr</b>).';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif ctype == "compare_watts":
        fields = [
            ("w1", labels[0], d["w1"], "50", "100", "5000"),
            ("w2", labels[1], d["w2"], "25", "50", "3000"),
            ("hours", labels[2], d["hours"], "0.5", "0.5", "24"),
            ("days", labels[3], d["days"], "1", "1", "365"),
            ("price", labels[4], d["price"], "0.01", "0.05", "2"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var w1=+f.w1.value||0,w2=+f.w2.value||0,h=+f.hours.value||0,d=+f.days.value||0,p=+f.price.value||0;
var c1=w1/1000*h*d*p,c2=w2/1000*h*d*p,diff=Math.abs(c1-c2);
o.innerHTML='<strong>Heizlüfter:</strong> '+(w1/1000*p).toFixed(2).replace('.',',')+' €/h = <b>'+c1.toFixed(0)+' €/Winter</b> · <strong>Infrarot:</strong> '+(w2/1000*p).toFixed(2).replace('.',',')+' €/h = <b>'+c2.toFixed(0)+' €/Winter</b> · <strong>Differenz:</strong> <b>'+diff.toFixed(0)+' €</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif ctype == "tariff_switch":
        fields = [
            ("kwh", labels[0], d["kwh"], "100", "500", "20000"),
            ("old_ct", labels[1], d["old_ct"], "0.1", "10", "100"),
            ("old_base", labels[2], d["old_base"], "0.5", "0", "60"),
            ("new_ct", labels[3], d["new_ct"], "0.1", "10", "100"),
            ("new_base", labels[4], d["new_base"], "0.5", "0", "60"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var k=+f.kwh.value||0,oc=+f.old_ct.value||0,ob=+f.old_base.value||0,nc=+f.new_ct.value||0,nb=+f.new_base.value||0;
var oldYr=k*oc/100+ob*12,newYr=k*nc/100+nb*12,save=oldYr-newYr;
o.innerHTML='<strong>Aktuell:</strong> '+oldYr.toFixed(0)+' €/Jahr · <strong>Neu:</strong> '+newYr.toFixed(0)+' €/Jahr · <strong>Ersparnis:</strong> <b>'+save.toFixed(0)+' €/Jahr</b> ('+(save/12).toFixed(1).replace('.',',')+' €/Monat).';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif ctype == "compare_kwh_load":
        fields = [
            ("k1", labels[0], d["k1"], "0.1", "0.1", "10"),
            ("k2", labels[1], d["k2"], "0.1", "0.1", "10"),
            ("loads_wk", labels[2], d["loads_wk"], "1", "1", "20"),
            ("weeks", labels[3], d["weeks"], "1", "1", "52"),
            ("price", labels[4], d["price"], "0.01", "0.05", "2"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var k1=+f.k1.value||0,k2=+f.k2.value||0,l=+f.loads_wk.value||0,w=+f.weeks.value||0,p=+f.price.value||0;
var n=l*w,c1=k1*p*n,c2=k2*p*n,diff=Math.abs(c1-c2);
o.innerHTML='<strong>Wärmepumpentrockner:</strong> '+(k1*p).toFixed(2).replace('.',',')+' €/Ladung = <b>'+c1.toFixed(0)+' €/Saison</b> · <strong>Luftentfeuchter:</strong> '+(k2*p).toFixed(2).replace('.',',')+' €/Ladung = <b>'+c2.toFixed(0)+' €/Saison</b> · <strong>Unterschied:</strong> <b>'+diff.toFixed(0)+' €</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif ctype == "battery_roi":
        fields = [
            ("cap_kwh", labels[0], d["cap_kwh"], "0.1", "0.5", "30"),
            ("cost_eur", labels[1], d["cost_eur"], "10", "100", "20000"),
            ("cycles", labels[2], d["cycles"], "10", "50", "500"),
            ("eff_pct", labels[3], d["eff_pct"], "1", "50", "100"),
            ("price", labels[4], d["price"], "0.01", "0.05", "2"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var cap=+f.cap_kwh.value||0,cost=+f.cost_eur.value||0,cyc=+f.cycles.value||0,eff=(+f.eff_pct.value||0)/100,p=+f.price.value||0;
var netKwh=cap*cyc*eff,saveYr=netKwh*p,roi=saveYr>0?cost/saveYr:99,perKwh=cap>0?cost/cap:0;
o.innerHTML='<strong>Nutzkapazität/Jahr:</strong> '+netKwh.toFixed(0)+' kWh · <strong>Ersparnis/Jahr:</strong> <b>'+saveYr.toFixed(0)+' €</b> · <strong>Preis/kWh:</strong> '+perKwh.toFixed(0)+' € · <strong>Amortisation:</strong> <b>'+roi.toFixed(1).replace('.',',')+' Jahre</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif ctype == "compare_batteries":
        fields = [
            ("cap1", labels[0], d["cap1"], "0.5", "1", "20"),
            ("cost1", labels[1], d["cost1"], "50", "100", "10000"),
            ("cyc1", labels[2], d["cyc1"], "10", "50", "400"),
            ("cap2", labels[3], d["cap2"], "0.5", "1", "20"),
            ("cost2", labels[4], d["cost2"], "50", "100", "10000"),
            ("cyc2", labels[5], d["cyc2"], "10", "50", "400"),
            ("price", labels[6], d["price"], "0.01", "0.05", "2"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var s1=+f.cap1.value*+f.cyc1.value*0.84*+f.price.value,r1=s1>0?+f.cost1.value/s1:99;
var s2=+f.cap2.value*+f.cyc2.value*0.84*+f.price.value,r2=s2>0?+f.cost2.value/s2:99;
o.innerHTML='<strong>Speicher A ('+f.cap1.value+' kWh):</strong> '+s1.toFixed(0)+' €/Jahr → <b>'+r1.toFixed(1).replace('.',',')+' Jahre</b> · <strong>Speicher B ('+f.cap2.value+' kWh):</strong> '+s2.toFixed(0)+' €/Jahr → <b>'+r2.toFixed(1).replace('.',',')+' Jahre</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif ctype == "winter_solar":
        fields = [
            ("wp", labels[0], d["wp"], "100", "200", "5000"),
            ("yield_factor", labels[1], d["yield_factor"], "0.01", "0.05", "0.35"),
            ("self_use_pct", labels[2], d["self_use_pct"], "5", "20", "100"),
            ("price", labels[3], d["price"], "0.01", "0.05", "2"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var wp=+f.wp.value||0,yf=+f.yield_factor.value||0,su=(+f.self_use_pct.value||0)/100,p=+f.price.value||0;
var yr=wp*0.9,win=yr*yf,used=win*su,val=used*p;
o.innerHTML='<strong>Jahresertrag (ca.):</strong> '+yr.toFixed(0)+' kWh · <strong>Winter (Nov–Feb):</strong> '+win.toFixed(0)+' kWh · <strong>Selbst genutzt:</strong> '+used.toFixed(0)+' kWh = <b>'+val.toFixed(0)+' €</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    else:  # dpp_deadline
        fields = [
            ("skus", labels[0], d["skus"], "1", "1", "500"),
            ("unit_price", labels[1], d["unit_price"], "10", "50", "10000"),
            ("cny_days", labels[2], d["cny_days"], "1", "1", "365"),
        ]
        js = f"""(function(){{
var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');
function run(){{var sk=+f.skus.value||0,up=+f.unit_price.value||0,cd=+f.cny_days.value||0;
var risk=sk*up*50;
o.innerHTML='<strong>Betroffene SKUs:</strong> '+sk+' · <strong>Beispiel-Warenwert (50 Stk./SKU):</strong> <b>'+risk.toLocaleString('de-DE')+' €</b> · <strong>Puffer bis CNY-Druckfreeze:</strong> '+cd+' Tage · <strong>Self-Serve Lock:</strong> ab $79 (id.ihrshop.de).';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""

    inputs_html = "".join(
        f'<label>{html.escape(lbl)}<input type="number" name="{name}" value="{val}" step="{step}" min="{mn}" max="{mx}" inputmode="decimal"></label>'
        for name, lbl, val, step, mn, mx in fields
    )
    calc_html = (
        f'<section class="winter-calculator" id="rechner">'
        f'<h2>{html.escape(page["calc_title"])}</h2>'
        f'<form id="{fid}"><div class="winter-fields">{inputs_html}</div>'
        f'<button type="submit">Sofort neu berechnen</button></form>'
        f'<div id="{fid}-out" aria-live="polite" style="margin-top:14px;padding:14px;background:#eef7f1;border:1px solid #cdeede;border-radius:10px;font-size:15px;"></div>'
        f'</section>'
    )
    return calc_html, f"<script>{js}</script>"


def render_monetization_block(page: dict) -> str:
    if page.get("siteready_cta"):
        return (
            '<section style="margin:24px 0;padding:20px;background:#f0fdf4;border:2px solid #065f46;border-radius:14px;">'
            '<p style="margin:0 0 6px;font-size:12px;font-weight:800;color:#065f46;text-transform:uppercase;">EU 2023/1542 · Live-Check vor dem 18.02.2027</p>'
            '<h2 style="margin:0 0 8px;font-size:1.15rem;">Prüfen Sie Ihren Shop sofort auf /01/ GS1 Digital Link &amp; CMYK-QR</h2>'
            '<p style="margin:0 0 12px;font-size:0.95rem;color:#1e293b;">Ohne Login: Live-Diagnose für Shopify &amp; WooCommerce (inkl. TDDDG-§25-Zero-Cookie-Prüfung und Self-Serve CNAME-Lock ab $79). Hinweis aus EU-Leitfaden Dez. 2026: CO2-Fußabdruck-Anzeige (Zeile 17) und Sorgfaltspflichten sind auf Aug. 2027 verschoben.</p>'
            '<a href="https://www.siteready-eu.com/?utm_source=getecoback&amp;utm_medium=guide_cta&amp;utm_campaign=dpp_2027" '
            'rel="noopener" style="display:inline-block;padding:12px 20px;background:#065f46;color:#fff;font-weight:800;border-radius:9px;text-decoration:none;">'
            'Jetzt Domain kostenlos prüfen (siteready-eu.com) →</a>'
            '</section>'
        )
    if page["group"] == "A":
        return (
            '<section class="eb-kurz-auswahl" aria-label="Messgeräte und Stromwechsel">'
            '<div class="eb-kurz-head"><div class="eb-kurz-h2" role="heading" aria-level="2">Messgeräte &amp; Stromtarif-Wechsel (Anzeige)</div>'
            '<span class="eb-kurz-kicker">Empfehlung 2027</span></div>'
            '<div class="eb-kurz-grid">'
            '<div class="eb-kurz-card"><div><span class="eb-kurz-badge">Stromkosten real messen</span><strong>Brennenstuhl Primera-Line PM 231 E</strong>'
            '<ul class="eb-kurz-specs"><li>Watt, kWh &amp; Euro-Tarifanzeige</li><li>Erfasst Taktung &amp; Standby</li><li>Brennenstuhl Art. 1506600</li></ul></div>'
            '<div><a class="eb-amz-btn" href="https://www.amazon.de/dp/B007459MH6?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="pm-231-e">Auf Amazon.de prüfen *</a></div></div>'
            '<div class="eb-kurz-card"><div><span class="eb-kurz-badge">Feuchte &amp; Taupunkt</span><strong>Govee H5075 Bluetooth Hygrometer</strong>'
            '<ul class="eb-kurz-specs"><li>App-Verlauf &amp; CSV-Export</li><li>Taupunkt-Anzeige</li><li>Sofort-Alarm bei Schimmelrisiko</li></ul></div>'
            '<div><a class="eb-amz-btn" href="https://www.amazon.de/dp/B086YX1MKB?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="govee-h5075">Auf Amazon.de prüfen *</a></div></div>'
            '<div class="eb-kurz-card"><div><span class="eb-kurz-badge">Kompakt-Hygrometer</span><strong>ThermoPro TP50 Digital</strong>'
            '<ul class="eb-kurz-specs"><li>Temperatur &amp; Luftfeuchte</li><li>24h-Min-/Max-Speicher</li><li>Magnetrückseite</li></ul></div>'
            '<div><a class="eb-amz-btn" href="https://www.amazon.de/dp/B0G1M6TKD4?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="hero" data-slug="tp50">Auf Amazon.de prüfen *</a></div></div>'
            '<div class="eb-kurz-card" style="border:2px solid #0a4d7a;"><div><span class="eb-kurz-badge" style="background:#e0f2fe;color:#0a4d7a;">Hohe Ersparnis · Stromwechsel</span><strong>Ökostrom- &amp; Sondertarif-Check 2027</strong>'
            '<ul class="eb-kurz-specs"><li>Weg von der Grundversorgung (41 ct)</li><li>12 Monate Preisgarantie prüfen</li><li>2 Wochen Kündigungsfrist</li></ul></div>'
            '<div><a class="eb-amz-btn" style="background:#0a4d7a;color:#fff;" href="/guide/oekostrom-wechseln-rechner-mieter.html">Tarif-Ersparnis jetzt berechnen →</a></div></div>'
            '</div>'
            '<p class="eb-kurz-disc">* Affiliate-Links zu Amazon.de: Für dich ändert sich der Preis nicht.</p>'
            '</section>'
        )
    # Group B: Balcony storage ROI pages also bridge >2kWh buyers & dealers to siteready-eu.com
    return (
        '<section style="margin:24px 0;padding:18px 20px;background:#f0f9ff;border:1px solid #bae6fd;border-radius:14px;">'
        '<h2 style="margin:0 0 6px;font-size:1.05rem;">Verbrauch genau messen &amp; EU-Batteriepass (&gt;2 kWh) prüfen</h2>'
        '<p style="margin:0 0 12px;font-size:0.92rem;color:#1e293b;">Miss deine echte Nacht-Grundlast mit dem Brennenstuhl PM 231 E vor dem Speicherkauf. Für Händler &amp; Importeure von Speichern &gt;2 kWh: Prüfe den ab 18.02.2027 verpflichtenden EU-Batteriepass-QR-Code.</p>'
        '<p style="margin:0;display:flex;flex-wrap:wrap;gap:10px;">'
        '<a class="eb-amz-btn" style="display:inline-block;padding:10px 16px;text-decoration:none;" href="https://www.amazon.de/dp/B007459MH6?tag=getecoback-21" target="_blank" rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" data-slot="card" data-slug="pm-231-e">Brennenstuhl PM 231 E (Amazon.de) *</a>'
        '<a href="https://www.siteready-eu.com/?utm_source=getecoback&amp;utm_medium=storage_roi&amp;utm_campaign=dpp_2027" rel="noopener" style="display:inline-block;padding:10px 16px;background:#065f46;color:#fff;font-weight:700;border-radius:8px;text-decoration:none;">EU-Batteriepass /01/ Live-Check →</a>'
        '</p></section>'
    )


def build_page(page: dict, chrome: tuple[str, str, str, str, str]) -> str:
    eb_style, eb_nav, eb_footer, eb_track, consent_pair = chrome
    consent_css, consent_js = consent_pair.split("|", 1)
    canonical = f"{BASE_URL}/guide/{page['slug']}.html"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": page["h1"],
                "description": page["meta_desc"],
                "url": canonical,
                "inLanguage": "de",
                "datePublished": DATE_ISO,
                "dateModified": DATE_ISO,
                "author": {
                    "@type": "Organization",
                    "name": "EcoBack Redaktion",
                    "url": f"{BASE_URL}/wie-wir-empfehlen.html",
                },
                "publisher": {"@id": f"{BASE_URL}/#org"},
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in page["faqs"]
                ],
            },
        ],
    }
    crumb_ld = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Startseite", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": page["category_name"], "item": f"{BASE_URL}{page['category_href']}"},
            {"@type": "ListItem", "position": 3, "name": page["h1"], "item": canonical},
        ],
    }

    calc_html, calc_js = render_calculator_html(page)
    monetization_html = render_monetization_block(page)
    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in page["table_headers"])
    tr_html = "".join(
        "<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in row) + "</tr>"
        for row in page["table_rows"]
    )
    faq_html = "".join(
        f"<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>"
        for q, a in page["faqs"]
    )

    related_links = (
        '<ul>'
        '<li><a href="/guide/luftentfeuchter-stromkosten-berechnen-2027.html">Luftentfeuchter Stromkosten berechnen 2027</a></li>'
        '<li><a href="/guide/oekostrom-wechseln-rechner-mieter.html">Ökostrom wechseln Rechner für Mieter</a></li>'
        '<li><a href="/guide/balkonkraftwerk-2kwh-speicher-amortisation-ohne-foerderung.html">Balkonkraftwerk 2 kWh Speicher Amortisation</a></li>'
        '<li><a href="/guide/eu-batteriepass-2027-qr-code-pflicht-ebike-haendler.html">EU-Batteriepass 2027 QR-Code-Pflicht E-Bike-Händler</a></li>'
        '</ul>'
    )

    return f"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(page['title'])} | EcoBack</title>
<meta name="description" content="{html.escape(page['meta_desc'])}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(page['title'])}">
<meta property="og:description" content="{html.escape(page['meta_desc'])}">
<meta property="og:url" content="{canonical}">
<link rel="stylesheet" href="/assets/winter.css">
<link rel="stylesheet" href="/assets/winter-cro.css">
{consent_css}
{eb_style}
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="/site.webmanifest">
<link rel="alternate" type="application/rss+xml" title="EcoBack Ratgeber" href="/feed.xml">
<meta name="theme-color" content="#0a4d7a">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<script type="application/ld+json" id="eb-crumb-ld">{json.dumps(crumb_ld, ensure_ascii=False)}</script>
</head>
<body class="winter-page">
{eb_nav}
<!--EB_CRUMB--><nav class="eb-crumb" aria-label="Breadcrumb"><a href="/">Startseite</a><span>›</span><a href="{page['category_href']}">{html.escape(page['category_name'])}</a><span>›</span>{html.escape(page['h1'])}</nav><div class="eb-trust"><b>🛡️ Unabhängig berechnet</b><span>·</span>Rechenwege transparent offengelegt<span>·</span><a href="/wie-wir-empfehlen.html">Methodik →</a></div><!--/EB_TRUST-->
<main class="winter-wrap">
<header class="winter-hero">
<p class="winter-kicker">EcoBack · Praxis-Rechner 2027</p>
<h1>{html.escape(page['h1'])}</h1>
<p class="winter-lead">{html.escape(page['lead'])}</p>
<p class="winter-note">EcoBack Redaktion · Stand {DATE_DE} · Quellenbasiert, keine eigenen Produkttests</p>
<a class="winter-button" href="#rechner">Mit eigenen Werten rechnen ↓</a>
</header>
{monetization_html}
<article id="entscheidung">
{calc_html}
<h2>Richtwerte &amp; Beispielrechnung 2027</h2>
<p>{html.escape(page['intro_p'])}</p>
<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>
<h2>Häufige Fragen</h2>
{faq_html}
<nav class="winter-next" aria-label="Verwandte Rechner">
<h2>Weitere 2027-Rechner &amp; Checks</h2>
{related_links}
</nav>
</article>
</main>
{eb_footer}
{eb_track}
{calc_js}
<script type="module" src="{consent_js}" data-ga4-id="G-E2V0Q9SJ9V" data-ga4-host="getecoback.com" data-ga4-page="{canonical}" data-ga4-title="{html.escape(page['title'])} | EcoBack"></script>
</body>
</html>
"""


def main() -> int:
    chrome = extract_chrome()
    generated: list[str] = []
    for p in PAGES:
        out_file = GUIDE_DIR / f"{p['slug']}.html"
        out_file.write_text(build_page(p, chrome), encoding="utf-8")
        generated.append(f"{BASE_URL}/guide/{p['slug']}.html")
        print(f"GENERATED [{p['group']}] {out_file.relative_to(ROOT)}")

    manifest = ROOT / "data" / "longtail_2027_urls.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps(generated, indent=2), encoding="utf-8")
    print(f"\nTotal generated: {len(generated)} pages -> {manifest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
