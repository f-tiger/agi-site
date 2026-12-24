import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';

import { handleDispatchChanges } from '../functions/api/dispatch-changes.js';
import { onRequestGet as unsubGet, onRequestPost as unsubPost } from '../functions/api/unsubscribe.js';
import { onRequestPost as submitPost } from '../functions/api/submit.js';
import {
  dispatchAbandonedAdDraftRescue,
  onRequestPost as adDraftPost,
} from '../functions/api/ad-draft.js';
import { ensure as ensureAdCommerce } from '../lib/ad-commerce.js';
import {
  ACCOUNT_COOKIE,
  ensureAccounts,
  hash,
  issueSession,
  now,
} from '../lib/free-account.js';

function createSqliteD1() {
  const sql = new DatabaseSync(':memory:');
  return {
    sql,
    prepare(query) {
      return {
        args: [],
        query,
        bind(...a) {
          this.args = a;
          return this;
        },
        async first() {
          return sql.prepare(query).get(...this.args) || null;
        },
        async all() {
          return { results: sql.prepare(query).all(...this.args) };
        },
        async run() {
          const info = sql.prepare(query).run(...this.args);
          return { meta: { changes: info.changes } };
        },
      };
    },
    async batch(items) {
      sql.exec('BEGIN');
      try {
        const out = [];
        for (const s of items) {
          const info = sql.prepare(s.query).run(...s.args);
          out.push({ meta: { changes: info.changes } });
        }
        sql.exec('COMMIT');
        return out;
      } catch (e) {
        sql.exec('ROLLBACK');
        throw e;
      }
    },
  };
}

function createSubsAndWatchesTables(db) {
  db.sql.exec(`
    CREATE TABLE IF NOT EXISTS watches (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      hook TEXT NOT NULL,
      slugs TEXT NOT NULL,
      tier TEXT NOT NULL DEFAULT 'free',
      token TEXT NOT NULL,
      created TEXT NOT NULL,
      last_sent TEXT DEFAULT '',
      fails INTEGER NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS subs (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      email TEXT NOT NULL UNIQUE,
      lang TEXT DEFAULT 'zh',
      src TEXT DEFAULT '',
      tools TEXT DEFAULT '',
      country TEXT DEFAULT '',
      created TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'pending',
      token TEXT NOT NULL
    );
  `);
}

async function seedFounderAccount(env, { id, username, email, emailVerified = 1, qa = 0 }) {
  await ensureAccounts(env);
  const t = now();
  await env.HITS.prepare(
    'INSERT INTO free_accounts (id, username, password_hash, recovery_hash, session_version, created, updated, qa) VALUES (?,?,?,?,1,?,?,?)'
  ).bind(id, username, 'scrypt-v1$00000000000000000000000000000000$' + '0'.repeat(64), hash('rec-' + id), t, t, qa).run();
  await env.HITS.prepare(
    'INSERT INTO free_account_identities (account_id, email, display_name, display_key, email_verified, email_verified_at) VALUES (?,?,?,?,?,?)'
  ).bind(id, email, username, username.toLowerCase(), emailVerified, emailVerified ? t : null).run();
  const sessionToken = await issueSession(env, { id, session_version: 1 });
  return `${ACCOUNT_COOKIE}=${sessionToken}`;
}

