import { isMcpValueProbe } from '../../lib/mcp-value-events.mjs';

export const MEASUREMENT_STARTED_ON = '2026-12-22';

export const MCP_OBS_SCHEMA_SQL = `CREATE TABLE IF NOT EXISTS bpj_mcp_obs_daily (
  day TEXT NOT NULL,
  tool TEXT NOT NULL,
  outcome TEXT NOT NULL,
  caller_class TEXT NOT NULL,
  client_signal TEXT NOT NULL,
  arg_shape TEXT NOT NULL,
  calls INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, tool, outcome, caller_class, client_signal, arg_shape)
) WITHOUT ROWID`;

const EXCLUDED_QUERY_PARAMS = ['qa', '__qa', 'ci', '__ci', '__probe', 'ci_audit', 'dnt', 'demo'];

const CI_UA_PAT =
  /bpj-ci-selfcheck|bpj-ci-selftest|deploy-selfcheck-bot|deploy-smoke-bot|agi-site-mcp-registration|FleetAnalyticsProbe|fleet[-_]?analytics[-_]?probe|crawlprobe|github-actions/i;

const OPERATOR_UA_PAT =
  /^(?:curl|wget|httpie|python-requests|python-httpx|python|node|undici|go-http-client|libwww|okhttp|postmanruntime)\b/i;

const KNOWN_MONITOR_PAT =
  /(?:SentinelOracle|histor|mcpbeat|rokmcp-collector|ainet-probe|alalanet-prober|protogrid-probe|EveryMCP-Probe|MCPWatch|mcpcost|mcptry\.com)/i;

const INDEXER_UA_PAT = /collector|audit|census|verifier|index|probe|crawler|spider|bot\b|bot\/|mcp\/\d/i;

const ALLOWED_OUTCOMES = new Set(['ok', 'invalid_input', 'unknown_tool', 'service_error']);
const ALLOWED_LIFECYCLE_TOOLS = new Set([
  'initialize',
  'server/discover',
  'tools/list',
  'resources/read',
  'prompts/get',
  'unknown_tool',
]);

const CLIENT_FAMILIES = [
  ['chatgpt', /chatgpt|openai/i],
  ['claude', /claude|anthropic/i],
  ['cursor', /cursor/i],
  ['vscode', /vscode|visual\s*studio\s*code/i],
  ['copilot', /copilot/i],
  ['gemini', /gemini|antigravity/i],
  ['windsurf', /windsurf|codeium/i],
  ['codex', /codex/i],
  ['cline', /cline|roo-?code/i],
  ['zed', /\bzed\b/i],
  ['mcp_sdk', /modelcontextprotocol|mcp[-_]?sdk|fastmcp|mcp-inspector/i],
];

const CONSONANTS = 'bcdfghjklmnpqrstvwxyz23456789';

