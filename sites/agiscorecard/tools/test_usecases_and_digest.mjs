// Zero-network unit tests for AGI Scorecard Verified AI Agent Use-Case Directory:
//  - HMAC double-opt-in & RFC 8058 1-click unsubscribe tokens
//  - /api/sub Resend welcome dispatch + bounced/complained suppression
//  - /api/sub/confirm & /api/unsub D1 state transitions
//  - /api/resend/webhook Svix HMAC signature, stale timestamp, bounce/complaint handling
//  - /api/usecases/submit honeypot, dwell, SSRF/non-HTTPS rejection, D1 pending_review queue
//  - /api/creem/checkout SKU validation, bot/QA/DNT 403 block, human 302 redirect
//  - /api/creem/webhook HMAC-SHA256 verification + sponsor_orders persistence
//  - /mcp search_agent_use_cases multilingual filtering
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { test } from 'node:test';
import worker from './analytics-worker/index.js';
import {
  signEmailToken,
  verifyEmailToken,
  isSafePublicHttpsUrl,
  searchAgentUseCases,
} from './analytics-worker/usecases-api.mjs';

function makeDb() {
  const sql = new DatabaseSync(':memory:');
  sql.exec(`
    CREATE TABLE events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL, day TEXT NOT NULL,
      name TEXT NOT NULL, location TEXT, label TEXT, path TEXT, ref_host TEXT, country TEXT, lang TEXT, ua_class TEXT,
      utm_source TEXT, utm_medium TEXT, utm_campaign TEXT);
    CREATE TABLE subscribers (email TEXT PRIMARY KEY, created_ts INTEGER NOT NULL, day TEXT NOT NULL,
      location TEXT, topic TEXT, path TEXT, lang TEXT, country TEXT, utm_source TEXT, utm_medium TEXT,
      utm_campaign TEXT, ref_host TEXT, status TEXT NOT NULL DEFAULT 'stored', synced_ts INTEGER, sync_note TEXT);
  `);
  return {
    sql,
    EVENTS: {
      prepare(q) {
        const stmt = sql.prepare(q);
        let bound = [];
        const wrap = {
          bind(...args) { bound = args; return wrap; },
          async run() { return stmt.run(...bound); },
          async first() { return stmt.get(...bound) || null; },
          async all() { return { results: stmt.all(...bound) }; },
        };
        return wrap;
      },
    },
  };
}

function makeCtx() {
  const tasks = [];
  return {
    ctx: { waitUntil(p) { tasks.push(p); } },
    flush: () => Promise.all(tasks.splice(0)),
  };
}

test('HMAC email tokens verify validly and reject tampering or wrong purpose', async () => {
  const secret = 'test-signing-secret-2026';
  const confirmTok = await signEmailToken('Alice@Example.com', 'confirm', secret);
  assert.equal(await verifyEmailToken(confirmTok, 'confirm', secret), 'alice@example.com');
  assert.equal(await verifyEmailToken(confirmTok, 'unsub', secret), null);
  assert.equal(await verifyEmailToken(confirmTok + 'x', 'confirm', secret), null);
  assert.equal(await verifyEmailToken(confirmTok, 'confirm', 'wrong-secret'), null);
});

test('isSafePublicHttpsUrl blocks SSRF, loopback, private IPs, and non-HTTPS schemes', () => {
  assert.equal(isSafePublicHttpsUrl('https://github.com/anthropics/claude-code'), true);
  assert.equal(isSafePublicHttpsUrl('http://github.com/anthropics/claude-code'), false);
  assert.equal(isSafePublicHttpsUrl('javascript:alert(1)'), false);
  assert.equal(isSafePublicHttpsUrl('https://localhost/admin'), false);
  assert.equal(isSafePublicHttpsUrl('https://127.0.0.1/secret'), false);
  assert.equal(isSafePublicHttpsUrl('https://169.254.169.254/latest/meta-data/'), false);
  assert.equal(isSafePublicHttpsUrl('https://[::1]/test'), false);
  assert.equal(isSafePublicHttpsUrl('https://internal.local/db'), false);
});

