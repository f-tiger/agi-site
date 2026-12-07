"""Winter "Schnell-Check" decision card above the fold (owner instruction 2026-12-04).

Readers leave the top winter guides after about 23 seconds, before the model
cards further down. This injects one compact scenario card directly below the
page's own summary (`<!--/CRO:entry-->`) on the winter pages that do not
already carry the 3-Sekunden-Entscheidungshilfe (`.winter-picks`).

Rules this file must keep:
* Products come only from `winter_products.PRODUCTS` (reviewed identities) or
  `build_structure.MODEL_ASIN` rows with documented ≥2-source evidence. A
  `/dp/` link only where the ASIN is already verified; otherwise the exact
  model search. No ASIN, star rating, stock claim or test result is invented.
* Facts are objective figures already in the repo data (L/Tag, W, Tank, BTU/h,
  dB, Stufen). No product prices: the button sends readers to the current
  price and availability on Amazon.de.
* The bounty line uses the Prime trial homepage listed by PartnerNet
  (partnernet.amazon.de/help/operating/promotions, "Amazon Prime-Gratiszeitraum")
  with the session segment removed. Whether a bounty is paid is decided by
  Amazon; a click is not revenue.
* Every link is tagged getecoback-21, rel="nofollow sponsored noopener", and
  marked with a fixed data-aff-slot for the human-verified outbound event.

Idempotent: the bounded block is replaced in place on every run.
"""
from html import escape
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote_plus

sys.path.insert(0, str(Path(__file__).resolve().parent))
from winter_products import PRODUCTS  # noqa: E402

SITE = Path(__file__).resolve().parents[1] / 'site'
CATALOG_PATH = Path(__file__).resolve().parents[1] / 'data' / 'product-catalog.json'
CATALOG = {
    p['id']: p
    for p in json.loads(CATALOG_PATH.read_text(encoding='utf-8')).get('products', [])
    if p.get('status') == 'verified'
}
TAG = 'getecoback-21'
START, END = '<!--EB_SCHNELLCHECK-->', '<!--/EB_SCHNELLCHECK-->'
CTA = 'Aktuellen Preis &amp; Verfügbarkeit auf Amazon.de prüfen *'
DISCLOSURE = '* Als Amazon-Partner verdiene ich an qualifizierten Verkäufen.'
PRIME_URL = ('https://www.amazon.de/amazonprime?_encoding=UTF8&primeCampaignId=prime_assoc_ft&tag=' + TAG)
# MODEL_ASIN rows used here (evidence in build_structure.py MODEL_ASIN comments).
MODEL_DP = {
    'comfee-mpph': ('Comfee MPPH-09CRN7', 'B07KJYD1ZP'),
    'delonghi-n90': ("De'Longhi PAC N90 ECO Silent", 'B07NC5CP6F'),
    'klarstein-12k': ('Klarstein Kraftwerk Smart 12K', 'B08VWSP8FW'),
}
HUMIDIFIER_SEARCH = {
    'beurer-lb200': ('Beurer LB 200', 'Beurer LB 200 10069'),
    'oskar-little-o060': ('Stadler Form Oskar little O-060', 'Stadler Form Oskar little O-060 weiß'),
    'beurer-lb55': ('Beurer LB 55', 'Beurer LB 55 68605'),
}


def target(ref):
    """(name, url, kind) for a product reference. kind: 'dp' or 'model-search'."""
    if ref in PRODUCTS:
        p = PRODUCTS[ref]
        return p['name'], p['amazonUrl'], 'dp' if p['asin'] else 'model-search'
    if ref in MODEL_DP:
        name, asin = MODEL_DP[ref]
        return name, f'https://www.amazon.de/dp/{asin}?tag={TAG}', 'dp'
    if ref in HUMIDIFIER_SEARCH:
        name, query = HUMIDIFIER_SEARCH[ref]
        return name, f'https://www.amazon.de/s?k={quote_plus(query)}&tag={TAG}', 'model-search'
    if ref in CATALOG:
        p = CATALOG[ref]
        asin = p.get('asin')
        if asin:
            return p['name'], f'https://www.amazon.de/dp/{asin}?tag={TAG}', 'dp'
        return p['name'], f'https://www.amazon.de/s?k={quote_plus(p["query"])}&tag={TAG}', 'model-search'
    raise KeyError(ref)


