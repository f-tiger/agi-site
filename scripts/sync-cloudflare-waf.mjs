#!/usr/bin/env node
// Edge anti-bot WAF rules for the fleet zones, managed through the official
// Cloudflare Rulesets API (phase http_request_firewall_custom).
//
//   node scripts/sync-cloudflare-waf.mjs --dry-run [--domains=agiscorecard.com,baipiaoji.com]
//   CLOUDFLARE_API_TOKEN=... node scripts/sync-cloudflare-waf.mjs [--domains=...]
//
// Zero dependencies (Node >= 18 global fetch). Only rules whose description
// starts with "01-", "02-" or "03-" are owned by this script; they are placed
// first, in order, and every other custom rule is preserved after them.
// A missing token or a 401/403 is reported as "blocked" with the permission to
// enable and exits 0, so it can never block a Worker deployment (use --strict
// for a non-zero exit). Nothing is written in --dry-run.
import {pathToFileURL} from 'node:url';

export const API = 'https://api.cloudflare.com/client/v4';
export const PHASE = 'http_request_firewall_custom';
export const DEFAULT_DOMAINS = ['agiscorecard.com', 'baipiaoji.com', 'getecoback.com', 'thedollscout.com'];
export const OWNED_PREFIX = /^0[1-3]-/;
// Custom rules per zone by plan (Cloudflare WAF custom rules availability).
export const PLAN_LIMITS = {free: 5, pro: 20, business: 100, enterprise: 1000};
export const PERMISSION_HINT = [
  'Cloudflare token is missing or lacks permission for WAF custom rules.',
  'Create/edit the API token at https://dash.cloudflare.com/profile/api-tokens with:',
  '  - Zone > Zone > Read',
  '  - Zone > Zone WAF > Edit',
  'scoped to the zones being synced, then expose it as CLOUDFLARE_API_TOKEN.',
  'Worker deployments are unaffected; WAF rules were left unchanged.'
].join('\n');

// Rule data stays structured so tests can evaluate it; expressions are generated.
// Paths beyond the requested list are live, registered endpoints in this repo:
// payment webhooks (buysomething, localebatch) and MCP remotes from server.json.
export const RULE_SPECS = [
  {
    ref: 'fleet_waf_01_allow',
    description: '01-Allow-AI-Search-And-Probes',
    action: 'skip',
    verifiedBot: true,
    userAgents: [
      'GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot', 'Claude-User',
      'PerplexityBot', 'Perplexity-User', 'Google-Extended', 'Applebot',
      'Redditbot', 'Twitterbot', 'Slackbot', 'Discordbot', 'TelegramBot',
      'LinkedInBot', 'WhatsApp', 'facebookexternalhit', 'camo', 'IndexNow',
      'baipiaoji-submit-preflight', 'bpj-ci-selfcheck',
      'FleetAnalyticsProbe', 'Fleet-ReadOnly-Verification', 'LocaleBatch-release-check',
      'getecoback-ci', 'Web3Workbench-growth-healthbot',
      'agi-site-workbench-healthbot', 'agi-site-deploy-selfcheck',
      'buysomething-deploy-selfcheck-bot'
    ],
    queries: ['__probe=1', 'ci_audit=1'],
    pathPrefixes: [
      '/api/webhooks/', '/api/internal/', '/api/mcp/', '/mcp/', '/.well-known/',
      '/badge/', '/og-image', '/api/audit', '/api/preflight-preview',
      '/01/', '/p/', '/api/public/', '/api/scorecard/badge/'
    ],
    paths: [
      '/api/mcp', '/mcp', '/llms.txt', '/llms-full.txt', '/robots.txt', '/sitemap.xml',
      '/sitemap-eu-scorecards.xml', '/atom.xml', '/api/badge',
      '/skill.md', '/SKILL.md', '/for-agents.md', '/index.md', '/cn.md',
      '/use-cases.json', '/use-cases.md', '/use-cases-feed.xml', '/feed.xml',
      '/data.json', '/pricing.md', '/limits.json',
      '/16507d8e1997c4be371f5fbaf7ac1985.txt',
      '/e8a4f92c1b7d4e6a9c3f0b2d5e7a8c1f.txt',
      '/eff219820305c3a59bff78b81c57ffe9.txt',
      '/dc2860e32f47689a11c7bc07a21f6ffb.txt',
      '/0252657e77641154c50b39045dc829f8.txt',
      '/816f437725e9d52bb812b43e1a9a6da4.txt',
      '/03d43ec23401d347f61efae83b769f8f.txt',
      '/ffa7fb31bd263092fb0de6d66702afd1.txt',
      '/52ffc803781c1d19da8ebcb389ca4904.txt',
      '/0f74dbb0390c418e07ceaf696f0aad88.txt',
      '/fdbfa4b38443d799aba748f3be1d5221.txt',
      '/api/account-fleet', '/api/public/audit-json',
      '/api/checkout-link', '/api/creem/checkout',
      '/api/webhook', '/api/pack/webhook', '/api/tradetwin/webhook',
      '/api/skillshield/mcp', '/api/ai-mcp', '/api/startup-mcp', '/api/trade-mcp', '/api/video-mcp', '/api/home-mcp'
    ]
  },
  {
    ref: 'fleet_waf_02_block',
    description: '02-Block-EmptyUA-And-Scanners',
    action: 'block',
    emptyUserAgent: true,
    userAgents: ['HeadlessChrome', 'Playwright', 'Puppeteer', 'PhantomJS', 'Selenium', 'python-requests', 'Go-http-client', 'Scrapy', 'Bytespider', 'PetalBot'],
    pathContains: ['/wp-', '.php', '/.env', '/.git']
  },
  {
    ref: 'fleet_waf_03_challenge',
    description: '03-Challenge-Chrome116-And-CloudASN',
    action: 'managed_challenge',
    userAgents: ['Chrome/116.'],
    userAgentAll: [['Linux x86_64', 'Chrome/11']],
    asns: [15169, 396982, 16509, 14618, 14061, 24940, 16276, 20473, 63949, 45102, 132203]
  }
];

