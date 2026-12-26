"""Apply the German winter edition to the composed release, after all page writers."""
import argparse
import json
import re
from html import escape, unescape
from pathlib import Path
from urllib.parse import urlsplit

from winter_price_copy import clean as clean_price_copy
from winter_products import PRODUCTS, buttons

ROOT = Path(__file__).resolve().parents[1]
CHANNEL = 'https://www.youtube.com/@ecobackde'
VIDEOS = {
    'luftentfeuchter-ratgeber': ('wC04zpSQkXk', '20-Liter-Entfeuchter: Was bleibt bei 10 °C im Keller?'),
    'luftentfeuchter-keller': ('qVAcWi2qRB8', 'Über 65 % Luftfeuchte im Keller: Was solltest du prüfen?'),
    'smarte-heizkoerperthermostate-lohnen-sich': ('92AZZn06oSQ', 'Passt der neue Thermostatkopf? Erst das Ventil prüfen!'),
}
HOME_VIDEOS = ('luftentfeuchter-ratgeber', 'luftentfeuchter-keller')
HOME_AMZ_CTA = 'Auf Amazon.de prüfen ↗ *'
HOME_AMZ_SUB = 'Anzeige · Live-Preis & Verfügbarkeit bei Amazon.de'
FOREIGN = set(json.loads((ROOT/'winter-publication.json').read_text())['foreign'])
NON_DE_LOCALES = {'au', 'nl', 'en', 'it', 'fr', 'es', 'zh', 'uk'}
ARCHIVED = re.compile(r'cbam|eudr|/agents/(?:trade|compliance)|poolrein|poolrobot|maehrob|mährob|rasenrobot|3d[-_ ]?(?:druck|print)|familienwerkstatt|home-workshop|filter-finder|fuer-betriebe',re.I)
CTA = 'Aktuellen Preis &amp; Verfügbarkeit auf Amazon.de prüfen *'
AMOUNT = r'\d[\d.,]*(?:\s*[–-]\s*\d[\d.,]*)?\s*(?:€|&euro;)'
PRICE_LABEL = re.compile(r'(<(?:span|div)\b[^>]*>)(?:€+\s*·\s*)?(?:(?:ab|ca\.)\s*){0,2}'+AMOUNT+r'(?:\s*\(normaler Preis\))?(</(?:span|div)>)',re.I)
# Restrict bare numbers to known purchase-price slots; a standalone table cell
# can also be an annual heating bill or an electricity cost.
PRICE_SLOT = re.compile(r'(<(?:div|span) class="(?:pr|price)">)[^<>]*(?:€|&euro;)[^<>]*(</(?:div|span)>)',re.I)


def archived(path):
    path = urlsplit(path).path
    return path.strip('/').split('/')[0] in FOREIGN or bool(ARCHIVED.search(path))


def block(text, name, replacement=''):
    return re.sub(fr'<!--{name}-->.*?<!--/{name}-->', lambda _:replacement, text, flags=re.S)


def _short_cover_svg(key):
    if key == 'luftentfeuchter-keller':
        return (
            '<svg class="short-thumb-svg" viewBox="0 0 88 88" width="88" height="88" aria-hidden="true">'
            '<rect width="88" height="88" rx="10" fill="#0f3443"/>'
            '<path d="M36 12 C27 25 19 34 19 44 a17 17 0 0 0 34 0 C53 34 45 25 36 12Z" fill="#38bdf8" fill-opacity=".24" stroke="#7dd3fc" stroke-width="2"/>'
            '<text x="36" y="47" text-anchor="middle" font-size="11.5" font-weight="800" fill="#e0f2fe" font-family="system-ui,sans-serif">&gt;65%</text>'
            '<text x="10" y="76" font-size="8.5" font-weight="700" fill="#93c5fd" font-family="system-ui,sans-serif">KELLER</text>'
            '</svg>'
        )
    return (
        '<svg class="short-thumb-svg" viewBox="0 0 88 88" width="88" height="88" aria-hidden="true">'
        '<rect width="88" height="88" rx="10" fill="#0a334a"/>'
        '<rect x="20" y="13" width="12" height="34" rx="6" fill="#1e4e68" stroke="#7dd3fc" stroke-width="2"/>'
        '<circle cx="26" cy="50" r="9.5" fill="#f59e0b"/>'
        '<rect x="23.5" y="30" width="5" height="19" rx="2.5" fill="#f59e0b"/>'
        '<text x="59" y="34" text-anchor="middle" font-size="13" font-weight="800" fill="#fde68a" font-family="system-ui,sans-serif">10 °C</text>'
        '<text x="10" y="76" font-size="8.5" font-weight="700" fill="#bae6fd" font-family="system-ui,sans-serif">KELLER</text>'
        '</svg>'
    )


