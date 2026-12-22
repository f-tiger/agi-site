import { createReachCache } from '../../lib/reach-cache.js';
import { readDirectoryMcpUsage } from './_mcp-observability.js';

const cachedUsage = createReachCache({
  cachePath: '/__bpj-cache/mcp-usage/v1',
  ttl: 1800,
  headerName: 'x-bpj-mcp-usage-cache',
});

const BASE_HEADERS = {
  'content-type': 'application/json; charset=utf-8',
  'x-robots-tag': 'noindex',
  'access-control-allow-origin': '*',
};

const ERR_HEADERS = {
  ...BASE_HEADERS,
  'cache-control': 'no-store',
};

export async function onRequestGet(ctx) {
  const url = new URL(ctx.request.url);
  const days = Math.max(1, Math.min(30, parseInt(url.searchParams.get('days') || '28', 10) || 28));
  return cachedUsage(ctx, days, async () => {
    const db = ctx?.env?.HITS;
    if (!db) {
      return new Response(JSON.stringify({ ok: false, error: 'no_db' }), {
        status: 503,
        headers: ERR_HEADERS,
      });
    }
    try {
      const payload = await readDirectoryMcpUsage(db, days);
      return new Response(JSON.stringify(payload), {
        status: 200,
        headers: { ...BASE_HEADERS, 'cache-control': 'public, max-age=1800' },
      });
    } catch {
      return new Response(JSON.stringify({ ok: false, error: 'query_failed' }), {
        status: 500,
        headers: ERR_HEADERS,
      });
    }
  });
}

export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: {
      'access-control-allow-origin': '*',
      'access-control-allow-methods': 'GET, OPTIONS',
      'cache-control': 'no-store',
    },
  });
}
