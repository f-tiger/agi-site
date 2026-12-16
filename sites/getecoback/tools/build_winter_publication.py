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


def shorts(keys):
    cards = []
    for key in keys:
        vid, title = VIDEOS[key]
        cards.append(f'<article><h3>{escape(title)}</h3><div class="short-player"><button type="button" data-short="{vid}">▶ Kurzvideo abspielen</button></div><small>Mit Klick wird das Video über youtube-nocookie.com geladen. Dabei erhält YouTube deine IP-Adresse.</small></article>')
    return '<section class="eco-shorts"><h2>Kurz erklärt von EcoBack</h2><div class="short-grid">'+''.join(cards)+'</div></section>'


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


def home_verified_picks():
    tfa = {
        'name': 'TFA Thermo-Hygrometer 30.5055.01',
        'amazonUrl': 'https://www.amazon.de/dp/B09T3K8HFN?tag=getecoback-21',
        'secondaryShopUrl': None,
    }
    rows = [
        ('meaco-two-12', 'Wohnraum & Wäsche (136 W · 5,40 L/Tag bei 20 °C, 1,97 L/Tag bei 10 °C)'),
        ('meaco-one-20', 'Große Wäscheladungen & 4,8-L-Tank (216 W · 8,5 L/Tag bei 20 °C, 3,4 L/Tag bei 10 °C)'),
        ('comfee-mddf16', 'Kompressor-Einstieg ab 16 °C (16-L-Nennklasse · 3,0-L-Tank & Hygrostat)'),
        ('dd8l-junior', 'Kalter Keller unter 12 °C & Camper (Adsorption ohne Kompressor-Vereisung)'),
        ('ttk-53-e', 'Keller ab ca. 15 °C bis 31 m² (240 W · 10-mm-Schlauchanschluss)'),
        ('pm-231-e', 'Steckdosen-Leistungsmesser für reale Entfeuchter-Taktung in kWh'),
    ]
    items = ''.join(
        f'<li><strong>{escape(PRODUCTS[pid]["name"])}</strong> — {escape(label)} '
        f'{buttons(PRODUCTS[pid], "data-winter-table")}</li>'
        for pid, label in rows
        if PRODUCTS.get(pid, {}).get('asin')
    )
    picks = (
        '<section id="winter-direktvergleich">'
        '<p><small>Anzeige · Affiliate-Links *</small></p>'
        '<h2>Geprüfte Entfeuchter &amp; Messgeräte im Direktvergleich</h2>'
        '<p>Nur nach vorheriger Messung sinnvoll: Dokumentierte 10-°C- und 20-°C-Werte vor dem Kauf mit Raumtemperatur und Ablauf abgleichen.</p>'
        f'<ul>{items}</ul>'
        '<p><small>* Als Amazon-Partner verdient EcoBack an qualifizierten Käufen.</small></p>'
        '</section>'
    )
    return buttons(tfa), picks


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
        ],
    }
    def retained(name):
        m=re.search(fr'<!--{name}-->.*?<!--/{name}-->',s,re.S)
        return m[0] if m else ''
    runtime=''.join(m[0] for m in re.finditer(r'<(?:script\b[^>]*>.*?</script>|link\b[^>]*>)',s[s.index('</head>'):],re.S) if '/analytics-assets/' in m[0][:240] or '/eco-engagement.mjs' in m[0][:240])
    hygro_html, picks_html = home_verified_picks()
    catalog_entry = retained('EB_PRODUCT_CATALOG_ENTRY')
    newest_guides = clean_links(retained('EB_NEWEST'))
    body=(
        (ROOT/'templates/winter-home.html').read_text()
        .replace('{{videos}}',shorts(VIDEOS))
        .replace('{{hygrometer}}',hygro_html)
        .replace('{{verified_picks}}',picks_html)
        .replace('{{catalog_entry}}',catalog_entry)
        .replace('{{newest_guides}}',newest_guides)
    )
    extra_head = ''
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
    if 'class="eco-shorts"' in s and '/assets/winter-shorts.js' not in s:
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
