import assert from 'node:assert/strict';
import {DatabaseSync} from 'node:sqlite';
import {onRequest as accountRoute} from '../functions/api/account.js';
import {onRequest as accountSubmissionsRoute} from '../functions/api/account-submissions.js';
import {onRequestPost as submitRoute} from '../functions/api/submit.js';

function setup() {
  const sql = new DatabaseSync(':memory:');
  const todayUtc = new Date().toISOString().slice(0, 10);
  sql.exec(`
    PRAGMA foreign_keys=ON;
    CREATE TABLE hits (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, path TEXT NOT NULL, lang TEXT DEFAULT 'zh', country TEXT DEFAULT '', ref TEXT DEFAULT '', ev TEXT DEFAULT '');
    INSERT INTO hits (d, path, ev) VALUES ('${todayUtc}', '/tools/kimi', '');
    INSERT INTO hits (d, path, ev) VALUES ('${todayUtc}', '/go/kimi', 'go');
    -- Start with legacy 8-column submissions table to verify seamless live ALTER TABLE migration
    CREATE TABLE submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, url TEXT NOT NULL, note TEXT DEFAULT '', email TEXT DEFAULT '', country TEXT DEFAULT '', created TEXT DEFAULT '', status TEXT DEFAULT 'new');
  `);
  let txQueue = Promise.resolve();
  const HITS = {
    prepare(query) {
      let values = [];
      const q = {
        sql: query,
        bind(...args) {
          values = args;
          return q;
        },
        run() {
          const r = sql.prepare(query).run(...values);
          return Promise.resolve({ ...r, meta: { changes: r.changes, last_row_id: Number(r.lastInsertRowid || 0) } });
        },
        async first() {
          return sql.prepare(query).get(...values) || null;
        },
        async all() {
          return { results: sql.prepare(query).all(...values) };
        },
      };
      return q;
    },
    batch(queries) {
      const task = txQueue.then(async () => {
        sql.exec('BEGIN');
        try {
          const out = [];
          for (const q of queries) out.push(await q.run());
          sql.exec('COMMIT');
          return out;
        } catch (err) {
          sql.exec('ROLLBACK');
          throw err;
        }
      });
      txQueue = task.catch(() => {});
      return task;
    },
  };
  return { sql, env: { HITS } };
}

const PASSWORD = 'founder-backup-password-2026';

