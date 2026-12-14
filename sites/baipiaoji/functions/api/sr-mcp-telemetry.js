// Bounded, zero-PII D1 aggregate counter & 7-day reporting window for SiteReady AI remote MCP
// (AGENTS.md 2026-11-27 fleet MCP observability requirement).
// Rejects any non-enum string so customer inputs, URLs, IPs, or identities can never enter D1.

import { createReachCache } from '../../lib/reach-cache.js';

export const MEASUREMENT_STARTED_ON = '2026-12-08';
export const WEB_FUNNEL_CLEAN_SINCE = '2026-12-12';
export const SR_MCP_CACHE_VERSION = 'v3';
export const SR_MCP_CACHE_TTL = 1800;

export const HANDSHAKE_AND_LIST_TOOLS = new Set(['initialize', 'tools/list']);
export const ACTUAL_AUDIT_TOOLS = new Set([
  'audit_site_readiness',
  'preview_llms_txt',
  'get_fix_pack_options',
  'search_verified_eu_energy_skus',
  'verify_eu_battery_gs1_dpp',
  'generate_german_bfsg_accessibility_statement',
  'query_agentic_hardware_catalog',
]);

export const ALLOWED_TOOLS = new Set([
  ...HANDSHAKE_AND_LIST_TOOLS,
  ...ACTUAL_AUDIT_TOOLS,
  'unsupported_method',
]);

export const ALLOWED_OUTCOMES = new Set([
  'ok',
  'invalid_input',
  'ssrf_blocked',
  'upstream_error',
  'method_not_found',
]);

export const ALLOWED_TRAFFIC_CLASSES = new Set([
  'ci_probe',
  'external_unverified',
]);

const CLIENT_FAMILIES = [
  'chatgpt',
  'claude',
  'cursor',
  'vscode',
  'copilot',
  'gemini',
  'windsurf',
  'codex',
  'cline',
  'zed',
  'mcp_sdk',
];
export const ALLOWED_CLIENT_SIGNALS = new Set([
  'unknown',
  'user_agent:node_runtime',
  'user_agent:python_runtime',
  'user_agent:browser_runtime',
  ...CLIENT_FAMILIES.flatMap((f) => [`client_info:${f}`, `user_agent:${f}`]),
]);

export const ALLOWED_WEB_STAGES = new Set([
  'audit_preview',
  'checkout_start',
  'unlock_verify',
]);

export const ALLOWED_WEB_TIERS = new Set(['none', 'starter', 'pro', 'agency']);

export const ALLOWED_WEB_UTM_BUCKETS = new Set([
  'email_s30',
  'bpj_submit',
  'bpj_status',
  'mcp_ide',
  'organic_other',
]);

export const ALLOWED_WEB_OUTCOMES = new Set(['ok', 'client_error', 'upstream_error']);

const CREATE_TABLE_SQL = `
CREATE TABLE IF NOT EXISTS sr_mcp_telemetry (
  day TEXT NOT NULL,
  tool TEXT NOT NULL,
  outcome TEXT NOT NULL,
  traffic_class TEXT NOT NULL,
  client_signal TEXT NOT NULL,
  calls INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, tool, outcome, traffic_class, client_signal)
)`;

const CREATE_WEB_TABLE_SQL = `
CREATE TABLE IF NOT EXISTS sr_web_telemetry (
  day TEXT NOT NULL,
  stage TEXT NOT NULL,
  tier TEXT NOT NULL,
  utm_bucket TEXT NOT NULL,
  outcome TEXT NOT NULL,
  traffic_class TEXT NOT NULL,
  calls INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, stage, tier, utm_bucket, outcome, traffic_class)
)`;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
    },
  });

