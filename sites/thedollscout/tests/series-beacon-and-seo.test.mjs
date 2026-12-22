import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  SHOPPING_PATHS,
  SHOPPING_COLLECTOR_PREFIXES,
  SHOPPING_COLLECTOR_PATHS,
  SHOPPING_EXACT_ITEMS,
  isShoppingPath,
  shoppingMarket,
  shoppingMeasurement,
} from '../collector-assets/shopping-contract.mjs';
import { affiliatePayload, installAffiliateMeasurement } from '../collector-assets/affiliate-measurement.mjs';
import { US_VERIFIED_ASINS } from '../collector-assets/us-verified-asins.mjs';
import { onRequestPost } from '../functions/api/ev.js';

const tdsRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const verifiedAsinSet = new Set(US_VERIFIED_ASINS.map((item) => item.asin));

function mockBrowser({ urlPath, canonicalPath }) {
  const listeners = [];
  const sent = [];
  const window = { dispatchEvent() {} };
  window.top = window.self = window;
  const runtime = {
    window,
    location: new URL('https://thedollscout.com' + urlPath),
    CustomEvent: class {
      constructor(type, options) {
        this.type = type;
        this.detail = options?.detail;
      }
    },
    navigator: { userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) Safari/605.1.15' },
    localStorage: { getItem: () => null },
    document: {
      querySelector(sel) {
        if (sel === 'link[rel="canonical"]') {
          return { href: 'https://thedollscout.com' + canonicalPath };
        }
        return null;
      },
      addEventListener(type, fn) {
        if (type === 'click') listeners.push(fn);
      },
    },
    fetch(url, init) {
      sent.push({ url, body: JSON.parse(init.body) });
      return Promise.resolve({ status: 204 });
    },
  };
  return { runtime, listeners, sent };
}

function clickEvent(href, { item, placement } = {}) {
  return {
    isTrusted: true,
    target: {
      closest(sel) {
        assert.equal(sel, 'a[rel~="sponsored"],a[data-shopping-official]');
        return {
          href,
          relList: { contains: (tok) => tok === 'sponsored' },
          hasAttribute: () => false,
          getAttribute: (attr) =>
            ({ 'data-shopping-item': item ?? null, 'data-shopping-placement': placement ?? null })[attr] ?? null,
        };
      },
    },
  };
}

async function postBeacon(payload) {
  const rows = [];
  const pending = [];
  const res = await onRequestPost({
    request: new Request('https://thedollscout.com/api/ev', {
      method: 'POST',
      headers: {
        origin: 'https://thedollscout.com',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0 Safari/537.36',
        'cf-ipcountry': 'US',
      },
      body: JSON.stringify(payload),
    }),
    env: {
      HITS: {
        prepare() {
          return {
            bind(...args) {
              return {
                async run() {
                  rows.push(args);
                },
              };
            },
          };
        },
      },
    },
    waitUntil(p) {
      pending.push(p);
    },
  });
  await Promise.all(pending);
  assert.equal(res.status, 204);
  return rows;
}

test('shopping-contract preserves 18-path historical aggregate while admitting /series/*, /where-to-buy, /collection-tracker, /rarity, and /psychology', () => {
  assert.equal(SHOPPING_PATHS.length, 18, 'Historical 18-path aggregate scope must remain untouched');
  assert.ok(SHOPPING_COLLECTOR_PREFIXES.includes('/series/'));
  assert.ok(SHOPPING_COLLECTOR_PREFIXES.includes('/zh/series/'));
  for (const required of ['/where-to-buy', '/collection-tracker', '/rarity', '/psychology']) {
    assert.ok(SHOPPING_COLLECTOR_PATHS.includes(required), `${required} must be in SHOPPING_COLLECTOR_PATHS`);
  }

  // Verify both canonical paths and .html routes (including /brands/*.html and new US odds guides)
  for (const usRoute of [
    '/brands/smiski',
    '/brands/smiski.html',
    '/brands/sonny-angel.html',
    '/zh/brands/smiski.html',
    '/smiski-secret-odds-guide',
    '/smiski-secret-odds-guide.html',
    '/sonny-angel-secret-robby-odds',
    '/sonny-angel-secret-robby-odds.html',
    '/series/sonny-angel-animal-series-4',
    '/series/sonny-angel-animal-series-4.html',
    '/zh/series/smiski-museum',
    '/zh/series/smiski-museum.html',
    '/where-to-buy',
    '/where-to-buy.html',
    '/collection-tracker',
    '/collection-tracker.html',
    '/rarity',
    '/rarity.html',
    '/psychology',
    '/psychology.html',
  ]) {
    assert.equal(isShoppingPath(usRoute), true, `isShoppingPath(${usRoute})`);
    assert.equal(shoppingMarket(usRoute), 'US', `shoppingMarket(${usRoute})`);
  }

  for (const deRoute of [
    '/de/brands/smiski.html',
    '/de/series/sonny-angel-animal-series-4',
    '/de/series/sonny-angel-animal-series-4.html',
    '/de/where-to-buy',
    '/de/collection-tracker',
    '/de/rarity',
    '/de/psychology',
  ]) {
    assert.equal(isShoppingPath(deRoute), true, `isShoppingPath(${deRoute})`);
    assert.equal(shoppingMarket(deRoute), 'DE', `shoppingMarket(${deRoute})`);
  }

  // Unbounded or private paths remain strictly rejected
  for (const rejected of ['/series/', '/series/PRIVATE', '/en/series/smiski-work', '/uk/series/smiski-work', '/members']) {
    assert.equal(isShoppingPath(rejected), false, `Must reject ${rejected}`);
    assert.equal(shoppingMarket(rejected), null, `Must return null for ${rejected}`);
  }
});