test('F17 Part 1: dispatch-changes sends opt-in Resend alerts to subs with RFC 8058 headers, idempotency, CI exclusion, and One-Click unsubscribe', async () => {
  const db = createSqliteD1();
  createSubsAndWatchesTables(db);

  // Seed diverse subs rows: pending (from subscribe.js), active EN, unsub, CI self-test, blocked
  db.sql.prepare(
    'INSERT INTO subs (email, lang, src, tools, country, created, status, token) VALUES (?,?,?,?,?,?,?,?)'
  ).run('alice@example.org', 'zh', '/tools/deepseek', 'deepseek', 'US', '2026-12-19', 'pending', 'tokalice1234567890abcdef');
  db.sql.prepare(
    'INSERT INTO subs (email, lang, src, tools, country, created, status, token) VALUES (?,?,?,?,?,?,?,?)'
  ).run('bob@example.org', 'en', '/en/changes', '', 'US', '2026-12-19', 'active', 'tokbob1234567890abcdefgh');
  db.sql.prepare(
    'INSERT INTO subs (email, lang, src, tools, country, created, status, token) VALUES (?,?,?,?,?,?,?,?)'
  ).run('optedout@example.org', 'en', '/en/', 'deepseek', 'US', '2026-12-18', 'unsub', 'tokunsub1234567890abcdef');
  db.sql.prepare(
    'INSERT INTO subs (email, lang, src, tools, country, created, status, token) VALUES (?,?,?,?,?,?,?,?)'
  ).run('ci-selftest@baipiaoji.com', 'ci', '/__ci', 'deepseek', 'US', '2026-12-18', 'pending', 'tokci1234567890abcdefghi');

  const zhChanges = {
    changes: [
      {
        date: '2026-12-21',
        slug: 'deepseek',
        name: 'DeepSeek',
        kind: 'changed',
        fields_changed: ['quota'],
        current_quota: '50 req/day',
        checked: '2026-12-21',
        page: 'https://baipiaoji.com/tools/deepseek.html',
      },
      {
        date: '2026-12-10',
        slug: 'old-tool',
        name: 'OldTool',
        kind: 'changed',
        fields_changed: ['quota'],
        current_quota: '10 req/day',
        checked: '2026-12-10',
        page: 'https://baipiaoji.com/tools/old-tool.html',
      },
    ],
  };
  const enChanges = {
    changes: [
      {
        date: '2026-12-21',
        slug: 'deepseek',
        name: 'DeepSeek EN',
        kind: 'changed',
        fields_changed: ['quota'],
        current_quota: '50 req/day free',
        checked: '2026-12-21',
        page: 'https://baipiaoji.com/en/tools/deepseek.html',
      },
    ],
  };

  const sentMails = [];
  const mockFetch = async (url, opt = {}) => {
    sentMails.push({ url: String(url), opt, body: JSON.parse(opt.body) });
    return Response.json({ id: `re_msg_${sentMails.length}` }, { status: 200 });
  };

  const dispatchSecret = 'unit_test_dispatch_watch_secret_0123456789abcdef';
  const env = {
    HITS: db,
    ADS_WATCH_SECRET: dispatchSecret,
    RESEND_API_KEY: 're_test_unit_key_f17',
    ACCOUNT_MAIL_FROM: 'BaiPiaoJi <verify@baipiaoji.com>',
    ASSETS: {
      async fetch(u) {
        const p = new URL(String(u)).pathname;
        if (p === '/en/changes.json') return Response.json(enChanges);
        return Response.json(zhChanges);
      },
    },
  };

  const res1 = await handleDispatchChanges({
    request: new Request('https://baipiaoji.com/api/dispatch-changes', {
      method: 'POST',
      headers: { Authorization: `Bearer ${dispatchSecret}` },
    }),
    env,
    fetchImpl: mockFetch,
  });
  assert.equal(res1.status, 200);
  assert.equal(res1.headers.get('cache-control'), 'no-store');
  const body1 = await res1.json();
  assert.equal(body1.ok, true);
  assert.equal(body1.subs_sent, 2);
  assert.equal(body1.subs_failed, 0);
  assert.equal(body1.subs_mode, 'active_resend');
  assert.equal(JSON.stringify(body1).includes('alice@example.org'), false, 'zero PII in JSON response');

  assert.equal(sentMails.length, 2);
  assert.deepEqual(sentMails.map((m) => m.body.to[0]).sort(), ['alice@example.org', 'bob@example.org']);
  for (const m of sentMails) {
    assert.equal(m.url, 'https://api.resend.com/emails');
    assert.equal(m.opt.redirect, 'manual');
    assert.match(m.body.headers['List-Unsubscribe'], /^<https:\/\/baipiaoji\.com\/api\/unsubscribe\?t=[a-z0-9]+>$/i);
    assert.equal(m.body.headers['List-Unsubscribe-Post'], 'List-Unsubscribe=One-Click');
    assert.ok(m.opt.headers['Idempotency-Key'].startsWith('bpj-sub-change-'));
  }

  // Second run must be idempotent (0 new emails)
  const res2 = await handleDispatchChanges({
    request: new Request('https://baipiaoji.com/api/dispatch-changes', {
      method: 'POST',
      headers: { Authorization: `Bearer ${dispatchSecret}` },
    }),
    env,
    fetchImpl: mockFetch,
  });
  const body2 = await res2.json();
  assert.equal(body2.ok, true);
  assert.equal(body2.subs_sent, 0);
  assert.equal(sentMails.length, 2);

  // GET /api/unsubscribe?t=... must redirect 302 with no-store and NOT mutate D1 (prefetch-safe)
  const getRes = await unsubGet({
    request: new Request('https://baipiaoji.com/api/unsubscribe?t=tokalice1234567890abcdef', { method: 'GET' }),
  });
  assert.equal(getRes.status, 302);
  assert.equal(getRes.headers.get('Cache-Control'), 'no-store');
  assert.equal(getRes.headers.get('Location'), 'https://baipiaoji.com/unsubscribe?t=tokalice1234567890abcdef');
  assert.equal(db.sql.prepare('SELECT status FROM subs WHERE email = ?').get('alice@example.org').status, 'pending');

  // RFC 8058 One-Click POST with application/x-www-form-urlencoded + ?t= query token MUST unsubscribe
  const postRes = await unsubPost({
    request: new Request('https://baipiaoji.com/api/unsubscribe?t=tokalice1234567890abcdef', {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: 'List-Unsubscribe=One-Click',
    }),
    env,
  });
  assert.equal(postRes.status, 200);
  assert.equal(postRes.headers.get('Cache-Control'), 'no-store');
  assert.deepEqual(await postRes.json(), { ok: true, code: 'done' });
  assert.equal(db.sql.prepare('SELECT status FROM subs WHERE email = ?').get('alice@example.org').status, 'unsub');
});