export function isExcludedByPrivacyOrQa(request) {
  const dnt = (request.headers.get('dnt') || '').trim();
  const gpc = (request.headers.get('sec-gpc') || '').trim();
  const qaHdr = (request.headers.get('x-qa-skip-telemetry') || '').trim();
  if (dnt === '1' || gpc === '1' || qaHdr === '1') return true;
  try {
    const u = new URL(request.url);
    return ['qa', '__qa', 'dnt'].some((k) => u.searchParams.has(k));
  } catch {
    return false;
  }
}

function isoDayOffset(daysAgo = 0) {
  const d = new Date(Date.now() - daysAgo * 86400_000);
  return d.toISOString().slice(0, 10);
}

let tablesEnsured = false;

export function resetSrMcpTablesEnsuredForTests() {
  tablesEnsured = false;
}

export async function ensureSrMcpTable(db) {
  if (tablesEnsured) return;
  await db.prepare(CREATE_TABLE_SQL).run();
  await db.prepare(CREATE_WEB_TABLE_SQL).run();
  tablesEnsured = true;
}

async function withEnsuredTables(db, work) {
  await ensureSrMcpTable(db);
  try {
    return await work();
  } catch (err) {
    if (!/no such table/i.test(String(err && err.message))) throw err;
    tablesEnsured = false;
    await ensureSrMcpTable(db);
    return await work();
  }
}

const srMcpGetCache = createReachCache({
  cachePath: `/__bpj-cache/sr-mcp-telemetry/${SR_MCP_CACHE_VERSION}`,
  ttl: SR_MCP_CACHE_TTL,
  headerName: 'x-bpj-sr-mcp-cache',
});

export async function onRequestPost({ request, env }) {
  if (isExcludedByPrivacyOrQa(request)) {
    return json({ ok: true, recorded: false, reason: 'privacy_or_qa_exclusion' }, 200);
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ ok: false, code: 'bad_json' }, 400);
  }

  if (!body || typeof body !== 'object' || Array.isArray(body)) {
    return json({ ok: false, code: 'bad_payload' }, 400);
  }

  if (body.surface === 'web_funnel') {
    const allowedWebKeys = new Set([
      'surface',
      'stage',
      'tier',
      'utmBucket',
      'outcome',
      'trafficClass',
    ]);
    for (const key of Object.keys(body)) {
      if (!allowedWebKeys.has(key)) {
        return json({ ok: false, code: 'unexpected_field' }, 400);
      }
    }
    const stage = String(body.stage || '');
    const tier = String(body.tier || 'none');
    const utmBucket = String(body.utmBucket || 'organic_other');
    const outcome = String(body.outcome || '');
    const trafficClass = String(body.trafficClass || '');
    if (
      !ALLOWED_WEB_STAGES.has(stage) ||
      !ALLOWED_WEB_TIERS.has(tier) ||
      !ALLOWED_WEB_UTM_BUCKETS.has(utmBucket) ||
      !ALLOWED_WEB_OUTCOMES.has(outcome) ||
      !ALLOWED_TRAFFIC_CLASSES.has(trafficClass)
    ) {
      return json({ ok: false, code: 'enum_violation' }, 400);
    }
    if (!env?.HITS) {
      return json({ ok: false, code: 'no_db' }, 503);
    }
    try {
      const today = isoDayOffset(0);
      await withEnsuredTables(env.HITS, () =>
        env.HITS
          .prepare(
            `INSERT INTO sr_web_telemetry (day, stage, tier, utm_bucket, outcome, traffic_class, calls)
             VALUES (?, ?, ?, ?, ?, ?, 1)
             ON CONFLICT(day, stage, tier, utm_bucket, outcome, traffic_class)
             DO UPDATE SET calls = calls + 1`
          )
          .bind(today, stage, tier, utmBucket, outcome, trafficClass)
          .run()
      );
      return json({ ok: true, recorded: true, surface: 'web_funnel', day: today }, 200);
    } catch {
      return json({ ok: false, code: 'db_error' }, 500);
    }
  }

  const allowedKeys = new Set(['tool', 'outcome', 'trafficClass', 'clientSignal', 'authPrincipal']);
  for (const key of Object.keys(body)) {
    if (!allowedKeys.has(key)) {
      return json({ ok: false, code: 'unexpected_field' }, 400);
    }
  }

  const tool = String(body.tool || '');
  const outcome = String(body.outcome || '');
  const trafficClass = String(body.trafficClass || '');
  const clientSignal = String(body.clientSignal || '');

  if (
    !ALLOWED_TOOLS.has(tool) ||
    !ALLOWED_OUTCOMES.has(outcome) ||
    !ALLOWED_TRAFFIC_CLASSES.has(trafficClass) ||
    !ALLOWED_CLIENT_SIGNALS.has(clientSignal)
  ) {
    return json({ ok: false, code: 'enum_violation' }, 400);
  }

  if (!env?.HITS) {
    return json({ ok: false, code: 'no_db' }, 503);
  }

  try {
    const today = isoDayOffset(0);
    await withEnsuredTables(env.HITS, () =>
      env.HITS
        .prepare(
          `INSERT INTO sr_mcp_telemetry (day, tool, outcome, traffic_class, client_signal, calls)
           VALUES (?, ?, ?, ?, ?, 1)
           ON CONFLICT(day, tool, outcome, traffic_class, client_signal)
           DO UPDATE SET calls = calls + 1`
        )
        .bind(today, tool, outcome, trafficClass, clientSignal)
        .run()
    );

    return json({ ok: true, recorded: true, day: today }, 200);
  } catch {
    return json({ ok: false, code: 'db_error' }, 500);
  }
}

