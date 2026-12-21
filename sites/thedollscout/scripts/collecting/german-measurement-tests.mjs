import test from 'node:test';
import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {US_VERIFIED_ASINS} from '../../collector-assets/us-verified-asins.mjs';
import {
  SHOPPING_PATHS, SHOPPING_BRAND_PATHS, SHOPPING_EXACT_ITEMS,
  shoppingMarket, shoppingLinkPayload, shoppingMeasurement,
  shoppingTupleAllowed, readShoppingTupleAllowed, decodeShoppingRef
} from '../../collector-assets/shopping-contract.mjs';
import {SHOPPING_QUERY, shoppingWindow, aggregateShopping} from '../../functions/api/shopping-growth.js';
import {langOf, onRequestPost} from '../../functions/api/ev.js';
import {collectorEventAllowed} from '../../lib/collector-measurement.js';
import {WINTER_HUMIDITY_PATH, WINTER_HUMIDITY_ANCHOR, WINTER_HUMIDITY_EVENT, winterHumidityArrival} from '../../collector-assets/winter-humidity-referral.mjs';

async function record(body, headers = {}) {
  const rows = [], pending = [];
  const response = await onRequestPost({
    request: new Request('https://thedollscout.com/api/ev', {
      method: 'POST', headers: {origin: 'https://thedollscout.com', 'user-agent': 'Mozilla/5.0', ...headers},
      body: JSON.stringify(body)
    }),
    env: {HITS: {prepare() {return {bind(...values) {return {async run() {rows.push(values);}};}};}}},
    waitUntil(promise) {pending.push(promise);}
  });
  await Promise.all(pending);
  assert.equal(response.status, 204);
  return rows;
}

test('Restored US root /, German /de/ and collector brand paths use strict markets while keeping the historic 18-path aggregate scope', () => {
  assert.equal(shoppingMarket('/'), 'US');
  assert.equal(shoppingMarket('/de/'), 'DE');
  assert.equal(shoppingMarket('/de/shop'), 'DE');
  assert.equal(shoppingMarket('/shop'), 'US');
  assert.equal(shoppingMarket('/zh/'), 'US');
  assert.equal(shoppingMarket('/brands/labubu'), 'US');
  assert.equal(shoppingMarket('/zh/brands/skullpanda'), 'US');
  assert.equal(shoppingMarket('/de/brands/labubu'), 'DE');
  assert.equal(SHOPPING_BRAND_PATHS.length, 24);
  assert.ok(US_VERIFIED_ASINS.length >= 30, `expected >=30 verified US ASINs, got ${US_VERIFIED_ASINS.length}`);
  assert.equal(Object.keys(SHOPPING_EXACT_ITEMS).length, US_VERIFIED_ASINS.length);
  assert.deepEqual(SHOPPING_PATHS, ['/', '/de/', '/zh/'].flatMap(prefix =>
    ['', 'shop', 'shop/display-cases', 'shop/storage-transport', 'shop/plush-display', 'shop/collector-gifts'].map(slug => prefix + slug)));
  assert.equal(SHOPPING_PATHS.length, 18);
  assert.ok(!SHOPPING_PATHS.includes('/en/'));
  for (const path of ['/en/', '/en/private', '/en/shop', '/?private=value', '/members', '/uk/'])
    assert.equal(shoppingMarket(path), null, path);
});

test('US root and brand guides admit all verified US ASINs while German /de/ routes accept only Amazon.de searches', () => {
  const deSearch = shoppingLinkPayload({p: '/de/', affiliate: true,
    href: 'https://www.amazon.de/s?k=PRIVATE+MODEL&tag=getecoback-21#PRIVATE'});
  assert.deepEqual(deSearch, {p: '/de/', e: 'affiliate_click', r: 'https://amazon.de'});
  assert.doesNotMatch(JSON.stringify(deSearch), /PRIVATE|tag=|item|placement/);
  assert.equal(shoppingLinkPayload({p: '/', affiliate: true,
    href: 'https://www.amazon.de/s?k=PRIVATE&tag=getecoback-21'}), null);
  assert.equal(shoppingLinkPayload({p: '/de/', affiliate: true,
    href: 'https://www.amazon.com/s?k=PRIVATE&tag=ecoback0d-20'}), null);
  for (const [item, exact] of Object.entries(SHOPPING_EXACT_ITEMS)) {
    const tuple = {event: 'affiliate_click', merchant: 'amazon.com', item, placement: 'card'};
    const href = `https://amazon.com/dp/${exact.asin}?tag=ecoback0d-20`;
    assert.equal(shoppingTupleAllowed({path: '/', ...tuple}), true, item);
    assert.equal(shoppingTupleAllowed({path: '/brands/labubu', ...tuple}), true, item);
    assert.deepEqual(shoppingLinkPayload({p: '/', href, item, placement: 'card', affiliate: true}),
      {p: '/', e: 'affiliate_click', r: 'https://amazon.com', item, placement: 'card'});
    assert.ok(shoppingMeasurement({p: '/', e: tuple.event, r: 'https://amazon.com', item, placement: 'card'}));
    assert.equal(shoppingTupleAllowed({path: '/de/', ...tuple}), false, item);
    assert.equal(shoppingLinkPayload({p: '/de/', href, item, placement: 'card', affiliate: true}), null);
    assert.equal(shoppingMeasurement({p: '/de/', e: tuple.event, r: 'https://amazon.com', item, placement: 'card'}), null);
  }
});