# scenario, product ref, objective facts (from repo data; no prices)
DEHUM_TWO = ('meaco-two-12', ['5,40 L/Tag bei 20 °C / 60 % RH', '136 W', '2,5-Liter-Tank', 'App'])
DEHUM_ONE25 = ('meaco-one-25', ['4,8-Liter-Tank', 'seltener leeren'])
DEHUM_COMFEE = ('comfee-mddf20', ['3-Liter-Tank', 'Feuchtigkeitskontrolle', 'Timer', 'Auto-Restart'])
DEHUM_BOSCH = ('bosch-d4000-eu', ['Auto-, Nacht- und Wäschemodus', '2,5-Liter-Tank', 'kontinuierlicher Ablauf'])
DRYER_BOSCH_9KG = ('bosch-wqg241001', ['Wärmepumpentrockner · max. 9 kg', 'Feuchtegeführtes Auto Dry', 'Stellmaß & E-Nr. vorab prüfen'])
HEAT_IR600 = ('ir600', ['600 W Infrarotpaneel', 'mit Steckdosenthermostat', 'für gezielte Zonenwärme'])
HEAT_FRITZ = ('fritz-302', ['DECT-ULE für FRITZ!Box', 'Zeitpläne am Heizkörper', 'Ventilgewinde M30 × 1,5 mm prüfen'])
MEASURE = ('tp50', ['Temperatur und relative Feuchte am selben Ort'])

HEAT_QM_SPEC = {
    'title': 'Schnell-Check: Zonenwärme & Heizkörper-Regelung',
    'rows': [
        ('Gezielte Zonenwärme per Steckdose', *HEAT_IR600),
        ('Vorhandene Heizkörper zeitsteuern', *HEAT_FRITZ),
        ('Raumtemperatur & Feuchte prüfen', *MEASURE),
    ],
    'note': 'Direktstrom ersetzt keine Vollheizung im ungedämmten Dauerbetrieb. Heizlast und Laufzeit unten nach Raumgröße gegenrechnen.',
}