test('brands/smiski.html surfaces #brand-series checklists above #verified-brand-picks display-case shelf and builds both US secret-odds guides cleanly', () => {
  const smiskiHtml = fs.readFileSync(path.join(tdsRoot, 'brands/smiski.html'), 'utf8');
  const seriesIdx = smiskiHtml.indexOf('id="brand-series"');
  const picksIdx = smiskiHtml.indexOf('id="verified-brand-picks"');
  assert.ok(seriesIdx > 0 && picksIdx > seriesIdx, 'brands/smiski.html must render #brand-series checklists above #verified-brand-picks');
  assert.ok(smiskiHtml.includes('/smiski-secret-odds-guide'), 'brands/smiski.html must link to /smiski-secret-odds-guide');

  const sitemap = fs.readFileSync(path.join(tdsRoot, 'sitemap.xml'), 'utf8');
  for (const slug of ['smiski-secret-odds-guide', 'sonny-angel-secret-robby-odds']) {
    const guideHtml = fs.readFileSync(path.join(tdsRoot, `${slug}.html`), 'utf8');
    assert.ok(guideHtml.includes('class="us-quick-shop"'), `${slug}.html must render .us-quick-shop`);
    assert.ok(guideHtml.includes('1:144'), `${slug}.html must render 1:144 pull-rate math`);
    assert.ok(sitemap.includes(`<loc>https://thedollscout.com/${slug}</loc>`), `sitemap.xml must register /${slug}`);
  }
});

