/**
 * Shared server-side GA4 Measurement Protocol `purchase` dispatcher for Creem/Stripe webhooks.
 *
 * Design guarantees:
 * - Zero PII: derives a deterministic daily-scoped anonymous `client_id` (`<uint32>.<dayEpochSec>`)
 *   from SHA-256 of `<appSurface>|<transactionId>` using Web Crypto (`crypto.subtle`).
 * - AdBlock-proof: executes strictly server-side from Cloudflare Workers/Pages after verified
 *   HMAC signature + idempotent order persistence.
 * - Zero test-order pollution: refuses test/sandbox sessions (`livemode === false`, `ch_test_*`,
 *   `cs_test_*`, or `value <= 0`).
 * - Fail-open on telemetry errors: bounded 4s timeout, never throws or breaks HTTP 200 webhook ACKs.
 */

const MP_COLLECT_URL = 'https://www.google-analytics.com/mp/collect';
const MP_DEBUG_URL = 'https://www.google-analytics.com/debug/mp/collect';
const ENC = new TextEncoder();

async function sha256Hex(input) {
  const buf = await crypto.subtle.digest('SHA-256', ENC.encode(String(input || '')));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('');
}

function sanitizeToken(raw, maxLen = 80) {
  return String(raw || '')
    .trim()
    .replace(/[^\w.:/@-]/g, '_')
    .slice(0, maxLen);
}

export function isTestTransactionId(txId) {
  const s = String(txId || '').trim().toLowerCase();
  return !s || s.startsWith('ch_test_') || s.startsWith('cs_test_') || s.startsWith('test_') || s.includes('__ci');
}

export async function buildFleetGa4MpPurchasePayload(input) {
  const nowMs = Number.isFinite(input?.nowMs) ? Number(input.nowMs) : Date.now();
  const utcDay = new Date(nowMs).toISOString().slice(0, 10);
  const dayEpochSec = Math.floor(Date.parse(`${utcDay}T00:00:00Z`) / 1000);
  const sessionBucketSec = Math.floor(nowMs / 1_800_000) * 1800;

  const appSurface = sanitizeToken(input?.appSurface || 'fleet', 64) || 'fleet';
  const txId = sanitizeToken(input?.transactionId || '', 96);
  const value = Math.round(Number(input?.value || 0) * 100) / 100;
  const currency = String(input?.currency || 'USD').trim().toUpperCase().replace(/[^A-Z]/g, '').slice(0, 3) || 'USD';
  const itemId = sanitizeToken(input?.itemId || 'sku_default', 64) || 'sku_default';
  const itemName = String(input?.itemName || itemId).trim().slice(0, 120) || itemId;
  const provider = sanitizeToken(input?.provider || 'creem', 32) || 'creem';
  const fulfillmentSource = sanitizeToken(input?.fulfillmentSource || 'webhook', 48) || 'webhook';

  const digest = await sha256Hex(`fleet_mp_purchase_v1|${appSurface}|${txId}`);
  const numericPrefix = (Number.parseInt(digest.slice(0, 8), 16) >>> 0) || 100000001;
  const clientId = `${numericPrefix}.${dayEpochSec}`;

  return {
    client_id: clientId,
    non_personalized_ads: true,
    events: [
      {
        name: 'purchase',
        params: {
          transaction_id: txId,
          value,
          currency,
          engagement_time_msec: 100,
          session_id: sessionBucketSec,
          app_surface: appSurface,
          payment_provider: provider,
          fulfillment_source: fulfillmentSource,
          items: [
            {
              item_id: itemId,
              item_name: itemName,
              price: value,
              quantity: 1,
            },
          ],
        },
      },
    ],
  };
}

/**
 * Sends a server-side GA4 Measurement Protocol `purchase` event.
 * Never throws; returns structured status metadata for tests and observability.
 */
export async function sendFleetGa4MpPurchase(input) {
  const measurementId = String(input?.measurementId || '').trim();
  const apiSecret = String(input?.apiSecret || '').trim();
  const txId = String(input?.transactionId || '').trim();
  const value = Number(input?.value || 0);
  const livemode = input?.livemode !== false;

  if (!measurementId || !/^G-[A-Z0-9]+$/i.test(measurementId)) {
    return { sent: false, measurementId: measurementId || null, reason: 'invalid_measurement_id' };
  }
  if (!apiSecret) {
    return { sent: false, measurementId, reason: 'missing_ga4_mp_api_secret' };
  }
  if (!livemode || isTestTransactionId(txId)) {
    return { sent: false, measurementId, reason: 'test_or_sandbox_skipped' };
  }
  if (!Number.isFinite(value) || value <= 0) {
    return { sent: false, measurementId, reason: 'non_positive_value_skipped' };
  }

  const fetchImpl = input?.fetchFn || globalThis.fetch;
  if (typeof fetchImpl !== 'function') {
    return { sent: false, measurementId, reason: 'fetch_unavailable' };
  }

  const base = input?.debug ? MP_DEBUG_URL : MP_COLLECT_URL;
  const endpoint = `${base}?measurement_id=${encodeURIComponent(measurementId)}&api_secret=${encodeURIComponent(apiSecret)}`;

  try {
    const payload = await buildFleetGa4MpPurchasePayload(input);
    const res = await fetchImpl(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: typeof AbortSignal !== 'undefined' && typeof AbortSignal.timeout === 'function'
        ? AbortSignal.timeout(4000)
        : undefined,
    });
    let validationMessages;
    if (input?.debug && res.ok) {
      try {
        const body = await res.json();
        validationMessages = Array.isArray(body?.validationMessages) ? body.validationMessages : [];
      } catch {
        validationMessages = [];
      }
    }
    return {
      sent: res.ok,
      measurementId,
      status: res.status,
      reason: res.ok ? undefined : `mp_http_${res.status}`,
      ...(validationMessages !== undefined ? { validationMessages } : {}),
    };
  } catch {
    return { sent: false, measurementId, reason: 'mp_network_error' };
  }
}

/**
 * Convenience helper for Cloudflare Workers/Pages `ctx.waitUntil(...)` fire-and-forget dispatch.
 */
export function queueFleetGa4MpPurchase(ctx, input) {
  const p = sendFleetGa4MpPurchase(input).catch(() => ({ sent: false, reason: 'unexpected_error' }));
  if (ctx && typeof ctx.waitUntil === 'function') {
    ctx.waitUntil(p);
  }
  return p;
}
