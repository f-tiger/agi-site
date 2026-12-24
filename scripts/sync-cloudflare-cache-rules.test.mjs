import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_DOMAINS,
  HIBERNATED_HOSTS,
  buildZoneRuleSpecs,
  evaluateCacheDecision,
  mergeRules,
  parseArgs,
  run,
  sameRules,
} from './sync-cloudflare-cache-rules.mjs';

test('all generated cache rules stay within Free plan limit and use Free-plan-compatible syntax', () => {
  for (const domain of DEFAULT_DOMAINS) {
    const rules = buildZoneRuleSpecs(domain);
    assert.ok(rules.length <= 4 && rules.length >= 3, domain);
    assert.equal(rules[rules.length - 1].description, '04-Cache-Bypass-Private-Auth-API-SR');
    assert.equal(rules[rules.length - 1].action_parameters.cache, false);
    for (const r of rules) {
      assert.equal(r.action, 'set_cache_settings');
      assert.ok(!/\bmatches\b/.test(r.expression), `Free plan forbids regex matches in ${r.description}`);
    }
  }
  // agiscorecard.com zone includes hibernated subsites rule
  const agiRules = buildZoneRuleSpecs('agiscorecard.com');
  assert.equal(agiRules.length, 4);
  assert.equal(agiRules[2].description, '03-Cache-Hibernated-Subsites-HTML');
  assert.ok(HIBERNATED_HOSTS.includes('35.agiscorecard.com'));
  assert.ok(HIBERNATED_HOSTS.includes('play.agiscorecard.com'));
  assert.ok(!HIBERNATED_HOSTS.includes('siteready.agiscorecard.com'));
  assert.ok(!HIBERNATED_HOSTS.includes('source.agiscorecard.com'));
});

test('last-match-wins evaluator strictly bypasses dynamic, auth, API, SiteReady, DPP, probes, and cookies', () => {
  // SiteReady dynamic app & statutory DPP routes must ALWAYS bypass
  assert.equal(evaluateCacheDecision('agiscorecard.com', {host: 'siteready.agiscorecard.com', path: '/'}).cache, false);
  assert.equal(evaluateCacheDecision('agiscorecard.com', {host: 'siteready.agiscorecard.com', path: '/01/04260000000012'}).cache, false);
  assert.equal(evaluateCacheDecision('agiscorecard.com', {host: 'siteready.agiscorecard.com', path: '/p/demo'}).cache, false);
  // Private, auth, API, member, analytics frame, Jarvis must ALWAYS bypass
  for (const path of ['/api/pulse', '/auth/account', '/account', '/en/account', '/members.html', '/en/members.html', '/it/members.html', '/analytics-assets/frame.html', '/analytics-assets/frame', '/jarvis', '/zh/jarvis', '/e', '/mcp']) {
    assert.equal(evaluateCacheDecision('agiscorecard.com', {path}).cache, false, path);
    assert.equal(evaluateCacheDecision('getecoback.com', {path}).cache, false, path);
    assert.equal(evaluateCacheDecision('baipiaoji.com', {path}).cache, false, path);
  }
  // Probes & session cookies must ALWAYS bypass
  assert.equal(evaluateCacheDecision('getecoback.com', {path: '/', query: '__probe=1'}).cache, false);
  assert.equal(evaluateCacheDecision('agiscorecard.com', {path: '/', query: '__ci=1'}).cache, false);
  assert.equal(evaluateCacheDecision('baipiaoji.com', {path: '/', cookie: 'fleet_session=tok123'}).cache, false);
  assert.equal(evaluateCacheDecision('getecoback.com', {path: '/guide/was-bedeutet-btu.html', cookie: 'member_session=xyz'}).cache, false);
});

test('caches public HTML (15m), hibernated subsites (1h), and versioned analytics/static assets (24h)', () => {
  const ecoHome = evaluateCacheDecision('getecoback.com', {path: '/guide/was-bedeutet-btu.html'});
  assert.equal(ecoHome.cache, true);
  assert.equal(ecoHome.edgeTtl, 900);

  const hibernated = evaluateCacheDecision('agiscorecard.com', {host: '35.agiscorecard.com', path: '/cards'});
  assert.equal(hibernated.cache, true);
  assert.equal(hibernated.edgeTtl, 3600);

  // Versioned analytics module with ?v= hash is cached 24h (and NOT bypassed!)
  const analyticsJs = evaluateCacheDecision('getecoback.com', {path: '/analytics-assets/consent.mjs', query: 'v=6160451f437b'});
  assert.equal(analyticsJs.cache, true);
  assert.equal(analyticsJs.edgeTtl, 86400);

  // Analytics frame.html stays bypassed even with ?v=
  const analyticsFrame = evaluateCacheDecision('getecoback.com', {path: '/analytics-assets/frame.html', query: 'v=6160451f437b'});
  assert.equal(analyticsFrame.cache, false);
});

test('mergeRules preserves non-owned user rules and replaces owned 01-04-Cache rules idempotently', () => {
  const managed = buildZoneRuleSpecs('getecoback.com');
  const existing = [
    {description: 'Custom-User-Rule', expression: '(http.request.uri.path eq "/custom")', action: 'set_cache_settings', action_parameters: {cache: false}, enabled: true},
    {description: '01-Cache-Old', expression: '(true)', action: 'set_cache_settings', action_parameters: {cache: true}, enabled: true},
  ];
  const merged = mergeRules(existing, managed);
  assert.equal(merged.length, 1 + managed.length);
  assert.equal(merged[0].description, 'Custom-User-Rule');
  assert.equal(merged[merged.length - 1].description, '04-Cache-Bypass-Private-Auth-API-SR');
  assert.equal(sameRules(merged, mergeRules(merged, managed)), true);
});

test('CLI offline dry-run succeeds without token and parseArgs validates domains', async () => {
  assert.deepEqual(parseArgs(['--dry-run', '--domains=getecoback.com,agiscorecard.com']), {
    dryRun: true,
    strict: false,
    domains: ['getecoback.com', 'agiscorecard.com'],
  });
  let out = '';
  const code = await run(['--dry-run'], {env: {}, log: s => { out += s; }, warn: () => {}});
  assert.equal(code, 0);
  const parsed = JSON.parse(out);
  assert.equal(parsed.status, 'planned-offline');
  assert.equal(parsed.domains.length, 4);
});
