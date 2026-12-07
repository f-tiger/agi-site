"""The bulk agent document must preserve evidence, not hidden shopping UI."""
import re
import html
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import build_agent_md as AGENT
import build_llmstxt as FULL

SITE = Path(__file__).resolve().parents[1] / 'site'
MEACO = 'https://www.meaco.com/products/meacodry-arete-one-20l-dehumidifier-and-air-purifier'


class ReadableSections(unittest.TestCase):
    def test_selected_direct_and_labelled_headings(self):
        from build_mcp_guides import readable_sections
        entry = {'section': {'id': 'choice'}, 'model_sections': [{'id': 'tips'}]}
        source = ('<section aria-labelledby="title" id="choice"><p>Before</p>'
                  '<h3 id="title">A &amp; <em>B</em></h3></section><h2 id="tips">Tips</h2>'
                  '<section id="other" aria-labelledby="more"><h2 id="more">Other</h2></section>')
        self.assertEqual(readable_sections(source, '### A & B\n## Tips\n## Other', entry),
                         {'choice': '### A & B', 'tips': '## Tips'})

    def test_only_a_unique_visible_direct_label_with_matching_mirror_is_readable(self):
        from build_mcp_guides import readable_sections
        section = '<section id="choice" aria-labelledby="title">'
        heading = '<h3 id="title">Answer</h3>'
        good = section + heading + '</section>'
        cases = [
            (section + '</section>' + heading, '### Answer'),
            (section + '<div>' + heading + '</div></section>', '### Answer'),
            (good.replace('aria-labelledby="title"', 'aria-labelledby="title extra"'), '### Answer'),
            (good.replace('<section', '<div').replace('</section>', '</div>'), '### Answer'),
            ('<template>' + good + '</template>', '### Answer'),
            ('<div aria-hidden="true">' + good + '</div>', '### Answer'),
            (good.replace('<h3 ', '<h3 hidden '), '### Answer'),
            (good + '<i id="choice" hidden></i>', '### Answer'),
            (good + '<i id="title"></i>', '### Answer'),
            (good, '### Different'),
            (good, '## Answer'),
            (good, '### Answer\n### Answer'),
        ]
        for source, markdown in cases:
            with self.subTest(source=source, markdown=markdown):
                self.assertEqual(readable_sections(source, markdown, {'section': {'id': 'choice'}}), {})


