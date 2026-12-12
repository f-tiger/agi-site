"""Schnell-Check card: verified identities only, no prices, fixed slots, idempotent."""
import re
import sys
import unittest
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_schnellcheck as sc  # noqa: E402
from winter_products import PRODUCTS  # noqa: E402

PAGE = '<html><body><header><h1>T</h1><!--CRO:entry--><p class="cro-answer">S</p><!--/CRO:entry--></header></body></html>'


class SchnellCheck(unittest.TestCase):
    def test_idempotent_and_after_summary(self):
        spec = sc.CARDS['guide/luftentfeuchter-gegen-schimmel.html']
        once = sc.inject(PAGE, spec)
        self.assertEqual(once, sc.inject(once, spec))
        self.assertLess(once.index('<!--/CRO:entry-->'), once.index(sc.START))
        self.assertEqual(once.count(sc.START), 1)

    def test_links_tags_slots_and_no_prices(self):
        for rel, spec in sc.CARDS.items():
            if 'steps' in spec:
                continue
            html = sc.card(spec)
            self.assertIn('Anzeige · ', html, rel)
            links = re.findall(r'<a\b[^>]*>', html)
            self.assertTrue(links, rel)
            for a in links:
                href = re.search(r'href="([^"]+)"', a)[1].replace('&amp;', '&')
                url = urlsplit(href)
                self.assertEqual(url.netloc, 'www.amazon.de', rel)
                self.assertEqual(parse_qs(url.query)['tag'], ['getecoback-21'], rel)
                self.assertIn('rel="sponsored nofollow noopener"', a)
                self.assertIn('data-affiliate-event="affiliate_outbound_click"', a)
                self.assertIn('data-store-tag="getecoback-21"', a)
                self.assertRegex(a, r'data-slot="(hero_quickpick|bounty)"')
                self.assertRegex(a, r'data-aff-slot="(hero_quickpick|bounty)"')
            text = re.sub(r'<style>.*?</style>|<[^>]+>', ' ', html, flags=re.S)
            self.assertNotRegex(text, r'\d\s?€|€\s?\d|EUR\s?\d', rel)
            self.assertNotRegex(text, r'★|Sterne|Bewertungen', rel)
            self.assertIn('Als Amazon-Partner verdiene ich an qualifizierten Verkäufen', text)
            self.assertIn('Aktuellen Preis & Verfügbarkeit auf Amazon.de prüfen *', text.replace('&amp;', '&'))

    def test_dp_only_for_verified_identities(self):
        for spec in sc.CARDS.values():
            for _scenario, ref, _facts in spec.get('rows', []):
                name, url, kind = sc.target(ref)
                if ref in PRODUCTS:
                    self.assertEqual(kind == 'dp', bool(PRODUCTS[ref]['asin']), ref)
                if kind == 'dp':
                    self.assertRegex(url, r'^https://www\.amazon\.de/dp/B[0-9A-Z]{9}\?tag=getecoback-21$')
                else:
                    self.assertIn('/s?k=', url)

    def test_measurement_first_pages_carry_no_shop_links(self):
        for rel in ('guide/richtig-lueften-im-winter.html', 'guide/beheizter-waeschestaender.html'):
            html = sc.card(sc.CARDS[rel])
            self.assertNotIn('amazon.', html, rel)
            for anchor in re.findall(r'href="#([^"]+)"', html):
                self.assertIn(f'id="{anchor}"', (sc.SITE / rel).read_text(encoding='utf-8'), rel)

    def test_bounty_is_the_partnernet_prime_homepage(self):
        url = urlsplit(sc.PRIME_URL)
        q = parse_qs(url.query)
        self.assertEqual((url.netloc, url.path), ('www.amazon.de', '/amazonprime'))
        self.assertEqual(q['primeCampaignId'], ['prime_assoc_ft'])
        self.assertEqual(q['tag'], ['getecoback-21'])


if __name__ == '__main__':
    unittest.main()