test('stored root-US item tuples and historical unlabelled German root clicks remain readable while /de/ rejects US exact items', () => {
  for (const item of Object.keys(SHOPPING_EXACT_ITEMS)) {
    const tuple = {path: '/', event: 'affiliate_click', merchant: 'amazon.com', item, placement: 'guide'};
    assert.equal(shoppingTupleAllowed(tuple), true);
    assert.equal(readShoppingTupleAllowed(tuple), true);
    assert.deepEqual(decodeShoppingRef(tuple.event, '/', `s1|amazon.com|${item}|guide`),
      {merchant: 'amazon.com', item, placement: 'guide'});
    assert.equal(readShoppingTupleAllowed({...tuple, path: '/de/shop'}), false);
    assert.equal(decodeShoppingRef(tuple.event, '/de/shop', `s1|amazon.com|${item}|guide`), null);
  }
  assert.deepEqual(decodeShoppingRef('affiliate_click', '/', 'amazon.de'),
    {merchant: 'amazon.de', item: 'unknown', placement: 'unknown'});
  assert.equal(readShoppingTupleAllowed({path: '/', event: 'affiliate_click', merchant: 'amazon.com', item: 'PRIVATE', placement: 'card'}), false);
  assert.equal(decodeShoppingRef('affiliate_click', '/', 's1|amazon.com|PRIVATE|card'), null);
});

test('real aggregate SQL retains 2026-11-08 US root tuples, 2026-11-15 DE root rows and new 2026-12-07 US collector ASIN tuples', () => {
  const db = new DatabaseSync(':memory:');
  try {
    db.exec('CREATE TABLE hits(d TEXT,path TEXT,lang TEXT,country TEXT,ref TEXT,ev TEXT); CREATE INDEX test_date ON hits(d)');
    const insert = db.prepare('INSERT INTO hits(d,path,lang,country,ref,ev) VALUES (?,?,?,?,?,?)');
    insert.run('2026-11-08', '/', 'en', 'US', 's1|amazon.com|niubee-risers|card', 'affiliate_click');
    insert.run('2026-11-14', '/', 'en', 'US', 's1|amazon.com|rub-4l|guide', 'affiliate_click');
    insert.run('2026-11-15', '/', 'de', 'DE', 'amazon.de', 'affiliate_click');
    insert.run('2026-11-15', '/', 'de', 'DE', '', '');
    insert.run('2026-11-14', '/de/', 'de', 'DE', 's1|ikea.com|blaliden|card', 'shopping_official_click');
    insert.run('2026-11-15', '/', 'en', 'US', 's1|amazon.com|popmart-labubu-1|card', 'affiliate_click');
    insert.run('2026-11-15', '/en/', 'en', 'US', 's1|amazon.com|niubee-risers|card', 'affiliate_click');
    const window = shoppingWindow(new Date('2026-11-16T00:00:00Z'));
    const rows = db.prepare(SHOPPING_QUERY).all(window.measuredWindow.start, window.measuredWindow.end_exclusive);
    const report = aggregateShopping(rows, window);
    assert.deepEqual(report.counts, {pageviews: 1, affiliate_clicks: 4, official_clicks: 1, compare_actions: 0});
    assert.equal(report.daily.find(row => row.item === 'niubee-risers').date, '2026-11-08');
    assert.equal(report.daily.find(row => row.item === 'rub-4l').date, '2026-11-14');
    assert.equal(report.daily.find(row => row.item === 'popmart-labubu-1').date, '2026-11-15');
    assert.ok(report.daily.some(row => row.date === '2026-11-15' && row.path === '/' && row.merchant === 'amazon.de'));
    assert.ok(report.daily.every(row => row.path !== '/en/'));
    assert.throws(() => aggregateShopping([{d: '2026-11-15', path: '/en/', country_code: 'US', ev: 'affiliate_click',
      merchant: 'amazon.com', item: 'niubee-risers', placement: 'card', n: 1}], window), /Invalid shopping aggregate/);
  } finally {db.close();}
});

