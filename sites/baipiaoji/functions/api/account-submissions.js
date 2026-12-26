import tools from '../../data/tools.json' with {type: 'json'};
import {consumeRate, getAccount} from '../../lib/free-account.js';
import {
  WRAPPER_FARM_PRIOR_DISTINCT_HOSTS_LIMIT,
  ensureSubmissionsSchema,
  hostOfSubmissionUrl,
  isAutomatedSubmitterSignals,
} from '../../lib/submissions-schema.js';

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'no-referrer',
    },
  });

const error = (code, status) => json({ ok: false, error: code }, status);

const hostOf = (rawUrl) => {
  try {
    return new URL(rawUrl).hostname.toLowerCase().replace(/^www\./, '');
  } catch {
    return '';
  }
};

const TOOL_BY_HOST = new Map();
for (const tool of tools) {
  const h = hostOf(tool.official_url || tool.url || '');
  if (h && !TOOL_BY_HOST.has(h)) {
    TOOL_BY_HOST.set(h, { slug: tool.slug, name: tool.name });
  }
}

async function bodyOf(request) {
  if (!/^application\/json(?:\s*;|$)/i.test(request.headers.get('Content-Type') || '')) return null;
  if (Number(request.headers.get('Content-Length')) > 4096 || !request.body) return null;
  const reader = request.body.getReader();
  const chunks = [];
  let size = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > 4096) {
      await reader.cancel();
      return null;
    }
    chunks.push(value);
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }
  try {
    const parsed = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

async function route(request, env) {
  if (!env.HITS) return error('unavailable', 503);
  const user = await getAccount(request, env);
  if (!user) return error('authentication_required', 401);

  await ensureSubmissionsSchema(env.HITS);

  if (request.method === 'GET') {
    let unverifiedMatchCount = 0;
    const accountIsAutomated = isAutomatedSubmitterSignals({ email: user.email || '', user });
    if (user.email && user.email_verified && !accountIsAutomated) {
      // Verified non-automated mailbox claims matching historical submissions and promotes its own unverified_account rows
      await env.HITS.prepare(
        "UPDATE submissions SET account_id = ?, submitter_class = CASE WHEN submitter_class IN ('', 'human_browser', 'unverified_account') THEN 'authenticated_founder' ELSE submitter_class END WHERE LOWER(email) = ? AND (account_id IS NULL OR account_id = '')"
      ).bind(user.id, user.email.toLowerCase()).run();

      const ownedRes = await env.HITS.prepare(
        'SELECT id, url, email, submitter_class FROM submissions WHERE account_id = ? LIMIT 30'
      ).bind(user.id).all();
      const ownedRows = ownedRes?.results || [];
      const distinctHosts = new Set(ownedRows.map((r) => hostOfSubmissionUrl(r.url)).filter(Boolean));
      if (distinctHosts.size <= WRAPPER_FARM_PRIOR_DISTINCT_HOSTS_LIMIT) {
        for (const r of ownedRows) {
          if (r.submitter_class === 'unverified_account' && !isAutomatedSubmitterSignals({ email: r.email || '', user })) {
            await env.HITS.prepare(
              "UPDATE submissions SET submitter_class = 'authenticated_founder' WHERE id = ? AND account_id = ?"
            ).bind(r.id, user.id).run();
          }
        }
      }
    } else if (user.email && !user.email_verified) {
      // Never leak submission details before email ownership is verified; only disclose count so user knows to verify
      const pending = await env.HITS.prepare(
        "SELECT COUNT(*) AS n FROM submissions WHERE LOWER(email) = ? AND (account_id IS NULL OR account_id = '')"
      ).bind(user.email.toLowerCase()).first();
      unverifiedMatchCount = Number(pending?.n || 0);
    }

    const rowsRes = await env.HITS.prepare(
      'SELECT id, name, url, note, created, status, submitter_class FROM submissions WHERE account_id = ? ORDER BY id DESC LIMIT 30'
    ).bind(user.id).all();
    const rows = rowsRes?.results || [];

    const since7d = new Date(Date.now() - 7 * 86400000).toISOString().slice(0, 10);
    let claimsSet = new Set();
    try {
      const claimsRes = await env.HITS.prepare("SELECT slug FROM claims WHERE last_result = 'ok'").all();
      claimsSet = new Set((claimsRes?.results || []).map((r) => r.slug));
    } catch {}

    const items = [];
    for (const row of rows) {
      const host = hostOf(row.url);
      const listed = host ? TOOL_BY_HOST.get(host) || null : null;
      let views7d = 0;
      let outbound7d = 0;
      if (listed) {
        try {
          const stats = await env.HITS.prepare(
            "SELECT SUM(CASE WHEN ev = '' AND path IN (?, ?) THEN 1 ELSE 0 END) AS views, SUM(CASE WHEN ev = 'go' AND path = ? THEN 1 ELSE 0 END) AS clicks FROM hits WHERE d >= ? AND path IN (?, ?, ?)"
          ).bind(
            `/tools/${listed.slug}`,
            `/en/tools/${listed.slug}`,
            `/go/${listed.slug}`,
            since7d,
            `/tools/${listed.slug}`,
            `/en/tools/${listed.slug}`,
            `/go/${listed.slug}`
          ).first();
          views7d = Number(stats?.views || 0);
          outbound7d = Number(stats?.clicks || 0);
        } catch {}
      }

      items.push({
        id: row.id,
        name: row.name,
        url: row.url,
        host,
        note: row.note || '',
        created: row.created || '',
        status: listed ? 'listed' : (row.status || 'new'),
        submitter_class: row.submitter_class || '',
        listed_slug: listed?.slug || null,
        listed_name: listed?.name || null,
        domain_claimed: listed ? claimsSet.has(listed.slug) : false,
        views_7d: views7d,
        outbound_clicks_7d: outbound7d,
      });
    }

    return json({
      ok: true,
      email_verified: !!user.email_verified,
      unverified_match_count: unverifiedMatchCount,
      submissions: items,
    });
  }

  if (request.method !== 'POST') return error('method_not_allowed', 405);
  const url = new URL(request.url);
  if (
    url.protocol !== 'https:' ||
    request.headers.get('Origin') !== url.origin ||
    request.headers.get('Sec-Fetch-Site') === 'cross-site'
  ) {
    return error('origin_rejected', 403);
  }

  const body = await bodyOf(request);
  if (!body || body.action !== 'update_note') return error('invalid_request', 400);
  if (typeof body.account_id !== 'string' || body.account_id !== user.id) return error('session_changed', 409);

  const ip = request.headers.get('CF-Connecting-IP');
  if (!ip || ip.length > 64) return error('unavailable', 503);
  if (!(await consumeRate(env, 'account-write', user.id, 60, 900))) return error('rate_limited', 429);

  const subId = Number(body.submission_id);
  if (!Number.isInteger(subId) || subId <= 0) return error('invalid_submission', 400);
  const note = String(body.note ?? '').trim().slice(0, 500);

  const updated = await env.HITS.prepare(
    'UPDATE submissions SET note = ? WHERE id = ? AND account_id = ? RETURNING id, note'
  ).bind(note, subId, user.id).first();

  if (!updated) return error('not_found', 404);
  return json({ ok: true, id: updated.id, note: updated.note });
}

export async function onRequest({ request, env }) {
  try {
    return await route(request, env);
  } catch {
    return error('unavailable', 503);
  }
}
