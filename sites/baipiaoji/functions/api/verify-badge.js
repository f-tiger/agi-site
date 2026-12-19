// SSRF-safe reciprocal backlink & self-hosted SVG badge verifier for BaiPiaoJi Dual Fast-Track Gate.
// POST /api/verify-badge { url } -> verifies live crawlable dofollow link/badge to https://baipiaoji.com
// without exposing any submitter PII.

export const MAX_VERIFY_HTML_BYTES = 512 * 1024; // 512 KiB strict cap
export const VERIFY_TIMEOUT_MS = 5_000; // 5s strict timeout
export const MAX_REDIRECT_HOPS = 3;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Robots-Tag': 'noindex, nofollow',
    },
  });

function parseIpv4Octets(host) {
  const parts = host.split('.');
  if (parts.length !== 4) return null;
  const octets = [];
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null;
    if (part.length > 1 && part.startsWith('0')) return null;
    const n = Number(part);
    if (!Number.isInteger(n) || n < 0 || n > 255) return null;
    octets.push(n);
  }
  return octets;
}

export function isBlockedIpOrInternalHost(rawHost) {
  const host = String(rawHost || '').trim().replace(/\.$/, '').toLowerCase();
  if (!host) return true;

  // Strip IPv6 brackets if present
  const unbracketed = host.startsWith('[') && host.endsWith(']') ? host.slice(1, -1) : host;

  // Block ANY IPv6 literal (loopback ::1, unspecified ::, link-local fe80::/10, ULA fc00::/7, IPv4-mapped ::ffff:*, or public IPv6 literals without DNS domain)
  if (unbracketed.includes(':')) {
    return true;
  }

  // Block localhost, local/internal/reserved TLDs, and self-referential baipiaoji.com
  if (
    unbracketed === 'localhost' ||
    /\.(?:localhost|local|internal|lan|home|arpa|invalid|test|example)$/.test(unbracketed) ||
    unbracketed === 'baipiaoji.com' ||
    unbracketed.endsWith('.baipiaoji.com')
  ) {
    return true;
  }

  // Block integer/hex/octal encoded IPv4 tricks (e.g. 2130706433, 0x7f000001, 0177.0.0.1)
  if (/^(?:0x[0-9a-f]+|\d+)$/i.test(unbracketed) || /^[0-9x.a-f]+$/i.test(unbracketed) && !/[g-z]/.test(unbracketed) && /^\d/.test(unbracketed) && !parseIpv4Octets(unbracketed)) {
    const allNumericOrHexLabels = unbracketed.split('.').every((lbl) => /^(?:0x[0-9a-f]+|\d+)$/i.test(lbl));
    if (allNumericOrHexLabels) return true;
  }

  // Check standard dotted-quad IPv4 ranges explicitly (and reject raw IPv4 hosts for SaaS badge verification)
  const octets = parseIpv4Octets(unbracketed);
  if (octets) {
    const [a, b] = octets;
    if (
      a === 0 || // 0.0.0.0/8
      a === 10 || // 10.0.0.0/8
      a === 127 || // 127.0.0.0/8
      (a === 169 && b === 254) || // 169.254.0.0/16 cloud metadata / link-local
      (a === 172 && b >= 16 && b <= 31) || // 172.16.0.0/12
      (a === 192 && b === 168) || // 192.168.0.0/16
      (a === 100 && b >= 64 && b <= 127) || // 100.64.0.0/10 CGNAT
      a >= 224 // multicast & reserved 224.0.0.0/4, 240.0.0.0/4
    ) {
      return true;
    }
    // Reject bare public IPv4 addresses as well (commercial SaaS tools must use a domain name)
    return true;
  }

  // Require valid multi-label DNS hostname with alphabetic public TLD
  if (!unbracketed.includes('.')) return true;
  const labels = unbracketed.split('.');
  const tld = labels[labels.length - 1];
  if (!/^[a-z]{2,24}$/.test(tld)) return true;
  for (const label of labels) {
    if (!/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label)) return true;
  }

  return false;
}