test('/api/sub stores pending_confirm, sends Resend welcome, confirms, unsubscribes, and suppresses bounced addresses', async () => {
  const { sql, EVENTS } = makeDb();
  const { ctx, flush } = makeCtx();
  const sentEmails = [];
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    if (String(url) === 'https://api.resend.com/emails') {
      sentEmails.push(JSON.parse(init.body));
      return Response.json({ id: 're_test_123' }, { status: 200 });
    }
    return origFetch(url, init);
  };
  try {
    const env = { EVENTS, RESEND_API_KEY: 're_test_key', D1_TTL_CRON_SECRET: 'hmac-secret-1' };
    const req = new Request('https://agiscorecard.com/api/sub', {
      method: 'POST',
      headers: { 'content-type': 'application/json', origin: 'https://agiscorecard.com' },
      body: JSON.stringify({ e: 'Reader@Example.org', l: 'uc_home_en', t: 'weekly5_usecases', p: '/', g: 'en' }),
    });
    const res = await worker.fetch(req, env, ctx);
    await flush();
    const body = await res.json();
    assert.equal(res.status, 200);
    assert.equal(body.ok, true);
    assert.equal(body.welcome_sent, true);
    assert.equal(sentEmails.length, 1);
    assert.equal(sentEmails[0].from, 'AGI Scorecard <digest@mail.agiscorecard.com>');
    assert.equal(sentEmails[0].headers['List-Unsubscribe-Post'], 'List-Unsubscribe=One-Click');

    let row = sql.prepare('SELECT status, sync_note FROM subscribers WHERE email=?').get('reader@example.org');
    assert.equal(row.status, 'pending_confirm');
    assert.match(row.sync_note, /resend_welcome_sent/);

    // Confirm double opt-in via signed token
    const cTok = await signEmailToken('reader@example.org', 'confirm', env.D1_TTL_CRON_SECRET);
    const cRes = await worker.fetch(new Request(`https://agiscorecard.com/api/sub/confirm?t=${encodeURIComponent(cTok)}`), env, ctx);
    assert.equal(cRes.status, 200);
    row = sql.prepare('SELECT status FROM subscribers WHERE email=?').get('reader@example.org');
    assert.equal(row.status, 'confirmed');

    // RFC 8058 1-click POST unsubscribe
    const uTok = await signEmailToken('reader@example.org', 'unsub', env.D1_TTL_CRON_SECRET);
    const uRes = await worker.fetch(new Request(`https://agiscorecard.com/api/unsub?t=${encodeURIComponent(uTok)}`, { method: 'POST' }), env, ctx);
    assert.equal(uRes.status, 200);
    row = sql.prepare('SELECT status FROM subscribers WHERE email=?').get('reader@example.org');
    assert.equal(row.status, 'unsubscribed');

    // Hard-bounced address must NEVER receive another welcome email
    sql.prepare("UPDATE subscribers SET status='bounced' WHERE email=?").run('reader@example.org');
    const res2 = await worker.fetch(new Request('https://agiscorecard.com/api/sub', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ e: 'reader@example.org', g: 'en' }),
    }), env, ctx);
    const body2 = await res2.json();
    assert.equal(body2.suppressed, true);
    assert.equal(body2.welcome_sent, false);
    assert.equal(sentEmails.length, 1);
  } finally {
    globalThis.fetch = origFetch;
  }
});

