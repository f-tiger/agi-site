#!/usr/bin/env python3
"""Bounded DE/NL/AU category expansion. Run after generic guide chrome.

Local-market editorial pages deliberately own their commerce and tracking:
only the verified DE store is affiliated; NL/AU are ordinary merchant links.
No georedirect, generated product rankings, imported ASINs or price claims.
"""
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import quote, urlencode
from moisture_journeys import render_next_steps

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / 'site'
BASE = 'https://getecoback.com'
DATE = '2026-10-01'
DATA = json.loads((ROOT / 'data/country-categories.json').read_text())
HYGROMETER_COMPARISON = 'hygrometer-vergleichen'
HYGROMETER_GUIDE = '/guide/luftfeuchtigkeit-richtig-messen.html'
HYGROMETER_PLACEMENT = 'hygrometer-standorte-tauschen'
HYGROMETER_PLACEMENT_TITLE = 'Hygrometer am Fenster und in der Raummitte vergleichen'


def esc(value):
    return html.escape(str(value), quote=True)


def internal(path, label, action='guide'):
    return f'<a href="{esc(path)}" data-country-action="{action}">{esc(label)}</a>'


def merchant(c, query, label):
    params = {'k': query}
    if c['market'] == 'DE':
        params['tag'] = 'getecoback-21'
    url = 'https://www.' + c['merchant'] + '/s?' + urlencode(params)
    relation = 'sponsored nofollow noopener' if c['market'] == 'DE' else 'noopener'
    return f'<a class="shop-link" href="{esc(url)}" target="_blank" rel="{relation}" data-country-shop="{c["market"]}">{esc(label)} <span aria-hidden="true">↗</span></a>'


def shell(c, page, content, hub=False):
    path = c['path'] if hub else c['guide']['path']
    title, description, heading, intro = (page[k] for k in ('title', 'description', 'heading', 'intro'))
    url = BASE + path
    modified = page.get('modified', DATE)
    nav = ''.join(f'<a href="{x["path"]}" lang="{x["lang"]}" data-country-action="country"' +
                  (' aria-current="page"' if x['market'] == c['market'] and hub else '') +
                  f'>{esc(x["country"])}</a>' for x in DATA['countries'])
    # The hubs perform the same country-selection/category-discovery task.
    # The three distinct local guides are not translations of each other.
    alternates = ''.join(f'<link rel="alternate" hreflang="{x["lang"]}" href="{BASE+x["path"]}">\n' for x in DATA['countries']) if hub else ''
    if hub:
        alternates += f'<link rel="alternate" hreflang="x-default" href="{BASE}/wohnen.html">\n'
    schema = {'@context': 'https://schema.org', '@type': 'CollectionPage' if hub else 'Article',
              'name': title, 'headline': heading, 'description': description, 'url': url,
              'inLanguage': c['lang'], 'datePublished': DATE, 'dateModified': modified,
              'author': {'@type': 'Organization', 'name': 'EcoBack', 'url': BASE + '/ueber-uns.html'}}
    crumbs = f'<a href="{c["path"]}">{esc(c["country"])}</a> / {esc(c["guide_label"])}' if not hub else esc(c['eyebrow'])
    sources = ''.join(f'<li><a href="{esc(s[1])}">{esc(s[0])}</a></li>' for s in c['sources'])
    css_version = hashlib.sha256((SITE / 'assets/country-categories.css').read_bytes()).hexdigest()[:12]
    js_version = hashlib.sha256((SITE / 'assets/country-categories.js').read_bytes()).hexdigest()[:12]
    comparison = page.get('hygrometer_comparison')
    intro_jump = (f'<p class="intro-jump"><a href="#{HYGROMETER_COMPARISON}">{esc(comparison["jump_label"])}</a></p>'
                  if comparison else '')
    if page['path'] == HYGROMETER_GUIDE:
        intro_jump += f'<p class="intro-jump"><a href="#{HYGROMETER_PLACEMENT}">Hygrometer an zwei Messorten vergleichen</a></p>'
    cover = page.get('window_cover_check')
    if cover:
        intro_jump += f'<p class="intro-jump"><a href="#{esc(cover["id"])}">Nasse Scheibe hinter dem Plissee prüfen</a></p>'
    return f'''<!doctype html>
<html lang="{c['lang']}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
{alternates}<meta property="og:type" content="{'website' if hub else 'article'}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}"><meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary"><link rel="icon" href="/favicon.svg">
<link rel="stylesheet" href="/assets/country-categories.css?v={css_version}">
<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
<script defer src="/assets/country-categories.js?v={js_version}"></script>
</head><body data-country-market="{c['market']}">
<a class="skip" href="#main">{esc(c['skip'])}</a>
<header class="site-header"><a class="wordmark" href="/">EcoBack<span>home & energy</span></a><nav aria-label="{esc(c['country_label'])}">{nav}</nav></header>
<main id="main"><article>
<header class="intro"><p class="eyebrow">{crumbs}</p><h1>{esc(heading)}</h1><p class="lede">{esc(intro)}</p>{intro_jump}<p class="edition">{esc(c['edition'])} · <time datetime="{modified}">{modified}</time></p></header>
{content}
<section class="sources" id="sources"><h2>{esc(c['sources_label'])}</h2><p>{esc(c['method'])}</p><ul>{sources}</ul></section>
</article></main>
<footer class="site-footer"><p>{esc(c['disclosure'])}</p><nav><a href="/impressum.html">{esc(c['legal'])}</a><a href="/datenschutz.html">{esc(c['privacy'])}</a><a href="/wie-wir-empfehlen.html">{esc(c['about'])}</a></nav></footer>
</body></html>'''


