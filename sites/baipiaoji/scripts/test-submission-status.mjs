#!/usr/bin/env node
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import {
  BADGE_VERIFY_COOLDOWN_MS,
  handleBadgeVerification,
  inspectBaipiaojiBacklink,
  normalizeLookupTarget,
  onRequestGet,
} from '../functions/api/submission-status.js';

function createD1(db) {
  return {
    prepare(sql) {
      const execAll = async (params) => {
        const stmt = db.prepare(sql);
        const rows = stmt.all(...params);
        return { success: true, results: rows };
      };
      const execRun = async (params) => {
        const stmt = db.prepare(sql);
        stmt.run(...params);
        return { success: true };
      };
      return {
        bind(...params) {
          return {
            all: () => execAll(params),
            first: async () => (await execAll(params)).results[0] ?? null,
            run: () => execRun(params),
          };
        },
        all: () => execAll([]),
        first: async () => (await execAll([])).results[0] ?? null,
        run: () => execRun([]),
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
  CREATE TABLE hits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    d TEXT NOT NULL,
    path TEXT NOT NULL,
    lang TEXT,
    country TEXT,
    ref TEXT,
    ev TEXT DEFAULT ''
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
assert.equal(queuedJson.badge_verified, false);
assert.equal(queuedJson.queue_track, 'standard_free_30d_nofollow');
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

// 7. Pure HTML backlink parser checks (comments, robots nofollow, link nofollow, valid dofollow)
assert.equal(
  inspectBaipiaojiBacklink('<!-- <a href="https://baipiaoji.com">BaiPiaoJi</a> -->').found,
  false
);
assert.equal(
  inspectBaipiaojiBacklink('<meta name="robots" content="index, nofollow"><a href="https://baipiaoji.com">BPJ</a>')
    .reason,
  'page_robots_nofollow'
);
assert.equal(
  inspectBaipiaojiBacklink('<a href="https://baipiaoji.com/" rel="noopener nofollow">Verified Free Tier</a>')
    .reason,
  'nofollow_present'
);
assert.equal(
  inspectBaipiaojiBacklink(
    '<footer><a href="https://baipiaoji.com/?utm_source=partner_badge" rel="noopener">Verified Free Tier on BaiPiaoJi</a></footer>'
  ).dofollow,
  true
);

// 8. POST reverse-badge verifier: SSRF guard, unsubmitted 404, rate-limit, cross-domain redirect block, and verified upgrade
const ssrfPost = await handleBadgeVerification({
  request: new Request('https://baipiaoji.com/api/submission-status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'http://169.254.169.254/latest/meta-data/' }),
  }),
  env,
  fetchImpl: async () => {
    throw new Error('SSRF target must never be fetched');
  },
});
assert.equal(ssrfPost.status, 400);

const unsubPost = await handleBadgeVerification({
  request: new Request('https://baipiaoji.com/api/submission-status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://never-submitted.app' }),
  }),
  env,
  fetchImpl: async () => {
    throw new Error('Unsubmitted domains must not trigger outbound fetches');
  },
});
assert.equal(unsubPost.status, 404);

let t0 = 1_800_000_000_000;
// First attempt: has rel="nofollow" -> fails honestly
const nofollowPost = await handleBadgeVerification({
  request: new Request('https://baipiaoji.com/api/submission-status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://postcliq.com' }),
  }),
  env,
  nowMs: t0,
  fetchImpl: async () =>
    new Response('<a href="https://baipiaoji.com" rel="nofollow">BaiPiaoJi</a>', { status: 200 }),
});
const nfJson = await nofollowPost.json();
assert.equal(nfJson.ok, true);
assert.equal(nfJson.verified, false);
assert.equal(nfJson.reason, 'nofollow_present');

// Immediate retry within cooldown -> 429 rate_limited
const rlPost = await handleBadgeVerification({
  request: new Request('https://baipiaoji.com/api/submission-status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://postcliq.com' }),
  }),
  env,
  nowMs: t0 + 5_000,
  fetchImpl: async () => {
    throw new Error('Rate-limited retry must not fetch');
  },
});
assert.equal(rlPost.status, 429);

// Cross-domain redirect attempt after cooldown -> blocked
t0 += BADGE_VERIFY_COOLDOWN_MS + 1_000;
const xdomPost = await handleBadgeVerification({
  request: new Request('https://baipiaoji.com/api/submission-status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://postcliq.com' }),
  }),
  env,
  nowMs: t0,
  fetchImpl: async () =>
    new Response(null, { status: 302, headers: { Location: 'https://other-site.com/' } }),
});
assert.equal((await xdomPost.json()).reason, 'cross_domain_redirect_blocked');

// Valid dofollow footer badge after cooldown -> marks badge_verified_at & logs 1 zero-PII hit
t0 += BADGE_VERIFY_COOLDOWN_MS + 1_000;
const okPost = await handleBadgeVerification({
  request: new Request('https://baipiaoji.com/api/submission-status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://postcliq.com' }),
  }),
  env,
  nowMs: t0,
  fetchImpl: async () =>
    new Response(
      '<html><body><footer><a href="https://baipiaoji.com/?utm_source=partner_badge" rel="noopener">Verified Free Tier on BaiPiaoJi</a></footer></body></html>',
      { status: 200 }
    ),
});
const okPostRaw = await okPost.text();
assert.ok(!okPostRaw.includes('founder@postcliq.com'));
const okPostJson = JSON.parse(okPostRaw);
assert.equal(okPostJson.ok, true);
assert.equal(okPostJson.verified, true);
assert.equal(okPostJson.queue_track, 'badge_priority_7d_dofollow');

// Subsequent GET reflects upgraded 7-day priority + dofollow track
const upgradedGet = await (
  await onRequestGet({
    request: new Request('https://baipiaoji.com/api/submission-status?url=https://postcliq.com'),
    env,
  })
).json();
assert.equal(upgradedGet.badge_verified, true);
assert.equal(upgradedGet.queue_track, 'badge_priority_7d_dofollow');
assert.equal(
  db.prepare("SELECT COUNT(*) AS n FROM hits WHERE path = '/biz/badge/verified' AND ev = 'biz'").get().n,
  1
);

console.log('PASS test-submission-status (listed, queued, reverse-badge verifier, SSRF, rate-limit, zero-PII)');
