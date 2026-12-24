#!/usr/bin/env node
// Edge Cache Rules IaC for fleet zones via official Cloudflare Rulesets API
// (phase: http_request_cache_settings). Sibling of scripts/sync-cloudflare-waf.mjs.
//
//   node scripts/sync-cloudflare-cache-rules.mjs --dry-run [--domains=agiscorecard.com,baipiaoji.com]
//   CLOUDFLARE_API_TOKEN=... node scripts/sync-cloudflare-cache-rules.mjs [--domains=...]
//
// Evaluation semantics in Cloudflare http_request_cache_settings:
//   `set_cache_settings` rules do NOT short-circuit; later matching rules override
//   earlier settings. Therefore:
//     01-Cache-Public-HTML-And-404-Edge      (15m Edge TTL + 10m 404 edge absorption on clean public HTML & catalogs)
//     02-Cache-Hibernated-Subsites-HTML      (1h Edge TTL on 26 frozen/hibernated *.agiscorecard.com hosts)
//     03-Cache-Static-And-Analytics-Assets   (24h Edge TTL on static & versioned analytics assets, overriding 01/02)
//     04-Cache-Bypass-Private-Auth-API-SR    (LAST owned rule: hard `cache: false` bypass for all dynamic,
//                                             auth, account, member, MCP, API, DPP, SiteReady/Compass/Gushen, cookie & probe paths)
//
// Zero dependencies (Node >= 20 global fetch). Preserves non-owned custom rules.
// Missing token or 401/403 exits 0 as "blocked" (use --strict for non-zero exit).
import {pathToFileURL} from 'node:url';

export const API = 'https://api.cloudflare.com/client/v4';
export const PHASE = 'http_request_cache_settings';
export const DEFAULT_DOMAINS = ['agiscorecard.com', 'baipiaoji.com', 'getecoback.com', 'thedollscout.com'];
export const OWNED_PREFIX = /^0[1-4]-Cache-/;
export const PLAN_LIMITS = {free: 10, pro: 25, business: 50, enterprise: 1000};
export const PERMISSION_HINT = [
  'Cloudflare token is missing or lacks permission for Cache Rules.',
  'Create/edit the API token at https://dash.cloudflare.com/profile/api-tokens with:',
  '  - Zone > Zone > Read',
  '  - Zone > Cache Rules > Edit',
  'scoped to the zones being synced, then expose it as CLOUDFLARE_API_TOKEN.',
  'Worker deployments and WAF rules are unaffected; Cache Rules were left unchanged.',
].join('\n');

export const HIBERNATED_HOSTS = [
  '35.agiscorecard.com',
  'learn.agiscorecard.com',
  'fanzha.agiscorecard.com',
  'firstjob.agiscorecard.com',
  'codeword.agiscorecard.com',
  'powerbill.agiscorecard.com',
  'goldrush.agiscorecard.com',
  'play.agiscorecard.com',
  'games.agiscorecard.com',
  'localebatch.agiscorecard.com',
  'verify.agiscorecard.com',
  'rfqdesk.agiscorecard.com',
  'modelmeter.agiscorecard.com',
  'querysprint.agiscorecard.com',
  'filinglens.agiscorecard.com',
  'web3.agiscorecard.com',
  'reconcile.agiscorecard.com',
  'evidence.agiscorecard.com',
  'route.agiscorecard.com',
  'protocol.agiscorecard.com',
  'permit.agiscorecard.com',
  'compute.agiscorecard.com',
  'incentives.agiscorecard.com',
  'proof.agiscorecard.com',
  'calls.agiscorecard.com',
  'disclosures.agiscorecard.com',
];

export const STATIC_EXTENSIONS = [
  'css', 'js', 'mjs', 'svg', 'png', 'jpg', 'jpeg', 'webp', 'avif', 'gif', 'ico', 'woff', 'woff2',
];

export const BYPASS_HOSTS = [
  'siteready.agiscorecard.com',
  'compass.agiscorecard.com',
  'gushen.agiscorecard.com',
];

export const BYPASS_PATH_PREFIXES = [
  '/api/',
  '/auth/',
  '/account',
  '/en/account',
  '/members',
  '/en/members',
  '/it/members',
  '/admin',
  '/private',
  '/jarvis',
  '/zh/jarvis',
  '/discuss/account',
  '/analytics-assets/frame',
  '/01/',
  '/p/',
  '/unlock',
  '/report',
  '/workspace',
  '/check/',
  '/mcp/',
  '/claim',
  '/en/claim',
  '/checkout',
  '/webhook',
  '/submit',
  '/en/submit',
  '/watch',
  '/for-vendors',
  '/en/for-vendors',
  '/go/',
];