def shorts(keys, compact=False):
    cards = []
    for key in keys:
        vid, title = VIDEOS[key]
        if compact:
            cards.append(
                f'<article class="short-card">'
                f'<div class="short-player short-player-compact">'
                f'<button type="button" class="short-trigger" data-short="{vid}" aria-label="Kurzvideo abspielen: {escape(title, quote=True)}">'
                f'<span class="short-cover">{_short_cover_svg(key)}<span class="short-play-badge" aria-hidden="true">▶</span></span>'
                f'</button>'
                f'</div>'
                f'<div class="short-meta">'
                f'<h3 lang="de">{escape(title)}</h3>'
                f'<small>Klick lädt <code>youtube-nocookie.com</code> (YouTube erhält dabei deine IP-Adresse).</small>'
                f'</div>'
                f'</article>'
            )
        else:
            cards.append(f'<article><h3>{escape(title)}</h3><div class="short-player"><button type="button" data-short="{vid}">▶ Kurzvideo abspielen</button></div><small>Mit Klick wird das Video über youtube-nocookie.com geladen. Dabei erhält YouTube deine IP-Adresse.</small></article>')
    grid_cls = 'short-grid short-grid-compact' if compact else 'short-grid'
    sec_cls = 'eco-shorts eco-shorts-compact' if compact else 'eco-shorts'
    return f'<section class="{sec_cls}"><h2>Kurz erklärt von EcoBack</h2><div class="{grid_cls}">'+''.join(cards)+'</div></section>'


def with_owner(obj):
    if isinstance(obj,list):
        for value in obj: with_owner(value)
    if isinstance(obj,dict):
        if obj.get('@type')=='Organization' and ('ecoback' in str(obj.get('name','')).lower() or 'getecoback.com' in str(obj.get('@id',''))):
            links=obj.get('sameAs',[])
            if isinstance(links,str): links=[links]
            obj['sameAs']=list(dict.fromkeys([*links,CHANNEL]))
        for value in obj.values(): with_owner(value)


def schema(m):
    obj=json.loads(m[2])
    previous=json.dumps(obj)
    with_owner(obj)
    if json.dumps(obj)==previous:
        return m[0]
    spacing = (',', ': ') if '": "' in m[2] else (',', ':')
    return m[1]+json.dumps(obj,ensure_ascii=False,separators=spacing).replace('</','<\\/')+m[3]


def before_footer(s, fragment):
    m=re.search(r'<footer\b|</body>',s,re.I)
    return s[:m.start()]+fragment+s[m.start():] if m else s


def clean_links(s):
    def link(m):
        url=unescape(m[2])
        if url.startswith(('/', 'https://getecoback.com/')) and (archived(url) or ARCHIVED.search(url)):
            return ''
        if 'hitze-radar.html' in url or 'Hitze-Radar' in m[0]:
            return ''
        return m[0]
    return re.sub(r'<a\b[^>]*?href=(["\'])(.*?)\1[^>]*>.*?</a>',link,s,flags=re.S|re.I)