function fnv1aConsonants(input) {
  let h = 0x811c9dc5;
  for (let i = 0; i < input.length; i++) {
    h ^= input.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  let out = '';
  for (let i = 0; i < 6; i++) {
    out += CONSONANTS[h % CONSONANTS.length];
    h = Math.floor(h / CONSONANTS.length);
  }
  return out;
}

export function isExcludedFromMcpObs(request) {
  if (!request) return true;
  if (isMcpValueProbe(request)) return true;
  if (request.headers.get('dnt') === '1') return true;
  if (request.headers.get('sec-gpc') === '1') return true;
  if (request.headers.get('x-qa-skip-telemetry') === '1') return true;
  if (request.headers.has('x-probe')) return true;
  try {
    const u = new URL(request.url);
    for (const k of EXCLUDED_QUERY_PARAMS) {
      if (u.searchParams.has(k)) return true;
    }
  } catch {
    return true;
  }
  return false;
}

export function classifyCallerClass(request) {
  const ua = (request?.headers?.get('user-agent') || '').trim();
  if (CI_UA_PAT.test(ua)) return 'ci';
  if (!ua || OPERATOR_UA_PAT.test(ua)) return 'operator';
  if (request?.cf?.botManagement?.verifiedBot === true || KNOWN_MONITOR_PAT.test(ua) || INDEXER_UA_PAT.test(ua)) {
    return 'indexer';
  }
  return 'other';
}

function matchFamily(raw) {
  const text = String(raw || '').trim();
  if (!text) return null;
  for (const [family, pat] of CLIENT_FAMILIES) {
    if (pat.test(text)) return family;
  }
  return null;
}

export function classifyClientSignal(request, msg) {
  const params = msg && typeof msg.params === 'object' && msg.params ? msg.params : null;
  const metaClient = params?._meta?.['io.modelcontextprotocol/clientInfo'];
  const selfInfo = params?.clientInfo || metaClient;
  const declaredName =
    typeof selfInfo === 'object' && selfInfo && typeof selfInfo.name === 'string'
      ? selfInfo.name
      : '';
  if (declaredName) {
    const fam = matchFamily(declaredName);
    if (fam) return `client_info:${fam}`;
  }
  const ua = (request?.headers?.get('user-agent') || '').trim();
  if (ua) {
    const fam = matchFamily(ua);
    if (fam) return `user_agent:${fam}`;
    if (/^(?:node|undici)\b/i.test(ua)) return 'user_agent:node_runtime';
    if (/^python/i.test(ua)) return 'user_agent:python_runtime';
    if (/mozilla\/5\.0/i.test(ua)) return 'user_agent:browser_runtime';
  }
  return 'unknown';
}

export function computeArgShape(toolName, args, toolsByName) {
  const schema = toolsByName?.get(toolName)?.inputSchema?.properties;
  if (!schema || !args || typeof args !== 'object' || Array.isArray(args)) return 'z';
  const allowedKeys = Object.keys(schema);
  const presentKeys = allowedKeys
    .filter((k) => Object.prototype.hasOwnProperty.call(args, k) && args[k] !== undefined && args[k] !== null && args[k] !== '')
    .sort();
  if (!presentKeys.length) return 'z';
  return 's:' + fnv1aConsonants(`${toolName}:${presentKeys.join(',')}`);
}

const prunedOnDay = new WeakMap();

async function ensureAndPrune(db, todayIso) {
  await db.prepare(MCP_OBS_SCHEMA_SQL).run();
  if (prunedOnDay.get(db) !== todayIso) {
    prunedOnDay.set(db, todayIso);
    const cutoffDate = new Date(todayIso + 'T00:00:00.000Z');
    cutoffDate.setUTCDate(cutoffDate.getUTCDate() - 35);
    const cutoff = cutoffDate.toISOString().slice(0, 10);
    await db.prepare('DELETE FROM bpj_mcp_obs_daily WHERE day < ?').bind(cutoff).run();
  }
}

export async function recordMcpObsRow(db, { day, tool, outcome, callerClass, clientSignal, argShape }) {
  if (!db) return false;
  await ensureAndPrune(db, day);
  await db
    .prepare(
      `INSERT INTO bpj_mcp_obs_daily (day, tool, outcome, caller_class, client_signal, arg_shape, calls)
       VALUES (?, ?, ?, ?, ?, ?, 1)
       ON CONFLICT (day, tool, outcome, caller_class, client_signal, arg_shape)
       DO UPDATE SET calls = calls + 1`
    )
    .bind(day, tool, outcome, callerClass, clientSignal, argShape)
    .run();
  return true;
}

export function recordDirectoryMcpObservability(ctx, { msg, tool, outcome = 'ok', args = null, toolsByName = null, now = new Date() }) {
  try {
    const request = ctx?.request;
    const db = ctx?.env?.HITS;
    if (!db || !request || isExcludedFromMcpObs(request)) return;
    const safeTool =
      toolsByName?.has(tool) || ALLOWED_LIFECYCLE_TOOLS.has(tool) ? tool : 'unknown_tool';
    const safeOutcome = ALLOWED_OUTCOMES.has(outcome) ? outcome : 'service_error';
    const callerClass = classifyCallerClass(request);
    const clientSignal = classifyClientSignal(request, msg);
    const argShape = toolsByName?.has(safeTool) ? computeArgShape(safeTool, args, toolsByName) : 'z';
    const day = now.toISOString().slice(0, 10);
    const p = recordMcpObsRow(db, {
      day,
      tool: safeTool,
      outcome: safeOutcome,
      callerClass,
      clientSignal,
      argShape,
    }).catch(() => {});
    if (typeof ctx.waitUntil === 'function') ctx.waitUntil(p);
  } catch {
    // Fail-silent: telemetry must never break JSON-RPC responses.
  }
}

function signalClassOf(signal) {
  if (typeof signal === 'string' && signal.startsWith('client_info:')) return 'self_declared_client';
  if (typeof signal === 'string' && signal.startsWith('user_agent:')) return 'ua_heuristic';
  return 'unknown';
}

export function buildUsagePayload(rows, { days = 28, now = new Date() } = {}) {
  const clampedDays = Math.max(1, Math.min(30, parseInt(String(days), 10) || 28));
  const generated = now.toISOString();
  const endExclusive = generated.slice(0, 10);
  const startDate = new Date(endExclusive + 'T00:00:00.000Z');
  startDate.setUTCDate(startDate.getUTCDate() - clampedDays);
  const start = startDate.toISOString().slice(0, 10);

  const byTool = Object.create(null);
  const byOutcome = Object.create(null);
  const byCallerClass = Object.assign(Object.create(null), {
    ci: 0,
    operator: 0,
    indexer: 0,
    other: 0,
  });
  const byClientSignal = Object.create(null);
  const callerSignalClasses = Object.assign(Object.create(null), {
    authenticated_principal: 0,
    self_declared_client: 0,
    ua_heuristic: 0,
    unknown: 0,
  });

  let totalCalls = 0;
  let withArgs = 0;
  const cohorts = new Map();

  for (const r of rows || []) {
    const n = Number(r.calls || 0) | 0;
    if (n <= 0) continue;
    const tool = String(r.tool || 'unknown_tool');
    const outcome = String(r.outcome || 'ok');
    const cc = Object.prototype.hasOwnProperty.call(byCallerClass, r.caller_class)
      ? r.caller_class
      : 'other';
    const sig = String(r.client_signal || 'unknown');
    const shape = String(r.arg_shape || 'z');
    const hasArgs = shape.startsWith('s:');

    totalCalls += n;
    if (hasArgs) withArgs += n;
    byTool[tool] = (Object.prototype.hasOwnProperty.call(byTool, tool) ? byTool[tool] : 0) + n;
    byOutcome[outcome] = (Object.prototype.hasOwnProperty.call(byOutcome, outcome) ? byOutcome[outcome] : 0) + n;
    byCallerClass[cc] += n;
    byClientSignal[sig] = (Object.prototype.hasOwnProperty.call(byClientSignal, sig) ? byClientSignal[sig] : 0) + n;
    callerSignalClasses[signalClassOf(sig)] += n;

    if (cc === 'other') {
      let c = cohorts.get(sig);
      if (!c) {
        c = { calls: 0, argCalls: 0, days: new Set(), shapes: new Set() };
        cohorts.set(sig, c);
      }
      c.calls += n;
      if (hasArgs) {
        c.argCalls += n;
        if (r.day) c.days.add(String(r.day));
        c.shapes.add(shape);
      }
    }
  }

  let demandCallers = 0;
  let best = { calls: 0, days: 0, shapes: 0 };
  for (const c of cohorts.values()) {
    const dayCount = c.days.size;
    const shapeCount = c.shapes.size;
    if (c.argCalls >= 10 && dayCount >= 5 && shapeCount * 4 >= c.argCalls) {
      demandCallers += 1;
    }
    if (
      c.argCalls > best.calls ||
      (c.argCalls === best.calls && dayCount > best.days) ||
      (c.argCalls === best.calls && dayCount === best.days && shapeCount > best.shapes)
    ) {
      best = { calls: c.argCalls, days: dayCount, shapes: shapeCount };
    }
  }

  return {
    ok: true,
    exposed: true,
    generated,
    server: 'io.github.f-tiger/verified-ai-free-tiers',
    endpoint: '/api/mcp',
    measurement_started_on: MEASUREMENT_STARTED_ON,
    window: {
      days: clampedDays,
      start,
      end_exclusive: endExclusive,
      timezone: 'UTC',
      complete_utc_days: true,
    },
    auth_model: 'public_unauthenticated',
    authenticated_principals: 0,
    mcp: {
      days: clampedDays,
      variety: 'shape_only',
      calls: totalCalls,
      ci: byCallerClass.ci,
      operator: byCallerClass.operator,
      indexer: byCallerClass.indexer,
      other: byCallerClass.other,
      with_args: withArgs,
      callers: cohorts.size,
      demand_callers: demandCallers,
      best,
    },
    by_tool: byTool,
    by_outcome: byOutcome,
    by_caller_class: byCallerClass,
    by_client_signal: byClientSignal,
    caller_signal_classes: callerSignalClasses,
    disclosures: {
      signal_attribution:
        'client_info:* is self-declared MCP client metadata; user_agent:* is a User-Agent heuristic; unknown means unattributed. None establish verified people or referring websites.',
      privacy_exclusions:
        'Requests with DNT: 1, Sec-GPC: 1, X-Probe, X-QA-Skip-Telemetry: 1, or ?qa/?__qa/?ci/?__ci/?__probe/?ci_audit/?dnt/?demo are excluded before storage. No raw UAs, IPs, credentials, or customer argument values are stored.',
      demand_rule:
        "demand_caller requires caller_class='other', >=10 argument-bearing calls, >=5 distinct complete UTC days, and argument-shape variety >= 1/4 of those calls (shape_only).",
      unsupported_routes: ['GET /api/mcp (HTTP 405 stateless JSON-RPC)', 'DELETE /api/mcp'],
      historical_gap:
        "Bounded server-side MCP observability for /api/mcp started on 2026-12-22; earlier hits(ev='api') rows lacked argument shapes and CI/privacy exclusions and are not backfilled.",
    },
  };
}

export async function readDirectoryMcpUsage(db, days = 28, now = new Date()) {
  const clampedDays = Math.max(1, Math.min(30, parseInt(String(days), 10) || 28));
  const endExclusive = now.toISOString().slice(0, 10);
  const startDate = new Date(endExclusive + 'T00:00:00.000Z');
  startDate.setUTCDate(startDate.getUTCDate() - clampedDays);
  const start = startDate.toISOString().slice(0, 10);
  try {
    const { results } = await db
      .prepare(
        `SELECT day, tool, outcome, caller_class, client_signal, arg_shape, calls
         FROM bpj_mcp_obs_daily
         WHERE day >= ? AND day < ?`
      )
      .bind(start, endExclusive)
      .all();
    return buildUsagePayload(results || [], { days: clampedDays, now });
  } catch (e) {
    const msg = String(e?.message || e || '');
    if (/no such table/i.test(msg)) {
      return buildUsagePayload([], { days: clampedDays, now });
    }
    throw e;
  }
}
