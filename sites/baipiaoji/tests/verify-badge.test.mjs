import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { DatabaseSync } from 'node:sqlite';
import {
  MAX_VERIFY_HTML_BYTES,
  handleVerifyBadge,
  inspectReciprocalBadgeHtml,
  onRequestGet,
  onRequestPost,
  validateBadgeTargetUrl,
} from '../functions/api/verify-badge.js';

const bpjRoot = join(dirname(fileURLToPath(import.meta.url)), '..');
const distRoot = join(bpjRoot, 'dist');

function makeD1() {
  const sql = new DatabaseSync(':memory:');
  sql.exec(`
    CREATE TABLE submissions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      url TEXT NOT NULL,
      badge_verified_at TEXT DEFAULT ''
    );
    CREATE TABLE hits (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      d TEXT NOT NULL,
      path TEXT NOT NULL,
      lang TEXT DEFAULT '',
      country TEXT DEFAULT '',
      ref TEXT DEFAULT '',
      ev TEXT DEFAULT ''
    );
  `);
  const d1 = {
    prepare(query) {
      let values = [];
      const stmt = {
        bind(...args) {
          values = args;
          return stmt;
        },
        async run() {
          const r = sql.prepare(query).run(...values);
          return { success: true, meta: { changes: r.changes } };
        },
        async first() {
          return sql.prepare(query).get(...values) || null;
        },
        async all() {
          return { success: true, results: sql.prepare(query).all(...values) };
        },
      };
      return stmt;
    },
  };
  return { sql, d1 };
}

test('validateBadgeTargetUrl enforces strict SSRF blocking on loopback, private IPv4, link-local, IPv6, metadata, and non-HTTP schemes', () => {
  const blockedTargets = [
    '',
    'javascript:alert(1)',
    'file:///etc/passwd',
    'ftp://files.example.org/badge',
    'data:text/html,<a href="https://baipiaoji.com">BPJ</a>',
    'http://localhost/app',
    'https://localhost:3000/',
    'http://sub.localhost/',
    'https://internal.local/pricing',
    'https://service.internal/',
    'http://127.0.0.1/',
    'http://127.0.1.25:8080/',
    'http://10.0.0.1/',
    'http://10.255.255.254/',
    'http://172.16.0.1/',
    'http://172.31.255.255/',
    'http://192.168.0.1/',
    'http://192.168.1.254/',
    'http://169.254.169.254/latest/meta-data/',
    'http://0.0.0.0/',
    'http://100.64.0.1/',
    'http://0x7f000001/',
    'http://2130706433/',
    'http://[::1]/',
    'http://[::]/',
    'http://[fe80::1]/',
    'http://[fd00::1]/',
    'http://[::ffff:169.254.169.254]/',
    'https://user:pass@saas-tool.io/',
    'https://saas-tool.io:8443/',
    'https://baipiaoji.com/',
    'https://www.baipiaoji.com/',
  ];

  for (const raw of blockedTargets) {
    const res = validateBadgeTargetUrl(raw);
    assert.equal(res.ok, false, `Expected SSRF block on ${raw}, got ${JSON.stringify(res)}`);
  }

  const valid = validateBadgeTargetUrl('https://acme-agent.ai/pricing#section');
  assert.equal(valid.ok, true);
  assert.equal(valid.canonicalHttpsOrigin, 'https://acme-agent.ai');
  assert.equal(valid.bareHost, 'acme-agent.ai');
  assert.equal(valid.href, 'https://acme-agent.ai/pricing');
});

