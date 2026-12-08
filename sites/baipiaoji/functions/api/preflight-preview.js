// Zero-storage edge preflight preview proxy for baipiaoji.com/submit.
// Audits the founder's submitted public origin via siteready.agiscorecard.com/api/audit
// and returns a bounded diagnostic summary (WCAG 2.2 AA DOM error count + llms.txt link count).

import { normalizeLookupTarget } from './submission-status.js';

const UPSTREAM_AUDIT_URL = 'https://siteready.agiscorecard.com/api/audit';

const json = (obj, status = 200, cacheControl = 'no-store') =>
  new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': cacheControl,
    },
  });

export function summarizeSiteReadyAudit(target, payload) {
  const preview = payload && typeof payload === 'object' ? payload.preview : null;
  if (!preview || typeof preview !== 'object') return null;
  const wcag = preview.wcagPreview || {};
  const llms = preview.llmsTxtPreview || {};
  const counts = wcag.issueCounts || {};
  const firstIssue = Array.isArray(wcag.sampleIssues) && wcag.sampleIssues.length > 0
    ? wcag.sampleIssues[0]
    : null;

  const passedChecks = Math.max(0, Math.min(20, Number(wcag.passedChecks) || 0));
  const totalChecks = Math.max(1, Math.min(20, Number(wcag.totalChecks) || 6));
  const errorCount = Math.max(0, Math.min(500, Number(counts.errors) || 0));
  const warningCount = Math.max(0, Math.min(500, Number(counts.warnings) || 0));
  const linkCount = Math.max(0, Math.min(5000, Number(llms.linkCount) || 0));

  return {
    ok: true,
    host: target.bareHost,
    origin: target.origin,
    passedChecks,
    totalChecks,
    errorCount,
    warningCount,
    topCriterion:
      firstIssue && typeof firstIssue.wcagCriterion === 'string'
        ? firstIssue.wcagCriterion.slice(0, 80)
        : null,
    topIssue:
      firstIssue && typeof firstIssue.message === 'string'
        ? firstIssue.message.slice(0, 140)
        : null,
    linkCount,
  };
}

export async function handlePreflightPreview(request, fetchImpl = fetch) {
  const reqUrl = new URL(request.url);
  const target = normalizeLookupTarget(reqUrl.searchParams.get('url') || '');
  if (!target) {
    return json({ ok: false, code: 'badurl' }, 400);
  }

  const cacheKey = new Request(
    `https://baipiaoji.com/__preflight_preview_v1?origin=${encodeURIComponent(target.origin)}`,
    { method: 'GET' }
  );
  const edgeCache = typeof caches !== 'undefined' && caches?.default ? caches.default : null;
  if (edgeCache) {
    try {
      const hit = await edgeCache.match(cacheKey);
      if (hit) return hit;
    } catch {
      // Non-fatal cache lookup error
    }
  }

  try {
    const upstreamRes = await fetchImpl(UPSTREAM_AUDIT_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json',
        'User-Agent': 'baipiaoji-submit-preflight/1.0',
      },
      body: JSON.stringify({ url: target.origin }),
      signal: AbortSignal.timeout(6500),
    });

    if (!upstreamRes.ok) {
      return json({ ok: false, code: 'upstream_unavailable', origin: target.origin }, 200);
    }

    const upstreamData = await upstreamRes.json().catch(() => null);
    const summary = summarizeSiteReadyAudit(target, upstreamData);
    if (!summary) {
      return json({ ok: false, code: 'invalid_preview', origin: target.origin }, 200);
    }

    const response = json(summary, 200, 'public, max-age=600');
    if (edgeCache) {
      try {
        await edgeCache.put(cacheKey, response.clone());
      } catch {
        // Non-fatal cache write error
      }
    }
    return response;
  } catch {
    return json({ ok: false, code: 'timeout_or_unreachable', origin: target.origin }, 200);
  }
}

export async function onRequestGet({ request }) {
  return handlePreflightPreview(request);
}
