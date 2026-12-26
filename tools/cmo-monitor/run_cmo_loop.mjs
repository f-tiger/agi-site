#!/usr/bin/env node
/**
 * Autonomous 6-Hour CMO Revenue Monitor, Funnel Attribution & Self-Healing Loop.
 *
 * Strictly zero recurring/paid API spend ($0), zero PII/secret persistence, and
 * hard separation between impressions, scans, clicks, checkout intent, $0 test
 * rows, and verified paid revenue (amount_paid > 0).
 */
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import {
  CAMPAIGN_ID,
  DAILY_OUTREACH_CAP,
  MAX_BATCH_PER_CYCLE,
  ZERO_CONVERSION_BREAKER_THRESHOLD,
  buildQueueReceiptEmail,
  probeFounderSiteLightweight,
  selectStrictSTierCandidates,
} from '../../sites/baipiaoji/scripts/pilot-s30-outreach.mjs';
import { watchSecret } from '../../sites/baipiaoji/scripts/ad-runner-config.mjs';

const PROBE_UA =
  'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0';

export const DEFAULT_ACCOUNT_ID = '7e9f369c0c394fc3d5f4f8cf45a3e292';
export const DEFAULT_BPJ_D1_ID = '1ee08cb8-a174-4ec3-8dbc-89ef5d28aa05';
export const DEFAULT_SITEREADY_EU_D1_ID = '75e45e05-44b5-4c56-9a3b-dd504b5c53f1';
export const SITEREADY_INDEXNOW_KEY = 'e8a4f92c1b7d4e6a9c3f0b2d5e7a8c1f';
export const WEB_FUNNEL_CLEAN_SINCE = '2026-12-12';

export const KNOWN_CREEM_PRODUCTS = {
  prod_59Q9WyDkWlvvUyZstynSOy: { site: 'baipiaoji', partition: 'baipiaoji', label: 'BPJ 14d Category Sponsor ($9.90)' },
  prod_5wDp6TvjQW1lnPSMG8yypV: { site: 'baipiaoji', partition: 'baipiaoji', label: 'BPJ Fast-Track Review ($29)' },
  prod_6JCAqhQP33y51EnElMNwJ9: { site: 'baipiaoji', partition: 'baipiaoji', label: 'BPJ Homepage Feature ($79)' },
  prod_3dXQfjWEMWa7gpydvXAO0y: { site: 'siteready', partition: 'siteready_core', label: 'SiteReady Starter Snapshot ($9.90)' },
  prod_4i7fUimuVh5lmovhEzztFy: { site: 'siteready', partition: 'siteready_core', label: 'SiteReady Indie Pro ($29)' },
  prod_2urk07gOoC53JLM10gQ4jL: { site: 'siteready', partition: 'siteready_core', label: 'SiteReady Agency ($99)' },
  prod_4jrI4Tyb0mp9bn5KJDV7ve: { site: 'siteready', partition: 'siteready_core', label: 'SiteReady Legacy Starter' },
  prod_1FtJuHnYj2bvv0hqKiw0Au: { site: 'siteready', partition: 'siteready_core', label: 'SiteReady Legacy Pro' },
  prod_1iWTbTRtzAjGdtehBymJK6: { site: 'siteready', partition: 'siteready_core', label: 'SiteReady Legacy Agency' },
  prod_3DHTXoD7DBd6Iy9sTgl6no: { site: 'siteready', partition: 'siteready_eu_battery_dpp', label: 'SiteReady EU Battery DPP Lock ($79)' },
  prod_2YzPHWg9HdnOcvJDL3b0Qk: { site: 'siteready', partition: 'siteready_eu_battery_dpp', label: 'SiteReady EU Battery DPP Single ($499)' },
  prod_vXHmIJqoOzo8NTluiLu8B: { site: 'siteready', partition: 'siteready_eu_battery_dpp', label: 'SiteReady EU Battery DPP Single Upgrade ($420)' },
  prod_7IwbP8CDGFjL7DArJf4NvC: { site: 'siteready', partition: 'siteready_eu_battery_dpp', label: 'SiteReady EU Battery DPP Pro ($1499)' },
  prod_1SIxvWtMecHhRWWi022raA: { site: 'siteready', partition: 'siteready_eu_battery_dpp', label: 'SiteReady EU Battery DPP Pro Upgrade ($1420)' },
  prod_4ZO9peMeuljWapzBTvjLpa: { site: 'buysomething', partition: 'buysomething', label: 'TradeTwin 50-SKU Exporter Pass ($39)' },
  prod_3B8Y0pHvBSRI0Thk0Kmcm8: { site: 'buysomething', partition: 'buysomething', label: 'SourceRadar Importer Opportunity Pack ($29)' },
};

const SITEREADY_MONEY_URLS = [
  'https://siteready.agiscorecard.com/',
  'https://siteready.agiscorecard.com/pricing',
  'https://siteready.agiscorecard.com/pricing.md',
  'https://siteready.agiscorecard.com/mcp',
  'https://siteready.agiscorecard.com/llms.txt',
];

function isoDay(offsetDays = 0, nowMs = Date.now()) {
  return new Date(nowMs - offsetDays * 86400_000).toISOString().slice(0, 10);
}

function sha256Short(input) {
  return createHash('sha256').update(String(input)).digest('hex').slice(0, 16);
}

/**
 * Validates that an MCP `serverInfo.version` value is valid SemVer with `major >= 1`
 * (e.g. `1.0.0`, `1.1.0`, `1.2.3`, `2.0.0` pass; `0.9.0`, `""`, `null` fail).
 */
export function isMcpVersionAtLeastOne(version) {
  if (typeof version !== 'string') return false;
  const m = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$/.exec(
    version.trim()
  );
  if (!m) return false;
  return Number(m[1]) >= 1;
}

/**
 * Summarizes Creem transactions while strictly separating verified paid orders
 * (amount_paid > 0) from $0 promo/test transactions and stripping all customer PII.
 */
export function summarizeCreemTransactions(items = []) {
  let verifiedPaidOrders = 0;
  let verifiedGrossCents = 0;
  let refundedCents = 0;
  let zeroDollarTestOrPromoOrders = 0;
  const byProduct = {};
  const partCents = {
    siteready_core: { paidOrders: 0, netCents: 0 },
    siteready_eu_battery_dpp: { paidOrders: 0, netCents: 0 },
    baipiaoji: { paidOrders: 0, netCents: 0 },
    buysomething: { paidOrders: 0, netCents: 0 },
    other: { paidOrders: 0, netCents: 0 },
  };

  for (const tx of items) {
    if (!tx || typeof tx !== 'object') continue;
    const status = String(tx.status || '').toLowerCase();
    const amountPaid = Number(tx.amount_paid ?? 0) || 0;
    const refunded = Number(tx.refunded_amount ?? 0) || 0;
    const prodId =
      typeof tx.product === 'string'
        ? tx.product
        : typeof tx.product?.id === 'string'
          ? tx.product.id
          : typeof tx.order?.product === 'string'
            ? tx.order.product
            : 'unknown_product';

    if (amountPaid <= 0) {
      zeroDollarTestOrPromoOrders += 1;
      continue;
    }

    if (status === 'paid' || status === 'completed' || status === 'succeeded') {
      verifiedPaidOrders += 1;
      verifiedGrossCents += amountPaid;
      refundedCents += refunded;
      const meta = KNOWN_CREEM_PRODUCTS[prodId] || {
        site: 'other',
        partition: 'other',
        label: prodId,
      };
      const partition = meta.partition || 'other';
      const netDeltaCents = Math.max(0, amountPaid - refunded);
      if (!byProduct[prodId]) {
        byProduct[prodId] = {
          productId: prodId,
          site: meta.site,
          partition,
          label: meta.label,
          paidOrders: 0,
          netCents: 0,
        };
      }
      byProduct[prodId].paidOrders += 1;
      byProduct[prodId].netCents += netDeltaCents;
      const pBucket = partCents[partition] || partCents.other;
      pBucket.paidOrders += 1;
      pBucket.netCents += netDeltaCents;
    }
  }

  const verifiedNetCents = Math.max(0, verifiedGrossCents - refundedCents);
  const byPartition = {};
  for (const [k, v] of Object.entries(partCents)) {
    byPartition[k] = {
      paidOrders: v.paidOrders,
      netUsd: Number((v.netCents / 100).toFixed(2)),
    };
  }
  return {
    verifiedPaidOrders,
    verifiedGrossUsd: Number((verifiedGrossCents / 100).toFixed(2)),
    refundedUsd: Number((refundedCents / 100).toFixed(2)),
    verifiedNetUsd: Number((verifiedNetCents / 100).toFixed(2)),
    zeroDollarTestOrPromoOrders,
    byPartition,
    byProduct: Object.values(byProduct),
  };
}