test('POST /api/verify-badge blocks SSRF & unsafe redirects, verifies SVG reciprocal backlink, and logs D1 badge_verified', async () => {
  // GET rejected with 405
  assert.equal((await onRequestGet()).status, 405);

  // SSRF request never triggers fetchImpl
  const ssrfRes = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'http://169.254.169.254/latest/meta-data/' }),
    }),
    fetchImpl: async () => {
      throw new Error('SSRF target must never be fetched');
    },
  });
  assert.equal(ssrfRes.status, 400);
  assert.equal((await ssrfRes.json()).code, 'badurl');

  // Redirect to internal IP or unrelated third-party domain is blocked
  const redirectSsrf = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://evil-redirect.ai/' }),
    }),
    fetchImpl: async () =>
      new Response(null, { status: 302, headers: { Location: 'http://127.0.0.1:8080/internal' } }),
  });
  const redirectJson = await redirectSsrf.json();
  assert.equal(redirectJson.verified, false);
  assert.equal(redirectJson.reason, 'unsafe_redirect_target');

  const crossDomainRedirect = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://spoof-redirect.ai/' }),
    }),
    fetchImpl: async () =>
      new Response(null, { status: 301, headers: { Location: 'https://other-verified-tool.io/' } }),
  });
  assert.equal((await crossDomainRedirect.json()).reason, 'cross_domain_redirect_blocked');

  // Nofollow link and page-level robots nofollow are rejected honestly
  assert.equal(
    inspectReciprocalBadgeHtml(
      '<a href="https://baipiaoji.com" rel="noopener nofollow"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="Featured on BaiPiaoJi"></a>'
    ).reason,
    'nofollow_present'
  );
  assert.equal(
    inspectReciprocalBadgeHtml(
      '<meta name="robots" content="index, nofollow"><a href="https://baipiaoji.com">Featured on BaiPiaoJi</a>'
    ).reason,
    'page_robots_nofollow'
  );

  // Oversized >512KB HTML stream is safely truncated without crashing
  const hugePadding = 'x'.repeat(MAX_VERIFY_HTML_BYTES + 40_000);
  const cappedRes = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://huge-page.ai/' }),
    }),
    fetchImpl: async () =>
      new Response(`<html><body>${hugePadding}<a href="https://baipiaoji.com">Late link</a></body></html>`, {
        status: 200,
      }),
  });
  const cappedJson = await cappedRes.json();
  assert.equal(cappedJson.ok, true);
  assert.equal(cappedJson.verified, false);
  assert.equal(cappedJson.reason, 'backlink_not_found');

  // Valid self-hosted SVG badge snippet on homepage (even when deep product URL /app was submitted) verifies & logs D1
  const { sql, d1 } = makeD1();
  sql.prepare('INSERT INTO submissions (name, url) VALUES (?, ?)').run('AcmeAgent', 'https://acme-agent.ai/app');

  const badgeHtml =
    '<html><body><footer><a href="https://baipiaoji.com" target="_blank" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="Featured on BaiPiaoJi" width="176" height="32" /></a></footer></body></html>';

  const okRes = await onRequestPost({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://acme-agent.ai/app' }),
    }),
    env: {
      DB: d1,
      HITS: d1,
      __VERIFY_BADGE_FETCH: async (fetchedUrl) => {
        if (fetchedUrl === 'https://acme-agent.ai/app') {
          return new Response('<html><body><main>App Login</main></body></html>', { status: 200 });
        }
        assert.equal(fetchedUrl, 'https://acme-agent.ai/');
        return new Response(badgeHtml, { status: 200 });
      },
    },
  });
  assert.equal(okRes.status, 200);
  const okJson = await okRes.json();
  assert.equal(okJson.ok, true);
  assert.equal(okJson.verified, true);
  assert.equal(okJson.tier, 'badge_verified_fasttrack');
  assert.equal(okJson.badge_embedded, true);
  assert.equal(okJson.origin, 'https://acme-agent.ai');

  const subRow = sql.prepare('SELECT badge_verified_at FROM submissions WHERE id = 1').get();
  assert.ok(subRow.badge_verified_at.length >= 10, 'submissions.badge_verified_at must be stamped');
  assert.equal(
    sql.prepare("SELECT COUNT(*) AS n FROM hits WHERE path = '/biz/badge/verified' AND ev = 'biz'").get().n,
    1,
    'hits table must log /biz/badge/verified for badgeVerifiedCount'
  );
  assert.equal(
    sql.prepare("SELECT COUNT(*) AS n FROM badge_events WHERE event = 'badge_verified' AND tier = 'badge_verified_fasttrack'").get().n,
    1,
    'badge_events table must log badge_verified row'
  );
});

