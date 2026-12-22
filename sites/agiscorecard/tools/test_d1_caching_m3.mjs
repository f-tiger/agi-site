import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { skillshieldRoute, SKILLSHIELD_FUNNEL_EVENTS } from './skillshield/server.mjs';
import { markdownCanonical } from './analytics-worker/index.js';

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

function createSqliteD1(sqlDb, queries) {
  return {
    async exec(stmt) {
      queries.push(stmt);
      sqlDb.exec(stmt);
    },
    prepare(sql) {
      return {
        _params: [],
        bind(...params) {
          this._params = params;
          return this;
        },
        async first() {
          queries.push(sql);
          return sqlDb.prepare(sql).get(...this._params) ?? null;
        },
        async all() {
          queries.push(sql);
          return { results: sqlDb.prepare(sql).all(...this._params) };
        },
        async run() {
          queries.push(sql);
          sqlDb.prepare(sql).run(...this._params);
          return { success: true };
        },
      };
    },
  };
}

function createFixtureDb() {
  const db = new DatabaseSync(':memory:');
  db.exec(`
    CREATE TABLE events (
      ts INTEGER,
      day TEXT,
      name TEXT,
      location TEXT,
      label TEXT,
      path TEXT,
      ua_class TEXT
    );
    CREATE INDEX idx_events_name_day ON events(name, day);
    CREATE INDEX idx_events_name_loc_day ON events(name, location, day);
  `);
  const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  db.prepare(
    'INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (?,?,?,?,?,?,?)'
  ).run(Date.now(), yesterday, 'skillshield_scan_repo_own', 'skillshield', 'repo', '/skillshield', 'human');
  db.prepare(
    'INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (?,?,?,?,?,?,?)'
  ).run(Date.now(), yesterday, 'skillshield_scan_repo_own', 'skillshield', 'repo', '/skillshield', 'bot');
  db.prepare(
    'INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (?,?,?,?,?,?,?)'
  ).run(Date.now(), yesterday, 'ss_mcp_tool_completed', 'skillshield_mcp', 'tool:check_license_commercial_safety', '/api/skillshield/mcp', 'client_info:cursor');
  return { db, yesterday };
}