test('affiliate-measurement and /api/ev capture affiliate_click beacons across all /series/*.html, /where-to-buy.html, /collection-tracker.html, /rarity.html, and /psychology.html pages', async () => {
  const cases = [
    {
      urlPath: '/series/sonny-angel-animal-series-4.html',
      canonicalPath: '/series/sonny-angel-animal-series-4',
      item: 'sonny-angel-official-1',
      asin: 'B0DJ2SSK36',
      lang: 'en',
    },
    {
      urlPath: '/zh/series/smiski-museum.html',
      canonicalPath: '/zh/series/smiski-museum',
      item: 'smiski-official-1',
      asin: 'B07JJHNPH8',
      lang: 'zh',
    },
    {
      urlPath: '/where-to-buy.html',
      canonicalPath: '/where-to-buy',
      item: 'popmart-labubu-1',
      asin: 'B0DT44TSM2',
      lang: 'en',
    },
    {
      urlPath: '/collection-tracker.html',
      canonicalPath: '/collection-tracker',
      item: 'niubee-risers',
      asin: 'B07KN5G9CQ',
      lang: 'en',
    },
    {
      urlPath: '/rarity.html',
      canonicalPath: '/rarity',
      item: 'magnetic-case-3tier',
      asin: 'B0D8P44N4T',
      lang: 'en',
    },
    {
      urlPath: '/psychology.html',
      canonicalPath: '/psychology',
      item: 'sonny-angel-official-1',
      asin: 'B0DJ2SSK36',
      lang: 'en',
    },
  ];

  for (const c of cases) {
    assert.equal(SHOPPING_EXACT_ITEMS[c.item].asin, c.asin);
    const ui = mockBrowser({ urlPath: c.urlPath, canonicalPath: c.canonicalPath });
    installAffiliateMeasurement(ui.runtime);
    assert.equal(ui.listeners.length, 1);

    const href = `https://www.amazon.com/dp/${c.asin}?tag=ecoback0d-20`;
    const ev = clickEvent(href, { item: c.item, placement: 'card' });
    const payload = affiliatePayload(ev, ui.runtime);
    assert.deepEqual(payload, {
      p: c.canonicalPath,
      e: 'affiliate_click',
      r: 'https://amazon.com',
      item: c.item,
      placement: 'card',
    });
    assert.ok(shoppingMeasurement(payload), `shoppingMeasurement must admit ${c.canonicalPath}`);

    ui.listeners[0](ev);
    assert.equal(ui.sent.length, 1);
    assert.deepEqual(ui.sent[0], { url: '/api/ev', body: payload });

    const rows = await postBeacon(payload);
    assert.equal(rows.length, 1);
    assert.deepEqual(rows[0].slice(1), [
      c.canonicalPath,
      c.lang,
      'US',
      `s1|amazon.com|${c.item}|card`,
      'affiliate_click',
    ]);
  }

  // Verify every built /series/*.html file on disk has verified US /dp/ links with data-shopping-item
  const seriesFiles = fs.readdirSync(path.join(tdsRoot, 'series')).filter((f) => f.endsWith('.html'));
  assert.ok(seriesFiles.length >= 22, `Expected >=22 series HTML pages, found ${seriesFiles.length}`);
  for (const file of seriesFiles) {
    const html = fs.readFileSync(path.join(tdsRoot, 'series', file), 'utf8');
    const dpMatches = [...html.matchAll(/href="https:\/\/www\.amazon\.com\/dp\/([A-Z0-9]{10})\?tag=ecoback0d-20"[^>]*data-shopping-item="([^"]+)"/g)];
    assert.ok(dpMatches.length >= 2, `series/${file} must render verified US /dp/ links with data-shopping-item`);
    for (const [, asin, itemId] of dpMatches) {
      assert.ok(verifiedAsinSet.has(asin), `series/${file} ASIN ${asin} must exist in US_VERIFIED_ASINS`);
      assert.equal(SHOPPING_EXACT_ITEMS[itemId]?.asin, asin);
    }
  }
});

test('psychology.html and rarity.html surface verified US /dp/ cards (tag=ecoback0d-20) above the fold with zero fabricated ASINs', () => {
  for (const [file, toolId] of [
    ['psychology.html', 'id="cost"'],
    ['rarity.html', 'id="calc"'],
  ]) {
    const html = fs.readFileSync(path.join(tdsRoot, file), 'utf8');
    const picksIdx = html.indexOf('class="us-verified-picks"');
    const toolIdx = html.indexOf(toolId);
    assert.ok(picksIdx > 0, `${file} must render .us-verified-picks section`);
    assert.ok(toolIdx > picksIdx, `${file} must surface .us-verified-picks above the fold before ${toolId}`);
    assert.equal(html.includes('This page links to no store at all'), false, `${file} must have accurate affiliate disclosure`);

    const asins = [...html.matchAll(/href="https:\/\/www\.amazon\.com\/dp\/([A-Z0-9]{10})\?tag=ecoback0d-20"/g)].map(
      (m) => m[1]
    );
    assert.ok(asins.length >= 4, `${file} must surface >=4 verified US /dp/ links`);
    for (const asin of asins) {
      assert.ok(verifiedAsinSet.has(asin), `${file} ASIN ${asin} must come strictly from US_VERIFIED_ASINS`);
    }
    // Includes real Sonny Angel, SMISKI, and magnetic acrylic blind-box display case ASINs
    for (const expectedAsin of ['B0DJ2SSK36', 'B07JJHNPH8', 'B0D8P44N4T']) {
      assert.ok(asins.includes(expectedAsin), `${file} must include verified ASIN ${expectedAsin}`);
    }
  }
});