function mkReq(path, body = null, { cookie = '', ua = 'Mozilla/5.0 Chrome/131.0', origin = 'https://baipiaoji.com', ip = '198.51.100.12' } = {}) {
  return new Request('https://baipiaoji.com' + path, {
    method: body ? 'POST' : 'GET',
    headers: {
      Origin: origin,
      'Content-Type': 'application/json',
      'CF-Connecting-IP': ip,
      'User-Agent': ua,
      ...(cookie ? { Cookie: cookie } : {}),
    },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
}

const cookieOf = (res) => res.headers.get('Set-Cookie')?.split(';')[0] || '';

{
  const { sql, env } = setup();

  // 0. Default production gate: unauthenticated human/bot POST /api/submit is blocked (401 auth_required_for_free_queue) with 0 D1 writes
  for (const botPayload of [
    {
      name: 'Random SaaS Bot',
      url: 'https://bot-wrapper-1.example.org',
      note: 'Automated directory blast',
      email: 'bot99@thereisnomoat.fyi',
    },
    {
      name: 'Grokbot Delegate',
      url: 'https://bot-wrapper-2.example.org',
      note: 'AI directory blast',
      email: 'founder77@mail.grokbot.com',
    },
  ]) {
    const blocked = await submitRoute({
      env,
      request: mkReq('/api/submit', botPayload),
    });
    assert.equal(blocked.status, 401);
    const blockedJson = await blocked.json();
    assert.equal(blockedJson.ok, false);
    assert.equal(blockedJson.code, 'auth_required_for_free_queue');
    assert.deepEqual(blockedJson.tiers, ['fasttrack29', 'homepage79']);
  }
  assert.equal(sql.prepare('SELECT COUNT(*) AS n FROM submissions').get().n, 0);

  // 0b. Declared automation / headless bots / spoofed UA anomalies / sub-second automated fills are rejected (403 bot_blocked) before D1
  for (const botUa of ['curl/8.7.1', 'Mozilla/5.0 HeadlessChrome/131.0', 'Mozilla/5.0 Chrome/43.0.6526.1090']) {
    const r = await submitRoute({
      env,
      request: mkReq('/api/submit', { name: 'BotTool', url: 'https://bot-ua.example.org' }, { ua: botUa }),
    });
    assert.equal(r.status, 403);
    assert.equal((await r.json()).code, 'bot_blocked');
  }
  const fastFill = await submitRoute({
    env,
    request: mkReq('/api/submit', { name: 'FastBot', url: 'https://fast-bot.example.org', _t: 120 }),
  });
  assert.equal(fastFill.status, 403);
  assert.equal((await fastFill.json()).code, 'bot_blocked');
  assert.equal(sql.prepare('SELECT COUNT(*) AS n FROM submissions').get().n, 0);

  const legacyAnonEnv = { ...env, BPJ_ALLOW_ANON_FREE_SUBMIT: '1' };

  // 1. Historical pre-gate anonymous founder row -> tagged 'human_browser'
  const s1 = await submitRoute({
    env: legacyAnonEnv,
    request: mkReq('/api/submit', {
      name: 'Clean Audio AI',
      url: 'https://clean-audio.app',
      note: 'Free 15 min/month audio denoising on homepage',
      email: 'founder@clean-audio.app',
    }),
  });
  const s1Json = await s1.json();
  assert.equal(s1.status, 200);
  assert.equal(s1Json.ok, true);
  assert.equal(s1Json.bound_account, false);
  assert.equal(s1Json.submitter_class, 'human_browser');

  // 2. Grokbot AI delegate agent in legacy mode -> tagged 'ai_agent_delegate'
  const s2 = await submitRoute({
    env: legacyAnonEnv,
    request: mkReq('/api/submit', {
      name: 'Video2Text',
      url: 'https://video2text.co',
      note: 'Free 3 transcripts per day',
      email: 'founder77@mail.grokbot.com',
    }),
  });
  const s2Json = await s2.json();
  assert.equal(s2Json.ok, true);
  assert.equal(s2Json.submitter_class, 'ai_agent_delegate');

  // 3. Unauthenticated batch submitter in legacy mode hits 429 batch_requires_account on 6th tool
  for (let i = 1; i <= 5; i++) {
    const r = await submitRoute({
      env: legacyAnonEnv,
      request: mkReq('/api/submit', {
        name: `Batch Tool ${i}`,
        url: `https://batch-${i}.example.org`,
        note: 'Batch directory submission',
        email: 'seo-agency@546899.xyz',
      }),
    });
    assert.equal(r.status, 200);
  }
  const r6 = await submitRoute({
    env: legacyAnonEnv,
    request: mkReq('/api/submit', {
      name: 'Batch Tool 6',
      url: 'https://batch-6.example.org',
      note: 'Should be gated until founder account sign-in',
      email: 'seo-agency@546899.xyz',
    }),
  });
  assert.equal(r6.status, 429);
  assert.equal((await r6.json()).code, 'batch_requires_account');

  // 4. Register account with founder@clean-audio.app (initially email_verified = 0):
  //    MUST NOT leak or auto-claim historical submission before email verification!
  const regRes = await accountRoute({
    env,
    request: mkReq('/api/account', {
      action: 'register',
      email: 'founder@clean-audio.app',
      username: 'maker_clean_audio',
      password: PASSWORD,
      consent: true,
    }),
  });
  assert.equal(regRes.status, 200);
  const sessionCookie = cookieOf(regRes);
  const regBody = await regRes.json();
  const accountId = regBody.user.id;
  assert.equal(regBody.user.email_verified, false);

  const beforeVerifyRes = await accountSubmissionsRoute({
    env,
    request: mkReq('/api/account-submissions', null, { cookie: sessionCookie }),
  });
  const beforeVerify = await beforeVerifyRes.json();
  assert.equal(beforeVerify.ok, true);
  assert.equal(beforeVerify.email_verified, false);
  assert.equal(beforeVerify.unverified_match_count, 1);
  assert.equal(beforeVerify.submissions.length, 0, 'Unverified mailbox must not expose or claim historical submission notes');

  // 5. Direct submission while signed in with unverified mailbox binds immediately as 'unverified_account' (never premature 'authenticated_founder')
  const directSub = await submitRoute({
    env,
    request: mkReq(
      '/api/submit',
      {
        name: 'Kimi Mirror Check',
        url: 'https://kimi.moonshot.cn',
        note: 'Direct logged-in founder submission',
        email: '',
      },
      { cookie: sessionCookie }
    ),
  });
  const directJson = await directSub.json();
  assert.equal(directJson.ok, true);
  assert.equal(directJson.bound_account, true);
  assert.equal(directJson.submitter_class, 'unverified_account');

  // 6. Once email_verified = 1, GET /api/account-submissions auto-claims historical founder@clean-audio.app submission, promotes clean unverified_account rows to authenticated_founder, AND enriches listed 7-day traffic stats
  sql.prepare('UPDATE free_account_identities SET email_verified = 1, email_verified_at = 1796740000 WHERE account_id = ?').run(accountId);
  const afterVerifyRes = await accountSubmissionsRoute({
    env,
    request: mkReq('/api/account-submissions', null, { cookie: sessionCookie }),
  });
  const afterVerify = await afterVerifyRes.json();
  assert.equal(afterVerify.ok, true);
  assert.equal(afterVerify.email_verified, true);
  assert.equal(afterVerify.submissions.length, 2);

  const cleanAudioSub = afterVerify.submissions.find((s) => s.host === 'clean-audio.app');
  assert.ok(cleanAudioSub);
  assert.equal(cleanAudioSub.status, 'new');
  assert.equal(cleanAudioSub.submitter_class, 'authenticated_founder');

  const kimiSub = afterVerify.submissions.find((s) => s.listed_slug === 'kimi');
  assert.ok(kimiSub);
  assert.equal(kimiSub.status, 'listed');
  assert.equal(kimiSub.submitter_class, 'authenticated_founder');
  assert.equal(kimiSub.views_7d, 1);
  assert.equal(kimiSub.outbound_clicks_7d, 1);

  // 7. Founder updates free-tier note in Maker Console; cross-origin & wrong account_id are rejected
  const crossOriginEdit = await accountSubmissionsRoute({
    env,
    request: mkReq(
      '/api/account-submissions',
      { action: 'update_note', account_id: accountId, submission_id: cleanAudioSub.id, note: 'hacked' },
      { cookie: sessionCookie, origin: 'https://evil.example' }
    ),
  });
  assert.equal(crossOriginEdit.status, 403);

  const validEdit = await accountSubmissionsRoute({
    env,
    request: mkReq(
      '/api/account-submissions',
      {
        action: 'update_note',
        account_id: accountId,
        submission_id: cleanAudioSub.id,
        note: 'Updated: Free 30 min/month WAV/MP3 denoising — see https://clean-audio.app/pricing',
      },
      { cookie: sessionCookie }
    ),
  });
  assert.equal(validEdit.status, 200);
  assert.match((await validEdit.json()).note, /30 min\/month/);

  // 8. Logged-in AI Browser Agents (maker_<slug>_<4hex>, @agentmail.to, listings+baipiaoji@) and >=3-domain wrapper farms are classified as ai_agent_delegate with ZERO Resend receipts
  let receiptsSent = 0;
  const receiptEnv = {
    ...env,
    RESEND_API_KEY: 're_test_key',
    __SUBMIT_RECEIPT_SYNC: '1',
    __SUBMIT_RECEIPT_FETCH: async () => {
      receiptsSent++;
      return Response.json({ id: 're_1' });
    },
  };
  for (const [uname, em, toolUrl] of [
    ['maker_presellkit_afc2', 'robinskyell@gmail.com', 'https://presellkit-agent.example.org'],
    ['ipqc_bot', 'bozhou+baipiaojicom@agentmail.to', 'https://ipqc-agent.example.org'],
    ['social_dir', 'listings+baipiaoji@socialtoai.example.org', 'https://socialtoai-agent.example.org'],
  ]) {
    const rReg = await accountRoute({
      env,
      request: mkReq('/api/account', { action: 'register', email: em, username: uname, password: PASSWORD, consent: true }),
    });
    const ck = cookieOf(rReg);
    const uid = (await rReg.json()).user.id;
    sql.prepare('UPDATE free_account_identities SET email_verified = 1, email_verified_at = 1796740000 WHERE account_id = ?').run(uid);
    const rSub = await submitRoute({
      env: receiptEnv,
      request: mkReq('/api/submit', { name: uname, url: toolUrl, note: 'Automated LLM directory submission' }, { cookie: ck }),
    });
    const jSub = await rSub.json();
    assert.equal(jSub.ok, true);
    assert.equal(jSub.submitter_class, 'ai_agent_delegate', `${uname} (${em}) must be flagged ai_agent_delegate`);
    assert.equal(jSub.receipt_queued, false);
  }
  assert.equal(receiptsSent, 0, 'AI Browser Agents must never trigger Resend transactional receipts');

  // Wrapper-farm account submitting 3rd distinct domain auto-downgrades entire account to ai_agent_delegate
  const farmReg = await accountRoute({
    env,
    request: mkReq('/api/account', {
      action: 'register',
      email: 'farmowner@gmail.com',
      username: 'indiefarmer',
      password: PASSWORD,
      consent: true,
    }),
  });
  const farmCookie = cookieOf(farmReg);
  const farmUid = (await farmReg.json()).user.id;
  sql.prepare('UPDATE free_account_identities SET email_verified = 1, email_verified_at = 1796740000 WHERE account_id = ?').run(farmUid);
  for (const idx of [1, 2]) {
    const fr = await submitRoute({
      env,
      request: mkReq('/api/submit', { name: `Farm ${idx}`, url: `https://farm-site-${idx}.example.com` }, { cookie: farmCookie }),
    });
    assert.equal((await fr.json()).submitter_class, 'authenticated_founder');
  }
  const fr3 = await submitRoute({
    env: receiptEnv,
    request: mkReq('/api/submit', { name: 'Farm 3', url: 'https://farm-site-3.example.com' }, { cookie: farmCookie }),
  });
  const fj3 = await fr3.json();
  assert.equal(fj3.submitter_class, 'ai_agent_delegate');
  assert.equal(fj3.receipt_queued, false);
  const remainingAuth = sql
    .prepare("SELECT COUNT(*) AS n FROM submissions WHERE account_id = ? AND submitter_class = 'authenticated_founder'")
    .get(farmUid).n;
  assert.equal(remainingAuth, 0, 'Prior wrapper-farm rows must auto-downgrade once >=3 distinct domains are submitted');
}

console.log('PASS test-account-submissions: live schema migration, human vs AI-agent/wrapper-farm classification, >=5 batch spam gate, anti-squatting email verification guard, auto-claim, 7-day traffic stats, and note editing.');
