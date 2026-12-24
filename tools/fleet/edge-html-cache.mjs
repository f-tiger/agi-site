// Shared Cloudflare Worker / Pages edge HTML cache helper.
// Strictly caches clean, anonymous, unshielded GET 200 text/html responses in
// caches.default while bypassing probes, cookies, query strings, private/auth/API
// paths, Markdown negotiation, and bot-shielded HTML (so GA4-inert bot HTML never
// contaminates the cache for real human visitors).
import {isProbeRequest, shieldReason, SHIELD_HEADER} from '../fleet-analytics/shield.mjs';

export const ACTIVE_HTML_CACHE_CONTROL = 'public, max-age=60, s-maxage=900, stale-while-revalidate=3600';
export const HIBERNATED_HTML_CACHE_CONTROL = 'public, max-age=300, s-maxage=3600, stale-while-revalidate=86400';

const PRIVATE_PREFIXES = [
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
  '/analytics-assets/',
  '/01/',
  '/p/',
  '/unlock',
  '/report',
  '/workspace',
  '/check/',
  '/mcp/',
];

const PRIVATE_EXACT = new Set(['/api', '/auth', '/e', '/mcp', '/__selftest']);

const SESSION_COOKIE_RE = /(?:^|;\s*)(?:fleet_session|fleet_flow|bpj_session|bpj_account|member_session|member_key|sr_session|__Host-|__Secure-)/i;

export function isPrivateOrDynamicPath(pathname) {
  const p = String(pathname || '/').toLowerCase();
  if (PRIVATE_EXACT.has(p)) return true;
  return PRIVATE_PREFIXES.some(prefix => p.startsWith(prefix));
}

export function isCacheablePublicHtmlRequest(request, {allowQuery = false} = {}) {
  if (!request || request.method !== 'GET') return false;
  let url;
  try {
    url = new URL(request.url);
  } catch {
    return false;
  }
  if (!allowQuery && url.search) return false;
  if (isPrivateOrDynamicPath(url.pathname)) return false;
  if (isProbeRequest(request)) return false;
  // Never serve or populate shared edge cache for bot/datacenter shielded requests
  // so GA4-inert HTML never leaks to real human readers.
  if (shieldReason(request)) return false;
  const accept = (request.headers.get('accept') || '').toLowerCase();
  if (accept.includes('text/markdown') || accept.includes('application/json')) return false;
  if (request.headers.get('authorization')) return false;
  const cookie = request.headers.get('cookie') || '';
  if (cookie && SESSION_COOKIE_RE.test(cookie)) return false;
  const reqCc = (request.headers.get('cache-control') || '').toLowerCase();
  if (reqCc.includes('no-store') || reqCc.includes('no-cache')) return false;
  return true;
}

export function isCacheablePublicHtmlResponse(response) {
  if (!response || response.status !== 200) return false;
  const ct = (response.headers.get('content-type') || '').toLowerCase();
  if (!ct.includes('text/html')) return false;
  if (response.headers.get('set-cookie')) return false;
  if (response.headers.get(SHIELD_HEADER)) return false;
  const cc = (response.headers.get('cache-control') || '').toLowerCase();
  if (cc.includes('no-store') || cc.includes('private')) return false;
  return true;
}

export function applyPublicHtmlCacheHeaders(response, {cacheControl = ACTIVE_HTML_CACHE_CONTROL, edgeStatus = null} = {}) {
  const headers = new Headers(response.headers);
  const existing = (headers.get('cache-control') || '').toLowerCase();
  if (!existing.includes('no-store') && !existing.includes('private')) {
    headers.set('cache-control', cacheControl);
  }
  if (edgeStatus) headers.set('X-Fleet-Edge-Cache', edgeStatus);
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

export async function withEdgeHtmlCache(
  request,
  ctx,
  compute,
  {
    cacheControl = ACTIVE_HTML_CACHE_CONTROL,
    cacheKeyPrefix = 'v1',
    cacheStore = typeof caches !== 'undefined' ? caches.default : null,
  } = {},
) {
  if (!isCacheablePublicHtmlRequest(request)) {
    return compute();
  }
  const url = new URL(request.url);
  const cacheKey = new Request(`${url.origin}${url.pathname}?__edge_html=${encodeURIComponent(cacheKeyPrefix)}`, {
    method: 'GET',
  });
  if (cacheStore) {
    try {
      const hit = await cacheStore.match(cacheKey);
      if (hit) {
        const headers = new Headers(hit.headers);
        headers.set('X-Fleet-Edge-Cache', 'HIT');
        return new Response(hit.body, {status: hit.status, statusText: hit.statusText, headers});
      }
    } catch {
      // Fail open on Cache API error
    }
  }
  const fresh = await compute();
  if (!isCacheablePublicHtmlResponse(fresh)) {
    return fresh;
  }
  const stamped = applyPublicHtmlCacheHeaders(fresh, {cacheControl, edgeStatus: 'MISS'});
  if (cacheStore) {
    try {
      const toStore = stamped.clone();
      const putPromise = cacheStore.put(cacheKey, toStore).catch(() => {});
      if (ctx && typeof ctx.waitUntil === 'function') ctx.waitUntil(putPromise);
      else await putPromise;
    } catch {
      // Fail open on Cache API put error
    }
  }
  return stamped;
}