def hub_body(c):
    sections = []
    choose = c['chooser']
    # One concrete question, with all destinations available without JavaScript.
    chooser = f'<section class="need-chooser" data-country-chooser hidden><h2>{esc(choose["title"])}</h2><label for="country-need">{esc(choose["label"])}</label><select id="country-need"><option value="">{esc(choose["placeholder"])}</option>'
    for t in c['categories']:
        chooser += f'<option value="{t["id"]}" data-path="{esc(t["related"][0][1])}" data-summary="{esc(t["summary"])}" data-label="{esc(t["related"][0][0])}">{esc(t["title"])}</option>'
    chooser += '</select><div aria-live="polite" data-country-result><p></p><a data-country-action="need_result" hidden></a></div></section>'
    # Explicit per-market rollout: crawlable choices work without JavaScript.
    if c.get('visible_routes'):
        cards = '<nav class="need-cards' + (' need-cards--four' if len(c['categories']) == 4 else '') + '" aria-label="' + esc(choose['title']) + '">'
        for t in c['categories']:
            cards += f'<a href="{esc(t["related"][0][1])}" data-country-action="scenario_open"><strong>{esc(t["title"])}</strong><span>{esc(t["summary"])}</span><span>{esc(t["related"][0][0])} →</span></a>'
        # The German four-task entry already answers the chooser's question.
        # Keep a single decision surface; existing NL/AU interaction stays intact.
        chooser = cards + '</nav>' + ('' if c['market'] == 'DE' else chooser)
    jump = '<nav class="topics" aria-label="' + esc(c['topics_label']) + '">' + ''.join(
        internal('#' + t['id'], t['title'], 'category') for t in c['categories']) + '</nav>'
    for n, t in enumerate(c['categories'], 1):
        checks = ''.join('<li>' + esc(s) + '</li>' for s in t['checks'])
        links = ''.join('<li>' + internal(p, label) + '</li>' for label, p in t['related'])
        commerce = (f'<div class="commerce"><p class="disclosure">{esc(c["shop_disclosure"])}</p>{merchant(c, t["query"], t["shop_label"])}</div>'
                    if t.get('commerce', True) else '')
        sections.append(f'''<section class="category" id="{t['id']}">
<div class="category-title"><span class="number">0{n}</span><h2>{esc(t['title'])}</h2></div>
<div class="category-detail"><p>{esc(t['summary'])}</p><h3>{esc(c['check_label'])}</h3><ul>{checks}</ul>
<ul class="reading">{links}</ul>{commerce}</div></section>''')
    regional = ''
    if c.get('regional'):
        r = c['regional']
        links = ''.join('<li>' + internal(p, label) + '</li>' for label, p in r['links'])
        markets = ''.join(f'<h3>{esc(m["name"])}</h3><p>{esc(m["text"])}</p>' for m in r.get('markets', []))
        regional = f'<section class="guide-section" id="dach"><h2>{esc(r["title"])}</h2><p>{esc(r["text"])}</p>{markets}<ul>{links}</ul></section>'
    return chooser + jump + f'<aside class="decision-note"><strong>{esc(c["note_title"])}</strong><p>{esc(c["note"])}</p></aside>' + ''.join(sections) + regional