test('F17 Part 2A: submit.js sends 0-sec transactional receipt ONLY to authenticated email-verified OAuth users, ZERO emails for anon or unverified', async () => {
  const db = createSqliteD1();
  const receiptCalls = [];
  const env = {
    HITS: db,
    RESEND_API_KEY: 're_test_submit_receipt_key',
    ACCOUNT_MAIL_FROM: 'BaiPiaoJi <verify@baipiaoji.com>',
    TURNSTILE_SECRET_KEY: 'ts_unit_secret',
    __TURNSTILE_FETCH: async () => Response.json({ success: true, hostname: 'baipiaoji.com', action: 'tool_submit' }),
    __SUBMIT_RECEIPT_FETCH: async (url, opt = {}) => {
      receiptCalls.push({ url: String(url), opt, body: JSON.parse(opt.body) });
      return Response.json({ id: 're_receipt_1' }, { status: 200 });
    },
  };

  // 1. Unauthenticated Turnstile submission supplying b.email -> 401 auth_required_for_free_queue & ZERO cold email!
  const pendingPromises = [];
  const anonReq = () =>
    new Request('https://baipiaoji.com/api/submit', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36',
      },
      body: JSON.stringify({
        name: 'Anon Tool',
        url: 'https://anon-tool.example.com',
        email: 'cold-lead@example.com',
        _t: 4000,
        cf_turnstile_response: 'valid-token',
      }),
    });
  const anonBlockedRes = await submitPost({
    request: anonReq(),
    env,
    waitUntil(p) { pendingPromises.push(p); },
  });
  assert.equal(anonBlockedRes.status, 401);
  assert.equal((await anonBlockedRes.json()).code, 'auth_required_for_free_queue');

  // Even under explicit legacy BPJ_ALLOW_ANON_FREE_SUBMIT='1', unauthenticated row must NEVER receive an email
  const anonRes = await submitPost({
    request: anonReq(),
    env: { ...env, BPJ_ALLOW_ANON_FREE_SUBMIT: '1' },
    waitUntil(p) { pendingPromises.push(p); },
  });
  assert.equal(anonRes.status, 200);
  const anonBody = await anonRes.json();
  assert.equal(anonBody.ok, true);
  assert.equal(anonBody.receipt_queued, false);
  await Promise.all(pendingPromises);
  assert.equal(receiptCalls.length, 0, 'Unauthenticated /submit row must NEVER receive an email');

  // 2. Logged-in but UNVERIFIED founder (email_verified=0) -> ZERO email!
  const unverifiedCookie = await seedFounderAccount(env, {
    id: 'acc_unverified_1',
    username: 'founder_unverified',
    email: 'unverified@example.com',
    emailVerified: 0,
  });
  const unvRes = await submitPost({
    request: new Request('https://baipiaoji.com/api/submit', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Cookie: unverifiedCookie,
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36',
      },
      body: JSON.stringify({
        name: 'Unverified Tool',
        url: 'https://unverified-tool.example.com',
        _t: 4000,
        cf_turnstile_response: 'valid-token',
      }),
    }),
    env,
    waitUntil(p) { pendingPromises.push(p); },
  });
  assert.equal(unvRes.status, 200);
  assert.equal((await unvRes.json()).receipt_queued, false);
  await Promise.all(pendingPromises);
  assert.equal(receiptCalls.length, 0, 'Unverified account must not receive receipt');

  // 3. Authenticated & email-verified OAuth founder -> 1 receipt sent strictly to user.email (ignoring spoofed b.email)
  const verifiedCookie = await seedFounderAccount(env, {
    id: 'acc_verified_1',
    username: 'founder_verified',
    email: 'verified-founder@example.com',
    emailVerified: 1,
  });
  const okRes = await submitPost({
    request: new Request('https://baipiaoji.com/api/submit', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Cookie: verifiedCookie,
        Referer: 'https://baipiaoji.com/en/submit',
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/126.0.0.0 Safari/537.36',
      },
      body: JSON.stringify({
        name: 'Verified AI IDE',
        url: 'https://verified-ide.example.com',
        email: 'someone-else@example.org',
        _t: 4000,
        cf_turnstile_response: 'valid-token',
      }),
    }),
    env,
    waitUntil(p) { pendingPromises.push(p); },
  });
  assert.equal(okRes.status, 200);
  const okBody = await okRes.json();
  assert.equal(okBody.ok, true);
  assert.equal(okBody.receipt_queued, true);
  assert.equal(JSON.stringify(okBody).includes('verified-founder@example.com'), false, 'zero PII in JSON');
  await Promise.all(pendingPromises);
  assert.equal(receiptCalls.length, 1);
  assert.deepEqual(receiptCalls[0].body.to, ['verified-founder@example.com']);
  assert.equal(receiptCalls[0].opt.redirect, 'manual');
  assert.match(receiptCalls[0].body.text, /#statusCheck/);
  assert.match(receiptCalls[0].body.text, /tier=fasttrack29/);
});

