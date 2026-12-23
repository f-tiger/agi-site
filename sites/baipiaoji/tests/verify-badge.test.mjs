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
        headers: { 'Content-Type': 'text/html; charset=utf-8' },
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
          return new Response('<html><body><main>App Login</main></body></html>', {
            status: 200,
            headers: { 'Content-Type': 'text/html; charset=utf-8' },
          });
        }
        assert.equal(fetchedUrl, 'https://acme-agent.ai/');
        return new Response(badgeHtml, {
          status: 200,
          headers: { 'Content-Type': 'text/html; charset=utf-8' },
        });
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

test('P2-R3/R4-01 & P2-R3/R4-02: linear-time O(N) scanner (<500ms on 512 KiB ReDoS/stack-DoS payloads) & HTML5 cloaking/container/entity hardening', () => {
  // Warm up V8 JIT once before timing linear-time budgets to eliminate cold-start CI flakes (R4-P2-2)
  inspectReciprocalBadgeHtml('<a href="https://baipiaoji.com">w</a>');

  // P2-R3-01 & P2-R4-01: 512 KiB adversarial unclosed-quote, unclosed-anchor, and mismatched-close-tag stack-DoS inputs must each finish in < 500 ms
  const redosCases = [
    ['unclosed_<a_"', '<a "'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 4)), 500_000],
    ['unclosed_<meta_"', '<meta "'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 7)), 500_000],
    ['unclosed_<script_"', '<script "'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 9)), 500_000],
    ['unclosed_<a_href>', '<a href="x">'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 12)), 500_000],
    ['unclosed_<template>', '<template>'.repeat(Math.floor(MAX_VERIFY_HTML_BYTES / 10)), 500_000],
    [
      'stack_dos_5k_19k',
      '<a href="https://baipiaoji.com">' + '<b hidden>'.repeat(5000) + '</i>'.repeat(19000) + 'BPJ</a>',
      120_000,
    ],
    [
      'stack_dos_492kib_20k_76k',
      '<a href="https://baipiaoji.com">' + '<b hidden>'.repeat(20000) + '</i>'.repeat(76000) + 'BPJ</a>',
      500_000,
    ],
  ];
  for (const [label, payload, minLen] of redosCases) {
    assert.ok(payload.length >= minLen, `${label} must be >= ${minLen} bytes (got ${payload.length})`);
    const t0 = performance.now();
    const res = inspectReciprocalBadgeHtml(payload);
    const elapsedMs = performance.now() - t0;
    assert.equal(res.dofollow, false, `${label} must not verify`);
    assert.ok(elapsedMs < 500, `${label} took ${elapsedMs.toFixed(1)}ms (>= 500ms linear-time budget)`);
  }

  // Stray '<' fast visible-text short-circuit inside <a> stays strictly linear and fast
  const strayLtPayload = '<a href="https://baipiaoji.com">' + '<'.repeat(500_000) + '</a>';
  const t0Stray = performance.now();
  const strayRes = inspectReciprocalBadgeHtml(strayLtPayload);
  const strayMs = performance.now() - t0Stray;
  assert.equal(strayRes.dofollow, true);
  assert.ok(strayMs < 500, `stray_lt_500k took ${strayMs.toFixed(1)}ms (>= 500ms budget)`);

  // P2-R3-02 & P2-R4-02: HTML5 entities, RCDATA/rawtext/plaintext containers, template breakout, hidden ancestors, nested same-tag cloaking, CSS4
  const blockedVectors = [
    ['entity_dec_nofollow', '<a href="https://baipiaoji.com" rel="&#110;ofollow">BPJ</a>', 'nofollow_present'],
    ['entity_hex_nofollow', '<a href="https://baipiaoji.com" rel="&#x6e;ofollow">BPJ</a>', 'nofollow_present'],
    ['entity_dec_sponsored', '<a href="https://baipiaoji.com" rel="&#115;ponsored">BPJ</a>', 'sponsored_or_ugc_present'],
    ['meta_entity_nofollow', '<meta name="robots" content="&#110;ofollow"><a href="https://baipiaoji.com">BPJ</a>', 'page_robots_nofollow'],
    ['meta_entity_none', '<meta name="robots" content="&#x6e;one"><a href="https://baipiaoji.com">BPJ</a>', 'page_robots_nofollow'],
    ['style_entity_colon', '<a href="https://baipiaoji.com" style="display&#58;none">BPJ</a>', 'empty_anchor_rejected'],
    ['style_named_colon', '<a href="https://baipiaoji.com" style="display&colon;none">BPJ</a>', 'empty_anchor_rejected'],
    ['rcdata_textarea', '<textarea><a href="https://baipiaoji.com">BPJ</a></textarea>', 'backlink_not_found'],
    ['rcdata_title', '<head><title><a href="https://baipiaoji.com">BPJ</a></title></head><body>hi</body>', 'backlink_not_found'],
    ['unclosed_script', '<script><a href="https://baipiaoji.com">BPJ</a>', 'backlink_not_found'],
    ['nested_template', '<template><template>x</template><a href="https://baipiaoji.com">BPJ</a></template>', 'backlink_not_found'],
    ['template_script_breakout', '<template><script>var s="</template>";</script><a href="https://baipiaoji.com">BPJ</a></template>', 'backlink_not_found'],
    ['template_textarea_breakout', '<template><textarea></template></textarea><a href="https://baipiaoji.com">BPJ</a></template>', 'backlink_not_found'],
    ['template_style_breakout', '<template><style>/*</template>*/</style><a href="https://baipiaoji.com">BPJ</a></template>', 'backlink_not_found'],
    ['template_comment_breakout', '<template><!-- </template> --><a href="https://baipiaoji.com">BPJ</a></template>', 'backlink_not_found'],
    ['rawtext_iframe', '<iframe><a href="https://baipiaoji.com">BPJ</a></iframe>', 'backlink_not_found'],
    ['rawtext_xmp', '<xmp><a href="https://baipiaoji.com">BPJ</a></xmp>', 'backlink_not_found'],
    ['rawtext_noembed', '<noembed><a href="https://baipiaoji.com">BPJ</a></noembed>', 'backlink_not_found'],
    ['rawtext_noframes', '<noframes><a href="https://baipiaoji.com">BPJ</a></noframes>', 'backlink_not_found'],
    ['plaintext_container', '<plaintext><a href="https://baipiaoji.com">BPJ</a>', 'backlink_not_found'],
    ['hidden_ancestor_display_none', '<div style="display:none"><a href="https://baipiaoji.com">Listed on BaiPiaoJi</a></div>', 'empty_anchor_rejected'],
    ['hidden_ancestor_attr_img', '<div hidden><a href="https://baipiaoji.com"><img src="https://baipiaoji.com/badge.svg" width="160" height="36"></a></div>', 'empty_anchor_rejected'],
    ['hidden_ancestor_visibility', '<footer style="visibility:hidden"><a href="https://baipiaoji.com">BPJ</a></footer>', 'empty_anchor_rejected'],
    ['nested_same_tag_hidden_span', '<a href="https://baipiaoji.com"><span style="display:none"><span></span>BPJ</span></a>', 'empty_anchor_rejected'],
    ['misnested_ancestor_close_cloak', '<div class="ok"><a href="https://baipiaoji.com"><span style="display:none"></div>BPJ</span></a>', 'empty_anchor_rejected'],
    ['css_opacity_dot0', '<a href="https://baipiaoji.com" style="opacity:.0">BPJ</a>', 'empty_anchor_rejected'],
    ['css_opacity_0pct', '<a href="https://baipiaoji.com" style="opacity:0%">BPJ</a>', 'empty_anchor_rejected'],
    ['css_visibility_collapse', '<a href="https://baipiaoji.com" style="visibility:collapse">BPJ</a>', 'empty_anchor_rejected'],
    ['css_fontsize_dot0px', '<a href="https://baipiaoji.com" style="font-size:.0px">BPJ</a>', 'empty_anchor_rejected'],
    ['css_fontsize_0vw', '<a href="https://baipiaoji.com" style="font-size:0vw">BPJ</a>', 'empty_anchor_rejected'],
    ['css_comment_display_none', '<a href="https://baipiaoji.com" style="display:/**/none">BPJ</a>', 'empty_anchor_rejected'],
    ['css_width_0', '<a href="https://baipiaoji.com" style="width:0px">BPJ</a>', 'empty_anchor_rejected'],
    ['css_height_0', '<a href="https://baipiaoji.com" style="height:.0%">BPJ</a>', 'empty_anchor_rejected'],
    ['empty_img_no_src', '<a href="https://baipiaoji.com"><img></a>', 'empty_anchor_rejected'],
    ['img_0px_dims', '<a href="https://baipiaoji.com"><img src="https://example.com/a.png" width="0px" height="0px"></a>', 'empty_anchor_rejected'],
    ['img_00_width', '<a href="https://baipiaoji.com"><img src="https://example.com/a.png" width="00"></a>', 'empty_anchor_rejected'],
    ['img_0pct_height', '<a href="https://baipiaoji.com"><img src="https://example.com/a.png" height="0%"></a>', 'empty_anchor_rejected'],
    ['leading_zero_zwsp', '<a href="https://baipiaoji.com">&#08203;</a>', 'empty_anchor_rejected'],
    ['named_zwsp', '<a href="https://baipiaoji.com">&ZeroWidthSpace;</a>', 'empty_anchor_rejected'],
    ['named_nobreak', '<a href="https://baipiaoji.com">&NoBreak;</a>', 'empty_anchor_rejected'],
    ['named_neg_thin_space', '<a href="https://baipiaoji.com">&NegativeThinSpace;</a>', 'empty_anchor_rejected'],
    ['named_neg_med_space', '<a href="https://baipiaoji.com">&NegativeMediumSpace;</a>', 'empty_anchor_rejected'],
    ['named_neg_thick_space', '<a href="https://baipiaoji.com">&NegativeThickSpace;</a>', 'empty_anchor_rejected'],
    ['named_neg_very_thin_space', '<a href="https://baipiaoji.com">&NegativeVeryThinSpace;</a>', 'empty_anchor_rejected'],
    ['named_thin_space', '<a href="https://baipiaoji.com">&ThinSpace;</a>', 'empty_anchor_rejected'],
    ['named_med_space', '<a href="https://baipiaoji.com">&MediumSpace;</a>', 'empty_anchor_rejected'],
    ['named_thick_space', '<a href="https://baipiaoji.com">&ThickSpace;</a>', 'empty_anchor_rejected'],
    ['named_very_thin_space', '<a href="https://baipiaoji.com">&VeryThinSpace;</a>', 'empty_anchor_rejected'],
    ['numeric_space_32', '<a href="https://baipiaoji.com">&#32;</a>', 'empty_anchor_rejected'],
    ['hidden_span_child', '<a href="https://baipiaoji.com"><span style="display:none">BPJ</span></a>', 'empty_anchor_rejected'],
  ];
  for (const [label, html, expectedReason] of blockedVectors) {
    const res = inspectReciprocalBadgeHtml(html);
    assert.equal(res.dofollow, false, `${label} must be rejected, got ${JSON.stringify(res)}`);
    assert.equal(res.reason, expectedReason, `${label} expected ${expectedReason}, got ${res.reason}`);
  }

  // Positive controls: genuine badge, text link, and links following closed hidden ancestors / templates / unclosed children
  const okBadge = inspectReciprocalBadgeHtml(
    '<a href="https://baipiaoji.com" rel="noopener"><img src="https://baipiaoji.com/assets/featured-badge.svg" alt="BaiPiaoJi" width="176" height="32"></a>'
  );
  assert.equal(okBadge.dofollow, true);
  assert.equal(okBadge.badgeEmbedded, true);

  for (const [label, html] of [
    ['after_hidden_div_unclosed_p', '<div hidden><p>notice</div><a href="https://baipiaoji.com">BPJ</a>'],
    ['after_non_target_anchor_unclosed_hidden', '<a href="https://other.example"><span hidden>tip</a><a href="https://baipiaoji.com">BPJ</a>'],
    ['after_closed_template', '<template><div>ignored</div></template><a href="https://baipiaoji.com">Featured on BaiPiaoJi</a>'],
  ]) {
    const ok = inspectReciprocalBadgeHtml(html);
    assert.equal(ok.dofollow, true, `${label} positive control must verify, got ${JSON.stringify(ok)}`);
  }
});