def _home_amz_button(product, slot='card', amz_slot='home_matrix_card', extra_cls=''):
    slug = product.get('id') or re.sub(r'[^a-z0-9]+', '-', str(product.get('name', 'item')).lower()).strip('-') or 'item'
    cls = ('wh-amz-cta ' + extra_cls).strip()
    return (
        f'<a class="{cls}" href="{escape(product["amazonUrl"], quote=True)}" target="_blank" '
        f'rel="sponsored nofollow noopener" data-affiliate-event="affiliate_outbound_click" '
        f'data-store-tag="getecoback-21" data-slot="{escape(slot, quote=True)}" '
        f'data-amz-slot="{escape(amz_slot, quote=True)}" data-slug="{escape(slug, quote=True)}" '
        f'aria-label="{escape(HOME_AMZ_CTA + " – " + product["name"], quote=True)}">'
        f'{escape(HOME_AMZ_CTA)}</a>'
    )


def home_verified_picks():
    tfa = {
        'id': 'tfa-305055',
        'name': 'TFA Thermo-Hygrometer 30.5055.01',
        'amazonUrl': 'https://www.amazon.de/dp/B09T3K8HFN?tag=getecoback-21',
        'secondaryShopUrl': None,
    }
    cards_spec = [
        {
            'id': 'meaco-two-12',
            'badge': 'Wohnraum & Wäsche',
            'kind': 'dehum',
            'bar20': ('20 °C / 60 % rF', '5,40 L/Tag', 64, 'warm'),
            'bar10': ('10 °C / 60 % rF', '1,97 L/Tag', 24, 'cold'),
            'pills': ['136 W', '≤ 38 dB(A)', '2,5-L-Tank', 'DC-Wäscheklappe'],
            'slot_id': 'home_matrix_meaco_two_12',
        },
        {
            'id': 'meaco-one-20',
            'badge': 'Große Wäsche & Keller ≥ 15 °C',
            'kind': 'dehum',
            'bar20': ('20 °C / 60 % rF', '8,50 L/Tag', 100, 'warm'),
            'bar10': ('10 °C / 60 % rF', '3,40 L/Tag', 40, 'cold'),
            'pills': ['216 W', '≤ 40 dB(A)', '4,8-L-Tank', 'Dauerablauf'],
            'slot_id': 'home_matrix_meaco_one_20',
        },
        {
            'id': 'comfee-mddf16',
            'badge': 'Kompressor-Einstieg ≥ 16 °C',
            'kind': 'dehum',
            'bar20': ('Nennklasse (30 °C)', '16 L/Tag*', 78, 'nom'),
            'bar10': ('Unter 12 °C', 'stark abfallend', 18, 'muted'),
            'pills': ['~270 W', '46 dB(A)', '3,0-L-Tank', 'Hygrostat'],
            'slot_id': 'home_matrix_comfee_16',
        },
        {
            'id': 'dd8l-junior',
            'badge': 'Kalter Keller < 12 °C & Camper',
            'kind': 'dehum',
            'bar20': ('20 °C (Adsorption)', 'ca. 8,0 L/Tag', 94, 'warm'),
            'bar10': ('5–12 °C (konstant)', 'ca. 8,0 L/Tag', 94, 'adsorp'),
            'pills': ['330 / 650 W', 'ab 1 °C', '2,0-L-Tank', 'inkl. Schlauch'],
            'slot_id': 'home_matrix_dd8l_junior',
        },
        {
            'id': 'ttk-53-e',
            'badge': 'Keller ≥ 15 °C bis 31 m²',
            'kind': 'dehum',
            'bar20': ('Nennklasse (30 °C)', 'bis 16 L/Tag*', 78, 'nom'),
            'bar10': ('Praxis-Einsatz', 'ab ca. 15 °C', 32, 'muted'),
            'pills': ['240 W', '5,5-L-Tank', 'bis 31 m²', '10-mm-Ablauf'],
            'slot_id': 'home_matrix_ttk_53_e',
        },
        {
            'id': 'pm-231-e',
            'badge': 'Messgerät · Steckdose',
            'kind': 'meter',
            'metrics': [
                ('Messgrößen', 'Watt · kWh · cos φ · 2 Stromtarife'),
                ('Messbereich', '230 V / 16 A · reale Taktung statt Typenschild'),
            ],
            'pills': ['Art. 1506600', 'Steckdosen-Check', '0 Cookies / lokal'],
            'slot_id': 'home_matrix_pm_231_e',
        },
    ]

    rendered_cards = []
    for spec in cards_spec:
        prod = PRODUCTS.get(spec['id'])
        if not prod or not prod.get('asin'):
            continue
        if spec['kind'] == 'dehum':
            l20, v20, w20, t20 = spec['bar20']
            l10, v10, w10, t10 = spec['bar10']
            viz_html = (
                '<div class="wh-bars" aria-label="Entzugsleistung bei 20 Grad gegenüber 10 Grad">'
                f'<div class="wh-bar-row"><div class="wh-bar-meta"><span>{escape(l20)}</span><strong>{escape(v20)}</strong></div>'
                f'<div class="wh-bar-track"><span class="wh-bar-fill is-{t20}" style="width:{w20}%"></span></div></div>'
                f'<div class="wh-bar-row"><div class="wh-bar-meta"><span>{escape(l10)}</span><strong>{escape(v10)}</strong></div>'
                f'<div class="wh-bar-track"><span class="wh-bar-fill is-{t10}" style="width:{w10}%"></span></div></div>'
                '</div>'
            )
        else:
            rows_html = ''.join(
                f'<div class="wh-meter-row"><span>{escape(k)}</span><strong>{escape(v)}</strong></div>'
                for k, v in spec['metrics']
            )
            viz_html = f'<div class="wh-meter-box">{rows_html}</div>'
        pills_html = ''.join(f'<span class="wh-spec-pill">{escape(p)}</span>' for p in spec['pills'])
        btn_html = _home_amz_button(prod, slot='card', amz_slot=spec['slot_id'])
        rendered_cards.append(
            '<article class="wh-prod-card">'
            '<div class="wh-prod-top">'
            f'<span class="wh-prod-badge">{escape(spec["badge"])}</span>'
            f'<h3 class="wh-prod-name" lang="de">{escape(prod["name"])}</h3>'
            f'{viz_html}'
            f'<div class="wh-pick-specs">{pills_html}</div>'
            '</div>'
            '<div class="wh-amz-wrap">'
            f'{btn_html}'
            f'<small class="wh-amz-note">{escape(HOME_AMZ_SUB)}</small>'
            '</div>'
            '</article>'
        )

    picks = (
        '<section id="winter-direktvergleich" class="wh-matrix-section">'
        '<div class="wh-matrix-head">'
        '<p class="wh-matrix-kicker"><small>Anzeige · Geprüfte Herstellerdaten &amp; Affiliate-Links *</small></p>'
        '<h2>Geprüfte Entfeuchter &amp; Messgeräte im Direktvergleich</h2>'
        '<p class="wh-sub">Dokumentierte 20-°C- und 10-°C-Werte direkt gegenübergestellt (* Nennklasse 30 °C/80 % rF dort, wo Hersteller keinen 10-°C-Prüfpunkt angeben).</p>'
        '</div>'
        f'<div class="wh-matrix-grid">{"".join(rendered_cards)}</div>'
        '<p class="wh-matrix-foot"><small>* Als Amazon-Partner verdient EcoBack an qualifizierten Käufen. Für dich ändert sich der Preis nicht.</small></p>'
        '</section>'
    )
    hygro_btn = _home_amz_button(tfa, slot='inline', amz_slot='home_measure_tip', extra_cls='wh-amz-cta-inline')
    return hygro_btn, picks