CARDS = {
    'guide/luftentfeuchter-gegen-schimmel.html': {
        'title': 'Schnell-Check: Welcher Entfeuchter für welchen Raum?',
        'rows': [('Wohnraum oder Wäsche um 20 °C', *DEHUM_TWO),
                 ('Viel Feuchte, Tank seltener leeren', *DEHUM_ONE25),
                 ('Bewährtes Kompressorgerät', *DEHUM_COMFEE)],
        'note': 'Erst messen: Liegt die Feuchte wiederholt über 70 %, lohnt ein Gerät. Nasse Wände brauchen zuerst die Ursache.',
    },
    'guide/klimaanlage-wann-kaufen.html': {
        'title': 'Schnell-Check: Kühlleistung nach Raumbedarf',
        'rows': [('Bis ca. 9.000 BTU/h', 'comfee-mpph', ['Monoblock', 'kompakt', 'deutlich hörbar (~63 dB)']),
                 ('9.000–11.000 BTU/h', 'delonghi-n90', ['9.800 BTU/h', 'Silent-Modus']),
                 ('11.000–13.500 BTU/h', 'klarstein-12k', ['12.000 BTU/h', 'stärkste Kühlung dieser Auswahl'])],
        'note': 'Außerhalb der Saison vergleichen: Variante, 30-Tage-Preis und Lieferumfang beim Händler prüfen. Raumbedarf vorher mit dem BTU-Rechner schätzen.',
    },
    'waeschetrockner-oder-luftentfeuchter.html': {
        'title': 'Schnell-Check: Entfeuchter oder Wärmepumpentrockner?',
        'rows': [('Entfeuchter sparsam · Raum um 20 °C', *DEHUM_TWO),
                 ('Entfeuchter mit 3-Liter-Tank', *DEHUM_COMFEE),
                 ('Wärmepumpentrockner · bis 9 kg', *DRYER_BOSCH_9KG)],
        'note': 'Der Rechner unten vergleicht die Stromkosten beider Wege mit deinen eigenen Werten — erst rechnen, dann entscheiden.',
    },
    'guide/heizung-20-qm.html': HEAT_QM_SPEC,
    'guide/heizung-30-qm.html': HEAT_QM_SPEC,
    'guide/heizung-40-qm.html': HEAT_QM_SPEC,
    'guide/heizung-50-qm.html': HEAT_QM_SPEC,
    'guide/richtig-lueften-im-winter.html': {
        'title': 'Schnell-Check: Lüften reicht nicht?',
        'steps': [('1. Erst messen', 'Hilft Lüften gerade?', 'moisture-check'),
                  ('2. Vorher/nachher prüfen', 'Feuchte vor und nach dem Lüften', 'lueften-vorher-nachher'),
                  ('3. Bleibt die Feuchte hoch?', 'Entfeuchter nach dem Lüften', 'eb-models')],
        'note': 'Stoßlüften bleibt der erste Schritt. Ein Gerät ist erst sinnvoll, wenn die gemessene Feuchte trotzdem hoch bleibt.',
    },
    'guide/luftbefeuchter-ratgeber.html': {
        'title': 'Schnell-Check: Verdunster oder Dampf?',
        'rows': [('Verdunster mit Feuchteziel', 'beurer-lb200', ['Verdunstung', '17 W', 'Zielwerte 40, 50 oder 60 %']),
                 ('Leiser Verdunster, manuelle Stufen', 'oskar-little-o060', ['Verdunstung', '6–15 W', 'zwei Leistungsstufen']),
                 ('Dampf als bewusste Alternative', 'beurer-lb55', ['Dampf', '365 W', '200 oder 400 ml/h'])],
        'note': 'Vorher wiederholt messen: Ein Einzelwert unter 40 % begründet für sich noch keinen Kauf. Pflege und Ersatzteile stehen in der Tabelle unten.',
    },
    'guide/waesche-trocknen-wohnung.html': {
        'title': 'Schnell-Check: Entfeuchter für die Wäsche',
        'rows': [('Wäsche im Wohnraum um 20 °C', *DEHUM_TWO),
                 ('Große Ladungen, größerer Tank', *DEHUM_ONE25),
                 ('Bewährtes Kompressorgerät', *DEHUM_COMFEE)],
        'note': 'Temperatur und Feuchte vor, während und nach dem Trocknen am selben Ort notieren.',
    },
    'guide/schimmel-am-fenster.html': {
        'title': 'Schnell-Check: Messen, dann entfeuchten',
        'rows': [('Feuchte am Fenster messen', *MEASURE),
                 ('Feuchte bleibt über 60–65 %', *DEHUM_COMFEE),
                 ('Wäsche trocknet im selben Raum', *DEHUM_TWO)],
        'note': 'Großflächiger Befall oder nasse Wände: Ursache klären lassen, statt nur ein Gerät aufzustellen.',
    },
    'guide/beheizter-waeschestaender.html': {
        'title': 'Schnell-Check: Lohnt der beheizte Wäscheständer?',
        'steps': [('Kosten je Ladung', 'Strom pro fertiger Ladung', 'kosten-pro-fertig-getrockneter-ladung'),
                  ('Modelle im Vergleich', 'Adler AD 7821 vs. DOMO DO7117DR', 'heizstaender-modelle'),
                  ('Wohin mit dem Wasser?', 'Dein nächster Schritt', 'dein-naechster-schritt')],
        'note': 'Ein beheizter Wäscheständer trocknet schneller, das Wasser landet aber in der Raumluft. Lüften oder entfeuchten.',
    },
}

STYLE = ('<style>.eb-schnellcheck{max-width:900px;margin:12px auto;padding:12px 14px;background:#f4f8f7;border:1px solid #c5d5d1;'
         'border-radius:10px;text-align:left;font:15px/1.4 system-ui,sans-serif;color:#172e31}'
         '.eb-schnellcheck h2{margin:0 0 8px;font:700 19px/1.2 system-ui,sans-serif;color:#173a3e}'
         '.eb-sc-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:8px}'
         '.eb-sc-grid>div{background:#fff;border:1px solid #d6e2df;border-radius:6px;padding:9px}'
         '.eb-sc-grid h3{margin:0 0 2px;font:600 14px/1.3 system-ui,sans-serif;color:#334f50}'
         '.eb-sc-grid ul{margin:4px 0 6px;padding-left:18px;font-size:13.5px}'
         '.eb-sc-cta{display:inline-flex;align-items:center;min-height:44px;padding:0 10px;background:#075444;color:#fff!important;'
         'border-radius:5px;font:650 13.5px/1.3 system-ui,sans-serif}'
         '.eb-sc-cta:focus-visible{outline:3px solid #ca7500;outline-offset:2px}'
         '.eb-schnellcheck>p{margin:8px 0 0;font-size:13px}.eb-schnellcheck small{color:#41595b}</style>')


