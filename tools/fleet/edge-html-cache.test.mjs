import test from 'node:test';
import assert from 'node:assert/strict';
import {
  ACTIVE_HTML_CACHE_CONTROL,
  HIBERNATED_HTML_CACHE_CONTROL,
  isCacheablePublicHtmlRequest,
  isCacheablePublicHtmlResponse,
  withEdgeHtmlCache,
} from './edge-html-cache.mjs';
import {SHIELD_HEADER} from '../fleet-analytics/shield.mjs';

const HUMAN_UA = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36';

function req(url, {method = 'GET', headers = {}} = {}) {
  return new Request(url, {
    method,
    headers: {'user-agent': HUMAN_UA, accept: 'text/html,application/xhtml+xml', ...headers},
  });
}

function makeCache() {
  const store = new Map();
  return {
    store,
    async match(k) {
      const v = store.get(k.url);
      return v ? v.clone() : undefined;
    },
    async put(k, res) {
      store.set(k.url, res.clone());
    },
  };
}

test('allows clean anonymous human GET HTML requests on public paths', () => {
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/')), true);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/guide/was-bedeutet-btu.html')), true);
  assert.equal(isCacheablePublicHtmlRequest(req('https://agiscorecard.com/how-close-is-agi')), true);
});

test('bypasses private/auth/API/member/jarvis/DPP/analytics-assets paths', () => {
  for (const path of [
    '/api/pulse',
    '/auth/account',
    '/account',
    '/en/account',
    '/members.html',
    '/en/members.html',
    '/it/members.html',
    '/jarvis',
    '/zh/jarvis',
    '/discuss/account',
    '/analytics-assets/frame.html',
    '/01/04260000000012',
    '/p/demo',
    '/e',
    '/mcp',
    '/mcp/v1',
  ]) {
    assert.equal(isCacheablePublicHtmlRequest(req('https://agiscorecard.com' + path)), false, path);
  }
});

test('bypasses query strings, probes, cookies, markdown negotiation, POST, and bot-shielded requests', () => {
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/?__probe=1')), false);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/?ci=1')), false);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/', {method: 'POST'})), false);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/', {headers: {'x-probe': '1'}})), false);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/', {headers: {cookie: 'fleet_session=abc'}})), false);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/', {headers: {accept: 'text/markdown'}})), false);
  assert.equal(isCacheablePublicHtmlRequest(req('https://getecoback.com/', {headers: {'user-agent': 'GPTBot/1.0'}})), false);
});

test('never caches responses with Set-Cookie, no-store, non-HTML, or Analytics Shield header', () => {
  assert.equal(isCacheablePublicHtmlResponse(new Response('<h1>ok</h1>', {headers: {'content-type': 'text/html'}})), true);
  assert.equal(isCacheablePublicHtmlResponse(new Response('<h1>ok</h1>', {headers: {'content-type': 'text/html', 'cache-control': 'no-store'}})), false);
  assert.equal(isCacheablePublicHtmlResponse(new Response('<h1>ok</h1>', {headers: {'content-type': 'text/html', 'set-cookie': 'a=1'}})), false);
  assert.equal(isCacheablePublicHtmlResponse(new Response('<h1>ok</h1>', {headers: {'content-type': 'text/html', [SHIELD_HEADER]: 'bot'}})), false);
  assert.equal(isCacheablePublicHtmlResponse(new Response('{}', {headers: {'content-type': 'application/json'}})), false);
});

test('withEdgeHtmlCache populates cache on MISS and serves HIT without re-invoking origin', async () => {
  const cacheStore = makeCache();
  let calls = 0;
  const compute = async () => {
    calls += 1;
    return new Response('<html><body>hello</body></html>', {
      status: 200,
      headers: {'content-type': 'text/html; charset=utf-8'},
    });
  };
  const r1 = await withEdgeHtmlCache(req('https://agiscorecard.com/how-close-is-agi'), null, compute, {
    cacheStore,
    cacheControl: ACTIVE_HTML_CACHE_CONTROL,
    cacheKeyPrefix: 'agi-v1',
  });
  assert.equal(calls, 1);
  assert.equal(r1.headers.get('X-Fleet-Edge-Cache'), 'MISS');
  assert.equal(r1.headers.get('cache-control'), ACTIVE_HTML_CACHE_CONTROL);
  assert.equal(await r1.text(), '<html><body>hello</body></html>');

  const r2 = await withEdgeHtmlCache(req('https://agiscorecard.com/how-close-is-agi'), null, compute, {
    cacheStore,
    cacheControl: ACTIVE_HTML_CACHE_CONTROL,
    cacheKeyPrefix: 'agi-v1',
  });
  assert.equal(calls, 1, 'second request should be served from cache without recomputing');
  assert.equal(r2.headers.get('X-Fleet-Edge-Cache'), 'HIT');
  assert.equal(await r2.text(), '<html><body>hello</body></html>');

  // Probe request must bypass cache and hit origin directly
  const r3 = await withEdgeHtmlCache(req('https://agiscorecard.com/how-close-is-agi?__probe=1'), null, compute, {
    cacheStore,
    cacheControl: HIBERNATED_HTML_CACHE_CONTROL,
    cacheKeyPrefix: 'agi-v1',
  });
  assert.equal(calls, 2, 'probe request must bypass edge HTML cache');
  assert.equal(r3.headers.get('X-Fleet-Edge-Cache'), null);
});