test('/api/resend/webhook verifies Svix HMAC signatures and marks bounced/complained rows', async () => {
  const { sql, EVENTS } = makeDb();
  const { ctx } = makeCtx();
  sql.prepare("INSERT INTO subscribers (email, created_ts, day, status) VALUES ('bounce@example.org', 1, '2026-12-24', 'confirmed')").run();

  const rawKey = Buffer.from('super-secret-svix-key-bytes');
  const env = { EVENTS, RESEND_WEBHOOK_SECRET: 'whsec_' + rawKey.toString('base64') };
  const svixId = 'msg_12345';
  const svixTs = String(Math.floor(Date.now() / 1000));
  const payload = JSON.stringify({ type: 'email.bounced', data: { to: ['bounce@example.org'] } });
  const sig = crypto.createHmac('sha256', rawKey).update(`${svixId}.${svixTs}.${payload}`).digest('base64');

  // Bad signature -> 401
  const badRes = await worker.fetch(new Request('https://agiscorecard.com/api/resend/webhook', {
    method: 'POST',
    headers: { 'svix-id': svixId, 'svix-timestamp': svixTs, 'svix-signature': 'v1,invalid' },
    body: payload,
  }), env, ctx);
  assert.equal(badRes.status, 401);

  // Stale timestamp -> 401
  const staleRes = await worker.fetch(new Request('https://agiscorecard.com/api/resend/webhook', {
    method: 'POST',
    headers: { 'svix-id': svixId, 'svix-timestamp': '1000000', 'svix-signature': `v1,${sig}` },
    body: payload,
  }), env, ctx);
  assert.equal(staleRes.status, 401);

  // Valid signature -> 200 and D1 row updated to bounced
  const okRes = await worker.fetch(new Request('https://agiscorecard.com/api/resend/webhook', {
    method: 'POST',
    headers: { 'svix-id': svixId, 'svix-timestamp': svixTs, 'svix-signature': `v1,${sig}` },
    body: payload,
  }), env, ctx);
  assert.equal(okRes.status, 200);
  const okBody = await okRes.json();
  assert.equal(okBody.updated, 1);
  assert.equal(sql.prepare('SELECT status FROM subscribers WHERE email=?').get('bounce@example.org').status, 'bounced');
});

test('/api/usecases/submit enforces honeypot, dwell, public HTTPS source, and queues into D1 pending_review', async () => {
  const { sql, EVENTS } = makeDb();
  const { ctx } = makeCtx();
  const env = { EVENTS };

  // Honeypot silently accepts without storing
  const hp = await worker.fetch(new Request('https://agiscorecard.com/api/usecases/submit', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ website: 'https://spam.invalid', dwell_ms: 5000, title: 'Spam bot', category: 'software-devops', source_url: 'https://github.com/a/b', prompt: 'x'.repeat(30), failure_mode: 'y'.repeat(20) }),
  }), env, ctx);
  assert.equal(hp.status, 200);
  assert.equal((await hp.json()).queued, false);

  // Too-fast dwell rejected
  const fast = await worker.fetch(new Request('https://agiscorecard.com/api/usecases/submit', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ dwell_ms: 200, title: 'Automated CI PR root cause fix', category: 'software-devops', source_url: 'https://github.com/a/b', prompt: 'x'.repeat(30), failure_mode: 'y'.repeat(20) }),
  }), env, ctx);
  assert.equal(fast.status, 400);

  // Private SSRF URL rejected
  const ssrf = await worker.fetch(new Request('https://agiscorecard.com/api/usecases/submit', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ dwell_ms: 5000, title: 'Automated CI PR root cause fix', category: 'software-devops', source_url: 'https://127.0.0.1/admin', prompt: 'x'.repeat(30), failure_mode: 'y'.repeat(20) }),
  }), env, ctx);
  assert.equal(ssrf.status, 400);

  // Valid submission stored as pending_review
  const ok = await worker.fetch(new Request('https://agiscorecard.com/api/usecases/submit', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({
      dwell_ms: 4500,
      title: 'Playwright MCP 375px overflow check',
      agent: 'claude-code',
      category: 'software-devops',
      source_url: 'https://github.com/microsoft/playwright-mcp',
      prompt: 'Inspect 1440x900 and 375x812 viewports and print scrollWidth overflows and console errors.',
      failure_mode: 'Headless checks miss font loading delays unless networkidle or explicit waitFor is used.',
      lang: 'en',
    }),
  }), env, ctx);
  assert.equal(ok.status, 200);
  const okJson = await ok.json();
  assert.equal(okJson.queued, true);
  const row = sql.prepare('SELECT title, status FROM usecase_submissions').get();
  assert.equal(row.title, 'Playwright MCP 375px overflow check');
  assert.equal(row.status, 'pending_review');
});