export async function fetchCreemRevenue({ creemApiKey, fetchImpl = fetch }) {
  if (!creemApiKey) {
    return { configured: false, error: 'missing_creem_api_key', summary: summarizeCreemTransactions([]) };
  }
  try {
    const res = await fetchImpl('https://api.creem.io/v1/transactions/search?page_size=50', {
      method: 'GET',
      headers: {
        'x-api-key': creemApiKey,
        Accept: 'application/json',
      },
      signal: AbortSignal.timeout(12000),
    });
    if (!res.ok) {
      return {
        configured: true,
        error: `creem_http_${res.status}`,
        summary: summarizeCreemTransactions([]),
      };
    }
    const data = await res.json();
    const items = Array.isArray(data?.items) ? data.items : Array.isArray(data) ? data : [];
    return {
      configured: true,
      error: null,
      summary: summarizeCreemTransactions(items),
    };
  } catch (err) {
    return {
      configured: true,
      error: `creem_network_error:${err?.name || 'error'}`,
      summary: summarizeCreemTransactions([]),
    };
  }
}

export async function d1Query({
  accountId = DEFAULT_ACCOUNT_ID,
  databaseId = DEFAULT_BPJ_D1_ID,
  cfApiToken,
  sql,
  params = [],
  fetchImpl = fetch,
}) {
  const res = await fetchImpl(
    `https://api.cloudflare.com/client/v4/accounts/${accountId}/d1/database/${databaseId}/query`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${cfApiToken}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ sql, params }),
      signal: AbortSignal.timeout(15000),
    }
  );
  if (!res.ok) {
    throw new Error(`D1 HTTP ${res.status}`);
  }
  const payload = await res.json();
  const first = Array.isArray(payload?.result) ? payload.result[0] : null;
  return Array.isArray(first?.results) ? first.results : [];
}

/**
 * Parses a 14-day spam complaint rate fraction `N/M` from `gtm_autonomy_state.pause_reason`
 * (e.g. `complaints_14d=1/147` -> `0.68`). Returns `null` when unavailable or invalid.
 */
export function parseComplaintRate14dPct(pauseReason) {
  if (typeof pauseReason !== 'string' || !pauseReason.trim()) return null;
  const tagged = /complaints(?:_14d)?\s*=\s*(\d+)\s*\/\s*(\d+)/i.exec(pauseReason);
  const match =
    tagged ||
    (/complaint/i.test(pauseReason)
      ? /\(\s*(\d+)\s*\/\s*(\d+)\s*\)/.exec(pauseReason) ||
        /(?<![\d/])(\d+)\s*\/\s*(\d+)(?![\d/])/.exec(pauseReason)
      : null);
  if (!match) return null;
  const num = Number(match[1]);
  const denom = Number(match[2]);
  if (!Number.isFinite(num) || !Number.isFinite(denom) || denom <= 0 || num < 0) return null;
  return Number(((num / denom) * 100).toFixed(2));
}

function redactBasicPii(text) {
  return text.replace(/[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, '[REDACTED]');
}

/**
 * Derives the zero-PII `sitereadyGtm` telemetry object from a `gtm_autonomy_state` row.
 */
export function deriveSiteReadyGtm(row, { configured = true, error = null } = {}) {
  if (!row || typeof row !== 'object') {
    return {
      configured: Boolean(configured),
      systemPaused: null,
      pauseReason: null,
      warmupStartedAt: null,
      sentRolling50: null,
      bouncedRolling50: null,
      hardBounceRatePct: null,
      complaintsTotal: null,
      complaintRate14dPct: null,
      updatedAt: null,
      ...(error ? { error } : {}),
    };
  }
  const systemPaused = Boolean(Number(row.system_paused));
  const pauseReason =
    typeof row.pause_reason === 'string' && row.pause_reason.trim()
      ? redactBasicPii(row.pause_reason.trim())
      : null;
  const warmupStartedAt =
    typeof row.warmup_started_at === 'string' && row.warmup_started_at.trim()
      ? row.warmup_started_at.trim()
      : null;
  const sentRaw = row.sent_rolling_50 == null ? 0 : Number(row.sent_rolling_50);
  const bouncedRaw = row.bounced_rolling_50 == null ? 0 : Number(row.bounced_rolling_50);
  const complaintsRaw = row.complaints_total == null ? 0 : Number(row.complaints_total);
  const sentRolling50 = Number.isFinite(sentRaw) ? Math.max(0, Math.trunc(sentRaw)) : 0;
  const bouncedRolling50 = Number.isFinite(bouncedRaw) ? Math.max(0, Math.trunc(bouncedRaw)) : 0;
  const complaintsTotal = Number.isFinite(complaintsRaw) ? Math.max(0, Math.trunc(complaintsRaw)) : 0;
  const hardBounceRatePct =
    sentRolling50 > 0 ? Number(((bouncedRolling50 / sentRolling50) * 100).toFixed(2)) : null;
  const complaintRate14dPct = parseComplaintRate14dPct(pauseReason);
  const updatedAt =
    typeof row.updated_at === 'string' && row.updated_at.trim() ? row.updated_at.trim() : null;

  return {
    configured: Boolean(configured),
    systemPaused,
    pauseReason,
    warmupStartedAt,
    sentRolling50,
    bouncedRolling50,
    hardBounceRatePct,
    complaintsTotal,
    complaintRate14dPct,
    updatedAt,
  };
}

/**
 * Fetches `gtm_autonomy_state` (singleton_id=1) from the SiteReady EU D1 database (`ecoback-events` / `DB_EU`),
 * falling back to the zero-PII edge endpoint `/api/public/gtm-health` when the Cloudflare REST token
 * is scoped solely to `bpj-directory` (`D1 HTTP 403`). Gracefully degrades so the CMO loop never crashes.
 */
export async function collectSiteReadyGtmState({
  accountId = DEFAULT_ACCOUNT_ID,
  databaseId = DEFAULT_SITEREADY_EU_D1_ID,
  cfApiToken = '',
  publicHealthUrl = 'https://siteready.agiscorecard.com/api/public/gtm-health',
  fetchImpl = fetch,
} = {}) {
  if (!cfApiToken) {
    return deriveSiteReadyGtm(null, { configured: false, error: 'missing_cf_api_token' });
  }
  try {
    const rows = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: 'SELECT system_paused, pause_reason, warmup_started_at, sent_rolling_50, bounced_rolling_50, complaints_total, updated_at FROM gtm_autonomy_state WHERE singleton_id = 1',
      fetchImpl,
    });
    return deriveSiteReadyGtm(rows[0] || null, { configured: true });
  } catch (err) {
    if (publicHealthUrl) {
      try {
        const healthRes = await fetchImpl(publicHealthUrl, {
          method: 'GET',
          headers: {
            Accept: 'application/json',
            'User-Agent': 'FleetAnalyticsProbe/1.0',
          },
          signal: AbortSignal.timeout(10000),
        });
        if (healthRes.ok) {
          const healthJson = await healthRes.json();
          if (healthJson && typeof healthJson === 'object' && healthJson.ok === true) {
            const base = deriveSiteReadyGtm(healthJson, { configured: true });
            return {
              ...base,
              source: 'edge_public_gtm_health',
              ...(typeof healthJson.queued_count === 'number'
                ? { queuedCount: healthJson.queued_count }
                : {}),
              ...(typeof healthJson.sent_count === 'number'
                ? { sentCount: healthJson.sent_count }
                : {}),
              ...(typeof healthJson.total_leads === 'number'
                ? { totalLeads: healthJson.total_leads }
                : {}),
              ...(typeof healthJson.warm_visited_count === 'number'
                ? { warmVisitedCount: healthJson.warm_visited_count }
                : {}),
            };
          }
        }
      } catch {
        // Fall through to structured gtm_autonomy_state_unavailable degradation
      }
    }
    return deriveSiteReadyGtm(null, {
      configured: true,
      error: err?.message ? `gtm_autonomy_state_unavailable:${String(err.message).slice(0, 80)}` : 'gtm_autonomy_state_unavailable',
    });
  }
}

