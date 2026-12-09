// Privacy-safe self-serve submission status lookup & zero-login reverse-badge verifier (zero PII).
// Never exposes email, note, IP, country, or row IDs.

import { ensureSubmissionsSchema } from '../../lib/submissions-schema.js';

export const BADGE_VERIFY_COOLDOWN_MS = 30_000;
const MAX_BADGE_HTML_BYTES = 512 * 1024;
const MAX_REDIRECTS = 3;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });

export function normalizeLookupTarget(rawUrl) {
  let candidate = String(rawUrl || '').trim().slice(0, 300);
  if (!candidate) return null;
  if (!/^https?:\/\//i.test(candidate) && /^[a-z0-9.-]+\.[a-z]{2,}(?:\/.*)?$/i.test(candidate)) {
    candidate = `https://${candidate}`;
  }
  try {
    const u = new URL(candidate);
    if (!/^https?:$/.test(u.protocol) || u.username || u.password || u.port) return null;
    const host = u.hostname.replace(/\.$/, '').toLowerCase();
    if (
      !host ||
      !host.includes('.') ||
      /^[\d.]+$/.test(host) ||
      host.includes(':') ||
      host === 'localhost' ||
      /\.(localhost|local|internal|test|invalid|example)$/.test(host)
    ) {
      return null;
    }
    const bareHost = host.replace(/^www\./, '');
    if (!bareHost.includes('.')) return null;
    return {
      origin: `https://${host}`,
      host,
      bareHost,
    };
  } catch {
    return null;
  }
}

function hostOf(rawUrl) {
  try {
    return new URL(String(rawUrl || '')).hostname.replace(/\.$/, '').toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
}

function isQaOrDnt(request) {
  const dnt = (request.headers.get('dnt') || '').trim();
  const gpc = (request.headers.get('sec-gpc') || '').trim();
  if (dnt === '1' || gpc === '1') return true;
  try {
    const u = new URL(request.url);
    return ['qa', '__qa', 'ci', '__ci', '__probe'].some((k) => u.searchParams.has(k));
  } catch {
    return false;
  }
}

/**
 * Inspects sanitized HTML for an active, crawlable `<a href="https://baipiaoji.com...">` link
 * without `rel="...nofollow..."` and without a page-level `<meta name="robots" content="...nofollow...">`.
 */
export function inspectBaipiaojiBacklink(rawHtml) {
  const html = String(rawHtml || '');
  if (!html) return { found: false, dofollow: false, reason: 'empty_html' };

  // Strip HTML comments and non-rendered script/style/template blocks first
  const cleaned = html
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<(?:script|style|noscript|template)\b[^>]*>[\s\S]*?<\/(?:script|style|noscript|template)>/gi, ' ');

  // Reject page-wide robots nofollow
  for (const metaMatch of cleaned.matchAll(/<meta\b[^>]*>/gi)) {
    const tag = metaMatch[0];
    const nameM = /\bname\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
    const nameVal = (nameM?.[1] || nameM?.[2] || nameM?.[3] || '').toLowerCase();
    if (nameVal === 'robots' || nameVal === 'googlebot') {
      const contentM = /\bcontent\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
      const contentVal = (contentM?.[1] || contentM?.[2] || contentM?.[3] || '').toLowerCase();
      if (/\bnofollow\b/.test(contentVal)) {
        return { found: false, dofollow: false, reason: 'page_robots_nofollow' };
      }
    }
  }

  let sawNofollowLink = false;
  for (const anchorMatch of cleaned.matchAll(/<a\b[^>]*>/gi)) {
    const tag = anchorMatch[0];
    const hrefM = /\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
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

    const relM = /\brel\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/i.exec(tag);
    const relTokens = (relM?.[1] || relM?.[2] || relM?.[3] || '')
      .toLowerCase()
      .split(/\s+/)
      .filter(Boolean);

    if (relTokens.includes('nofollow')) {
      sawNofollowLink = true;
      continue;
    }

    return { found: true, dofollow: true, reason: 'verified_dofollow_backlink' };
  }

  if (sawNofollowLink) {
    return { found: true, dofollow: false, reason: 'nofollow_present' };
  }
  return { found: false, dofollow: false, reason: 'backlink_not_found' };
}

