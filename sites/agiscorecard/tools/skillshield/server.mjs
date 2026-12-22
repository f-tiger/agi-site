import { MCP_CLIENT_SIGNALS, mcpClientSignal } from '../../../getecoback/src/mcp-client-signal.mjs';
import { legacyMcpVersion, mcpRequestProtocol, SERVER_INFO_KEY, SUPPORTED_MCP_VERSIONS } from '../../../getecoback/src/mcp-protocol.mjs';
import {
  SKILLSHIELD_ENGINE_VERSION,
  FREE_FILE_LIMIT,
  PAID_FILE_LIMIT,
  MAX_FILE_BYTES,
  parseRepoSlug,
  classifyLicenseText,
  auditWorkspace,
} from '../../skillshield-assets/core.mjs';

import { aggregateCache } from '../analytics-worker/aggregate-cache.js';

export const SKILLSHIELD_FUNNEL_EVENTS = Object.freeze([
  'skillshield_scan_repo_own',
  'skillshield_scan_local_own',
  'skillshield_scan_demo',
  'skillshield_export_own',
  'skillshield_export_demo',
  'skillshield_badge_copy',
  'skillshield_share_copy',
  'skillshield_batch_free_own',
  'skillshield_batch_paid_own',
  'skillshield_checkout_open',
  'skillshield_checkout_quote',
  'skillshield_checkout_verified',
  'skillshield_fiat_demand',
]);

export const SKILLSHIELD_MCP_NAME = 'io.github.f-tiger/agent-skill-audit';
export const SKILLSHIELD_MCP_VERSION = '1.0.1';
export const SKILLSHIELD_MCP_INFO = Object.freeze({
  name: SKILLSHIELD_MCP_NAME,
  version: SKILLSHIELD_MCP_VERSION,
  websiteUrl: 'https://agiscorecard.com/skillshield',
});

export const SKILLSHIELD_BSC_CHAIN_ID = 56;
export const SKILLSHIELD_BSC_DECIMALS = 18;
export const SKILLSHIELD_BSC_USDT = '0x55d398326f99059ff775485246999027b3197955';
export const SKILLSHIELD_TRANSFER_TOPIC = 'ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
export const SKILLSHIELD_QUOTE_BASE = 29000000; // Disjoint range: 29000001..29009999 (29.000001..29.009999 USDT)
export const SKILLSHIELD_QUOTE_MAX = 29009999;

const DEFAULT_BSC_RPCS = [
  'https://bsc-dataseed.binance.org',
  'https://bsc-rpc.publicnode.com',
  'https://rpc-bsc.48.club',
];

const MCP_OUTCOMES = ['completed', 'invalid_input', 'unavailable'];
const MCP_OUTCOME_EVENT = (o) => `ss_mcp_tool_${o}`;
const MCP_SIGNAL_NAMES = new Set([...MCP_CLIENT_SIGNALS, 'operator', 'indexer', 'demo_or_probe']);
const CI_OR_PROBE_UA =
  /agi-site-deploy-selfcheck|buysomething-deploy-selfcheck-bot|deploy-selfcheck-bot|deploy-smoke-bot|agi-site-fleet-mcp-usage|fleet[-_]?analytics[-_]?probe|fleet-qa-mcp-audit|getecoback-ci|bpj-ci-selftest|crawlprobe|github-actions/i;

export const SKILLSHIELD_MCP_UNSUPPORTED_ROUTES = [
  'GET /api/skillshield/mcp (server descriptor discovery; not a tool invocation)',
  'POST /api/skillshield/mcp initialize, server/discover, ping, notifications/*, tools/list (protocol handshake and discovery metadata)',
  'Unknown tool names or malformed JSON-RPC requests returning 400/404/-32601/-32602 (dropped before storage to prevent arbitrary caller strings in telemetry)',
];

export const SKILLSHIELD_MCP_TOOLS = [
  {
    name: 'audit_github_skill_repo',
    description:
      'Run a read-only 6-gate supply-chain, Trojan-Unicode, secret-hygiene, network-bind, and commercial-license check on any public GitHub agent skill or MCP repository (owner/repo) before cloning or running npx/uvx. Static manifest inspection only; does not execute code.',
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: true },
    inputSchema: {
      type: 'object',
      properties: {
        repo: {
          type: 'string',
          description: 'Public GitHub repository slug (e.g. "perplexityai/bumblebee" or "https://github.com/heydamir/unslop")',
        },
      },
      required: ['repo'],
    },
  },
  {
    name: 'audit_agent_config_manifest',
    description:
      'Audit 1-3 inline agent configuration or skill files (mcp.json, Codex config.toml, Continue YAML, SKILL.md, CLAUDE.md, skills-lock.json, package.json) across 6 deterministic gates and generate a pinned, secret-redacted remediation bundle. Inputs are processed ephemerally in memory and never stored.',
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false },
    inputSchema: {
      type: 'object',
      properties: {
        files: {
          type: 'array',
          description: 'Array of { name, content } objects (1-3 files free; >3 returns 3-file audit + 50-file Batch Pass upgrade path)',
          items: {
            type: 'object',
            properties: {
              name: { type: 'string' },
              content: { type: 'string' },
            },
            required: ['name', 'content'],
          },
        },
        spdx_hint: {
          type: 'string',
          description: 'Optional SPDX license identifier (e.g. MIT, Apache-2.0, AGPL-3.0, CC-BY-NC-4.0)',
        },
      },
      required: ['files'],
    },
  },
  {
    name: 'generate_hardened_agent_policy',
    description:
      'Generate a least-privilege .claude/settings.json (includeCoAuthoredBy: false, scoped permissions.allow/deny), version-pinned .mcp.json with ${ENV_VAR} secret indirection, and a zero-dependency Node 20+ CI gate script.',
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false },
    inputSchema: {
      type: 'object',
      properties: {
        mcp_json: {
          type: 'string',
          description: 'Optional raw mcp.json string to sanitize and version-pin',
        },
      },
    },
  },
  {
    name: 'check_license_commercial_safety',
    description:
      'Classify an SPDX identifier or LICENSE snippet for commercial SaaS and client-handover obligations (detecting AGPL-3.0 network copyleft, SSPL, Sustainable Use, CC-BY-NC non-commercial weights/prompts, GPL-3.0, or missing-license defaults).',
    annotations: { readOnlyHint: true, destructiveHint: false, openWorldHint: false },
    inputSchema: {
      type: 'object',
      properties: {
        license: {
          type: 'string',
          description: 'SPDX identifier (e.g. AGPL-3.0, MIT, CC-BY-NC-4.0) or raw LICENSE text excerpt',
        },
      },
      required: ['license'],
    },
  },
];

const SKILLSHIELD_TOOL_NAMES = new Set(SKILLSHIELD_MCP_TOOLS.map((t) => t.name));

function jsonNoStore(data, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'no-store',
      'x-robots-tag': 'noindex',
      'x-content-type-options': 'nosniff',
      ...extraHeaders,
    },
  });
}

