import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {origin, locales, route, brands} from './content.mjs';
import {homeCatalogCopy} from './home-catalog.mjs';
import {shoppingHomeHTML, shoppingHomeText} from './shopping.mjs';
import {SHOPPING_EXACT_ITEMS, shoppingLinkPayload} from '../../collector-assets/shopping-contract.mjs';

const root = new URL('../../', import.meta.url);
const read = rel => fs.readFileSync(new URL(rel, root), 'utf8');
const esc = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const decode = value => value.replaceAll('&amp;', '&').replaceAll('&quot;', '"').replaceAll('&#39;', "'").replaceAll('&lt;', '<').replaceAll('&gt;', '>');
function anchors(html) {
 return [...html.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/g)].map(match => {
  const attrs = {};
  for (const m of match[1].matchAll(/([\w:-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) attrs[m[1]] = decode(m[2] ?? m[3] ?? m[4] ?? '');
  return {attrs, text: decode(match[2].replace(/<[^>]*>/g, ' ')).trim()};
 });
}
const homeFiles = {en: 'index.html', de: 'de/index.html', zh: 'zh/index.html'};

test('English US is the canonical root home while German /de/, Chinese /zh/ and deep URLs remain deterministic', async () => {
 const {HOME_PATHS, DEFAULT_LANGUAGE, pageLanguage} = await import('../../collector-assets/site-locale.mjs');
 assert.equal(DEFAULT_LANGUAGE, 'en');
 assert.deepEqual({...HOME_PATHS}, {en: '/', de: '/de/', zh: '/zh/'});
 for (const [lang, pathname] of Object.entries(HOME_PATHS)) {
  assert.equal(route(lang), pathname);
  assert.equal(pageLanguage(pathname), lang);
 }
 for (const slug of ['shop', 'shop/categories/storage', 'series', 'brands/smiski', 'for-agents']) {
  assert.equal(route('en', slug), '/' + slug);
  assert.equal(route('de', slug), '/de/' + slug);
  assert.equal(route('zh', slug), '/zh/' + slug);
 }
 assert.equal(pageLanguage('/shop'), 'en');
 assert.equal(pageLanguage('/de/shop/categories/storage'), 'de');
 assert.equal(pageLanguage('/zh/shop'), 'zh');
});

test('former /en/ aliases redirect cleanly to root / while /de and /zh normalize without IP or Accept-Language negotiation', async () => {
 const {homeLanguageRedirect} = await import('../../functions/home-language.mjs');
 for (const [alias, expectedTarget] of [
  ['/index.html', '/'],
  ['/en', '/'],
  ['/en/', '/'],
  ['/en/index.html', '/'],
  ['/de', '/de/'],
  ['/de/index.html', '/de/'],
  ['/zh', '/zh/'],
  ['/zh/index.html', '/zh/']
 ]) {
  for (const method of ['GET', 'HEAD']) {
   const request = new Request(origin + alias + '?utm_source=example&next=https%3A%2F%2Fexample.org', {
    method, headers: {'accept-language': 'de-DE,de;q=0.9', 'cf-ipcountry': 'DE'}
   });
   const response = homeLanguageRedirect(request);
   assert.ok(response, alias);
   assert.equal(response.status, 308, alias);
   const target = new URL(response.headers.get('location'), origin);
   assert.equal(target.origin, origin);
   assert.equal(target.pathname, expectedTarget);
   assert.equal(target.search, new URL(request.url).search, 'Preserve campaign attribution without host promotion');
   assert.equal(homeLanguageRedirect(new Request(target, {headers: request.headers})), null, 'No redirect loop');
  }
 }
 for (const pathname of ['/', '/de/', '/zh/', '/shop', '/de/shop', '/de/shop/categories/storage', '/api/ev', '/auth/account']) {
  for (const language of ['de-DE', 'en-US', 'zh-CN']) {
   assert.equal(homeLanguageRedirect(new Request(origin + pathname, {headers: {'accept-language': language, 'cf-ipcountry': 'CN'}})), null, pathname);
  }
 }
});

test('restored English root home leads with collectibles brands, authenticity/odds tools and verified US ASIN picks', () => {
 const body = shoppingHomeHTML({lang: 'en', route, esc});
 assert.ok(body.includes('<h1>' + esc(homeCatalogCopy('en').homeTitle) + '</h1>'));
 for (const toolPath of ['/fake-check', '/rarity', '/display-calculator', '/collection-tracker', '/where-to-buy', '/series', '/collector-tools']) {
  assert.ok(anchors(body).some(a => a.attrs.href === toolPath), 'Root hero links ' + toolPath);
 }
 for (const b of brands) {
  assert.ok(anchors(body).some(a => a.attrs.href === '/brands/' + b.id), 'Root brand card ' + b.id);
 }
 assert.equal(body.includes('/ua/internet-bez-svitla'), false, 'Quarantined UA power page removed from homepage');
 assert.equal(body.includes('/de/ai-tools/dach-meter-fit'), false, 'Quarantined DACH meter tool removed from homepage');
 const exits = anchors(body).filter(a => (a.attrs.rel || '').split(/\s+/).includes('sponsored'));
 assert.ok(exits.length >= 16, 'Root homepage renders verified US ASIN and task exits');
 const dpExits = exits.filter(a => new URL(a.attrs.href).pathname.startsWith('/dp/'));
 assert.ok(dpExits.length >= 12, 'Root homepage renders direct SSR /dp/<ASIN> cards');
 for (const a of exits) {
  const url = new URL(a.attrs.href);
  assert.equal(url.hostname, 'www.amazon.com');
  assert.deepEqual(url.searchParams.getAll('tag'), ['ecoback0d-20']);
  const payload = shoppingLinkPayload({p: '/', href: a.attrs.href, affiliate: true, item: a.attrs['data-shopping-item'], placement: a.attrs['data-shopping-placement']});
  assert.ok(payload, a.attrs.href);
  assert.equal(payload.r, 'https://amazon.com');
  if (a.attrs['data-shopping-item']) {
   assert.ok(Object.hasOwn(SHOPPING_EXACT_ITEMS, a.attrs['data-shopping-item']));
  }
 }
});

test('German /de/ home uses Amazon.de category searches without US ASIN links or quarantined tools', () => {
 const body = shoppingHomeHTML({lang: 'de', route, esc});
 assert.ok(body.includes('<h1>' + esc(homeCatalogCopy('de').homeTitle) + '</h1>'));
 assert.equal(body.includes('/ua/internet-bez-svitla'), false);
 assert.equal(body.includes('/de/ai-tools/dach-meter-fit'), false);
 const market = /<nav\b[^>]*class="[^"]*shop-market-shortcuts[^"]*"[^>]*>([\s\S]*?)<\/nav>/.exec(body);
 assert.ok(market, 'Market choice remains visible');
 const marketLinks = anchors(market[1]);
 assert.equal(marketLinks[0].attrs.href, '/de/shop#collector-corner');
 assert.ok(marketLinks.some(a => a.attrs.href === '/shop#collector-corner'));
 const destinations = anchors(body).filter(a => (a.attrs.rel || '').split(/\s+/).includes('sponsored'));
 assert.ok(destinations.length > 0);
 for (const a of destinations) {
  const url = new URL(a.attrs.href);
  assert.equal(url.hostname, 'www.amazon.de');
  assert.equal(url.pathname, '/s', 'Do not manufacture exact German ASIN links');
  assert.deepEqual(url.searchParams.getAll('tag'), ['getecoback-21']);
  assert.equal(Object.hasOwn(a.attrs, 'data-shopping-item'), false);
  assert.ok(shoppingLinkPayload({p: '/de/', href: a.attrs.href, affiliate: true}));
 }
});

test('published homes have reciprocal language links, English x-default, readable content and one canonical', () => {
 assert.equal(fs.existsSync(new URL('en/index.html', root)), false, 'Retired /en/index.html must not exist');
 for (const [lang, file] of Object.entries(homeFiles)) {
  const html = read(file), pathname = route(lang), url = origin + pathname;
  assert.ok(html.includes('<html lang="' + locales[lang].tag + '"'), file + ': language matches canonical homepage');
  assert.equal((html.match(/rel="canonical"/g) || []).length, 1);
  assert.ok(html.includes('rel="canonical" href="' + url + '"'), file);
  assert.equal((html.match(/<h1[ >]/g) || []).length, 1);
  assert.ok(html.includes('content="index,follow,max-image-preview:large"'));
  for (const [other, locale] of Object.entries(locales)) assert.ok(html.includes('hreflang="' + locale.tag + '" href="' + origin + route(other) + '"'), file + ': reciprocal ' + other);
  assert.ok(html.includes('hreflang="x-default" href="' + origin + '/"'));
  const ld = JSON.parse(/<script type="application\/ld\+json">(.*?)<\/script>/s.exec(html)[1]);
  assert.ok(ld['@graph'].some(node => node.url === url && node.inLanguage === locales[lang].tag));
  const mirror = read('collector-assets/text/' + lang + '/home.txt');
  assert.ok(mirror.includes(url));
  assert.ok(mirror.includes(homeCatalogCopy(lang).homeIntro));
  assert.doesNotMatch(mirror, /https?:\/\/(?:www\.)?amazon\.[^\s]*[?&]tag=/);
 }
});

test('manifest and sitemap describe canonical /, /de/ and /zh/ homes with English x-default and exclude /en/', () => {
 const manifest = JSON.parse(read('collector-assets/manifest.json')), sitemap = read('sitemap.xml');
 const homes = manifest.records.filter(record => record.slug === '');
 assert.equal(homes.length, 3);
 for (const record of homes) assert.equal(record.url, origin + route(record.lang));
 const urls = manifest.records.map(record => record.url);
 assert.equal(new Set(urls).size, urls.length, 'No homepage collision');
 assert.equal(urls.includes(origin + '/en/'), false, 'Redirect alias /en/ is not a canonical content record');
 assert.equal(sitemap.includes('<loc>' + origin + '/en/</loc>'), false);
 assert.equal(urls.includes(origin + '/de/'), true);
 for (const record of manifest.records) {
  assert.equal(sitemap.split('<loc>' + record.url + '</loc>').length - 1, 1, record.url);
  const pathname = new URL(record.url).pathname;
  const file = pathname === '/' ? 'index.html' : pathname.endsWith('/') ? pathname.slice(1) + 'index.html' : pathname.slice(1) + '.html';
  const html = read(file);
  assert.ok(html.includes('hreflang="x-default" href="' + origin + route('en', record.slug) + '"'), record.url);
 }
 const notified = read('scripts/urls.txt').trim().split('\n');
 for (const pathname of ['/', '/de/', '/zh/']) assert.ok(notified.includes(origin + pathname), pathname);
 assert.equal(notified.includes(origin + '/en/'), false, 'Retired /en/ alias excluded from IndexNow list');
});

test('legacy generation workflow preserves all three canonical homepages without recreating /en/index.html', () => {
 const workflow = fs.readFileSync(new URL('../../../../.github/workflows/deploy-thedollscout.yml', import.meta.url), 'utf8');
 const step = workflow.match(/      - name: Verify collector tools and generated pages\r?\n        run: \|\r?\n([\s\S]*?)(?=      - name:|$)/);
 assert.ok(step, 'Use the real legacy collector verification step');
 const commands = step[1].split('\n').map(line => line.trim()).filter(line => line.startsWith('sha256sum ') || line === 'node scripts/gen-collector-pages.mjs');
 assert.equal(commands.length, 3, 'Run real sha256sum → legacy generator → sha256sum --check commands');
 assert.ok(commands[0].startsWith('sha256sum ') && commands[1] === 'node scripts/gen-collector-pages.mjs' && commands[2].startsWith('sha256sum --check '));
 const fixture = fs.mkdtempSync(path.join(os.tmpdir(), 'tds-us-root-legacy-'));
 try {
  for (const dir of ['scripts/collecting', 'collector-assets', 'de', 'zh', 'runner-temp']) fs.mkdirSync(path.join(fixture, dir), {recursive: true});
  for (const file of ['scripts/gen-collector-pages.mjs', 'collector-assets/site-locale.mjs', 'collector-assets/cloud-copy.mjs', 'collector-assets/us-verified-asins.mjs', 'scripts/collecting/us-asin-cards.mjs', 'scripts/collecting/wish-card.mjs', 'scripts/collecting/event-kit.mjs']) {
   fs.copyFileSync(new URL(file, root), path.join(fixture, file));
  }
  const before = new Map();
  for (const file of Object.values(homeFiles)) {
   const bytes = fs.readFileSync(new URL(file, root));
   assert.ok(bytes.includes(Buffer.from('data-collector-edition=')), file + ': seed the actual generated homepage');
   before.set(file, bytes); fs.writeFileSync(path.join(fixture, file), bytes);
  }
  assert.equal(fs.existsSync(path.join(fixture, 'en/index.html')), false);
  const output = execFileSync('bash', ['-e', '-u', '-o', 'pipefail', '-c', commands.join('\n')], {
   cwd: fixture, env: {...process.env, RUNNER_TEMP: path.join(fixture, 'runner-temp')}, encoding: 'utf8', timeout: 20000
  });
  for (const [file, bytes] of before) {
   assert.deepEqual(fs.readFileSync(path.join(fixture, file)), bytes, file + ': legacy pass must preserve exact homepage bytes');
   assert.ok(output.includes(file + ': OK'), file + ': actual workflow checksum verified');
  }
  for (const prefix of ['', 'de/']) for (const slug of ['collection-tracker', 'display-calculator', 'collector-guide']) {
   const file = prefix + slug + '.html', html = fs.readFileSync(path.join(fixture, file), 'utf8');
   assert.ok(html.includes('data-collector-tool-workspace'), file + ': original tool generated');
   assert.ok(html.includes('rel="canonical" href="' + origin + '/' + prefix + slug + '"'), file + ': no tool URL migration');
  }
  assert.equal(fs.existsSync(path.join(fixture, 'en/index.html')), false, 'Retired /en/ alias must not be recreated');
 } finally {fs.rmSync(fixture, {recursive: true, force: true});}
});

test('post-deploy 200-only probes cover every canonical home and exclude intentional homepage aliases', async () => {
 const {HOME_PATHS} = await import('../../collector-assets/site-locale.mjs');
 const {homeLanguageRedirect} = await import('../../functions/home-language.mjs');
 const workflow = fs.readFileSync(new URL('../../../../.github/workflows/deploy-thedollscout.yml', import.meta.url), 'utf8');
 const step = workflow.match(/      - name: Post-deploy self-check\r?\n([\s\S]*?)(?=      - name:|$)/);
 assert.ok(step, 'Inspect the actual post-deployment checker');
 const loop = step[1].match(/^\s*for p in ([^\r\n]+);\s*do\r?\n([\s\S]*?)^\s*done\s*$/m);
 assert.ok(loop, 'The real canonical-page probe loop must be present');
 assert.ok(loop[2].includes('[ "$code" = "200" ]'), 'Validate the strict HTTP200 loop, rather than the retired-page or alias loop');
 const paths = loop[1].trim().split(/\s+/);
 assert.equal(new Set(paths).size, paths.length, 'Do not duplicate canonical probes');
 for (const home of Object.values(HOME_PATHS)) assert.ok(paths.includes(home), home + ': every current homepage receives a direct HTTP200 check');
 for (const pathname of paths) {
  assert.ok(pathname.startsWith('/') && !pathname.startsWith('//'), 'Only local canonical paths in the strict probe list');
  assert.equal(homeLanguageRedirect(new Request(origin + pathname)), null, pathname + ': intentional homepage aliases belong in the separate redirect checks');
 }
});