export const BYPASS_EXACT_PATHS = ['/api', '/auth', '/e', '/__selftest', '/mcp'];

export const BYPASS_COOKIE_TOKENS = [
  'fleet_session',
  'fleet_flow',
  'bpj_session',
  'bpj_account',
  'member_session',
  'member_key',
  'sr_session',
];

export const BYPASS_QUERY_TOKENS = ['__probe=', '__ci=', 'ci=1', 'dry=1'];

const q = s => JSON.stringify(String(s));

function joinOr(parts) {
  return parts.length === 1 ? parts[0] : '(' + parts.join(' or ') + ')';
}

export function buildZoneRuleSpecs(domain) {
  const isAgiZone = domain === 'agiscorecard.com';
  const staticPathParts = [
    `(http.request.uri.path.extension in {${STATIC_EXTENSIONS.map(q).join(' ')}})`,
    `(starts_with(http.request.uri.path, "/assets/"))`,
    `(starts_with(http.request.uri.path, "/css/"))`,
    `(starts_with(http.request.uri.path, "/js/"))`,
    `(starts_with(http.request.uri.path, "/img/"))`,
    `(starts_with(http.request.uri.path, "/share/"))`,
    `(starts_with(http.request.uri.path, "/badge/"))`,
  ];

  const bypassParts = [
    ...(isAgiZone ? [`(http.host in {${BYPASS_HOSTS.map(q).join(' ')}})`] : []),
    `(http.request.uri.path in {${BYPASS_EXACT_PATHS.map(q).join(' ')}})`,
    ...BYPASS_PATH_PREFIXES.map(p => `(starts_with(http.request.uri.path, ${q(p)}))`),
    ...BYPASS_QUERY_TOKENS.map(t => `(http.request.uri.query contains ${q(t)})`),
    ...BYPASS_COOKIE_TOKENS.map(c => `(http.cookie contains ${q(c)})`),
  ];

  // Order matters (last-match-wins in Cloudflare http_request_cache_settings):
  //   01: 15m default public HTML & catalog cache
  //   02: 1h hibernated subdomains (overrides 01 on agiscorecard.com frozen hosts)
  //   03: 24h static & versioned analytics assets (overrides 01/02 for .css/.js/.mjs/img/fonts)
  //   04: hard cache:false bypass (LAST -> ALWAYS wins for private/auth/API/MCP/SiteReady/Compass/Gushen/cookies/probes)
  const specs = [
    {
      ref: 'fleet_cache_01_public_html_and_404',
      description: '01-Cache-Public-HTML-And-404-Edge',
      expression: `(http.request.method in {"GET" "HEAD"}) and (http.request.uri.query eq "") and (http.cookie eq "")`,
      action: 'set_cache_settings',
      action_parameters: {
        cache: true,
        edge_ttl: {
          mode: 'override_origin',
          default: 900,
          status_code_ttl: [
            {status_code: 200, value: 900},
            {status_code: 301, value: 3600},
            {status_code: 404, value: 600},
            {status_code: 410, value: 3600},
          ],
        },
        browser_ttl: {
          mode: 'respect_origin',
        },
      },
      enabled: true,
    },
  ];

  if (isAgiZone) {
    specs.push({
      ref: 'fleet_cache_02_hibernated_subsites',
      description: '02-Cache-Hibernated-Subsites-HTML',
      expression: `(http.request.method in {"GET" "HEAD"}) and (http.host in {${HIBERNATED_HOSTS.map(q).join(' ')}}) and (http.request.uri.query eq "") and (http.cookie eq "")`,
      action: 'set_cache_settings',
      action_parameters: {
        cache: true,
        edge_ttl: {
          mode: 'override_origin',
          default: 3600,
          status_code_ttl: [
            {status_code: 200, value: 3600},
            {status_code: 301, value: 86400},
            {status_code: 404, value: 600},
            {status_code: 410, value: 86400},
          ],
        },
        browser_ttl: {
          mode: 'override_origin',
          default: 300,
        },
      },
      enabled: true,
    });
  }

  specs.push({
    ref: 'fleet_cache_03_static_assets',
    description: '03-Cache-Static-And-Analytics-Assets',
    expression: `(http.request.method in {"GET" "HEAD"}) and ${joinOr(staticPathParts)} and not (starts_with(http.request.uri.path, "/analytics-assets/frame"))`,
    action: 'set_cache_settings',
    action_parameters: {
      cache: true,
      edge_ttl: {
        mode: 'override_origin',
        default: 86400,
      },
      browser_ttl: {
        mode: 'respect_origin',
      },
    },
    enabled: true,
  });

  // Last owned rule: guarantees dynamic, auth, API, member, MCP, SiteReady, Compass, Gushen,
  // DPP, probe, and session-cookie traffic ALWAYS overrides earlier cache rules to cache: false.
  specs.push({
    ref: 'fleet_cache_04_bypass_private',
    description: '04-Cache-Bypass-Private-Auth-API-SR',
    expression: joinOr(bypassParts),
    action: 'set_cache_settings',
    action_parameters: {
      cache: false,
    },
    enabled: true,
  });

  return specs;
}