test('F17 Part 2B: ad-draft.js captures authenticated Creem rescue, enforces Bearer auth, sends strict 1-touch rescue, respects unsub, and leaves anonymous flow untouched', async () => {
  const db = createSqliteD1();
  createSubsAndWatchesTables(db);
  await ensureAdCommerce(db);

  const watchSecret = 'super_secret_ads_watch_key_at_least_32_chars_long';
  const oldFetch = globalThis.fetch;
  let creemFetchCount = 0;
  const rescueMails = [];

  const env = {
    HITS: db,
    CREEM_API_KEY: 'creem_live_unit_key',
    CREEM_AD_PRODUCT_ID: 'prod_59Q9WyDkWlvvUyZstynSOy',
    CREEM_WEBHOOK_SECRET: 'whsec_test_f17',
    ADS_PRICE_CENTS: '990',
    ADS_CURRENCY: 'USD',
    ADS_DAYS: '14',
    ADS_PUBLIC_ORIGIN: 'https://baipiaoji.com',
    ADS_WATCH_SECRET: watchSecret,
    RESEND_API_KEY: 're_test_rescue_key',
    ACCOUNT_MAIL_FROM: 'BaiPiaoJi <verify@baipiaoji.com>',
    __AD_RESCUE_FETCH: async (url, opt = {}) => {
      rescueMails.push({ url: String(url), opt, body: JSON.parse(opt.body) });
      return Response.json({ id: `re_rescue_${rescueMails.length}` }, { status: 200 });
    },
  };

  globalThis.fetch = async () => {
    creemFetchCount++;
    const cid = `ch_creem_f17_00${creemFetchCount}`;
    return Response.json({
      id: cid,
      mode: 'prod',
      object: 'checkout',
      status: 'pending',
      checkout_url: `https://checkout.creem.io/${cid}`,
    });
  };

  try {
    // 1. Anonymous draft -> 1 Creem fetch, 0 rescue rows
    const anonDraftRes = await adDraftPost({
      request: new Request('https://baipiaoji.com/api/ad-draft', {
        method: 'POST',
        headers: { Origin: 'https://baipiaoji.com', 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: 'Anon Draft Tool',
          url: 'https://anon-draft.example.com',
          pitch: 'Clean anonymous draft test.',
          cat: 'coding',
          lang: 'en',
          tier: 'fasttrack29',
          accept_queue: true,
          order_token: '1'.repeat(64),
        }),
      }),
      env,
    });
    assert.equal(anonDraftRes.status, 200);
    assert.equal(creemFetchCount, 1);

    // 2. Authenticated verified founder creates Creem draft -> captured in bpj_ad_rescue
    const founderCookie = await seedFounderAccount(env, {
      id: 'acc_rescue_1',
      username: 'rescue_founder',
      email: 'rescue-founder@example.com',
      emailVerified: 1,
    });
    const authDraftRes = await adDraftPost({
      request: new Request('https://baipiaoji.com/api/ad-draft', {
        method: 'POST',
        headers: {
          Origin: 'https://baipiaoji.com',
          'Content-Type': 'application/json',
          Cookie: founderCookie,
        },
        body: JSON.stringify({
          name: 'Auth Rescue Tool',
          url: 'https://auth-rescue.example.com',
          pitch: 'Abandoned Creem checkout rescue candidate.',
          cat: 'coding',
          lang: 'en',
          tier: 'fasttrack29',
          accept_queue: true,
          order_token: '2'.repeat(64),
        }),
      }),
      env,
    });
    assert.equal(authDraftRes.status, 200);
    const authDraft = await authDraftRes.json();
    assert.equal(authDraft.ok, true);

    const rescueRow = db.sql.prepare('SELECT * FROM bpj_ad_rescue WHERE order_id = ?').get(authDraft.id);
    assert.ok(rescueRow, 'Authenticated founder draft must be recorded in bpj_ad_rescue');
    assert.equal(rescueRow.email, 'rescue-founder@example.com');
    assert.equal(rescueRow.rescued_at, null);

    // 3. Auth-gate tests on action=rescue_abandoned
    const noSecretRes = await adDraftPost({
      request: new Request('https://baipiaoji.com/api/ad-draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'rescue_abandoned' }),
      }),
      env: { ...env, ADS_WATCH_SECRET: 'short' },
    });
    assert.equal(noSecretRes.status, 503);

    const badAuthRes = await adDraftPost({
      request: new Request('https://baipiaoji.com/api/ad-draft', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer wrong_secret' },
        body: JSON.stringify({ action: 'rescue_abandoned' }),
      }),
      env,
    });
    assert.equal(badAuthRes.status, 401);

    // 4. Too fresh (<30m) -> 0 sent
    const freshSweep = await dispatchAbandonedAdDraftRescue({
      env,
      origin: 'https://baipiaoji.com',
      now: rescueRow.created + 600,
      fetchImpl: env.__AD_RESCUE_FETCH,
    });
    assert.equal(freshSweep.sent, 0);

    // 5. Aged 1 hour -> sends strictly 1 rescue email with RFC 8058 headers
    const agedSweep = await dispatchAbandonedAdDraftRescue({
      env,
      origin: 'https://baipiaoji.com',
      now: rescueRow.created + 3600,
      fetchImpl: env.__AD_RESCUE_FETCH,
    });
    assert.equal(agedSweep.ok, true);
    assert.equal(agedSweep.sent, 1);
    assert.equal(agedSweep.failed, 0);
    assert.equal(rescueMails.length, 1);
    assert.deepEqual(rescueMails[0].body.to, ['rescue-founder@example.com']);
    assert.equal(rescueMails[0].opt.redirect, 'manual');
    assert.match(rescueMails[0].body.text, /https:\/\/checkout\.creem\.io\//);
    assert.match(rescueMails[0].body.text, /#statusCheck/);
    assert.equal(rescueMails[0].body.headers['List-Unsubscribe-Post'], 'List-Unsubscribe=One-Click');

    // 6. Second sweep -> 0 duplicate emails (strict 1-Touch Law)
    const repeatSweep = await dispatchAbandonedAdDraftRescue({
      env,
      origin: 'https://baipiaoji.com',
      now: rescueRow.created + 7200,
      fetchImpl: env.__AD_RESCUE_FETCH,
    });
    assert.equal(repeatSweep.sent, 0);
    assert.equal(rescueMails.length, 1);

    // 7. One-Click unsubscribe using rescue unsub_token opts email out of subs & blocks future rescue
    const unsubRescueRes = await unsubPost({
      request: new Request(
        `https://baipiaoji.com/api/unsubscribe?t=${encodeURIComponent(rescueRow.unsub_token)}`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: 'List-Unsubscribe=One-Click',
        }
      ),
      env,
    });
    assert.equal(unsubRescueRes.status, 200);
    assert.deepEqual(await unsubRescueRes.json(), { ok: true, code: 'done' });

    // Create a second abandoned draft for the SAME opted-out founder -> rescue sweep MUST skip it!
    const authDraftRes2 = await adDraftPost({
      request: new Request('https://baipiaoji.com/api/ad-draft', {
        method: 'POST',
        headers: {
          Origin: 'https://baipiaoji.com',
          'Content-Type': 'application/json',
          Cookie: founderCookie,
        },
        body: JSON.stringify({
          name: 'Auth Rescue Tool 2',
          url: 'https://auth-rescue-2.example.com',
          pitch: 'Should be skipped after one-click unsub.',
          cat: 'coding',
          lang: 'en',
          tier: 'fasttrack29',
          accept_queue: true,
          order_token: '3'.repeat(64),
        }),
      }),
      env,
    });
    assert.equal(authDraftRes2.status, 200);
    const authDraft2 = await authDraftRes2.json();
    const r2 = db.sql.prepare('SELECT * FROM bpj_ad_rescue WHERE order_id = ?').get(authDraft2.id);

    // Backdate r2 so it falls inside the rescue window before the HTTP sweep call
    db.sql.prepare('UPDATE bpj_ad_rescue SET created = ? WHERE order_id = ?').run(r2.created - 3600, authDraft2.id);
    const optOutSweepRes = await adDraftPost({
      request: new Request('https://baipiaoji.com/api/ad-draft', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${watchSecret}`,
        },
        body: JSON.stringify({
          action: 'rescue_abandoned',
          min_age_seconds: 60,
        }),
      }),
      env: { ...env },
    });
    assert.equal(optOutSweepRes.status, 200);
    const optOutHttpJson = await optOutSweepRes.json();
    assert.equal(optOutHttpJson.sent, 0);
    assert.equal(optOutHttpJson.skipped_unsub, 1);
    // Second call must be a no-op (row already stamped skipped by HTTP sweep above)
    const optOutSweep = await dispatchAbandonedAdDraftRescue({
      env,
      origin: 'https://baipiaoji.com',
      now: r2.created,
      fetchImpl: env.__AD_RESCUE_FETCH,
    });
    assert.equal(optOutSweep.sent, 0);
    assert.equal(optOutSweep.skipped_unsub, 0);
    assert.equal(rescueMails.length, 1, 'Opted-out founder must receive ZERO future rescue emails');
  } finally {
    globalThis.fetch = oldFetch;
  }
});