test('new endpoint writes derive English root language and German /de/ language while rejecting cross-market metadata', async () => {
  assert.equal(langOf('/'), 'en');
  assert.equal(langOf('/de/'), 'de');
  assert.equal(langOf('/de/shop'), 'de');
  assert.equal(langOf('/shop'), 'en');
  const us = await record({p: '/', e: 'affiliate_click', r: 'https://amazon.com', item: 'popmart-labubu-1', placement: 'card'});
  assert.deepEqual(us[0].slice(1), ['/', 'en', '', 's1|amazon.com|popmart-labubu-1|card', 'affiliate_click']);
  const de = await record({p: '/de/', e: 'affiliate_click', r: 'https://amazon.de'});
  assert.deepEqual(de[0].slice(1), ['/de/', 'de', '', 'amazon.de', 'affiliate_click']);
  assert.deepEqual(await record({p: '/', e: 'affiliate_click', r: 'https://amazon.de', item: 'rub-4l', placement: 'card'}), []);
  assert.deepEqual(await record({p: '/de/', e: 'affiliate_click', r: 'https://amazon.com', item: 'niubee-risers', placement: 'card'}), []);
  assert.deepEqual(await record({p: '/en/', e: 'affiliate_click', r: 'https://amazon.com', item: 'niubee-risers', placement: 'card'}), []);
});

test('Root and localized cloud events retain fixed capability admission and QA/privacy exclusions', async () => {
  for (const e of ['collection_cloud_save', 'collection_cloud_restore', 'collection_cloud_delete']) {
    assert.equal(collectorEventAllowed(e, '/'), true);
    assert.equal(collectorEventAllowed(e, '/de/'), true);
    assert.equal(collectorEventAllowed(e, '/en/'), false);
    assert.equal(collectorEventAllowed(e, '/private'), false);
    const rows = await record({p: '/', e, r: ''});
    assert.equal(rows.length, 1);
    assert.equal(rows[0][2], 'en');
    for (const headers of [{'x-probe': '1'}, {dnt: '1'}, {'sec-gpc': '1'}, {'x-analytics-consent': 'denied'},
      {cookie: 'tds_analytics_choice_v1=denied'}])
      assert.deepEqual(await record({p: '/', e, r: ''}, headers), []);
    assert.deepEqual(await record({p: '/?__qa=1', e, r: ''}), []);
  }
});

test('humidity arrivals require the exact region, anchor and EcoBack origin and keep the same privacy gates', async () => {
  const payload = winterHumidityArrival(WINTER_HUMIDITY_PATH, WINTER_HUMIDITY_ANCHOR, 'https://www.getecoback.com');
  assert.deepEqual(payload, {p: WINTER_HUMIDITY_PATH, e: WINTER_HUMIDITY_EVENT, r: 'https://getecoback.com'});
  assert.deepEqual((await record(payload)).map(row => row.slice(1)), [[WINTER_HUMIDITY_PATH, 'de', '', 'getecoback.com', WINTER_HUMIDITY_EVENT]]);
  for (const ref of ['', 'https://getecoback.com.evil.test', 'https://getecoback.com/private'])
    assert.equal(winterHumidityArrival(WINTER_HUMIDITY_PATH, WINTER_HUMIDITY_ANCHOR, ref), null);
  assert.equal(winterHumidityArrival(WINTER_HUMIDITY_PATH, '#strommessung', payload.r), null);
  assert.equal(winterHumidityArrival('/shop/categories/smart-home', WINTER_HUMIDITY_ANCHOR, payload.r), null);
  for (const other of [{p: payload.p + '?x=1'}, {r: payload.r + '/private'}, {item: 'CUSTOM'}, {r: ''}])
    assert.deepEqual(await record({...payload, ...other}), []);
  for (const header of [{'x-probe': '1'}, {'sec-gpc': '1'}, {dnt: '1'}, {cookie: 'tds_analytics_choice_v1=denied'}])
    assert.deepEqual(await record(payload, header), []);
});