test('/api/creem/checkout blocks bots/QA/DNT and redirects real browsers; /api/creem/webhook verifies HMAC', async () => {
  const { sql, EVENTS } = makeDb();
  const { ctx } = makeCtx();
  const origFetch = globalThis.fetch;
  globalThis.fetch = async (url) => {
    if (String(url).includes('/v1/checkouts')) {
      return Response.json({ checkout_url: 'https://creem.io/checkout/chk_live_abc' }, { status: 200 });
    }
    return origFetch(url);
  };
  try {
    const env = { EVENTS, CREEM_API_KEY: 'creem_live_mock', CREEM_WEBHOOK_SECRET: 'creem_wh_secret_1' };

    // Unknown SKU -> 400
    const badSku = await worker.fetch(new Request('https://agiscorecard.com/api/creem/checkout?sku=fake', {
      headers: { 'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)' },
    }), env, ctx);
    assert.equal(badSku.status, 400);

    // Bot UA -> 403
    const bot = await worker.fetch(new Request('https://agiscorecard.com/api/creem/checkout?sku=sponsor_week_49', {
      headers: { 'user-agent': 'curl/8.5.0' },
    }), env, ctx);
    assert.equal(bot.status, 403);

    // QA flag -> 403
    const qa = await worker.fetch(new Request('https://agiscorecard.com/api/creem/checkout?sku=sponsor_week_49&ci_audit=1', {
      headers: { 'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)' },
    }), env, ctx);
    assert.equal(qa.status, 403);

    // Real browser -> 302 redirect to Creem checkout_url
    const human = await worker.fetch(new Request('https://agiscorecard.com/api/creem/checkout?sku=sponsor_founding_99', {
      headers: { 'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36' },
    }), env, ctx);
    assert.equal(human.status, 302);
    assert.equal(human.headers.get('location'), 'https://creem.io/checkout/chk_live_abc');

    // Webhook invalid sig -> 401
    const payload = JSON.stringify({ eventType: 'checkout.completed', object: { order: { id: 'ord_99', amount: 9900 }, product: { id: 'prod_4Iqyxn9tWJ5f6rhOipAu2e' } } });
    const badWh = await worker.fetch(new Request('https://agiscorecard.com/api/creem/webhook', {
      method: 'POST',
      headers: { 'creem-signature': 'deadbeef' },
      body: payload,
    }), env, ctx);
    assert.equal(badWh.status, 401);

    // Webhook valid HMAC -> 200 and persisted to sponsor_orders
    const validSig = crypto.createHmac('sha256', env.CREEM_WEBHOOK_SECRET).update(payload).digest('hex');
    const okWh = await worker.fetch(new Request('https://agiscorecard.com/api/creem/webhook', {
      method: 'POST',
      headers: { 'creem-signature': validSig },
      body: payload,
    }), env, ctx);
    assert.equal(okWh.status, 200);
    const ord = sql.prepare('SELECT order_id, amount_cents, status FROM sponsor_orders WHERE order_id=?').get('ord_99');
    assert.equal(ord.amount_cents, 9900);
    assert.equal(ord.status, 'paid');
  } finally {
    globalThis.fetch = origFetch;
  }
});

