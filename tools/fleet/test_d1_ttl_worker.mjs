import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { handleD1TtlRequest } from './d1-ttl-worker.mjs';

function makeD1Adapter(sqliteDb) {
  return {
    prepare(sql) {
      return {
        _params: [],
        bind(...args) {
          this._params = args;
          return this;
        },
        async first() {
          return sqliteDb.prepare(sql).get(...this._params) || null;
        },
        async all() {
          return { results: sqliteDb.prepare(sql).all(...this._params) };
        },
        async run() {
          const info = sqliteDb.prepare(sql).run(...this._params);
          return { meta: { changes: Number(info.changes || 0) } };
        },
      };
    },
  };
}

test('handleD1TtlRequest enforces POST, secret configuration, bearer auth, rollup parity, and idempotency', async () => {
  const sqlite = new DatabaseSync(':memory:');
  sqlite.exec(`
    CREATE TABLE hits (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT, country TEXT, ref TEXT, ev TEXT DEFAULT '');
    CREATE TABLE bot_daily (d TEXT NOT NULL, bot TEXT NOT NULL, path TEXT NOT NULL, country TEXT NOT NULL DEFAULT '', n INTEGER NOT NULL DEFAULT 0, PRIMARY KEY (d, bot, path, country)) WITHOUT ROWID;
    CREATE TABLE submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL);
    INSERT INTO submissions (name) VALUES ('protected');
    INSERT INTO hits (d, path, lang, country, ev) VALUES
      ('2026-08-15', '/', 'zh', 'CN', ''),
      ('2026-08-15', '/', 'zh', 'CN', ''),
      ('2026-12-18', '/', 'zh', 'US', '');
    INSERT INTO bot_daily VALUES
      ('2026-09-01', 'gptbot', '/', 'US', 30),
      ('2026-09-01', 'gptbot', '/en', 'US', 12),
      ('2026-12-18', 'gptbot', '/', 'US', 7);
  `);
  const d1 = makeD1Adapter(sqlite);
  const secret = 'a'.repeat(40);

  // 1. Reject GET, unconfigured, and bad bearer
  const rGet = await handleD1TtlRequest(new Request('https://baipiaoji.com/api/d1-ttl', { method: 'GET' }), { D1_TTL_CRON_SECRET: secret }, 'baipiaoji-hits', d1);
  assert.equal(rGet.status, 405);
  const rUnconf = await handleD1TtlRequest(new Request('https://baipiaoji.com/api/d1-ttl', { method: 'POST' }), {}, 'baipiaoji-hits', d1);
  assert.equal(rUnconf.status, 503);
  const rUnauth = await handleD1TtlRequest(
    new Request('https://baipiaoji.com/api/d1-ttl', { method: 'POST', headers: { Authorization: 'Bearer wrong' } }),
    { D1_TTL_CRON_SECRET: secret },
    'baipiaoji-hits',
    d1,
  );
  assert.equal(rUnauth.status, 401);

  // 2. Dry run defaults to zero full-table COUNT(*) scans (null counts), leaves tables untouched
  const rDry = await handleD1TtlRequest(
    new Request('https://baipiaoji.com/api/d1-ttl', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ dry_run: true }),
    }),
    { D1_TTL_CRON_SECRET: secret },
    'baipiaoji-hits',
    d1,
  );
  assert.equal(rDry.status, 200);
  const dryBody = await rDry.json();
  assert.equal(dryBody.ok, true);
  assert.equal(dryBody.results[0].rows_deleted, 0);
  assert.equal(dryBody.results[0].before_rows, null);
  assert.equal(dryBody.results[0].expired_rows_before, null);
  assert.equal(dryBody.results[0].days_selected, 1);

  // 2b. Explicit include_counts returns exact before/expired counts for manual audits
  const rDryCounts = await handleD1TtlRequest(
    new Request('https://baipiaoji.com/api/d1-ttl', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ dry_run: true, include_counts: true }),
    }),
    { D1_TTL_CRON_SECRET: secret },
    'baipiaoji-hits',
    d1,
  );
  assert.equal(rDryCounts.status, 200);
  const dryCountsBody = await rDryCounts.json();
  assert.equal(dryCountsBody.results[0].expired_rows_before, 2);

  // 3. Apply rolls up daily aggregates, deletes expired rows, preserves recent & protected tables
  const rApply = await handleD1TtlRequest(
    new Request('https://baipiaoji.com/api/d1-ttl', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ apply: true, include_counts: true }),
    }),
    { D1_TTL_CRON_SECRET: secret },
    'baipiaoji-hits',
    d1,
  );
  assert.equal(rApply.status, 200);
  const applyBody = await rApply.json();
  assert.equal(applyBody.results[0].rows_deleted, 2);
  assert.equal(applyBody.results[0].after_rows, 1);
  assert.equal(applyBody.results[1].rows_deleted, 2);
  assert.equal(applyBody.results[1].after_rows, 1);
  assert.equal(sqlite.prepare("SELECT SUM(n) AS s FROM bot_daily_archive WHERE bot='gptbot'").get().s, 42);
  assert.equal(sqlite.prepare('SELECT COUNT(*) AS c FROM submissions').get().c, 1);

  // 4. Rerun is idempotent 0-delete no-op (and skips COUNT(*) by default)
  const rAgain = await handleD1TtlRequest(
    new Request('https://baipiaoji.com/api/d1-ttl', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ apply: true }),
    }),
    { D1_TTL_CRON_SECRET: secret },
    'baipiaoji-hits',
    d1,
  );
  assert.equal(rAgain.status, 200);
  const againBody = await rAgain.json();
  assert.equal(againBody.results[0].rows_deleted, 0);
  assert.equal(againBody.results[0].after_rows, null);
  assert.equal(againBody.results[1].rows_deleted, 0);
});
