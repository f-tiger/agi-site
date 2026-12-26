import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';
import { onRequestGet as submitGet, onRequestPost as submitPost, MIN_SUBMIT_DWELL_MS, UNVERIFIED_ACCOUNT_SUBMIT_LIMIT } from '../functions/api/submit.js';
import { onRequest as middlewareOnRequest } from '../functions/_middleware.js';
import { ACCOUNT_COOKIE, ensureAccounts, hash, issueSession, now } from '../lib/free-account.js';

const bpjRoot = join(dirname(fileURLToPath(import.meta.url)), '..');
const distRoot = join(bpjRoot, 'dist');

function makeDb() {
  const sql = new DatabaseSync(':memory:');
  sql.exec(`
    CREATE TABLE submissions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      url TEXT NOT NULL,
      note TEXT DEFAULT '',
      email TEXT DEFAULT '',
      country TEXT DEFAULT '',
      created TEXT DEFAULT '',
      status TEXT DEFAULT 'new',
      account_id TEXT DEFAULT '',
      submitter_class TEXT DEFAULT ''
    );
  `);
  const HITS = {
    prepare(query) {
      let values = [];
      const q = {
        query,
        bind(...args) { values = args; return q; },
        run() {
          const r = sql.prepare(query).run(...values);
          return Promise.resolve({ ...r, meta: { changes: r.changes, last_row_id: Number(r.lastInsertRowid || 0) } });
        },
        async first() { return sql.prepare(query).get(...values) || null; },
        async all() { return { results: sql.prepare(query).all(...values) }; },
      };
      return q;
    },
    async batch(items) {
      sql.exec('BEGIN');
      try {
        const out = [];
        for (const item of items) out.push(await item.run());
        sql.exec('COMMIT');
        return out;
      } catch (err) {
        sql.exec('ROLLBACK');
        throw err;
      }
    },
  };
  return { sql, HITS };
}

async function seedSignedInCookie(HITS, { id, username, email, emailVerified = 1 }) {
  const env = { HITS };
  await ensureAccounts(env);
  const t = now();
  await HITS.prepare(
    'INSERT INTO free_accounts (id, username, password_hash, recovery_hash, session_version, created, updated, qa) VALUES (?,?,?,?,1,?,?,0)'
  ).bind(id, username, 'scrypt-v1$00000000000000000000000000000000$' + '0'.repeat(64), hash('rec-' + id), t, t).run();
  await HITS.prepare(
    'INSERT INTO free_account_identities (account_id, email, display_name, display_key, email_verified, email_verified_at) VALUES (?,?,?,?,?,?)'
  ).bind(id, email, username, username.toLowerCase(), emailVerified, emailVerified ? t : null).run();
  const tok = await issueSession(env, { id, session_version: 1 });
  return `${ACCOUNT_COOKIE}=${tok}`;
}

