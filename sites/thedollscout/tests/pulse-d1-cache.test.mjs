import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { onRequestGet } from '../functions/api/pulse.js';
import { DEFAULT_TTL_SECONDS } from '../lib/aggregate-cache.js';

function createMemCache() {
  const store = new Map();
  return {
    store,
    async match(req) {
      const hit = store.get(req.url);
      return hit ? hit.clone() : undefined;
    },
    async put(req, res) {
      store.set(req.url, res.clone());
    },
  };
}

function createSqliteHITS(db, queries) {
  return {
    prepare(sql) {
      return {
        _params: [],
        bind(...params) {
          this._params = params;
          return this;
        },
        async all() {
          queries.push(sql);
          return { results: db.prepare(sql).all(...this._params) };
        },
      };
    },
  };
}

test('thedollscout /api/pulse consolidates hits into 1 SQL scan and caches via DEFAULT_TTL_SECONDS=3600', async () => {
  assert.equal(DEFAULT_TTL_SECONDS, 3600);
  const db = new DatabaseSync(':memory:');
  db.exec(`
    CREATE TABLE hits (d TEXT, path TEXT, ref TEXT, ev TEXT);
    CREATE TABLE wb_orders (state TEXT);
  `);
  const today = new Date().toISOString().slice(0, 10);
  const ins = db.prepare('INSERT INTO hits (d, path, ref, ev) VALUES (?, ?, ?, ?)');
  ins.run(today, '/rarity', 'https://chatgpt.com/c/1', '');
  ins.run(today, '/rarity', 'https://chatgpt.com/c/2', '');
  ins.run(today, '/series', 'https://www.google.com/search?q=smiski', '');
  ins.run(today, '/brands/smiski', 'https://agiscorecard.com/', '');
  ins.run(today, '/brands/smiski', 'https://example.org/blog', '');
  ins.run(today, '/', '', '');
  ins.run(today, '/__ci/probe', 'https://chatgpt.com/', ''); // excluded
  ins.run('2026-08-29', '/old', 'https://chatgpt.com/', ''); // retired site excluded
  ins.run(today, '/brands/smiski', 'https://www.google.com/', 'affiliate_click');
  ins.run(today, '/brands/smiski', '', 'affiliate_click');
  ins.run(today, '/__ci/probe', '', 'affiliate_click'); // excluded
  db.prepare('INSERT INTO wb_orders (state) VALUES (?)').run('paid');
  db.prepare('INSERT INTO wb_orders (state) VALUES (?)').run('paid');

  const queries = [];
  const env = { HITS: createSqliteHITS(db, queries) };
  const cache = createMemCache();
  const prevCaches = globalThis.caches;
  globalThis.caches = { default: cache };
  const pending = [];
  const ctx = (url) => ({
    request: new Request(url),
    env,
    waitUntil: (p) => pending.push(p),
  });
  try {
    const res1 = await onRequestGet(ctx('https://thedollscout.com/api/pulse'));
    await Promise.all(pending.splice(0));
    assert.equal(res1.status, 200);
    assert.equal(res1.headers.get('x-tds-aggregate-cache'), 'miss');
    assert.equal(res1.headers.get('cache-control'), 'public, max-age=3600');
    const body = await res1.json();
    assert.equal(body.ok, true);
    assert.equal(body.human_pv, 6);
    assert.equal(body.ai_ref, 2);
    assert.equal(body.by_host['https://chatgpt.com/c/1'], 1);
    assert.equal(body.by_host['https://chatgpt.com/c/2'], 1);
    assert.equal(body.by_source.ai, 2);
    assert.equal(body.by_source.search, 1);
    assert.equal(body.by_source.fleet, 1);
    assert.equal(body.by_source.other, 1);
    assert.equal(body.by_source.direct, 1);
    assert.equal(body.by_search['google.com'], 1);
    assert.equal(body.by_fleet['agiscorecard.com'], 1);
    assert.equal(body.by_other['example.org'], 1);
    assert.equal(body.money.affiliate_click_28d, 2);
    assert.deepEqual(body.money.member_orders_by_state, { paid: 2 });

    const hitsQueries = queries.filter((q) => /FROM\s+hits\b/i.test(q));
    assert.equal(hitsQueries.length, 1, `expected exactly 1 hits query, got ${hitsQueries.length}`);

    const beforeHit = queries.length;
    const res2 = await onRequestGet(ctx('https://thedollscout.com/api/pulse?bust=1'));
    assert.equal(res2.status, 200);
    assert.equal(res2.headers.get('x-tds-aggregate-cache'), 'hit');
    assert.equal(queries.length, beforeHit, 'cache hit must issue 0 D1 queries');

    // Error must return no-store and not populate cache
    cache.store.clear();
    const errRes = await onRequestGet({
      request: new Request('https://thedollscout.com/api/pulse'),
      env: { HITS: { prepare() { throw new Error('d1 down'); } } },
      waitUntil: (p) => pending.push(p),
    });
    assert.equal(errRes.status, 500);
    assert.equal(errRes.headers.get('cache-control'), 'no-store');
    assert.equal(cache.store.size, 0);
  } finally {
    globalThis.caches = prevCaches;
  }
});