async function hmacHex(secret, message) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    'raw',
    enc.encode(String(secret)),
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  );
  const sig = await crypto.subtle.sign('HMAC', key, enc.encode(String(message)));
  return Array.from(new Uint8Array(sig)).map((b) => b.toString(16).padStart(2, '0')).join('');
}

function timingSafeEq(a, b) {
  const sa = String(a || '');
  const sb = String(b || '');
  if (sa.length !== sb.length || sa.length === 0) return false;
  let diff = 0;
  for (let i = 0; i < sa.length; i++) diff |= sa.charCodeAt(i) ^ sb.charCodeAt(i);
  return diff === 0;
}

export async function deriveSkillshieldSecret(env) {
  const explicit = String(env.SKILLSHIELD_TOKEN_SECRET || '').trim();
  if (explicit.length >= 32) return explicit;
  const watch = String(env.MEMBER_WATCH_SECRET || env.ADS_WATCH_SECRET || '').trim();
  if (watch.length < 16) return null;
  return hmacHex(watch, 'independent-skillshield:agiscorecard:v1');
}

export function resolveSkillshieldWallet(env) {
  const w = String(env.SKILLSHIELD_WALLET || env.MEMBER_WALLET || env.ADS_WALLET || '').trim().toLowerCase();
  return /^0x[0-9a-f]{40}$/.test(w) ? w : null;
}

export async function issueSkillshieldToken(secret, session) {
  const sig = await hmacHex(secret, `skillshield:${session}`);
  return `ss_${session}.${sig}`;
}

export async function verifySkillshieldToken(env, token) {
  const secret = await deriveSkillshieldSecret(env);
  if (!secret || !env.EVENTS) return { valid: false };
  const raw = String(token || '').trim();
  if (!raw.startsWith('ss_')) return { valid: false };
  const body = raw.slice(3);
  const dot = body.lastIndexOf('.');
  if (dot < 4) return { valid: false };
  const session = body.slice(0, dot);
  const sig = body.slice(dot + 1);
  const expected = await hmacHex(secret, `skillshield:${session}`);
  if (!timingSafeEq(sig, expected)) return { valid: false };
  const row = await env.EVENTS.prepare(
    'SELECT session, paid_ts, refunded, tx_hash, amount_units FROM skillshield_orders WHERE session = ?'
  ).bind(session).first().catch(() => null);
  if (!row || !row.paid_ts || row.refunded) return { valid: false };
  return {
    valid: true,
    session: row.session,
    paidAt: new Date(row.paid_ts * 1000).toISOString(),
    txHash: row.tx_hash,
    amountUsdt: formatMicroUsdt(row.amount_units),
  };
}

export function formatMicroUsdt(units) {
  const n = Number(units);
  const whole = Math.floor(n / 1000000);
  const frac = String(n % 1000000).padStart(6, '0');
  return `${whole}.${frac}`;
}

function parseHexInt(hex) {
  if (typeof hex !== 'string' || !/^0x[0-9a-f]+$/i.test(hex)) return NaN;
  return Number.parseInt(hex, 16);
}

async function callBscRpc(env, method, params = [], fetchImpl = fetch) {
  const rpcs = [];
  if (env.SKILLSHIELD_BSC_RPC_URL && /^https:\/\//i.test(String(env.SKILLSHIELD_BSC_RPC_URL))) {
    rpcs.push(String(env.SKILLSHIELD_BSC_RPC_URL).trim());
  }
  for (const r of DEFAULT_BSC_RPCS) {
    if (!rpcs.includes(r)) rpcs.push(r);
  }
  let lastErr = null;
  for (const rpcUrl of rpcs) {
    try {
      const res = await fetchImpl(rpcUrl, {
        method: 'POST',
        redirect: 'manual',
        signal: AbortSignal.timeout(7000),
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params }),
      });
      if (!res.ok) throw new Error(`rpc_http_${res.status}`);
      const j = await res.json();
      if (!j || j.error || !('result' in j)) throw new Error('rpc_rejected');
      return j.result;
    } catch (e) {
      lastErr = e;
    }
  }
  throw lastErr || new Error('chain_unavailable');
}

let cachedHead = { block: 0, checkedAtMs: 0 };

export async function probeBscFinalizedHead(env, fetchImpl = fetch, forceFresh = false) {
  const nowMs = Date.now();
  if (!forceFresh && cachedHead.block > 0 && nowMs - cachedHead.checkedAtMs < 45000) {
    return cachedHead.block;
  }
  const nowSec = Math.floor(nowMs / 1000);
  const chainHex = await callBscRpc(env, 'eth_chainId', [], fetchImpl);
  if (parseHexInt(chainHex) !== SKILLSHIELD_BSC_CHAIN_ID) throw new Error('wrong_chain');
  const decHex = await callBscRpc(
    env,
    'eth_call',
    [{ to: SKILLSHIELD_BSC_USDT, data: '0x313ce567' }, 'latest'],
    fetchImpl
  );
  if (parseHexInt(decHex) !== SKILLSHIELD_BSC_DECIMALS) throw new Error('token_precision');
  const blk = await callBscRpc(env, 'eth_getBlockByNumber', ['finalized', false], fetchImpl);
  if (!blk || Math.abs(nowSec - parseHexInt(blk.timestamp)) > 1800) {
    throw new Error('chain_unavailable');
  }
  const blockNum = parseHexInt(blk.number);
  if (!Number.isFinite(blockNum) || blockNum <= 0) throw new Error('chain_unavailable');
  cachedHead = { block: blockNum, checkedAtMs: nowMs };
  return blockNum;
}

export function matchesBscUsdtLog(log, recipientLower, amountUnits) {
  const clean = (v) => String(v || '').toLowerCase().replace(/^0x/, '');
  if (
    !log ||
    log.removed ||
    clean(log.address) !== clean(SKILLSHIELD_BSC_USDT) ||
    !Array.isArray(log.topics) ||
    log.topics.length !== 3 ||
    clean(log.topics[0]) !== SKILLSHIELD_TRANSFER_TOPIC ||
    clean(log.topics[2]) !== clean(recipientLower).padStart(64, '0') ||
    !/^[0-9a-f]{64}$/.test(clean(log.data))
  ) {
    return false;
  }
  return BigInt('0x' + clean(log.data)) === BigInt(amountUnits) * 1000000000000n;
}

const initializedDbs = new WeakSet();
export async function ensureSkillshieldTables(db) {
  if (!db || initializedDbs.has(db)) return;
  await db.prepare(
    `CREATE TABLE IF NOT EXISTS skillshield_orders (
      session TEXT PRIMARY KEY,
      amount_units INTEGER NOT NULL UNIQUE CHECK(amount_units >= 29000001 AND amount_units <= 29009999),
      created_ts INTEGER NOT NULL,
      expires_ts INTEGER NOT NULL,
      paid_ts INTEGER DEFAULT 0,
      tx_hash TEXT UNIQUE,
      block_num INTEGER DEFAULT 0,
      refunded INTEGER DEFAULT 0
    )`
  ).run();
  initializedDbs.add(db);
}