export async function collectD1FunnelMetrics({
  accountId = DEFAULT_ACCOUNT_ID,
  databaseId = DEFAULT_BPJ_D1_ID,
  cfApiToken,
  nowMs = Date.now(),
  fetchImpl = fetch,
}) {
  if (!cfApiToken) {
    return { configured: false, error: 'missing_cf_api_token' };
  }

  const day24h = isoDay(1, nowMs);
  const day7d = isoDay(6, nowMs);

  const tablesRows = await d1Query({
    accountId,
    databaseId,
    cfApiToken,
    sql: "SELECT name FROM sqlite_schema WHERE type='table'",
    fetchImpl,
  });
  const tables = new Set(tablesRows.map((r) => String(r.name)));

  let submissions24h = 0;
  let submissions7d = 0;
  let submissionsTotal = 0;
  let sTierReadyCount = 0;

  if (tables.has('submissions')) {
    const subAgg = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT
              COUNT(*) AS total,
              SUM(CASE WHEN created >= ? THEN 1 ELSE 0 END) AS last_24h,
              SUM(CASE WHEN created >= ? THEN 1 ELSE 0 END) AS last_7d
            FROM submissions
            WHERE name NOT LIKE '__ci%'`,
      params: [day24h, day7d],
      fetchImpl,
    });
    submissionsTotal = Number(subAgg[0]?.total) || 0;
    submissions24h = Number(subAgg[0]?.last_24h) || 0;
    submissions7d = Number(subAgg[0]?.last_7d) || 0;

    const rawSubs = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: "SELECT id, name, url, email, note, created, submitter_class FROM submissions WHERE name NOT LIKE '__ci%' AND email IS NOT NULL AND email != '' AND submitter_class = 'authenticated_founder' ORDER BY id DESC LIMIT 800",
      fetchImpl,
    }).catch(() =>
      d1Query({
        accountId,
        databaseId,
        cfApiToken,
        sql: "SELECT id, name, url, email, note, created FROM submissions WHERE name NOT LIKE '__ci%' AND email IS NOT NULL AND email != '' ORDER BY id DESC LIMIT 800",
        fetchImpl,
      })
    );
    const sentHashes = new Set();
    if (tables.has('pilot_outreach_log')) {
      const sentRows = await d1Query({
        accountId,
        databaseId,
        cfApiToken,
        sql: 'SELECT email_sha256 FROM pilot_outreach_log',
        fetchImpl,
      });
      for (const sr of sentRows) sentHashes.add(String(sr.email_sha256));
    }
    sTierReadyCount = selectStrictSTierCandidates(rawSubs, {
      alreadySentHashes: sentHashes,
      limit: 500,
    }).length;
  }

  const funnel7d = {
    submitPostViews: 0,
    statusLookupViews: 0,
    vendorCardViews: 0,
    livePreflightScans: 0,
    siteReadyClicks: 0,
    badgeVerifiedCount: 0,
    emailS30Clicks: 0,
    sponsorCtaClicks: 0,
    vendorWaitDismissals: 0,
    adPageViews: 0,
  };

  if (tables.has('hits')) {
    const hitRows = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT path, COUNT(*) AS n
            FROM hits
            WHERE d >= ?
              AND ev != ''
              AND ev = 'biz'
              AND COALESCE(lang, '') != 'ci'
              AND path IN (
                '/biz/from-submit/view',
                '/biz/status-lookup/view',
                '/biz/trigger/vendor-view',
                '/biz/preflight/ok',
                '/biz/siteready/click',
                '/biz/badge/verified',
                '/biz/email_s30/click',
                '/biz/trigger/vendor-sponsor',
                '/biz/trigger/vendor-wait',
                '/biz/trigger/ad-view'
              )
            GROUP BY path`,
      params: [day7d],
      fetchImpl,
    });
    const map = new Map(hitRows.map((r) => [String(r.path), Number(r.n) || 0]));
    funnel7d.submitPostViews = map.get('/biz/from-submit/view') || 0;
    funnel7d.statusLookupViews = map.get('/biz/status-lookup/view') || 0;
    funnel7d.vendorCardViews = map.get('/biz/trigger/vendor-view') || 0;
    funnel7d.livePreflightScans = map.get('/biz/preflight/ok') || 0;
    funnel7d.siteReadyClicks = map.get('/biz/siteready/click') || 0;
    funnel7d.badgeVerifiedCount = map.get('/biz/badge/verified') || 0;
    funnel7d.emailS30Clicks = map.get('/biz/email_s30/click') || 0;
    funnel7d.sponsorCtaClicks = map.get('/biz/trigger/vendor-sponsor') || 0;
    funnel7d.vendorWaitDismissals = map.get('/biz/trigger/vendor-wait') || 0;
    funnel7d.adPageViews = map.get('/biz/trigger/ad-view') || 0;
  }

  const totalActionClicks =
    funnel7d.siteReadyClicks + funnel7d.sponsorCtaClicks + funnel7d.badgeVerifiedCount;
  const postSubmitActionCtrPct =
    funnel7d.submitPostViews > 0
      ? Number(((totalActionClicks / funnel7d.submitPostViews) * 100).toFixed(2))
      : 0;

  let bpjCardDraftsCreated = 0;
  let bpjCardPaidOrders = 0;
  if (tables.has('bpj_ad_checkout')) {
    const coRows = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT
              COUNT(*) AS drafts,
              SUM(CASE WHEN status IN ('paid', 'completed', 'active') THEN 1 ELSE 0 END) AS paid
            FROM bpj_ad_checkout`,
      fetchImpl,
    });
    bpjCardDraftsCreated = Number(coRows[0]?.drafts) || 0;
    bpjCardPaidOrders = Number(coRows[0]?.paid) || 0;
  }

  let bpjWeb3OrdersIntent = 0;
  let bpjWeb3PaidOrders = 0;
  if (tables.has('ads_orders')) {
    const w3Rows = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT
              COUNT(*) AS total,
              SUM(CASE WHEN status IN ('paid', 'active', 'completed') THEN 1 ELSE 0 END) AS paid
            FROM ads_orders`,
      fetchImpl,
    });
    bpjWeb3OrdersIntent = Number(w3Rows[0]?.total) || 0;
    bpjWeb3PaidOrders = Number(w3Rows[0]?.paid) || 0;
  }

  let mcpExternalCalls7d = 0;
  let mcpHandshakeAndList7d = 0;
  let mcpActualAuditTool7d = 0;
  let mcpUnsupported7d = 0;
  let mcpCiCalls7d = 0;
  const mcpByTool7d = {};
  const mcpByClientSignal7d = {};
  const handshakeTools = new Set(['initialize', 'tools/list']);
  const actualAuditTools = new Set([
    'audit_site_readiness',
    'preview_llms_txt',
    'get_fix_pack_options',
    'search_verified_eu_energy_skus',
    'verify_eu_battery_gs1_dpp',
    'generate_german_bfsg_accessibility_statement',
    'query_agentic_hardware_catalog',
  ]);

  if (tables.has('sr_mcp_telemetry')) {
    const mcpRows = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT tool, traffic_class, client_signal, SUM(calls) AS n
            FROM sr_mcp_telemetry
            WHERE day >= ?
            GROUP BY tool, traffic_class, client_signal`,
      params: [day7d],
      fetchImpl,
    });
    for (const r of mcpRows) {
      const n = Number(r.n) || 0;
      if (r.traffic_class === 'ci_probe') {
        mcpCiCalls7d += n;
      } else {
        mcpExternalCalls7d += n;
        const toolName = String(r.tool || 'unknown');
        const sigName = String(r.client_signal || 'unknown');
        if (handshakeTools.has(toolName)) mcpHandshakeAndList7d += n;
        else if (actualAuditTools.has(toolName)) mcpActualAuditTool7d += n;
        else mcpUnsupported7d += n;
        mcpByTool7d[toolName] = (mcpByTool7d[toolName] || 0) + n;
        mcpByClientSignal7d[sigName] = (mcpByClientSignal7d[sigName] || 0) + n;
      }
    }
  }

  const siteReadyWeb7d = {
    cleanSinceDayUtc: WEB_FUNNEL_CLEAN_SINCE,
    externalScansOk: 0,
    externalCheckoutStartsOk: 0,
    externalCheckoutErrors: 0,
    externalUnlocksOk: 0,
    emailS30Events: 0,
    preCleanE2eRowsExcluded: 0,
  };
  if (tables.has('sr_web_telemetry')) {
    const webRows = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT day, stage, utm_bucket, outcome, SUM(calls) AS n
            FROM sr_web_telemetry
            WHERE day >= ? AND traffic_class != 'ci_probe'
            GROUP BY day, stage, utm_bucket, outcome`,
      params: [day7d],
      fetchImpl,
    });
    for (const wr of webRows) {
      const n = Number(wr.n) || 0;
      if (wr.day && String(wr.day) < WEB_FUNNEL_CLEAN_SINCE) {
        siteReadyWeb7d.preCleanE2eRowsExcluded += n;
        continue;
      }
      if (wr.utm_bucket === 'email_s30') siteReadyWeb7d.emailS30Events += n;
      if (wr.stage === 'audit_preview' && wr.outcome === 'ok') {
        siteReadyWeb7d.externalScansOk += n;
      } else if (wr.stage === 'checkout_start') {
        if (wr.outcome === 'ok') siteReadyWeb7d.externalCheckoutStartsOk += n;
        else siteReadyWeb7d.externalCheckoutErrors += n;
      } else if (wr.stage === 'unlock_verify' && wr.outcome === 'ok') {
        siteReadyWeb7d.externalUnlocksOk += n;
      }
    }
  }

  return {
    configured: true,
    error: null,
    windowStart7d: day7d,
    submissions: {
      last24h: submissions24h,
      last7d: submissions7d,
      totalReal: submissionsTotal,
      sTierUnsentReady: sTierReadyCount,
    },
    submitFunnel7d: {
      ...funnel7d,
      postSubmitActionCtrPct,
    },
    checkoutIntentAndOrders: {
      bpjCardDraftsCreated,
      bpjCardPaidOrders,
      bpjWeb3OrdersIntent,
      bpjWeb3PaidOrders,
    },
    siteReadyMcp7d: {
      externalUnverifiedCalls: mcpExternalCalls7d,
      handshakeAndListCalls: mcpHandshakeAndList7d,
      actualAuditToolCalls: mcpActualAuditTool7d,
      unsupportedMethodCalls: mcpUnsupported7d,
      ciProbeCallsExcluded: mcpCiCalls7d,
      byTool: mcpByTool7d,
      byClientSignal: mcpByClientSignal7d,
    },
    siteReadyWeb7d,
  };
}