def guide_body(c):
    g = c['guide']
    body = f'<aside class="decision-note"><strong>{esc(g["answer_title"])}</strong><p>{esc(g["answer"])}</p></aside>'
    if g.get('hygrometer_comparison'):
        body += hygrometer_comparison(g)
    if g['path'] == HYGROMETER_GUIDE:
        body += hygrometer_placement()
    if g.get('window_cover_check'):
        body += window_cover_check(g['window_cover_check'])
    if g.get('scenarios'):
        scenarios = g['scenarios']
        body += f'<section class="decision-note laundry-routes" id="{esc(scenarios["id"])}"><h2>{esc(scenarios["title"])}</h2><p>{esc(scenarios["intro"])}</p>'
        for item in scenarios['items']:
            body += f'<details data-country-scenario="{esc(item["id"])}"><summary><strong>{esc(item["title"])}</strong></summary>\n'
            body += ''.join(f'<p>{esc(p)}</p>' for p in item['paragraphs']) + '</details>'
        body += f'<p>{esc(scenarios["note"])} <a href="{esc(scenarios["link"])}">{esc(scenarios["link_label"])} →</a></p></section>'
    for s in g['sections']:
        body += f'<section class="guide-section" id="{s["id"]}"><h2>{esc(s["title"])}</h2>'
        body += ''.join(f'<p>{esc(p)}</p>' for p in s.get('paragraphs', []))
        if s.get('items'):
            body += '<ul>' + ''.join(f'<li>{esc(p)}</li>' for p in s['items']) + '</ul>'
        body += '</section>'
    # Paper-friendly, client-only checklist; no measurements or answers transmitted.
    body += f'<section class="checklist" aria-labelledby="checklist-heading"><h2 id="checklist-heading">{esc(g["checklist_title"])}</h2><p>{esc(g["checklist_note"])}</p>'
    body += ''.join(f'<label><input type="checkbox"><span>{esc(t)}</span></label>' for t in g['checklist'])
    body += f'<button type="button" data-country-print hidden>{esc(c["print_label"])}</button></section>'
    body += f'<section class="guide-section"><h2>{esc(g["buy_title"])}</h2><p>{esc(g["buy_text"])}</p><p class="disclosure">{esc(c["shop_disclosure"])}</p>'
    body += merchant(c, g['query'], g['shop_label']) + '</section>'
    if g['path'] == HYGROMETER_GUIDE:
        # This late generator rewrites the full guide after build_related.
        # Replace its old three-link next-step section with the same routing
        # policy, preserving the local guide action and a separate hub return.
        body += render_next_steps(g['path'], country_actions=True)
        body += '<p>' + internal(c['path'], 'Alle Wohn-Themen für Deutschland') + '</p>'
    else:
        body += f'<section class="guide-section"><h2>{esc(c["next_label"])}</h2><ul class="reading">'
        body += ''.join('<li>' + internal(p, label) + '</li>' for label, p in g['related']) + '</ul></section>'
    return body


def window_cover_check(check):
    section = esc(check['id'])
    label, source = check['source']
    checked = esc(check['source_checked'])
    steps = ''.join(f'<li>{esc(step)}</li>' for step in check['steps'])
    return f'''<section class="guide-section decision-note" aria-labelledby="{section}">
<h2 id="{section}">{esc(check['title'])}</h2>
<p>{esc(check['answer'])}</p><ol>{steps}</ol>
<p>{esc(check['measurement_limit'])}</p>
<p>{esc(check['example'])}</p><p>{esc(check['decision'])}</p>
<p>{internal(check['tool'], 'Taupunkt und Scheibentemperatur mit eigenen Messwerten vergleichen')}</p>
<p class="source-note"><a href="{esc(source)}">{esc(label)}</a> · Abgerufen am <time datetime="{checked}">{checked}</time></p></section>'''