class LlmsFull(unittest.TestCase):
    def test_humidity_guides_link_to_the_exact_measurement_and_purchase_decisions(self):
        routes = [
            ('waesche-trocknen-wohnung', 'wie-ein-luftentfeuchter-schneller-trocknet-und-die-wohnung-s',
             'luftentfeuchter-granulat-oder-elektrisch', 'granulat-waesche-entscheidung'),
            ('richtig-lueften-im-winter', 'die-eigene-kalte-stelle-pruefen',
             'luftfeuchtigkeit-richtig-messen', 'kondenswasser-hinter-plissee'),
        ]
        for slug, section, target, anchor in routes:
            with self.subTest(slug=slug):
                page = SITE / 'guide' / (slug + '.html')
                html = page.read_text()
                body = html.split(f'<h2 id="{section}">', 1)[1].split('<h2', 1)[0]
                url = f'/guide/{target}.html#{anchor}'
                self.assertEqual(body.count(f'href="{url}"'), 1)
                self.assertIn(f'https://getecoback.com{url}', page.with_suffix('.md').read_text())
                target_page = (SITE / 'guide' / (target + '.html')).read_text()
                self.assertEqual(target_page.count(f'id="{anchor}"'), 1)

    def test_passive_absorber_guide_preserves_primary_evidence_and_purchase_order(self):
        guide = SITE / 'guide/luftentfeuchter-granulat-oder-elektrisch.html'
        page = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        decision = 'granulat-waesche-entscheidung'
        model = '/guide/waesche-trocknen-wohnung.html#modell-meaco-one-20'
        for document in (page, mirror):
            for evidence in (
                'behalte deinen vorhandenen Ständer', 'IDH 2160541', 'je 450 g',
                '8,5 Liter pro Tag und 216 W bei 20 °C und 60 %',
                'pattex-aero-360-neutral-tabs-nachfllpack/SAP_0201LDP03EZ3.html',
                'eu.meaco.com/products/meacodry-arete-one-20l-luftentfeuchter-luftreiniger',
                model,
            ):
                self.assertIn(evidence, document)
            self.assertNotRegex(document, r'ohne Schimmelrisiko|über 65 %|10–25 Liter pro Tag')
        self.assertEqual(page.count(f'id="{decision}"'), 1)
        search = 'https://www.amazon.de/s?k=luftentfeuchter+granulat&amp;tag=getecoback-21'
        self.assertEqual(page.count('href="' + search + '"'), 1)
        self.assertLess(page.index(f'id="{decision}"'), page.index('href="' + search + '"'))
        self.assertLess(page.index('href="' + model + '"'), page.index('href="' + search + '"'))
        self.assertNotRegex(page, r'<!--EB_(?:MODELS|TOPPICK|STICKY|POPUP|QUICKPICK)-->')
        self.assertNotRegex(mirror, r'amazon\.de/|tag=getecoback-21')

    def test_german_laundry_calculator_anchor_has_a_bounded_readable_answer(self):
        page = SITE / 'waeschetrockner-oder-luftentfeuchter.html'
        html = page.read_text()
        md = page.with_suffix('.md').read_text()
        heading = 'Trocknungskosten pro Ladung vergleichen'
        self.assertIn(f'<h2 id="lc-title">{heading}</h2>', html)
        self.assertEqual(html.count('id="laundry-check"'), 1)
        self.assertIn('<details class="lc-evidence" data-laundry-baseline>', html)
        start = md.index('## ' + heading)
        end = md.index('## Eine Ladung fair vergleichen', start)
        answer = md[start:end]
        for evidence in ('kWh beider vollständigen Durchgänge', 'gewünschte Endtrockenheit',
                         'zwei gleich lange Zeitfenster', 'einmal ohne Wäsche',
                         'Wäscheanteil offen', 'kWh des ganzen Durchgangs',
                         '250 W × 8 h ÷ 1.000 = 2 kWh', 'Raumheizung und Lüftungswärme fehlen',
                         'strom-sparen-im-haushalt-einfache-tipps-10734'):
            self.assertIn(evidence, html)
            self.assertIn(evidence, answer)
        self.assertEqual(md.count('250 W × 8 h ÷ 1.000 = 2 kWh'), 1)
        self.assertNotIn('amazon.de/', answer)
        self.assertNotIn('data-laundry-baseline', (SITE / 'en/guide/dehumidifier-drying-clothes-cost.html').read_text())

    def test_german_laundry_season_has_the_same_exact_worked_example_in_the_mirror(self):
        page = SITE / 'waeschetrockner-oder-luftentfeuchter.html'
        raw = page.read_text()
        mirror = page.with_suffix('.md').read_text()
        part = re.search(r'<section[^>]*id="waesche-saisonwechsel".*?</section>', raw, re.S)[0]
        self.assertIn('data-laundry-season hidden inert', part)
        self.assertIn('href="#waesche-saisonwechsel"', raw)
        for fact in ('60 von 100 Ladungen wechseln, bleiben 40 im Trockner', '49,00 €', '32,20 €',
                     '16,80 € Ersparnis pro Saison', 'sechs volle Saisons', 'Nicht erfasste Heizwärme'):
            self.assertIn(fact, part)
            self.assertEqual(mirror.count(fact), 1)
        self.assertNotIn('data-laundry-season', mirror)
        self.assertNotIn('waesche-saisonwechsel', (SITE / 'en/guide/dehumidifier-drying-clothes-cost.html').read_text())

    def test_german_rental_cooling_faq_and_buying_checks_match_explicit_scope(self):
        import json
        page = SITE / 'guide/klimaanlage-mietwohnung.html'
        html = page.read_text()
        md = page.with_suffix('.md').read_text()
        documents = [json.loads(x) for x in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', html, re.S)]
        [faq] = [doc for doc in documents if doc.get('@type') == 'FAQPage']
        visible = re.findall(r'<p data-rental-faq><strong>(.*?)</strong><br>\s*(.*?)</p>', html, re.S)
        self.assertEqual(visible, [(item['name'],item['acceptedAnswer']['text']) for item in faq['mainEntity']])
        self.assertEqual(len(visible), 4)
        for q,answer in visible:
            self.assertIn(q, md)
            self.assertIn(answer, md)
        for document in (html, md):
            for fact in ('Mietvertrag und Hausordnung', 'sicheren Außenplatz', 'Warte mit der Bestellung',
                         '4048164116478', 'Fenstereinbausatz als optional', 'V ZR 162/25',
                         'www.bundesgerichtshof.de/SharedDocs/Pressemitteilungen/DE/2026/2026130.html',
                         'midea.com/de/klimatisieren-heizen/portasplit/installation',
                         'comfee-MPPH-09CRN7-User-Manual-DE-FR-EN-ES-IT-NL.pdf#page=19'):
                self.assertIn(fact,document)
            self.assertNotRegex(document, r'~(?:700|230) €|35–42 dB|Alles rückstandslos Entfernbare geht ohne|Mobil ohne Bohren geht ohne Erlaubnis')
        for anchor,merchant in (
            ('mietwohnung-portasplit','https://www.amazon.de/s?k=Midea+PortaSplit&amp;tag=getecoback-21'),
            ('mietwohnung-comfee','https://www.amazon.de/dp/B07KJYD1ZP?tag=getecoback-21'),
        ):
            card = re.search(r'<section class="cta-box" aria-labelledby="'+anchor+r'">.*?</section>',html,re.S)[0]
            self.assertEqual(re.findall(r'href="(https://www.amazon.de/[^"]+)"',card),[merchant])
        self.assertNotRegex(md, r'amazon\.de/|getecoback-21')

    def test_levoit_offer_keeps_included_filter_and_room_volume_visible_in_generated_guide(self):
        page = SITE / 'guide/luftreiniger-ratgeber.html'
        raw = page.read_text()
        mirror = page.with_suffix('.md').read_text()
        documents = [json.loads(doc) for doc in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)]
        [faq] = [entry for doc in documents for entry in doc.get('@graph',[doc]) if entry['@type']=='FAQPage']
        visible = re.findall(r'<p data-purifier-faq><strong>(.*?)</strong><br>(.*?)</p>', raw, re.S)
        self.assertEqual(len(visible), 4)
        self.assertEqual(visible, [(item['name'], item['acceptedAnswer']['text']) for item in faq['mainEntity']])
        for question, answer in visible:
            self.assertIn(question, mirror)
            self.assertIn(answer, mirror)
        for document in (raw, mirror):
            for phrase in ('20 m² × 2,5 m = 50 m³', '2 Filterluftwechsel', '250 m³/h', '300 m³/h',
                           '0810043373814', '0817915026878', 'vorinstallierter Standardfilter',
                           'ersatzfilter.html#levoit-core-300s', 'core300-with-ersatzfilter',
                           'indoor-air-quality-iaq/guide-air-cleaners-home'):
                self.assertIn(phrase, document)
            self.assertNotRegex(document, r'Bestseller|hunderttausend|Fünffachen deiner Raumfläche')
        self.assertNotRegex(raw, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|PROFILE|QUICKPICK|EXPLAINER|RADAR|USMARKET)-->')
        links = re.findall(r'href="(https://www.amazon.[^"]+)"', raw)
        catalog = json.loads((SITE.parent / 'data/product-catalog.json').read_text())['products']
        levoit = next(p for p in catalog if p['id'] == 'levoit-core-300s')
        expected_levoit = (f"https://www.amazon.de/dp/{levoit['asin']}?tag=getecoback-21"
                           if levoit.get('asin')
                           else 'https://www.amazon.de/s?k=Levoit+Core+300S+Luftreiniger&amp;tag=getecoback-21')
        self.assertEqual(links, [
            expected_levoit,
            'https://www.amazon.de/s?k=Philips+Series+2000+AC2887&amp;tag=getecoback-21',
        ])
        self.assertLess(raw.index('href="/ersatzfilter.html#levoit-core-300s"'),raw.index(links[0]))
        self.assertLess(raw.index('<!--EB_FILTER_CARE_DE-->'),raw.index('<!--EB_FILTER_FINDER_ENTRY-->'))
        self.assertNotRegex(mirror,r'amazon\.de/|getecoback-21')

    def test_air_device_choice_checks_cause_and_variant_before_the_one_product_cta(self):
        page = SITE / 'guide/luftentfeuchter-oder-luftreiniger.html'
        raw = page.read_text()
        mirror = page.with_suffix('.md').read_text()
        [graph] = [json.loads(doc)['@graph'] for doc in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)]
        [faq] = [node for node in graph if node['@type']=='FAQPage']
        visible = re.findall(r'<p data-air-device-faq><strong>(.*?)</strong><br>(.*?)</p>', raw, re.S)
        self.assertEqual(len(visible), 3)
        self.assertEqual(visible, [(item['name'], item['acceptedAnswer']['text']) for item in faq['mainEntity']])
        for question, answer in visible:
            self.assertIn(question, mirror)
            self.assertIn(answer, mirror)
        for document in (raw, mirror):
            for phrase in ('Warte mit dem Gerätekauf', 'Feuchtequelle', '10000651', '4048164103010',
                           '30 °C und 80 %', '10 °C und 60 %', 'comfee-MDDF-20DEN7-Datenblatt.pdf',
                           'was-tun-bei-schimmel-in-meiner-wohnung', 'produkte.html#produkt-bosch-air-4000'):
                self.assertIn(phrase, document)
        self.assertNotRegex(raw, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|PROFILE|QUICKPICK|EXPLAINER|RADAR|USMARKET)-->')
        links = re.findall(r'href="(https://www.amazon.[^"]+)"', raw)
        self.assertEqual(links, ['https://www.amazon.de/dp/B07KJX6RDK?tag=getecoback-21'])
        self.assertLess(raw.index('Warte mit dem Gerätekauf'), raw.index(links[0]))
        self.assertNotRegex(mirror, r'amazon\.de/|getecoback-21')

    def test_split_installation_checks_precede_affiliate_links_in_generated_guide(self):
        page = SITE / 'guide/split-klimaanlage-ohne-kernbohrung.html'
        raw = page.read_text()
        mirror = page.with_suffix('.md').read_text()
        [document] = re.findall(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
        graph = json.loads(document)['@graph']
        [faq] = [item for item in graph if item['@type'] == 'FAQPage']
        visible = re.findall(r'<p data-split-faq><strong>(.*?)</strong><br>(.*?)</p>', raw, re.S)
        self.assertEqual(len(visible), 4)
        self.assertEqual(visible, [(item['name'], item['acceptedAnswer']['text']) for item in faq['mainEntity']])
        for question, answer in visible:
            self.assertIn(question, mirror)
            self.assertIn(answer, mirror)
        for version in (raw, mirror):
            for phrase in ('4048164116478', '2 m lang', 'V ZR 162/25', '§ 15 Absatz 3',
                           'eur-lex.europa.eu/eli/reg/2024/573/oj/deu',
                           'gesetze-im-internet.de/chemklimaschutzv_2026/BJNR0640B0026.html',
                           'midea.com/de/klimatisieren-heizen/portasplit/produktinfos.portasplit',
                           'Fehlt beides, warte mit dem Kauf.'):
                self.assertIn(phrase, version)
            self.assertNotRegex(version, r'genehmigungsfrei|ohne Genehmigung|Kein Bohren, kein Techniker|450 €')
        self.assertNotRegex(raw, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|PROFILE|QUICKPICK|EXPLAINER|RADAR|CLIMATE)-->')
        first_cta = raw.index('href="https://www.amazon.de/')
        self.assertLess(raw.index('id="mietwohnung-und-weg-was-erlaubt-ist"'), first_cta)
        self.assertEqual(re.findall(r'href="(https://www.amazon.de/[^"]+)"', raw), [
            'https://www.amazon.de/s?k=split+klimaanlage+ohne+installation&amp;tag=getecoback-21',
            'https://www.amazon.de/s?k=midea+portasplit&amp;tag=getecoback-21',
        ])
        self.assertNotRegex(mirror, r'amazon\.de/|getecoback-21')

    def test_cooling_discount_reference_is_static_and_matches_the_mirror(self):
        page = SITE / 'guide/klimaanlage-wann-kaufen.html'
        source = page.read_text()
        mirror = page.with_suffix('.md').read_text()
        identifier = 'angebot-30-tage-preis'
        section = re.search(r'<section aria-labelledby="'+identifier+r'">.*?</section>', source, re.S)[0]
        self.assertEqual(source.count('id="'+identifier+'"'), 1)
        self.assertIn('href="#'+identifier+'"', source)
        for fact in ('derselbe Händler in den 30 Tagen', '419 €', '429 €', '469 €',
                     'gesetze-im-internet.de/pangv_2022/__11.html',
                     'midea-portasplit-kaufen.html#portasplit-original-angebot',
                     'midea-portasplit-ausverkauft-alternativen.html#option-3-monoblock',
                     '#kaufzeitpunkt-rechner'):
            for document in (section, mirror):
                self.assertIn(fact, document)
        self.assertNotRegex(section+mirror, r'amazon\.de/|tag=getecoback-21')

    def test_cooling_offer_calculation_has_a_static_owned_example(self):
        page = SITE / 'guide/klimaanlage-wann-kaufen.html'
        source = page.read_text()
        mirror = page.with_suffix('.md').read_text()
        section = re.search(r'<section id="kaufzeitpunkt-rechner".*?</section>', source, re.S)[0]
        self.assertIn('href="#kaufzeitpunkt-rechner"', source)
        self.assertIn('data-offer-form hidden', section)
        for phrase in ('Zeitpuffer = Tage bis zum Einsatz', '380 € Gesamtpreis', 'fehlt trotzdem 1 Tag',
                       'Ohne bestätigte Lieferfrist bleibt der Zeitpuffer offen'):
            for document in (section, mirror):
                self.assertIn(phrase, document)
        self.assertNotRegex(source, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|SIZER)-->')
        self.assertNotRegex(mirror, r'https?://[^\s]*amazon\.|tag=getecoback-21')

    def test_machine_discovery_links_to_the_two_exact_mcp_registry_entries(self):
        registry = 'https://registry.modelcontextprotocol.io/v0.1/servers/'
        hosted = registry + 'io.github.f-tiger%2Fhvac-btu-heat-klimaanlage/versions/latest'
        local = registry + 'io.github.f-tiger%2Fecoback-local-tools/versions/latest'
        index = (SITE / 'llms.txt').read_text()
        self.assertEqual(index.count(hosted), 1)
        self.assertEqual(index.count(local), 1)
        self.assertLess(index.index(hosted), index.index('Lokales EcoBack-MCPB'))
        self.assertIn('https://getecoback.com/mcp/v1?profile=compact', index)
        manifest = json.loads((SITE / '.well-known/mcp.json').read_text())
        service = manifest['mcpServers']['getecoback-raumklima']
        self.assertEqual(service['url'], 'https://getecoback.com/mcp/v1')
        self.assertEqual(service['transport'], 'streamable-http')
        self.assertIn(hosted, service['description'])
        for page in ('mcp', 'for-agents'):
            mirror = (SITE / (page + '.md')).read_text()
            self.assertIn('](' + hosted + ')', mirror)
            self.assertIn('](' + local + ')', mirror)

    def test_offline_setup_uses_the_reviewed_release_entry_and_real_first_example(self):
        setup = 'https://github.com/f-tiger/getecoback-mcp#connect'
        registry = ('https://registry.modelcontextprotocol.io/v0.1/servers/'
                    'io.github.f-tiger%2Fecoback-local-tools/versions/latest')
        example = 'node src/find-tools.mjs --example fenster_oberflaeche_taucheck'
        guide = '/guide/fenster-beschlagen-innen.html#fenstersauger-gegen-kondenswasser'
        for page, aid in [('mcp','offline-installation'), ('for-agents','local-mcpb')]:
            with self.subTest(page=page):
                source = (SITE / (page + '.html')).read_text()
                mirror = (SITE / (page + '.md')).read_text()
                section = re.search(rf'<section[^>]*aria-labelledby="{aid}".*?</section>', source, re.S)
                self.assertIsNotNone(section)
                self.assertEqual(source.count(f'id="{aid}"'), 1)
                self.assertEqual(re.findall(r'<a href="([^"]+)" data-eco-mcpb-setup-open>', section[0]), [setup])
                self.assertTrue(re.search(r'</h[23]>\s*<p><a href="'+re.escape(setup), section[0]))
                self.assertIn(html.escape(registry), section[0])
                self.assertIn('](' + setup + ')', mirror)
                self.assertIn('](' + registry + ')', mirror)
                self.assertNotRegex(section[0], r'/releases/download/|[?&](?:utm_source|tag)=')
                if page == 'mcp':
                    self.assertEqual(source.count('id="offline-erster-check"'), 1)
                    for phrase in (example, 'rund 12 °C', 'die drei Messwerte vom selben Zeitpunkt',
                                   'ecoback_werkzeug_finden', guide):
                        self.assertIn(phrase, section[0])
                        self.assertIn(phrase, mirror)
                else:
                    self.assertIn('href="/mcp.html#offline-erster-check"', section[0])
                    self.assertIn('https://getecoback.com/mcp.html#offline-erster-check', mirror)

    def test_indoor_condensation_guide_answers_before_merchant_choices(self):
        route = '/guide/fenster-beschlagen-innen.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        aid = 'fenstersauger-gegen-kondenswasser'
        section = re.search(rf'<section id="{aid}".*?</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count(f'id="{aid}"'), 1)
        for phrase in ('Prüfe zuerst, auf welcher Seite das Wasser sitzt.', 'sauberen Tuch ab',
                       'fenster-beschlagen-aussen.html', 'unauffälligen Messwert in der Raummitte',
                       'Drei Messwerte vom selben Zeitpunkt', '20 °C und 60 %', '±1 °C',
                       'Zwei Raumwerte genügen, um den Taupunkt zu berechnen', 'rund 9,3 °C',
                       'wiederholt nassen Wänden', 'www.adac.de/rund-ums-haus/wohnen/haushalt/kondenswasser-am-fenster/',
                       'www.umweltbundesamt.de/themen/gesundheit/umwelteinfluesse-auf-den-menschen/schimmel/'):
            for document in (section[0], mirror):
                self.assertIn(phrase, document)
        self.assertLess(section[0].index('Drei Messwerte'), section[0].index('data-window-width-open'))
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)"', section[0])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#{aid}'],
            'title': ['Kondenswasser am Innenfenster: abwischen und mit drei Messwerten prüfen'],
        })
        self.assertNotRegex(mirror, r'reddit\.com/submit|https?://[^\s")]*amazon\.')

    def test_window_condensation_keeps_the_static_lookup_and_measuring_sources(self):
        guide = SITE / 'guide/fenster-beschlagen-innen.html'
        source = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        for document in (source, mirror):
            for phrase in ('Fehlt ein verlässlicher Scheibenwert?', 'Verwende die Raumtemperatur nicht als Ersatz.',
                           'Taupunkt ohne Rechner nachschlagen', 'für genau diese Raumwerte',
                           'Innerhalb von ±1 °C erneut messen.', 'liegt damit 1,6 °C darüber',
                           'Übernimm keinen Nachbarwert als Ersatz.', '/mcp.html#offline-erster-check',
                           'https://www.bosch-diy.com/storage/diy/zip-manuals/ptd-1-100033618-zip-359451/de-DE/2210275595.html',
                           'https://dostmann-electronic.de/download/699-5020-0485_Manual.pdf'):
                self.assertIn(phrase, document)
        for row in ('| Raum | 40 % | 50 % | 60 % |', '| 18 °C | 4,2 | 7,4 | 10,1 |',
                    '| 20 °C | 6,0 | 9,3 | 12,0 |', '| 22 °C | 7,8 | 11,1 | 13,9 |'):
            self.assertIn(row, mirror)
        for source_label in ('Bosch zur Materialeinstellung', 'Dostmann zum Messfleck'):
            self.assertIn('[' + source_label + '](https://', mirror)

    def test_window_closure_final_guide_keeps_police_and_manufacturer_conditions(self):
        route = '/guide/klimaanlage-fenster-einbruchschutz.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        section = re.search(r'<section id="fenster-verschluss-pruefen".*?</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="fenster-verschluss-pruefen"'), 1)
        for phrase in ('möglichst weit', 'seine normale Verriegelung', 'den Kauf zurückstellen',
                       'PortaSplit-Gebrauchsanweisung-DE.pdf',
                       'transkript-portasplit-fensterabdichtung1',
                       'https://www.k-einbruch.de/sicherheitstipps/verhaltenstipps',
                       '/guide/midea-portasplit-kaufen.html'):
            self.assertIn(phrase, section[0])
            self.assertIn(phrase, mirror)
        for document in (page, mirror):
            self.assertIn('Ein gekipptes Fenster gilt als offen.', document)
            self.assertIn('bevor du einschläfst oder die Wohnung verlässt', document)
            self.assertNotRegex(document, r'normal verriegelbar|FKS208|FO400|https?://[^\s")]*amazon\.')
        self.assertNotRegex(page, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|QUICKPICK|SIZER|USTOP|USMARKET)-->')
        self.assertNotIn('reddit.com/submit', mirror)
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)"', section[0])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#fenster-verschluss-pruefen'],
            'title': ['Klimaanlage am Fenster: Lässt sich das Fenster wirklich verriegeln?'],
        })
        adjacent = (SITE / 'guide/klimaanlage-kippfenster.html').read_text()
        self.assertIsNotNone(re.search(
            rf'<a href="{re.escape(route)}"[^>]*>Fensterstellung beim Klimabetrieb prüfen', adjacent))

    def test_room40_final_guide_keeps_measured_volume_and_installation_before_shopping(self):
        route = '/guide/klimaanlage-40-qm.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        self.assertEqual(page.count('id="portasplit-40-qm"'), 1)
        section = re.search(r'<section class="rec" id="portasplit-40-qm".*?</section>', page, re.S)[0]
        for text in ('100 m³', '112 m³', '2,625 m Höhe', '42 m² / 105 m³', '4048164116478',
                     '3,5 kW Kühlleistung', '2 m lang und kann nicht verlängert werden',
                     'den Kauf zurückstellen', '/guide/midea-portasplit-kaufen.html',
                     'www.midea.com/de/klimatisieren-heizen/portasplit', 'PortaSplit-Gebrauchsanweisung-DE.pdf'):
            self.assertIn(text, section)
            self.assertIn(text, mirror)
        link = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)"', section)[1]
        self.assertEqual(parse_qs(urlsplit(html.unescape(link)).query), {
            'url': [f'https://getecoback.com{route}#portasplit-40-qm'],
            'title': ['PortaSplit für 40 m²: Raumhöhe und Außenplatz vor dem Kauf prüfen'],
        })
        self.assertNotRegex(page, r'Richtig dimensioniert|14\.000\+|Quick-Connect|<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|QUICKPICK|USMARKET)-->')
        self.assertNotRegex(mirror, r'reddit\.com/submit|https?://[^\s")]*amazon\.')
        faq, = [x for x in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
                if '"@type":"FAQPage"' in x]
        questions = [entry for item in json.loads(faq).get('@graph', [json.loads(faq)])
                     if item.get('@type') == 'FAQPage' for entry in item['mainEntity']]
        self.assertEqual(len(questions), 4)
        for item in questions:
            self.assertIn('<strong>' + item['name'] + '</strong><br>' + item['acceptedAnswer']['text'], page)

    def test_room50_final_page_keeps_original_portasplit_conditions_and_share(self):
        route = '/guide/klimaanlage-50-qm.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        section = re.search(r'<section class="rec" id="portasplit-50-qm".*?</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="portasplit-50-qm"'), 1)
        for phrase in ('42 m² / 105 m³', '3,5 kW Kälteleistung', '12.000 BTU/h',
                       'laut Anleitung 2 m lang', 'den Kauf zurückstellen',
                       'https://www.midea.com/de/klimatisieren-heizen/portasplit',
                       'PortaSplit-Gebrauchsanweisung-DE.pdf',
                       '/guide/midea-portasplit-kaufen.html'):
            self.assertIn(phrase, section[0])
            self.assertIn(phrase, mirror)
        self.assertIn('125 m³', page)
        self.assertIn('125 m³', mirror)
        self.assertNotIn('bis ×2', page)
        self.assertNotIn('16.000+', page)
        self.assertNotRegex(page, r'href="https?://(?:www\.)?amazon\.')
        self.assertNotRegex(page, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|SIZER)-->')
        self.assertNotIn('reddit.com/submit', mirror)
        link = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)"', section[0])
        self.assertIsNotNone(link)
        self.assertEqual(parse_qs(urlsplit(html.unescape(link[1])).query), {
            'url': [f'https://getecoback.com{route}#portasplit-50-qm'],
            'title': ['Midea PortaSplit für 50 m²: Kühlbedarf und Aufstellung prüfen'],
        })

    def test_heated_rack_final_page_offers_measurement_and_conditioned_model_comparison(self):
        route = 'guide/beheizter-waeschestaender'
        comparison = '/guide/waesche-trocknen-wohnung.html'
        anchor = '#wie-ein-luftentfeuchter-schneller-trocknet-und-die-wohnung-s'
        page = (SITE / (route + '.html')).read_text()
        mirror = (SITE / (route + '.md')).read_text()
        self.assertEqual(page.count('id="feuchte-beim-waeschetrocknen-entscheiden"'), 1)
        self.assertNotRegex(page, r'luftentfeuchter\+w%C3%A4schetrocknen|sonst landet es an Fenster und Wand')
        self.assertNotIn('<!--EB_QUICKPICK-->', page)
        self.assertIn(f'href="{comparison}{anchor}"', page)
        self.assertIn(f'https://getecoback.com{comparison}{anchor}', mirror)
        self.assertIn(f'id="{anchor[1:]}"', (SITE / comparison.lstrip('/')).read_text())
        self.assertIn('Den vorhandenen Ständer weiterverwenden', mirror)
        self.assertNotRegex(mirror, r'https?://[^\s)]*(?:amazon\.|amzn\.)|[?&]tag=')

    def test_bosch_eco_load_keeps_exact_conditions_sources_and_clean_share(self):
        route = '/waeschetrockner-oder-luftentfeuchter.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        mirror = guide.with_suffix('.md').read_text()
        section = re.search(r'<section id="trockner-teilbeladung".*?</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="trockner-teilbeladung"'), 1)
        for phrase in ('Bosch WQG241031', '1.000 U/min', '60 % Anfangsfeuchte',
                       '0 % Endfeuchte', '1,93 kWh in 3:50 h', '1,08 kWh in 2:12 h',
                       '2,16 kWh', '128 kWh je 100 Trocknungen', '1,28 kWh pro Normzyklus',
                       'https://media3.bsh-group.com/Documents/9001984619_B.pdf',
                       'energylabel/de-DE/WQG241031.pdf', 'vollständige E-Nr.'):
            self.assertIn(phrase, section[0])
            self.assertIn(phrase, mirror)
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)"', section[0])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#trockner-teilbeladung'],
            'title': ['Bosch WQG241031: Was kostet eine halbe Eco-Ladung?'],
        })
        self.assertNotIn('reddit.com/submit', mirror)
        self.assertNotRegex(mirror, r'https?://[^\s)]*(?:amazon\.|amzn\.)|[?&]tag=')

    def test_root_mcp_citations_keep_static_evidence_and_safe_sources(self):
        evidence = {
            'strommess-protokoll': ['0,6 kWh pro Tag', '219 kWh und 76,65 €',
                                   'betriebstage', 'Keine Arbeiten an offenen Leitungen',
                                   '20 Stunden für einen Schritt und 60 Stunden für drei',
                                   '0,64 W bei geöffnetem Relais', '1,64 W als Maximalwert',
                                   'unter etwa 2 W', 'energiesparpaket-in-bibliotheken'],
            'geraete-austausch-rechner': ['7,14 Jahre', 'Behalten 700 €', 'positive jährliche Stromersparnis',
                                         '0,350 € für die Maschine', '0,309 € von Hand', '22,6 Litern Handspülwasser',
                                         'https://www.umweltbundesamt.de/umwelttipps-fuer-den-alltag/geschirrspueler-im-eco-programm-wasser-strom-sparen',
                                         'https://energy-efficient-products.ec.europa.eu/product-list/dishwashers_en'],
            'familienwerkstatt': ['Keine allgemeine Treppenfreigabe.', 'Begrenzungsdraht-Installation',
                                  'https://www.husqvarna.com/us/support/how-to-create-a-passage-in-an-automower-boundary-wire-installation-ka-01710/',
                                  'https://help.prusa3d.com/filament-material-guide', 'kein geprüftes Ersatzteil'],
            'daten': ['CC BY 4.0', 'https://getecoback.com/sizing-data.json',
                      'Die Grundfläche allein bestimmt keine passende Kapazität'],
            'wie-wir-empfehlen': ['öffentlich verfügbare Quellen', 'Fehlt eine zuverlässige Zuordnung',
                                   'Ergebnisse hängen von den Eingaben'],
        }
        for slug, phrases in evidence.items():
            with self.subTest(slug=slug):
                source = SITE / (slug + '.html')
                mirror = source.with_suffix('.md').read_text()
                self.assertIn(f'Canonical (HTML, zitierfähig): https://getecoback.com/{slug}.html', mirror)
                self.assertIn(f'rel="alternate" type="text/markdown" href="https://getecoback.com/{slug}.md"',
                              source.read_text())
                for phrase in phrases:
                    self.assertIn(phrase.lower(), mirror.lower())
                self.assertNotRegex(mirror, r'https?://[^\s)]*(?:amazon\.|amzn\.)|[?&]tag=|<form|<script|fw-result')
                if slug == 'familienwerkstatt':
                    self.assertNotIn('Meine Checkliste herunterladen', mirror)
                    self.assertEqual(mirror.count('Keine allgemeine Treppenfreigabe.'), 1)

    def test_n90_guide_and_mirror_keep_acoustic_quantities_and_evidence(self):
        guide = SITE / 'guide/delonghi-pac-n90-test.html'
        html = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        for content in (html, md):
            self.assertIn('50–52 dB(A) Schalldruck', content)
            self.assertIn('64 dB(A) Schallleistung', content)
            self.assertIn('8004399512351', content)
            self.assertIn('https://www.delonghi.com/de-de/s/PACN90ECOSILENT', content)
            self.assertIn('datasheet_delonghi_PAC%20N90ECO.pdf', content)
            self.assertNotRegex(content, r'50-dB-Schlafgrenze|Silent-Modus unter 50 dB|Leisester Monoblock im Stiftung')
        self.assertIn('https://www.amazon.de/dp/B07NC5CP6F?tag=getecoback-21', html)
        self.assertNotIn('amazon.de/', md)

    def test_n90_energy_label_links_to_the_existing_model_check_and_offer(self):
        route = '/guide/delonghi-pac-n90-test.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        section = page.split('id="n90-energielabel"', 1)[1].split('<h2', 1)[0]
        mirror = md.split('## Was kostet eine Stunde Kühlen mit dem PAC N90 ECO Silent?', 1)[1].split('\n## ', 1)[0]
        self.assertEqual(page.count('id="n90-angebot"'), 1)
        self.assertEqual(section.count('href="#n90-angebot"'), 1)
        self.assertIn('href="#testlage"', section)
        self.assertIn('https://getecoback.com' + route + '#n90-angebot', mirror)
        self.assertIn('https://getecoback.com' + route + '#testlage', mirror)
        for surface in (section, mirror):
            self.assertIn('8004399512351', surface)
            self.assertIn('Abluft sicher nach draußen führen', surface)
            self.assertIn('Fehlt die EAN im Angebot', surface)
            self.assertNotIn('amazon.de/', surface)

    def test_n90_portasplit_noise_comparison_keeps_metrics_and_sources(self):
        route = '/guide/delonghi-pac-n90-test.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        section = re.search(r'<section class="n90-noise-comparison" aria-labelledby="lautstaerke">(.*?)</section>',
                            page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="lautstaerke"'), 1)
        for phrase in ('kein Unterschied von 25 dB am Bett', 'Silent-Modus innen 39 dB(A)',
                       '1 m Abstand und 1 m Höhe', 'Schallleistung', '59 dB innen', '64 dB',
                       'Sonepar Österreich', 'ohne Angabe eines Messabstands', 'Fiche-1917520-de.pdf'):
            self.assertIn(phrase, section[1])
            self.assertIn(phrase, md)
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)" rel="noreferrer"', section[1])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#lautstaerke'],
            'title': ['Midea PortaSplit 39 dB(A) und PAC N90 64 dB: Was ist vergleichbar?'],
        })
        self.assertNotIn('reddit.com/submit', md)

    def test_n90_offer_identity_has_a_static_answer_and_clean_share(self):
        guide = SITE / 'guide/delonghi-pac-n90-test.html'
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        section = re.search(r'<section class="n90-identity" aria-labelledby="testlage">(.*?)</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="testlage"'), 1)
        for phrase in ('8004399512351', 'Beides stimmt überein', 'EAN fehlt oder „PAC N90“ steht allein',
                       'EAN oder Modell weicht ab', 'Warte mit der Bestellung', 'Sonepar Österreich'):
            self.assertIn(phrase, section[1])
            self.assertIn(phrase, md)
        self.assertIn('href="#n90-angebot"', section[1])
        self.assertIn('<div class="cta-box" id="n90-angebot">', page)
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^\"]+)" rel="noreferrer"', section[1])
        self.assertIsNotNone(share)
        query = parse_qs(urlsplit(html.unescape(share[1])).query)
        self.assertEqual(query, {
            'url': ['https://getecoback.com/guide/delonghi-pac-n90-test.html#testlage'],
            'title': ['De’Longhi PAC N90 ECO Silent: Welche EAN passt?'],
        })
        self.assertNotIn('reddit.com/submit', md)

    def test_exact_german_cooling_guides_show_the_matched_destination_after_model_evidence(self):
        paths = [
            ('delonghi-pac-n90-test', 'n90-angebot', '8004399512351',
             'https://www.delonghi.com/de-de/s/PACN90ECOSILENT',
             'https://www.amazon.de/dp/B07NC5CP6F?tag=getecoback-21'),
            ('comfee-mpph-09crn7-test', 'comfee-angebot', '4048164103065',
             'https://www.feelcomfee.com/content/dam/comfee-aem/de/produkte/klimatisieren-heizen/mpph-09crn7/comfee-MPPH-09CRN7-Datenblatt.pdf#page=2',
             'https://www.amazon.de/dp/B07KJYD1ZP?tag=getecoback-21'),
            ('pinguino-pac-ex105-test', 'ex105-angebot', 'PACEX105A+++',
             'https://www.delonghi.com/de-de/s/PACEX105A%2B%2B%2B',
             'https://www.amazon.de/s?k=De%27Longhi+Pinguino+PAC+EX105&tag=getecoback-21'),
        ]
        for slug, target, model, source, merchant in paths:
            with self.subTest(slug=slug):
                file=SITE / 'guide' / (slug + '.html')
                page=file.read_text()
                mirror=file.with_suffix('.md').read_text()
                first=re.search(r'href="(https://www[.]amazon[.]de/[^"]+)"', page)
                self.assertIsNotNone(first)
                self.assertEqual(html.unescape(first[1]), merchant)
                destinations = re.findall(r'<a\b[^>]+\bhref="([^"]+)"', page)
                self.assertEqual([html.unescape(url) for url in destinations].count(merchant), 1)
                self.assertLess(page.index(f'id="{target}"'), first.start())
                self.assertLess(page.index(source), first.start())
                self.assertLess(first.end(), page.index('id="alternativen"'))
                self.assertNotRegex(page, r'<!--EB_(?:MODELS|TOPPICK|POPUP|STICKY|QUICKPICK|SIZER|USMARKET)-->')
                self.assertRegex(page.lower(), r'warte mit der bestellung|verschiebe den kauf')
                self.assertIn(model, mirror)
                self.assertIn(source, mirror)
                self.assertNotIn('amazon.de/', mirror)
                self.assertNotIn('zuletzt ohne Neuangebot', page)

    def test_portasplit_original_has_one_exact_german_offer_per_guide(self):
        buying = SITE / 'guide' / 'midea-portasplit-kaufen.html'
        alternatives = SITE / 'guide' / 'midea-portasplit-ausverkauft-alternativen.html'
        known = json.loads((SITE.parent / 'data' / 'mcp-portasplit-entry.json').read_text())['product_url']
        for guide in (buying, alternatives):
            with self.subTest(guide=guide.name):
                page = guide.read_text()
                markdown = guide.with_suffix('.md').read_text()
                self.assertEqual(page.count('href="' + known + '"'), 1)
                self.assertNotRegex(page, re.compile(r'amazon\.de/s\?k=midea\+portasplit(?:&|%26)', re.I))
                self.assertIn('4048164116478', markdown)
                self.assertNotRegex(markdown, r'https?://[^\s")]*amazon\.|getecoback-21')
        page = buying.read_text()
        self.assertNotRegex(page, r'<!--EB_(?:TOPPICK|MODELS|POPUP|STICKY|QUICKPICK|SIZER|EXPLAINER)-->')
        self.assertEqual(page.count('id="portasplit-original-angebot"'), 1)
        first_merchant = re.search(r'href="(https://www\.amazon\.de/[^"]+)"', page)
        self.assertIsNotNone(first_merchant)
        self.assertEqual(first_merchant[1], known)
        markdown = buying.with_suffix('.md').read_text()
        for detail in ('4048164122424', '4048164122301', '4048164118687',
                       'kläre sie vor der Bestellung', 'PortaSplit-UM-universal-bracket.pdf',
                       'https://www.midea.com/de/klimatisieren-heizen/portasplit'):
            self.assertIn(detail, markdown)
        self.assertIn('href="/guide/midea-portasplit-kaufen.html#portasplit-original-angebot"', alternatives.read_text())

    def test_portasplit_window_fit_keeps_original_manual_and_cautious_decision(self):
        route = '/guide/midea-portasplit-ausverkauft-alternativen.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        section = re.search(r'<section class="portasplit-window-fit" id="fensterfalz"[^>]*>(.*?)</section>',
                            page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="fensterfalz"'), 1)
        self.assertEqual(page.count('id="kaufpruefung"'), 1)
        self.assertIn('class="portasplit-fit-jump" href="#fensterfalz"', page)
        for phrase in ('60 mm Falzbreite liegen außerhalb', '4048164116478', '45 mm Falzbreite', '20 mm Falzhöhe',
                       'Klemmstelle, Dichtung oder genaue Modellvariante unklar', 'Tragfähigkeit',
                       'Seite 15', '/portasplit/PortaSplit-Gebrauchsanweisung-DE.pdf'):
            self.assertIn(phrase, section[1])
            self.assertIn(phrase, md)
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)" rel="noreferrer"', section[1])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#fensterfalz'],
            'title': ['Passt die Midea PortaSplit an einen 60-mm-Fensterfalz?'],
        })
        self.assertNotIn('reddit.com/submit', md)

    def test_trotec_test_point_separates_rating_range_and_supplier_data(self):
        route = '/guide/trotec-luftentfeuchter-test.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        section = re.search(r'<section class="ttk75-pruefpunkt tldr" aria-labelledby="ttk75-pruefpunkt">(.*?)</section>',
                            page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="ttk75-pruefpunkt"'), 1)
        for phrase in ('10 °C und 60 %', 'keine Literleistung', '20 l/24 h bei 30 °C und 80 %',
                       'maximal 21 l/24 h', '5 bis 32 °C', '30 bis 90 %', '6,4 l/24 h bei 20 °C und 60 %',
                       'Das ist eine Händlerangabe', 'Originalbetriebsanleitung TTK 75 ECO',
                       '/TRT-BA-TTK75ECO-TC-010-DE.pdf',
                       'https://www.baushop-express.com/trotec-kondensationsentfeuchter-ttk-eco.html'):
            self.assertIn(phrase, section[1])
            self.assertIn(phrase, md)
        for artifact in (page, md):
            self.assertNotRegex(artifact, r'440\s*W|Arbeitstier|Vergleichssieger|165–190|nur halb so hoch')
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)" rel="noreferrer"', section[1])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#ttk75-pruefpunkt'],
            'title': ['Trotec TTK 75 ECO bei 10 °C im Keller: Was sagt das Datenblatt?'],
        })
        self.assertNotIn('reddit.com/submit', md)

    def test_trotec_hepa_generation_holds_for_contradictory_manufacturer_dates(self):
        route = '/guide/trotec-luftentfeuchter-test.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        heading = 'Trotec TTK 70 HEPA: Welcher Ersatzfilter passt?'
        section = re.search(r'<section[^>]* id="ttk70-hepa-filter"[^>]*>(.*?)</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="ttk70-hepa-filter"'), 1)
        self.assertIn('href="#ttk70-hepa-filter">Ersatzfilter für die genaue Gerätevariante prüfen</a>', page)
        mirror = re.search(r'## ' + re.escape(heading) + r'.*?(?=\n## )', md, re.S)
        self.assertIsNotNone(mirror)
        for fact in ('vor Dezember 2023', '7710000024', '7710000077', '7710000080', 'im Titel „ab“ Dezember 2023',
                     'in der Merkmalliste aber „bis“', 'Warte mit dem Kauf', 'Typenschild',
                     'hepa-filter-fuer-ttk-70-hepa.html', 'hepa-filter-fuer-ttk-70-hepa-plus-ab-bj-12-23.html',
                     'luftfilter-fuer-ttk-70-hepa-plus-ab-bj-12-23.html'):
            self.assertIn(fact, section[1])
            self.assertIn(fact, mirror[0])
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)" rel="noreferrer"', section[1])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#ttk70-hepa-filter'],
            'title': [heading],
        })
        self.assertNotRegex(mirror[0], r'reddit[.]com/submit|[?&]tag=')

    def test_tesamoll_static_overlap_keeps_sources_and_clean_share(self):
        route = '/guide/fenster-zugluft-mietwohnung.html'
        guide = SITE / route.lstrip('/')
        page = guide.read_text()
        md = guide.with_suffix('.md').read_text()
        section = re.search(r'<section class="tesamoll-profile"[^>]*>(.*?)</section>', page, re.S)
        self.assertIsNotNone(section)
        self.assertEqual(page.count('id="dichtungsprofil"'), 1)
        for phrase in ('Bei 4 mm liegen P und D', '1–3,5 mm', '2–5 mm', '3–7 mm',
                       'Nutdichtung', 'Entwässerungsöffnungen', 'Lüftungsöffnungen',
                       '/fensterdichtung-erneuern.html', '/11555752%2C4%2Ctesa-consumerkatalog-2024-online.pdf'):
            self.assertIn(phrase, section[1])
            self.assertIn(phrase, md)
        share = re.search(r'href="(https://www\.reddit\.com/submit\?[^"]+)" rel="noreferrer"', section[1])
        self.assertIsNotNone(share)
        self.assertEqual(parse_qs(urlsplit(html.unescape(share[1])).query), {
            'url': [f'https://getecoback.com{route}#dichtungsprofil'],
            'title': ['Welche tesamoll-Dichtung passt bei 4 mm Spalt?'],
        })
        self.assertNotIn('reddit.com/submit', md)

    def test_real_final_catalog_tables_keep_headers_and_canonical_fragments(self):
        for slug in ['luftentfeuchter-ratgeber', 'luftentfeuchter-keller', 'waesche-trocknen-wohnung']:
            # Actual generated files, before any renderer can repair them.
            md = (SITE / 'guide' / (slug + '.md')).read_text()
            self.assertIn('| Modell | Prüfen, wenn dir dies wichtig ist | Variante |\n| --- | --- | --- |', md)
            self.assertIn(f'https://getecoback.com/guide/{slug}.html#modell-meaco-one-20', md)
            self.assertIn('10 °C / 60 %', md)
            self.assertNotIn('amazon.de/', md)
            self.assertNotIn('picks summarise public tests', md)

    def test_table_caption_cells_entities_and_reference_survive(self):
        source = ('<html lang="en"><article><table><caption>Measured conditions</caption>'
                  '<tr><th>Model</th><th>Conditions</th><th>Source</th></tr>'
                  '<tr><td>A &#124; B</td><td>10 °C<br>60 % RH</td>'
                  f'<td><a href="{MEACO}">Manufacturer</a></td></tr>'
                  '<tr><td>C</td><td></td><td><a href="https://amazon.de/?tag=getecoback-21">Shop</a></td></tr>'
                  '</table></article></html>')
        md = self.extract(source)
        self.assertIn('Measured conditions\n\n| Model | Conditions | Source |\n| --- | --- | --- |', md)
        self.assertIn('| A \\| B | 10 °C 60 % RH |', md)
        self.assertIn(f'[Manufacturer]({MEACO})', md)
        self.assertIn('| C |  | Shop |', md)
        self.assertNotIn('amazon.de', md)
        self.assertNotIn('ECOMDTABLE', md)

    def test_merged_or_headerless_table_does_not_invent_column_ownership(self):
        for table in ['<tr><th colspan="2">Combined</th></tr><tr><td>10 °C</td><td>3.4 L</td></tr>',
                      '<tr><td>10 °C</td><td>3.4 L</td></tr>']:
            md = self.extract('<html lang="en"><article><table>'+table+'</table></article></html>')
            self.assertIn('- 10 °C · 3.4 L', md)
            self.assertNotIn('| --- |', md)

    def test_only_retained_visible_fragment_targets_become_citations(self):
        source = ('<html lang="en"><article><h2 id="evidence">Evidence</h2>'
                  '<a href="#evidence">Check source</a><a href="#missing">Missing</a>'
                  '<a href="#hidden">Hidden</a><script><div id="hidden">secret</div></script>'
                  '<a href="#secret-form">Form</a><form id="secret-form">private</form>'
                  '<a href="#hidden-section">Collapsed</a><section hidden><h2 id="hidden-section">Hidden title</h2></section>'
                  '<a href="#aria">Aria</a><div aria-hidden="true" id="aria">Decorative</div>'
                  '</article></html>')
        md = self.extract(source)
        self.assertIn('[Check source](https://getecoback.com/guide/example.html#evidence)', md)
        self.assertNotIn('.html#missing', md)
        self.assertNotIn('.html#hidden', md)
        self.assertNotIn('.html#secret-form', md)
        self.assertNotIn('.html#hidden-section', md)
        self.assertNotIn('.html#aria', md)

    def extract(self, source, route='guide/example.html', mirror=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / route
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source)
            if mirror is not None:
                path.with_suffix('.md').write_text(mirror)
            with patch.object(FULL, 'ROOT', directory):
                return FULL.body_text(path)

    def test_bulk_matches_shared_converter_and_keeps_citations(self):
        source = ('<html lang="de"><head><title>Feuchte prüfen</title></head><body><article>'
                  '<p>Redaktion: EcoBack. Quellen geprüft am 2026-11-06. Kein eigener Produkttest.</p>'
                  '<p>Die Prüfbedingungen entscheiden.</p><a href="/guide/luftentfeuchter-keller.html">Keller</a>'
                  '<a href="https://www.umweltbundesamt.de/service/uba-fragen/was-tun-bei-schimmel-in-meiner-wohnung">UBA</a>'
                  '<!--EB_TOPPICK--><p>DEFAULT_SHOP</p><!--/EB_TOPPICK-->'
                  '<!--EB_USTOP--><section hidden>HIDDEN_US_SHOP</section><!--/EB_USTOP-->'
                  '<!--EB_USSHELF--><section hidden>HIDDEN_US_GRID</section><!--/EB_USSHELF-->'
                  '<a href="https://www.amazon.de/s?k=fixture&amp;tag=getecoback-21" rel="sponsored">Shop</a>'
                  '</article><!--EB_BUYER--><section><details data-choice-method><summary>Herstellerdaten</summary>'
                  '<table><tr><td>10 °C / 60 % RH</td><td>3.4 L</td><td>180 W</td></tr></table>'
                  '<small>Quellen geprüft am 2026-11-06: <a href="' + MEACO + '">Meaco</a></small>'
                  '</details></section><!--/EB_BUYER--></body></html>')
        result = self.extract(source)
        self.assertEqual(result, AGENT.to_markdown(source, '/guide/example.html', 'de'))
        for text in ['Redaktion: EcoBack', '2026-11-06', 'Kein eigener Produkttest', '10 °C / 60 % RH', '180 W', '](' + MEACO + ')', '[Keller](https://getecoback.com/guide/luftentfeuchter-keller.html)']:
            self.assertIn(text, result)
        self.assertNotRegex(result, r'DEFAULT_SHOP|HIDDEN_US|https?://[^\s)]*amazon|tag=getecoback|ecoback0d')

    def test_main_fallback_preserves_epicooler_editorial_content(self):
        path = SITE / 'guide/epicooler-erfahrungen.html'
        source = path.read_text()
        result = FULL.body_text(path)
        self.assertEqual(result, AGENT.to_markdown(source, '/guide/epicooler-erfahrungen.html', 'de'))
        self.assertIn('Verdunstung', result)
        self.assertIn('Abluftschlauch', result)
        self.assertGreater(len(result), 2000)
        self.assertNotIn('Straight to the picks', result)
        self.assertNotRegex(result, r'https?://[^\s)]*amazon')

    def test_article_stays_preferred_to_main(self):
        source = '<html lang="en"><title>Scope</title><main><p>Outer controls</p><article><p>Original evidence.</p></article></main></html>'
        result = self.extract(source)
        self.assertIn('Original evidence.', result)
        self.assertNotIn('Outer controls', result)

    def test_main_fallback_retains_authored_attribution_and_date(self):
        source = '<html lang="de"><title>Quelle</title><main><header><p>EcoBack Redaktion · geprüft am 2026-11-06.</p></header><p>Keine eigene Produktmessung.</p></main></html>'
        result = self.extract(source)
        self.assertIn('EcoBack Redaktion · geprüft am 2026-11-06.', result)
        self.assertIn('Keine eigene Produktmessung.', result)

    def test_regional_english_preserves_the_country_task(self):
        source = '<html lang="en-GB"><title>UK decision</title><article><p>UK: compare litres at the same temperature.</p></article></html>'
        result = self.extract(source, 'en/guide/uk-example.html')
        self.assertEqual(result, AGENT.to_markdown(source, '/en/guide/uk-example.html', 'en'))
        self.assertIn('UK: compare litres', result)

    def test_dedicated_locale_mirror_must_match_current_html(self):
        source = '<html lang="fr"><title>Calculer</title><main><p>Mesurer avant de choisir.</p><p>Sources vérifiées 2026-11-06.</p><a href="https://www.energie-info.fr/">Source</a></main></html>'
        mirror = '# Calculer\n\nCanonical: https://getecoback.com/fr/calculateur.html\n\nMesurer avant de choisir.\n\nSources vérifiées 2026-11-06.\n\n- [Source](https://www.energie-info.fr/)\n'
        self.assertEqual(self.extract(source, 'fr/calculateur.html', mirror), mirror)
        with self.assertRaisesRegex(ValueError, 'stale|current HTML'):
            self.extract(source, 'fr/calculateur.html', mirror.replace('2026-11-06', '2026-10-01'))
        with self.assertRaisesRegex(ValueError, 'citation|current HTML'):
            self.extract(source, 'fr/calculateur.html', mirror.replace('www.energie-info.fr/', 'unknown.example/'))

    def test_unknown_language_private_and_missing_mirror_are_not_fabricated(self):
        with self.assertRaisesRegex(ValueError, 'language|mirror'):
            self.extract('<html lang="xx"><article>Unknown copy</article></html>')
        with self.assertRaisesRegex(ValueError, 'mirror'):
            self.extract('<html lang="fr"><main>Known locale</main></html>', 'fr/calculateur.html')
        source = '<html lang="en"><meta name="robots" content="noindex,nofollow"><article>Private text</article></html>'
        self.assertEqual(self.extract(source), '')

    def test_current_specialized_mirrors_remain_supported(self):
        for relative in ['fr/calculateur.html', 'es/calculadora.html', 'fr/creator-kit.html',
                         'es/creator-kit.html',
                         'stromtarif-werkstatt.html', 'en/energy-tariff-workbench.html']:
            with self.subTest(relative=relative):
                path = SITE / relative
                self.assertEqual(FULL.body_text(path), path.with_suffix('.md').read_text())
        for quarantined in ['en/agents/cbam-supplier-data.html', 'zh/agents/eudr-geolocation-evidence.html']:
            self.assertEqual(FULL.body_text(SITE / quarantined), '')

    def test_current_winter_articles_keep_every_cited_evidence_url(self):
        for slug in ['klimaanlage-mit-heizfunktion', 'mobile-klimaanlage-ueberwintern',
                     'luftentfeuchter-dauerbetrieb-stromkosten']:
            with self.subTest(slug=slug):
                path = SITE / 'guide' / (slug + '.html')
                source = path.read_text()
                article = re.search(r'<article[^>]*>(.*?)</article>', source, re.S)[1]
                references = {html.unescape(url) for url in re.findall(r'href="(https?[^"]+)"', article)
                              if not any(host in url for host in ['amazon.', 'amzn.', 'youtube.com', 'getecoback.com'])}
                self.assertTrue(references)
                for document in [AGENT.to_markdown(source, '/guide/' + slug + '.html', 'de'), FULL.body_text(path)]:
                    for reference in references:
                        self.assertIn('](' + reference + ')', document, reference)


if __name__ == '__main__':
    unittest.main()