def link(url, label, slot, cls='eb-sc-cta', aria=''):
    aria_attr = f' aria-label="{escape(aria, quote=True)}"' if aria else ''
    return (f'<a class="{cls}" data-affiliate-event="affiliate_outbound_click"'
            f' data-store-tag="{TAG}" data-slot="{slot}" data-aff-slot="{slot}"'
            f' target="_blank" rel="sponsored noopener"'
            f'{aria_attr} href="{escape(url, quote=True)}">{label}</a>')


def card(spec):
    if 'steps' in spec:
        # Measurement-first guides: the page's own tests require that the first
        # Amazon offer follows the measurement step, so the card routes to the
        # in-page decision points instead of carrying shop links.
        cells = [f'<div><h3>{escape(s)}</h3><a class="eb-sc-cta" href="#{anchor}">{escape(label)} ↓</a></div>'
                 for s, label, anchor in spec['steps']]
        return (START + '<section class="eb-schnellcheck" id="schnell-check" aria-labelledby="eb-sc-title">' + STYLE
                + f'<h2 id="eb-sc-title">{escape(spec["title"])}</h2><div class="eb-sc-grid">' + ''.join(cells) + '</div>'
                + f'<p>{escape(spec["note"])}</p></section>' + END)
    cells = []
    for scenario, ref, facts in spec['rows']:
        name, url, kind = target(ref)
        hint = '' if kind == 'dp' else '<small>Modellsuche: Variante im Angebot abgleichen.</small>'
        cells.append(f'<div><h3>{escape(scenario)}</h3><strong>{escape(name)}</strong>'
                     '<ul>' + ''.join(f'<li>{escape(f)}</li>' for f in facts) + '</ul>'
                     + link(url, CTA, 'hero_quickpick', aria=f'{name}: aktuellen Preis und Verfügbarkeit auf Amazon.de prüfen')
                     + hint + '</div>')
    bounty = ('Eilig im Winter? Prime-Versand für berechtigte Artikel lässt sich mit dem '
              + link(PRIME_URL, 'Amazon Prime-Gratiszeitraum *', 'bounty', cls='eb-sc-bounty')
              + ' testen; Bedingungen und Lieferzeit nennt Amazon.')
    return (START + '<section class="eb-schnellcheck" id="schnell-check" aria-labelledby="eb-sc-title">' + STYLE
            + '<small class="eb-sc-label">Anzeige · Affiliate-Links *</small>'
            + f'<h2 id="eb-sc-title">{escape(spec["title"])}</h2><div class="eb-sc-grid">' + ''.join(cells) + '</div>'
            + f'<p>{escape(spec["note"])}</p><p>{bounty}</p>'
            + f'<p><small>{escape(DISCLOSURE)} Herstellerangaben, nicht selbst getestet. Preise und Verfügbarkeit nur aktuell beim Händler.</small></p>'
            + '</section>' + END)


BLOCK = re.compile(re.escape(START) + '.*?' + re.escape(END), re.S)


def inject(html, spec):
    html = BLOCK.sub('', html)
    marker = '<!--/CRO:entry-->'
    if marker not in html:
        raise ValueError('summary marker missing')
    return html.replace(marker, marker + card(spec), 1)


def main():
    for rel, spec in CARDS.items():
        path = SITE / rel
        html = path.read_text(encoding='utf-8')
        if 'class="winter-picks"' in html:
            raise SystemExit(f'{rel}: already carries the 3-Sekunden card; do not duplicate')
        new = inject(html, spec)
        if new != html:
            path.write_text(new, encoding='utf-8')
    print(f'schnellcheck: {len(CARDS)} pages')


if __name__ == '__main__':
    main()
