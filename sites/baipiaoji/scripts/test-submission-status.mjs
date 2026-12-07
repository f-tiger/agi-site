#!/usr/bin/env node
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { onRequestGet, normalizeLookupTarget } from '../functions/api/submission-status.js';

function createD1(db) {
  return {
    prepare(sql) {
      const run = async (params) => {
        const stmt = db.prepare(sql);
        const rows = stmt.all(...params);
        return { success: true, results: rows };
      };
      return {
        bind(...params) {
          return {
            all: () => run(params),
            first: async () => (await run(params)).results[0] ?? null,
          };
        },
        all: () => run([]),
        first: async () => (await run([])).results[0] ?? null,
      };
    },
  };
}

const db = new DatabaseSync(':memory:');
db.exec(`
  CREATE TABLE submissions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    url TEXT NOT NULL,
    note TEXT DEFAULT '',
    email TEXT DEFAULT '',
    country TEXT DEFAULT '',
    created TEXT DEFAULT '',
    status TEXT DEFAULT 'new'
  );
`);
db.prepare('INSERT INTO submissions (name, url, note, email, country, created, status) VALUES (?, ?, ?, ?, ?, ?, ?)').run(
  'PostCliq',
  'https://postcliq.com/?utm_source=baipiaoji&utm_medium=directory&utm_campaign=mcp',
  'Private founder note',
  'founder@postcliq.com',
  'AU',
  '2026-12-07',
  'new'
);
db.prepare('INSERT INTO submissions (name, url, note, email, country, created, status) VALUES (?, ?, ?, ?, ?, ?, ?)').run(
  '__ci_probe',
  'https://ci-probe-tool.io/',
  'CI row',
  'ci@ci-probe-tool.io',
  'US',
  '2026-12-07',
  'new'
);

const env = {
  HITS: createD1(db),
  ASSETS: {
    async fetch() {
      return new Response(
        JSON.stringify({
          tools: [{ slug: 'kimi', name: 'Kimi', official_url: 'https://kimi.moonshot.cn/' }],
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    },
  },
};

// 1. SSRF / private host rejections
assert.equal(normalizeLookupTarget('http://127.0.0.1/admin'), null);
assert.equal(normalizeLookupTarget('https://localhost:3000'), null);
assert.equal(normalizeLookupTarget('https://internal.local'), null);

const badRes = await onRequestGet({
  request: new Request('https://baipiaoji.com/api/submission-status?url=http://127.0.0.1'),
  env,
});
assert.equal(badRes.status, 400);

// 2. Listed tool match
const listedRes = await onRequestGet({
  request: new Request('https://baipiaoji.com/api/submission-status?url=kimi.moonshot.cn'),
  env,
});
assert.equal(listedRes.status, 200);
const listedJson = await listedRes.json();
assert.equal(listedJson.state, 'listed');
assert.equal(listedJson.slug, 'kimi');

// 3. Queued D1 match with UTM normalization & strict zero-PII
const queuedRes = await onRequestGet({
  request: new Request('https://baipiaoji.com/api/submission-status?url=https://www.postcliq.com/pricing'),
  env,
});
assert.equal(queuedRes.status, 200);
const queuedRaw = await queuedRes.text();
assert.ok(!queuedRaw.includes('founder@postcliq.com'), 'Must never leak email PII');
assert.ok(!queuedRaw.includes('Private founder note'), 'Must never leak submission note');
const queuedJson = JSON.parse(queuedRaw);
assert.equal(queuedJson.state, 'queued');
assert.equal(queuedJson.created_month, '2026-12');
assert.equal(queuedJson.origin, 'https://www.postcliq.com');

// 4. Prefix domain must not false-match another domain (postcliq.com.evil.io != postcliq.com)
const prefixRes = await onRequestGet({
  request: new Request('https://baipiaoji.com/api/submission-status?url=https://postcliq.com.evil.io'),
  env,
});
const prefixJson = await prefixRes.json();
assert.equal(prefixJson.state, 'not_found');

// 5. __ci rows excluded
const ciRes = await onRequestGet({
  request: new Request('https://baipiaoji.com/api/submission-status?url=https://ci-probe-tool.io'),
  env,
});
assert.equal((await ciRes.json()).state, 'not_found');

// 6. http:// input canonicalizes cleanly to https:// origin
assert.deepEqual(normalizeLookupTarget('http://zapmatte.com/pricing'), {
  origin: 'https://zapmatte.com',
  host: 'zapmatte.com',
  bareHost: 'zapmatte.com',
});

console.log('PASS test-submission-status (listed, queued, UTM match, SSRF block, zero-PII)');