test('Top 4 Google US collector entry pages surface compact .us-quick-shop verified /dp/ strips above the fold with valid beacon attributes', async () => {
  const specs = [
    {
      file: 'brands/smiski.html',
      canonicalPath: '/brands/smiski',
      beforeMarker: 'class="brand-art"',
      expectedAsins: ['B07JJHNPH8', 'B0CGJHMV8G', 'B07KN5G9CQ'],
      lang: 'en',
    },
    {
      file: 'rarity.html',
      canonicalPath: '/rarity',
      beforeMarker: '<div class="callout">',
      expectedAsins: ['B0DT44TSM2', 'B07JJHNPH8', 'B0D8P44N4T'],
      lang: 'en',
    },
    {
      file: 'collection-tracker.html',
      canonicalPath: '/collection-tracker',
      beforeMarker: 'data-collector="collection"',
      expectedAsins: ['B07JJHNPH8', 'B0CGJHMV8G', 'B0DJ2SSK36'],
      lang: 'en',
    },
    {
      file: 'how-blind-boxes-work.html',
      canonicalPath: '/how-blind-boxes-work',
      beforeMarker: '<div class="callout">',
      expectedAsins: ['B07JJHNPH8', 'B0DJ2SSK36', 'B00ENGTMTW'],
      lang: 'en',
    },
  ];

  for (const spec of specs) {
    const html = fs.readFileSync(path.join(tdsRoot, spec.file), 'utf8');
    const stripMatch = html.match(/<aside class="us-quick-shop"[\s\S]*?<\/aside>/);
    assert.ok(stripMatch, `${spec.file} must render .us-quick-shop aside`);
    assert.ok(
      html.indexOf(stripMatch[0]) < html.indexOf(spec.beforeMarker),
      `${spec.file} must place .us-quick-shop above the fold before ${spec.beforeMarker}`
    );
    assert.match(stripMatch[0], /Amazon Associate I earn from qualifying purchases/i, `${spec.file} must show FTC disclosure`);
    const links = [...stripMatch[0].matchAll(/href="https:\/\/www\.amazon\.com\/dp\/([A-Z0-9]{10})\?tag=ecoback0d-20"[^>]*data-shopping-item="([^"]+)"[^>]*data-shopping-placement="card"/g)];
    assert.deepEqual(links.map((m) => m[1]), spec.expectedAsins, `${spec.file} quick-strip ASINs`);
    for (const [, asin, itemId] of links) {
      assert.ok(verifiedAsinSet.has(asin), `${spec.file} ASIN ${asin} must exist in US_VERIFIED_ASINS`);
      assert.equal(SHOPPING_EXACT_ITEMS[itemId]?.asin, asin);
    }

    const first = links[0];
    const hasCollectingModule = html.includes('/collector-assets/collecting.mjs');
    const ui = mockBrowser({ urlPath: '/' + spec.file, canonicalPath: spec.canonicalPath });
    if (hasCollectingModule) {
      installAffiliateMeasurement(ui.runtime);
      const payload = affiliatePayload(
        clickEvent(`https://www.amazon.com/dp/${first[1]}?tag=ecoback0d-20`, { item: first[2], placement: 'card' }),
        ui.runtime
      );
      assert.deepEqual(payload, {
        p: spec.canonicalPath,
        e: 'affiliate_click',
        r: 'https://amazon.com',
        item: first[2],
        placement: 'card',
      });
      assert.ok(shoppingMeasurement(payload), `shoppingMeasurement must admit ${spec.canonicalPath}`);
      const rows = await postBeacon(payload);
      assert.equal(rows.length, 1);
      assert.deepEqual(rows[0].slice(1), [spec.canonicalPath, spec.lang, 'US', `s1|amazon.com|${first[2]}|card`, 'affiliate_click']);
    } else {
      assert.ok(html.includes('/js/main.js'), `${spec.file} must load /js/main.js for affiliate_click beacons`);
      const legacyPayload = {
        p: spec.canonicalPath,
        e: 'affiliate_click',
        r: 'https://www.amazon.com',
      };
      const rows = await postBeacon(legacyPayload);
      assert.equal(rows.length, 1);
      assert.deepEqual(rows[0].slice(1), [spec.canonicalPath, spec.lang, 'US', 'www.amazon.com', 'affiliate_click']);
      // Verify data-shopping-* attributes still satisfy shoppingMeasurement contract if collecting.mjs is loaded later
      assert.ok(
        shoppingMeasurement({ p: spec.canonicalPath, e: 'affiliate_click', r: 'https://amazon.com', item: first[2], placement: 'card' }),
        `shoppingMeasurement must admit ${spec.canonicalPath}`
      );
    }
  }

  // Anti-bot truth: both TDS beacon paths must exclude ?ci_audit=1
  const mainJsSrc = fs.readFileSync(path.join(tdsRoot, 'js/main.js'), 'utf8');
  const affMeasSrc = fs.readFileSync(path.join(tdsRoot, 'collector-assets/affiliate-measurement.mjs'), 'utf8');
  assert.ok(mainJsSrc.includes("'ci_audit'"), 'js/main.js must exclude ci_audit');
  assert.ok(affMeasSrc.includes("'ci_audit'"), 'affiliate-measurement.mjs must exclude ci_audit');

  for (const deFile of ['de/brands/smiski.html', 'de/collection-tracker.html', 'de/rarity.html', 'de/how-blind-boxes-work.html']) {
    if (!fs.existsSync(path.join(tdsRoot, deFile))) continue;
    const deHtml = fs.readFileSync(path.join(tdsRoot, deFile), 'utf8');
    assert.equal(deHtml.includes('us-quick-shop'), false, `${deFile} must never render US quick-shop strip`);
    assert.equal(deHtml.includes('ecoback0d-20'), false, `${deFile} must never carry US affiliate tag`);
  }
});