MOISTURE_NEWEST_RE = re.compile(
    r'entfeucht|schimmel|feuchte|keller|taupunkt|kondens|waesche|arete|dd8l|ttk|peltier|granulat|hepa|fenster|hygrometer',
    re.I,
)
MOISTURE_EXCLUDE_RE = re.compile(r'befeucht|trockene-heizungsluft|staubsauger|infrarot|thermostat|standby', re.I)


def format_home_newest_guides(raw_newest_html):
    cleaned = clean_links(raw_newest_html)
    entries = []
    for m in re.finditer(
        r'<li\b[^>]*>.*?<a\b[^>]*href=(["\'])(.*?)\1[^>]*>(.*?)</a>(?:.*?(\d{2}\.\d{2}\.\d{4}))?.*?</li>',
        cleaned,
        flags=re.S | re.I,
    ):
        href = unescape(m.group(2)).strip()
        title = re.sub(r'<[^>]+>', '', unescape(m.group(3))).strip()
        date_str = m.group(4) or ''
        if not href or not title:
            continue
        entries.append((href, title, date_str))
    if not entries:
        return cleaned
    moisture = [
        e for e in entries
        if MOISTURE_NEWEST_RE.search(e[0] + ' ' + e[1]) and not MOISTURE_EXCLUDE_RE.search(e[0] + ' ' + e[1])
    ]
    selected = moisture[:6]
    if len(selected) < 6:
        seen = {e[0] for e in selected}
        for e in entries:
            if e[0] not in seen:
                selected.append(e)
                seen.add(e[0])
            if len(selected) >= 6:
                break
    cards = ''.join(
        f'<a class="wh-newest-card" href="{escape(href, quote=True)}">'
        f'<strong lang="de">{escape(title)}</strong>'
        + (f'<span class="wh-newest-date">{escape(date_str)}</span>' if date_str else '')
        + '</a>'
        for href, title, date_str in selected
    )
    return (
        '<!--EB_NEWEST--><section id="eb-newest" class="wh-newest-section">'
        '<h2>Neu im Ratgeber: Feuchte, Keller &amp; Schimmel</h2>'
        '<p class="wh-sub">Die sechs wichtigsten neuen Winter-Ratgeber rund um Entfeuchtung, 10-°C-Keller und Schimmelprävention.</p>'
        f'<div class="wh-newest-grid">{cards}</div>'
        '</section><!--/EB_NEWEST-->'
    )