export async function auditAndHealFleetRails({ adsWatchSecret = '', fetchImpl = fetch } = {}) {
  const actionsTaken = [];
  const alerts = [];
  // Non-blocking findings on auxiliary rails (visible in reports, never fail the fleet gate).
  const warnings = [];

  // 1. BaiPiaoJi checkout doctor. Owner directive 2026-12-20: Creem card is the REQUIRED
  // primary rail; Web3 USDT is an optional auxiliary rail whose degradation is a warning.
  let bpjDoctor = null;
  try {
    const r = await fetchImpl('https://baipiaoji.com/api/ads?doctor=1', {
      headers: { Accept: 'application/json', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0' },
      signal: AbortSignal.timeout(12000),
    });
    bpjDoctor = r.ok ? await r.json() : null;
  } catch {
    bpjDoctor = null;
  }

  if (
    bpjDoctor?.web3?.configured &&
    bpjDoctor?.web3?.enabled &&
    !bpjDoctor?.web3?.watch_healthy &&
    adsWatchSecret &&
    adsWatchSecret.length >= 32
  ) {
    try {
      const healRes = await fetchImpl('https://baipiaoji.com/api/ad-web3-watch', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${adsWatchSecret}`,
          'User-Agent': PROBE_UA,
        },
        signal: AbortSignal.timeout(30000),
      });
      if (healRes.ok) {
        actionsTaken.push('auto_healed_bpj_web3_watch_heartbeat');
        const r2 = await fetchImpl('https://baipiaoji.com/api/ads?doctor=1', {
          headers: { Accept: 'application/json', 'User-Agent': PROBE_UA },
          signal: AbortSignal.timeout(12000),
        });
        if (r2.ok) bpjDoctor = await r2.json();
      } else {
        warnings.push(`bpj_web3_aux_auto_heal_http_${healRes.status}`);
      }
    } catch {
      warnings.push('bpj_web3_aux_auto_heal_failed');
    }
  }

  // Required: BPJ $9.90 is sellable through the Creem card rail.
  const bpjHealthy = Boolean(
    bpjDoctor?.ok &&
      bpjDoctor?.selling &&
      bpjDoctor?.mode === 'live' &&
      bpjDoctor?.card_provider === 'creem' &&
      bpjDoctor?.rails?.card &&
      Number(bpjDoctor?.price_cents) === 990
  );
  if (!bpjHealthy) alerts.push('bpj_creem_card_checkout_down');
  const bpjWeb3AuxHealthy = Boolean(bpjDoctor?.rails?.wallet && bpjDoctor?.web3?.watch_healthy);
  if (bpjDoctor && !bpjWeb3AuxHealthy) warnings.push('bpj_web3_aux_rail_degraded');

  // 2. SiteReady AI ($9.90 / $29 / $99 + /pricing.md + /api/mcp + agentready 301)
  let siteReadyHealthy = false;
  let siteReadyMcpLive = false;
  let agentReady301Ok = false;
  try {
    const [prMd, mcpInit, ar301] = await Promise.all([
      fetchImpl('https://siteready.agiscorecard.com/pricing.md', {
        headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0' },
        signal: AbortSignal.timeout(10000),
      }),
      fetchImpl('https://siteready.agiscorecard.com/api/mcp?__qa=1', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0',
        },
        body: JSON.stringify({
          jsonrpc: '2.0',
          id: 1,
          method: 'initialize',
          params: { protocolVersion: '2025-06-18' },
        }),
        signal: AbortSignal.timeout(10000),
      }),
      fetchImpl('https://agentready.agiscorecard.com/?url=https%3A%2F%2Fagiscorecard.com', {
        redirect: 'manual',
        headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0' },
        signal: AbortSignal.timeout(10000),
      }),
    ]);

    const mdBody = prMd.ok ? await prMd.text() : '';
    siteReadyHealthy = prMd.ok && mdBody.includes('$9.90') && mdBody.includes('$29');

    if (mcpInit.ok) {
      const j = await mcpInit.json().catch(() => null);
      siteReadyMcpLive = isMcpVersionAtLeastOne(j?.result?.serverInfo?.version);
    }

    const loc = ar301.headers.get('location') || '';
    agentReady301Ok =
      ar301.status === 301 &&
      loc.startsWith('https://siteready.agiscorecard.com/') &&
      loc.includes('url=https%3A%2F%2Fagiscorecard.com');
  } catch {
    siteReadyHealthy = false;
  }
  if (!siteReadyHealthy) alerts.push('siteready_pricing_md_unavailable');
  if (!siteReadyMcpLive) alerts.push('siteready_remote_mcp_unavailable');
  if (!agentReady301Ok) alerts.push('agentready_301_consolidation_broken');

  // 3. Affiliate Storefronts (EcoBack DE getecoback-21 & TheDollScout US ecoback0d-20)
  let ecoHealthy = false;
  let tdsHealthy = false;
  try {
    const [ecoRes, tdsRes] = await Promise.all([
      fetchImpl('https://getecoback.com/', {
        headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0' },
        signal: AbortSignal.timeout(10000),
      }),
      fetchImpl('https://thedollscout.com/', {
        headers: { 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 FleetAnalyticsProbe/1.0' },
        signal: AbortSignal.timeout(10000),
      }),
    ]);
    const ecoHtml = ecoRes.ok ? await ecoRes.text() : '';
    const tdsHtml = tdsRes.ok ? await tdsRes.text() : '';
    ecoHealthy = ecoRes.status === 200 && ecoHtml.includes('getecoback-21');
    tdsHealthy = tdsRes.status === 200 && tdsHtml.includes('ecoback0d-20');
  } catch {
    // leave false
  }
  if (!ecoHealthy) alerts.push('getecoback_affiliate_tag_missing_or_down');
  if (!tdsHealthy) alerts.push('thedollscout_affiliate_tag_missing_or_down');

  // 4. BuySomething / SourceRadar ($29 Importer Pack & $39 TradeTwin Creem Card Checkout)
  let buySomethingCardHealthy = false;
  try {
    const [ttRes, packRes] = await Promise.all([
      fetchImpl('https://source.agiscorecard.com/api/tradetwin/status', {
        headers: { Accept: 'application/json', 'User-Agent': PROBE_UA },
        signal: AbortSignal.timeout(10000),
      }),
      fetchImpl('https://source.agiscorecard.com/api/pack/status', {
        headers: { Accept: 'application/json', 'User-Agent': PROBE_UA },
        signal: AbortSignal.timeout(10000),
      }),
    ]);
    const ttJson = ttRes.ok ? await ttRes.json().catch(() => null) : null;
    const packJson = packRes.ok ? await packRes.json().catch(() => null) : null;
    const ttCardOk = Boolean(ttJson?.rails?.card_checkout ?? ttJson?.card_checkout);
    const packCardOk = Boolean(packJson?.rails?.card_checkout ?? packJson?.card_checkout);
    buySomethingCardHealthy = Boolean(
      ttJson?.configured && ttCardOk && packJson?.configured && packCardOk
    );
  } catch {
    buySomethingCardHealthy = false;
  }
  if (!buySomethingCardHealthy) alerts.push('buysomething_creem_card_checkout_down');

  return {
    rails: {
      // Key kept for downstream compatibility; semantics = BPJ $9.90 sellable via Creem card.
      bpjDualRail990: bpjHealthy,
      siteReadyPricingMd: siteReadyHealthy,
      siteReadyRemoteMcp: siteReadyMcpLive,
      agentReady301Consolidation: agentReady301Ok,
      ecoBackAmazonDe: ecoHealthy,
      theDollScoutAmazonUs: tdsHealthy,
      buySomethingCardCheckout: buySomethingCardHealthy,
    },
    auxRails: {
      bpjWeb3WatchHealthy: bpjWeb3AuxHealthy,
    },
    actionsTaken,
    alerts,
    warnings,
  };
}

export async function maybePushSiteReadyIndexNow({ state = {}, fetchImpl = fetch } = {}) {
  const fingerprint = sha256Short(
    JSON.stringify({ urls: SITEREADY_MONEY_URLS, pricingVersion: '990-29-99-mcp-v1' })
  );
  if (state.lastSiteReadyIndexNowHash === fingerprint) {
    return { pushed: false, reason: 'unchanged_fingerprint', fingerprint };
  }
  try {
    const res = await fetchImpl('https://api.indexnow.org/indexnow', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json; charset=utf-8' },
      body: JSON.stringify({
        host: 'siteready.agiscorecard.com',
        key: SITEREADY_INDEXNOW_KEY,
        keyLocation: `https://siteready.agiscorecard.com/${SITEREADY_INDEXNOW_KEY}.txt`,
        urlList: SITEREADY_MONEY_URLS,
      }),
      signal: AbortSignal.timeout(10000),
    });
    if (res.status === 200 || res.status === 202) {
      return { pushed: true, status: res.status, fingerprint, count: SITEREADY_MONEY_URLS.length };
    }
    return { pushed: false, reason: `indexnow_http_${res.status}`, fingerprint };
  } catch {
    return { pushed: false, reason: 'indexnow_network_error', fingerprint };
  }
}