// Local evaluator mirroring Cloudflare's last-matching-rule semantics for unit tests.
export function evaluateCacheDecision(domain, {method = 'GET', host = domain, path = '/', query = '', cookie = ''} = {}) {
  const isGetHead = method === 'GET' || method === 'HEAD';
  const extMatch = path.match(/\.([a-z0-9]+)$/i);
  const ext = extMatch ? extMatch[1].toLowerCase() : '';
  const isAgiZone = domain === 'agiscorecard.com';

  let decision = {rule: null, cache: null, edgeTtl: null};

  // Rule 01: clean public HTML + catalogs + 404 absorption
  if (isGetHead && query === '' && cookie === '') {
    decision = {rule: '01-Cache-Public-HTML-And-404-Edge', cache: true, edgeTtl: 900};
  }

  // Rule 02: hibernated subdomains on agiscorecard.com zone
  if (isAgiZone && isGetHead && HIBERNATED_HOSTS.includes(host) && query === '' && cookie === '') {
    decision = {rule: '02-Cache-Hibernated-Subsites-HTML', cache: true, edgeTtl: 3600};
  }

  // Rule 03: static & versioned analytics assets (overrides 01/02)
  const isStatic =
    isGetHead &&
    !path.startsWith('/analytics-assets/frame') &&
    (STATIC_EXTENSIONS.includes(ext) ||
      ['/assets/', '/css/', '/js/', '/img/', '/share/', '/badge/'].some(p => path.startsWith(p)));
  if (isStatic) decision = {rule: '03-Cache-Static-And-Analytics-Assets', cache: true, edgeTtl: 86400};

  // Rule 04: hard bypass (always last -> always wins)
  const isBypass =
    (isAgiZone && BYPASS_HOSTS.includes(host)) ||
    BYPASS_EXACT_PATHS.includes(path) ||
    BYPASS_PATH_PREFIXES.some(p => path.startsWith(p)) ||
    BYPASS_QUERY_TOKENS.some(t => query.includes(t)) ||
    BYPASS_COOKIE_TOKENS.some(c => cookie.includes(c));
  if (isBypass) {
    decision = {rule: '04-Cache-Bypass-Private-Auth-API-SR', cache: false, edgeTtl: 0};
  }

  return decision;
}

const KEEP = ['ref', 'description', 'expression', 'action', 'action_parameters', 'enabled', 'logging'];
const pick = rule => Object.fromEntries(KEEP.filter(k => rule[k] !== undefined).map(k => [k, rule[k]]));
const comparable = rule => JSON.stringify([rule.description || '', rule.expression, rule.action, rule.action_parameters || null, rule.enabled !== false]);

export function mergeRules(existing = [], managed = []) {
  const preserved = existing.filter(rule => !OWNED_PREFIX.test(rule.description || '')).map(pick);
  // Keep preserved custom rules first so our owned rules (ending with 04-Cache-Bypass)
  // deterministically enforce safety bypasses at the end.
  return [...preserved, ...managed];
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
      signal: AbortSignal.timeout(30000),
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
  const managed = buildZoneRuleSpecs(domain);
  const rules = mergeRules(existing, managed);
  const limit = planLimit(zone);
  const summary = {
    domain,
    zoneId: zone.id,
    plan: zone.plan?.legacy_id || zone.plan?.name || 'unknown',
    limit,
    existing: existing.length,
    replaced: existing.filter(r => OWNED_PREFIX.test(r.description || '')).length,
    preserved: rules.length - managed.length,
    total: rules.length,
  };
  if (rules.length > limit) return {...summary, status: 'over-limit', error: `${rules.length} cache rules would exceed the ${summary.plan} limit of ${limit}; nothing written`};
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
  if (!token) {
    if (opts.dryRun) {
      const planned = Object.fromEntries(opts.domains.map(d => [d, buildZoneRuleSpecs(d)]));
      log(JSON.stringify({mode: 'dry-run', status: 'planned-offline', domains: opts.domains, rulesByDomain: planned}, null, 2));
      warn('CLOUDFLARE_API_TOKEN not set: showing the planned cache rules without reading zones.');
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
  log(JSON.stringify({mode: opts.dryRun ? 'dry-run' : 'sync', results}, null, 2));
  if (failed) return 1;
  return denied && opts.strict ? 2 : 0;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = await run();
}
