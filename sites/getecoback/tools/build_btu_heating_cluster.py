#!/usr/bin/env python3
"""
Generate 3 high-information-gain German BTU & Heating decision guides on getecoback.com
around the top-performing GA4 /guide/was-bedeutet-btu.html (354s dwell) and heating clusters.

Pages:
  1. /guide/btu-in-kw-umrechnen.html (+ .md)
  2. /guide/monoblock-oder-split-klimaanlage-miete.html (+ .md)
  3. /guide/heizkosten-pro-qm-berechnen.html (+ .md)

Zero-fabrication & compliance:
  - Uses ONLY repo-verified German Amazon.de ASINs (tag=getecoback-21) with explicit
    Anzeige / Affiliate disclosure and unified GA4 data-affiliate-event attributes.
  - Emits clean .md mirrors with zero Amazon URLs or affiliate tags.
  - Preserves zero-Amazon editorial guard on protected guides untouched.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
GUIDE_DIR = SITE / "guide"
DATE_ISO = "2026-12-24"
DATE_DE = "24. Dezember 2026"
BASE_URL = "https://getecoback.com"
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
    {
        "slug": "btu-in-kw-umrechnen",
        "category_name": "Klimaanlagen",
        "category_href": "/kategorie/klimaanlagen.html",
        "title": "BTU in kW & Watt umrechnen: Formel, Tabelle & Rechner (2026)",
        "meta_desc": "BTU/h exakt in kW und Watt Kühlleistung umrechnen (BTU ÷ 3.412 = kW). Mit Sofort-Rechner, 5.000–24.000 BTU Tabelle, Stromaufnahme (EER) und geprüften Geräten.",
        "h1": "BTU in kW & Watt umrechnen: Rechner & Tabelle",
        "lead": "1 kW Kühlleistung entspricht genau 3.412 BTU/h. Rechne jeden BTU-Wert sofort in kW, Watt Kühlleistung und die ungefähre elektrische Leistungsaufnahme (EER) um.",
        "direct_answer": "Um BTU pro Stunde (BTU/h) in Kilowatt (kW) umzurechnen, teilst du den BTU-Wert durch 3.412 (exakt 3.412,14). Beispiel: 9.000 BTU/h entsprechen 2,64 kW Kühlleistung, 12.000 BTU/h entsprechen 3,52 kW. Wichtig: Das ist die thermische Kühlleistung, nicht der Stromverbrauch aus der Steckdose — ein Gerät mit EER 2,6 zieht bei 2,6 kW Kälteleistung etwa 1,0 kW Strom.",
        "calc_kind": "btu_kw",
        "calc_title": "Sofort-Rechner: BTU/h ↔ kW & geschätzter Strombedarf",
        "table_title": "Umrechnungstabelle: 5.000 bis 24.000 BTU/h in kW & Strombedarf",
        "table_headers": ("BTU/h", "Kühlleistung (kW)", "Kühlleistung (Watt)", "Typ. Stromaufnahme (EER 2,6–3,1)", "Typische Raumgröße"),
        "table_rows": [
            ("5.000 BTU/h", "1,47 kW", "1.465 W", "ca. 500–580 W", "bis ca. 14 m²"),
            ("7.000 BTU/h", "2,05 kW", "2.051 W", "ca. 700–800 W", "15–20 m²"),
            ("9.000 BTU/h", "2,64 kW", "2.638 W", "ca. 850–1.020 W", "20–26 m²"),
            ("10.000 BTU/h", "2,93 kW", "2.931 W", "ca. 950–1.130 W", "24–30 m²"),
            ("12.000 BTU/h", "3,52 kW", "3.517 W", "ca. 1.130–1.350 W", "30–38 m²"),
            ("14.000 BTU/h", "4,10 kW", "4.103 W", "ca. 1.320–1.580 W", "38–45 m²"),
            ("18.000 BTU/h", "5,28 kW", "5.275 W", "ca. 1.500–1.900 W (Split)", "45–60 m²"),
            ("24.000 BTU/h", "7,03 kW", "7.034 W", "ca. 2.000–2.500 W (Split)", "60–80 m²"),
        ],
        "picks_title": "Geprüfte Modelle nach kW- & BTU-Klasse (Amazon.de · Anzeige)",
        "picks": [
            ("9.000 BTU · 2,6 kW", "Comfee MPPH-09CRN7", ["Monoblock mit R290-Kältemittel", "Für Schlaf- & Arbeitszimmer bis ~25 m²", "Abluftschlauch-Abdichtung einplanen"], "B07KJYD1ZP", "comfee-mpph-09crn7"),
            ("9.800 BTU · 2,9 kW", "De'Longhi PAC N90 ECO Silent", ["50–52 dB(A) Schalldruck laut Datenblatt", "Kompakte Wohnraum-Klasse", "R290 · ohne Außengerät"], "B07NC5CP6F", "delonghi-pac-n90"),
            ("12.000 BTU · 3,5 kW", "Klarstein Kraftwerk Smart 12K", ["Starke 3,5-kW-Monoblock-Klasse", "App-Steuerung & Timer", "Für warme Süd-/Dachzimmer ~30–38 m²"], "B08VWSP8FW", "klarstein-kraftwerk-12k"),
        ],
        "faqs": [
            ("Wie rechne ich BTU in kW um?", "Teile die Angabe in BTU/h durch 3.412. Beispiel: 9.000 ÷ 3.412 = 2,64 kW Kühlleistung. Rückwärts gilt: kW × 3.412 = BTU/h."),
            ("Entsprechen 9.000 BTU auch 2.600 Watt Stromverbrauch?", "Nein. 2.638 Watt sind die thermische Kühlleistung, nicht die elektrische Leistung an der Steckdose. Durch das Wärmepumpenprinzip (EER ca. 2,6) braucht ein 9.000-BTU-Monoblock etwa 950–1.050 Watt Strom pro Stunde unter Volllast."),
            ("Wie viel kW Kühlleistung brauche ich für 20 m² oder 30 m²?", "Als Faustregel gelten 80–100 Watt Kühlleistung (ca. 300–350 BTU) pro Quadratmeter bei normaler Deckenhöhe. Für 20 m² reichen meist 2,0–2,6 kW (7.000–9.000 BTU), für 30 m² rund 2,9–3,5 kW (10.000–12.000 BTU)."),
        ],
        "related": [
            ("/guide/was-bedeutet-btu.html", "Was bedeutet BTU bei Klimaanlagen? (Einfach erklärt)"),
            ("/guide/btu-rechner.html", "BTU-Rechner nach Raumgröße, Sonne & Dachgeschoss"),
            ("/guide/monoblock-oder-split-klimaanlage-miete.html", "Monoblock oder mobile Split-Klimaanlage in der Mietwohnung?"),
            ("/guide/heizkosten-pro-qm-berechnen.html", "Heizkosten pro m² berechnen: Gas, Wärmepumpe & Elektro"),
        ],
    },
    {
        "slug": "monoblock-oder-split-klimaanlage-miete",
        "category_name": "Klimaanlagen",
        "category_href": "/kategorie/klimaanlagen.html",
        "title": "Monoblock oder mobile Split-Klimaanlage in der Mietwohnung? (2026)",
        "meta_desc": "Mietrecht ohne Bohren, realer Stromverbrauch (kWh), Lautstärke (dB) und Kühlleistung im Vergleich: Monoblock vs. mobile Split (PortaSplit) für Mieter.",
        "h1": "Monoblock oder Split-Klimaanlage in der Mietwohnung?",
        "lead": "Fest installierte Splitgeräte verlangen fast immer die Zustimmung von Vermieter oder WEG. Hier siehst du sauber getrennt, wann ein Monoblock reicht und wann sich eine mobile Split-Klimaanlage ohne Bohren lohnt.",
        "direct_answer": "In deutschen Mietwohnungen darfst du ohne Genehmigung nicht durch die Außenwand bohren. Ein mobiler Monoblock (ab ~300–500 €) steht komplett innen und braucht nur eine Fensterabdichtung, erzeugt aber Unterdruck und ~50–64 dB(A) im Raum. Eine mobile Split-Klimaanlage (z. B. Midea PortaSplit mit Fensterhalterung) verlagert den Kompressor nach außen, kühlt deutlich leiser und sparsamer, benötigt aber eine passende Fensterfalz-/Balkonauflage.",
        "calc_kind": "split_monoblock",
        "calc_title": "Kosten-Check: Monoblock vs. mobile Split-Klimaanlage pro Sommer",
        "table_title": "Monoblock vs. mobile Split vs. Fest-Split in der Mietwohnung",
        "table_headers": ("Kriterium", "Mobiler Monoblock (1-Schlauch)", "Mobile Split-Klima (Fenster/Balkon)", "Fest verbaute Split-Anlage"),
        "table_rows": [
            ("Vermieter- / WEG-Genehmigung", "Nein (reversibel, kein Bohren)", "Prüfen bei Außenoptik / Nachbarlärm, kein Wanddurchbruch", "Ja, zwingend (bauliche Veränderung + Kältetechniker)"),
            ("Geräuschpegel im Schlafzimmer", "Hoch (Kompressor innen, typ. 50–64 dB(A))", "Deutlich leiser innen (Kompressor außen, ab ~39 dB(A))", "Sehr leise innen (~19–35 dB(A))"),
            ("Unterdruck / warme Nachström-Luft", "Ja — zieht warme Luft aus Flur/Ritze nach", "Nein — geschlossener Kältekreislauf", "Nein — geschlossener Kältekreislauf"),
            ("Effizienz (SEER / Strom pro Sommer)", "Niedriger (~2,6 EER · höherer kWh-Bedarf)", "Hoch (~6,1 SEER laut Herstellerdaten)", "Sehr hoch (SEER 6–8+)"),
            ("Auf- & Abbau im Herbst", "In 5 Minuten verstaut", "Halterung + Außenteil einlagern (~10 kg außen)", "Bleibt ganzjährig fest montiert"),
        ],
        "picks_title": "Geprüfte Geräte ohne Wanddurchbruch für Mieter (Amazon.de · Anzeige)",
        "picks": [
            ("Mobile Split · ohne Bohren", "Midea PortaSplit Original (4048164116478)", ["3,5 kW (12.000 BTU) Kühlen & Heizen", "Kein Unterdruck, leiser Schlafbetrieb", "Vor Kauf Fensterfalz-Maße prüfen"], "B0D3PP64JS", "midea-portasplit-original"),
            ("Monoblock · kompakt & ruhig", "De'Longhi PAC N90 ECO Silent", ["9.800 BTU · für Räume bis ~25–30 m²", "Kein Außenteil / Balkon erforderlich", "Schnell mit Fensterabdichtung einsatzbereit"], "B07NC5CP6F", "delonghi-pac-n90"),
            ("Monoblock · Einstieg 9.000 BTU", "Comfee MPPH-09CRN7", ["2,6 kW · R290-Kältemittel", "Für kleine Schlaf- & Arbeitszimmer", "Direkt betriebsbereit ohne Halterung"], "B07KJYD1ZP", "comfee-mpph-09crn7"),
        ],
        "faqs": [
            ("Darf ich als Mieter eine mobile Split-Klimaanlage am Fenster betreiben?", "Weil kein Loch durch die Fassade gebohrt wird, liegt keine klassische bauliche Substanzveränderung vor. Trotzdem solltest du auf sichere Befestigung, abtropfendes Kondenswasser und Nachtruhe-Lärmwerte für Nachbarn achten — im Zweifel kurz beim Vermieter rückversichern."),
            ("Warum kühlt ein Monoblock schlechter als ein Splitgerät mit gleicher BTU-Zahl?", "Ein 1-Schlauch-Monoblock bläst pro Stunde mehrere Hundert Kubikmeter Raumluft über den Abluftschlauch nach draußen. Durch den Unterdruck strömt warme Luft aus Nebenräumen nach, was die reale Netto-Kühlleistung senkt."),
            ("Wann lohnt sich ein Monoblock trotzdem mehr als eine mobile Split-Anlage?", "Wenn du nur wenige Hitzetage im Jahr überbrückst, keinen geeigneten Fensterfalz/Balkon für ein Außenteil hast oder das Budget klar unter 500 € liegt."),
        ],
        "related": [
            ("/guide/portasplit-vs-monoblock.html", "Detailvergleich: Midea PortaSplit vs. Monoblock"),
            ("/guide/btu-in-kw-umrechnen.html", "BTU in kW & Watt umrechnen (Rechner & Tabelle)"),
            ("/guide/was-bedeutet-btu.html", "Was bedeutet BTU bei Klimaanlagen?"),
            ("/guide/klimaanlage-mit-heizfunktion.html", "Klimaanlage mit Heizfunktion vs. Gas & Strom"),
        ],
    },
    {
        "slug": "heizkosten-pro-qm-berechnen",
        "category_name": "Heizen",
        "category_href": "/kategorie/heizen.html",
        "title": "Heizkosten pro m² berechnen (2026/27): Gas, Wärmepumpe & Strom",
        "meta_desc": "Berechne deine jährlichen und monatlichen Heizkosten pro Quadratmeter für Gas, Fernwärme, Wärmepumpe und Elektro-Zusatzheizung — mit Richtwerten für Deutschland.",
        "h1": "Heizkosten pro m² berechnen: Richtwerte & Rechner (2026/27)",
        "lead": "Gib Wohnfläche, Gebäudestandard und Energieträger ein, um deine realistischen Heizkosten pro m², Monat und Heizperiode sofort mit deutschen Vergleichskorridoren abzugleichen.",
        "direct_answer": "In deutschen Mehrfamilienhäusern liegen typische Heizkosten je nach Dämmstandard grob zwischen 10 € und 24 € pro Quadratmeter Wohnfläche und Jahr (ca. 0,85 € bis 2,00 €/m² pro Monat im Jahresmittel). Bei einer 70-m²-Wohnung entspricht das rund 700 € bis 1.680 € pro Jahr. Entscheidend sind der Heizwärmebedarf (kWh/m²·Jahr) und der Arbeitspreis pro kWh.",
        "calc_kind": "heizkosten_qm",
        "calc_title": "Sofort-Rechner: Heizkosten pro m², Monat & Heizperiode",
        "table_title": "Richtwerte: Heizwärmebedarf & Heizkosten pro m² nach Gebäudetyp",
        "table_headers": ("Gebäudestandard", "Typ. Bedarf (kWh/m²·Jahr)", "Gas (~11 ct/kWh)", "Wärmepumpe (JAZ 3,3 · 30 ct)", "Direktstrom (37 ct/kWh)"),
        "table_rows": [
            ("Neubau / KfW-Effizienzhaus", "45–65 kWh/m²", "5,00–7,15 €/m²", "4,10–5,90 €/m²", "16,65–24,05 €/m²"),
            ("Teilsanierter Bestand (1980–2000)", "95–130 kWh/m²", "10,45–14,30 €/m²", "8,65–11,80 €/m²", "35,15–48,10 €/m²"),
            ("Unsanierter Altbau (vor 1978)", "150–210 kWh/m²", "16,50–23,10 €/m²", "13,65–19,10 €/m²", "55,50–77,70 €/m²"),
            ("Zonen-Zusatzheizung (15 m² · 3 h/Tag)", "ca. 270 kWh/Winter (600 W)", "—", "—", "ca. 100 €/Winter (gesamt)"),
        ],
        "picks_title": "Geprüfte Heizkosten-Hebel für Mieter & Eigentümer (Amazon.de · Anzeige)",
        "picks": [
            ("Heizkörper · DECT/FRITZ!", "AVM FRITZ!Smart Thermo 302", ["Zeitpläne & Fenster-auf-Erkennung", "Senkt Überheizen ungenutzter Räume", "Montage am M30×1,5-Ventil ohne Werkzeug"], "B0G2T5J493", "fritz-smart-thermo-302"),
            ("Smart-Thermostat · Matter", "tado° Smartes Heizkörper-Thermostat X Starter Kit", ["Raumweise Steuerung per App & Zeitplan", "Ideal für Mietwohnungen mit Heizkörpern", "Inklusive Bridge X im Starter-Kit"], "B0CWPHPNFG", "tado-x-starter"),
            ("600-W-Zonenwärme · Homeoffice", "Könighaus Infrarotheizung P600 Eco (600 W)", ["Gezielte Strahlungswärme statt 2.000-W-Lüfter", "ca. 0,22 €/h bei 0,37 €/kWh", "Wandmontage oder Standfüße prüfbar"], "B0BWFPKH28", "koenighaus-p600-eco"),
            ("Realverbrauch prüfen", "Brennenstuhl Primera-Line PM 231 E", ["Zeigt Watt, kWh & Euro-Kosten direkt", "Deckt Stromfresser bei Zusatzheizern auf", "Art. 1506600 · kein Cloud-Zwang"], "B007459MH6", "pm-231-e"),
        ],
        "faqs": [
            ("Wie hoch sind normale Heizkosten pro m² im Monat?", "Im Jahresmittel liegen typische Heizkosten in Deutschland je nach Baujahr zwischen ca. 0,90 € und 1,90 € pro m² und Monat — wobei rund 75 % der tatsächlichen Heizenergie in den 5 Kernwintermonaten November bis März anfallen."),
            ("Wie viel spare ich pro Grad weniger Raumtemperatur?", "Als bewährte bauphysikalische Faustregel senkt 1 °C niedrigere Raumtemperatur den Heizenergieverbrauch im Schnitt um rund 6 %. Programmierbare Thermostate automatisieren genau diese Absenkung bei Abwesenheit und nachts."),
            ("Wann lohnt sich eine elektrische Zusatzheizung im einzelnen Zimmer?", "Nur als kurzzeitige Zonenwärme (z. B. 450–600 W Infrarot am Schreibtisch für 2–4 Stunden), wenn dadurch die restliche Wohnung 2–3 °C kühler bleiben kann. Als Ganzraum-Dauerheizung ist Direktstrom (37 ct/kWh) etwa dreimal so teuer wie Gas oder Wärmepumpe."),
        ],
        "related": [
            ("/guide/heizkosten-vergleich-rechner.html", "Heizkosten-Vergleichsrechner: Gas vs. Strom vs. Wärmepumpe"),
            ("/guide/smarte-heizkoerperthermostate-lohnen-sich.html", "Lohnen sich smarte Heizkörperthermostate? (Rechencheck)"),
            ("/guide/heizung-20-qm.html", "Welche Heizung für 20 m²? (Leistung & Kosten)"),
            ("/guide/heizluefter-stromverbrauch.html", "Heizlüfter Stromverbrauch pro Stunde & Winter"),
        ],
    },
]


def render_calc(page: dict) -> tuple[str, str]:
    kind = page["calc_kind"]
    fid = f"calc-{page['slug']}"
    if kind == "btu_kw":
        html_block = f"""<section class="winter-calculator" id="rechner">
