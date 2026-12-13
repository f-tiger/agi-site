"""German winter offer identities. Match whole model queries, including variants."""
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

DATA = Path(__file__).resolve().parents[1] / 'data/winter-products-de.json'
CORE_ITEMS = json.loads(DATA.read_text(encoding='utf-8'))

# Historical catalog/guide entries kept available in memory so dehum_catalog.py,
# thermostat_catalog.py, build_schnellcheck.py and legacy room-size guides never
# fail a lookup while winter-products-de.json stays converged on the 25 core SKUs.
COMPAT_ITEMS = [
    {
        'id': 'bosch-d4000-eu',
        'name': 'Bosch Dry 4000',
        'query': 'Bosch Dry 4000 D4000-EU Luftentfeuchter',
        'asin': 'B0DLL2P9ZQ',
        'backupAsin': 'B0DLL3RFTX',
        'asin_verified': True,
        'amazonUrl': 'https://www.amazon.de/dp/B0DLL2P9ZQ?tag=getecoback-21',
        'secondaryShopUrl': None,
        'secondaryShopName': None,
        'keySpecs': ['Auto-, Nacht- und Wäschemodus; 2,5-Liter-Tank und kontinuierlicher Ablauf laut Bosch.'],
        'bestForBadge': 'Drei Betriebsmodi statt vieler Einstellungen',
        'source': 'https://www.bosch-homecomfort.com/de/de/ocs/wohngebaeude/dry-4000-20990506-p/',
        'linkStatus': 'verified-de-offer',
    },
    {
        'id': 'stadler-lukas',
        'name': 'Stadler Form Lukas',
        'query': 'Stadler Form Lukas L-031E Luftentfeuchter',
        'asin': None,
        'asin_verified': False,
        'amazonUrl': 'https://www.amazon.de/s?k=Stadler+Form+Lukas+L-031E+Luftentfeuchter&tag=getecoback-21',
        'secondaryShopUrl': None,
        'secondaryShopName': None,
        'keySpecs': ['4,2-Liter-Tank, vier Stufen, App und 100-cm-Drainageschlauch laut Hersteller.'],
        'bestForBadge': 'Schwenkfunktion und Wäschemodus',
        'source': 'https://www.stadlerform.com/de-de/luftentfeuchter/lukas-weiss-l-031e',
        'linkStatus': 'model-search',
    },
    {
        'id': 'meaco-one-25',
        'name': 'MeacoDry Arete One 25L',
        'query': 'MeacoDry Arete One 25L',
        'asin': 'B09477NMMJ',
        'asin_verified': True,
        'amazonUrl': 'https://www.amazon.de/dp/B09477NMMJ?tag=getecoback-21',
        'secondaryShopUrl': None,
        'secondaryShopName': None,
        'keySpecs': ['4,8-Liter-Tank und Modellunterlagen zur 25L-Variante.'],
        'bestForBadge': 'Große 25L-Kapazitätsvariante der Arete-Reihe',
        'source': 'https://www.meaco.com/products/meacodry-arete-one-25l-dehumidifier-and-air-purifier',
        'linkStatus': 'verified-de-offer',
    },
    {
        'id': 'kasa-ke100',
        'name': 'TP-Link Kasa KE100: Einzelkopf oder KE100 KIT?',
        'query': 'TP-Link Kasa KE100 Einzelkopf ohne Hub',
        'asin': None,
        'asin_verified': False,
        'amazonUrl': 'https://www.amazon.de/s?k=TP-Link+Kasa+KE100+Einzelkopf+ohne+Hub&tag=getecoback-21',
        'secondaryShopUrl': None,
        'secondaryShopName': None,
        'keySpecs': ['Für die Steuerung in der Kasa-App braucht der KE100 den Kasa Hub KH100.'],
        'bestForBadge': 'Vorhandenen KH100 erweitern oder Kasa-Kit nutzen',
        'source': 'https://www.tp-link.com/de/home-networking/smart-thermostat/ke100-kit/',
        'linkStatus': 'model-search',
    },
    {
        'id': 'ttk-53-e',
        'name': 'Trotec TTK 53 E',
        'query': 'Trotec TTK 53 E',
        'asin': 'B08T9HDMCZ',
        'asin_verified': True,
        'amazonUrl': 'https://www.amazon.de/dp/B08T9HDMCZ?tag=getecoback-21',
        'secondaryShopUrl': None,
        'secondaryShopName': None,
        'keySpecs': ['240 W laut Gerätedaten; bis 31 m² / 78 m³ zur Trockenhaltung.'],
        'bestForBadge': 'Bis 31 m² / 78 m³ zur Trockenhaltung ab ca. 15 °C.',
        'source': 'https://de.trotec.com/shop/luftentfeuchter-ttk-53-e.html',
        'linkStatus': 'verified-de-offer',
        'roomRating': {'areaM2': 31, 'volumeM3': 78, 'checked': '2026-11-29'},
    },
    {
        'id': 'bn30',
        'name': 'Trotec BN30 Steckdosenthermostat',
        'query': 'Trotec BN30 Steckdosenthermostat',
        'asin': 'B0193J499Q',
        'asin_verified': True,
        'amazonUrl': 'https://www.amazon.de/dp/B0193J499Q?tag=getecoback-21',
        'secondaryShopUrl': None,
        'secondaryShopName': None,
        'keySpecs': ['Steckdosenthermostat für zulässige Elektroheizer (5–30 °C Sollbereich).'],
        'bestForBadge': 'Raumtemperatur-Abschaltung für geeignete Infrarotpaneele',
        'source': 'https://de.trotec.com/shop/steckdosenthermostat-bn30.html',
        'linkStatus': 'verified-de-offer',
    },
]