async function readBoundedText(res, maxBytes) {
  if (!res.body || typeof res.body.getReader !== 'function') {
    return (await res.text()).slice(0, maxBytes);
  }
  const reader = res.body.getReader();
  const chunks = [];
  let total = 0;
  while (total < maxBytes) {
    const { done, value } = await reader.read();
    if (done || !value) break;
    const slice = total + value.byteLength > maxBytes ? value.subarray(0, maxBytes - total) : value;
    chunks.push(slice);
    total += slice.byteLength;
    if (total >= maxBytes) {
      try { await reader.cancel(); } catch {}
      break;
    }
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
  }
  return new TextDecoder('utf-8', { fatal: false }).decode(merged);
}

const CANDIDATE_MANIFESTS = [
  'SKILL.md',
  'CLAUDE.md',
  'AGENTS.md',
  '.mcp.json',
  'mcp.json',
  'config.toml',
  'skills-lock.json',
  'package.json',
  '.gitmodules',
  'LICENSE',
  'LICENSE.md',
];

export async function scanPublicGithubRepo(repoInput, fetchImpl = fetch) {
  const parsed = parseRepoSlug(repoInput);
  if (!parsed.ok) return { ok: false, status: 400, code: parsed.code, message: parsed.message };

  const ua = 'SkillShieldAuditBot/1.0 (+https://agiscorecard.com/skillshield; read-only-manifest-check)';
  let defaultBranch = 'main';
  let spdxHint = '';
  let stars = null;
  let archived = false;
  let pushedAt = null;

  try {
    const metaRes = await fetchImpl(`https://api.github.com/repos/${parsed.owner}/${parsed.repo}`, {
      method: 'GET',
      redirect: 'manual',
      signal: AbortSignal.timeout(5000),
      headers: {
        'user-agent': ua,
        accept: 'application/vnd.github+json',
      },
    });
    if (metaRes.status === 404) {
      return { ok: false, status: 404, code: 'repo_not_found', message: `Public repository ${parsed.slug} was not found on GitHub.` };
    }
    if (metaRes.ok) {
      const meta = await metaRes.json();
      if (meta && typeof meta === 'object') {
        if (typeof meta.default_branch === 'string' && /^[A-Za-z0-9_./-]{1,80}$/.test(meta.default_branch)) {
          defaultBranch = meta.default_branch;
        }
        spdxHint = meta.license?.spdx_id || '';
        stars = typeof meta.stargazers_count === 'number' ? meta.stargazers_count : null;
        archived = Boolean(meta.archived);
        pushedAt = typeof meta.pushed_at === 'string' ? meta.pushed_at : null;
      }
    }
  } catch {
    // Graceful fallback to raw.githubusercontent.com with 'main' if GitHub API is rate-limited
  }

  const fetchedFiles = [];
  const rawBase = `https://raw.githubusercontent.com/${encodeURIComponent(parsed.owner)}/${encodeURIComponent(parsed.repo)}/${encodeURIComponent(defaultBranch)}`;

  const results = await Promise.all(
    CANDIDATE_MANIFESTS.map(async (relPath) => {
      try {
        const r = await fetchImpl(`${rawBase}/${relPath}`, {
          method: 'GET',
          redirect: 'manual',
          signal: AbortSignal.timeout(4500),
          headers: { 'user-agent': ua },
        });
        if (!r.ok) return null;
        const text = await readBoundedText(r, 98304);
        return { name: relPath, content: text };
      } catch {
        return null;
      }
    })
  );

  for (const item of results) {
    if (item) fetchedFiles.push(item);
  }

  // Also check nested skills/<subskill>/SKILL.md when skills/ folder exists (e.g. heydamir/unslop, anthropics/skills)
  if (!fetchedFiles.some((f) => /SKILL\.md$/i.test(f.name))) {
    try {
      const dirRes = await fetchImpl(`https://api.github.com/repos/${parsed.owner}/${parsed.repo}/contents/skills`, {
        method: 'GET',
        redirect: 'manual',
        signal: AbortSignal.timeout(4000),
        headers: { 'user-agent': ua, accept: 'application/vnd.github+json' },
      });
      if (dirRes.ok) {
        const entries = await dirRes.json();
        if (Array.isArray(entries)) {
          const subDirs = entries.filter((e) => e && e.type === 'dir' && /^[A-Za-z0-9_.-]{1,80}$/.test(e.name)).slice(0, 2);
          for (const sub of subDirs) {
            const subPath = `skills/${sub.name}/SKILL.md`;
            const sr = await fetchImpl(`${rawBase}/${subPath}`, {
              method: 'GET',
              redirect: 'manual',
              signal: AbortSignal.timeout(4000),
              headers: { 'user-agent': ua },
            }).catch(() => null);
            if (sr && sr.ok) {
              fetchedFiles.push({ name: subPath, content: await readBoundedText(sr, 98304) });
            }
          }
        }
      }
    } catch {}
  }

  // Always check README.md if still < 3 files so pure CLI/MCP repos get setup-pipe & license inspection
  if (fetchedFiles.length < 3) {
    try {
      const rr = await fetchImpl(`${rawBase}/README.md`, {
        method: 'GET',
        redirect: 'manual',
        signal: AbortSignal.timeout(4500),
        headers: { 'user-agent': ua },
      });
      if (rr.ok) {
        fetchedFiles.push({ name: 'README.md', content: await readBoundedText(rr, 98304) });
      }
    } catch {}
  }

  if (fetchedFiles.length === 0) {
    return {
      ok: false,
      status: 404,
      code: 'no_manifests_found',
      message: `Could not read public manifests or README on branch "${defaultBranch}" of ${parsed.slug}.`,
    };
  }

  const audit = await auditWorkspace(fetchedFiles.slice(0, PAID_FILE_LIMIT), {
    allowBatch: true,
    spdxHint,
    targetLabel: `${parsed.slug}@${defaultBranch}`,
  });

  if (archived) {
    audit.findings.unshift({
      gate: 'supply_chain_pinning',
      severity: 'high',
      owasp: 'Archived Upstream',
      file: parsed.slug,
      line: 1,
      title: 'Repository is archived (unmaintained upstream)',
      fix: 'Do not adopt archived agent skills or MCP servers for new production projects.',
    });
  }

  return {
    ok: true,
    repo: {
      slug: parsed.slug,
      htmlUrl: parsed.htmlUrl,
      defaultBranch,
      stars,
      archived,
      pushedAt,
      spdxHint: spdxHint || null,
    },
    audit,
  };
}