function mkPost(body, { ua = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/142.0.0.0 Safari/537.36', cookie = '' } = {}) {
  return new Request('https://baipiaoji.com/api/submit', {
    method: 'POST',
    headers: {
      Origin: 'https://baipiaoji.com',
      'Content-Type': 'application/json',
      'CF-Connecting-IP': '198.51.100.42',
      'User-Agent': ua,
      ...(cookie ? { Cookie: cookie } : {}),
    },
    body: JSON.stringify(body),
  });
}

test('GET /api/submit returns public Turnstile site key, Creem fast-track URL, auth flag, and min_dwell_ms without leaking secrets', async () => {
  const res = await submitGet({
    env: {
      TURNSTILE_SITE_KEY: '0x4AAAAAA_PUBLIC_SITEKEY',
      TURNSTILE_SECRET_KEY: '0x4AAAAAA_PRIVATE_SECRET_DO_NOT_LEAK',
      CREEM_FAST_TRACK_CHECKOUT_URL: 'https://www.creem.io/checkout/fast-track-19',
    },
  });
  assert.equal(res.status, 200);
  const text = await res.text();
  assert.equal(text.includes('PRIVATE_SECRET'), false);
  const data = JSON.parse(text);
  assert.equal(data.ok, true);
  assert.equal(data.auth_required_for_free_queue, true);
  assert.equal(data.turnstile_site_key, '0x4AAAAAA_PUBLIC_SITEKEY');
  assert.equal(data.fast_track_checkout_url, 'https://www.creem.io/checkout/fast-track-19');
  assert.equal(data.min_dwell_ms, 2500);
});

test('POST /api/submit enforces mandatory login (Turnstile cannot bypass auth), >=2500ms dwell, honeypot, UTM strip, authenticated Turnstile, and unverified account cap', async () => {
  const { sql, HITS } = makeDb();

  // 1. Honeypot tripped -> returns silent 200 with verified:false (never triggers tool_submit_verified) and 0 DB writes
  const hp = await submitPost({
    env: { HITS },
    request: mkPost({ name: 'Spam', url: 'https://spam.example', website: 'http://spam-trap.invalid', _t: 4000 }),
  });
  assert.equal(hp.status, 200);
  const hpBody = await hp.json();
  assert.equal(hpBody.verified, false);
  assert.equal(sql.prepare('SELECT COUNT(*) AS n FROM submissions').get().n, 0);

  // 2. Too-fast submission (<2500ms) is rejected with 403 bot_blocked
  const tooFast = await submitPost({
    env: { HITS },
    request: mkPost({ name: 'Fast', url: 'https://fast.example', _t: MIN_SUBMIT_DWELL_MS - 100 }),
  });
  assert.equal(tooFast.status, 403);
  assert.equal((await tooFast.json()).code, 'bot_blocked');

  // 3. Invalid source_url is rejected with 400 badsourceurl
  const badSrc = await submitPost({
    env: { HITS },
    request: mkPost({ name: 'BadSrc', url: 'https://tool.example', source_url: 'javascript:alert(1)', _t: 3200 }),
  });
  assert.equal(badSrc.status, 400);
  assert.equal((await badSrc.json()).code, 'badsourceurl');

  // 4. Unauthenticated POST EVEN WITH valid Turnstile token MUST be blocked with 401 auth_required_for_free_queue and 0 DB writes
  let turnstileCalls = 0;
  const okFetch = async (url, init) => {
    turnstileCalls++;
    assert.equal(url, 'https://challenges.cloudflare.com/turnstile/v0/siteverify');
    assert.equal(init.method, 'POST');
    return new Response(
      JSON.stringify({ success: true, hostname: 'baipiaoji.com', action: 'tool_submit' }),
      { status: 200 }
    );
  };
  const anonWithTurnstile = await submitPost({
    env: { HITS, TURNSTILE_SECRET_KEY: 'secret-test', __TURNSTILE_FETCH: okFetch },
    request: mkPost({
      name: 'DirectoryBlast',
      url: 'https://blast.example/?utm_source=baipiaoji-com&utm_medium=directory',
      email: 'blast.qa58@thereisnomoat.fyi',
      _t: 4200,
      cf_turnstile_response: 'valid-turnstile-token',
    }),
  });
  assert.equal(anonWithTurnstile.status, 401);
  assert.equal((await anonWithTurnstile.json()).code, 'auth_required_for_free_queue');
  assert.equal(turnstileCalls, 0, 'Unauthenticated request must fail closed before calling Turnstile');
  assert.equal(sql.prepare('SELECT COUNT(*) AS n FROM submissions').get().n, 0);

  // 5. Authenticated user + Turnstile enabled + missing/invalid token -> fails closed with 403 turnstile_failed
  const verifiedCookie = await seedSignedInCookie(HITS, {
    id: 'acc_verified_ts',
    username: 'maker_verified',
    email: 'founder@humantool.ai',
    emailVerified: 1,
  });
  const failFetch = async () => new Response(JSON.stringify({ success: false }), { status: 200 });
  const tsFail = await submitPost({
    env: { HITS, TURNSTILE_SECRET_KEY: 'secret-test', __TURNSTILE_FETCH: failFetch },
    request: mkPost(
      {
        name: 'HumanTool',
        url: 'https://humantool.ai',
        source_url: 'https://humantool.ai/pricing',
        _t: 4200,
        cf_turnstile_response: 'bad-token',
      },
      { cookie: verifiedCookie }
    ),
  });
  assert.equal(tsFail.status, 403);
  assert.equal((await tsFail.json()).code, 'turnstile_failed');

  // 6. Authenticated user + valid Turnstile + >=2500ms -> 200 verified:true, strips utm_* tracking params, persists source_url & authenticated_founder
  const tsOk = await submitPost({
    env: { HITS, TURNSTILE_SECRET_KEY: 'secret-test', __TURNSTILE_FETCH: okFetch },
    request: mkPost(
      {
        name: 'HumanTool',
        url: 'https://humantool.ai/?utm_source=baipiaoji-com&utm_medium=directory&utm_campaign=launch',
        source_url: 'https://humantool.ai/pricing',
        note: '50 free credits/month',
        _t: 4200,
        cf_turnstile_response: 'valid-turnstile-token',
      },
      { cookie: verifiedCookie }
    ),
  });
  assert.equal(tsOk.status, 200);
  const okJson = await tsOk.json();
  assert.equal(okJson.ok, true);
  assert.equal(okJson.verified, true);
  assert.equal(okJson.turnstile_verified, true);
  assert.equal(okJson.bound_account, true);
  assert.equal(okJson.submitter_class, 'authenticated_founder');
  const row = sql.prepare('SELECT url, note, account_id, submitter_class FROM submissions WHERE url = ?').get('https://humantool.ai/');
  assert.ok(row, 'Tracking params (utm_*) must be stripped before persistence');
  assert.match(row.note, /https:\/\/humantool\.ai\/pricing/);
  assert.equal(row.account_id, 'acc_verified_ts');
  assert.equal(row.submitter_class, 'authenticated_founder');

  // 7. Unauthenticated duplicate URL probe must return 401 auth_required_for_free_queue (never leak 200 already)
  const anonDup = await submitPost({
    env: { HITS, TURNSTILE_SECRET_KEY: 'secret-test', __TURNSTILE_FETCH: okFetch },
    request: mkPost({
      name: 'HumanTool',
      url: 'https://humantool.ai/',
      _t: 4200,
      cf_turnstile_response: 'valid-turnstile-token',
    }),
  });
  assert.equal(anonDup.status, 401);
  assert.equal((await anonDup.json()).code, 'auth_required_for_free_queue');

  // 8. Unverified email account (email_verified=0) is capped at UNVERIFIED_ACCOUNT_SUBMIT_LIMIT (2), 3rd returns 403 email_verification_required
  const unverifiedCookie = await seedSignedInCookie(HITS, {
    id: 'acc_unverified_cap',
    username: 'maker_unverified',
    email: 'farm@546899.xyz',
    emailVerified: 0,
  });
  for (let i = 1; i <= UNVERIFIED_ACCOUNT_SUBMIT_LIMIT; i++) {
    const r = await submitPost({
      env: { HITS, TURNSTILE_SECRET_KEY: 'secret-test', __TURNSTILE_FETCH: okFetch },
      request: mkPost(
        { name: `IndieTool ${i}`, url: `https://indie-tool-${i}.example`, _t: 4200, cf_turnstile_response: 'valid-turnstile-token' },
        { cookie: unverifiedCookie }
      ),
    });
    assert.equal(r.status, 200);
  }
  const overCap = await submitPost({
    env: { HITS, TURNSTILE_SECRET_KEY: 'secret-test', __TURNSTILE_FETCH: okFetch },
    request: mkPost(
      { name: 'IndieTool 3', url: 'https://indie-tool-3.example', _t: 4200, cf_turnstile_response: 'valid-turnstile-token' },
      { cookie: unverifiedCookie }
    ),
  });
  assert.equal(overCap.status, 403);
  assert.equal((await overCap.json()).code, 'email_verification_required');
});

test('Middleware enforces X-Robots-Tag: noindex, nofollow on /submit and /en/submit (GET & HEAD)', async () => {
  for (const method of ['GET', 'HEAD']) {
    for (const p of ['/submit', '/submit.html', '/en/submit', '/en/submit.html', '/%73ubmit']) {
      const res = await middlewareOnRequest({
        request: new Request('https://baipiaoji.com' + p, { method }),
        env: {},
        next: async () => new Response(method === 'HEAD' ? null : '<html></html>', { headers: { 'Content-Type': 'text/html' } }),
      });
      assert.equal(res.headers.get('X-Robots-Tag'), 'noindex, nofollow', `${method} ${p}`);
    }
  }
});

test('Built dist: /submit de-indexed & absent from sitemap, core comparison pages have visible FAQPage + ItemList parity', () => {
  assert.ok(existsSync(join(distRoot, 'sitemap.xml')), 'dist/sitemap.xml must exist');
  const sitemap = readFileSync(join(distRoot, 'sitemap.xml'), 'utf8');
  assert.equal(sitemap.includes('/submit</loc>'), false, '/submit must not appear in sitemap.xml');
  assert.equal(sitemap.includes('/en/submit</loc>'), false, '/en/submit must not appear in sitemap.xml');

  for (const rel of ['submit.html', 'en/submit.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.match(html, /<meta name="robots" content="noindex,\s*nofollow"\s*\/?>/i, `${rel} must carry noindex, nofollow`);
    assert.equal(/rel="alternate" hreflang=/i.test(html), false, `${rel} must not emit hreflang when noindex`);
  }

  // Core commercial SEO pages: indexable, in sitemap, canonical self-referencing, visible FAQPage + ItemList
  const corePages = [
    'coding-quota-board.html',
    'en/coding-quota-board.html',
    'llm-api-calculator.html',
    'en/llm-api-calculator.html',
    'subscription-audit.html',
    'en/subscription-audit.html',
    'c/api.html',
    'en/c/api.html',
    'c/coding.html',
    'en/c/coding.html',
    'dev-buying/index.html',
    'en/dev-buying/index.html',
  ];
  for (const rel of corePages) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.equal(/<meta name="robots" content="[^"]*noindex/i.test(html), false, `${rel} must be indexable`);
    const canon = (html.match(/<link rel="canonical" href="([^"]+)">/i) || [])[1];
    assert.ok(canon && sitemap.includes(`<loc>${canon}</loc>`), `${rel} canonical (${canon}) must be in sitemap.xml`);
    const lds = [...html.matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map((m) => JSON.parse(m[1]));
    const faq = lds.find((j) => j['@type'] === 'FAQPage');
    const itemList = lds.find((j) => j['@type'] === 'ItemList' || j.mainEntity?.['@type'] === 'ItemList');
    assert.ok(faq && Array.isArray(faq.mainEntity) && faq.mainEntity.length >= 3, `${rel} must emit FAQPage JSON-LD`);
    assert.ok(itemList, `${rel} must emit ItemList JSON-LD`);
    const bodyHtml = html.split('</head>')[1] || '';
    for (const q of faq.mainEntity) {
      assert.ok(bodyHtml.includes(q.name.slice(0, 18)), `${rel} FAQ question must be visible in HTML: ${q.name}`);
    }
  }

  // Gated calculators render <h1> before data-account-gate for SSR SEO snippet quality
  for (const rel of ['llm-api-calculator.html', 'en/llm-api-calculator.html', 'subscription-audit.html', 'en/subscription-audit.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    const h1Idx = html.indexOf('<h1');
    const gateIdx = html.indexOf('data-account-gate');
    assert.ok(h1Idx > 0 && gateIdx > h1Idx, `${rel} must render <h1> before data-account-gate`);
  }

  // Homepage launchpad links carry utm_source=bpj&utm_medium=prescan, auto-https inputmode="url", drawer triggers & collapsible walls
  for (const rel of ['index.html', 'en/index.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.ok(html.includes('name="utm_source" value="bpj"'), `${rel} launchpad form must set utm_source=bpj`);
    assert.ok(html.includes('name="utm_medium" value="prescan"'), `${rel} launchpad form must set utm_medium=prescan`);
    assert.ok(html.includes('data-bpj-submit-drawer="header"'), `${rel} header must wire submit drawer`);
    assert.ok(html.includes('inputmode="url"'), `${rel} launchpad input must set inputmode="url"`);
    assert.ok(html.includes('class="home-fold-wall home-picks-fold"'), `${rel} must fold quick-picks long-tail wall into <details>`);
    assert.ok(html.includes('class="home-fold-wall home-method-fold"'), `${rel} must fold verification link wall into <details>`);
  }

  // Wide comparison tables carry build-time data-label attributes for <768px vertical-card adaptation
  for (const rel of ['coding-quota-board.html', 'en/coding-quota-board.html', 'llm-api-calculator.html', 'c/coding.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.match(html, /<td\b[^>]*\bdata-label="[^"]+"/, `${rel} must stamp data-label onto comparison table cells`);
  }

  // AGI Scorecard Use-Case homepages & moved Scorecard pages fold non-core walls into <details> and stamp data-label onto wide tables
  const agiRoot = join(bpjRoot, '..', 'agiscorecard');
  for (const rel of ['index.html', 'cn.html']) {
    const html = readFileSync(join(agiRoot, rel), 'utf8');
    assert.ok(
      html.includes('class="uc-prompt-details"') || html.includes('class="agi-fold-wall"'),
      `agiscorecard/${rel} must fold long-tail prompt/link walls into <details>`
    );
  }
  for (const rel of ['scorecard.html', 'zh/scorecard.html']) {
    const html = readFileSync(join(agiRoot, rel), 'utf8');
    assert.ok(html.includes('class="agi-fold-wall"'), `agiscorecard/${rel} must fold long-tail walls into <details>`);
    assert.ok(html.includes('inputmode="url"'), `agiscorecard/${rel} scanner input must set inputmode="url"`);
    assert.match(html, /<td\b[^>]*\bdata-label="[^"]+"/, `agiscorecard/${rel} must stamp data-label onto wide tables`);
  }

  // Retired HTTP 410 /manju/* routes must stay completely absent from live index, search, llms, and primary nav
  assert.equal(sitemap.includes('/manju'), false, 'dist/sitemap.xml must not emit retired HTTP 410 /manju/* URLs');
  const llmsTxt = readFileSync(join(distRoot, 'llms.txt'), 'utf8');
  assert.equal(llmsTxt.includes('/manju/'), false, 'dist/llms.txt must not advertise retired HTTP 410 /manju/* URLs');
  const zhSearch = JSON.parse(readFileSync(join(distRoot, 'search-index.json'), 'utf8'));
  assert.equal(zhSearch.some((r) => String(r.u || '').includes('/manju/')), false, 'dist/search-index.json must not include retired /manju/* URLs');
  for (const rel of ['index.html', 'submit.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.equal(html.includes('href="/manju/"'), false, `${rel} must not link readers to retired HTTP 410 /manju/`);
  }

  // Paid placement compliance & Track B CTA telemetry parity (zero false/Link-Spam dofollow promises, zero stale upfrontFast19)
  for (const rel of ['submit.html', 'en/submit.html', 'advertise.html', 'en/advertise.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.equal(/永久\s*dofollow|permanent\s+dofollow|dofollow\s*(?:外链|链接|listing|editorial)/i.test(html), false, `${rel} must not promise paid dofollow links that contradict rel="sponsored" delivery`);
  }
  for (const rel of ['submit.html', 'en/submit.html']) {
    const html = readFileSync(join(distRoot, rel), 'utf8');
    assert.equal(html.includes('upfrontFast19'), false, `${rel} must not contain stale upfrontFast19 ID`);
    assert.ok(html.includes('id="upfrontFast29"') && html.includes('id="upfrontHome79"') && html.includes('id="upfrontAllTiers"'), `${rel} must wire aligned Track B CTA IDs`);
    assert.ok(html.includes('data-fast-track-checkout="submit_post"'), `${rel} post-submit CTAs must emit GA4 fast_track_checkout_click`);
  }
});