async function readBoundedHtml(res, maxBytes = MAX_BADGE_HTML_BYTES) {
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

async function fetchGuardedHomepageHtml(target, fetchImpl = fetch) {
  let currentUrl = `${target.origin}/`;
  for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
    const check = normalizeLookupTarget(currentUrl);
    if (!check || check.bareHost === 'baipiaoji.com') {
      return { ok: false, reason: 'unsafe_redirect_target' };
    }
    // Prevent redirecting to an unrelated third-party domain that already links to BaiPiaoJi
    if (check.bareHost !== target.bareHost && !check.bareHost.endsWith(`.${target.bareHost}`)) {
      return { ok: false, reason: 'cross_domain_redirect_blocked' };
    }
    const parsedUrl = new URL(currentUrl);
    if (parsedUrl.protocol !== 'https:' || parsedUrl.port || parsedUrl.username || parsedUrl.password) {
      return { ok: false, reason: 'non_https_redirect_blocked' };
    }

    const res = await fetchImpl(parsedUrl.toString(), {
      method: 'GET',
      redirect: 'manual',
      headers: {
        Accept: 'text/html,application/xhtml+xml;q=0.9,*/*;q=0.1',
        'User-Agent': 'BaiPiaoJi-BadgeVerifier/1.0 (+https://baipiaoji.com)',
      },
      signal: AbortSignal.timeout(5000),
    });

    if (res.status >= 300 && res.status < 400) {
      const loc = res.headers.get('location') || '';
      await res.body?.cancel?.().catch(() => {});
      if (!loc || hop === MAX_REDIRECTS) {
        return { ok: false, reason: 'redirect_limit_exceeded' };
      }
      try {
        currentUrl = new URL(loc, parsedUrl).toString();
      } catch {
        return { ok: false, reason: 'invalid_redirect_location' };
      }
      continue;
    }

    if (res.status !== 200) {
      await res.body?.cancel?.().catch(() => {});
      return { ok: false, reason: `upstream_http_${res.status}` };
    }

    const html = await readBoundedHtml(res);
    return { ok: true, html };
  }
  return { ok: false, reason: 'redirect_limit_exceeded' };
}

async function findMatchingSubmissions(db, bareHost) {
  const p1 = `https://${bareHost}%`;
  const p2 = `https://www.${bareHost}%`;
  const p3 = `http://${bareHost}%`;
  const p4 = `http://www.${bareHost}%`;

  let hasBadgeCols = false;
  try {
    const cols = await db.prepare('PRAGMA table_info(submissions)').all();
    const names = new Set((cols?.results || []).map((c) => c.name));
    hasBadgeCols = names.has('badge_verified_at') && names.has('badge_checked_at');
  } catch {
    hasBadgeCols = false;
  }

  const selectCols = hasBadgeCols
    ? 'id, name, url, created, badge_verified_at, badge_checked_at'
    : 'id, name, url, created';

  const rows = await db
    .prepare(
      `SELECT ${selectCols} FROM submissions
       WHERE name NOT LIKE '__ci%'
         AND (lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ? OR lower(url) LIKE ?)
       ORDER BY id ASC LIMIT 25`
    )
    .bind(p1, p2, p3, p4)
    .all()
    .then((r) => (r && r.results) || []);

  return rows.filter((r) => hostOf(r.url) === bareHost);
}

function safePublicToolName(rawName) {
  const s = String(rawName || '').trim().slice(0, 60);
  if (!s || /[@<>]/.test(s)) return null;
  return s;
}

export async function onRequestGet({ request, env }) {
  const reqUrl = new URL(request.url);
  const target = normalizeLookupTarget(reqUrl.searchParams.get('url') || '');
  if (!target) return json({ ok: false, code: 'badurl' }, 400);

  // 1. Check already-published directory.json first
  try {
    if (env?.ASSETS?.fetch) {
      const dirRes = await env.ASSETS.fetch(new URL('/directory.json', reqUrl.origin));
      if (dirRes.ok) {
        const dirData = await dirRes.json();
        const hit = (dirData.tools || []).find((t) => hostOf(t.official_url) === target.bareHost);
        if (hit && hit.slug) {
          return json({
            ok: true,
            state: 'listed',
            slug: String(hit.slug),
            origin: target.origin,
          });
        }
      }
    }
  } catch {
    // Non-fatal; continue to D1 submission queue lookup.
  }

  if (!env?.HITS) return json({ ok: false, code: 'no_db' }, 503);

  try {
    const tableRow = await env.HITS
      .prepare("SELECT count(*) AS n FROM sqlite_schema WHERE type='table' AND name='submissions'")
      .first();
    if (!tableRow || !Number(tableRow.n)) {
      return json({ ok: true, state: 'not_found', origin: target.origin });
    }

    const matches = await findMatchingSubmissions(env.HITS, target.bareHost);
    const matched = matches[0];
    if (!matched) {
      return json({ ok: true, state: 'not_found', origin: target.origin });
    }

    const createdMonth = /^\d{4}-\d{2}/.test(String(matched.created || ''))
      ? String(matched.created).slice(0, 7)
      : null;

    const verifiedRow = matches.find((m) => String(m.badge_verified_at || '').trim().length > 0);
    const badgeVerified = Boolean(verifiedRow);
    const badgeVerifiedDay = badgeVerified
      ? String(verifiedRow.badge_verified_at).slice(0, 10)
      : null;

    return json({
      ok: true,
      state: 'queued',
      created_month: createdMonth,
      tool_name: safePublicToolName(matched.name),
      badge_verified: badgeVerified,
      badge_verified_at_day: badgeVerifiedDay,
      queue_track: badgeVerified ? 'badge_priority_7d_dofollow' : 'standard_free_30d_nofollow',
      origin: target.origin,
    });
  } catch {
    return json({ ok: false, code: 'error' }, 500);
  }
}

