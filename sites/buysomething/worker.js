import {withMonitorOptOut} from '../../tools/fleet/mcp-liveness-optout.mjs';
import {withFleetAccount} from '../../tools/fleet-account/edge.mjs';
import {isAnalyticsPath, analyticsResponse} from '../../tools/fleet-analytics/edge.mjs';
import {scannerResponse, shieldHtml} from '../../tools/fleet-analytics/shield.mjs';
import {queueFleetGa4MpPurchase} from '../../tools/fleet-analytics/mp-purchase.mjs';
import { MCP_CLIENT_SIGNALS, mcpClientSignal } from "../getecoback/src/mcp-client-signal.mjs";
import { handleMcp, MCP_TOOLS, MCP_SERVER_VERSION, MCP_SERVER_NAME } from "./mcp.js";
import {
  validateScanTarget,
  analyzeExporterPage,
  compileBatchSpecHub,
  discoverProductUrls,
  pagesToBatchCsv,
  summarizeSitemapAudit,
  FREE_SITEMAP_AUDIT_LIMIT,
} from "./tradetwin-audit.js";
// buysomething(SourceRadar)worker:静态资产透传 + /e 事件白名单 + 服务端 pageview。
// 舰队模式(同 gridlings/gamesledger):所有 D1 写都 try/catch + waitUntil,埋点永不 500 页面。
// The last five are the human-verified funnel (2026-12-04): fixed names mirrored from
// fleet:funnel after a trusted interaction. Intent signals, never verified revenue.
const ALLOWED = new Set(["pick_open", "calc_use", "out_click", "search_use", "mcp_install_click", "tradetwin_action",
  "tool_use_verified", "scan_submit", "checkout_quote_click", "fiat_demand_click", "matrix_bridge_click"]);
const TRADETWIN_LABELS = new Set([
  "scan_own", "scan_demo", "autofill_own", "autocrawl_own", "sitemap_audit_own",
  "pack_own", "pack_demo", "export_own", "export_demo",
  "batch_free_own", "batch_free_demo", "batch_paid_own",
  "checkout_open", "checkout_quote", "checkout_verified",
  "fiat_demand", "pilot_intent", "playbook_copy",
]);

async function readBoundedText(res, maxBytes) {
  if (!res.body || typeof res.body.getReader !== "function") {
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
      try { await reader.cancel(); } catch (e) {}
      break;
    }
  }
  const merged = new Uint8Array(total);
  let offset = 0;
  for (const c of chunks) { merged.set(c, offset); offset += c.byteLength; }
  return new TextDecoder("utf-8", { fatal: false }).decode(merged);
}

async function fetchSafePublicText(startUrl, selfHost, maxBytes, timeoutMs) {
  let current = startUrl;
  for (let hop = 0; hop <= 3; hop++) {
    const check = validateScanTarget(current, selfHost);
    if (!check.ok) return { ok: false, code: check.code, message: check.message };
    const res = await fetch(check.url, {
      method: "GET",
      redirect: "manual",
      signal: AbortSignal.timeout(timeoutMs),
      headers: {
        "user-agent": "TradeTwinAuditBot/1.0 (+https://source.agiscorecard.com/tradetwin; public-spec-readiness-check)",
        "accept": "text/html,application/xhtml+xml,text/plain;q=0.9,*/*;q=0.1",
      },
    });
    if ([301, 302, 303, 307, 308].includes(res.status)) {
      const loc = res.headers.get("location");
      if (!loc || hop === 3) return { ok: false, code: "redirect_limit", message: "Target exceeded 3 redirects or returned an empty Location header." };
      try { current = new URL(loc, check.url).toString(); } catch { return { ok: false, code: "bad_redirect", message: "Redirect target is not a valid URL." }; }
      continue;
    }
    const ctype = (res.headers.get("content-type") || "").toLowerCase();
    if (res.status === 403 || res.status === 429 || res.status === 503 || res.status === 401) {
      return { ok: true, wafBlocked: true, status: res.status, finalUrl: check.url, origin: check.origin, text: "" };
    }
    if (!res.ok) {
      return { ok: false, code: "upstream_http_" + res.status, status: res.status, message: `Target returned HTTP ${res.status}.` };
    }
    if (ctype && !/text\/html|application\/xhtml\+xml|text\/plain|application\/xml|text\/xml/.test(ctype)) {
      return { ok: false, code: "unsupported_content_type", message: `Target returned non-HTML content-type (${ctype.split(";")[0]}).` };
    }
    const text = await readBoundedText(res, maxBytes);
    return { ok: true, wafBlocked: false, status: res.status, finalUrl: check.url, origin: check.origin, text };
  }
  return { ok: false, code: "redirect_limit", message: "Redirect limit reached." };
}

function uaClass(ua) {
  if (!ua) return "none";
  if (/bot|crawler|spider|slurp|scrap|crawl|fetch|monitor|uptime|lighthouse|pagespeed|preview|headless|phantom|selenium|puppeteer|playwright|curl|wget|python|java|go-http|okhttp|libwww|httpclient|http-client|axios|node-fetch|undici|^node$|^node\/|feed|rss|validator|archive|semrush|ahrefs|dataforseo|mj12|dotbot|bytespider|petalbot|applebot|amazonbot|facebookexternalhit|embedly|gptbot|chatgpt|oai-search|claude|perplexity|ccbot|google-extended|panscient|censys|inspect|shodan|expanse|masscan|zgrab|scan|probe/i.test(ua)) return "bot";
  if (/mozilla/i.test(ua)) return "human";
  return "other";
}

// UA 家族留痕(2026-09-12 舰队进化,从 agiscorecard 移植)。只存 UA 前 48 字符 + 分类 + 计数;
// 不存完整 UA、不存 IP、不存任何能指到个人的东西。用途只有一个:像 09-12 那次一样,事后能回答
// 「这 288 次 human 到底是谁」,而不是猜。此前只有 agi 留这个痕,同一只探针在这里会以「增长」入日报。
// 写失败静默——统计永远不能影响访问;表由 CREATE TABLE IF NOT EXISTS 幂等建好,缺表也只是丢审计行。
function auditUa(env, ctx, ua, cls) {
  const db = env.EV;
  if (!db) return;
  const p = db.prepare(
    "INSERT INTO ua_audit (day, ua_prefix, ua_class, hits) VALUES (date('now'), ?, ?, 1)" +
    " ON CONFLICT(day, ua_prefix, ua_class) DO UPDATE SET hits = hits + 1"
  ).bind((ua || "").slice(0, 48) || "(none)", cls).run().catch(() => {});
  if (ctx && ctx.waitUntil) ctx.waitUntil(p);
}

async function logRow(env, ctx, row) {
  if (!env.EV) return;
  const p = (async () => {
    try {
      await env.EV.prepare(
        "INSERT INTO ev (day, ts, name, label, value, path, ref, ua_class, country) VALUES (date('now'), datetime('now'), ?, ?, ?, ?, ?, ?, ?)"
      ).bind(row.name, row.label || "", row.value | 0, row.path || "", row.ref || "", row.ua_class || "", row.country || "").run();
    } catch (e) { /* analytics must never break the site */ }
  })();
  if (ctx && typeof ctx.waitUntil === "function") ctx.waitUntil(p);
  else await p;
}

const MCP_OUTCOMES = ["completed", "invalid_input", "unavailable"];
const MCP_TOOL_NAMES = new Set(MCP_TOOLS.map((t) => t.name));
const MCP_SIGNAL_NAMES = new Set([...MCP_CLIENT_SIGNALS, "operator", "indexer", "demo_or_probe"]);
const MCP_CI_OR_PROBE_UA =
  /buysomething-deploy-selfcheck-bot|deploy-selfcheck-bot|deploy-smoke-bot|agi-site-deploy-selfcheck|agi-site-fleet-mcp-usage|fleet[-_]?analytics[-_]?probe|fleet-qa-mcp-audit|getecoback-ci|bpj-ci-selftest|crawlprobe|github-actions/i;

function hasXProbe(request) {
  const v = (request.headers.get("x-probe") || "").trim().toLowerCase();
  return v !== "" && v !== "0" && v !== "false";
}

function hasQaFlag(raw, baseOrigin = "https://source.agiscorecard.com") {
  if (!raw) return false;
  try {
    const u = raw instanceof URL ? raw : new URL(String(raw), baseOrigin);
    if (u.pathname.startsWith("/__ci")) return true;
    const q = u.searchParams;
    const truthyFlag = (k) => q.has(k) && !["0", "false"].includes((q.get(k) || "").toLowerCase());
    return (
      truthyFlag("ci") ||
      truthyFlag("__ci") ||
      truthyFlag("ci_audit") ||
      truthyFlag("qa") ||
      truthyFlag("__qa") ||
      truthyFlag("__probe") ||
      (q.get("utm_source") || "").toLowerCase() === "verify"
    );
  } catch {
    return /(?:^|[?&])(?:ci|__ci|ci_audit|qa|__qa|__probe)(?:=|&|$)|(?:^|[?&])utm_source=verify(?:&|$)/i.test(String(raw));
  }
}

function sanitizeReferer(raw) {
  if (!raw) return "";
  const s = String(raw).trim();
  if (!s) return "";
  try {
    const u = new URL(s);
    if (u.protocol !== "https:" && u.protocol !== "http:") return "";
    return (u.origin + u.pathname).slice(0, 120);
  } catch {
    return s
      .split("?")[0]
      .split("#")[0]
      .replace(/^([a-z][a-z0-9+.-]*:\/\/)[^/@]+@/i, "$1")
      .slice(0, 120);
  }
}

function sanitizeEventPath(raw, baseOrigin = "https://source.agiscorecard.com") {
  if (!raw) return "";
  const s = String(raw).trim();
  if (!s) return "";
  try {
    return new URL(s, baseOrigin).pathname.slice(0, 80);
  } catch {
    return s.split("?")[0].split("#")[0].slice(0, 80);
  }
}

function isMcpExcluded(request, url, clientInfo) {
  const h = request.headers;
  const ua = h.get("user-agent") || "";
  const ciName = clientInfo && typeof clientInfo === "object" && typeof clientInfo.name === "string" ? clientInfo.name : "";
  return (
    h.get("dnt") === "1" ||
    h.get("sec-gpc") === "1" ||
    hasXProbe(request) ||
    hasQaFlag(url, url.origin) ||
    hasQaFlag(h.get("referer") || "", url.origin) ||
    MCP_CI_OR_PROBE_UA.test(ua) ||
    MCP_CI_OR_PROBE_UA.test(ciName)
  );
}

function classifyMcpCallerSignal(request, url, clientInfo) {
  if (isMcpExcluded(request, url, clientInfo)) return null;
  const ua = request.headers.get("user-agent") || "";
  if (/indexer|crawler|collector|census|verifier|mcp-audit|sentineloracle|uptime|spider/i.test(ua)) return "indexer";
  if (url.searchParams.get("demo") === "1" || /smoke|probe|test-fixture|headless/i.test(ua)) return "demo_or_probe";
  const sig = mcpClientSignal(clientInfo, ua);
  if (sig !== "unknown") return sig;
  if (/^(?:curl|wget|httpie|python(?:-requests|-httpx)?|node(?:-fetch)?|undici|go-http-client|libwww|okhttp|postmanruntime)\b/i.test(ua)) {
    return "operator";
  }
  return "unknown";
}

const MCP_UNSUPPORTED_ROUTES = [
  "GET /api/mcp (server descriptor discovery; not a tool invocation)",
  "POST /api/mcp initialize, ping, notifications/*, tools/list, prompts/list, resources/list (protocol handshake and discovery metadata)",
  "POST /api/mcp resources/read and GET /api/mcp/resource/<name> (static JSON resource reads; tracked separately in /api/pulse mcp_call, not tool outcomes)",
  "Unknown tool names or unsupported HTTP methods returning 404/-32601/-32602 (dropped before storage to prevent arbitrary caller strings in telemetry)",
];

