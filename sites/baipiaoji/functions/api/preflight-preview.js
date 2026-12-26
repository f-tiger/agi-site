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

export function summarizeSiteReadyAudit(target, payload, hasNativeLlmsTxt = null) {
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
    topSelector:
      firstIssue && typeof firstIssue.selector === 'string'
        ? firstIssue.selector.replace(/[\u0000-\u001f\u007f]/g, '').trim().slice(0, 80) || null
        : null,
    linkCount,
    hasNativeLlmsTxt: typeof hasNativeLlmsTxt === 'boolean' ? hasNativeLlmsTxt : null,
  };
}

async function probeNativeLlmsTxt(origin, fetchImpl = fetch) {
  try {
    const res = await fetchImpl(`${origin}/llms.txt`, {
      method: 'GET',
      redirect: 'manual',
      headers: {
        Accept: 'text/markdown, text/plain;q=0.9, */*;q=0.1',
        'User-Agent': 'baipiaoji-submit-preflight/1.0',
      },
      signal: AbortSignal.timeout(1800),
    });
    if (res.status !== 200) {
      await res.body?.cancel?.().catch(() => {});
      return false;
    }
    const ct = (res.headers.get('content-type') || '').toLowerCase();
    if (ct.includes('text/html') || ct.includes('application/xhtml+xml')) {
      await res.body?.cancel?.().catch(() => {});
      return false;
    }
    let head = '';
    if (res.body?.getReader) {
      const reader = res.body.getReader();
      try {
        const { value } = await reader.read();
        if (value) head = new TextDecoder().decode(value.slice(0, 1024));
      } finally {
        await reader.cancel().catch(() => {});
        reader.releaseLock();
      }
    } else {
      head = (await res.text()).slice(0, 1024);
    }
    const trimmed = head.trim();
    if (!trimmed || /^<!doctype\s+html|^<html\b/i.test(trimmed)) return false;
    return trimmed.startsWith('#') || trimmed.includes('\n#') || ct.includes('text/markdown');
  } catch {
    return null;
  }
}

export async function handlePreflightPreview(request, fetchImpl = fetch) {
  const reqUrl = new URL(request.url);
  const target = normalizeLookupTarget(reqUrl.searchParams.get('url') || '');
  if (!target) {
    return json({ ok: false, code: 'badurl' }, 400);
  }

  const cacheKey = new Request(
    `https://baipiaoji.com/__preflight_preview_v2?origin=${encodeURIComponent(target.origin)}`,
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
    const [upstreamRes, hasNativeLlmsTxt] = await Promise.all([
      fetchImpl(UPSTREAM_AUDIT_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          'User-Agent': 'baipiaoji-submit-preflight/1.0 (FleetAnalyticsProbe/1.0)',
          'X-Probe': 'bpj-preflight-proxy',
        },
        body: JSON.stringify({ url: target.origin }),
        signal: AbortSignal.timeout(6500),
      }),
      probeNativeLlmsTxt(target.origin, fetchImpl),
    ]);

    if (!upstreamRes.ok) {
      return json({ ok: false, code: 'upstream_unavailable', origin: target.origin }, 200);
    }

    const upstreamData = await upstreamRes.json().catch(() => null);
    const summary = summarizeSiteReadyAudit(target, upstreamData, hasNativeLlmsTxt);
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