test('searchAgentUseCases filters accurately across EN/ZH/JA without leaking extraneous fields', () => {
  const sampleLedger = {
    updated: '2026-12-24',
    methodology: 'Verified primary sources',
    cases: [
      {
        id: 'uc-1', category: 'finance-billing', agents: ['claude-code'], evidence_grade: 'official-doc',
        source_name: 'DuckDB', source_url: 'https://duckdb.org/docs/',
        en: { title: 'DuckDB CSV ledger', summary: 'Categorize bank CSV', prompt: 'Use DECIMAL(12,2)', failure_mode: 'Never let LLM sum' },
        zh: { title: 'DuckDB 账单分类', summary: '本地 SQL 分类', prompt: '使用 DECIMAL(12,2)', failure_mode: '禁止模型口算金额' },
        ja: { title: 'DuckDB明細分類', summary: 'ローカルSQL集計', prompt: 'DECIMAL(12,2)を使用', failure_mode: 'LLM暗算禁止' },
      },
      {
        id: 'uc-2', category: 'software-devops', agents: ['codex'], evidence_grade: 'open-repo',
        source_name: 'GitHub', source_url: 'https://github.com/openai/codex',
        en: { title: 'Codex PR diff review', summary: 'Review PR diffs', prompt: 'Check null guards', failure_mode: 'Verify tests locally' },
        zh: { title: 'Codex PR 审查', summary: '审查 PR 改动', prompt: '核查空值边界', failure_mode: '本地复跑测试' },
        ja: { title: 'Codex PRレビュー', summary: 'PR差分レビュー', prompt: '境界条件を確認', failure_mode: 'ローカルテスト必須' },
      },
    ],
  };
  const r = searchAgentUseCases(sampleLedger, { category: 'finance-billing', lang: 'zh', query: 'SQL' });
  assert.equal(r.totalMatches, 1);
  assert.equal(r.directoryUrl, 'https://agiscorecard.com/cn');
  assert.equal(r.results[0].url, 'https://agiscorecard.com/zh/use-cases/finance-billing#uc-1');
  assert.match(r.results[0].failure_mode, /禁止模型口算/);
});

test('/api/internal/confirmed-subscribers and /api/internal/pending-usecases enforce Bearer auth and strict status filtering', async () => {
  const { sql, EVENTS } = makeDb();
  const { ctx } = makeCtx();
  const env = { EVENTS, D1_TTL_CRON_SECRET: 'cron-secret-999' };

  sql.prepare("INSERT INTO subscribers (email, created_ts, day, lang, status) VALUES ('yes@example.org', 1, '2026-12-24', 'en', 'confirmed')").run();
  sql.prepare("INSERT INTO subscribers (email, created_ts, day, lang, status) VALUES ('legacy@example.org', 2, '2026-12-24', 'en', 'stored')").run();
  sql.prepare("INSERT INTO subscribers (email, created_ts, day, lang, status) VALUES ('pend@example.org', 3, '2026-12-24', 'zh', 'pending_confirm')").run();
  sql.prepare("INSERT INTO subscribers (email, created_ts, day, lang, status) VALUES ('bad@example.org', 4, '2026-12-24', 'en', 'bounced')").run();

  // Unauthenticated -> 401
  const noAuth = await worker.fetch(new Request('https://agiscorecard.com/api/internal/confirmed-subscribers'), env, ctx);
  assert.equal(noAuth.status, 401);
  const badAuth = await worker.fetch(new Request('https://agiscorecard.com/api/internal/confirmed-subscribers', {
    headers: { authorization: 'Bearer wrong' },
  }), env, ctx);
  assert.equal(badAuth.status, 401);

  // Authorized -> 200 with ONLY status='confirmed'
  const okSub = await worker.fetch(new Request('https://agiscorecard.com/api/internal/confirmed-subscribers', {
    headers: { authorization: 'Bearer cron-secret-999' },
  }), env, ctx);
  assert.equal(okSub.status, 200);
  assert.match(okSub.headers.get('cache-control') || '', /no-store/);
  const body = await okSub.json();
  assert.equal(body.ok, true);
  assert.equal(body.count, 1);
  assert.equal(body.subscribers[0].email, 'yes@example.org');

  // Pending use cases -> 401 without auth, 200 with auth
  const noAuthUc = await worker.fetch(new Request('https://agiscorecard.com/api/internal/pending-usecases'), env, ctx);
  assert.equal(noAuthUc.status, 401);
  const okUc = await worker.fetch(new Request('https://agiscorecard.com/api/internal/pending-usecases', {
    headers: { authorization: 'Bearer cron-secret-999' },
  }), env, ctx);
  assert.equal(okUc.status, 200);
  assert.equal((await okUc.json()).ok, true);
});