export async function mcpUsageResponse(db, now = new Date(), cacheControl = "public, max-age=3600") {
  const generated = now.toISOString();
  const endExclusive = generated.slice(0, 10);
  const endUtc = new Date(endExclusive + "T00:00:00.000Z");
  const startUtc = new Date(endUtc);
  startUtc.setUTCDate(startUtc.getUTCDate() - 28);
  const window = {
    start: startUtc.toISOString().slice(0, 10),
    end_exclusive: endExclusive,
    days: 28,
    timezone: "UTC",
  };
  const baseHeaders = {
    "content-type": "application/json; charset=utf-8",
    "x-robots-tag": "noindex",
    "access-control-allow-origin": "*",
  };
  const noStoreHeaders = { ...baseHeaders, "cache-control": "no-store" };
  if (!db) {
    return new Response(
      JSON.stringify({
        ok: false,
        server: MCP_SERVER_NAME,
        version: MCP_SERVER_VERSION,
        generated,
        window,
        groups: null,
        summary_28d: null,
        first_observed_day: null,
        authenticated_principals: null,
        unsupported_routes: MCP_UNSUPPORTED_ROUTES,
        error: "Measurement unavailable",
      }),
      { status: 503, headers: noStoreHeaders }
    );
  }
  try {
    const eventNames = MCP_OUTCOMES.map((o) => "mcp_tool_" + o);
    const q = await db
      .prepare(
        "SELECT day, name, label, ua_class, COUNT(*) AS n FROM ev " +
          "WHERE name IN (?, ?, ?) AND path = '/api/mcp' AND day >= ? AND day < ? " +
          "GROUP BY day, name, label, ua_class ORDER BY day, name, label, ua_class"
      )
      .bind(...eventNames, window.start, window.end_exclusive)
      .all();
    const rawResults = q && Array.isArray(q.results) ? q.results : [];
    const groups = [];
    const by_outcome = { completed: 0, invalid_input: 0, unavailable: 0 };
    const by_caller_signal = {};
    const by_tool = {};
    let total_calls = 0;
    for (const r of rawResults) {
      const day = String((r && r.day) || "");
      if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || day < window.start || day >= window.end_exclusive) continue;
      const idx = eventNames.indexOf(String((r && r.name) || ""));
      const outcome = idx >= 0 ? MCP_OUTCOMES[idx] : "";
      const rawLabel = String((r && r.label) || "");
      const tool = rawLabel.startsWith("tool:") ? rawLabel.slice(5) : "";
      const signal = String((r && r.ua_class) || "");
      const calls = (r && r.n) | 0;
      if (!outcome || !MCP_TOOL_NAMES.has(tool) || !MCP_SIGNAL_NAMES.has(signal) || calls <= 0) continue;
      groups.push({ day, tool, outcome, caller_signal: signal, calls });
      total_calls += calls;
      by_outcome[outcome] = (by_outcome[outcome] || 0) + calls;
      by_caller_signal[signal] = (by_caller_signal[signal] || 0) + calls;
      by_tool[tool] = (by_tool[tool] || 0) + calls;
    }
    return new Response(
      JSON.stringify({
        ok: true,
        server: MCP_SERVER_NAME,
        version: MCP_SERVER_VERSION,
        generated,
        window,
        groups,
        summary_28d: { total_calls, by_outcome, by_caller_signal, by_tool },
        first_observed_day: groups.length ? groups[0].day : null,
        authenticated_principals: null,
        unsupported_routes: MCP_UNSUPPORTED_ROUTES,
        limitations:
          "Recognized tool-call outcomes only across 28 complete UTC days (partial current UTC day excluded). Keyless server: authenticated_principals is null. client_info:* is self-declared JSON-RPC metadata and user_agent:* is a leading User-Agent product heuristic; neither establishes verified people, unique users, referring websites, retention, or revenue. CI, QA, DNT, Sec-GPC, X-Probe, and FleetAnalyticsProbe requests are excluded (0 rows). Operator, indexer, and demo_or_probe rows are separated from unknown/client signals. Calls returning isError (missing duty rates, SSRF-blocked URLs, >50 SKUs, or 4-50 SKU free-tier batch_unlock_required previews) are counted under invalid_input, never completed. Structured mcp_tool_* logging began in v1.3.0 (2026-12-02); earlier legacy mcp_call shape counts remain in /api/pulse and are excluded here.",
      }),
      { status: 200, headers: { ...baseHeaders, "cache-control": cacheControl } }
    );
  } catch {
    return new Response(
      JSON.stringify({
        ok: false,
        server: MCP_SERVER_NAME,
        version: MCP_SERVER_VERSION,
        generated,
        window,
        groups: null,
        summary_28d: null,
        first_observed_day: null,
        authenticated_principals: null,
        unsupported_routes: MCP_UNSUPPORTED_ROUTES,
        error: "Measurement unavailable",
      }),
      { status: 503, headers: noStoreHeaders }
    );
  }
}

// ── Opportunity packs (2026-09-13, owner: 付费的包 → 营收) ──────────────────────────
// Stripe Payment Link → Stripe webhook here → order row + HMAC token → gated pack JSON.
// Zero PII: we store the Stripe session id, event id, amount and week — never an email.
// Fails closed: without PACK_TOKEN_SECRET / STRIPE_WEBHOOK_SECRET every paid route is 503.
const enc = new TextEncoder();
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
async function hmacHex(secret, msg) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, enc.encode(msg)));
}
function tEqual(a, b) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; }
async function stripeVerify(secret, header, raw) {
  const parts = Object.fromEntries(String(header || "").split(",").map((p) => p.split("=")).filter((p) => p.length === 2));
  if (!parts.t || !parts.v1) return false;
  const age = Math.abs(Math.floor(Date.now() / 1000) - Number(parts.t));
  if (!Number.isFinite(age) || age > 300) return false;
  return tEqual(await hmacHex(secret, `${parts.t}.${raw}`), parts.v1);
}
async function creemVerify(secret, header, raw) {
  const sig = String(header || "").trim().replace(/^sha256=/i, "").toLowerCase();
  if (!/^[a-f0-9]{64}$/.test(sig)) return false;
  return tEqual(await hmacHex(secret, raw), sig);
}
const CREEM_SKU_PRODUCTS = {
  tradetwin: {
    productId: "prod_4ZO9peMeuljWapzBTvjLpa",
    productUrl: "https://www.creem.io/product/prod_4ZO9peMeuljWapzBTvjLpa",
    successPath: "/delivery/tradetwin-pack",
    expectedCents: 3900,
  },
  pack: {
    productId: "prod_3B8Y0pHvBSRI0Thk0Kmcm8",
    productUrl: "https://www.creem.io/product/prod_3B8Y0pHvBSRI0Thk0Kmcm8",
    successPath: "/packs-thanks",
    expectedCents: 2900,
  },
};
function creemApiBase(env) {
  return String(env.CREEM_TEST_MODE || "").toLowerCase() === "true"
    ? "https://test-api.creem.io"
    : "https://api.creem.io";
}
async function verifyCreemCheckoutViaApi(env, checkoutId, expectedProductId, expectedCents) {
  const apiKey = String(env.CREEM_API_KEY || "").trim();
  const cleanId = String(checkoutId || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
  if (!apiKey || !cleanId || !cleanId.startsWith("ch_")) return null;
  try {
    const res = await fetch(`${creemApiBase(env)}/v1/checkouts?checkout_id=${encodeURIComponent(cleanId)}`, {
      method: "GET",
      headers: { "x-api-key": apiKey, accept: "application/json" },
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) return null;
    const j = await res.json();
    const order = (j && j.order) || {};
    const status = String((j && j.status) || order.status || "").toLowerCase();
    if (!["completed", "paid", "succeeded"].includes(status)) return null;
    const prodId = String(
      (j && j.product && typeof j.product === "object" ? j.product.id : j && j.product) ||
      (j && j.product_id) ||
      (order && order.product) ||
      ""
    );
    if (expectedProductId && prodId !== expectedProductId) return null;
    const amountCents = Number(order.amount || (j && j.amount) || 0);
    const subTotal = Number(order.sub_total || 0);
    if (!Number.isFinite(amountCents) || amountCents <= 0) return null;
    if (expectedCents > 0 && amountCents !== expectedCents && subTotal !== expectedCents) return null;
    const currency = String(order.currency || (j && j.currency) || "USD").toUpperCase();
    return {
      session: cleanId,
      eventId: String(order.id || cleanId).slice(0, 80),
      amountStr: `${amountCents} ${currency}`,
    };
  } catch {
    return null;
  }
}
const jsonNoStore = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", "access-control-allow-origin": "*" } });
async function ensurePackTable(env) {
  await env.EV.prepare("CREATE TABLE IF NOT EXISTS pack_orders (session TEXT PRIMARY KEY, event_id TEXT, paid_at TEXT, amount TEXT, week TEXT, refunded INTEGER DEFAULT 0)").run();
}
// token = <session>.<hmac(secret, session)>; verified statelessly, then the order row must exist and not be refunded.
async function packToken(env, session) { return `${session}.${await hmacHex(env.PACK_TOKEN_SECRET, session)}`; }
async function packTokenValid(env, token) {
  const i = String(token || "").lastIndexOf(".");
  if (i < 1) return false;
  const session = token.slice(0, i), sig = token.slice(i + 1);
  if (!tEqual(sig, await hmacHex(env.PACK_TOKEN_SECRET, session))) return false;
  const row = await env.EV.prepare("SELECT refunded FROM pack_orders WHERE session = ?").bind(session).first().catch(() => null);
  return !!row && !row.refunded;
}
const PACK_PUBLIC = new Set(["/packs/index.json", "/packs/sample.json", "/packs/history-changelog.json"]);

// ── TradeTwin 50-SKU Batch Pass Checkout (BSC BEP-20 USDT + Stripe / Creem HMAC, zero PII, fail-closed) ──
const TT_BSC_USDT_CONTRACT = "0x55d398326f99059ff775485246999027b3197955";
const TT_BSC_CHAIN_ID = 56;
const TT_BSC_DECIMALS = 18;
const TT_TRANSFER_TOPIC = "ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";
// Disjoint micro-USDT partition: 39.000001–39.009999 USDT (never collides with 9.00xxxx–9.03xxxx memberships or 49.00xxxx ads).
const TT_QUOTE_BASE_UNITS = 39000000;
const TT_QUOTE_MAX_UNITS = 39010000;
const TT_DEFAULT_BSC_RPCS = ["https://rpc-bsc.48.club", "https://bsc-dataseed.binance.org"];

const jsonPrivateNoStore = (o, status = 200) =>
  new Response(JSON.stringify(o), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "private, no-store",
      "x-robots-tag": "noindex, nofollow",
      "referrer-policy": "no-referrer",
    },
  });

async function sha256Hex(s) {
  return hex(await crypto.subtle.digest("SHA-256", enc.encode(String(s || ""))));
}

function formatMicroUsdt(units) {
  const n = Number(units);
  return `${Math.floor(n / 1000000)}.${String(n % 1000000).padStart(6, "0")}`;
}

function tradetwinCheckoutState(env) {
  const tokenSecretOk = typeof env.TRADETWIN_TOKEN_SECRET === "string" && env.TRADETWIN_TOKEN_SECRET.trim().length >= 32;
  const cardConfigured = !!(env.TRADETWIN_PAYMENT_LINK && (env.TRADETWIN_WEBHOOK_SECRET || env.CREEM_API_KEY) && tokenSecretOk);
  const wallet = String(env.TRADETWIN_WALLET || "").trim();
  const walletOk = /^0x[0-9a-fA-F]{40}$/.test(wallet) && !/^0x0{40}$/i.test(wallet);
  const web3Configured = !!(env.EV && tokenSecretOk && walletOk);
  return {
    configured: cardConfigured || web3Configured,
    cardConfigured,
    web3Configured,
    walletLower: walletOk ? wallet.toLowerCase() : "",
  };
}

async function ensureTradeTwinTable(env) {
  await env.EV.prepare("CREATE TABLE IF NOT EXISTS tradetwin_orders (session TEXT PRIMARY KEY, provider TEXT, event_id TEXT, paid_at TEXT, amount TEXT, refunded INTEGER DEFAULT 0)").run();
}

async function ensureTradeTwinWeb3Tables(env) {
  await ensureTradeTwinTable(env);
  const stmts = [
    `CREATE TABLE IF NOT EXISTS tradetwin_web3_quotes (
      order_id TEXT PRIMARY KEY,
      chain TEXT NOT NULL,
      recipient TEXT NOT NULL,
      contract TEXT NOT NULL,
      amount_units INTEGER NOT NULL UNIQUE CHECK(amount_units > 39000000 AND amount_units < 39010000),
      created INTEGER NOT NULL,
      expires INTEGER NOT NULL,
      cursor_block INTEGER NOT NULL,
      checked_at INTEGER NOT NULL DEFAULT 0,
      state TEXT NOT NULL DEFAULT 'pending',
      tx TEXT
    )`,
    `CREATE TABLE IF NOT EXISTS tradetwin_chain_receipts (
      chain TEXT NOT NULL,
      tx TEXT NOT NULL,
      order_id TEXT NOT NULL UNIQUE,
      block INTEGER NOT NULL,
      amount_units INTEGER NOT NULL,
      created INTEGER NOT NULL,
      PRIMARY KEY(chain, tx)
    )`,
    `CREATE TABLE IF NOT EXISTS tradetwin_web3_limits (
      k TEXT PRIMARY KEY,
      n INTEGER NOT NULL
    )`,
  ];
  if (typeof env.EV.batch === "function") {
    await env.EV.batch(stmts.map((s) => env.EV.prepare(s)));
  } else {
    for (const s of stmts) await env.EV.prepare(s).run();
  }
}

function parseHexNumber(x) {
  if (!/^0x[0-9a-f]+$/i.test(String(x || ""))) throw new Error("chain_unavailable");
  const n = Number(BigInt(x));
  if (!Number.isSafeInteger(n)) throw new Error("chain_unavailable");
  return n;
}