export function isSkillshieldExcluded(request, url, clientInfo) {
  const h = request.headers;
  const ua = h.get('user-agent') || '';
  const ciName = clientInfo && typeof clientInfo === 'object' && typeof clientInfo.name === 'string' ? clientInfo.name : '';
  const q = url.searchParams;
  const hasQa = ['ci', '__ci', 'qa', '__qa', '__probe'].some((k) => q.has(k) && !['0', 'false'].includes((q.get(k) || '').toLowerCase())) ||
    (q.get('utm_source') || '').toLowerCase() === 'verify';
  const xProbe = (h.get('x-probe') || '').trim().toLowerCase();
  return (
    h.get('dnt') === '1' ||
    h.get('sec-gpc') === '1' ||
    (xProbe !== '' && xProbe !== '0' && xProbe !== 'false') ||
    hasQa ||
    CI_OR_PROBE_UA.test(ua) ||
    CI_OR_PROBE_UA.test(ciName)
  );
}

export function classifySkillshieldCaller(request, url, clientInfo) {
  if (isSkillshieldExcluded(request, url, clientInfo)) return null;
  const ua = request.headers.get('user-agent') || '';
  if (/indexer|crawler|collector|census|verifier|mcp-audit|sentineloracle|uptime|spider/i.test(ua)) return 'indexer';
  if (url.searchParams.get('demo') === '1' || /smoke|probe|test-fixture|headless/i.test(ua)) return 'demo_or_probe';
  const sig = mcpClientSignal(clientInfo, ua);
  if (sig !== 'unknown') return sig;
  if (/^(?:curl|wget|httpie|python(?:-requests|-httpx)?|node(?:-fetch)?|undici|go-http-client|libwww|okhttp|postmanruntime)\b/i.test(ua)) {
    return 'operator';
  }
  return 'unknown';
}

export function recordSkillshieldMcpUsage(db, ctx, tool, outcome, signal) {
  if (!db || !signal || !SKILLSHIELD_TOOL_NAMES.has(tool) || !MCP_OUTCOMES.includes(outcome)) return;
  const now = Date.now();
  const day = new Date(now).toISOString().slice(0, 10);
  const p = Promise.resolve()
    .then(() =>
      db
        .prepare('INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (?,?,?,?,?,?,?)')
        .bind(now, day, MCP_OUTCOME_EVENT(outcome), 'skillshield_mcp', `tool:${tool}`, '/api/skillshield/mcp', signal)
        .run()
    )
    .catch(() => {});
  if (ctx && typeof ctx.waitUntil === 'function') ctx.waitUntil(p);
}

export async function skillshieldMcpUsageResponse(db, now = new Date()) {
  const generated = now.toISOString();
  const endExclusive = generated.slice(0, 10);
  const endUtc = new Date(endExclusive + 'T00:00:00.000Z');
  const startUtc = new Date(endUtc);
  startUtc.setUTCDate(startUtc.getUTCDate() - 28);
  const window = {
    start: startUtc.toISOString().slice(0, 10),
    end_exclusive: endExclusive,
    days: 28,
    timezone: 'UTC',
  };
  const headers = { 'x-robots-tag': 'noindex', 'cache-control': 'no-store' };
  if (!db) {
    return Response.json({ ok: false, generated, window, groups: null, error: 'Measurement unavailable' }, { status: 503, headers });
  }
  try {
    const evNames = MCP_OUTCOMES.map(MCP_OUTCOME_EVENT);
    const { results } = await db
      .prepare(
        `SELECT day, name, label, ua_class, count(*) AS n
         FROM events
         WHERE name IN (?, ?, ?) AND location = 'skillshield_mcp' AND day >= ? AND day < ?
         GROUP BY day, name, label, ua_class
         ORDER BY day, name, label, ua_class`
      )
      .bind(...evNames, window.start, window.end_exclusive)
      .all();
    const groups = (results || []).flatMap(({ day, name, label, ua_class, n }) => {
      const outcome = MCP_OUTCOMES[evNames.indexOf(name)];
      const tool = typeof label === 'string' && label.startsWith('tool:') ? label.slice(5) : '';
      return outcome && SKILLSHIELD_TOOL_NAMES.has(tool) && MCP_SIGNAL_NAMES.has(ua_class)
        ? [{ day, tool, outcome, caller_signal: ua_class, calls: n }]
        : [];
    });
    return Response.json(
      {
        ok: true,
        server: SKILLSHIELD_MCP_INFO,
        generated,
        window,
        first_observed_day: groups[0]?.day ?? '2026-12-03',
        historical_gap_before: '2026-12-03',
        authenticated_principals: null,
        unsupported_routes: SKILLSHIELD_MCP_UNSUPPORTED_ROUTES,
        groups,
        limitations:
          'Recognized SkillShield MCP tool-call outcomes only. QA, DNT, GPC, and CI/probe calls are excluded. Operator, indexer, and demo_or_probe rows are separated from self-declared client metadata and User-Agent heuristics. Never interpret caller signals as verified people, unique buyers, or revenue. Raw file contents, repo arguments, and credentials are never stored.',
      },
      { headers }
    );
  } catch {
    return Response.json({ ok: false, generated, window, groups: null, error: 'Measurement unavailable' }, { status: 503, headers });
  }
}