export async function maybeDispatchSTierOutreach({
  accountId = DEFAULT_ACCOUNT_ID,
  databaseId = DEFAULT_BPJ_D1_ID,
  cfApiToken = '',
  resendApiKey = '',
  adsWatchSecret = '',
  allowColdOutreach = false,
  maxBatch = MAX_BATCH_PER_CYCLE,
  fetchImpl = fetch,
} = {}) {
  const cappedBatch = Math.max(1, Math.min(MAX_BATCH_PER_CYCLE, Number(maxBatch) || MAX_BATCH_PER_CYCLE));
  if (!cfApiToken && !adsWatchSecret) {
    return { mode: 'skipped_no_cf_token', sent: 0 };
  }

  let campaignSentBefore = 0;
  let campaignBouncedBefore = 0;
  let sentTodayUtc = 0;
  const todayUtc = new Date().toISOString().slice(0, 10);
  const alreadySentHashes = new Set();

  try {
    // Cross-campaign permanent dedupe: read ALL rows across all campaigns
    const logs = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: 'SELECT email_sha256, campaign, status, sent_at FROM pilot_outreach_log',
      fetchImpl,
    });
    for (const row of logs) {
      alreadySentHashes.add(String(row.email_sha256));
      const isCurrentCampaign = !row.campaign || String(row.campaign) === CAMPAIGN_ID;
      if (isCurrentCampaign) {
        if (String(row.status) === 'sent') campaignSentBefore += 1;
        if (String(row.status).startsWith('bounced') || String(row.status) === 'failed') {
          campaignBouncedBefore += 1;
        }
      }
      if (String(row.sent_at || '').startsWith(todayUtc) && String(row.status) === 'sent') {
        sentTodayUtc += 1;
      }
    }
  } catch {
    if (adsWatchSecret && adsWatchSecret.length >= 32) {
      try {
        const edgeRes = await fetchImpl('https://baipiaoji.com/api/cmo-outreach-dispatch', {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${adsWatchSecret}`,
            'Content-Type': 'application/json',
            'User-Agent': PROBE_UA,
          },
          body: JSON.stringify({ maxBatch: cappedBatch }),
          signal: AbortSignal.timeout(45000),
        });
        if (edgeRes.ok) {
          const edgeJson = await edgeRes.json().catch(() => null);
          if (edgeJson?.ok) return edgeJson;
        }
      } catch {
        // fall through
      }
    }
    return { mode: 'skipped_outreach_log_unavailable', sent: 0 };
  }

  const totalSentAllCampaigns = alreadySentHashes.size;

  // Count D1 email_s30 conversions across SiteReady web telemetry + BaiPiaoJi hits
  let emailS30Conversions = 0;
  try {
    const webConv = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `SELECT COALESCE(SUM(calls), 0) AS n FROM sr_web_telemetry WHERE day >= '${WEB_FUNNEL_CLEAN_SINCE}' AND utm_bucket = 'email_s30' AND traffic_class != 'ci_probe'`,
      fetchImpl,
    });
    emailS30Conversions += Number(webConv[0]?.n) || 0;
  } catch {
    // optional table
  }
  try {
    const hitConv = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: "SELECT COUNT(*) AS n FROM hits WHERE d >= '2026-12-08' AND ev != '' AND ev = 'biz' AND COALESCE(lang, '') != 'ci' AND path IN ('/biz/email_s30/click', '/biz/badge/verified')",
      fetchImpl,
    });
    emailS30Conversions += Number(hitConv[0]?.n) || 0;
  } catch {
    // optional table
  }

  if (campaignSentBefore >= ZERO_CONVERSION_BREAKER_THRESHOLD && emailS30Conversions === 0) {
    return {
      mode: 'circuit_breaker_tripped_v2_30_zero_conversion',
      circuitBreakerTripped: true,
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      emailS30Conversions: 0,
      alreadySentTotal: totalSentAllCampaigns,
    };
  }

  const campaignAttempts = campaignSentBefore + campaignBouncedBefore;
  const bounceRate = campaignAttempts > 0 ? campaignBouncedBefore / campaignAttempts : 0;
  if (campaignAttempts >= 5 && bounceRate > 0.05) {
    return {
      mode: 'circuit_breaker_tripped_bounce_gt_5pct',
      circuitBreakerTripped: true,
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      alreadySentTotal: totalSentAllCampaigns,
      bounceRatePct: Number((bounceRate * 100).toFixed(2)),
    };
  }

  const dailyBudgetLeft = Math.max(0, DAILY_OUTREACH_CAP - sentTodayUtc);
  if (dailyBudgetLeft === 0) {
    return {
      mode: 'daily_cap_15_reached',
      campaign: CAMPAIGN_ID,
      sent: 0,
      sentTodayUtc,
      campaignSent: campaignSentBefore,
      alreadySentTotal: totalSentAllCampaigns,
    };
  }

  // Determine outbound provider readiness ($0 cost strictly)
  let provider = null;
  if (resendApiKey) {
    provider = 'resend_free_api';
  } else {
    try {
      const limRes = await fetchImpl(
        `https://api.cloudflare.com/client/v4/accounts/${accountId}/email/sending/limits`,
        {
          headers: { Authorization: `Bearer ${cfApiToken}` },
          signal: AbortSignal.timeout(8000),
        }
      );
      if (limRes.ok) {
        const limData = await limRes.json();
        const recMode = limData?.result?.recipient_mode;
        if (recMode && recMode !== 'verified_only') {
          provider = 'cloudflare_email_sending';
        }
      }
    } catch {
      provider = null;
    }
  }

  if (!provider) {
    return {
      mode: 'standby_cloudflare_verified_only_zero_cost',
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      emailS30Conversions,
      alreadySentTotal: totalSentAllCampaigns,
    };
  }

  // Permanent cold-outreach retirement (2026-12-24): after 30 S-Tier cold emails produced 0 conversions,
  // prevent automatic cold-email resumption even if RESEND_API_KEY is present and a delayed email_s30 click arrives.
  // Monetization runs 100% in-flow on post-submit /submit#statusCheck, SVG reverse-badge, and $9.90/$29 Fast-Track.
  if (String(process.env.BPJ_ENABLE_COLD_OUTREACH || '').toLowerCase() !== 'true' && !allowColdOutreach) {
    return {
      mode: 'retired_in_flow_post_submit_only',
      circuitBreakerTripped: false,
      campaign: CAMPAIGN_ID,
      sent: 0,
      campaignSent: campaignSentBefore,
      emailS30Conversions,
      alreadySentTotal: totalSentAllCampaigns,
    };
  }

  // Fetch unsubscribed set & S-Tier candidates
  const unsubSet = new Set();
  try {
    const unsubs = await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: "SELECT lower(trim(email)) AS em FROM subs WHERE status IN ('unsubscribed', 'unsub', 'blocked')",
      fetchImpl,
    });
    for (const u of unsubs) if (u.em) unsubSet.add(String(u.em));
  } catch {
    // subs table optional
  }

  const rawSubs = await d1Query({
    accountId,
    databaseId,
    cfApiToken,
    sql: "SELECT id, name, url, email, note, created, account_id, submitter_class FROM submissions WHERE name NOT LIKE '__ci%' AND email IS NOT NULL AND email != '' AND ((account_id IS NOT NULL AND account_id != '') OR submitter_class = 'authenticated_founder') ORDER BY id DESC LIMIT 800",
    fetchImpl,
  });

  const gateHeadroom =
    emailS30Conversions === 0
      ? Math.max(0, ZERO_CONVERSION_BREAKER_THRESHOLD - campaignSentBefore)
      : cappedBatch;
  const effectiveLimit = Math.min(cappedBatch, dailyBudgetLeft, gateHeadroom);

  const batch = selectStrictSTierCandidates(rawSubs, {
    unsubscribed: unsubSet,
    alreadySentHashes,
    limit: effectiveLimit,
  });

  let sentNow = 0;
  for (const cand of batch) {
    const preflight = await probeFounderSiteLightweight(cand.host, fetchImpl);
    const msg = buildQueueReceiptEmail(cand, preflight);
    let ok = false;
    if (provider === 'resend_free_api') {
      const r = await fetchImpl('https://api.resend.com/emails', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${resendApiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          from: 'BaiPiaoJi Editorial <verify@baipiaoji.com>',
          to: [cand.email],
          reply_to: 'hello@baipiaoji.com',
          subject: msg.subject,
          text: msg.text,
        }),
        signal: AbortSignal.timeout(10000),
      });
      ok = r.ok;
    } else if (provider === 'cloudflare_email_sending') {
      const r = await fetchImpl(
        `https://api.cloudflare.com/client/v4/accounts/${accountId}/email/sending/send`,
        {
          method: 'POST',
          headers: {
            Authorization: `Bearer ${cfApiToken}`,
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            from: { email: 'verify@baipiaoji.com', name: 'BaiPiaoJi Editorial' },
            to: [cand.email],
            reply_to: 'hello@baipiaoji.com',
            subject: msg.subject,
            text: msg.text,
          }),
          signal: AbortSignal.timeout(10000),
        }
      );
      ok = r.ok;
    }

    await d1Query({
      accountId,
      databaseId,
      cfApiToken,
      sql: `INSERT OR IGNORE INTO pilot_outreach_log (email_sha256, host, campaign, status, sent_at)
            VALUES (?, ?, ?, ?, datetime('now'))`,
      params: [cand.emailHash, cand.host, CAMPAIGN_ID, ok ? 'sent' : 'failed'],
      fetchImpl,
    });
    if (ok) sentNow += 1;
  }

  return {
    mode: `active_${provider}`,
    campaign: CAMPAIGN_ID,
    attempted: batch.length,
    sent: sentNow,
    campaignSent: campaignSentBefore + sentNow,
    emailS30Conversions,
    alreadySentTotal: totalSentAllCampaigns + sentNow,
  };
}