test('Self-hosted SVG badge, Dual Fast-Track Gate invariants (RATCHET-005/013/014), and CRAWL_BUDGET_NOINDEX thin-page diet', () => {
  const svgPath = join(bpjRoot, 'assets/featured-badge.svg');
  assert.ok(existsSync(svgPath), 'assets/featured-badge.svg must exist');
  const svg = readFileSync(svgPath, 'utf8');
  assert.match(svg, /<svg\b[^>]*width="176"[^>]*height="32"/);

  const siteShellJs = readFileSync(join(bpjRoot, 'assets/site-shell.js'), 'utf8');
  assert.equal(/fasttrack19/i.test(siteShellJs), false, 'RATCHET-014: zero fasttrack19 in site-shell.js');
  assert.ok(siteShellJs.includes('/api/verify-badge'), 'site-shell.js drawer must wire /api/verify-badge');
  assert.ok(siteShellJs.includes('featured-badge.svg'), 'site-shell.js drawer must offer featured-badge.svg snippet');
  assert.ok(siteShellJs.includes('fasttrack29') && siteShellJs.includes('homepage79'), 'site-shell.js must keep $29/$79 Creem SKUs');
  assert.ok(siteShellJs.includes('data-drawer-badge-tab="nextjs"'), 'site-shell.js drawer must offer Next.js badge tab');
  assert.ok(siteShellJs.includes('data-verify-badge-preview="1"'), 'site-shell.js drawer must preview /api/verify-badge checks');
  assert.ok(siteShellJs.includes('selectDrawerSnippet(true)'), 'site-shell.js drawer must auto-select badge snippet post-submit');

  const styleCss = readFileSync(join(bpjRoot, 'assets/style.css'), 'utf8');
  assert.match(
    styleCss,
    /\.submit-form input,\s*\.submit-form textarea\s*\{[^}]*font-size:\s*16px/,
    'Desktop .submit-form inputs/textareas must be >=16px'
  );

  const buildMjs = readFileSync(join(bpjRoot, 'scripts/build.mjs'), 'utf8');
  assert.ok(buildMjs.includes('annotateResponsiveTables'), 'RATCHET-013: annotateResponsiveTables preserved');
  assert.ok(buildMjs.includes('data-rsi-bpj-proof="1"'), 'RATCHET-005: data-rsi-bpj-proof="1" preserved');
  assert.ok(buildMjs.includes('/api/verify-badge'), 'build.mjs must wire /api/verify-badge');
  assert.ok(buildMjs.includes('CRAWL_BUDGET_NOINDEX'), 'build.mjs must enforce CRAWL_BUDGET_NOINDEX');
  assert.ok(buildMjs.includes('https://baipiaoji.com/assets/featured-badge.svg'), 'build.mjs must embed self-hosted SVG badge snippet');
  assert.ok(buildMjs.includes('data-badge-vs-paid="1"'), 'build.mjs must show Instant Queue Jump vs $29 side-by-side comparison');
  assert.ok(buildMjs.includes('BADGE_NEXTJS'), 'build.mjs must offer Next.js JSX badge snippet');
  assert.ok(buildMjs.includes('autoSelect:true'), 'build.mjs must auto-select badge snippet right after submit success');
  assert.ok(buildMjs.includes("dataset.verifyBadgePreview='1'"), 'build.mjs must render /api/verify-badge queue-jump preview');

  if (existsSync(join(distRoot, 'sitemap.xml'))) {
    assert.ok(existsSync(join(distRoot, 'assets/featured-badge.svg')), 'dist/assets/featured-badge.svg must be built');
    const sitemap = readFileSync(join(distRoot, 'sitemap.xml'), 'utf8');

    for (const rel of ['submit.html', 'en/submit.html']) {
      const submitHtml = readFileSync(join(distRoot, rel), 'utf8');
      assert.ok(submitHtml.includes('data-badge-vs-paid="1"'), `${rel} must include side-by-side badge vs paid comparison`);
      assert.ok(submitHtml.includes('BADGE_NEXTJS'), `${rel} must include Next.js badge snippet`);
      assert.ok(submitHtml.includes("dataset.verifyBadgePreview='1'"), `${rel} must include /api/verify-badge preview`);
      if (rel === 'en/submit.html') {
        const cmpMatch = submitHtml.match(/<div class="badge-compare-grid"[^>]*>([\s\S]*?)<\/div>\s*<p class="badge-compare-foot">/);
        assert.ok(cmpMatch && !/[\u4e00-\u9fff]/.test(cmpMatch[1]), 'EN badge vs paid comparison must not leak Chinese');
      }
    }

    // High-value hubs & flagship comparison/tool pages remain indexable and in sitemap.xml
    for (const keepUrl of [
      'https://baipiaoji.com/',
      'https://baipiaoji.com/en/',
      'https://baipiaoji.com/en/video-quota-planner',
      'https://baipiaoji.com/coding-quota-board',
      'https://baipiaoji.com/c/coding',
      'https://baipiaoji.com/vs/',
      'https://baipiaoji.com/vs/deepseek-vs-kimi',
    ]) {
      assert.ok(sitemap.includes(`<loc>${keepUrl}</loc>`), `Core URL must stay in sitemap.xml: ${keepUrl}`);
    }

    // Secondary combinatoric /vs/ tail pages must carry noindex, follow and be excluded from sitemap.xml
    const vsFiles = readdirSync(join(distRoot, 'vs')).filter((f) => f.endsWith('.html') && f !== 'index.html');
    let noindexedVsCount = 0;
    for (const f of vsFiles) {
      const html = readFileSync(join(distRoot, 'vs', f), 'utf8');
      if (/<meta name="robots" content="noindex,\s*follow">/i.test(html)) {
        noindexedVsCount++;
        const slug = f.replace(/\.html$/, '');
        assert.equal(sitemap.includes(`/vs/${slug}</loc>`), false, `Noindexed /vs/${slug} must be excluded from sitemap.xml`);
      }
    }
    assert.ok(noindexedVsCount >= 100, `Expected >=100 combinatoric tail /vs/ pages on CRAWL_BUDGET_NOINDEX diet, got ${noindexedVsCount}`);
  }
});