async function executeSkillshieldTool(toolName, args, fetchImpl = fetch) {
  if (toolName === 'audit_github_skill_repo') {
    const repo = typeof args?.repo === 'string' ? args.repo.trim() : '';
    if (!repo) return { outcome: 'invalid_input', payload: { ok: false, error: 'Missing required string argument: repo (e.g. "perplexityai/bumblebee")' } };
    const scanned = await scanPublicGithubRepo(repo, fetchImpl);
    if (!scanned.ok) {
      const outcome = scanned.status === 400 ? 'invalid_input' : 'unavailable';
      return { outcome, payload: { ok: false, code: scanned.code, error: scanned.message } };
    }
    return {
      outcome: 'completed',
      payload: {
        ok: true,
        as_of: scanned.audit.auditedAt,
        source: `SkillShield (${SKILLSHIELD_MCP_INFO.websiteUrl})`,
        repo: scanned.repo,
        score: scanned.audit.score,
        grade: scanned.audit.grade,
        risk_band: scanned.audit.riskBand,
        license: scanned.audit.license,
        gates: scanned.audit.gates,
        findings: scanned.audit.findings,
        shareable_audit_url: `https://agiscorecard.com/skillshield?gh=${encodeURIComponent(scanned.repo.slug)}`,
        scope_notice: scanned.audit.scopeNotice,
      },
    };
  }

  if (toolName === 'audit_agent_config_manifest') {
    if (!Array.isArray(args?.files) || args.files.length === 0) {
      return { outcome: 'invalid_input', payload: { ok: false, error: 'Provide a non-empty files array of { name, content } objects.' } };
    }
    const overFreeLimit = args.files.length > FREE_FILE_LIMIT;
    const audit = await auditWorkspace(args.files, {
      allowBatch: false,
      spdxHint: typeof args.spdx_hint === 'string' ? args.spdx_hint : '',
    });
    return {
      outcome: 'completed',
      payload: {
        ok: true,
        as_of: audit.auditedAt,
        source: `SkillShield (${SKILLSHIELD_MCP_INFO.websiteUrl})`,
        free_tier_files_audited: audit.fileCount,
        skipped_over_free_limit: overFreeLimit ? args.files.length - FREE_FILE_LIMIT : 0,
        ...(overFreeLimit
          ? {
              upgrade_for_50_file_bom: {
                url: 'https://agiscorecard.com/skillshield#batch',
                pass_price_usdt: '29.00',
                chain: 'BNB Smart Chain (BEP-20)',
                unlocks: 'Up to 50 files audited locally in browser + OWASP LLM Top 10 AI-BOM + drop-in CI workflow + printable Commercial Receipt',
              },
            }
          : {}),
        score: audit.score,
        grade: audit.grade,
        risk_band: audit.riskBand,
        license: audit.license,
        gates: audit.gates,
        findings: audit.findings,
        hardened_mcp_json: audit.remediation.hardenedMcpJson,
        hardened_claude_settings_json: audit.remediation.hardenedClaudeSettingsJson,
        scope_notice: audit.scopeNotice,
      },
    };
  }

  if (toolName === 'generate_hardened_agent_policy') {
    const rawMcp = typeof args?.mcp_json === 'string' && args.mcp_json.trim()
      ? [{ name: '.mcp.json', content: args.mcp_json }]
      : [{ name: '.mcp.json', content: '{"mcpServers":{}}' }];
    const audit = await auditWorkspace(rawMcp, { allowBatch: false, spdxHint: 'Apache-2.0' });
    return {
      outcome: 'completed',
      payload: {
        ok: true,
        as_of: audit.auditedAt,
        source: `SkillShield (${SKILLSHIELD_MCP_INFO.websiteUrl})`,
        hardened_mcp_json: audit.remediation.hardenedMcpJson,
        hardened_claude_settings_json: audit.remediation.hardenedClaudeSettingsJson,
        ci_gate_script_preview: audit.remediation.ciGateScript,
        scope_notice: audit.scopeNotice,
      },
    };
  }

  if (toolName === 'check_license_commercial_safety') {
    const lic = typeof args?.license === 'string' ? args.license.trim() : '';
    if (!lic) return { outcome: 'invalid_input', payload: { ok: false, error: 'Missing required string argument: license' } };
    const classified = lic.length <= 32 ? classifyLicenseText('', lic) : classifyLicenseText(lic, '');
    return {
      outcome: 'completed',
      payload: {
        ok: true,
        as_of: new Date().toISOString(),
        source: `SkillShield (${SKILLSHIELD_MCP_INFO.websiteUrl})`,
        license: classified,
        disclaimer: 'Engineering metadata classification only; not formal legal advice.',
      },
    };
  }

  return { outcome: 'invalid_input', payload: { ok: false, error: 'Unknown tool' } };
}