test('GET /api/skillshield/summary uses indexed IN query (no LIKE scan) and edge-caches via aggregateCache', async () => {
  const { db } = createFixtureDb();
  const queries = [];
  const d1 = createSqliteD1(db, queries);
  const cache = createMemCache();
  const prevCaches = globalThis.caches;
  globalThis.caches = { default: cache };
  const pending = [];
  const ctx = { waitUntil: (p) => pending.push(p) };
  try {
    const res1 = await skillshieldRoute(
      new Request('https://agiscorecard.com/api/skillshield/summary'),
      { EVENTS: d1 },
      ctx
    );
    await Promise.all(pending.splice(0));
    assert.equal(res1.status, 200);
    assert.equal(res1.headers.get('x-agi-aggregate-cache'), 'miss');
    const body1 = await res1.json();
    assert.equal(body1.ok, true);
    assert.ok(typeof body1.generated === 'string' && !Number.isNaN(Date.parse(body1.generated)));
    assert.equal(body1.browser_events_28d.skillshield_scan_repo_own, 1);

    const eventsQuery = queries.find((q) => q.includes('FROM events'));
    assert.ok(eventsQuery, 'expected events query');
    assert.ok(!/LIKE\s+'skillshield_%'/i.test(eventsQuery), 'must not use unindexed LIKE scan');
    assert.ok(/name\s+IN\s*\(/i.test(eventsQuery), 'must use explicit IN list');

    const plan = db
      .prepare('EXPLAIN QUERY PLAN ' + eventsQuery)
      .all(...SKILLSHIELD_FUNNEL_EVENTS, '2026-01-01', '2026-12-31')
      .map((r) => r.detail)
      .join(' | ');
    assert.ok(/SEARCH events USING INDEX idx_events_name_day/.test(plan), `expected idx_events_name_day plan, got: ${plan}`);

    const queryCountAfterCold = queries.length;
    const res2 = await skillshieldRoute(
      new Request('https://agiscorecard.com/api/skillshield/summary?bust=1'),
      { EVENTS: d1 },
      ctx
    );
    assert.equal(res2.status, 200);
    assert.equal(res2.headers.get('x-agi-aggregate-cache'), 'hit');
    assert.equal(queries.length, queryCountAfterCold, 'cache hit must issue 0 D1 queries');
    const body2 = await res2.json();
    assert.equal(body2.browser_events_28d.skillshield_scan_repo_own, 1);

    // Failure response must never be cached
    const errRes = await skillshieldRoute(
      new Request('https://agiscorecard.com/api/skillshield/summary'),
      { EVENTS: null },
      ctx
    );
    assert.equal(errRes.status, 200, 'already-cached key still returns cached healthy response');
    cache.store.clear();
    const errCold = await skillshieldRoute(
      new Request('https://agiscorecard.com/api/skillshield/summary'),
      { EVENTS: null },
      ctx
    );
    assert.equal(errCold.status, 503);
    assert.equal(errCold.headers.get('cache-control'), 'no-store');
    assert.equal(cache.store.size, 0, 'error must not populate cache');
  } finally {
    globalThis.caches = prevCaches;
  }
});

test('GET /api/skillshield/mcp-usage is edge-cached via aggregateCache and idx_events_name_loc_day covers mcp lookup', async () => {
  const { db, yesterday } = createFixtureDb();
  const queries = [];
  const d1 = createSqliteD1(db, queries);
  const cache = createMemCache();
  const prevCaches = globalThis.caches;
  globalThis.caches = { default: cache };
  const pending = [];
  const ctx = { waitUntil: (p) => pending.push(p) };
  try {
    const res1 = await skillshieldRoute(
      new Request('https://agiscorecard.com/api/skillshield/mcp-usage'),
      { EVENTS: d1 },
      ctx
    );
    await Promise.all(pending.splice(0));
    assert.equal(res1.status, 200);
    assert.equal(res1.headers.get('x-agi-aggregate-cache'), 'miss');
    const body1 = await res1.json();
    assert.equal(body1.ok, true);
    assert.equal(body1.groups.length, 1);
    assert.equal(body1.groups[0].day, yesterday);

    const mcpSql = queries.find((q) => q.includes("location = 'skillshield_mcp'"));
    const plan = db
      .prepare('EXPLAIN QUERY PLAN ' + mcpSql)
      .all('ss_mcp_tool_completed', 'ss_mcp_tool_invalid_input', 'ss_mcp_tool_unavailable', '2026-01-01', '2026-12-31')
      .map((r) => r.detail)
      .join(' | ');
    assert.ok(/SEARCH events USING INDEX idx_events_name/.test(plan) && !/\bSCAN events\b/.test(plan), `expected indexed search, got: ${plan}`);

    // Populate multi-location rows (matching production site_search across web + mcp) and ANALYZE
    const ins = db.prepare('INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (?,?,?,?,?,?,?)');
    for (let i = 0; i < 40; i++) {
      ins.run(Date.now(), yesterday, 'site_search', `web_loc_${i % 10}`, 'agi', '/', 'human');
    }
    ins.run(Date.now(), yesterday, 'site_search', 'mcp', 'agi', '/mcp', 'human');
    db.exec('ANALYZE');
    const locPlan = db
      .prepare("EXPLAIN QUERY PLAN SELECT COUNT(*) FROM events WHERE name IN ('site_search', 'mcp_tool_completed') AND location = 'mcp' AND day >= ?")
      .all('2026-01-01')
      .map((r) => r.detail)
      .join(' | ');
    assert.ok(/SEARCH events USING.*INDEX idx_events_name_loc_day/.test(locPlan), `expected idx_events_name_loc_day plan, got: ${locPlan}`);

    const afterCold = queries.length;
    const res2 = await skillshieldRoute(
      new Request('https://agiscorecard.com/api/skillshield/mcp-usage?noise=1'),
      { EVENTS: d1 },
      ctx
    );
    assert.equal(res2.status, 200);
    assert.equal(res2.headers.get('x-agi-aggregate-cache'), 'hit');
    assert.equal(queries.length, afterCold, 'warm mcp-usage hit must issue 0 D1 queries');
  } finally {
    globalThis.caches = prevCaches;
  }
});

test('markdownCanonical exempts both /skill.md and /SKILL.md', () => {
  assert.equal(markdownCanonical('/skill.md'), null);
  assert.equal(markdownCanonical('/SKILL.md'), null);
  assert.equal(markdownCanonical('/index.md'), '/');
  assert.equal(markdownCanonical('/progress-index.md'), '/progress-index');
});