def hygrometer_comparison(guide):
    comparison = guide['hygrometer_comparison']
    source_label, source_url = comparison['source']
    checked = comparison['source_checked']
    steps = ''.join(f'<li>{esc(step)}</li>' for step in comparison['steps'])
    target = f'{BASE}{guide["path"]}#{HYGROMETER_COMPARISON}'
    reddit = 'https://www.reddit.com/submit?' + urlencode(
        {'url': target, 'title': comparison['title']}, quote_via=quote)
    return f'''<section class="guide-section decision-note" id="{HYGROMETER_COMPARISON}" aria-labelledby="hygrometer-comparison-title">
<h2 id="hygrometer-comparison-title">{esc(comparison['title'])}</h2>
<p>{esc(comparison['example'])}</p>
<ol>{steps}</ol>
<p>{esc(comparison['decision'])}</p>
<p class="source-note"><a href="{esc(source_url)}">{esc(source_label)}</a> · Abgerufen am <time datetime="{esc(checked)}">{esc(checked)}</time></p>
<!--EB_HYGROMETER_SHARE--><p><a href="{esc(reddit)}" rel="noopener">Auf Reddit teilen</a></p><!--/EB_HYGROMETER_SHARE-->
</section>'''


def hygrometer_placement():
    return f'''<section class="guide-section decision-note" aria-labelledby="{HYGROMETER_PLACEMENT}">
<h2 id="{HYGROMETER_PLACEMENT}">{HYGROMETER_PLACEMENT_TITLE}</h2>
<p>Bei Kondenswasser hilft ein einzelner Prozentwert erst zusammen mit Messort und Lufttemperatur. Nutze einen repräsentativen Platz abseits von Fenster, Außenwand und Heizung für die Raumluft. Die Luft nahe einem auffälligen Fenster kannst du am gleichen Morgen getrennt beobachten. Die Temperatur der Glasoberfläche misst du separat mit einem für die Aufgabe geeigneten Thermometer.</p>
<ol>
<li><strong>Erst nebeneinander.</strong> Kennzeichne vorhandene oder geliehene Hygrometer mit A und B. Stell sie auf dieselbe Höhe und lass die Anzeigen nach Geräteanleitung stabil werden. Notiere Temperatur, Feuchte und die jeweils anwendbare Toleranz. <a href="#{HYGROMETER_COMPARISON}">Abweichung am selben Ort einordnen</a>.</li>
<li><strong>Zwei feste Plätze.</strong> Stell A auf der Raumseite nahe der auffälligen Stelle auf, frei in der Luft und ohne Kontakt mit nassem Glas. Stell B an den Raum-Messort. Notiere Uhrzeit, Temperatur und relative Feuchte an beiden Orten möglichst gleichzeitig.</li>
<li><strong>Nur die Geräte tauschen.</strong> Halte die beiden Plätze und die Höhe fest. Warte erneut auf stabile Anzeigen und lies beide Geräte möglichst gleichzeitig ab. Wenn sich Lüftung, Heizung, direkte Sonne, Nutzung oder die Temperatur am jeweiligen Ort deutlich geändert haben, lass das Ergebnis offen und wiederhole den Vergleich unter ähnlichen Bedingungen.</li>
</ol>
<p><strong>Frei gewähltes Rechenbeispiel.</strong> In Runde 1 zeigt A am Fenster 57 % und B im Raum 45 %. Nach dem Tausch zeigt B am Fenster 55 % und A im Raum 47 %. Bei stabilen Verhältnissen ergibt der Mittelwert der Ortsdifferenzen (12 und 8) <strong>10 Prozentpunkte</strong> zwischen den Orten. Die halbe Differenz dieser beiden Feuchteunterschiede ergibt <strong>2 Prozentpunkte</strong> für den Anzeigenversatz A gegenüber B.</p>
<p>Der Vergleich setzt eine stabile Ortsdifferenz und einen annähernd konstanten Geräteversatz voraus. Ein höherer Prozentwert nahe dem Fenster kann mit der niedrigeren Lufttemperatur zusammenhängen. Aus dem Tausch lässt sich nicht ableiten, welches Gerät genauer ist oder wodurch Feuchte am Bauteil entsteht.</p>
<p>Mit nur einem Gerät dokumentiere zuerst mehrere Messungen am festen Raumplatz. Beginne für die Fensternähe eine eigene Reihe und kennzeichne geänderte Zeiten und Bedingungen. Wenn du eine gleichzeitige Kontrollmessung brauchst, leihe dir nach Möglichkeit ein Gerät. Wiederkehrende Nässe am Rahmen oder an der Wand getrennt festhalten und die Ursache bei Bedarf fachlich klären.</p>
<p>{internal('/guide/fenster-beschlagen-innen.html#fenstersauger-gegen-kondenswasser', 'Taupunkt und separat gemessene Glasoberfläche vergleichen')}</p>
<p class="source-note"><a href="https://www.tfa-dostmann.de/luftfeuchtigkeit/luftfeuchtigkeit-messen/">TFA Dostmann zur Platzierung und Temperaturabhängigkeit</a> · <a href="https://www.verbraucherzentrale.de/wissen/energie/strom-sparen/heizen-und-lueften-so-gehts-richtig-10426">Verbraucherzentrale zu kalten Oberflächen</a>. Geprüft am <time datetime="2026-11-26">26.11.2026</time>. Der Standorttausch und die Beispielwerte sind eine vereinfachte EcoBack-Arbeitshilfe.</p>
</section>'''