def home(s):
    head=s[:s.index('</head>')]
    head=re.sub(r'<script type="application/ld\+json">.*?</script>', '', head,flags=re.S)
    head=re.sub(r'<meta name="keywords"[^>]*>', '',head)
    graph={
        '@context':'https://schema.org',
        '@graph':[
            {
                '@type':'Organization',
                '@id':'https://getecoback.com/#organization',
                'name':'EcoBack',
                'url':'https://getecoback.com/',
                'sameAs':[CHANNEL, 'https://github.com/f-tiger/getecoback-mcp'],
            },
            {
                '@type':'WebSite',
                '@id':'https://getecoback.com/#website',
                'url':'https://getecoback.com/',
                'name':'EcoBack — Raumklima, Energie & Haushalt',
                'inLanguage':'de-DE',
                'publisher':{'@id':'https://getecoback.com/#organization'},
            },
            {
                '@type':'WebApplication',
                '@id':'https://getecoback.com/#webapp',
                'name':'EcoBack Raumklima-, Feuchte- & Stromkosten-Rechner',
                'url':'https://getecoback.com/',
                'applicationCategory':'UtilitiesApplication',
                'operatingSystem':'All',
                'sku':'ECOBACK-RECHNER-DE-FREE',
                'isAccessibleForFree':True,
                'offers':{
                    '@type':'Offer',
                    'price':'0.00',
                    'priceCurrency':'EUR',
                    'availability':'https://schema.org/InStock',
                    'url':'https://getecoback.com/pricing.md',
                },
            },
        ],
    }
    def retained(name):
        m=re.search(fr'<!--{name}-->.*?<!--/{name}-->',s,re.S)
        return m[0] if m else ''
    runtime=''.join(m[0] for m in re.finditer(r'<(?:script\b[^>]*>.*?</script>|link\b[^>]*>)',s[s.index('</head>'):],re.S) if '/analytics-assets/' in m[0][:240] or '/eco-engagement.mjs' in m[0][:240])
    hygro_html, picks_html = home_verified_picks()
    catalog_entry = retained('EB_PRODUCT_CATALOG_ENTRY')
    newest_guides = format_home_newest_guides(retained('EB_NEWEST'))
    body=(
        (ROOT/'templates/winter-home.html').read_text()
        .replace('{{videos}}',shorts(HOME_VIDEOS, compact=True))
        .replace('{{hygrometer}}',hygro_html)
        .replace('{{verified_picks}}',picks_html)
        .replace('{{catalog_entry}}',catalog_entry)
        .replace('{{newest_guides}}',newest_guides)
    )
    extra_head = ''
    if 'itemprop="price"' not in head:
        extra_head += '<meta itemprop="price" content="0.00">'
    if 'rel="ai-catalog"' not in head:
        extra_head += '<link rel="ai-catalog" type="application/json" href="/.well-known/ucp">'
    if '/assets/winter-home-router.js' not in head:
        extra_head += '<script defer src="/assets/winter-home-router.js"></script>'
    return (
        head
        + extra_head
        + '<script type="application/ld+json">' + json.dumps(graph, ensure_ascii=False) + '</script></head><body>'
        + retained('EB_LANGUAGE_NAV')
        + retained('EB_NAV')
        + body
        + retained('EB_FOOTER')
        + retained('EB_TRACK')
        + runtime
        + '</body></html>'
    )