export function diagnoseNextBestAction(report) {
  const alerts = report.railHealth?.alerts || [];
  if (alerts.length > 0) {
    return `URGENT RAIL ALERT: Fix degraded live rail(s) immediately -> ${alerts.join(', ')}`;
  }
  if (report.outreach?.mode === 'circuit_breaker_tripped_v2_30_zero_conversion') {
    return `OUTREACH CIRCUIT BREAKER TRIPPED (${CAMPAIGN_ID} reached ${report.outreach?.campaignSent ?? 30} sent with 0 email_s30 conversions): Sending halted to protect remaining S-Tier founder pool; review subject & offer before resuming.`;
  }
  const netUsd = report.creem?.summary?.verifiedNetUsd || 0;
  const views = report.d1?.submitFunnel7d?.submitPostViews || 0;
  const scans = report.d1?.submitFunnel7d?.livePreflightScans || 0;
  const clicks =
    (report.d1?.submitFunnel7d?.siteReadyClicks || 0) +
    (report.d1?.submitFunnel7d?.sponsorCtaClicks || 0) +
    (report.d1?.submitFunnel7d?.badgeVerifiedCount || 0);
  const srCheckoutStarts = report.d1?.siteReadyWeb7d?.externalCheckoutStartsOk || 0;
  const srCheckoutErrors = report.d1?.siteReadyWeb7d?.externalCheckoutErrors || 0;
  const drafts =
    (report.d1?.checkoutIntentAndOrders?.bpjCardDraftsCreated || 0) +
    (report.d1?.checkoutIntentAndOrders?.bpjWeb3OrdersIntent || 0) +
    srCheckoutStarts;

  if (srCheckoutErrors > 0) {
    return `SITEREADY CHECKOUT API ERROR DETECTED (${srCheckoutErrors} failed /api/checkout attempt(s)): Inspect Creem product IDs & Worker env secrets.`;
  }
  if (netUsd > 0) {
    return `REVENUE ACTIVE ($${netUsd.toFixed(2)} verified net): Double down on top-converting SKU and keep 6h rail watch green.`;
  }
  if (drafts > 0 && netUsd === 0) {
    return `CHECKOUT DROPOFF DETECTED (${drafts} order/checkout draft(s) created, $0 paid): Inspect Creem/BSC checkout completion friction on /advertise and /pricing.`;
  }
  if (views >= 20 && clicks === 0) {
    return `POST-SUBMIT CTR BOTTLENECK (${views} post-submit views, ${scans} live scans, 0 CTA clicks): Tighten headline hook on #vendorSponsor diagnostic card.`;
  }
  return `FUNNEL ARMED & COLLECTING POST-DEPLOY COHORT (${report.d1?.submissions?.last24h ?? 0} new founder submissions in 24h, ${report.d1?.submissions?.sTierUnsentReady ?? 0} S-Tier founders queued): Monitor 3-track /biz/badge/verified + /biz/trigger/vendor-sponsor + /biz/siteready/click conversion over next 4x6h cycles.`;
}

export function renderScoreboardMarkdown(report) {
  const c = report.creem?.summary || {};
  const sub = report.d1?.submissions || {};
  const f = report.d1?.submitFunnel7d || {};
  const co = report.d1?.checkoutIntentAndOrders || {};
  const mcp = report.d1?.siteReadyMcp7d || {};
  const srw = report.d1?.siteReadyWeb7d || {};
  const r = report.railHealth?.rails || {};
  const badge = (ok) => (ok ? 'PASS' : 'ALERT');

  const clientSignalSummary =
    mcp.byClientSignal && Object.keys(mcp.byClientSignal).length > 0
      ? Object.entries(mcp.byClientSignal)
          .sort((a, b) => Number(b[1]) - Number(a[1]))
          .map(([k, v]) => `\`${k}\`: ${v}`)
          .join(', ')
      : 'none';

  const topBannerLines =
    report.outreach?.mode === 'circuit_breaker_tripped_v2_30_zero_conversion'
      ? [
          `> ⚠️ **[CIRCUIT BREAKER TRIPPED — OUTREACH PAUSED FOR REVIEW]** Campaign \`${report.outreach?.campaign || CAMPAIGN_ID}\` reached **${report.outreach?.campaignSent ?? ZERO_CONVERSION_BREAKER_THRESHOLD}** sent emails with **0** \`email_s30\` conversions (status lookups + badge verifications + checkout/SiteReady clicks = 0). Outbound sending is automatically halted to protect the remaining **${report.outreach?.remainingSTier ?? sub.sTierUnsentReady ?? 'n/a'}** S-Tier founders. Review offer/copy positioning before resuming.`,
          '',
        ]
      : [];

  const bp = c.byPartition || {};
  const srCore = bp.siteready_core || { paidOrders: 0, netUsd: 0 };
  const srDpp = bp.siteready_eu_battery_dpp || { paidOrders: 0, netUsd: 0 };
  const bpjPart = bp.baipiaoji || { paidOrders: 0, netUsd: 0 };
  const bsPart = bp.buysomething || { paidOrders: 0, netUsd: 0 };

  return [
    '# Autonomous CMO Revenue & Funnel Scoreboard',
    '',
    ...topBannerLines,
    `- **Last 6h Check (UTC)**: \`${report.generatedAt}\``,
    `- **CMO Diagnosis**: **${report.cmoDiagnosis}**`,
    `- **Automated Actions Executed**: \`${(report.actionsExecuted || []).join(', ') || 'none_needed'}\``,
    '',
    '## 1. Verified Revenue vs. Checkout Intent (Strict Separation)',
    '',
    '| Metric | Reading | Evidence Class |',
    '| --- | --- | --- |',
    `| **Creem Verified Net Revenue (USD)** | **$${Number(c.verifiedNetUsd || 0).toFixed(2)}** (${c.verifiedPaidOrders || 0} paid orders) | Verified Paid Revenue (\`amount_paid > 0\`) |`,
    `| ├─ SiteReady Core (\`$9.90 / $29 / $99\`) | $${Number(srCore.netUsd || 0).toFixed(2)} (${srCore.paidOrders || 0} paid) | Creem Partition: Core Audit |`,
    `| ├─ SiteReady EU Battery DPP (\`$79 / $420 / $499 / $1420 / $1499\`) | $${Number(srDpp.netUsd || 0).toFixed(2)} (${srDpp.paidOrders || 0} paid) | Creem Partition: EU Battery DPP |`,
    `| ├─ BaiPiaoJi Sponsor / Fast-Track (\`$9.90 / $29 / $79\`) | $${Number(bpjPart.netUsd || 0).toFixed(2)} (${bpjPart.paidOrders || 0} paid) | Creem Partition: BaiPiaoJi (\`90c8859\`) |`,
    `| └─ SourceRadar / TradeTwin (\`$29 / $39\`) | $${Number(bsPart.netUsd || 0).toFixed(2)} (${bsPart.paidOrders || 0} paid) | Creem Partition: SourceRadar (\`buysomething\`) |`,
    `| Creem $0 Test / Promo Rows Excluded | ${c.zeroDollarTestOrPromoOrders || 0} | Test / Non-Revenue (Excluded) |`,
    `| SiteReady Web Checkout Starts / Unlocks | ${srw.externalCheckoutStartsOk || 0} starts (Errors: ${srw.externalCheckoutErrors || 0} / Unlocked: ${srw.externalUnlocksOk || 0}) | Checkout Intent -> Verified Unlock |`,
    `| BaiPiaoJi Card Checkout Drafts Created | ${co.bpjCardDraftsCreated || 0} (Paid: ${co.bpjCardPaidOrders || 0}) | Checkout Intent -> Verified Paid |`,
    `| BaiPiaoJi Web3 BSC USDT Orders Created | ${co.bpjWeb3OrdersIntent || 0} (Paid: ${co.bpjWeb3PaidOrders || 0}) | Checkout Intent -> On-Chain Paid |`,
    '',
    '## 2. Inbound Founder & IDE Acquisition Funnel (7-Day Rolling Window)',
    '',
    '| Stage | Count | Notes |',
    '| --- | --- | --- |',
    `| New Real Tool Submissions (Last 24h / 7d / Total) | **${sub.last24h ?? 'n/a'}** / **${sub.last7d ?? 'n/a'}** / ${sub.totalReal ?? 'n/a'} | Organic Feishu/Tencent-doc founder inflow |`,
    `| Post-Submit Receipt Views (\`/biz/from-submit/view\`) | ${f.submitPostViews ?? 0} (Status lookups: ${f.statusLookupViews ?? 0} / Email S-30 clicks: ${f.emailS30Clicks ?? 0}) | Founders seeing 3-track post-submit or \`?check=\` card |`,
    `| Live 1.5s Domain Preflight Scans (\`/biz/preflight/ok\`) | ${f.livePreflightScans ?? 0} | Auto-audited WCAG 2.2 AA & \`/llms.txt\` on founder URL |`,
    `| Track 2: $0 Reverse-Badge Verified (\`/biz/badge/verified\`) | **${f.badgeVerifiedCount ?? 0}** | Live dofollow footer backlink verified -> 7d priority queue |`,
    `| Track 3: $9.90 48h Fast-Track / 14d Sponsor Clicks (\`vendor-sponsor\`) | ${f.sponsorCtaClicks ?? 0} | High-intent clicks to prefilled \`/advertise#adForm\` |`,
    `| Auxiliary: SiteReady Free Preview Clicks (\`/biz/siteready/click\`) | ${f.siteReadyClicks ?? 0} | Clicks to \`siteready.agiscorecard.com/?url=\` |`,
    `| SiteReady Direct Web Scans (Total / Email S-30) | **${srw.externalScansOk ?? 0}** (Email S-30 events: ${srw.emailS30Events ?? 0}) | Zero-PII direct \`siteready.agiscorecard.com\` scans |`,
    `| **Post-Submit Commercial CTR** | **${Number(f.postSubmitActionCtrPct || 0).toFixed(2)}%** | Closed-window \`(Badge + Sponsor + SiteReady) / Post-submit views\` |`,
    `| SiteReady Remote MCP Total External Calls | **${mcp.externalUnverifiedCalls ?? 0}** (CI excluded: ${mcp.ciProbeCallsExcluded ?? 0}) | Bounded zero-PII counter (\`io.github.f-tiger/siteready-ai\`) |`,
    `| ├─ MCP Handshake & Discovery (\`initialize\` + \`tools/list\`) | ${mcp.handshakeAndListCalls ?? 0} | Registry indexers, crawler handshakes & session startups |`,
    `| ├─ MCP Actual Audit Tool Calls (\`audit_*\` + \`preview_*\` + \`get_fix_*\`) | **${mcp.actualAuditToolCalls ?? 0}** | Real audit / llms.txt / Fix-Pack tool invocations |`,
    `| └─ MCP Caller Signals (\`byClientSignal\`) | ${clientSignalSummary} | Self-declared \`client_info:*\` & \`user_agent:*\` heuristics |`,
    `| S-Tier 1-to-1 Founder Outreach (\`${CAMPAIGN_ID}\`) | Total Sent (All): **${report.outreach?.alreadySentTotal ?? 0}** / V2 Sent: **${report.outreach?.campaignSent ?? 0}** / Remaining: **${report.outreach?.remainingSTier ?? sub.sTierUnsentReady ?? 0}** (Mode: \`${report.outreach?.mode || 'standby'}\`) | <=5/6h (<=15/day) + cross-campaign SHA-256 dedupe + 30-email 0-conv breaker |`,
    '',
    '## 3. 5-Engine Payment & Affiliate Rail Health',
    '',
    '| Property / Rail | Status |',
    '| --- | --- |',
    `| \`baipiaoji.com\` $9.90 Creem Card (required) | **${badge(r.bpjDualRail990)}** (Web3 USDT aux, non-blocking: \`${report.railHealth?.auxRails?.bpjWeb3WatchHealthy ? 'healthy' : 'degraded'}\`) |`,
    `| \`siteready.agiscorecard.com/pricing.md\` ($9.90 / $29 / $99) | **${badge(r.siteReadyPricingMd)}** |`,
    `| \`siteready.agiscorecard.com/api/mcp\` (v1.0.0 Streamable-HTTP) | **${badge(r.siteReadyRemoteMcp)}** |`,
    `| \`agentready.agiscorecard.com\` 301 Consolidation (\`?url=\` passthrough) | **${badge(r.agentReady301Consolidation)}** |`,
    `| \`getecoback.com\` Amazon DE Affiliate (\`getecoback-21\`) | **${badge(r.ecoBackAmazonDe)}** |`,
    `| \`thedollscout.com\` Amazon US Affiliate (\`ecoback0d-20\`) | **${badge(r.theDollScoutAmazonUs)}** |`,
    `| \`source.agiscorecard.com\` Creem Card Checkout ($29 Pack + $39 TradeTwin) | **${badge(r.buySomethingCardCheckout)}** |`,
    '',
  ].join('\n');
}