test('All 15+ legacy off-topic root AI/PDF/JSON utility pages carry noindex, nofollow and are excluded from sitemap.xml', () => {
  const offTopicPages = [
    'ai-audio-to-text.html',
    'ai-portrait-background-remover.html',
    'ai-text-summarizer.html',
    'compare-pdf-text.html',
    'delivery-evidence.html',
    'document-privacy.html',
    'document-tools.html',
    'image-compressor.html',
    'json-compare.html',
    'pdf-accessibility-checker.html',
    'pdf-batch-audit.html',
    'pdf-to-text.html',
    'time-zone-planner.html',
    'verify-file.html',
    'creator-kit.html',
    'methodology.html',
    'open-source.html',
    'videos.html',
    'collectors.html',
  ];
  assert.ok(offTopicPages.length >= 15);
  const sitemap = fs.readFileSync(path.join(tdsRoot, 'sitemap.xml'), 'utf8');

  for (const file of offTopicPages) {
    const html = fs.readFileSync(path.join(tdsRoot, file), 'utf8');
    assert.match(
      html,
      /<meta\s+name=["']robots["']\s+content=["']noindex,\s*nofollow["']\s*\/?>/i,
      `${file} must carry <meta name="robots" content="noindex, nofollow">`
    );
    const slug = file.replace(/\.html$/, '');
    assert.equal(
      sitemap.includes(`https://thedollscout.com/${slug}</loc>`),
      false,
      `${slug} must not appear in sitemap.xml`
    );
  }
});

test('SMISKI, Sonny Angel & /series publish complete 28-series / 228-figure matrix tables, Dataset/FAQPage JSON-LD and truthful static lastmod', () => {
  const catalog = JSON.parse(fs.readFileSync(path.join(tdsRoot, 'collector-assets/series-catalog.json'), 'utf8'));
  const matrix = JSON.parse(fs.readFileSync(path.join(tdsRoot, 'collector-assets/series-matrix.json'), 'utf8'));
  assert.equal(matrix.totals.seriesCount, catalog.series.length);
  assert.equal(matrix.totals.seriesCount, 28);
  assert.equal(matrix.totals.byBrand.smiski.seriesCount, 18);
  assert.equal(matrix.totals.byBrand.smiski.namedRegularFigures, 108);
  assert.equal(matrix.totals.byBrand['sonny-angel'].seriesCount, 10);
  assert.equal(matrix.totals.byBrand['sonny-angel'].namedRegularFigures, 120);
  assert.equal(matrix.totals.namedRegularFigures, 228);
  assert.equal(matrix.series.every((s) => !JSON.stringify(s).includes('ecoback0d-20')), true, 'Matrix dataset must stay affiliate-free');

  const smiskiHtml = fs.readFileSync(path.join(tdsRoot, 'brands/smiski.html'), 'utf8');
  const sonnyHtml = fs.readFileSync(path.join(tdsRoot, 'brands/sonny-angel.html'), 'utf8');
  const hubHtml = fs.readFileSync(path.join(tdsRoot, 'series.html'), 'utf8');

  for (const s of catalog.series.filter((x) => x.brand === 'smiski')) {
    assert.ok(smiskiHtml.includes(`/series/${s.id}#checklist`), `brands/smiski.html must link ${s.id}`);
    assert.ok(hubHtml.includes(`/series/${s.id}#checklist`), `series.html must link ${s.id}`);
  }
  for (const s of catalog.series.filter((x) => x.brand === 'sonny-angel')) {
    assert.ok(sonnyHtml.includes(`/series/${s.id}#checklist`), `brands/sonny-angel.html must link ${s.id}`);
    assert.ok(hubHtml.includes(`/series/${s.id}#checklist`), `series.html must link ${s.id}`);
  }

  const sitemap = fs.readFileSync(path.join(tdsRoot, 'sitemap.xml'), 'utf8');
  for (const [html, canonical] of [
    [smiskiHtml, 'https://thedollscout.com/brands/smiski'],
    [sonnyHtml, 'https://thedollscout.com/brands/sonny-angel'],
    [hubHtml, 'https://thedollscout.com/series'],
  ]) {
    const ldRaw = html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1];
    const graph = JSON.parse(ldRaw)['@graph'];
    assert.ok(graph.some((n) => n['@type'] === 'Dataset' && n.distribution?.[0]?.contentUrl === 'https://thedollscout.com/collector-assets/series-matrix.json'));
    assert.ok(graph.some((n) => n['@type'] === 'FAQPage' && n.mainEntity?.length >= 3));
    assert.ok(html.includes('href="/collector-assets/series-matrix.json"'));
    const escapedUrl = canonical.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const lastmodMatch = sitemap.match(new RegExp(`<url><loc>${escapedUrl}</loc><lastmod>(\\d{4}-\\d{2}-\\d{2})</lastmod></url>`));
    assert.ok(lastmodMatch, `sitemap.xml must include <lastmod> ISO date for ${canonical}`);
    const lastmod = lastmodMatch[1];
    const parsedDate = new Date(`${lastmod}T00:00:00Z`);
    assert.ok(!Number.isNaN(parsedDate.getTime()) && parsedDate.toISOString().slice(0, 10) === lastmod, `invalid calendar ISO date ${lastmod} for ${canonical}`);
    assert.ok(Number(lastmod.replaceAll('-', '')) >= 20261221, `sitemap lastmod ${lastmod} must be >= 2026-12-21`);
    assert.ok(Number(lastmod.slice(0, 4)) >= 2026, `sitemap lastmod year in ${lastmod} must be >= 2026`);
  }

  const deSmiski = fs.readFileSync(path.join(tdsRoot, 'de/brands/smiski.html'), 'utf8');
  assert.equal(/ecoback0d-20|us-quick-shop/.test(deSmiski), false, 'DE smiski matrix must stay free of US affiliate links');
  assert.ok(deSmiski.includes('id="smiski-series-matrix"'));
});