const q = s => JSON.stringify(String(s));

// Free-plan compatible syntax only: eq/contains/in, starts_with(), cf.client.bot,
// ip.src.asnum. No regex `matches` (Business/WAF Advanced only).
export function expressionFor(spec) {
  const parts = [];
  if (spec.verifiedBot) parts.push('(cf.client.bot)');
  if (spec.emptyUserAgent) parts.push('(http.user_agent eq "")');
  for (const ua of spec.userAgents || []) parts.push(`(http.user_agent contains ${q(ua)})`);
  for (const all of spec.userAgentAll || []) parts.push('(' + all.map(ua => `http.user_agent contains ${q(ua)}`).join(' and ') + ')');
  for (const v of spec.queries || []) parts.push(`(http.request.uri.query contains ${q(v)})`);
  for (const p of spec.pathPrefixes || []) parts.push(`(starts_with(http.request.uri.path, ${q(p)}))`);
  if (spec.paths?.length) parts.push(`(http.request.uri.path in {${spec.paths.map(q).join(' ')}})`);
  for (const p of spec.pathContains || []) parts.push(`(http.request.uri.path contains ${q(p)})`);
  if (spec.asns?.length) parts.push(`(ip.src.asnum in {${spec.asns.join(' ')}})`);
  return parts.join(' or ');
}

export function buildRules(specs = RULE_SPECS) {
  return specs.map(spec => {
    const rule = {ref: spec.ref, description: spec.description, expression: expressionFor(spec), action: spec.action, enabled: true};
    // In the custom-rules phase, "skip the rest of this phase" is expressed as
    // ruleset:"current"; the API's `phases` list only accepts later phases.
    if (spec.action === 'skip') rule.action_parameters = {ruleset: 'current'};
    return rule;
  });
}

// Mirror of the generated expression for unit tests and dry-run explanations.
export function specMatches(spec, {ua = '', path = '/', query = '', asn = 0, verifiedBot = false} = {}) {
  if (spec.verifiedBot && verifiedBot) return true;
  if (spec.emptyUserAgent && ua === '') return true;
  if ((spec.userAgents || []).some(t => ua.includes(t))) return true;
  if ((spec.userAgentAll || []).some(all => all.every(t => ua.includes(t)))) return true;
  if ((spec.queries || []).some(t => query.includes(t))) return true;
  if ((spec.pathPrefixes || []).some(p => path.startsWith(p))) return true;
  if ((spec.paths || []).includes(path)) return true;
  if ((spec.pathContains || []).some(p => path.includes(p))) return true;
  return (spec.asns || []).includes(Number(asn));
}

// First matching rule wins; skip ends evaluation of this phase.
export function evaluate(request, specs = RULE_SPECS) {
  const hit = specs.find(spec => specMatches(spec, request));
  return hit ? hit.action : 'none';
}

const KEEP = ['ref', 'description', 'expression', 'action', 'action_parameters', 'enabled', 'logging'];
const pick = rule => Object.fromEntries(KEEP.filter(k => rule[k] !== undefined).map(k => [k, rule[k]]));
const comparable = rule => JSON.stringify([rule.description || '', rule.expression, rule.action, rule.action_parameters || null, rule.enabled !== false]);

export function mergeRules(existing = [], managed = buildRules()) {
  const preserved = existing.filter(rule => !OWNED_PREFIX.test(rule.description || '')).map(pick);
  return [...managed, ...preserved];
}

export function sameRules(a = [], b = []) {
  return a.length === b.length && a.every((rule, i) => comparable(rule) === comparable(b[i]));
}

export function planLimit(zone) {
  const id = String(zone?.plan?.legacy_id || zone?.plan?.name || 'free').toLowerCase();
  return PLAN_LIMITS[Object.keys(PLAN_LIMITS).find(k => id.includes(k)) || 'free'];
}