export function validateBadgeTargetUrl(rawUrl) {
  let candidate = String(rawUrl || '').trim().slice(0, 300);
  if (!candidate) return { ok: false, reason: 'empty_url' };
  if (!/^[a-z][a-z0-9+.-]*:/i.test(candidate) && /^[a-z0-9.-]+\.[a-z]{2,}(?:\/.*)?$/i.test(candidate)) {
    candidate = `https://${candidate}`;
  }
  let parsed;
  try {
    parsed = new URL(candidate);
  } catch {
    return { ok: false, reason: 'invalid_url' };
  }
  if (parsed.protocol !== 'https:' && parsed.protocol !== 'http:') {
    return { ok: false, reason: 'unsupported_scheme' };
  }
  if (parsed.username || parsed.password) {
    return { ok: false, reason: 'credentials_blocked' };
  }
  const host = parsed.hostname.replace(/\.$/, '').toLowerCase();
  if (isBlockedIpOrInternalHost(host)) {
    return { ok: false, reason: 'ssrf_blocked_host' };
  }
  if (parsed.port && parsed.port !== '80' && parsed.port !== '443') {
    return { ok: false, reason: 'non_standard_port_blocked' };
  }
  const bareHost = host.replace(/^www\./, '');
  if (!bareHost.includes('.')) {
    return { ok: false, reason: 'ssrf_blocked_host' };
  }
  parsed.hash = '';
  return {
    ok: true,
    href: parsed.toString(),
    origin: `${parsed.protocol}//${host}`,
    canonicalHttpsOrigin: `https://${host}`,
    host,
    bareHost,
    pathname: parsed.pathname || '/',
  };
}

export function inspectReciprocalBadgeHtml(rawHtml) {
  const html = String(rawHtml || '');
  if (!html) return { found: false, dofollow: false, badgeEmbedded: false, reason: 'empty_html' };

  const cleaned = html
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<(?:script|style|noscript|template)\b[^>]*>[\s\S]*?<\/(?:script|style|noscript|template)>/gi, ' ');

  for (const metaMatch of cleaned.matchAll(/<meta\b[^>]*>/gi)) {
    const tag = metaMatch[0];
    const nameM = /\bname\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
    const nameVal = (nameM?.[1] || nameM?.[2] || nameM?.[3] || '').toLowerCase();
    if (nameVal === 'robots' || nameVal === 'googlebot') {
      const contentM = /\bcontent\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
      const contentVal = (contentM?.[1] || contentM?.[2] || contentM?.[3] || '').toLowerCase();
      if (/\bnofollow\b/.test(contentVal)) {
        return { found: false, dofollow: false, badgeEmbedded: false, reason: 'page_robots_nofollow' };
      }
    }
  }

  const badgeEmbedded =
    /https?:\/\/(?:www\.)?baipiaoji\.com\/(?:assets\/)?(?:featured-badge|badge)\.svg/i.test(cleaned);

  let sawNofollowLink = false;
  for (const anchorMatch of cleaned.matchAll(/<a\b([^>]*)>([\s\S]*?)<\/a>/gi)) {
    const attrs = anchorMatch[1] || '';
    const inner = anchorMatch[2] || '';
    const hrefM = /\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(attrs);
    const rawHref = (hrefM?.[1] || hrefM?.[2] || hrefM?.[3] || '').trim();
    if (!rawHref) continue;

    let parsed;
    try {
      parsed = new URL(rawHref);
    } catch {
      continue;
    }
    if (parsed.protocol !== 'https:') continue;
    const h = parsed.hostname.replace(/\.$/, '').toLowerCase();
    if (h !== 'baipiaoji.com' && h !== 'www.baipiaoji.com') continue;

    const relM = /\brel\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(attrs);
    const relTokens = (relM?.[1] || relM?.[2] || relM?.[3] || '')
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);

    if (relTokens.includes('nofollow')) {
      sawNofollowLink = true;
      continue;
    }

    const anchorHasBadge =
      badgeEmbedded || /(?:featured-badge|badge)\.svg/i.test(inner) || /baipiaoji/i.test(inner);
    return {
      found: true,
      dofollow: true,
      badgeEmbedded: anchorHasBadge && badgeEmbedded,
      reason: 'verified_dofollow_backlink',
    };
  }

  if (sawNofollowLink) {
    return { found: true, dofollow: false, badgeEmbedded, reason: 'nofollow_present' };
  }
  return { found: false, dofollow: false, badgeEmbedded, reason: 'backlink_not_found' };
}