def write_page(path, content):
    dest = SITE / (path.lstrip('/') + ('index.html' if path.endswith('/') else ''))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content)


def discovery():
    """Existing owned channels: homepages + relevant category/guide landings.

    Replacing a named block prevents duplicate insertions on scheduled builds.
    No external posting is done by this generator.
    """
    targets = {
        'index.html': 'de', 'en/index.html': 'en',
        'kategorie/luftqualitaet.html': 'de', 'kategorie/energie-sparen.html': 'de',
        'guide/waesche-trocknen-wohnung.html': 'de',
        'guide/luftfeuchtigkeit-senken.html': 'de',
        'en/guide/portable-ac-tilt-and-turn-windows.html': 'en',
    }
    for rel, language in targets.items():
        p = SITE / rel
        if not p.exists():
            raise ValueError(f'Missing distribution surface: {rel}')
        s = p.read_text()
        s = re.sub(r'<!--EB_COUNTRIES-->.*?<!--/EB_COUNTRIES-->\s*', '', s, flags=re.S)
        title = 'Wohnen nach Land' if language == 'de' else 'Home comfort by country'
        desc = 'Feuchtigkeit, Wäsche und Wärme in Deutschland und den Niederlanden; Kühlung und Fensterlösungen in Australien.' if language == 'de' else 'Local buying checklists for humidity, laundry, cooling and window fit.'
        links = ' · '.join(f'<a href="{c["path"]}" lang="{c["lang"]}">{esc(c["country"])}</a>' for c in DATA['countries'])
        block = f'<!--EB_COUNTRIES--><section aria-label="{title}" style="max-width:1080px;margin:28px auto;padding:20px;box-sizing:border-box;border-top:2px solid #1768a6;background:#f0f7fc;color:#172c3d"><h2 style="margin:0 0 8px;font-size:1.35rem">{title}</h2><p>{desc}</p><p style="line-height:2">{links}</p></section><!--/EB_COUNTRIES-->\n'
        # A useful entry point near the start of homepages, after content on guides.
        if rel in ('index.html', 'en/index.html'):
            m = re.search(r'<main\b[^>]*>', s)
            if m:
                s = s[:m.end()] + '\n' + block + s[m.end():]
            else:
                s = s.replace('</header>', '</header>\n' + block, 1)
        elif '</article>' in s:
            s = s.replace('</article>', block + '</article>', 1)
        else:
            s = s.replace('</main>', block + '</main>', 1)
        if '<!--EB_COUNTRIES-->' not in s:
            raise ValueError(f'No insertion point: {rel}')
        p.write_text(s)


def main():
    for c in DATA['countries']:
        write_page(c['path'], shell(c, c, hub_body(c), True))
        write_page(c['guide']['path'], shell(c, c['guide'], guide_body(c)))
    discovery()
    count = sum(len(c['categories']) for c in DATA['countries'])
    print(f'country categories: 3 country hubs, {count} category sections, 3 local guides, 7 discovery surfaces')


if __name__ == '__main__':
    main()