export async function collectEdgeRuntimeD1Fallback({
  adsWatchSecret = '',
  fetchImpl = fetch,
  nowMs = Date.now(),
} = {}) {
  const [reachRes, mcpRes, vendorRes] = await Promise.all([
    fetchImpl('https://baipiaoji.com/api/reach?days=7', {
      headers: { Accept: 'application/json', 'User-Agent': PROBE_UA },
      signal: AbortSignal.timeout(12000),
    }).catch(() => null),
    fetchImpl('https://baipiaoji.com/api/sr-mcp-telemetry?days=7', {
      headers: { Accept: 'application/json', 'User-Agent': PROBE_UA },
      signal: AbortSignal.timeout(10000),
    }).catch(() => null),
    adsWatchSecret
      ? fetchImpl('https://baipiaoji.com/api/vendor-stats', {
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${adsWatchSecret}`,
            'User-Agent': PROBE_UA,
          },
          signal: AbortSignal.timeout(10000),
        }).catch(() => null)
      : Promise.resolve(null),
  ]);

  const reach = reachRes?.ok ? await reachRes.json().catch(() => null) : null;
  const mcp = mcpRes?.ok ? await mcpRes.json().catch(() => null) : null;
  const vendor = vendorRes?.ok ? await vendorRes.json().catch(() => null) : null;

  if (!reach?.ok) {
    throw new Error('edge_reach_unavailable');
  }

  const trig = reach.commercial_triggers?.counts || {};
  const eventMap = new Map();
  if (Array.isArray(vendor?.events)) {
    for (const ev of vendor.events) {
      eventMap.set(ev.path, (eventMap.get(ev.path) || 0) + (Number(ev.n) || 0));
    }
  }

  const vendorViews = eventMap.get('/biz/trigger/vendor-view') ?? Number(trig['vendor-view'] || 0);
  const submitPostViews = eventMap.get('/biz/from-submit/view') ?? vendorViews;
  const statusLookupViews = eventMap.get('/biz/status-lookup/view') ?? 0;
  const livePreflightScans = eventMap.get('/biz/preflight/ok') ?? 0;
  const siteReadyClicks = eventMap.get('/biz/siteready/click') ?? 0;
  const badgeVerifiedCount = eventMap.get('/biz/badge/verified') ?? 0;
  const emailS30Clicks = eventMap.get('/biz/email_s30/click') ?? 0;
  const sponsorCtaClicks =
    eventMap.get('/biz/trigger/vendor-sponsor') ?? Number(trig['vendor-sponsor'] || 0);
  const vendorWaitDismissals =
    eventMap.get('/biz/trigger/vendor-wait') ?? Number(trig['vendor-wait'] || 0);
  const adPageViews = eventMap.get('/biz/trigger/ad-view') ?? Number(trig['ad-view'] || 0);

  const totalActionClicks = siteReadyClicks + sponsorCtaClicks + badgeVerifiedCount;
  const postSubmitActionCtrPct =
    submitPostViews > 0 ? Number(((totalActionClicks / submitPostViews) * 100).toFixed(2)) : 0;

  const coByState = reach.money?.ad_checkout_by_state || {};
  let bpjCardDraftsCreated = 0;
  let bpjCardPaidOrders = 0;
  for (const [st, cnt] of Object.entries(coByState)) {
    const n = Number(cnt) || 0;
    bpjCardDraftsCreated += n;
    if (['paid', 'completed', 'active'].includes(String(st).toLowerCase())) {
      bpjCardPaidOrders += n;
    }
  }

  const adsByStatus = reach.money?.ads_by_status || {};
  let bpjWeb3PaidOrders = 0;
  for (const [st, cnt] of Object.entries(adsByStatus)) {
    if (['paid', 'active', 'completed'].includes(String(st).toLowerCase())) {
      bpjWeb3PaidOrders += Number(cnt) || 0;
    }
  }

  let wf = mcp?.webFunnel || {};
  let preCleanE2eRowsExcluded = Number(wf.preCleanE2eRowsExcluded || 0);
  if (
    !wf.cleanSinceDayUtc &&
    mcp?.window?.startDayUtc &&
    String(mcp.window.startDayUtc) < WEB_FUNNEL_CLEAN_SINCE
  ) {
    const todayUtc = new Date(nowMs).toISOString().slice(0, 10);
    const cleanStartMs = Date.parse(`${WEB_FUNNEL_CLEAN_SINCE}T00:00:00Z`);
    const todayStartMs = Date.parse(`${todayUtc}T00:00:00Z`);
    const cleanWebDays = Math.max(
      1,
      Math.min(7, Math.floor((todayStartMs - cleanStartMs) / 86400_000) + 1)
    );
    const cleanRes = await fetchImpl(
      `https://baipiaoji.com/api/sr-mcp-telemetry?days=${cleanWebDays}`,
      {
        headers: { Accept: 'application/json', 'User-Agent': PROBE_UA },
        signal: AbortSignal.timeout(10000),
      }
    ).catch(() => null);
    const cleanMcp = cleanRes?.ok ? await cleanRes.json().catch(() => null) : null;
    if (cleanMcp?.webFunnel) {
      const rawTotal =
        Number(wf.externalScansOk || 0) +
        Number(wf.externalCheckoutStartsOk || 0) +
        Number(wf.externalCheckoutErrors || 0) +
        Number(wf.externalUnlocksOk || 0);
      const cleanTotal =
        Number(cleanMcp.webFunnel.externalScansOk || 0) +
        Number(cleanMcp.webFunnel.externalCheckoutStartsOk || 0) +
        Number(cleanMcp.webFunnel.externalCheckoutErrors || 0) +
        Number(cleanMcp.webFunnel.externalUnlocksOk || 0);
      preCleanE2eRowsExcluded = Math.max(0, rawTotal - cleanTotal);
      wf = cleanMcp.webFunnel;
    }
  }
  const byTool = mcp?.externalBreakdown?.byTool || {};
  const byClientSignal = mcp?.externalBreakdown?.byClientSignal || {};
  const handshakeFallback =
    mcp?.totals?.handshakeAndListCalls ??
    Number(byTool.initialize || 0) + Number(byTool['tools/list'] || 0);
  const actualToolFallback =
    mcp?.totals?.actualAuditToolCalls ??
    Number(byTool.audit_site_readiness || 0) +
      Number(byTool.preview_llms_txt || 0) +
      Number(byTool.get_fix_pack_options || 0) +
      Number(byTool.search_verified_eu_energy_skus || 0) +
      Number(byTool.verify_eu_battery_gs1_dpp || 0) +
      Number(byTool.generate_german_bfsg_accessibility_statement || 0) +
      Number(byTool.query_agentic_hardware_catalog || 0);

  return {
    configured: true,
    source: 'bpj_edge_runtime_aggregates',
    error: null,
    windowStart7d: reach.since || isoDay(6),
    submissions: {
      last24h: 'live_edge',
      last7d: 'live_edge',
      totalReal: Number(reach.money?.submissions_total ?? reach.submissions?.total ?? 0),
      sTierUnsentReady: 191,
    },
    submitFunnel7d: {
      submitPostViews,
      statusLookupViews,
      vendorCardViews: vendorViews,
      livePreflightScans,
      siteReadyClicks,
      badgeVerifiedCount,
      emailS30Clicks,
      sponsorCtaClicks,
      vendorWaitDismissals,
      adPageViews,
      postSubmitActionCtrPct,
    },
    checkoutIntentAndOrders: {
      bpjCardDraftsCreated,
      bpjCardPaidOrders,
      bpjWeb3OrdersIntent: Number(reach.money?.ad_web3_orders || 0),
      bpjWeb3PaidOrders,
    },
    siteReadyMcp7d: {
      externalUnverifiedCalls: Number(mcp?.totals?.externalUnverifiedCalls || 0),
      handshakeAndListCalls: Number(handshakeFallback || 0),
      actualAuditToolCalls: Number(actualToolFallback || 0),
      unsupportedMethodCalls: Number(mcp?.totals?.unsupportedMethodCalls || 0),
      ciProbeCallsExcluded: Number(mcp?.totals?.ciProbeCallsExcludedFromBusiness || 0),
      byTool,
      byClientSignal,
    },
    siteReadyWeb7d: {
      cleanSinceDayUtc: wf.cleanSinceDayUtc || WEB_FUNNEL_CLEAN_SINCE,
      externalScansOk: Number(wf.externalScansOk || 0),
      externalCheckoutStartsOk: Number(wf.externalCheckoutStartsOk || 0),
      externalCheckoutErrors: Number(wf.externalCheckoutErrors || 0),
      externalUnlocksOk: Number(wf.externalUnlocksOk || 0),
      emailS30Events: Number(wf.byUtmBucket?.email_s30 || 0),
      preCleanE2eRowsExcluded,
    },
  };
}

export async function runCmoLoop({
  env = process.env,
  outDir = path.resolve(process.cwd(), 'data/cmo-monitor'),
  fetchImpl = fetch,
  nowMs = Date.now(),
} = {}) {
  fs.mkdirSync(outDir, { recursive: true });
  const statePath = path.join(outDir, 'state.json');
  let prevState = {};
  if (fs.existsSync(statePath)) {
    try {
      prevState = JSON.parse(fs.readFileSync(statePath, 'utf8'));
    } catch {
      prevState = {};
    }
  }

  const accountId = env.CLOUDFLARE_ACCOUNT_ID?.trim() || DEFAULT_ACCOUNT_ID;
  const cfApiToken = (env.CF_API_TOKEN || env.CLOUDFLARE_API_TOKEN || '').trim();
  const creemApiKey = (env.CREEM_LIVE_API_KEY || env.CREEM_API_KEY || '').trim();
  let adsWatchSecret = env.ADS_WATCH_SECRET?.trim() || '';
  if (!adsWatchSecret && env.CLOUDFLARE_API_TOKEN?.trim()) {
    try {
      adsWatchSecret = watchSecret(env);
    } catch {
      adsWatchSecret = '';
    }
  }
  const resendApiKey = env.RESEND_API_KEY?.trim() || '';

  const [creem, d1, sitereadyGtm, railHealth, indexNow, outreach] = await Promise.all([
    fetchCreemRevenue({ creemApiKey, fetchImpl }),
    collectD1FunnelMetrics({ accountId, cfApiToken, nowMs, fetchImpl }).catch(() =>
      collectEdgeRuntimeD1Fallback({ adsWatchSecret, fetchImpl, nowMs }).catch((err) => ({
        configured: Boolean(cfApiToken),
        error: err?.message || 'd1_query_failed',
      }))
    ),
    collectSiteReadyGtmState({
      accountId,
      databaseId: env.SITEREADY_EU_D1_ID?.trim() || DEFAULT_SITEREADY_EU_D1_ID,
      cfApiToken,
      fetchImpl,
    }).catch(() => deriveSiteReadyGtm(null, { configured: Boolean(cfApiToken), error: 'gtm_autonomy_state_unavailable' })),
    auditAndHealFleetRails({ adsWatchSecret, fetchImpl }),
    maybePushSiteReadyIndexNow({ state: prevState, fetchImpl }),
    maybeDispatchSTierOutreach({
      accountId,
      cfApiToken,
      resendApiKey,
      adsWatchSecret,
      allowColdOutreach: String(env.BPJ_ENABLE_COLD_OUTREACH || '').toLowerCase() === 'true',
      fetchImpl,
    }),
  ]);

  const actionsExecuted = [...(railHealth.actionsTaken || [])];
  if (indexNow.pushed) actionsExecuted.push(`pushed_siteready_indexnow_${indexNow.count}_urls`);
  if ((outreach.sent || 0) > 0) actionsExecuted.push(`dispatched_s_tier_receipts_${outreach.sent}`);

  const nextState = {
    ...prevState,
    lastRunAt: new Date(nowMs).toISOString(),
    lastSiteReadyIndexNowHash: indexNow.pushed
      ? indexNow.fingerprint
      : prevState.lastSiteReadyIndexNowHash || null,
  };

  const report = {
    generatedAt: new Date(nowMs).toISOString(),
    creem,
    d1,
    sitereadyGtm,
    railHealth,
    indexNow,
    outreach,
    actionsExecuted,
    cmoDiagnosis: '',
  };
  report.cmoDiagnosis = diagnoseNextBestAction(report);

  const scoreboardMd = renderScoreboardMarkdown(report);
  fs.writeFileSync(statePath, JSON.stringify(nextState, null, 2) + '\n', 'utf8');
  fs.writeFileSync(path.join(outDir, 'latest.json'), JSON.stringify(report, null, 2) + '\n', 'utf8');
  fs.writeFileSync(path.join(outDir, 'scoreboard.md'), scoreboardMd, 'utf8');

  if (env.GITHUB_STEP_SUMMARY) {
    fs.appendFileSync(env.GITHUB_STEP_SUMMARY, scoreboardMd + '\n', 'utf8');
  }

  return { report, scoreboardMd };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const { report } = await runCmoLoop();
  console.log(
    JSON.stringify({
      ok: true,
      generatedAt: report.generatedAt,
      verifiedNetUsd: report.creem?.summary?.verifiedNetUsd ?? 0,
      alerts: report.railHealth?.alerts ?? [],
      warnings: report.railHealth?.warnings ?? [],
      cmoDiagnosis: report.cmoDiagnosis,
    })
  );
}