export async function onRequestGet(ctx) {
  const { request, env } = ctx;
  const reqUrl = new URL(request.url);
  const days = Math.max(1, Math.min(30, Number(reqUrl.searchParams.get('days')) || 7));

  if (!env?.HITS) {
    return json({ ok: false, code: 'no_db' }, 503);
  }

  return srMcpGetCache(ctx, days, async () => {
    const generated = new Date().toISOString();
    const windowEnd = isoDayOffset(0);
    const windowStart = isoDayOffset(days - 1);

    try {
      const [rows, webRows] = await withEnsuredTables(env.HITS, () =>
        Promise.all([
          env.HITS
            .prepare(
              `SELECT day, tool, outcome, traffic_class, client_signal, calls
               FROM sr_mcp_telemetry
               WHERE day >= ? AND day <= ?
               ORDER BY day DESC, calls DESC`
            )
            .bind(windowStart, windowEnd)
            .all()
            .then((r) => (r && r.results) || []),
          env.HITS
            .prepare(
              `SELECT day, stage, tier, utm_bucket, outcome, traffic_class, calls
               FROM sr_web_telemetry
               WHERE day >= ? AND day <= ?
               ORDER BY day DESC, calls DESC`
            )
            .bind(windowStart, windowEnd)
            .all()
            .then((r) => (r && r.results) || []),
        ])
      );

      let externalUnverifiedCalls = 0;
      let handshakeAndListCalls = 0;
      let actualAuditToolCalls = 0;
      let unsupportedMethodCalls = 0;
      let ciProbeCalls = 0;
      const byToolExternal = {};
      const byClientSignalExternal = {};
      const byOutcomeExternal = {};

      for (const r of rows) {
        const n = Number(r.calls) || 0;
        if (r.traffic_class === 'ci_probe') {
          ciProbeCalls += n;
        } else {
          externalUnverifiedCalls += n;
          if (HANDSHAKE_AND_LIST_TOOLS.has(r.tool)) {
            handshakeAndListCalls += n;
          } else if (ACTUAL_AUDIT_TOOLS.has(r.tool)) {
            actualAuditToolCalls += n;
          } else {
            unsupportedMethodCalls += n;
          }
          byToolExternal[r.tool] = (byToolExternal[r.tool] || 0) + n;
          byClientSignalExternal[r.client_signal] =
            (byClientSignalExternal[r.client_signal] || 0) + n;
          byOutcomeExternal[r.outcome] = (byOutcomeExternal[r.outcome] || 0) + n;
        }
      }

      const webFunnel = {
        cleanSinceDayUtc: WEB_FUNNEL_CLEAN_SINCE,
        externalScansOk: 0,
        externalCheckoutStartsOk: 0,
        externalCheckoutErrors: 0,
        externalUnlocksOk: 0,
        ciProbeExcluded: 0,
        preCleanE2eRowsExcluded: 0,
        byTierCheckoutStart: {},
        byUtmBucket: {},
      };

      for (const wr of webRows) {
        const n = Number(wr.calls) || 0;
        if (wr.traffic_class === 'ci_probe') {
          webFunnel.ciProbeExcluded += n;
          continue;
        }
        if (String(wr.day || '') < WEB_FUNNEL_CLEAN_SINCE) {
          webFunnel.preCleanE2eRowsExcluded += n;
          continue;
        }
        webFunnel.byUtmBucket[wr.utm_bucket] = (webFunnel.byUtmBucket[wr.utm_bucket] || 0) + n;
        if (wr.stage === 'audit_preview' && wr.outcome === 'ok') {
          webFunnel.externalScansOk += n;
        } else if (wr.stage === 'checkout_start') {
          if (wr.outcome === 'ok') {
            webFunnel.externalCheckoutStartsOk += n;
            webFunnel.byTierCheckoutStart[wr.tier] =
              (webFunnel.byTierCheckoutStart[wr.tier] || 0) + n;
          } else {
            webFunnel.externalCheckoutErrors += n;
          }
        } else if (wr.stage === 'unlock_verify' && wr.outcome === 'ok') {
          webFunnel.externalUnlocksOk += n;
        }
      }

      return json({
        ok: true,
        generated,
        server: 'io.github.f-tiger/siteready-ai',
        measurementStartedOn: MEASUREMENT_STARTED_ON,
        window: {
          days,
          startDayUtc: windowStart,
          endDayUtc: windowEnd,
        },
        authModel: 'public_unauthenticated',
        authenticatedPrincipals: 0,
        totals: {
          externalUnverifiedCalls,
          handshakeAndListCalls,
          actualAuditToolCalls,
          unsupportedMethodCalls,
          ciProbeCallsExcludedFromBusiness: ciProbeCalls,
        },
        externalBreakdown: {
          handshakeAndListCalls,
          actualAuditToolCalls,
          unsupportedMethodCalls,
          byTool: byToolExternal,
          byOutcome: byOutcomeExternal,
          byClientSignal: byClientSignalExternal,
        },
        webFunnel,
        disclosures: {
          signalAttribution:
            'client_info:* is self-declared MCP initialize metadata and user_agent:* is a User-Agent heuristic; neither proves verified users or referring websites.',
          privacyExclusions:
            'Requests with DNT: 1, Sec-GPC: 1, X-QA-Skip-Telemetry: 1, or ?qa=1 / ?__qa=1 are excluded prior to storage. Audited URLs, IPs, and headers are never stored.',
          unsupportedRoutes: [
            'DELETE /api/mcp (stateless JSON-RPC mode)',
            'GET /api/mcp SSE stream (use POST /api/mcp JSON-RPC 2.0)',
          ],
          historicalGap:
            'Server-side bounded counter collection started on 2026-12-08; earlier local stdio @siteready/mcp-server runs were unmeasured server-side.',
          webFunnelHistoricalGap:
            'Web funnel rows dated before 2026-12-12 were contaminated by local/CI mock-Creem E2E runs (17x 1:2:1 scan/checkout/unlock prior to siteready-ai commit 71cc05c) and are excluded from business funnel counts.',
        },
      });
    } catch {
      return json({ ok: false, code: 'db_error' }, 500);
    }
  });
}