async function readBoundedHtml(res, maxBytes = MAX_VERIFY_HTML_BYTES) {
  if (!res.body?.getReader) {
    const txt = await res.text();
    return txt.slice(0, maxBytes);
  }
  const reader = res.body.getReader();
  const chunks = [];
  let total = 0;
  try {
    while (total < maxBytes) {
      const { done, value } = await reader.read();
      if (done || !value) break;
      const slice = total + value.byteLength > maxBytes ? value.slice(0, maxBytes - total) : value;
      chunks.push(slice);
      total += slice.byteLength;
      if (total >= maxBytes) break;
    }
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
  }
  return new TextDecoder('utf-8', { fatal: false }).decode(merged);
}

async function fetchGuardedHtml(initialTarget, fetchImpl = fetch) {
  let currentUrl = initialTarget.href;
  for (let hop = 0; hop <= MAX_REDIRECT_HOPS; hop++) {
    const check = validateBadgeTargetUrl(currentUrl);
    if (!check.ok) {
      return {
        ok: false,
        reason: hop > 0 || check.reason === 'ssrf_blocked_host' ? 'unsafe_redirect_target' : check.reason,
      };
    }
    if (check.bareHost !== initialTarget.bareHost && !check.bareHost.endsWith(`.${initialTarget.bareHost}`)) {
      return { ok: false, reason: 'cross_domain_redirect_blocked' };
    }

    const res = await fetchImpl(check.href, {
      method: 'GET',
      redirect: 'manual',
      headers: {
        Accept: 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.1',
        'User-Agent': 'BaiPiaoJi-BadgeVerifier/2.0 (+https://baipiaoji.com)',
      },
      signal: AbortSignal.timeout(VERIFY_TIMEOUT_MS),
    });

    if (res.status >= 300 && res.status < 400) {
      const loc = res.headers.get('location') || '';
      await res.body?.cancel?.().catch(() => {});
      if (!loc || hop === MAX_REDIRECT_HOPS) {
        return { ok: false, reason: 'redirect_limit_exceeded' };
      }
      try {
        currentUrl = new URL(loc, check.href).toString();
      } catch {
        return { ok: false, reason: 'invalid_redirect_location' };
      }
      continue;
    }

    if (res.status !== 200) {
      await res.body?.cancel?.().catch(() => {});
      return { ok: false, reason: `upstream_http_${res.status}` };
    }

    const html = await readBoundedHtml(res, MAX_VERIFY_HTML_BYTES);
    return { ok: true, html };
  }
  return { ok: false, reason: 'redirect_limit_exceeded' };
}

function isQaOrDnt(request) {
  const dnt = (request.headers.get('dnt') || '').trim();
  const gpc = (request.headers.get('sec-gpc') || '').trim();
  if (dnt === '1' || gpc === '1') return true;
  try {
    const u = new URL(request.url);
    return ['qa', '__qa', 'ci', '__ci', '__probe', 'ci_audit'].some((k) => u.searchParams.has(k));
  } catch {
    return false;
  }
}