test('E5 flywheel: /badge/<slug>.svg sets badge_embedded, shared code hosts skip root fallback, and /submit & /tools/* wire conversion actions cleanly', async () => {
  // 1. Tool-specific /badge/<slug>.svg served by build.mjs counts as badgeEmbedded: true
  const slugBadge = inspectReciprocalBadgeHtml(
    '<a href="https://baipiaoji.com/tools/consensus.html?utm_source=badge" rel="noopener"><img src="https://baipiaoji.com/badge/consensus.svg" alt="BaiPiaoJi" width="236" height="40"></a>'
  );
  assert.equal(slugBadge.dofollow, true);
  assert.equal(slugBadge.badgeEmbedded, true);

  // Invalid badge path traversal / non-matching slug does NOT stamp badgeEmbedded
  const badSlugBadge = inspectReciprocalBadgeHtml(
    '<a href="https://baipiaoji.com" rel="noopener"><img src="https://baipiaoji.com/badge/../evil.svg" alt="BaiPiaoJi" width="236" height="40"></a>'
  );
  assert.equal(badSlugBadge.dofollow, true);
  assert.equal(badSlugBadge.badgeEmbedded, false);

  // 2. Shared code hosting subpath (github.com/acme/repo) must NOT fall back to fetching https://github.com/
  const fetchedUrls = [];
  const ghRes = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://github.com/acme/free-ai-tool' }),
    }),
    fetchImpl: async (u) => {
      fetchedUrls.push(u);
      return new Response('<html><body><a href="https://baipiaoji.com" rel="nofollow">BaiPiaoJi</a></body></html>', {
        status: 200,
        headers: { 'Content-Type': 'text/html; charset=utf-8' },
      });
    },
  });
  const ghJson = await ghRes.json();
  assert.equal(ghJson.verified, false);
  assert.equal(ghJson.reason, 'nofollow_present');
  assert.deepEqual(fetchedUrls, ['https://github.com/acme/free-ai-tool']);

  // 3. Built submit.html & en/submit.html wire verify-attempt/fail/ok telemetry, 16px subpath input, and honest Markdown nofollow note
  const vmMod = await import('node:vm');
  if (existsSync(join(distRoot, 'submit.html')) && existsSync(join(distRoot, 'en/submit.html'))) {
    for (const rel of ['submit.html', 'en/submit.html']) {
      const html = readFileSync(join(distRoot, rel), 'utf8');
      assert.ok(html.includes('/biz/badge/verify-attempt'), `${rel} must emit /biz/badge/verify-attempt`);
      assert.ok(html.includes('/biz/badge/verify-ok'), `${rel} must emit /biz/badge/verify-ok`);
      assert.ok(html.includes('/biz/badge/verify-fail/'), `${rel} must emit /biz/badge/verify-fail/*`);
      assert.ok(html.includes("dataset.badgeTargetInput='1'"), `${rel} must include optional badge target URL input`);
      assert.match(html, /\.badge-url-input\{[^}]*font-size:16px/, `${rel} .badge-url-input must be 16px for mobile`);
      assert.ok(html.includes("dataset.badgeMarkdownNote='1'"), `${rel} must explain GitHub README rel="nofollow"`);
      assert.ok(html.includes("querySelector('#vendorSponsor [data-commercial-action=\"vendor-sponsor\"]')"), `${rel} must align post-submit Creem fast_track_checkout_url`);

      // Verify safeBadgeTargetUrl keeps public subpaths while stripping query/hash and blocking SSRF/self-referential hosts
      const fnMatch = html.match(/function safeBadgeTargetUrl\(rawUrl\)\{[\s\S]*?\n  \}/);
      assert.ok(fnMatch, `${rel} must define safeBadgeTargetUrl`);
      const sandbox = { URL };
      vmMod.createContext(sandbox);
      vmMod.runInContext(fnMatch[0], sandbox);
      assert.equal(
        sandbox.safeBadgeTargetUrl('http://my-saas.ai/about?ref=secret#top'),
        'https://my-saas.ai/about'
      );
      assert.equal(sandbox.safeBadgeTargetUrl('github.com/acme/repo'), 'https://github.com/acme/repo');
      for (const blocked of [
        'http://127.0.0.1/admin',
        'https://localhost/badge',
        'https://internal.local/',
        'https://baipiaoji.com/tools/kimi',
        'https://user:pass@my-saas.ai/',
        'https://my-saas.ai:8443/',
      ]) {
        assert.equal(sandbox.safeBadgeTargetUrl(blocked), '', `safeBadgeTargetUrl must reject ${blocked}`);
      }
    }

    // 4. Built sprouting / zero-action tool pages (/tools/consensus, /tools/google-flow) surface quota boards, watch alerts & badge invite with zero fabricated affiliate links
    for (const [rel, expectedBoard] of [
      ['tools/consensus.html', '/search-quota-board'],
      ['en/tools/consensus.html', '/en/search-quota-board'],
      ['tools/google-flow.html', '/video-quota-planner'],
      ['en/tools/google-flow.html', '/en/video-quota-planner'],
    ]) {
      const html = readFileSync(join(distRoot, rel), 'utf8');
      assert.ok(html.includes('data-tool-next-actions="1"'), `${rel} must render .tool-next-actions bar`);
      assert.ok(html.includes(`href="https://baipiaoji.com${expectedBoard}"`), `${rel} must link to ${expectedBoard}`);
      assert.ok(html.includes('/submit#statusCheck"'), `${rel} must link makers to /submit#statusCheck`);
      assert.ok(html.includes('/api/verify-badge'), `${rel} embed details must explain /api/verify-badge`);
      assert.ok(html.includes('data-aff="0"'), `${rel} must preserve zero fabricated affiliate flag`);
      assert.equal(html.includes('data-aff="1"'), false, `${rel} must not fabricate affiliate IDs`);
      assert.ok(html.includes('.detail-stage .go-top>a{display:inline-flex'), `${rel} must style primary outbound CTA as prominent >=44px button`);
    }
    assert.ok(
      readFileSync(join(distRoot, 'tools/consensus.html'), 'utf8').includes('data-tool="metaso" data-target-domain="metaso.cn"'),
      'ZH /tools/consensus must surface CN-direct metaso alternative pill above the fold'
    );
    assert.ok(
      readFileSync(join(distRoot, 'tools/consensus.html'), 'utf8').includes('/video-quota-planner'),
      'ZH /tools/consensus peer bridge must cross-link /video-quota-planner'
    );
    for (const rel of ['submit.html', 'en/submit.html']) {
      const html = readFileSync(join(distRoot, rel), 'utf8');
      assert.ok(html.includes('id="statusCheckBadgeBox"') && html.includes('data-always-on-badge="1"'), `${rel} must render always-visible #statusCheckBadgeBox`);
      assert.ok(html.includes('id="statusCheckBadgeMount"'), `${rel} must mount always-visible #statusCheckBadgeMount`);
      assert.ok(html.includes('var cleanBadge=safeBadgeTargetUrl(raw)'), `${rel} status lookup must normalize http:// via safeBadgeTargetUrl`);
    }
  }
});