def render(path,s):
    if path.startswith(('/widgets/','/analytics-assets/')):
        return s
    de=path.strip('/').split('/')[0] not in NON_DE_LOCALES
    slug=Path(path).stem
    if path=='/index.html' and 'id="winter-start"' not in s:
        s=home(s)
    if archived(path):
        s=re.sub(r'<meta\s+name=["\']robots["\'][^>]*>','',s,flags=re.I)
        s=s.replace('</head>','<meta name="robots" content="noindex, nofollow"></head>',1)
    s=re.sub(r'<link\b(?=[^>]*hreflang)[^>]*>',lambda m:'' if any('/'+l+'/' in m[0] for l in FOREIGN) or archived(path) else m[0],s)
    s=block(s,'EB_RADAR')
    if de:
        for name in ('EB_USMARKET','EB_USTOP','EB_USSWITCH','EB_UK_PATH','EB_AU_COOLING','EB_COUNTRIES'):
            s=block(s,name)
    if de and (re.search(r'heiz|waerme|luftentfeuchter|infrarot|thermostat|keller|waesche',slug) or '/heizen' in path):
        s=block(s,'EB_STROMHEAT')
    s=re.sub(r'<form\b[^>]*(?:id="radar-form"|class="eb-radar")[^>]*>.*?</form>', '<p>Die Anmeldung zum Hitze-Radar ist derzeit geschlossen.</p>',s,flags=re.S)
    s=re.sub(r'<script\b[^>]*>(?:(?!</script>).)*(?:/api/subscribe|/api/sub2|document.getElementById\("radar-form"\))(?:(?!</script>).)*</script>', '',s,flags=re.S)
    if path=='/hitze-radar.html':
        note='<main class="wrap"><h1>Hitze-Radar</h1><p>Der E-Mail-Dienst ist pausiert. Wir nehmen keine Anmeldungen entgegen.</p><a href="/#sommer-archiv">Zum Sommer-Archiv</a></main>'
        s=re.sub(r'<header>.*?(?=<!--EB_FOOTER-->)',note,s,flags=re.S)
        s=re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*',r'\1Der E-Mail-Dienst ist pausiert. Kühlratgeber findest du im Sommer-Archiv.',s)
        s=re.sub(r'<title>.*?</title>','<title>Hitze-Radar · Sommer-Archiv | EcoBack</title>',s)
    s=s.replace('Preis vor Ort prüfen',CTA)
    s=PRICE_SLOT.sub(r'\1Aktuellen Tagespreis prüfen\2',s)
    s=clean_price_copy(s,slug)
    s=PRICE_LABEL.sub(lambda m:m[1]+'Aktuellen Tagespreis prüfen'+m[2] if re.search(r'>\s*(?:€+ · )?(?:ab|ca\.)',m[0]) else m[0],s)
    s=re.sub(r'(<nav\b[^>]*>.*?</nav>|<footer\b[^>]*>.*?</footer>)',lambda m:clean_links(m[0]),s,flags=re.S)
    nav='<div class="eb-links"><a href="/feuchte-entfeuchtung.html">Feuchte &amp; TCO-Rechner</a><a href="/guide/luftentfeuchter-keller.html">10-°C-Keller</a><a href="/guide/schimmel-am-fenstergummi-entfernen.html">Fenster &amp; Schimmel</a><a href="/waeschetrockner-oder-luftentfeuchter.html">Wäsche trocknen</a><a href="/guide/mini-luftentfeuchter-peltier-granulat-faktencheck.html">Faktencheck</a><a href="/tools.html">Alle Tools</a></div>'
    if de: s=re.sub(r'<div class="eb-links">.*?</div>',nav,s,flags=re.S)
    foot=f'<p class="eco-channel"><a href="{CHANNEL}">EcoBack auf YouTube · @ecobackde</a> · <a href="/#sommer-archiv">Sommer-Archiv</a></p>'
    if 'class="eco-channel"' not in s:
        s=s.replace('</footer>',foot+'</footer>',1) if '</footer>' in s else s.replace('</body>', '<footer>'+foot+'</footer></body>')
    s=re.sub(r'(<script\b[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',schema,s,flags=re.S)
    if path=='/datenschutz.html' and 'id="youtube-datenschutz"' not in s:
        s=before_footer(s,'<section id="youtube-datenschutz"><h2>YouTube-Videos</h2><p>Erst wenn du „Kurzvideo abspielen“ wählst, verbindet sich dein Browser für dieses Video mit YouTube. Google erhält dabei unter anderem deine IP-Adresse. Ohne Auswahl wird kein Player geladen. Beim Verlassen der Seite wird die Verbindung beendet.</p><a href="https://policies.google.com/privacy?hl=de">Datenschutzerklärung von Google</a></section>')
    if path=='/guide/strom-sparen-haushalt.html' and 'id="technik-hintergrund"' not in s:
        notes=re.findall(r'<section id="(?:led-ersatz-belege|filterkanne)"[^>]*>.*?</section>',s,re.S)
        for note in notes: s=s.replace(note,'')
        if notes:s=before_footer(s,'<details id="technik-hintergrund"><summary>Technische Details &amp; EU-Label-Hintergrund (für Interessierte)</summary>'+''.join(notes)+'</details>')
    if path.startswith('/guide/') and slug in VIDEOS and 'class="eco-shorts"' not in s:
        s=before_footer(s,shorts([slug]))
    if slug=='infrarotheizung-ratgeber' or re.fullmatch(r'heizung-(?:10|12|15|20|25|30)-qm',slug):
        if 'id="p600-regelung"' not in s:
            s=before_footer(s,'<section id="p600-regelung"><h2>600 W mit Thermostat regeln</h2><p>Beim Könighaus P600 Eco mit Steckdosenthermostat schaltet der Regler am Sollwert ab. Vier Stunden bei voller Leistung sind 2,4 kWh. Ob das Paneel den ganzen Raum heizt, hängt von Wärmeverlusten und Dämmung ab.</p>'+buttons(PRODUCTS['ir600'],'data-winter-table')+'</section>')
    if de and (re.fullmatch(r'(?:heizung|luftentfeuchter)-[0-9]+-qm',slug) or slug=='heizluefter-stromsparend') and 'id="winter-stromkosten"' not in s:
        estimate = """<section id="winter-stromkosten"><h2>Was kostet eine Stunde Betrieb?</h2><label>Leistung deines Geräts (Watt) <input type="number" min="0" step="any" id="winter-watt"></label> <label>Strompreis (€/kWh) <input type="number" min="0" step="0.01" value="0.30" id="winter-rate"></label><p><output aria-live="polite">Gib die Leistungsaufnahme vom Typenschild ein.</output></p><small>Bei voller Leistung: Watt ÷ 1.000 × Strompreis. Bei Thermostatpausen sinkt der Verbrauch.</small></section>"""
        s=before_footer(s,estimate)
        s=s.replace('</head>','<script defer src="/assets/winter-cost.js"></script></head>',1)
        if '/assets/german-tariffs.js' not in s:
            s=s.replace('</head>','<script defer src="/assets/german-tariffs.js"></script></head>',1)
    if slug=='ueber-uns' and 'id="redaktion-video"' not in s:
        s=before_footer(s,f'<section id="redaktion-video"><h2>EcoBack im Video</h2><p>Unsere kurzen Erklärungen zu Raumklima, Ventilen und Stromkosten findest du auf <a href="{CHANNEL}">unserem offiziellen YouTube-Kanal @ecobackde</a>.</p></section>')
    if slug.startswith('trotec-ttk-') and 'id="ttk-raumwahl"' not in s:
        for p in PRODUCTS.values():
            if 'roomRating' in p and slug.startswith(p['name'].lower().replace(' ','-')+'-'):
                s=before_footer(s,'<section id="ttk-raumwahl"><h2>Passt das Gerät zu deinem Raum?</h2><p>'+p['bestForBadge']+'</p><a href="/guide/luftentfeuchter-ratgeber.html#ttk-groessen">Herstellerwerte und Angebote im Größenvergleich</a></section>')
                break
    if slug=='luftentfeuchter-ratgeber' and 'id="ttk-groessen"' not in s:
        rows=[f'<li><strong>{p["name"]}</strong> · {p["bestForBadge"]} <a href="{p["source"]}">Hersteller</a> {buttons(p,"data-winter-table")}</li>' for p in PRODUCTS.values() if 'roomRating' in p]
        s=before_footer(s,'<details id="ttk-groessen"><summary>Trotec: Welche Raumgröße deckt das Modell ab?</summary><ul>'+''.join(rows)+'</ul></details>')
    if ('class="eco-shorts' in s or 'id="winter-start"' in s) and '/assets/winter-shorts.js' not in s:
        s=s.replace('</head>','<link rel="stylesheet" href="/assets/winter-public.css"><script defer src="/assets/winter-shorts.js"></script></head>',1)
    return s


def build(site):
    for page in site.rglob('*.html'):
        original=page.read_text()
        html=render('/'+page.relative_to(site).as_posix(),original)
        if html!=original:page.write_text(html)
    sitemap=site/'sitemap.xml'
    xml=sitemap.read_text()
    sitemap.write_text(re.sub(r'<url>.*?</url>',lambda m:'' if archived(re.search(r'<loc>(.*?)</loc>',m[0])[1]) else m[0],xml,flags=re.S))
    # The winter home is rebuilt from a template and drops the revenue-studio
    # tools band; keep the manifest's discovery list matching what is published.
    manifest=site/'workbench-assets'/'manifest.json'
    if manifest.exists():
        data=json.loads(manifest.read_text())
        wired=[rel for rel in data.get('wired',[]) if (site/rel).exists() and 'workbench-discovery' in (site/rel).read_text()]
        if wired!=data.get('wired'):
            data['wired']=wired
            manifest.write_text(json.dumps(data,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--site',type=Path,default=ROOT/'site')
    build(parser.parse_args().site)