function hostOf(rawUrl) {
  try {
    return new URL(String(rawUrl || '')).hostname.replace(/\.$/, '').toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

async function recordD1BadgeVerified(env, request, target, verifiedIso) {
  const dbs = [env?.DB, env?.HITS].filter(Boolean);
  const uniqueDbs = [...new Set(dbs)];
  const dayUtc = verifiedIso.slice(0, 10);

  for (const db of uniqueDbs) {
    // 1. Update matching rows in submissions table if present
    try {
      const p1 = `https://${target.bareHost}%`;
      const p2 = `https://www.${target.bareHost}%`;
      const p3 = `http://${target.bareHost}%`;
      const p4 = `http://www.${target.bareHost}%`;
      const rowsRes = await db
        .prepare(
          `SELECT id, url FROM submissions
           WHERE lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ?
           ORDER BY id ASC LIMIT 25`
        )
        .bind(p1, p2, p3, p4)
        .all();
      const matched = ((rowsRes && rowsRes.results) || []).filter((r) => hostOf(r.url) === target.bareHost);
      for (const row of matched) {
        try {
          await db
            .prepare(
              "UPDATE submissions SET badge_verified_at = CASE WHEN COALESCE(badge_verified_at, '') = '' THEN ? ELSE badge_verified_at END WHERE id = ?"
            )
            .bind(verifiedIso, row.id)
            .run();
        } catch {
          // badge_verified_at column optional in minimal test schemas
        }
      }
    } catch {
      // submissions table optional in isolated unit tests
    }

    // 2. Record zero-PII funnel event for badgeVerifiedCount & badge_verified audit
    if (!isQaOrDnt(request)) {
      try {
        await db
          .prepare(
            "INSERT INTO hits (d, path, lang, country, ref, ev) VALUES (?, '/biz/badge/verified', 'api', '', '', 'biz')"
          )
          .bind(dayUtc)
          .run();
      } catch {
        // hits table optional in isolated DB bindings
      }
      try {
        await db
          .prepare(
            'CREATE TABLE IF NOT EXISTS badge_events (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT NOT NULL, origin TEXT NOT NULL, event TEXT NOT NULL, tier TEXT NOT NULL, created_at TEXT NOT NULL)'
          )
          .run();
        await db
          .prepare('INSERT INTO badge_events (d, origin, event, tier, created_at) VALUES (?, ?, ?, ?, ?)')
          .bind(dayUtc, target.canonicalHttpsOrigin, 'badge_verified', 'badge_verified_fasttrack', verifiedIso)
          .run();
      } catch {
        // Non-fatal if read-only or mock D1 does not support DDL
      }
    }
  }
}

export async function handleVerifyBadge({ request, env = {}, fetchImpl = fetch, nowMs = Date.now() }) {
  if (request.method && request.method !== 'POST') {
    return json({ ok: false, code: 'method_not_allowed' }, 405);
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, code: 'bad_json' }, 400);
  }

  const target = validateBadgeTargetUrl(body?.url || '');
  if (!target.ok) {
    return json({ ok: false, code: 'badurl', reason: target.reason }, 400);
  }

  let fetched;
  try {
    fetched = await fetchGuardedHtml(target, fetchImpl);
  } catch {
    fetched = { ok: false, reason: 'fetch_timeout_or_unreachable' };
  }

  if (!fetched.ok) {
    return json({
      ok: true,
      verified: false,
      reason: fetched.reason,
      origin: target.canonicalHttpsOrigin,
    });
  }

  let inspection = inspectReciprocalBadgeHtml(fetched.html);

  // If user submitted a deep product URL (e.g. https://tool.ai/app) and placed the badge on homepage '/', check origin '/' once
  if (!inspection.dofollow && target.pathname && target.pathname !== '/') {
    const rootTarget = validateBadgeTargetUrl(`${target.origin}/`);
    if (rootTarget.ok) {
      try {
        const rootFetched = await fetchGuardedHtml(rootTarget, fetchImpl);
        if (rootFetched.ok) {
          const rootInspection = inspectReciprocalBadgeHtml(rootFetched.html);
          if (rootInspection.dofollow || (!inspection.found && rootInspection.found)) {
            inspection = rootInspection;
          }
        }
      } catch {
        // Keep primary page inspection result
      }
    }
  }

  if (!inspection.found || !inspection.dofollow) {
    return json({
      ok: true,
      verified: false,
      reason: inspection.reason,
      origin: target.canonicalHttpsOrigin,
    });
  }

  const verifiedIso = new Date(nowMs).toISOString();
  await recordD1BadgeVerified(env, request, target, verifiedIso);

  return json({
    ok: true,
    verified: true,
    tier: 'badge_verified_fasttrack',
    queue_track: 'badge_priority_7d_dofollow',
    badge_embedded: inspection.badgeEmbedded,
    badge_verified_at_day: verifiedIso.slice(0, 10),
    origin: target.canonicalHttpsOrigin,
  });
}

export async function onRequestPost(ctx) {
  return handleVerifyBadge({
    request: ctx.request,
    env: ctx.env,
    fetchImpl: ctx.env?.__VERIFY_BADGE_FETCH || fetch,
  });
}

export async function onRequestGet() {
  return json({ ok: false, code: 'method_not_allowed' }, 405);
}