test('POST /api/verify-badge stamps submissions.badge_checked_at & logs zero-PII badge_verify_attempt / badge_verify_fail events (skipping QA)', async () => {
  const sql = new DatabaseSync(':memory:');
  sql.exec(`
    CREATE TABLE submissions (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      url TEXT NOT NULL,
      badge_verified_at TEXT DEFAULT '',
      badge_checked_at INTEGER DEFAULT 0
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
        bind(...args) { values = args; return stmt; },
        async run() {
          const r = sql.prepare(query).run(...values);
          return { success: true, meta: { changes: r.changes } };
        },
        async first() { return sql.prepare(query).get(...values) || null; },
        async all() { return { success: true, results: sql.prepare(query).all(...values) }; },
      };
      return stmt;
    },
  };
  sql.prepare('INSERT INTO submissions (name, url) VALUES (?, ?)').run('RetryTool', 'https://retry-tool.ai/');

  // 1. QA probe must NOT stamp badge_checked_at or pollute badge_events
  await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge?__qa=1', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'https://retry-tool.ai/' }),
    }),
    env: { DB: d1, HITS: d1 },
    nowMs: 1_800_000_001_000,
    fetchImpl: async () => new Response('<html><body>no link yet</body></html>', { status: 200, headers: { 'Content-Type': 'text/html' } }),
  });
  assert.equal(sql.prepare('SELECT badge_checked_at FROM submissions WHERE id = 1').get().badge_checked_at, 0);

  // 2. Real failed attempt stamps badge_checked_at AND logs badge_verify_attempt + badge_verify_fail
  const failRes = await handleVerifyBadge({
    request: new Request('https://baipiaoji.com/api/verify-badge', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: 'http://www.retry-tool.ai/' }),
    }),
    env: { DB: d1, HITS: d1 },
    nowMs: 1_800_000_010_000,
    fetchImpl: async () => new Response('<html><body><a href="https://baipiaoji.com" rel="nofollow">BPJ</a></body></html>', { status: 200, headers: { 'Content-Type': 'text/html' } }),
  });
  assert.equal((await failRes.json()).reason, 'nofollow_present');
  assert.equal(sql.prepare('SELECT badge_checked_at FROM submissions WHERE id = 1').get().badge_checked_at, 1_800_000_010_000);
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM badge_events WHERE event = 'badge_verify_attempt'").get().n, 1);
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM badge_events WHERE event = 'badge_verify_fail' AND tier = 'nofollow_present'").get().n, 1);

  // 3. submit.js receipt & ad-draft.js rescue email must point to visible #statusCheck (never hidden #vendorBadgeTrack)
  const submitJs = readFileSync(join(bpjRoot, 'functions/api/submit.js'), 'utf8');
  assert.equal(submitJs.includes('#vendorBadgeTrack'), false, 'submit.js receipt must not point to hidden #vendorBadgeTrack');
  assert.ok(submitJs.includes('#statusCheck'), 'submit.js receipt must point to visible #statusCheck');
  const adDraftJs = readFileSync(join(bpjRoot, 'functions/api/ad-draft.js'), 'utf8');
  assert.equal(adDraftJs.includes('#vendorBadgeTrack'), false, 'ad-draft.js rescue email must not point to hidden #vendorBadgeTrack');
  assert.ok(adDraftJs.includes('#statusCheck'), 'ad-draft.js rescue email must point to visible #statusCheck');

  // 4. Probe headers & FleetAnalyticsProbe UA must not pollute D1 telemetry or stamp badge_checked_at
  for (const hdrs of [
    { 'X-Probe': 'fleet-probe' },
    { 'X-Agi-Probe': '1' },
    { 'X-QA-Skip-Telemetry': '1' },
    { 'User-Agent': 'FleetAnalyticsProbe/1.0 (+ci)' },
  ]) {
    await handleVerifyBadge({
      request: new Request('https://baipiaoji.com/api/verify-badge', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', ...hdrs },
        body: JSON.stringify({ url: 'https://retry-tool.ai/' }),
      }),
      env: { DB: d1, HITS: d1 },
      nowMs: 1_800_000_020_000,
      fetchImpl: async () => new Response('<html><body>no link</body></html>', { status: 200, headers: { 'Content-Type': 'text/html' } }),
    });
  }
  assert.equal(sql.prepare('SELECT badge_checked_at FROM submissions WHERE id = 1').get().badge_checked_at, 1_800_000_010_000);
  assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM badge_events WHERE event = 'badge_verify_attempt'").get().n, 1);

  // 5. /api/verify-badge is rate-limited and probe UAs classify as declared_automation
  const { RULES, trafficClass } = await import('../lib/traffic-controls.mjs');
  assert.ok(RULES['/api/verify-badge'] && RULES['/api/verify-badge'].limit <= 10, '/api/verify-badge must be rate-limited');
  assert.equal(
    trafficClass(new Request('https://baipiaoji.com/api/verify-badge', { headers: { 'User-Agent': 'FleetAnalyticsProbe/1.0' } })),
    'declared_automation'
  );
});