export function parseArgs(argv) {
  const opts = {dryRun: false, strict: false, domains: [...DEFAULT_DOMAINS]};
  for (const arg of argv) {
    if (arg === '--dry-run') opts.dryRun = true;
    else if (arg === '--strict') opts.strict = true;
    else if (arg.startsWith('--domains=')) opts.domains = arg.slice(10).split(',').map(d => d.trim().toLowerCase()).filter(Boolean);
    else throw Error('Unknown argument: ' + arg);
  }
  if (!opts.domains.length) throw Error('--domains needs at least one zone');
  for (const d of opts.domains) if (!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$/.test(d)) throw Error('Invalid domain: ' + d);
  opts.domains = [...new Set(opts.domains)];
  return opts;
}

export class CloudflareError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export function client(token, fetchImpl = fetch) {
  return async function call(method, path, body) {
    const res = await fetchImpl(API + path, {
      method,
      headers: {Authorization: 'Bearer ' + token, 'Content-Type': 'application/json'},
      ...(body ? {body: JSON.stringify(body)} : {}),
      signal: AbortSignal.timeout(30000)
    });
    let data = {};
    try { data = await res.json(); } catch {}
    if (!res.ok || data.success === false) {
      const detail = (data.errors || []).map(e => (e.code ? e.code + ' ' : '') + e.message).join('; ') || res.statusText || 'request failed';
      throw new CloudflareError(res.status, `${method} ${path}: HTTP ${res.status} ${detail}`);
    }
    return data.result;
  };
}

export async function syncZone(call, domain, {dryRun = false} = {}) {
  const zones = await call('GET', '/zones?name=' + encodeURIComponent(domain) + '&status=active');
  const zone = zones?.[0];
  if (!zone?.id) throw new CloudflareError(404, 'Zone not found or not visible to this token: ' + domain);
  let entry = null;
  try { entry = await call('GET', `/zones/${zone.id}/rulesets/phases/${PHASE}/entrypoint`); }
  catch (e) { if (e.status !== 404) throw e; }
  const existing = entry?.rules || [];
  const rules = mergeRules(existing);
  const limit = planLimit(zone);
  const summary = {
    domain, zoneId: zone.id, plan: zone.plan?.legacy_id || zone.plan?.name || 'unknown', limit,
    existing: existing.length, replaced: existing.filter(r => OWNED_PREFIX.test(r.description || '')).length,
    preserved: rules.length - RULE_SPECS.length, total: rules.length
  };
  if (rules.length > limit) return {...summary, status: 'over-limit', error: `${rules.length} custom rules would exceed the ${summary.plan} limit of ${limit}; nothing written`};
  if (entry && sameRules(existing, rules)) return {...summary, status: 'unchanged'};
  if (dryRun) return {...summary, status: 'would-update', order: rules.map(r => r.description || r.ref)};
  if (entry) await call('PUT', `/zones/${zone.id}/rulesets/phases/${PHASE}/entrypoint`, {rules});
  else await call('POST', `/zones/${zone.id}/rulesets`, {name: 'default', kind: 'zone', phase: PHASE, rules});
  return {...summary, status: entry ? 'updated' : 'created'};
}

const blocked = status => status === 401 || status === 403;

export async function run(argv = process.argv.slice(2), {env = process.env, fetchImpl = fetch, log = console.log, warn = console.error} = {}) {
  let opts;
  try { opts = parseArgs(argv); } catch (e) { warn(e.message); return 1; }
  const token = env.CLOUDFLARE_API_TOKEN;
  const rules = buildRules();
  if (!token) {
    if (opts.dryRun) {
      log(JSON.stringify({mode: 'dry-run', status: 'planned-offline', domains: opts.domains, rules}, null, 2));
      warn('CLOUDFLARE_API_TOKEN not set: showing the planned rules without reading zones.');
      return 0;
    }
    warn(PERMISSION_HINT);
    log(JSON.stringify({mode: 'sync', status: 'blocked', reason: 'CLOUDFLARE_API_TOKEN is not configured', domains: opts.domains}));
    return opts.strict ? 2 : 0;
  }
  const call = client(token, fetchImpl);
  const results = [];
  let failed = false, denied = false;
  for (const domain of opts.domains) {
    try { results.push(await syncZone(call, domain, opts)); }
    catch (e) {
      if (blocked(e.status)) { denied = true; results.push({domain, status: 'blocked', error: e.message}); }
      else { failed = true; results.push({domain, status: 'error', error: e.message}); }
    }
  }
  if (results.some(r => r.status === 'over-limit')) failed = true;
  if (denied) warn(PERMISSION_HINT);
  log(JSON.stringify({mode: opts.dryRun ? 'dry-run' : 'sync', results, rules: opts.dryRun ? rules : undefined}, null, 2));
  if (failed) return 1;
  return denied && opts.strict ? 2 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = await run();
}