<h2>{html.escape(page["calc_title"])}</h2>
<form id="{fid}"><div class="winter-fields">
<label>Kühlleistung in BTU/h<input type="number" name="btu" value="9000" min="1000" max="60000" step="500" inputmode="numeric"></label>
<label>Effizienz (EER-Wert, typ. 2,6–3,2)<input type="number" name="eer" value="2.6" min="1.5" max="8.0" step="0.1" inputmode="decimal"></label>
<label>Strompreis (€/kWh)<input type="number" name="price" value="0.37" min="0.10" max="0.90" step="0.01" inputmode="decimal"></label>
</div><button type="submit">Sofort umrechnen</button></form>
<div id="{fid}-out" aria-live="polite" style="margin-top:12px;padding:13px;background:#eef7f1;border:1px solid #cdeede;border-radius:10px;font-size:15px;"></div>
</section>"""
        js = f"""(function(){{var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');if(!f||!o)return;
function run(){{var btu=Math.max(1000,+f.btu.value||9000),eer=Math.max(1.5,+f.eer.value||2.6),pr=Math.max(0.05,+f.price.value||0.37);
var kw=btu/3412.14,w=Math.round(kw*1000),elKw=kw/eer,elW=Math.round(elKw*1000),eurH=elKw*pr,qm=Math.round(btu/340);
o.innerHTML='<strong>'+btu.toLocaleString('de-DE')+' BTU/h</strong> = <b>'+kw.toFixed(2).replace('.',',')+' kW</b> ('+w.toLocaleString('de-DE')+' W Kühlleistung)<br>'
+'Geschätzte Stromaufnahme (EER '+eer.toFixed(1).replace('.',',')+'): <b>ca. '+elW.toLocaleString('de-DE')+' W</b> ('+eurH.toFixed(2).replace('.',',')+' €/Stunde unter Volllast) · Richtwert Raumgröße: <b>ca. '+qm+' m²</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    elif kind == "split_monoblock":
        html_block = f"""<section class="winter-calculator" id="rechner">
<h2>{html.escape(page["calc_title"])}</h2>
<form id="{fid}"><div class="winter-fields">
<label>Kühlstunden pro Hitzetag<input type="number" name="hours" value="6" min="1" max="24" step="1" inputmode="numeric"></label>
<label>Hitzetage pro Sommer<input type="number" name="days" value="35" min="5" max="120" step="5" inputmode="numeric"></label>
<label>Strompreis (€/kWh)<input type="number" name="price" value="0.37" min="0.10" max="0.90" step="0.01" inputmode="decimal"></label>
</div><button type="submit">Sommer-Stromkosten vergleichen</button></form>
<div id="{fid}-out" aria-live="polite" style="margin-top:12px;padding:13px;background:#eef7f1;border:1px solid #cdeede;border-radius:10px;font-size:15px;"></div>
</section>"""
        js = f"""(function(){{var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');if(!f||!o)return;
function run(){{var h=Math.max(1,+f.hours.value||6),d=Math.max(1,+f.days.value||35),pr=Math.max(0.05,+f.price.value||0.37);
var monoKwh=1.05*h*d,splitKwh=0.52*h*d,monoEur=monoKwh*pr,splitEur=splitKwh*pr,save=monoEur-splitEur;
o.innerHTML='<strong>Monoblock (typ. ~1,05 kW Ø):</strong> '+Math.round(monoKwh)+' kWh = <b>'+monoEur.toFixed(0)+' €/Sommer</b><br>'
+'<strong>Mobile Split (Inverter ~0,52 kW Ø):</strong> '+Math.round(splitKwh)+' kWh = <b>'+splitEur.toFixed(0)+' €/Sommer</b> · '
+'<strong>Strom-Ersparnis:</strong> ca. <b>'+save.toFixed(0)+' €/Jahr</b> (plus deutlich geringere Lautstärke im Raum).';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    else:
        html_block = f"""<section class="winter-calculator" id="rechner">
<h2>{html.escape(page["calc_title"])}</h2>
<form id="{fid}"><div class="winter-fields">
<label>Wohnfläche (m²)<input type="number" name="qm" value="70" min="10" max="300" step="5" inputmode="numeric"></label>
<label>Wärmebedarf (kWh/m²·Jahr)<input type="number" name="kwh_qm" value="120" min="35" max="250" step="5" inputmode="numeric"></label>
<label>Wärmepreis (€/kWh, z. B. Gas 0,11 / WP 0,09)<input type="number" name="price" value="0.11" min="0.04" max="0.50" step="0.01" inputmode="decimal"></label>
</div><button type="submit">Heizkosten berechnen</button></form>
<div id="{fid}-out" aria-live="polite" style="margin-top:12px;padding:13px;background:#eef7f1;border:1px solid #cdeede;border-radius:10px;font-size:15px;"></div>
</section>"""
        js = f"""(function(){{var f=document.getElementById('{fid}'),o=document.getElementById('{fid}-out');if(!f||!o)return;
function run(){{var qm=Math.max(10,+f.qm.value||70),kq=Math.max(30,+f.kwh_qm.value||120),pr=Math.max(0.03,+f.price.value||0.11);
var year=qm*kq*pr,perQm=kq*pr,month=year/12,save1c=year*0.06;
o.innerHTML='<strong>Heizkosten pro m²:</strong> <b>'+perQm.toFixed(2).replace('.',',')+' €/m²·Jahr</b> ('+(perQm/12).toFixed(2).replace('.',',')+' €/m²·Monat)<br>'
+'<strong>Gesamt für '+qm+' m²:</strong> <b>'+Math.round(year).toLocaleString('de-DE')+' €/Jahr</b> (ca. '+Math.round(month)+' €/Monat Abschlag) · '
+'<strong>1 °C Absenkung (~6 %):</strong> spart ca. <b>'+Math.round(save1c)+' €/Jahr</b>.';}}
f.addEventListener('input',run);f.addEventListener('submit',function(e){{e.preventDefault();run();}});run();}})();"""
    return html_block, f"<script>{js}</script>"


def render_picks(page: dict) -> str:
    cards = []
    for badge, title, bullets, asin, slug in page["picks"]:
        lis = "".join(f"<li>{html.escape(b)}</li>" for b in bullets)
        cards.append(
            f'<div class="eb-kurz-card"><div><span class="eb-kurz-badge">{html.escape(badge)}</span>'
            f'<strong>{html.escape(title)}</strong><ul class="eb-kurz-specs">{lis}</ul></div>'
            f'<div><a class="eb-amz-btn" href="https://www.amazon.de/dp/{asin}?tag=getecoback-21" '
            f'target="_blank" rel="sponsored nofollow noopener" '
            f'data-affiliate-event="affiliate_outbound_click" data-store-tag="getecoback-21" '
            f'data-slot="hero" data-slug="{slug}">Preis &amp; Verfügbarkeit auf Amazon.de prüfen *</a></div></div>'
        )
    return (
        '<section class="eb-kurz-auswahl" aria-label="Geprüfte Modell-Auswahl">'
        f'<div class="eb-kurz-head"><div class="eb-kurz-h2" role="heading" aria-level="2">{html.escape(page["picks_title"])}</div>'
        '<span class="eb-kurz-kicker">Geprüfte ASINs · Anzeige</span></div>'
        f'<div class="eb-kurz-grid">{"".join(cards)}</div>'
        '<p class="eb-kurz-disc">* Affiliate-Links zu Amazon.de — für dich ändert sich der Preis nicht. Alle Daten ohne erfundene Live-Preise oder Bewertungen.</p>'
        '</section>'
    )


def build_html(page: dict, chrome: tuple[str, str, str, str, str]) -> str:
    eb_style, eb_nav, eb_footer, eb_track, consent_pair = chrome
    consent_css, consent_js = consent_pair.split("|", 1)
    canonical = f"{BASE_URL}/guide/{page['slug']}.html"
    md_url = f"{BASE_URL}/guide/{page['slug']}.md"

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": page["h1"],
                "description": page["meta_desc"],
                "mainEntityOfPage": canonical,
                "url": canonical,
                "inLanguage": "de",
                "datePublished": DATE_ISO,
                "dateModified": DATE_ISO,
                "author": {"@type": "Organization", "@id": f"{BASE_URL}/#org", "name": "EcoBack", "url": f"{BASE_URL}/"},
                "publisher": {"@type": "Organization", "@id": f"{BASE_URL}/#org", "name": "EcoBack", "url": f"{BASE_URL}/"},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Startseite", "item": f"{BASE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": page["category_name"], "item": f"{BASE_URL}{page['category_href']}"},
                    {"@type": "ListItem", "position": 3, "name": page["h1"], "item": canonical},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
                    for q, a in page["faqs"]
                ],
            },
        ],
    }

    calc_html, calc_js = render_calc(page)
    picks_html = render_picks(page)
    th_html = "".join(f"<th>{html.escape(h)}</th>" for h in page["table_headers"])
    tr_html = "".join("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in r) + "</tr>" for r in page["table_rows"])
    faq_html = "".join(
        f'<details open style="margin-bottom:10px;padding:12px 14px;background:#fff;border:1px solid #e4ebf0;border-radius:10px;"><summary style="font-weight:700;cursor:pointer;">{html.escape(q)}</summary><p style="margin:8px 0 0;color:#26333d;">{html.escape(a)}</p></details>'
        for q, a in page["faqs"]
    )
    rel_html = "".join(f'<li><a href="{href}">{html.escape(lbl)}</a></li>' for href, lbl in page["related"])

    return f"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(page["title"])} | EcoBack</title>
<meta name="description" content="{html.escape(page["meta_desc"])}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" type="text/markdown" href="{md_url}">
<link rel="alternate" hreflang="de" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(page["title"])}">
<meta property="og:description" content="{html.escape(page["meta_desc"])}">
<meta property="og:url" content="{canonical}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="/site.webmanifest">
<meta name="theme-color" content="#0a4d7a">
<style>
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; color:#1a2733; line-height:1.65; background:#f7fafc; }}
  .wrap {{ max-width:960px; margin:0 auto; padding:0 18px; }}
  header {{ background:linear-gradient(135deg,#0f6ba8,#0a4d7a); color:#fff; padding:26px 0 22px; }}
  header a {{ color:rgba(255,255,255,0.9); font-size:14px; text-decoration:none; }}
  header h1 {{ font-size:clamp(22px,3.8vw,32px); margin:10px 0 8px; line-height:1.2; }}
  header p {{ color:rgba(255,255,255,0.92); }}
  article {{ padding:24px 0 20px; }}
  article h2 {{ font-size:20px; margin:24px 0 10px; color:#0a4d7a; }}
  article p {{ margin-bottom:13px; color:#26333d; }}
  .tldr {{ background:#eaf6ff; border:1px solid #cfe6fa; border-left:4px solid #0f6ba8; border-radius:10px; padding:14px 16px; margin:14px 0 18px; }}
  .winter-calculator {{ background:#fff; border:1px solid #cfe0ea; border-radius:12px; padding:16px 18px; margin:18px 0; }}
  .winter-fields {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px; margin:10px 0 12px; }}
  .winter-fields label {{ display:flex; flex-direction:column; gap:4px; font-size:12.5px; font-weight:700; color:#334155; }}
  .winter-fields input {{ padding:9px 11px; border:1px solid #cbd5e1; border-radius:8px; font-size:16px; color:#0f172a; }}
  .winter-calculator button {{ background:#0f6ba8; color:#fff; border:none; border-radius:8px; padding:11px 18px; font-size:14.5px; font-weight:800; cursor:pointer; min-height:44px; }}
  table {{ width:100%; border-collapse:collapse; background:#fff; border:1px solid #e4ebf0; border-radius:10px; overflow:hidden; margin:14px 0; font-size:14px; }}
  th, td {{ padding:10px 11px; border-bottom:1px solid #e4ebf0; text-align:left; }}
  th {{ background:#eef5fa; color:#0a4d7a; font-weight:800; }}
  .related {{ background:#fff; border:1px solid #e4ebf0; border-radius:12px; padding:16px 18px; margin:22px 0; }}
  .related ul {{ margin:8px 0 0 20px; }}
  .related li {{ margin:6px 0; }}
  a {{ color:#0f6ba8; }}
</style>
{eb_style}
<link rel="stylesheet" href="/assets/winter-cro.css">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
{eb_nav}
<header><div class="wrap">
<a href="{page["category_href"]}">← {html.escape(page["category_name"])}</a>
<h1>{html.escape(page["h1"])}</h1>
<p>{html.escape(page["lead"])}</p>
</div></header>
<main class="wrap"><article>
<p style="font-size:13px;color:#5b6b78;margin:0 0 12px;">🗓 Aktualisiert am {DATE_DE} · EcoBack Redaktion</p>
<div class="tldr"><strong>Kurzantwort:</strong> {html.escape(page["direct_answer"])}</div>
{calc_html}
{picks_html}
<h2>{html.escape(page["table_title"])}</h2>
<div style="overflow-x:auto;"><table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table></div>
<h2>Häufige Fragen</h2>
{faq_html}
<section class="related"><strong>Weiterführende Rechner &amp; Ratgeber</strong><ul>{rel_html}</ul></section>
</article></main>
{eb_footer}
{calc_js}
{eb_track}
</body>
</html>
"""


def build_md(page: dict) -> str:
    """Clean machine-readable Markdown mirror with zero Amazon affiliate URLs."""
    lines = [
        f"# {page['h1']}",
        "",
        f"Canonical: {BASE_URL}/guide/{page['slug']}.html",
        f"Updated: {DATE_ISO}",
        "",
        "## Kurzantwort",
        "",
        page["direct_answer"],
        "",
        f"## {page['table_title']}",
        "",
        "| " + " | ".join(page["table_headers"]) + " |",
        "| " + " | ".join("---" for _ in page["table_headers"]) + " |",
    ]
    for row in page["table_rows"]:
        lines.append("| " + " | ".join(row) + " |")
    lines += ["", "## Häufige Fragen", ""]
    for q, a in page["faqs"]:
        lines += [f"### {q}", "", a, ""]
    lines += ["## Weiterführende Seiten", ""]
    for href, lbl in page["related"]:
        lines.append(f"- [{lbl}]({BASE_URL}{href})")
    return "\n".join(lines) + "\n"


def main() -> None:
    chrome = extract_chrome()
    for page in PAGES:
        html_path = GUIDE_DIR / f"{page['slug']}.html"
        md_path = GUIDE_DIR / f"{page['slug']}.md"
        html_path.write_text(build_html(page, chrome), encoding="utf-8")
        md_path.write_text(build_md(page), encoding="utf-8")
    print(f"build_btu_heating_cluster: built {len(PAGES)} guides (+ .md mirrors)")


if __name__ == "__main__":
    main()