export async function skillshieldRoute(request, env, ctx, options = {}) {
  const fetchImpl = options.fetchImpl || fetch;
  const url = new URL(request.url);
  const path = url.pathname;

  // Private purchase-delivery vault: strict noindex / no-store / frame-ancestors none
  if (path === '/delivery/skillshield-pack' || path === '/delivery/skillshield-pack.html') {
    if (request.method !== 'GET' && request.method !== 'HEAD') {
      return new Response('Method not allowed', { status: 405, headers: { Allow: 'GET, HEAD' } });
    }
    const assetUrl = new URL('/delivery/skillshield-pack.html', url.origin);
    const assetRes = await env.ASSETS.fetch(new Request(assetUrl.toString(), { method: request.method }));
    const secured = new Response(assetRes.body, assetRes);
    secured.headers.set('Cache-Control', 'no-store');
    secured.headers.set('X-Robots-Tag', 'noindex, nofollow, noarchive');
    secured.headers.set('Referrer-Policy', 'no-referrer');
    secured.headers.set('X-Frame-Options', 'DENY');
    secured.headers.set('X-Content-Type-Options', 'nosniff');
    return secured;
  }

  if (!path.startsWith('/api/skillshield')) return null;

  const corsHeaders = {
    'access-control-allow-origin': '*',
    'access-control-allow-methods': 'GET, POST, OPTIONS',
    'access-control-allow-headers': 'Content-Type, Accept, MCP-Protocol-Version, MCP-Session-Id, Mcp-Method, Mcp-Name, X-Probe',
  };
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: corsHeaders });
  }

  // 1. Live Payment & Checkout Readiness Status
  if (path === '/api/skillshield/status' && request.method === 'GET') {
    const wallet = resolveSkillshieldWallet(env);
    const secret = await deriveSkillshieldSecret(env);
    const configured = Boolean(wallet && secret && env.EVENTS);
    let chainReady = false;
    let finalizedBlock = null;
    if (configured) {
      try {
        finalizedBlock = await probeBscFinalizedHead(env, fetchImpl, false);
        chainReady = finalizedBlock > 0;
      } catch {
        chainReady = false;
      }
    }
    return jsonNoStore(
      {
        ok: true,
        product: 'skillshield-bom-pass',
        engine_version: SKILLSHIELD_ENGINE_VERSION,
        configured,
        selling: configured && chainReady,
        mode: configured && chainReady ? 'live' : 'unavailable',
        rails: {
          web3_bsc_usdt: configured && chainReady,
          card_checkout: false,
        },
        web3: {
          chain: 'BNB Smart Chain (BEP-20)',
          chain_id: SKILLSHIELD_BSC_CHAIN_ID,
          token: 'USDT',
          contract: SKILLSHIELD_BSC_USDT,
          base_price_usdt: '29.00',
          micro_usdt_range: `${SKILLSHIELD_QUOTE_BASE + 1}-${SKILLSHIELD_QUOTE_MAX}`,
          finalized_block: finalizedBlock,
        },
        free_file_limit: FREE_FILE_LIMIT,
        paid_file_limit: PAID_FILE_LIMIT,
      },
      200,
      corsHeaders
    );
  }

  // 2. Safe Public GitHub Repository Manifest Scanner
  if (path === '/api/skillshield/gh-scan' && (request.method === 'POST' || request.method === 'GET')) {
    let repoInput = '';
    if (request.method === 'GET') {
      repoInput = url.searchParams.get('repo') || '';
    } else {
      try {
        const body = await request.json();
        repoInput = String(body?.repo || '');
      } catch {
        return jsonNoStore({ ok: false, code: 'bad_json', error: 'Invalid JSON request body.' }, 400, corsHeaders);
      }
    }
    const parsed = parseRepoSlug(repoInput);
    if (!parsed.ok) {
      return jsonNoStore({ ok: false, code: parsed.code, error: parsed.message }, 400, corsHeaders);
    }

    const cache = typeof caches !== 'undefined' ? caches.default : null;
    const cacheKey = new Request(`https://agiscorecard.com/api/skillshield/gh-scan-cache?repo=${encodeURIComponent(parsed.slug.toLowerCase())}&v=${SKILLSHIELD_ENGINE_VERSION}`, { method: 'GET' });
    if (cache) {
      const hit = await cache.match(cacheKey);
      if (hit) return hit;
    }

    const scanned = await scanPublicGithubRepo(parsed.slug, fetchImpl);
    if (!scanned.ok) {
      return jsonNoStore({ ok: false, code: scanned.code, error: scanned.message }, scanned.status || 502, corsHeaders);
    }
    const response = new Response(JSON.stringify(scanned), {
      status: 200,
      headers: {
        'content-type': 'application/json; charset=utf-8',
        'cache-control': 'public, max-age=600',
        'x-robots-tag': 'noindex',
        'x-content-type-options': 'nosniff',
        ...corsHeaders,
      },
    });
    if (cache) {
      const p = cache.put(cacheKey, response.clone()).catch(() => {});
      if (ctx && typeof ctx.waitUntil === 'function') ctx.waitUntil(p);
    }
    return response;
  }

  // 3. Disjoint BEP-20 Micro-USDT Quote Creation (29.000001..29.009999 USDT)
  if (path === '/api/skillshield/quote' && request.method === 'POST') {
    const wallet = resolveSkillshieldWallet(env);
    const secret = await deriveSkillshieldSecret(env);
    if (!wallet || !secret || !env.EVENTS) {
      return jsonNoStore({ ok: false, code: 'not_configured', error: 'Live Web3 checkout is currently unavailable.' }, 503, corsHeaders);
    }
    let body = {};
    try { body = await request.json(); } catch {}
    if (body?.accept_scope !== true) {
      return jsonNoStore({ ok: false, code: 'consent_required', error: 'Confirm static-audit scope and one-time pass terms before generating a quote.' }, 400, corsHeaders);
    }
    try {
      const finalizedBlock = await probeBscFinalizedHead(env, fetchImpl, true);
      await ensureSkillshieldTables(env.EVENTS);
      const nowSec = Math.floor(Date.now() / 1000);
      const expiresSec = nowSec + 3600; // 60-minute quote window

      // Cleanup expired unpaid quotes older than 48h to recycle micro-slots safely after long expiry
      await env.EVENTS.prepare('DELETE FROM skillshield_orders WHERE paid_ts = 0 AND expires_ts < ?')
        .bind(nowSec - 172800)
        .run()
        .catch(() => {});

      const usedRows = await env.EVENTS.prepare('SELECT amount_units FROM skillshield_orders').all();
      const usedSet = new Set((usedRows?.results || []).map((r) => Number(r.amount_units)));
      let chosenUnits = 0;
      for (let candidate = SKILLSHIELD_QUOTE_BASE + 1; candidate <= SKILLSHIELD_QUOTE_MAX; candidate++) {
        if (!usedSet.has(candidate)) {
          chosenUnits = candidate;
          break;
        }
      }
      if (!chosenUnits) {
        return jsonNoStore({ ok: false, code: 'quote_capacity', error: 'All concurrent micro-USDT quote slots are temporarily occupied.' }, 409, corsHeaders);
      }

      const session = 'ssq_' + crypto.randomUUID().replace(/-/g, '').slice(0, 20);
      await env.EVENTS.prepare(
        'INSERT INTO skillshield_orders (session, amount_units, created_ts, expires_ts) VALUES (?, ?, ?, ?)'
      ).bind(session, chosenUnits, nowSec, expiresSec).run();

      return jsonNoStore(
        {
          ok: true,
          quote: {
            session,
            recipient: wallet,
            chain: 'BNB Smart Chain (BEP-20)',
            chain_id: SKILLSHIELD_BSC_CHAIN_ID,
            token: 'USDT',
            contract: SKILLSHIELD_BSC_USDT,
            amount_units: chosenUnits,
            amount_usdt: formatMicroUsdt(chosenUnits),
            amount_wei: (BigInt(chosenUnits) * 1000000000000n).toString(),
            expires_at: new Date(expiresSec * 1000).toISOString(),
            finalized_block_at_quote: finalizedBlock,
          },
        },
        200,
        corsHeaders
      );
    } catch (e) {
      return jsonNoStore({ ok: false, code: 'chain_unavailable', error: 'BSC finalized head probe failed; quote creation halted safely.' }, 503, corsHeaders);
    }
  }

  // 4. On-Chain Finalized Transfer Verification & Stateless Pass Issuance
  if (path === '/api/skillshield/verify' && request.method === 'POST') {
    const wallet = resolveSkillshieldWallet(env);
    const secret = await deriveSkillshieldSecret(env);
    if (!wallet || !secret || !env.EVENTS) {
      return jsonNoStore({ ok: false, code: 'not_configured' }, 503, corsHeaders);
    }
    let body;
    try { body = await request.json(); } catch {
      return jsonNoStore({ ok: false, code: 'bad_json' }, 400, corsHeaders);
    }
    const session = String(body?.session || '').trim();
    const txHash = String(body?.tx_hash || '').trim().toLowerCase();
    if (!/^ssq_[a-f0-9]{20}$/.test(session) || !/^0x[0-9a-f]{64}$/.test(txHash)) {
      return jsonNoStore({ ok: false, code: 'invalid_input', error: 'Supply a valid quote session and 66-character 0x BSC transaction hash.' }, 400, corsHeaders);
    }

    await ensureSkillshieldTables(env.EVENTS);
    const order = await env.EVENTS.prepare('SELECT * FROM skillshield_orders WHERE session = ?').bind(session).first();
    if (!order) return jsonNoStore({ ok: false, code: 'quote_not_found', error: 'Quote session not found.' }, 404, corsHeaders);
    if (order.refunded) return jsonNoStore({ ok: false, code: 'refunded', error: 'This pass has been refunded.' }, 403, corsHeaders);

    if (order.paid_ts > 0 && order.tx_hash === txHash) {
      const passToken = await issueSkillshieldToken(secret, session);
      return jsonNoStore(
        {
          ok: true,
          verified: true,
          pass_token: passToken,
          session,
          tx_hash: txHash,
          amount_usdt: formatMicroUsdt(order.amount_units),
          paid_at: new Date(order.paid_ts * 1000).toISOString(),
          delivery_url: 'https://agiscorecard.com/delivery/skillshield-pack',
        },
        200,
        corsHeaders
      );
    }

    // Reject cross-order or cross-module tx replay
    const existingTx = await env.EVENTS.prepare('SELECT session FROM skillshield_orders WHERE tx_hash = ?').bind(txHash).first();
    if (existingTx && existingTx.session !== session) {
      return jsonNoStore({ ok: false, code: 'tx_already_used', error: 'Transaction hash is already bound to another order.' }, 409, corsHeaders);
    }
    const memberReplay = await env.EVENTS.prepare('SELECT tx FROM wb_receipts WHERE tx = ?').bind(txHash).first().catch(() => null);
    if (memberReplay) {
      return jsonNoStore({ ok: false, code: 'tx_already_used', error: 'Transaction hash was already consumed by membership receipts.' }, 409, corsHeaders);
    }

    try {
      const finalizedHead = await probeBscFinalizedHead(env, fetchImpl, true);
      const receipt = await callBscRpc(env, 'eth_getTransactionReceipt', [txHash], fetchImpl);
      if (!receipt || !receipt.blockNumber) {
        return jsonNoStore({ ok: true, verified: false, pending: true, code: 'tx_pending', message: 'Transaction not yet mined on BNB Smart Chain.' }, 200, corsHeaders);
      }
      if (parseHexInt(receipt.status) !== 1) {
        return jsonNoStore({ ok: false, code: 'tx_reverted', error: 'Transaction reverted on-chain.' }, 400, corsHeaders);
      }
      const txBlock = parseHexInt(receipt.blockNumber);
      if (txBlock > finalizedHead) {
        return jsonNoStore(
          {
            ok: true,
            verified: false,
            pending: true,
            code: 'awaiting_finality',
            confirmations_remaining: txBlock - finalizedHead,
            message: 'Transaction mined; waiting ~15-45s for BSC finalized block confirmation.',
          },
          200,
          corsHeaders
        );
      }

      const logs = Array.isArray(receipt.logs) ? receipt.logs : [];
      const matched = logs.some((l) => matchesBscUsdtLog(l, wallet, order.amount_units));
      if (!matched) {
        return jsonNoStore(
          {
            ok: false,
            code: 'transfer_mismatch',
            error: `No BEP-20 USDT Transfer matching exact ${formatMicroUsdt(order.amount_units)} USDT to the authorized recipient was found in this transaction.`,
          },
          400,
          corsHeaders
        );
      }

      const paidSec = Math.floor(Date.now() / 1000);
      await env.EVENTS.prepare(
        'UPDATE skillshield_orders SET paid_ts = ?, tx_hash = ?, block_num = ? WHERE session = ? AND paid_ts = 0'
      ).bind(paidSec, txHash, txBlock, session).run();

      const passToken = await issueSkillshieldToken(secret, session);
      return jsonNoStore(
        {
          ok: true,
          verified: true,
          pass_token: passToken,
          session,
          tx_hash: txHash,
          block_number: txBlock,
          amount_usdt: formatMicroUsdt(order.amount_units),
          paid_at: new Date(paidSec * 1000).toISOString(),
          delivery_url: 'https://agiscorecard.com/delivery/skillshield-pack',
        },
        200,
        corsHeaders
      );
    } catch {
      return jsonNoStore({ ok: false, code: 'chain_unavailable', error: 'Unable to verify BSC transaction right now; please retry in 15 seconds.' }, 503, corsHeaders);
    }
  }

  // 5. Stateless Pass Token Verification (Zero customer files transmitted)
  if (path === '/api/skillshield/token-check' && request.method === 'POST') {
    let body = {};
    try { body = await request.json(); } catch {}
    await ensureSkillshieldTables(env.EVENTS);
    const checked = await verifySkillshieldToken(env, body?.pass_token);
    if (!checked.valid) {
      return jsonNoStore({ ok: false, valid: false, code: 'invalid_token', error: 'Pass token is invalid, unpaid, or refunded.' }, 401, corsHeaders);
    }
    return jsonNoStore(
      {
        ok: true,
        valid: true,
        session_prefix: checked.session.slice(0, 10) + '…',
        paid_at: checked.paidAt,
        tx_hash: checked.txHash,
        amount_usdt: checked.amountUsdt,
        paid_file_limit: PAID_FILE_LIMIT,
      },
      200,
      corsHeaders
    );
  }

  // 6. Sanitized Commercial & Funnel Summary (28-day closed UTC window, edge-cached 3600s)
  if (path === '/api/skillshield/summary' && request.method === 'GET') {
    return aggregateCache(request, ctx, 'skillshield-summary', 3600, async () => {
      if (!env.EVENTS) return jsonNoStore({ ok: false, error: 'db_unavailable' }, 503, corsHeaders);
      try {
        await ensureSkillshieldTables(env.EVENTS);
        const orderStats = await env.EVENTS.prepare(
          `SELECT
             SUM(CASE WHEN paid_ts > 0 AND refunded = 0 THEN 1 ELSE 0 END) AS paid,
             SUM(CASE WHEN refunded = 1 THEN 1 ELSE 0 END) AS refunded,
             SUM(CASE WHEN paid_ts = 0 THEN 1 ELSE 0 END) AS quotes_unpaid
           FROM skillshield_orders`
        ).first();
        const now = new Date();
        const generated = now.toISOString();
        const endExcl = generated.slice(0, 10);
        const startDate = new Date(endExcl + 'T00:00:00.000Z');
        startDate.setUTCDate(startDate.getUTCDate() - 28);
        const startStr = startDate.toISOString().slice(0, 10);
        const placeholders = SKILLSHIELD_FUNNEL_EVENTS.map(() => '?').join(', ');
        const funnelRows = await env.EVENTS.prepare(
          `SELECT name, COUNT(*) AS n
           FROM events
           WHERE name IN (${placeholders}) AND day >= ? AND day < ? AND ua_class != 'bot'
           GROUP BY name`
        ).bind(...SKILLSHIELD_FUNNEL_EVENTS, startStr, endExcl).all();
        const funnel = {};
        for (const r of funnelRows?.results || []) funnel[r.name] = r.n;
        return jsonNoStore(
          {
            ok: true,
            generated,
            window: { start: startStr, end_exclusive: endExcl, days: 28, timezone: 'UTC' },
            orders_by_state: {
              paid: Number(orderStats?.paid || 0),
              refunded: Number(orderStats?.refunded || 0),
              quotes_unpaid: Number(orderStats?.quotes_unpaid || 0),
            },
            browser_events_28d: funnel,
            note: 'Browser events are actions (not unique people or revenue). Settled revenue is strictly orders_by_state.paid.',
          },
          200,
          corsHeaders
        );
      } catch {
        return jsonNoStore({ ok: false, error: 'query_failed' }, 500, corsHeaders);
      }
    });
  }

  // 7. Bounded 28-Day MCP Observability Endpoint (AGENTS.md 2026-11-27 requirement, edge-cached 3600s)
  if (path === '/api/skillshield/mcp-usage' && request.method === 'GET') {
    return aggregateCache(request, ctx, 'skillshield-mcp-usage', 3600, () => skillshieldMcpUsageResponse(env.EVENTS));
  }

  // 8. Official Keyless Streamable-HTTP + REST MCP Endpoint
  if (path === '/api/skillshield/mcp' || path.startsWith('/api/skillshield/mcp/')) {
    if (path === '/api/skillshield/mcp' && request.method === 'GET') {
      return jsonNoStore(
        {
          ok: true,
          server: SKILLSHIELD_MCP_INFO,
          protocolVersions: ['2025-06-18', '2025-03-26', ...SUPPORTED_MCP_VERSIONS],
          tools: SKILLSHIELD_MCP_TOOLS,
          usageReport: 'https://agiscorecard.com/api/skillshield/mcp-usage',
        },
        200,
        corsHeaders
      );
    }

    // REST fallback: GET/POST /api/skillshield/mcp/<toolName>
    if (path.startsWith('/api/skillshield/mcp/')) {
      let restTool;
      try {
        restTool = decodeURIComponent(path.slice('/api/skillshield/mcp/'.length));
      } catch {
        return jsonNoStore({ ok: false, error: 'Malformed tool path encoding' }, 400, corsHeaders);
      }
      if (!SKILLSHIELD_TOOL_NAMES.has(restTool)) {
        return jsonNoStore({ ok: false, error: 'Unknown SkillShield MCP tool' }, 404, corsHeaders);
      }
      let restArgs = {};
      if (request.method === 'GET') {
        for (const [k, v] of url.searchParams.entries()) restArgs[k] = v;
      } else if (request.method === 'POST') {
        try { restArgs = await request.json(); } catch {
          return jsonNoStore({ ok: false, error: 'Invalid JSON body' }, 400, corsHeaders);
        }
      } else {
        return jsonNoStore({ ok: false, error: 'Method not allowed' }, 405, corsHeaders);
      }
      const signal = classifySkillshieldCaller(request, url, undefined);
      const { outcome, payload } = await executeSkillshieldTool(restTool, restArgs, fetchImpl);
      recordSkillshieldMcpUsage(env.EVENTS, ctx, restTool, outcome, signal);
      return jsonNoStore(payload, outcome === 'completed' ? 200 : outcome === 'invalid_input' ? 400 : 502, corsHeaders);
    }

    // Streamable HTTP JSON-RPC POST /api/skillshield/mcp
    if (request.method !== 'POST') {
      return jsonNoStore({ error: 'Use POST JSON-RPC or GET server descriptor' }, 405, corsHeaders);
    }

    let rpc;
    try { rpc = await request.json(); } catch {
      return jsonNoStore({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Parse error' } }, 400, corsHeaders);
    }
    if (!rpc || typeof rpc !== 'object' || Array.isArray(rpc) || rpc.jsonrpc !== '2.0' || typeof rpc.method !== 'string') {
      return jsonNoStore({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Invalid JSON-RPC request' } }, 400, corsHeaders);
    }

    const id = rpc.id ?? null;
    const protocol = mcpRequestProtocol(request.headers, rpc.method, rpc.params);
    if (protocol.error) {
      const { code, message, status, data } = protocol.error;
      return jsonNoStore({ jsonrpc: '2.0', id, error: { code, message, ...(data ? { data } : {}) } }, status, corsHeaders);
    }
    if (!protocol.modern && id === null && rpc.method.startsWith('notifications/')) {
      return new Response(null, { status: 202, headers: corsHeaders });
    }
    if (protocol.modern && id === null) {
      return jsonNoStore({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Request ID required' } }, 400, corsHeaders);
    }

    const reply = (result) =>
      jsonNoStore(
        {
          jsonrpc: '2.0',
          id,
          result: protocol.modern
            ? {
                ...result,
                resultType: 'complete',
                _meta: { [SERVER_INFO_KEY]: SKILLSHIELD_MCP_INFO },
                ...(rpc.method === 'tools/list' || rpc.method === 'server/discover' ? { ttlMs: 0, cacheScope: 'private' } : {}),
              }
            : result,
        },
        200,
        corsHeaders
      );

    const instructions =
      'SkillShield (io.github.f-tiger/agent-skill-audit): run deterministic static checks on public GitHub agent skills/MCP repos or inline config manifests before installation. Static manifest check only; not runtime certification.';

    if (!protocol.modern && rpc.method === 'initialize') {
      return reply({
        protocolVersion: legacyMcpVersion(rpc.params?.protocolVersion ?? '2025-06-18'),
        capabilities: { tools: {} },
        serverInfo: SKILLSHIELD_MCP_INFO,
        instructions,
      });
    }
    if (protocol.modern && rpc.method === 'server/discover') {
      return reply({ supportedVersions: SUPPORTED_MCP_VERSIONS, capabilities: { tools: {} }, instructions });
    }
    if (rpc.method === 'ping') return reply({});
    if (rpc.method === 'tools/list') {
      if (protocol.modern && rpc.params?.cursor !== undefined) {
        return jsonNoStore({ jsonrpc: '2.0', id, error: { code: -32602, message: 'Invalid cursor' } }, protocol.modern ? 400 : 200, corsHeaders);
      }
      return reply({ tools: SKILLSHIELD_MCP_TOOLS });
    }
    if (rpc.method === 'tools/call') {
      const toolName = rpc.params?.name;
      if (!SKILLSHIELD_TOOL_NAMES.has(toolName)) {
        return jsonNoStore({ jsonrpc: '2.0', id, error: { code: -32602, message: 'Unknown tool' } }, protocol.modern ? 400 : 200, corsHeaders);
      }
      const rawArgs = rpc.params?.arguments === undefined ? {} : rpc.params.arguments;
      const signal = classifySkillshieldCaller(request, url, protocol.clientInfo);
      if (!rawArgs || typeof rawArgs !== 'object' || Array.isArray(rawArgs)) {
        recordSkillshieldMcpUsage(env.EVENTS, ctx, toolName, 'invalid_input', signal);
        return jsonNoStore({ jsonrpc: '2.0', id, error: { code: -32602, message: 'Tool arguments must be an object' } }, protocol.modern ? 400 : 200, corsHeaders);
      }
      try {
        const { outcome, payload } = await executeSkillshieldTool(toolName, rawArgs, fetchImpl);
        recordSkillshieldMcpUsage(env.EVENTS, ctx, toolName, outcome, signal);
        if (outcome === 'invalid_input' && !protocol.modern) {
          return reply({ content: [{ type: 'text', text: JSON.stringify(payload, null, 2) }], isError: true });
        }
        return reply({
          content: [{ type: 'text', text: JSON.stringify(payload, null, 2) }],
          isError: outcome !== 'completed',
        });
      } catch {
        recordSkillshieldMcpUsage(env.EVENTS, ctx, toolName, 'unavailable', signal);
        return jsonNoStore({ jsonrpc: '2.0', id, error: { code: -32603, message: 'Internal tool failure' } }, protocol.modern ? 500 : 200, corsHeaders);
      }
    }

    return jsonNoStore({ jsonrpc: '2.0', id, error: { code: -32601, message: 'Method not found' } }, protocol.modern ? 404 : 200, corsHeaders);
  }

  return jsonNoStore({ ok: false, error: 'Not found' }, 404, corsHeaders);
}