async function callBscRpc(env, method, params = []) {
  const candidates = [];
  if (env.TRADETWIN_BSC_RPC_URL && /^https:\/\//i.test(String(env.TRADETWIN_BSC_RPC_URL))) {
    candidates.push(String(env.TRADETWIN_BSC_RPC_URL).trim());
  }
  for (const u of TT_DEFAULT_BSC_RPCS) {
    if (!candidates.includes(u)) candidates.push(u);
  }
  let lastErr = null;
  for (const rpcUrl of candidates) {
    try {
      const r = await fetch(rpcUrl, {
        method: "POST",
        redirect: "manual",
        signal: AbortSignal.timeout(8000),
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }),
      });
      if (!r.ok) throw new Error("rpc_http_" + r.status);
      const j = await r.json();
      if (!j || j.error || j.Error || !("result" in j)) throw new Error("rpc_rejected");
      return j.result;
    } catch (err) {
      lastErr = err;
    }
  }
  throw lastErr || new Error("chain_unavailable");
}

async function probeBscFinalizedHead(env) {
  const nowSec = Math.floor(Date.now() / 1000);
  if (parseHexNumber(await callBscRpc(env, "eth_chainId")) !== TT_BSC_CHAIN_ID) {
    throw new Error("wrong_chain");
  }
  const decHex = await callBscRpc(env, "eth_call", [{ to: TT_BSC_USDT_CONTRACT, data: "0x313ce567" }, "latest"]);
  if (parseHexNumber(decHex) !== TT_BSC_DECIMALS) {
    throw new Error("token_precision");
  }
  const blk = await callBscRpc(env, "eth_getBlockByNumber", ["finalized", false]);
  if (!blk || Math.abs(nowSec - parseHexNumber(blk.timestamp)) > 1800) {
    throw new Error("chain_unavailable");
  }
  return parseHexNumber(blk.number);
}

function matchesUsdtTransferLog(log, recipientLower, amountUnits) {
  const clean = (v) => String(v || "").toLowerCase().replace(/^0x/, "");
  if (
    !log ||
    log.removed ||
    clean(log.address) !== clean(TT_BSC_USDT_CONTRACT) ||
    !Array.isArray(log.topics) ||
    log.topics.length !== 3 ||
    clean(log.topics[0]) !== TT_TRANSFER_TOPIC ||
    clean(log.topics[2]) !== clean(recipientLower).padStart(64, "0") ||
    !/^[0-9a-f]{64}$/.test(clean(log.data))
  ) {
    return false;
  }
  return BigInt("0x" + clean(log.data)) === BigInt(amountUnits) * 1000000000000n;
}

async function tradetwinToken(env, session) {
  return `tt_${session}.${await hmacHex(env.TRADETWIN_TOKEN_SECRET, "tradetwin:" + session)}`;
}
async function tradetwinTokenValid(env, token) {
  if (!env.TRADETWIN_TOKEN_SECRET || !env.EV) return false;
  const raw = String(token || "").trim();
  if (!raw.startsWith("tt_")) return false;
  const body = raw.slice(3);
  const i = body.lastIndexOf(".");
  if (i < 1) return false;
  const session = body.slice(0, i), sig = body.slice(i + 1);
  if (!tEqual(sig, await hmacHex(env.TRADETWIN_TOKEN_SECRET, "tradetwin:" + session))) return false;
  const row = await env.EV.prepare("SELECT refunded FROM tradetwin_orders WHERE session = ?").bind(session).first().catch(() => null);
  return !!row && !row.refunded;
}