export async function handleBadgeVerification({
  request,
  env,
  fetchImpl = fetch,
  nowMs = Date.now(),
}) {
  if (!env?.HITS) return json({ ok: false, code: 'no_db' }, 503);

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, code: 'bad_json' }, 400);
  }

  const target = normalizeLookupTarget(body?.url || '');
  if (!target || target.bareHost === 'baipiaoji.com') {
    return json({ ok: false, code: 'badurl' }, 400);
  }

  try {
    await ensureSubmissionsSchema(env.HITS);
    const matches = await findMatchingSubmissions(env.HITS, target.bareHost);
    if (!matches.length) {
      return json(
        {
          ok: false,
          code: 'not_submitted',
          origin: target.origin,
        },
        404
      );
    }

    const alreadyVerified = matches.find((m) => String(m.badge_verified_at || '').trim().length > 0);
    if (alreadyVerified) {
      return json({
        ok: true,
        verified: true,
        already_verified: true,
        queue_track: 'badge_priority_7d_dofollow',
        badge_verified_at_day: String(alreadyVerified.badge_verified_at).slice(0, 10),
        origin: target.origin,
      });
    }

    const lastChecked = Math.max(0, ...matches.map((m) => Number(m.badge_checked_at) || 0));
    if (lastChecked > 0 && nowMs - lastChecked < BADGE_VERIFY_COOLDOWN_MS) {
      const retryAfter = Math.max(1, Math.ceil((BADGE_VERIFY_COOLDOWN_MS - (nowMs - lastChecked)) / 1000));
      return json(
        {
          ok: false,
          code: 'rate_limited',
          retryAfter,
          origin: target.origin,
        },
        429
      );
    }

    // Stamp check timestamp across matching domain rows before outbound fetch (zero visitor PII)
    for (const row of matches) {
      await env.HITS
        .prepare('UPDATE submissions SET badge_checked_at = ? WHERE id = ?')
        .bind(nowMs, row.id)
        .run();
    }

    let fetched;
    try {
      fetched = await fetchGuardedHomepageHtml(target, fetchImpl);
    } catch {
      fetched = { ok: false, reason: 'fetch_timeout_or_unreachable' };
    }

    if (!fetched.ok) {
      return json({
        ok: true,
        verified: false,
        reason: fetched.reason,
        origin: target.origin,
      });
    }

    const inspection = inspectBaipiaojiBacklink(fetched.html);
    if (!inspection.found || !inspection.dofollow) {
      return json({
        ok: true,
        verified: false,
        reason: inspection.reason,
        origin: target.origin,
      });
    }

    const verifiedIso = new Date(nowMs).toISOString();
    for (const row of matches) {
      await env.HITS
        .prepare(
          "UPDATE submissions SET badge_verified_at = CASE WHEN COALESCE(badge_verified_at, '') = '' THEN ? ELSE badge_verified_at END WHERE id = ?"
        )
        .bind(verifiedIso, row.id)
        .run();
    }

    if (!isQaOrDnt(request)) {
      try {
        const dayUtc = verifiedIso.slice(0, 10);
        await env.HITS
          .prepare(
            "INSERT INTO hits (d, path, lang, country, ref, ev) VALUES (?, '/biz/badge/verified', 'api', '', '', 'biz')"
          )
          .bind(dayUtc)
          .run();
      } catch {
        // hits table optional in isolated unit tests
      }
    }

    return json({
      ok: true,
      verified: true,
      already_verified: false,
      queue_track: 'badge_priority_7d_dofollow',
      badge_verified_at_day: verifiedIso.slice(0, 10),
      origin: target.origin,
    });
  } catch {
    return json({ ok: false, code: 'error' }, 500);
  }
}

export async function onRequestPost(ctx) {
  return handleBadgeVerification(ctx);
}