test('US outbound Amazon links carry target=_blank to prevent same-tab unload beacon abort, and /series/* pages expose figure matrix + Dataset + FAQPage', () => {
  for (const rel of [
    'brands/smiski.html',
    'series.html',
    'how-blind-boxes-work.html',
    'series/smiski-series1.html',
    'fake-check.html',
    'start.html',
    'where-to-buy.html',
  ]) {
    const html = fs.readFileSync(path.join(tdsRoot, rel), 'utf8');
    const unblank = html.match(/(?<!target="_blank" )rel="sponsored noopener"/g) || [];
    assert.equal(unblank.length, 0, `${rel} must include target="_blank" on every US rel="sponsored noopener" affiliate link`);
  }

  const s1Html = fs.readFileSync(path.join(tdsRoot, 'series/smiski-series1.html'), 'utf8');
  assert.ok(s1Html.includes('id="series-figure-table"'), 'series/smiski-series1.html must render #series-figure-table');
  assert.ok(s1Html.includes('href="/smiski-secret-odds-guide"'), 'series/smiski-series1.html must link /smiski-secret-odds-guide');
  const s1Ld = JSON.parse(s1Html.match(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/)[1])['@graph'];
  assert.ok(s1Ld.some((n) => n['@type'] === 'Dataset' && n.url.endsWith('#series-figure-table')), 'series/smiski-series1.html must emit Dataset schema');
  assert.ok(s1Ld.some((n) => n['@type'] === 'FAQPage' && n.mainEntity?.length === 3), 'series/smiski-series1.html must emit 3-item FAQPage schema');
});