// 引荐来源分类(2026-09-15「舰队相互学习」):tools/fleet/ref_sources.txt 是唯一权威,
// 每个 worker 里的字面量必须与它逐字相同——check_ref_sources.py 挂在 fleet-heartbeat 上断言,
// 漂了就走 GitHub 失败邮件。教训与 bot_ua.txt 同源:各自演化的分类器 = 各站台账不可比。
// 读的是已入库的来源域名,出的仍是聚合计数:无路径、无国家、无 UA、无行级数据。
const REF_SRC = "self:pages.dev|workers.dev;;ai:chatgpt|chat.openai|perplexity|claude.ai|copilot.microsoft|copilot.cloud.microsoft|copilot|gemini.google|you.com|kagi|poe.com|mistral|deepseek|kimi|doubao|yiyan.baidu|yiyan|metaso|phind|felo.ai|genspark|monica.im|tiangong|chatglm|moonshot;;search:google.|bing.|duckduckgo|search.yahoo|yahoo.co|ecosia|yandex|baidu.|sogou|so.com|startpage|brave.com|qwant|naver|seznam|petalsearch|mojeek|lycos|ask.com;;fleet:agiscorecard.com|getecoback.com|baipiaoji.com|thedollscout.com;;social:t.co|twitter.com|x.com|reddit.com|facebook|instagram|linkedin|lnkd.in|news.ycombinator|producthunt|weibo|zhihu|douban|xiaohongshu|telegram|t.me|pinterest|youtube|tiktok|douyin|discord|substack|medium.com|tumblr|vk.com|line.me|whatsapp|quora|mastodon|bsky";
const srcHost = (r) => {
  let h = String(r == null ? "" : r).trim().toLowerCase();
  if (!h) return "";
  h = h.replace(/^[a-z][a-z0-9+.-]*:\/\//, "");
  h = h.split("/")[0].split("?")[0].split("#")[0].split("@").pop().split(":")[0];
  return h.replace(/^www\./, "");
};
// self 只认完全相同的主机名:play.agiscorecard.com 对主域是兄弟站(fleet),不是自己。
const srcBucket = (host, self) => {
  if (!host) return "direct";
  if (self && host === self) return "self";
  // 标签对齐 + 尾部只许 TLD 段。两个方向的错都真发生过:裸 includes 会把 netflix.com
  // 判成 x.com(social);只做前缀对齐又会把 agiscorecard.com.spam.example 判成 fleet
  // ——那正是引荐垃圾的常见形状。
  const tld = (rest) => rest === "" || rest.split(".").every((l) => l.length > 0 && l.length <= 4 && /^[a-z]+$/.test(l));
  const dotted = "." + host;
  for (const grp of REF_SRC.split(";;")) {
    const i = grp.indexOf(":");
    for (const t of grp.slice(i + 1).split("|")) {
      if (!t) continue;
      const at = dotted.indexOf("." + t);
      if (at < 0) continue;
      let rest = dotted.slice(at + t.length + 1);
      if (rest.startsWith(".")) rest = rest.slice(1);
      if (tld(rest)) return grp.slice(0, i);
    }
  }
  return "other";
};
// ── 机器面调用的分类(2026-09-24 复盘产物)──────────────────────────────────────
// 09-17→09-24 的读数里 80 次 mcp_call 有 58 次是我们自己(部署自检 45 + 沙箱手测 curl 13),
// 而 22 次第三方全部是空参数的采集器。把"我们自己"和"手动 curl"混进同一个数字里,
// 任何"机器面有人用"的说法都不可证伪。所以分类写死在这里,并与 tools/fleet/mcp_usage.py
// 逐字相同:ci = 本仓的自检机器人;operator = 裸 curl/wget 之类(可能是我们,也可能是有人手戳,
// 两者都不算需求);indexer = 自报家门的 MCP 采集/审计/普查器;other = 其余,唯一算需求的一档。
// **with_args 只数 other 档**——带着自己参数来的调用才是使用,空参数是探测。
function mcpClass(ua) {
  const u = String(ua || "");
  if (/deploy-selfcheck-bot|deploy-smoke-bot|getecoback-ci|bpj-ci-selftest|crawlprobe/i.test(u)) return "ci";
  if (/^(curl|wget|httpie|python-requests|node|go-http-client|libwww|okhttp)\b/i.test(u) || u === "") return "operator";
  if (/collector|audit|census|verifier|index|prove|probe|research|crawler|spider|bot\b|bot\/|mcp\/\d/i.test(u)) return "indexer";
  return "other";
}

// D1 读预算(2026-09-25 事故:免费档每日 500 万行读取被打满,全舰队 D1 读失败到午夜)。
// 聚合端点从 Cache API 出,按 URL + 部署版本做键,TTL 秒;错误响应永不入缓存。
// 此前的 `cache-control: public, max-age=3600` 只对浏览器有效——Cloudflare 不会仅凭它缓存 Worker 响应,
// 每次轮询都重跑全部扫描。
async function cachedJson(request, env, ctx, ttl, compute, params = []) {
  const cache = typeof caches !== "undefined" ? caches.default : null;
  if (!cache) return compute();
  const u = new URL(request.url);
  const version = (env.CF_VERSION_METADATA && env.CF_VERSION_METADATA.id) || env.CF_PAGES_COMMIT_SHA || "dev";
  const qs = params.map((p) => p + "=" + encodeURIComponent(u.searchParams.get(p) || "")).join("&");
  const key = new Request(u.origin + u.pathname + "?v=" + encodeURIComponent(version) + (qs ? "&" + qs : ""), { method: "GET" });
  const hit = await cache.match(key);
  if (hit) return hit;
  const res = await compute();
  if (res.ok && res.headers.get("cache-control") !== "no-store") {
    const stored = new Response(res.clone().body, res);
    stored.headers.set("cache-control", "public, max-age=" + ttl);
    stored.headers.set("x-fleet-cache", "store");
    if (ctx && ctx.waitUntil) ctx.waitUntil(cache.put(key, stored)); else await cache.put(key, stored);
  }
  return res;
}

// /api/pulse 的 AI 引荐主机判定。2026-09-26 之前是 SQL 里 15 个 `ref LIKE '%x%'`(SQLite LIKE 对 ASCII
// 不分大小写),现在同一份 GROUP BY ref 结果在 worker 里判,省掉一次全窗扫描;子串表逐字照抄,口径不变。
// 与 tools/fleet/ai_referrals.py 的主机表同源;by_source 的 ai 桶另按 REF_SRC 分,两者故意不合并。
const AI_HOST_LIKE = ["chatgpt", "chat.openai", "perplexity", "claude.ai", "copilot", "gemini.google", "you.com", "kagi", "poe.com", "mistral", "deepseek", "kimi", "doubao", "yiyan", "metaso"];
const aiHostHit = (ref) => { const r = String(ref).toLowerCase(); return AI_HOST_LIKE.some((t) => r.includes(t)); };

const fleetWrappedWorker = {
  async fetch(request, env, ctx) {
    // The isolated analytics document must not create a second first-party visit.
    if (isAnalyticsPath(new URL(request.url).pathname)) return analyticsResponse(request, env);
    // Analytics Shield: constant cacheable 404 for vulnerability-scanner paths.
    const scanned = scannerResponse(request);
    if (scanned) return scanned;
    const url = new URL(request.url);

    // Beacon truth test (PRD P0-1): the deploy self-check POSTs /e with label "__ci" and reads it back here.
    // Aggregate count only; CI rows are excluded from /api/pop by label below.
    if (url.pathname === "/api/selftest" && request.method === "GET") {
      const label = (url.searchParams.get("label") || "").slice(0, 40);
      if (!label || !env.EV) return jsonNoStore({ ok: false, error: "no label or no db" }, 400);
      try {
        // 2026-09-26 D1 读预算:只看最近 500 行(id 是 AUTOINCREMENT 主键)。自检只需看见自己刚写的那一行。
        const r = await env.EV.prepare("SELECT COUNT(*) n FROM ev WHERE id > (SELECT MAX(id) FROM ev) - 500 AND label = ? AND day >= date('now','-2 days')").bind(label).first();
        return jsonNoStore({ ok: true, label, n: (r && r.n) | 0 });
      } catch (e) { return jsonNoStore({ ok: false, error: "query_failed" }, 500); }
    }

    // Server-side Creem Live checkout creator (redirects 302 to checkout_url with exact success_url; falls back to hosted product page).
    if (url.pathname === "/api/creem/checkout" && request.method === "GET") {
      const sku = String(url.searchParams.get("sku") || "tradetwin").toLowerCase();
      const cfg = CREEM_SKU_PRODUCTS[sku];
      if (!cfg) return jsonNoStore({ ok: false, code: "unknown_sku" }, 400);
      if (!env.CREEM_API_KEY) return jsonNoStore({ ok: false, code: "not_configured" }, 503);
      const ckUa = request.headers.get("user-agent") || "";
      const ckCls = uaClass(ckUa);
      const rawRef = request.headers.get("referer") || "";
      const secPurpose = (
        request.headers.get("sec-purpose") ||
        request.headers.get("purpose") ||
        request.headers.get("x-moz") ||
        ""
      ).toLowerCase();
      const secFetchMode = (request.headers.get("sec-fetch-mode") || "").trim().toLowerCase();
      const secFetchDest = (request.headers.get("sec-fetch-dest") || "").trim().toLowerCase();
      const isPrefetchOrBackground =
        secPurpose.includes("prefetch") ||
        secPurpose.includes("preview") ||
        secPurpose.includes("prerender") ||
        (secFetchMode !== "" && secFetchMode !== "navigate") ||
        (secFetchDest !== "" && secFetchDest !== "document");
      const isExcluded = hasQaFlag(url) || hasQaFlag(rawRef) || isMcpExcluded(request, url);
      const isGenuineHuman = ckCls === "human" && !isExcluded && !isPrefetchOrBackground;
      let targetUrl = cfg.productUrl;
      if (isGenuineHuman) {
        try {
          const res = await fetch(`${creemApiBase(env)}/v1/checkouts`, {
            method: "POST",
            headers: {
              "content-type": "application/json",
              "x-api-key": String(env.CREEM_API_KEY).trim(),
              accept: "application/json",
            },
            body: JSON.stringify({
              product_id: cfg.productId,
              success_url: url.origin + cfg.successPath,
            }),
            signal: AbortSignal.timeout(8000),
          });
          if (res.ok) {
            const j = await res.json();
            if (j && typeof j.checkout_url === "string" && /^https:\/\/[a-z0-9.-]*creem\.io\//i.test(j.checkout_url)) {
              targetUrl = j.checkout_url;
            }
          }
        } catch {}
        let ckPath = "/api/creem/checkout";
        if (rawRef) {
          try {
            const ru = new URL(rawRef);
            if (ru.hostname === url.hostname) {
              ckPath = sanitizeEventPath(ru.pathname, url.origin) || "/api/creem/checkout";
            }
          } catch {}
        }
        await logRow(env, ctx, {
          name: "creem_checkout_click",
          label: sku,
          value: 0,
          path: ckPath,
          ref: sanitizeReferer(rawRef),
          ua_class: ckCls,
          country: (request.cf && request.cf.country) || "",
        });
      }
      return new Response(null, {
        status: 302,
        headers: {
          location: targetUrl,
          "cache-control": "private, no-store",
          "x-robots-tag": "noindex, nofollow",
          "referrer-policy": "no-referrer",
        },
      });
    }

    // Public status for the sales page: is checkout configured, what does it cost, which week is current.
    if (url.pathname === "/api/pack/status" && request.method === "GET") {
      let latest = null;
      try { const r = await env.ASSETS.fetch(new Request(url.origin + "/packs/index.json")); if (r.ok) latest = (await r.json()).latest || null; } catch (e) {}
      const packAuthOk = !!(env.PACK_WEBHOOK_SECRET || env.STRIPE_WEBHOOK_SECRET || env.TRADETWIN_WEBHOOK_SECRET || env.CREEM_API_KEY);
      const configured = !!(env.PACK_PAYMENT_LINK && packAuthOk && env.PACK_TOKEN_SECRET);
      return jsonNoStore({
        ok: true,
        configured,
        rails: { card_checkout: configured },
        payment_link: configured ? env.PACK_PAYMENT_LINK : null,
        price_cents: Number(env.PACK_PRICE_CENTS || 2900) || null,
        currency: env.PACK_CURRENCY || "USD",
        latest,
      });
    }

    // Dual-provider Stripe / Creem HMAC webhook → paid. Idempotent on session id; amount & SKU validated.
    if (url.pathname === "/api/pack/webhook" && request.method === "POST") {
      const whSecret = env.PACK_WEBHOOK_SECRET || env.STRIPE_WEBHOOK_SECRET || env.TRADETWIN_WEBHOOK_SECRET;
      if (!whSecret || !env.PACK_TOKEN_SECRET || !env.EV) return jsonNoStore({ ok: false, code: "not_configured" }, 503);
      const raw = await readBoundedText(request, 200000);
      const stripeSig = request.headers.get("Stripe-Signature");
      const creemSig = request.headers.get("creem-signature") || request.headers.get("x-creem-signature");
      let provider = "";
      if (stripeSig && (await stripeVerify(whSecret, stripeSig, raw).catch(() => false))) {
        provider = "stripe";
      } else if (creemSig && (await creemVerify(whSecret, creemSig, raw).catch(() => false))) {
        provider = "creem";
      } else {
        return jsonNoStore({ ok: false, code: "badsig" }, 400);
      }
      let ev; try { ev = JSON.parse(raw); } catch (e) { return jsonNoStore({ ok: false, code: "badjson" }, 400); }
      let session = "";
      let eventId = String(ev.id || ev.event_id || "").slice(0, 80);
      let amountCents = 0;
      let subTotal = 0;
      let currency = "USD";
      if (provider === "stripe") {
        if (ev.type !== "checkout.session.completed") return jsonNoStore({ ok: true, code: "ignored" });
        const so = (ev.data && ev.data.object) || {};
        session = String(so.id || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
        if (so.payment_status && so.payment_status !== "paid") return jsonNoStore({ ok: true, code: "unpaid" });
        amountCents = Number(so.amount_total || 0);
        currency = String(so.currency || "USD").toUpperCase();
      } else {
        const evType = String(ev.eventType || ev.type || "");
        if (evType !== "checkout.completed" && evType !== "order.paid") return jsonNoStore({ ok: true, code: "ignored" });
        const obj = ev.object || (ev.data && ev.data.object) || {};
        const order = obj.order || obj;
        const prodId = String((obj.product && typeof obj.product === "object" ? obj.product.id : obj.product) || order.product || "");
        if (prodId && prodId === CREEM_SKU_PRODUCTS.tradetwin.productId) return jsonNoStore({ ok: true, code: "ignored_other_sku" });
        const status = String(obj.status || order.status || "").toLowerCase();
        if (status && !["completed", "paid", "succeeded"].includes(status)) return jsonNoStore({ ok: true, code: "unpaid" });
        session = String(obj.id || order.id || obj.checkout_id || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
        amountCents = Number(order.amount || obj.amount || 0);
        subTotal = Number(order.sub_total || 0);
        currency = String(order.currency || obj.currency || "USD").toUpperCase();
      }
      if (!session) return jsonNoStore({ ok: true, code: "nosession" });
      const want = Number(env.PACK_PRICE_CENTS || 0);
      if (want && amountCents > 0 && amountCents !== want && subTotal !== want) return jsonNoStore({ ok: true, code: "amount_mismatch" });
      try {
        await ensurePackTable(env);
        let week = null;
        try { const r = await env.ASSETS.fetch(new Request(url.origin + "/packs/index.json")); if (r.ok) week = (await r.json()).latest || null; } catch (e) {}
        const amount = amountCents > 0 ? `${amountCents} ${currency}` : currency;
        const ins = await env.EV.prepare("INSERT OR IGNORE INTO pack_orders (session, event_id, paid_at, amount, week) VALUES (?,?,?,?,?)")
          .bind(session, eventId, new Date().toISOString(), amount, week).run();
        logRow(env, ctx, { name: "pack_paid", label: week || provider, value: 0, path: "/api/pack/webhook", ref: "", ua_class: "human", country: "" });
        if ((ins?.meta?.changes ?? 1) > 0) {
          const effCents = amountCents > 0 ? amountCents : Number(env.PACK_PRICE_CENTS || CREEM_SKU_PRODUCTS.pack.expectedCents);
          queueFleetGa4MpPurchase(ctx, {
            measurementId: env.GA4_MEASUREMENT_ID || "G-0Z9Z1D3R98",
            apiSecret: env.GA4_MP_API_SECRET,
            transactionId: session,
            value: Number((effCents / 100).toFixed(2)),
            currency,
            itemId: "sourceradar_opportunity_pack",
            itemName: "SourceRadar Weekly Opportunity Pack ($29)",
            appSurface: "source.agiscorecard.com",
            provider,
            fulfillmentSource: "pack_webhook",
            livemode: String(env.CREEM_TEST_MODE || "").toLowerCase() !== "true",
          });
        }
        return jsonNoStore({ ok: true, code: "recorded", provider });
      } catch (e) { return jsonNoStore({ ok: false, code: "db_failed" }, 500); }
    }

    // Success page exchanges the Stripe/Creem session or checkout_id for the token. Falls back to live Creem API verification.
    if (url.pathname === "/api/pack/claim" && request.method === "GET") {
      if (!env.PACK_TOKEN_SECRET || !env.EV) return jsonNoStore({ ok: false, code: "not_configured" }, 503);
      const session = (url.searchParams.get("session") || url.searchParams.get("checkout_id") || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
      if (!session) return jsonNoStore({ ok: false, code: "nosession" }, 400);
      try {
        await ensurePackTable(env);
        let row = await env.EV.prepare("SELECT week, refunded FROM pack_orders WHERE session = ?").bind(session).first();
        if (!row && env.CREEM_API_KEY && session.startsWith("ch_")) {
          const verified = await verifyCreemCheckoutViaApi(env, session, CREEM_SKU_PRODUCTS.pack.productId, Number(env.PACK_PRICE_CENTS || 2900));
          if (verified) {
            let week = null;
            try { const r = await env.ASSETS.fetch(new Request(url.origin + "/packs/index.json")); if (r.ok) week = (await r.json()).latest || null; } catch (e) {}
            const ins = await env.EV.prepare("INSERT OR IGNORE INTO pack_orders (session, event_id, paid_at, amount, week) VALUES (?,?,?,?,?)")
              .bind(verified.session, verified.eventId, new Date().toISOString(), verified.amountStr, week).run();
            await logRow(env, ctx, { name: "pack_paid", label: week || "creem", value: 0, path: "/api/pack/claim", ref: "", ua_class: "human", country: "" });
            if ((ins?.meta?.changes ?? 1) > 0) {
              const [centsRaw, curRaw] = String(verified.amountStr || "").split(/\s+/);
              const effCents = Number(centsRaw) || Number(env.PACK_PRICE_CENTS || CREEM_SKU_PRODUCTS.pack.expectedCents);
              queueFleetGa4MpPurchase(ctx, {
                measurementId: env.GA4_MEASUREMENT_ID || "G-0Z9Z1D3R98",
                apiSecret: env.GA4_MP_API_SECRET,
                transactionId: verified.session,
                value: Number((effCents / 100).toFixed(2)),
                currency: curRaw || "USD",
                itemId: "sourceradar_opportunity_pack",
                itemName: "SourceRadar Weekly Opportunity Pack ($29)",
                appSurface: "source.agiscorecard.com",
                provider: "creem",
                fulfillmentSource: "pack_claim",
                livemode: String(env.CREEM_TEST_MODE || "").toLowerCase() !== "true",
              });
            }
            row = { week, refunded: 0 };
          }
        }
        if (!row) return jsonNoStore({ ok: false, code: "pending" }, 404);
        if (row.refunded) return jsonNoStore({ ok: false, code: "refunded" }, 403);
        return jsonNoStore({ ok: true, token: await packToken(env, session), week: row.week });
      } catch (e) { return jsonNoStore({ ok: false, code: "db_failed" }, 500); }
    }

    // Pack files are static assets, but only index.json and sample.json are public; everything else needs a token.
    if (url.pathname.startsWith("/packs/") && url.pathname.endsWith(".json") && !PACK_PUBLIC.has(url.pathname)) {
      const auth = request.headers.get("authorization") || "";
      const token = auth.startsWith("Bearer ") ? auth.slice(7) : (url.searchParams.get("t") || "");
      if (!env.PACK_TOKEN_SECRET || !env.EV) return jsonNoStore({ ok: false, code: "not_configured" }, 503);
      if (!(await packTokenValid(env, token).catch(() => false))) return jsonNoStore({ ok: false, code: "forbidden" }, 403);
      const r = await env.ASSETS.fetch(new Request(url.origin + url.pathname));
      if (!r.ok) return jsonNoStore({ ok: false, code: "no_such_pack" }, 404);
      logRow(env, ctx, { name: "pack_open", label: url.pathname.slice(7, 30), value: 0, path: url.pathname.slice(0, 80), ref: "", ua_class: "human", country: request.cf && request.cf.country || "" });
      return new Response(r.body, { headers: { "content-type": "application/json; charset=utf-8", "cache-control": "private, no-store" } });
    }

    // MCP server (2026-09-16):本站数据的机器面。REST 兜底与 JSON-RPC 同一实现,见 mcp.js 抬头。
    // 每次调用记一行 mcp_call(只记工具名与 UA 前缀,零 PII),它是 fleet-machine-demand-1014 的读数来源。
    if (url.pathname === "/api/mcp" || url.pathname.startsWith("/api/mcp/")) {
      const ua = request.headers.get("user-agent") || "";
      const log = (entry) => {
        const isObj = entry && typeof entry === "object";
        const clientInfo = isObj ? entry.clientInfo : undefined;
        if (isMcpExcluded(request, url, clientInfo)) return;
        const legacyLabel = String(isObj ? entry.label : entry).slice(0, 60);
        logRow(env, ctx, {
          name: "mcp_call",
          label: legacyLabel,
          value: 0,
          path: "/api/mcp",
          ref: ua.slice(0, 120),
          ua_class: uaClass(ua),
          country: (request.cf && request.cf.country) || "",
        });
        if (isObj && entry.kind === "tool" && MCP_TOOL_NAMES.has(entry.name) && MCP_OUTCOMES.includes(entry.outcome)) {
          const callerSignal = classifyMcpCallerSignal(request, url, clientInfo);
          if (callerSignal && MCP_SIGNAL_NAMES.has(callerSignal)) {
            logRow(env, ctx, {
              name: "mcp_tool_" + entry.outcome,
              label: "tool:" + entry.name,
              value: 0,
              path: "/api/mcp",
              ref: "",
              ua_class: callerSignal,
              country: "",
            });
          }
        }
      };
      return await handleMcp(request, url, env, ctx, log);
    }

    if (url.pathname === "/embed/tradetwin-widget.js" && (request.method === "GET" || request.method === "HEAD")) {
      const asset = await env.ASSETS.fetch(new Request(url.origin + "/embed/tradetwin-widget.js"));
      if (!asset.ok) return new Response("// TradeTwin widget unavailable\n", { status: 404, headers: { "content-type": "application/javascript; charset=utf-8", "cache-control": "no-store" } });
      return new Response(request.method === "HEAD" ? null : asset.body, {
        status: 200,
        headers: {
          "content-type": "application/javascript; charset=utf-8",
          "cache-control": "public, max-age=3600",
          "access-control-allow-origin": "*",
          "cross-origin-resource-policy": "cross-origin",
          "x-content-type-options": "nosniff",
        },
      });
    }

    if (url.pathname === "/api/tradetwin/scan") {
      if (request.method === "OPTIONS") {
        return new Response(null, { status: 204, headers: { "access-control-allow-origin": url.origin, "access-control-allow-methods": "POST, OPTIONS", "access-control-allow-headers": "content-type" } });
      }
      if (request.method !== "POST") return jsonNoStore({ ok: false, code: "method_not_allowed" }, 405);
      const origin = request.headers.get("origin");
      if (origin) {
        let sameHost = false;
        try { sameHost = new URL(origin).hostname === url.hostname; } catch {}
        if (!sameHost) return jsonNoStore({ ok: false, code: "forbidden_origin", message: "Cross-origin scan requests are rejected." }, 403);
      }
      let rawBody = "";
      try { rawBody = await readBoundedText(request, 320000); } catch { return jsonNoStore({ ok: false, code: "bad_body" }, 400); }
      let payload;
      try { payload = JSON.parse(rawBody || "{}"); } catch { return jsonNoStore({ ok: false, code: "bad_json", message: "Invalid JSON request body." }, 400); }

      const productHint = String(payload.product || "").trim().slice(0, 80);
      const marketHint = payload.market === "EU" ? "EU" : "US";
      const htmlPaste = typeof payload.htmlPaste === "string" ? payload.htmlPaste.trim() : "";
      const ua = request.headers.get("user-agent") || "";
      const isCiOrBot = uaClass(ua) === "bot" || payload.ci === true || isMcpExcluded(request, url);

      if (htmlPaste.length >= 40) {
        const report = analyzeExporterPage({
          html: htmlPaste.slice(0, 250000),
          robotsTxt: "",
          robotsFetched: false,
          finalUrl: "",
          status: 200,
          wafBlocked: false,
          productHint,
          marketHint,
        });
        if (!isCiOrBot) {
          await logRow(env, ctx, { name: "tradetwin_scan", label: "paste_ok", value: 0, path: "/api/tradetwin/scan", ref: "", ua_class: "human", country: (request.cf && request.cf.country) || "" });
        }
        return jsonNoStore(report);
      }

      const target = validateScanTarget(payload.url, url.hostname);
      if (!target.ok) return jsonNoStore({ ok: false, code: target.code, message: target.message }, 400);

      try {
        const [pageRes, robotsRes] = await Promise.all([
          fetchSafePublicText(target.url, url.hostname, 250000, 6500),
          fetchSafePublicText(target.origin + "/robots.txt", url.hostname, 32000, 3500).catch(() => ({ ok: false })),
        ]);
        if (!pageRes.ok) {
          return jsonNoStore({ ok: false, code: pageRes.code || "fetch_failed", message: pageRes.message || "Could not retrieve target page. If your site uses a strict firewall, use Paste HTML mode." }, 422);
        }
        const robotsFetched = !!(robotsRes && robotsRes.ok && !robotsRes.wafBlocked);
        const report = analyzeExporterPage({
          html: pageRes.text || "",
          robotsTxt: robotsFetched ? robotsRes.text : "",
          robotsFetched,
          finalUrl: pageRes.finalUrl || target.url,
          status: pageRes.status || 200,
          wafBlocked: !!pageRes.wafBlocked,
          productHint,
          marketHint,
        });
        if (!isCiOrBot) {
          await logRow(env, ctx, {
            name: "tradetwin_scan",
            label: pageRes.wafBlocked ? "waf_blocked" : "live_ok",
            value: 0,
            path: "/api/tradetwin/scan",
            ref: "",
            ua_class: "human",
            country: (request.cf && request.cf.country) || "",
          });
        }
        return jsonNoStore(report);
      } catch (e) {
        return jsonNoStore({
          ok: false,
          code: "network_timeout",
          message: "Timed out or failed TLS handshake while contacting target domain. Use Paste HTML mode if your server restricts automated connections.",
        }, 502);
      }
    }

    // Public checkout readiness for TradeTwin 50-SKU Batch Pass (BSC BEP-20 USDT + optional Stripe/Creem card rail).
    if (url.pathname === "/api/tradetwin/status" && request.method === "GET") {
      const st = tradetwinCheckoutState(env);
      return jsonNoStore({
        ok: true,
        configured: st.configured,
        selling: st.configured,
        mode: st.configured ? "live" : "closed",
        rails: {
          web3_bsc_usdt: st.web3Configured,
          card_checkout: st.cardConfigured,
        },
        payment_link: st.cardConfigured ? env.TRADETWIN_PAYMENT_LINK : null,
        web3: st.web3Configured
          ? {
              chain: "BNB Smart Chain (BEP-20)",
              chain_id: TT_BSC_CHAIN_ID,
              token: "USDT",
              contract: TT_BSC_USDT_CONTRACT,
              base_price_usdt: "39.00",
              micro_usdt_range: "39000001-39009999",
            }
          : null,
        price_cents: Number(env.TRADETWIN_PRICE_CENTS || 3900),
        currency: env.TRADETWIN_CURRENCY || "USD",
        free_sku_limit: 3,
        paid_sku_limit: 50,
      });
    }

    // Create a unique, never-recycled 39.00xxxx USDT (BNB Smart Chain BEP-20) instant self-serve quote.
    if (url.pathname === "/api/tradetwin/web3/quote" && request.method === "POST") {
      const origin = request.headers.get("origin");
      if (origin) {
        let sameHost = false;
        try { sameHost = new URL(origin).hostname === url.hostname; } catch {}
        if (!sameHost) return jsonPrivateNoStore({ ok: false, code: "forbidden_origin" }, 403);
      }
      const st = tradetwinCheckoutState(env);
      if (!st.web3Configured) return jsonPrivateNoStore({ ok: false, code: "not_configured" }, 503);

      let payload;
      try { payload = JSON.parse(await readBoundedText(request, 8192) || "{}"); } catch { return jsonPrivateNoStore({ ok: false, code: "bad_json" }, 400); }
      if (payload.accept_terms !== true) {
        return jsonPrivateNoStore({ ok: false, code: "consent_required", message: "Please confirm exact-amount BEP-20 USDT transfer terms." }, 400);
      }

      try {
        await ensureTradeTwinWeb3Tables(env);
        const nowSec = Math.floor(Date.now() / 1000);
        const ip = request.headers.get("cf-connecting-ip") || "unknown";
        const rateKey = await sha256Hex(`${env.TRADETWIN_TOKEN_SECRET}:ttw3:${ip}:${Math.floor(nowSec / 3600)}`);
        await env.EV.prepare("INSERT INTO tradetwin_web3_limits (k, n) VALUES (?, 1) ON CONFLICT(k) DO UPDATE SET n = n + 1").bind(rateKey).run();
        const rl = await env.EV.prepare("SELECT n FROM tradetwin_web3_limits WHERE k = ?").bind(rateKey).first();
        if (rl && (rl.n | 0) > 6) return jsonPrivateNoStore({ ok: false, code: "rate_limited", message: "Too many quotes requested from this network; try again in an hour." }, 429);

        const pendingCnt = await env.EV.prepare("SELECT COUNT(*) AS n FROM tradetwin_web3_quotes WHERE state = 'pending' AND created > ?").bind(nowSec - 7 * 86400).first();
        if (pendingCnt && (pendingCnt.n | 0) >= 25) return jsonPrivateNoStore({ ok: false, code: "checkout_busy", message: "Pending Web3 order queue is full; try again shortly." }, 429);

        const finalizedBlock = await probeBscFinalizedHead(env);
        const orderId = "w3_" + hex(crypto.getRandomValues(new Uint8Array(12)));
        const expires = nowSec + 3600;

        await env.EV.prepare(
          `INSERT INTO tradetwin_web3_quotes (order_id, chain, recipient, contract, amount_units, created, expires, cursor_block, state)
           SELECT ?, 'bsc', ?, ?, COALESCE(MAX(amount_units), ?) + 1, ?, ?, ?, 'pending'
           FROM tradetwin_web3_quotes`
        ).bind(orderId, st.walletLower, TT_BSC_USDT_CONTRACT, TT_QUOTE_BASE_UNITS, nowSec, expires, finalizedBlock).run();

        const row = await env.EV.prepare("SELECT * FROM tradetwin_web3_quotes WHERE order_id = ?").bind(orderId).first();
        if (!row || Number(row.amount_units) >= TT_QUOTE_MAX_UNITS) {
          return jsonPrivateNoStore({ ok: false, code: "quote_capacity" }, 409);
        }
        return jsonPrivateNoStore({
          ok: true,
          order: {
            id: row.order_id,
            state: "pending",
            chain: "BNB Smart Chain (BEP-20)",
            chain_id: TT_BSC_CHAIN_ID,
            token: "USDT",
            contract: TT_BSC_USDT_CONTRACT,
            address: row.recipient,
            amount: formatMicroUsdt(row.amount_units),
            expires: Number(row.expires),
            expires_at: new Date(Number(row.expires) * 1000).toISOString(),
          },
        });
      } catch (err) {
        const msg = String((err && err.message) || "");
        const isChain = /chain_unavailable|wrong_chain|token_precision|rpc_/.test(msg);
        return jsonPrivateNoStore({
          ok: false,
          code: isChain ? "chain_unavailable" : "quote_failed",
          message: isChain ? "BNB Smart Chain RPC probe temporarily unavailable; please retry in 10 seconds." : "Could not allocate Web3 order quote.",
        }, 503);
      }
    }

    // Verify finalized BSC BEP-20 USDT transaction receipt and issue stateless 50-SKU Batch Token.
    if (url.pathname === "/api/tradetwin/web3/verify" && request.method === "POST") {
      const origin = request.headers.get("origin");
      if (origin) {
        let sameHost = false;
        try { sameHost = new URL(origin).hostname === url.hostname; } catch {}
        if (!sameHost) return jsonPrivateNoStore({ ok: false, code: "forbidden_origin" }, 403);
      }
      const st = tradetwinCheckoutState(env);
      if (!st.web3Configured) return jsonPrivateNoStore({ ok: false, code: "not_configured" }, 503);

      let payload;
      try { payload = JSON.parse(await readBoundedText(request, 8192) || "{}"); } catch { return jsonPrivateNoStore({ ok: false, code: "bad_json" }, 400); }
      const orderId = String(payload.order_id || "").trim();
      if (!/^w3_[0-9a-f]{24}$/.test(orderId)) {
        return jsonPrivateNoStore({ ok: false, code: "bad_order_id", message: "Invalid order ID." }, 400);
      }

      try {
        await ensureTradeTwinWeb3Tables(env);
        const row = await env.EV.prepare("SELECT * FROM tradetwin_web3_quotes WHERE order_id = ?").bind(orderId).first();
        if (!row) return jsonPrivateNoStore({ ok: false, code: "not_found", message: "Order quote not found." }, 404);

        if (row.state === "paid") {
          const ordRow = await env.EV.prepare("SELECT refunded FROM tradetwin_orders WHERE session = ?").bind(orderId).first();
          if (ordRow && ordRow.refunded) return jsonPrivateNoStore({ ok: false, code: "refunded" }, 403);
          return jsonPrivateNoStore({
            ok: true,
            state: "paid",
            session: orderId,
            token: await tradetwinToken(env, orderId),
            paid_sku_limit: 50,
          });
        }

        const txClean = String(payload.tx || "").trim().toLowerCase();
        if (!/^0x[0-9a-f]{64}$/.test(txClean)) {
          return jsonPrivateNoStore({ ok: false, code: "bad_tx", message: "Paste a valid 66-character 0x... BNB Smart Chain transaction hash." }, 400);
        }

        const nowSec = Math.floor(Date.now() / 1000);
        const lockRes = await env.EV.prepare("UPDATE tradetwin_web3_quotes SET checked_at = ? WHERE order_id = ? AND checked_at <= ?")
          .bind(nowSec, orderId, nowSec - 5).run();
        if (lockRes && lockRes.meta && typeof lockRes.meta.changes === "number" && lockRes.meta.changes === 0) {
          return jsonPrivateNoStore({ ok: false, code: "rate_limited", message: "Please wait 5 seconds between verification checks." }, 429);
        }

        const usedByOther = await env.EV.prepare("SELECT order_id FROM tradetwin_chain_receipts WHERE chain = 'bsc' AND tx = ?").bind(txClean).first();
        if (usedByOther && usedByOther.order_id !== orderId) {
          return jsonPrivateNoStore({ ok: false, code: "tx_already_used", message: "This transaction hash was already redeemed on another order." }, 409);
        }

        const finalizedBlock = await probeBscFinalizedHead(env);
        const receipt = await callBscRpc(env, "eth_getTransactionReceipt", [txClean]);
        if (!receipt) {
          return jsonPrivateNoStore({
            ok: true,
            state: "confirming",
            code: "tx_not_found_yet",
            message: "Transaction not yet indexed on BNB Smart Chain. Wait ~15 seconds and click Verify again.",
          });
        }
        if (String(receipt.transactionHash || "").toLowerCase() !== txClean || receipt.status !== "0x1") {
          return jsonPrivateNoStore({ ok: false, code: "payment_mismatch", message: "Transaction failed or hash did not match." }, 422);
        }
        const logs = Array.isArray(receipt.logs) ? receipt.logs : [];
        if (!logs.some((l) => matchesUsdtTransferLog(l, row.recipient, row.amount_units))) {
          return jsonPrivateNoStore({
            ok: false,
            code: "payment_mismatch",
            message: `Transaction did not transfer exact ${formatMicroUsdt(row.amount_units)} BEP-20 USDT to the order recipient.`,
          }, 422);
        }

        const txBlock = parseHexNumber(receipt.blockNumber);
        if (txBlock > finalizedBlock) {
          return jsonPrivateNoStore({
            ok: true,
            state: "confirming",
            code: "awaiting_finality",
            message: "Exact USDT transfer detected! Waiting ~15–30 seconds for BNB Smart Chain finalized block confirmation.",
          });
        }

        const blkObj = await callBscRpc(env, "eth_getBlockByNumber", [receipt.blockNumber, false]);
        if (!blkObj || String(blkObj.hash || "").toLowerCase() !== String(receipt.blockHash || "").toLowerCase()) {
          return jsonPrivateNoStore({ ok: true, state: "confirming", code: "awaiting_finality" });
        }
        const blkTime = parseHexNumber(blkObj.timestamp);
        if (blkTime < Number(row.created) - 120 || blkTime > Number(row.expires) + 900) {
          return jsonPrivateNoStore({ ok: false, code: "outside_payment_window", message: "Transaction block timestamp is outside this order's payment window." }, 422);
        }

        const amountLabel = `${formatMicroUsdt(row.amount_units)} USDT`;
        const paidIso = new Date().toISOString();
        const batchStmts = [
          env.EV.prepare("INSERT OR IGNORE INTO tradetwin_chain_receipts (chain, tx, order_id, block, amount_units, created) VALUES ('bsc', ?, ?, ?, ?, ?)")
            .bind(txClean, orderId, txBlock, Number(row.amount_units), nowSec),
          env.EV.prepare("UPDATE tradetwin_web3_quotes SET state = 'paid', tx = ? WHERE order_id = ? AND state = 'pending' AND EXISTS (SELECT 1 FROM tradetwin_chain_receipts WHERE chain = 'bsc' AND tx = ? AND order_id = ?)")
            .bind(txClean, orderId, txClean, orderId),
          env.EV.prepare("INSERT OR IGNORE INTO tradetwin_orders (session, provider, event_id, paid_at, amount, refunded) VALUES (?, 'bsc_usdt', ?, ?, ?, 0)")
            .bind(orderId, `bsc:${txClean}`, paidIso, amountLabel),
        ];
        if (typeof env.EV.batch === "function") {
          await env.EV.batch(batchStmts);
        } else {
          for (const s of batchStmts) await s.run();
        }

        const verifiedOrd = await env.EV.prepare("SELECT session, refunded FROM tradetwin_orders WHERE session = ?").bind(orderId).first();
        if (!verifiedOrd || verifiedOrd.refunded) {
          return jsonPrivateNoStore({ ok: false, code: "fulfillment_conflict" }, 409);
        }
        await logRow(env, ctx, { name: "tradetwin_paid", label: "bsc_usdt", value: 0, path: "/api/tradetwin/web3/verify", ref: "", ua_class: "human", country: "" });
        return jsonPrivateNoStore({
          ok: true,
          state: "paid",
          session: orderId,
          token: await tradetwinToken(env, orderId),
          paid_sku_limit: 50,
        });
      } catch (err) {
        const msg = String((err && err.message) || "");
        const isChain = /chain_unavailable|wrong_chain|token_precision|rpc_/.test(msg);
        return jsonPrivateNoStore({
          ok: false,
          code: isChain ? "chain_unavailable" : "verify_failed",
          message: isChain ? "BNB Smart Chain RPC temporarily unavailable; retry in a few seconds." : "Verification failed.",
        }, 503);
      }
    }

    // Dual-provider HMAC webhook (Stripe `Stripe-Signature` OR Creem `creem-signature` / `x-creem-signature`).
    if (url.pathname === "/api/tradetwin/webhook" && request.method === "POST") {
      if (!env.TRADETWIN_WEBHOOK_SECRET || !env.TRADETWIN_TOKEN_SECRET || !env.EV) {
        return jsonNoStore({ ok: false, code: "not_configured" }, 503);
      }
      const raw = await readBoundedText(request, 200000);
      const stripeSig = request.headers.get("Stripe-Signature");
      const creemSig = request.headers.get("creem-signature") || request.headers.get("x-creem-signature");
      let provider = "";
      if (stripeSig && (await stripeVerify(env.TRADETWIN_WEBHOOK_SECRET, stripeSig, raw).catch(() => false))) {
        provider = "stripe";
      } else if (creemSig && (await creemVerify(env.TRADETWIN_WEBHOOK_SECRET, creemSig, raw).catch(() => false))) {
        provider = "creem";
      } else {
        return jsonNoStore({ ok: false, code: "badsig" }, 400);
      }
      let ev;
      try { ev = JSON.parse(raw); } catch { return jsonNoStore({ ok: false, code: "badjson" }, 400); }

      let session = "";
      let eventId = String(ev.id || ev.event_id || "").slice(0, 80);
      let amountCents = 0;
      let currency = "USD";

      if (provider === "stripe") {
        if (ev.type !== "checkout.session.completed") return jsonNoStore({ ok: true, code: "ignored" });
        const so = (ev.data && ev.data.object) || {};
        if (so.payment_status && so.payment_status !== "paid") return jsonNoStore({ ok: true, code: "unpaid" });
        session = String(so.id || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
        amountCents = Number(so.amount_total || 0);
        currency = String(so.currency || "USD").toUpperCase();
      } else {
        const evType = String(ev.eventType || ev.type || "");
        if (evType !== "checkout.completed" && evType !== "order.paid") return jsonNoStore({ ok: true, code: "ignored" });
        const obj = ev.object || (ev.data && ev.data.object) || {};
        const order = obj.order || obj;
        const prodId = String((obj.product && typeof obj.product === "object" ? obj.product.id : obj.product) || order.product || "");
        if (prodId && prodId === CREEM_SKU_PRODUCTS.pack.productId) return jsonNoStore({ ok: true, code: "ignored_other_sku" });
        const status = String(obj.status || order.status || "").toLowerCase();
        if (status && !["completed", "paid", "succeeded"].includes(status)) return jsonNoStore({ ok: true, code: "unpaid" });
        session = String(obj.id || order.id || obj.checkout_id || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
        amountCents = Number(order.amount || obj.amount || 0);
        currency = String(order.currency || obj.currency || "USD").toUpperCase();
      }

      if (!session) return jsonNoStore({ ok: true, code: "nosession" });
      const want = Number(env.TRADETWIN_PRICE_CENTS || 0);
      if (want && amountCents > 0 && amountCents !== want) {
        return jsonNoStore({ ok: true, code: "amount_mismatch" });
      }
      try {
        await ensureTradeTwinTable(env);
        const amountStr = amountCents > 0 ? `${amountCents} ${currency}` : currency;
        const ins = await env.EV.prepare("INSERT OR IGNORE INTO tradetwin_orders (session, provider, event_id, paid_at, amount) VALUES (?,?,?,?,?)")
          .bind(session, provider, eventId, new Date().toISOString(), amountStr).run();
        await logRow(env, ctx, { name: "tradetwin_paid", label: provider, value: 0, path: "/api/tradetwin/webhook", ref: "", ua_class: "human", country: "" });
        if ((ins?.meta?.changes ?? 1) > 0) {
          const effCents = amountCents > 0 ? amountCents : Number(env.TRADETWIN_PRICE_CENTS || CREEM_SKU_PRODUCTS.tradetwin.expectedCents);
          queueFleetGa4MpPurchase(ctx, {
            measurementId: env.GA4_MEASUREMENT_ID || "G-0Z9Z1D3R98",
            apiSecret: env.GA4_MP_API_SECRET,
            transactionId: session,
            value: Number((effCents / 100).toFixed(2)),
            currency,
            itemId: "tradetwin_50sku_batch_pass",
            itemName: "TradeTwin 50-SKU Batch Pass ($39)",
            appSurface: "source.agiscorecard.com",
            provider,
            fulfillmentSource: "tradetwin_webhook",
            livemode: String(env.CREEM_TEST_MODE || "").toLowerCase() !== "true",
          });
        }
        return jsonNoStore({ ok: true, code: "recorded", provider });
      } catch {
        return jsonNoStore({ ok: false, code: "db_failed" }, 500);
      }
    }

    // Delivery receipt page exchanges checkout/session ID for a stateless 50-SKU Batch Token. Falls back to live Creem API verification.
    if (url.pathname === "/api/tradetwin/claim" && request.method === "GET") {
      if (!env.TRADETWIN_TOKEN_SECRET || !env.EV) return jsonNoStore({ ok: false, code: "not_configured" }, 503);
      const session = (url.searchParams.get("session") || url.searchParams.get("checkout_id") || "").replace(/[^A-Za-z0-9_-]/g, "").slice(0, 80);
      if (!session) return jsonNoStore({ ok: false, code: "nosession" }, 400);
      try {
        await ensureTradeTwinTable(env);
        let row = await env.EV.prepare("SELECT provider, refunded FROM tradetwin_orders WHERE session = ?").bind(session).first();
        if (!row && env.CREEM_API_KEY && session.startsWith("ch_")) {
          const verified = await verifyCreemCheckoutViaApi(env, session, CREEM_SKU_PRODUCTS.tradetwin.productId, Number(env.TRADETWIN_PRICE_CENTS || 3900));
          if (verified) {
            const ins = await env.EV.prepare("INSERT OR IGNORE INTO tradetwin_orders (session, provider, event_id, paid_at, amount) VALUES (?,?,?,?,?)")
              .bind(verified.session, "creem", verified.eventId, new Date().toISOString(), verified.amountStr).run();
            await logRow(env, ctx, { name: "tradetwin_paid", label: "creem", value: 0, path: "/api/tradetwin/claim", ref: "", ua_class: "human", country: "" });
            if ((ins?.meta?.changes ?? 1) > 0) {
              const [centsRaw, curRaw] = String(verified.amountStr || "").split(/\s+/);
              const effCents = Number(centsRaw) || Number(env.TRADETWIN_PRICE_CENTS || CREEM_SKU_PRODUCTS.tradetwin.expectedCents);
              queueFleetGa4MpPurchase(ctx, {
                measurementId: env.GA4_MEASUREMENT_ID || "G-0Z9Z1D3R98",
                apiSecret: env.GA4_MP_API_SECRET,
                transactionId: verified.session,
                value: Number((effCents / 100).toFixed(2)),
                currency: curRaw || "USD",
                itemId: "tradetwin_50sku_batch_pass",
                itemName: "TradeTwin 50-SKU Batch Pass ($39)",
                appSurface: "source.agiscorecard.com",
                provider: "creem",
                fulfillmentSource: "tradetwin_claim",
                livemode: String(env.CREEM_TEST_MODE || "").toLowerCase() !== "true",
              });
            }
            row = { provider: "creem", refunded: 0 };
          }
        }
        if (!row) return jsonNoStore({ ok: false, code: "pending" }, 404);
        if (row.refunded) return jsonNoStore({ ok: false, code: "refunded" }, 403);
        return jsonNoStore({ ok: true, token: await tradetwinToken(env, session), paid_sku_limit: 50 });
      } catch {
        return jsonNoStore({ ok: false, code: "db_failed" }, 500);
      }
    }

    // Multi-SKU CSV/BOM Batch Compiler API (1-3 SKUs free; 4-50 SKUs unlocked with verified TradeTwin Batch Token; zero CSV persisted).
    if (url.pathname === "/api/tradetwin/batch" && request.method === "POST") {
      const origin = request.headers.get("origin");
      if (origin) {
        let sameHost = false;
        try { sameHost = new URL(origin).hostname === url.hostname; } catch {}
        if (!sameHost) return jsonNoStore({ ok: false, code: "forbidden_origin" }, 403);
      }
      let rawBody = "";
      try { rawBody = await readBoundedText(request, 320000); } catch { return jsonNoStore({ ok: false, code: "bad_body" }, 400); }
      let payload;
      try { payload = JSON.parse(rawBody || "{}"); } catch { return jsonNoStore({ ok: false, code: "bad_json" }, 400); }

      const token = String(payload.token || "").trim();
      let unlocked = false;
      if (token) {
        unlocked = await tradetwinTokenValid(env, token).catch(() => false);
        if (!unlocked) {
          return jsonNoStore({ ok: false, code: "invalid_token", message: "Invalid, expired, or refunded TradeTwin Batch Token." }, 403);
        }
      }
      const resBatch = compileBatchSpecHub(String(payload.csvText || ""), {
        unlocked,
        compileFreeSliceOnly: payload.compileFreeSliceOnly === true,
        brandDefault: payload.brandDefault,
        rfqEmailDefault: payload.rfqEmailDefault,
      });
      return jsonNoStore(resBatch, resBatch.ok ? 200 : (resBatch.code === "batch_unlock_required" ? 402 : 400));
    }

    // 1-Click Website / Sitemap Multi-SKU Auto-Extractor (zero CSV manual formatting required; SSRF-safe, zero customer data stored).
    if (url.pathname === "/api/tradetwin/extract-catalog" && request.method === "POST") {
      const origin = request.headers.get("origin");
      if (origin) {
        let sameHost = false;
        try { sameHost = new URL(origin).hostname === url.hostname; } catch {}
        if (!sameHost) return jsonNoStore({ ok: false, code: "forbidden_origin" }, 403);
      }
      let rawBody = "";
      try { rawBody = await readBoundedText(request, 64000); } catch { return jsonNoStore({ ok: false, code: "bad_body" }, 400); }
      let payload;
      try { payload = JSON.parse(rawBody || "{}"); } catch { return jsonNoStore({ ok: false, code: "bad_json" }, 400); }

      const target = validateScanTarget(payload.url, url.hostname);
      if (!target.ok) return jsonNoStore({ ok: false, code: target.code, message: target.message }, 400);

      const token = String(payload.token || "").trim();
      let unlocked = false;
      if (token) {
        unlocked = await tradetwinTokenValid(env, token).catch(() => false);
        if (!unlocked) {
          return jsonNoStore({ ok: false, code: "invalid_token", message: "Invalid, expired, or refunded TradeTwin Batch Token." }, 403);
        }
      }
      const maxUrls = unlocked ? 10 : 3;

      try {
        const [seedRes, smRes] = await Promise.all([
          fetchSafePublicText(target.url, url.hostname, 220000, 6000).catch(() => ({ ok: false })),
          fetchSafePublicText(target.origin + "/sitemap.xml", url.hostname, 180000, 4000).catch(() => ({ ok: false })),
        ]);
        const seedHtml = seedRes && seedRes.ok && !seedRes.wafBlocked ? seedRes.text : "";
        const sitemapXml = smRes && smRes.ok && !smRes.wafBlocked ? smRes.text : "";
        if (!seedHtml && !sitemapXml) {
          return jsonNoStore({
            ok: false,
            code: seedRes && seedRes.wafBlocked ? "waf_blocked" : "fetch_failed",
            message: "Target website blocked automated retrieval or timed out. Use the CSV paste/upload box below instead.",
          }, 422);
        }

        const discovered = discoverProductUrls({
          html: seedHtml,
          sitemapXml,
          origin: target.origin,
          seedUrl: target.url,
          maxUrls,
        });
        if (!discovered.length) {
          return jsonNoStore({ ok: false, code: "no_urls_found", message: "No crawlable HTTPS product pages discovered on that domain." }, 422);
        }

        const fetchedPages = await Promise.all(
          discovered.map(async (u) => {
            if (seedHtml && u.replace(/\/$/, "") === (seedRes.finalUrl || target.url).replace(/\/$/, "")) {
              return { url: u, html: seedHtml };
            }
            const r = await fetchSafePublicText(u, url.hostname, 200000, 5000).catch(() => ({ ok: false }));
            return r && r.ok && !r.wafBlocked && r.text ? { url: r.finalUrl || u, html: r.text } : null;
          })
        );
        const validPages = fetchedPages.filter(Boolean);
        if (!validPages.length) {
          return jsonNoStore({ ok: false, code: "pages_blocked", message: "Discovered product URLs were blocked by origin firewall; paste CSV rows directly instead." }, 422);
        }

        const csvText = pagesToBatchCsv(validPages);
        const compiled = compileBatchSpecHub(csvText, { unlocked: true });
        return jsonNoStore({
          ...compiled,
          discoveredUrls: validPages.map((p) => p.url),
          csvText,
          unlockedLimitUsed: maxUrls,
        });
      } catch {
        return jsonNoStore({ ok: false, code: "extract_timeout", message: "Timed out while discovering product pages." }, 502);
      }
    }

    // 1-Click Site-Wide Sitemap Multi-Page AI-Readiness Audit Preview (free 3-page sample; SSRF-safe, zero customer data stored).
    if (url.pathname === "/api/tradetwin/sitemap-audit" && request.method === "POST") {
      const origin = request.headers.get("origin");
      if (origin) {
        let sameHost = false;
        try { sameHost = new URL(origin).hostname === url.hostname; } catch {}
        if (!sameHost) return jsonNoStore({ ok: false, code: "forbidden_origin" }, 403);
      }
      let rawBody = "";
      try { rawBody = await readBoundedText(request, 64000); } catch { return jsonNoStore({ ok: false, code: "bad_body" }, 400); }
      let payload;
      try { payload = JSON.parse(rawBody || "{}"); } catch { return jsonNoStore({ ok: false, code: "bad_json" }, 400); }

      const target = validateScanTarget(payload.url, url.hostname);
      if (!target.ok) return jsonNoStore({ ok: false, code: target.code, message: target.message }, 400);
      const market = ["US", "EU", "GLOBAL"].includes(String(payload.market || "US").toUpperCase())
        ? String(payload.market || "US").toUpperCase()
        : "US";
      const isSitemapSeed = /sitemap[^/]*\.xml$/i.test(new URL(target.url).pathname);

      try {
        const [seedRes, smRes, robRes] = await Promise.all([
          fetchSafePublicText(target.url, url.hostname, 220000, 6000).catch(() => ({ ok: false })),
          isSitemapSeed
            ? Promise.resolve({ ok: false })
            : fetchSafePublicText(target.origin + "/sitemap.xml", url.hostname, 180000, 4000).catch(() => ({ ok: false })),
          fetchSafePublicText(target.origin + "/robots.txt", url.hostname, 80000, 4000).catch(() => ({ ok: false })),
        ]);

        let seedHtml = "";
        let sitemapXml = "";
        if (seedRes && seedRes.ok && !seedRes.wafBlocked) {
          if (isSitemapSeed || /^\s*<\?xml|<(?:urlset|sitemapindex)\b/i.test(seedRes.text || "")) {
            sitemapXml = seedRes.text || "";
          } else {
            seedHtml = seedRes.text || "";
          }
        }
        if (!sitemapXml && smRes && smRes.ok && !smRes.wafBlocked) {
          sitemapXml = smRes.text || "";
        }
        const robotsTxt = robRes && robRes.ok && !robRes.wafBlocked ? (robRes.text || "") : "";
        const robotsFetched = Boolean(robRes && robRes.ok && !robRes.wafBlocked);

        if (!seedHtml && !sitemapXml) {
          return jsonNoStore({
            ok: false,
            code: seedRes && seedRes.wafBlocked ? "waf_blocked" : "fetch_failed",
            message: "Target website blocked automated retrieval or timed out. Audit a single URL or paste raw HTML instead.",
          }, 422);
        }

        const allDiscovered = discoverProductUrls({
          html: seedHtml,
          sitemapXml,
          origin: target.origin,
          seedUrl: isSitemapSeed ? "" : target.url,
          maxUrls: 50,
        });
        const toAudit = allDiscovered.slice(0, FREE_SITEMAP_AUDIT_LIMIT);
        if (!toAudit.length) {
          return jsonNoStore({ ok: false, code: "no_urls_found", message: "No crawlable HTTPS product pages discovered on that domain." }, 422);
        }

        const fetchedPages = await Promise.all(
          toAudit.map(async (u) => {
            if (seedHtml && u.replace(/\/$/, "") === (seedRes.finalUrl || target.url).replace(/\/$/, "")) {
              return { url: u, html: seedHtml, status: 200, wafBlocked: false };
            }
            const r = await fetchSafePublicText(u, url.hostname, 200000, 5000).catch(() => ({ ok: false }));
            if (r && r.wafBlocked) return { url: u, html: "", status: r.status || 403, wafBlocked: true };
            return r && r.ok && r.text ? { url: r.finalUrl || u, html: r.text, status: r.status || 200, wafBlocked: false } : null;
          })
        );
        const validPages = fetchedPages.filter(Boolean);
        const summary = summarizeSitemapAudit({
          origin: target.origin,
          discoveredTotal: allDiscovered.length,
          pages: validPages,
          robotsTxt,
          robotsFetched,
          targetMarket: market,
          freeLimit: FREE_SITEMAP_AUDIT_LIMIT,
        });
        return jsonNoStore(summary, summary.ok ? 200 : 422);
      } catch {
        return jsonNoStore({ ok: false, code: "audit_timeout", message: "Timed out while running site-wide sitemap audit." }, 502);
      }
    }

    if (url.pathname === "/e" && request.method === "POST") {
      // Cross-origin POSTs are answered but never written: sendBeacon sends an
      // Origin header, and same-site beacons match the request host.
      const origin = request.headers.get("origin");
      let sameOrigin = true;
      if (origin) {
        try { sameOrigin = new URL(origin).hostname === url.hostname; } catch (e) { sameOrigin = false; }
      }
      try {
        const b = await request.json();
        const label = String(b.l || "").slice(0, 80);
        const rawPath = String(b.p || "");
        const rawRef = request.headers.get("referer") || "";
        const ua = request.headers.get("user-agent") || "";
        const cls = uaClass(ua);
        // Preserve deploy-buysomething.yml smoke beacon ({"n":"calc_use","l":"__ci","p":"/__ci"} via curl)
        // so /api/selftest?label=__ci remains green while /api/pulse filters out __ci rows.
        const isCiBeacon = label === "__ci" || rawPath.startsWith("/__ci");
        const hasPrivacyOptOut =
          request.headers.get("dnt") === "1" ||
          request.headers.get("sec-gpc") === "1" ||
          hasXProbe(request);
        const isExcluded =
          hasPrivacyOptOut ||
          (!isCiBeacon &&
            (cls !== "human" ||
              b.ci === true ||
              hasQaFlag(rawRef, url.origin) ||
              hasQaFlag(rawPath, url.origin) ||
              hasQaFlag(request.url, url.origin) ||
              MCP_CI_OR_PROBE_UA.test(ua)));
        const labelAllowed = b.n !== "tradetwin_action" || TRADETWIN_LABELS.has(label) || label === "__ci";
        if (sameOrigin && ALLOWED.has(b.n) && labelAllowed && !isExcluded) {
          await logRow(env, ctx, {
            name: b.n,
            label,
            value: b.v | 0,
            path: isCiBeacon ? rawPath.slice(0, 80) : sanitizeEventPath(rawPath, url.origin),
            ref: sanitizeReferer(rawRef),
            ua_class: isCiBeacon ? cls : "human",
            country: request.cf && request.cf.country || ""
          });
        }
      } catch (e) { /* ignore malformed */ }
      return new Response("ok", { headers: { "access-control-allow-origin": "*" } });
    }

    if (url.pathname === "/subscribe" && request.method === "POST") {
      // V1 newsletter funnel per docs/STRATEGY.md. NO-API mode (fleet-wide):
      // the address lands in D1 first; there is no mail-sending capability, so
      // the on-page promise must stay "one send when the next radar lands",
      // pasted manually by the owner. status='stored' is the NORMAL state.
      try {
        const b = await request.json();
        const email = String(b.email || "").trim().toLowerCase().slice(0, 120);
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) {
          return new Response(JSON.stringify({ ok: false }), { status: 400, headers: { "content-type": "application/json" } });
        }
        const cleanSubRef = sanitizeReferer(request.headers.get("referer") || "");
        if (env.EV) {
          await env.EV.prepare("INSERT OR IGNORE INTO subs (email, day, ref) VALUES (?, date('now'), ?)")
            .bind(email, cleanSubRef).run();
        }
        if (!isMcpExcluded(request, url)) {
          await logRow(env, ctx, { name: "sub_ok", label: "sourceradar", value: 0, path: "/subscribe", ref: "", ua_class: "human", country: request.cf && request.cf.country || "" });
        }
        return new Response(JSON.stringify({ ok: true }), { headers: { "content-type": "application/json" } });
      } catch (e) {
        return new Response(JSON.stringify({ ok: false }), { status: 400, headers: { "content-type": "application/json" } });
      }
    }

    // Bounded, privacy-preserving MCP tool/outcome observability across 28 complete UTC days (AGENTS.md 2026-11-27).
    if (url.pathname === "/api/mcp-usage") {
      if (request.method === "OPTIONS") {
        return new Response(null, {
          status: 204,
          headers: {
            "access-control-allow-origin": "*",
            "access-control-allow-methods": "GET, HEAD, OPTIONS",
            "x-robots-tag": "noindex",
          },
        });
      }
      if (request.method !== "GET" && request.method !== "HEAD") {
        return new Response(JSON.stringify({ ok: false, error: "method_not_allowed" }), {
          status: 405,
          headers: {
            "content-type": "application/json; charset=utf-8",
            "cache-control": "no-store",
            "x-robots-tag": "noindex",
            "allow": "GET, HEAD, OPTIONS",
          },
        });
      }
      const res = await cachedJson(request, env, ctx, 3600, () => mcpUsageResponse(env.EV));
      return request.method === "HEAD" ? new Response(null, { status: res.status, headers: res.headers }) : res;
    }

    // Reader-heat feed for the self-evolution sort (replaces the CI bake,
    // which needed a D1-read token the deploy credential does not have).
    // Worker reads its own EV binding — zero external credentials involved.
    // /api/pulse (2026-09-13, fleet "AI 时代的站点" flywheel read-side): 28-day human page
    // views and how many arrived from an AI assistant, by referrer host. Aggregate counts
    // only — no paths, no countries, no UA, no row-level data. Worker reads its own D1
    // binding, so the fleet heartbeat needs no token (the repo's tokens lack D1 read).
    // Same host list as tools/fleet/ai_referrals.py.
    // 2026-09-26:从 Cache API 出(1 小时,键含部署版本),错误永不入缓存;human_pv / by_host / by_source
    // 此前是三次全窗扫描(UNION 两段 + q2),现在只跑一次 GROUP BY ref,其余在 worker 里算;
    // 去掉了 q2 的 LIMIT 1000,sum(by_source) == human_pv 恒成立。money 与 mcp 两块各自的查询保留
    // (mcp 按 substr(ref,1,60) 分组、按 label 形状计数,并进 ref 分组会改数字)。
    if (url.pathname === "/api/pulse" && request.method === "GET") {
      return cachedJson(request, env, ctx, 3600, async () => {
      const headers = { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=3600", "access-control-allow-origin": "*" };
      const noStore = { ...headers, "cache-control": "no-store" };
      if (!env.EV) return new Response(JSON.stringify({ ok: false, error: "no_db" }), { status: 503, headers: noStore });
      try {
        const q = await env.EV.prepare(
          "SELECT ref AS host, COUNT(*) AS n FROM ev WHERE name='page_view' AND ua_class='human' AND day >= date('now','-28 days') GROUP BY ref ORDER BY n DESC"
        ).all();
        let human_pv = 0; const by_host = {};
        const self_host = srcHost(url.hostname);
        const by_source = { search: 0, ai: 0, fleet: 0, social: 0, self: 0, direct: 0, other: 0 };
        const by_search = {}; const by_fleet = {}; const by_other = {};
        for (const r of (q.results || [])) {
          const n = r.n | 0;
          human_pv += n;
          if (r.host && aiHostHit(r.host)) by_host[r.host] = (by_host[r.host] || 0) + n;
          // 渠道构成(2026-09-15):同一个 human 谓词按 tools/fleet/ref_sources.txt 分桶。
          // sum(by_source) 应等于 human_pv —— 对不上就是有站把 ref 存成了整条 URL 或分类器漂了,
          // 读侧 traffic_sources.py 会把差额打出来。
          const h = srcHost(r.host); const b = srcBucket(h, self_host);
          by_source[b] += n;
          if (b === "search") by_search[h] = (by_search[h] || 0) + n;
          else if (b === "fleet") by_fleet[h] = (by_fleet[h] || 0) + n;
          // by_other = 既不是搜索/AI/社交/兄弟站/本站的来源域 —— 真的有人从别处链过来。
          // 这是舰队第一方的外链监测:嵌入件、目录页、awesome-list 里的链接,送来过真人就出现在这里。
          else if (b === "other") by_other[h] = (by_other[h] || 0) + n;
        }
        const ai_ref = Object.values(by_host).reduce((a, b) => a + b, 0);
        // 钱线(2026-09-21 舰队钱线仪表盘,读侧 tools/fleet/money_line.py):只出聚合计数,剔 CI 自测。
        let money = null;
        try {
          const m = await env.EV.prepare(
            "SELECT name||'_28d' AS k, COUNT(*) AS n FROM ev WHERE day >= date('now','-28 days') AND name IN ('mcp_call','pick_open','out_click','calc_use','pack_open','pack_order','tradetwin_scan','tradetwin_action','tradetwin_paid','creem_checkout_click') AND (path IS NULL OR path NOT LIKE '/__ci%') AND (label IS NULL OR label NOT LIKE '__ci%') GROUP BY name"
          ).all();
          const ttState = tradetwinCheckoutState(env);
          money = {
            days: 28,
            tradetwin_checkout_ready: ttState.configured,
            tradetwin_rails: { web3_bsc_usdt: ttState.web3Configured, card_checkout: ttState.cardConfigured },
          };
          for (const r of (m.results || [])) money[String(r.k)] = r.n | 0;
          const tf = await env.EV.prepare(
            "SELECT label, COUNT(*) AS n FROM ev WHERE day >= date('now','-28 days') AND name='tradetwin_action' AND (path IS NULL OR path NOT LIKE '/__ci%') AND label != '__ci' GROUP BY label"
          ).all().catch(() => ({ results: [] }));
          const funnel = {};
          for (const r of (tf.results || [])) {
            if (TRADETWIN_LABELS.has(String(r.label))) funnel[String(r.label)] = r.n | 0;
          }
          money.tradetwin_funnel_28d = funnel;
          const ord = await env.EV.prepare(
            "SELECT SUM(CASE WHEN refunded=0 THEN 1 ELSE 0 END) AS paid, SUM(CASE WHEN refunded!=0 THEN 1 ELSE 0 END) AS refunded FROM tradetwin_orders"
          ).first().catch(() => null);
          money.tradetwin_orders_by_state = ord ? { paid: ord.paid | 0, refunded: ord.refunded | 0 } : { paid: 0, refunded: 0 };
          const railRows = await env.EV.prepare(
            "SELECT provider, SUM(CASE WHEN refunded=0 THEN 1 ELSE 0 END) AS paid, SUM(CASE WHEN refunded!=0 THEN 1 ELSE 0 END) AS refunded FROM tradetwin_orders GROUP BY provider"
          ).all().catch(() => ({ results: [] }));
          const byRail = {};
          for (const rr of (railRows.results || [])) {
            if (rr.provider) byRail[String(rr.provider)] = { paid: rr.paid | 0, refunded: rr.refunded | 0 };
          }
          money.tradetwin_orders_by_rail = byRail;
          const pord = await env.EV.prepare(
            "SELECT SUM(CASE WHEN refunded=0 THEN 1 ELSE 0 END) AS paid, SUM(CASE WHEN refunded!=0 THEN 1 ELSE 0 END) AS refunded FROM pack_orders"
          ).first().catch(() => null);
          money.pack_orders_by_state = pord ? { paid: pord.paid | 0, refunded: pord.refunded | 0 } : { paid: 0, refunded: 0 };
          const subRow = await env.EV.prepare("SELECT COUNT(*) AS n FROM subs").first().catch(() => null);
          if (subRow && subRow.n != null) money.subs_total = subRow.n | 0;
        } catch (e) { money = null; }
        // 机器面读数(同窗 28 天)。只回聚合计数,**永不回 UA 字符串** —— 采集器的 UA 里出现过
        // 联系邮箱,原样吐出来就是把别人的个人信息搬上公开端点。
        const m = await env.EV.prepare(
          "SELECT substr(ref,1,60) AS ua, COUNT(*) AS n, COUNT(DISTINCT day) AS d, " +
          "COUNT(DISTINCT label) AS shapes, " +
          "SUM(CASE WHEN label LIKE '%:∅' THEN 0 ELSE 1 END) AS args " +
          "FROM ev WHERE name='mcp_call' AND day >= date('now','-28 days') GROUP BY substr(ref,1,60)"
        ).all().catch(() => ({ results: [] }));
        // variety = 同一调用方用过多少种不同的**参数形状**。本站按隐私选择只记参数名不记参数值,
        // 所以这里只能给形状多样性(eco 记了值,能给更强的口径);两者不可混为一谈,字段名因此不同。
        const mcp = { days: 28, variety: "shape_only", calls: 0, ci: 0, operator: 0, indexer: 0, other: 0, with_args: 0, callers: 0, demand_callers: 0, best: { calls: 0, days: 0, shapes: 0 } };
        for (const r of (m.results || [])) {
          const k = mcpClass(r.ua), n = r.n | 0, d = r.d | 0, shapes = r.shapes | 0, args = r.args | 0;
          mcp.calls += n; mcp[k] += n;
          if (k !== "other") continue;
          mcp.callers += 1;
          mcp.with_args += args;
          // 需求调用方(2026-09-24 预登记):≥10 次带参数调用、跨 ≥5 天、且形状多样性 ≥ 1/4 的调用次数。
          // 最后一条是这轮复盘加的:eco 的 `node` 调用方 180 次 / 20 天全带参数,但只有 9 种参数组合
          // —— 那是重放,不是使用。旧口径会把它判成需求,所以口径在任何人达标之前先收紧。
          if (args >= 10 && d >= 5 && shapes * 4 >= args) mcp.demand_callers += 1;
          if (n > mcp.best.calls) mcp.best = { calls: n, days: d, shapes };
        }
        return new Response(JSON.stringify({ ok: true, days: 28, human_pv, ai_ref, by_host, by_source, by_search, by_fleet, by_other, money, mcp, generated: new Date().toISOString() }), { headers });
      } catch (e) {
        return new Response(JSON.stringify({ ok: false, error: "query_failed" }), { status: 500, headers: noStore });
      }
      });
    }

    // /api/pop:2026-09-26 起走 cachedJson(1 小时);降级体(degraded:true)带 no-store,永不入缓存。
    if (url.pathname === "/api/pop" && request.method === "GET") {
      return cachedJson(request, env, ctx, 3600, async () => {
      const headers = { "content-type": "application/json", "cache-control": "public, max-age=3600" };
      try {
        const q = await env.EV.prepare(
          "SELECT label, SUM(name='pick_open') o, SUM(name='out_click') x FROM ev " +
          "WHERE name IN ('pick_open','out_click') AND ts > datetime('now','-28 days') " +
          "AND label != '' AND label != '__ci' GROUP BY label"
        ).all();
        const picks = {};
        for (const r of q.results) picks[r.label] = { o: r.o | 0, x: r.x | 0 };
        return new Response(JSON.stringify({ days: 28, picks }), { headers });
      } catch (e) {
        return new Response('{"days":28,"picks":{},"degraded":true}', { headers: { ...headers, "cache-control": "no-store" } });
      }
      });
    }

    let res = await env.ASSETS.fetch(request);
    const accept = request.headers.get("accept") || "";
    const isPrivateDelivery = url.pathname.startsWith("/delivery/") || url.pathname.startsWith("/packs-thanks");
    if (isPrivateDelivery && res.status === 200) {
      res = new Response(res.body, res);
      res.headers.set("cache-control", "private, no-store");
      res.headers.set("x-robots-tag", "noindex, nofollow");
      res.headers.set("referrer-policy", "no-referrer");
      return res;
    }
    // Static css/js get a day of edge/browser cache; JSON (trends.json/rising.json
    // refresh daily at 05:20 UTC) only 10 minutes so a reader never sees a day-old
    // trend badge; HTML stays uncached so content changes are visible immediately.
    const ctype = res.headers.get("content-type") || "";
    if (res.status === 200 && !ctype.includes("text/html")) {
      res = new Response(res.body, res);
      res.headers.set("cache-control", ctype.includes("json") ? "public, max-age=600" : "public, max-age=86400");
    }
    if (request.method === "GET" && accept.includes("text/html") && res.status === 200 && !isPrivateDelivery && !isMcpExcluded(request, url)) {
      const pvUa = request.headers.get("user-agent") || "";
      const pvCls = uaClass(pvUa);
      auditUa(env, ctx, pvUa, pvCls);
      await logRow(env, ctx, {
        name: "page_view",
        label: "",
        value: 0,
        path: url.pathname.slice(0, 80),
        ref: sanitizeReferer(request.headers.get("referer") || ""),
        ua_class: pvCls,
        country: request.cf && request.cf.country || ""
      });
    }
    // Analytics Shield: probes/automation/datacenter visits keep the page and the
    // GA4 loader tag, but the loader is marked so no gtag, page_view or engagement runs.
    return shieldHtml(request, res);
  }
};

export default withMonitorOptOut(withFleetAccount(fleetWrappedWorker));