CORE_PRODUCTS = {p['id']: p for p in CORE_ITEMS}
PRODUCTS = {**{p['id']: p for p in COMPAT_ITEMS}, **CORE_PRODUCTS}
BY_QUERY = {p['query'].casefold(): p for p in PRODUCTS.values()}


def validate():
    for p in PRODUCTS.values():
        target = urlsplit(p['amazonUrl'])
        params = parse_qs(target.query)
        if target.scheme != 'https' or target.netloc != 'www.amazon.de' or params.get('tag') != ['getecoback-21']:
            raise ValueError(p['id'])
        asin = p['asin']
        if asin:
            if not re.fullmatch('[A-Z0-9]{10}', asin) or target.path != '/dp/' + asin:
                raise ValueError(p['name'])
        elif target.path != '/s' or params.get('k') != [p['query']]:
            raise ValueError(p['query'])
        if bool(p['secondaryShopUrl']) != bool(p['secondaryShopName']):
            raise ValueError('Incomplete secondary offer: ' + p['id'])
        if p['secondaryShopUrl'] and urlsplit(p['secondaryShopUrl']).scheme != 'https':
            raise ValueError('Secondary offer requires HTTPS')


CTA = 'Aktuellen Preis & Verfügbarkeit auf Amazon.de prüfen *'


def _slot_for(placement):
    if 'data-eb-tp' in placement:
        return 'hero'
    if 'data-calc' in placement:
        return 'calc'
    if 'data-inline' in placement:
        return 'inline'
    return 'card'


def buttons(p, placement='data-eb-tp="1"', slot=None):
    chosen_slot = slot or _slot_for(placement)
    slug = p.get('id') or re.sub(r'[^a-z0-9]+', '-', str(p.get('name', 'item')).lower()).strip('-') or 'item'

    def link(url, label, is_amazon=False):
        tracking = (
            f' data-affiliate-event="affiliate_outbound_click"'
            f' data-store-tag="getecoback-21" data-slot="{escape(chosen_slot, quote=True)}"'
            f' data-slug="{escape(slug, quote=True)}"'
        ) if is_amazon else ''
        rel_attr = 'sponsored nofollow noopener' if is_amazon else 'noopener'
        return (f'<a class="winter-pick-cta cro-cta" {placement}{tracking} target="_blank" '
                f'aria-label="{escape(label + " – " + p["name"], quote=True)}" '
                f'rel="{rel_attr}" href="{escape(url, quote=True)}">{escape(label)}</a>')

    result = link(p['amazonUrl'], CTA, is_amazon=True)
    if p.get('secondaryShopUrl'):
        result += link(p['secondaryShopUrl'], 'Bei ' + p['secondaryShopName'] + ' vergleichen *')
    return result


validate()
