import {indexCatalogue, findCatalogueTools} from '../site/assets/mcp-catalog-search.mjs';
import {pageTools} from './mcp-pagination.mjs';
import {expandedTools, expandedCatalog, expandedCall, isExpandedTool, catalogueExample} from './mcp-expanded.mjs';
import {legacyCatalogueExample} from './mcp-legacy-examples.mjs';
import {sealFit} from '../site/assets/demand-tools.mjs';
import {validMeterEvent, meterReferralReport} from './meter-referral.mjs';
import {citationUrl} from './agent-sources.mjs';
import {guideTarget, publishedGuides, readGuide} from './mcp-guides.mjs';
import {drainTool, drainDecision} from './mcp-drain.mjs';
import {finderName, runnerName, compactTools, compactInstructions, compactSearch, validCompactRun, cellarResourceContents, cellarResourceListing} from './mcp-assistant.mjs';
import {CURATED_INSTRUCTIONS, CURATED_PROMPTS, CURATED_RESOURCES, buildCuratedTools, getCuratedPrompt, interactiveUrlFor, isCuratedDirectTool, readCuratedResource} from './mcp-curated.mjs';
import {exactGermanGuide, normalize as normalizeSearch} from '../site/assets/demand-discovery.mjs';
import {isAnalyticsPath, analyticsResponse} from '../../../tools/fleet-analytics/edge.mjs';
import {scannerResponse, shieldHtml} from '../../../tools/fleet-analytics/shield.mjs';
import {DISTRIBUTION_EVENTS,validDistribution,distributionGrowth} from './distribution-growth.mjs';
import {LAUNDRY_EVENTS,LAUNDRY_SEASON_EVENTS,validLaundryEvent} from './laundry-events.mjs';
import {BUYER_EVENTS,validBuyerEvent} from './buyer-events.mjs';
import {memberRoute,memberPage,secureMemberPage} from '../../../tools/member-studio/server.mjs';
import {videoGrowth} from './video-growth.mjs';
import {videoEntry} from './video-entry.mjs';
import {affiliateMetrics} from './affiliate-metrics.mjs';
import {affiliateAudit,THERMOSTAT_PAGE,THERMOSTAT_PACKAGE_EVENTS} from './affiliate-audit.mjs';
import {
  affiliateMeta, CELLAR_PAGE, taggedCellarModelEntry, taggedDrainEntry, taggedN90ModelEntry,
  taggedPortaSplitEntry, taggedWindowEntry, taggedWindowTikTokEntry, WINDOW_TIKTOK_WIDTH_EVENT,
  taggedLaundryMcpEntry,
  taggedLaundryMcpAction,
  vacuumOfferModel,
} from './affiliate-meta.mjs';
import {CELLAR_MODEL_ENTRY_URL} from './cellar-entry.mjs';
import {N90_ENTRY_URL, N90_TOOL_NAME} from './n90-entry.mjs';
import {LAUNDRY_ENTRY_TOOL, LAUNDRY_ENTRY_URL} from './laundry-mcp-entry.mjs';
import {COMPLETE_MCP_WEEK_SQL, completedMcpReports} from './mcp-adoption.mjs';
import {legacyMcpVersion, mcpRequestProtocol, SERVER_INFO_KEY, SUPPORTED_MCP_VERSIONS} from './mcp-protocol.mjs';
import {mcpClientSignal} from './mcp-client-signal.mjs';
import {buildOpenApiSpec, MCP_OBSERVABILITY_SQL, mcpArgShape, summarizeMcpObservability} from './mcp-openapi.mjs';
// The browser module guards DOM setup with typeof document; its pure decision
// function is also the MCP contract, so the two surfaces cannot route differently.
import {decide as decideMoisture} from '../site/assets/moisture-decision.mjs';
import {fetchVerifiedEcobackBrands, CACHE_REVALIDATE_SECONDS} from '../site/assets/eu-battery-compliance.mjs';
// getecoback.com — Cloudflare Worker in front of the static assets.
//
// Two jobs:
//   1. Canonical-URL 301s. Google indexed this site under 4 URL shapes per
//      page (http/https × www/bare × with/without .html), splitting ranking
//      signals. Canonical tags and the sitemap point at
//      https://getecoback.com/...*.html, so we 301 every variant onto that.
//   2. POST /api/subscribe — the "Hitze-Radar" alert subscription. Inserts the
//      email into the public.ecoback_subscribers table via PostgREST with the
//      public anon key. RLS lets anon INSERT only (with consent=true) and never
//      SELECT, so the list can never be read back with this key. No KV/D1
//      binding — just an outbound fetch — so this adds zero deploy risk. The
//      anon-insert path (RLS + email-normalising trigger) is verified.


// Which crawler, by name, for HTML requests only. evUaClass() already answers
// "is this a bot", but not "which one" — and that gap is what blocks the single
// biggest open question on this site. Google organic has sent 0 page views for
// weeks while DuckDuckGo, Bing, Ecosia and Yahoo carry the entire search
// channel. "Googlebot never comes" and "Googlebot comes constantly and Google
// ranks us nowhere" call for opposite responses (a technical problem to escalate
// versus a Search Console question), and from the JS beacon they look identical,
// because a crawler that does not run JS never appears in it at all.
//
// Deliberately narrow: a fixed allowlist of coarse names, recorded only for
// requests already classified as bots, never for human traffic. No user agent
// string is stored, so this adds no fingerprinting surface — it answers "did
// Googlebot fetch this page" and nothing else.
const CRAWLERS = [
  ["googlebot", /googlebot/i], ["google-extended", /google-extended/i],
  ["google-other", /googleother|google-inspectiontool|apis-google|mediapartners-google/i],
  ["bingbot", /bingbot|adidxbot|bingpreview/i],
  ["gptbot", /gptbot/i], ["oai-searchbot", /oai-searchbot/i], ["chatgpt-user", /chatgpt-user/i],
  ["claudebot", /claudebot|anthropic-ai|claude-web|claude-searchbot|claude-user/i],
  ["perplexity", /perplexitybot|perplexity-user/i],
  ["applebot", /applebot/i], ["duckduckbot", /duckduckbot|duckassistbot/i],
  ["yandex", /yandexbot/i], ["baidu", /baiduspider/i], ["seznam", /seznambot/i],
  ["petalbot", /petalbot/i], ["ccbot", /ccbot/i], ["amazonbot", /amazonbot/i],
  ["meta-ai", /meta-externalagent|facebookbot|facebookexternalhit/i],
  ["bytespider", /bytespider|tiktokspider/i],
  ["ahrefs", /ahrefsbot/i], ["semrush", /semrushbot/i], ["mj12", /mj12bot/i],
  ["dotbot", /dotbot/i], ["screamingfrog", /screaming frog/i],
  // Self-test bucket, not a real crawler. The deploy probes one page with this
  // agent so the whole path — user-agent match, waitUntil, D1 insert — is proven
  // in production instead of being assumed for a week and then found broken.
  // Probing with a Googlebot agent would have been easier and would have
  // fabricated Googlebot rows in the one dataset the decision depends on.
  // ANALYSIS MUST EXCLUDE bot='_selftest'.
  ["_selftest", /getecoback-crawlprobe/i],
];

function crawlerName(ua) {
  if (!ua) return "";
  for (const [name, re] of CRAWLERS) if (re.test(ua)) return name;
  return "";
}


// UA 家族留痕(2026-09-12 舰队进化,从 agiscorecard 移植)。只存 UA 前 48 字符 + 分类 + 计数;
// 不存完整 UA、不存 IP、不存任何能指到个人的东西。用途只有一个:像 09-12 那次一样,事后能回答
// 「这 288 次 human 到底是谁」,而不是猜。此前只有 agi 留这个痕,同一只探针在这里会以「增长」入日报。
// 写失败静默——统计永远不能影响访问;表由 CREATE TABLE IF NOT EXISTS 幂等建好,缺表也只是丢审计行。
function auditUa(env, ctx, ua, cls) {
  const db = env.EVENTS;
  if (!db) return;
  const p = db.prepare(
    "INSERT INTO ua_audit (day, ua_prefix, ua_class, hits) VALUES (date('now'), ?, ?, 1)" +
    " ON CONFLICT(day, ua_prefix, ua_class) DO UPDATE SET hits = hits + 1"
  ).bind((ua || "").slice(0, 48) || "(none)", cls).run().catch(() => {});
  if (ctx && ctx.waitUntil) ctx.waitUntil(p);
}

function evUaClass(ua) {
  if (!ua) return "none";
  if (/^getecoback-ci\b/i.test(ua) || /^curl\//i.test(ua) || /^Wget\//i.test(ua)) return "ci";
  if (/bot|crawler|spider|slurp|scrap|crawl|fetch|monitor|uptime|lighthouse|pagespeed|preview|headless|phantom|selenium|puppeteer|playwright|curl|wget|python|java|go-http|okhttp|libwww|httpclient|http-client|axios|node-fetch|undici|^node$|^node\/|feed|rss|validator|archive|semrush|ahrefs|dataforseo|mj12|dotbot|bytespider|petalbot|applebot|amazonbot|facebookexternalhit|embedly|gptbot|chatgpt|oai-search|claude|perplexity|ccbot|google-extended|panscient|censys|inspect|shodan|expanse|masscan|zgrab|scan|probe/i.test(ua)) return "bot";
  if (/mozilla/i.test(ua)) return "human";
  return "other";
}

const SUPABASE_URL = "https://uoijvtfrwlgixuogkyrz.supabase.co";
// Legacy anon JWT — accepted by PostgREST (/rest/v1) under the RLS policy.
const SUPABASE_ANON_KEY =
  "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InVvaWp2dGZyd2xnaXh1b2dreXJ6Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3ODIwODg0NjIsImV4cCI6MjA5NzY2NDQ2Mn0.TVYuRNyW17Qh_L58Mk6KCrUqUnOg98F6k0BlY9WlCFM";
const ALLOWED_ORIGINS = new Set([
  "https://getecoback.com",
  "https://www.getecoback.com",
]);
const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

function json(body, status, extraHeaders) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", ...(extraHeaders || {}) },
  });
}

async function handleSubscribe(request, env, ctx) {
  const origin = request.headers.get("Origin") || "";
  const cors = ALLOWED_ORIGINS.has(origin)
    ? { "access-control-allow-origin": origin, "vary": "Origin" }
    : {};

  if (request.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: {
        ...cors,
        "access-control-allow-methods": "POST, OPTIONS",
        "access-control-allow-headers": "content-type",
        "access-control-max-age": "86400",
      },
    });
  }
  if (request.method !== "POST") return json({ error: "method_not_allowed" }, 405, cors);

  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: "bad_json" }, 400, cors);
  }

  const email = String(body.email || "").trim().toLowerCase();
  const consent = body.consent === true;
  const locale = body.locale === "en" ? "en" : "de";
  const topics = Array.isArray(body.topics)
    ? body.topics.filter((t) => typeof t === "string").slice(0, 6)
    : [];
  const region = typeof body.region === "string" ? body.region.slice(0, 80) : null;
  const source = typeof body.source === "string" ? body.source.slice(0, 200) : null;
  const consentText = typeof body.consent_text === "string" ? body.consent_text.slice(0, 500) : null;

  if (!EMAIL_RE.test(email)) return json({ error: "invalid_email" }, 400, cors);
  if (!consent) return json({ error: "consent_required" }, 400, cors);

  const row = { email, locale, source, topics, region, consent, consent_text: consentText };

  const resp = await fetch(`${SUPABASE_URL}/rest/v1/ecoback_subscribers`, {
    method: "POST",
    headers: {
      apikey: SUPABASE_ANON_KEY,
      authorization: `Bearer ${SUPABASE_ANON_KEY}`,
      "content-type": "application/json",
      // Don't return the row (anon has no SELECT), and treat a duplicate email
      // as success rather than an error.
      prefer: "return=minimal,resolution=ignore-duplicates",
    },
    body: JSON.stringify(row),
  });

  if (resp.ok) {
    // Mirror the conversion into our own D1 the way handleSub2 does (2026-09-04):
    // the Supabase table cannot be read from CI or the session, so without this
    // row the newsletter path was the one funnel step invisible to the ledger.
    // Same column list as every other ev INSERT; telemetry never costs a response.
    try {
      if (env && env.EVENTS && ctx) {
        ctx.waitUntil(env.EVENTS.prepare(
          "INSERT INTO ev (day, name, page, ref, meta, country, ua_class) VALUES (date('now'), 'subscribe', ?, '', ?, ?, 'human')"
        ).bind(String(source || "").slice(0, 120), '{"source":"supabase"}',
          request.headers.get("cf-ipcountry") || "").run().catch(() => {}));
      }
    } catch (e) { /* never block the reply on telemetry */ }
    return json({ ok: true }, 200, cors);
  }
  // Duplicate email (unique violation) — already subscribed, still a success.
  if (resp.status === 409) return json({ ok: true, duplicate: true }, 200, cors);

  const detail = await resp.text().catch(() => "");
  return json({ error: "store_failed", status: resp.status, detail: detail.slice(0, 300) }, 502, cors);
}


// Fact-check alert capture (2026-08-23): the guide pages carry the traffic but
// had zero email capture; the exit popup is (rightly) occupied by affiliate
// rows. This second layer shows only AFTER the popup has had its shot
// (eb_pu_seen present). Store-first into our own D1 (the Supabase funnel has
// zero recorded conversions and cannot be probed from CI); Supabase stays a
// best-effort mirror via the existing endpoint contract. The promise is
// event-driven and keepable in NO-API mode: one mail when a viral device
// fails our fact-check — drafted by the session, pasted by the owner.
async function handleSub2(request, env, ctx) {
  const cors = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  };
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (request.method !== "POST") return json({ error: "method_not_allowed" }, 405, cors);
  let body;
  try { body = await request.json(); } catch { return json({ error: "bad_json" }, 400, cors); }
  const email = String(body.email || "").trim().toLowerCase().slice(0, 120);
  if (!EMAIL_RE.test(email)) return json({ error: "invalid_email" }, 400, cors);
  if (!body.consent) return json({ error: "consent_required" }, 400, cors);
  let stored = false;
  try {
    if (env.EVENTS) {
      await env.EVENTS.prepare(
        "INSERT OR IGNORE INTO subs (email, page, country, consent_text) VALUES (?,?,?,?)"
      ).bind(email, String(body.page || "").slice(0, 120),
        request.headers.get("cf-ipcountry") || "",
        String(body.consent_text || "").slice(0, 300)).run();
      stored = true;
      ctx.waitUntil(env.EVENTS.prepare(
        "INSERT INTO ev (day, name, page, ref, meta, country, ua_class) VALUES (date('now'), 'subscribe', ?, '', ?, ?, 'human')"
      ).bind(String(body.page || "").slice(0, 120), '{"source":"factcheck-alert"}',
        request.headers.get("cf-ipcountry") || "").run().catch(() => {}));
    }
  } catch (e) { /* fall through */ }
  return json({ ok: stored }, stored ? 200 : 502, cors);
}

const ONE_YEAR = 31536000;

// Cache-Control by asset type. The Worker runs in front of ASSETS (run_worker_first)
// and by default no explicit Cache-Control reaches the browser, so repeat visits and
// the edge revalidate more than they need to. HTML is refreshed on every deploy
// (often daily), so it stays ETag-revalidated (always fresh, but 304s are cheap);
// fingerprint-free static files get long/immutable caching to speed repeat loads —
// a Core Web Vitals win with no staleness risk for content pages.
function cacheControlFor(pathname) {
  if (pathname === "/" || pathname === "/en/" || pathname.endsWith("/") || pathname.endsWith(".html")) {
    return "public, max-age=60, s-maxage=900, stale-while-revalidate=3600";
  }
  if (/\.(svg|ico|png|jpe?g|webp|gif|woff2?)$/.test(pathname)) {
    return `public, max-age=${ONE_YEAR}, immutable`;
  }
  if (pathname.endsWith(".js") || pathname.endsWith(".css")) {
    // Filenames aren't fingerprinted, so cap at a day rather than immutable.
    return "public, max-age=86400";
  }
  if (/\.(xml|txt|json|webmanifest)$/.test(pathname)) {
    // sitemap / robots / feed / manifest — rebuilt per deploy, keep crawler-fresh.
    return "public, max-age=3600";
  }
  return "public, max-age=3600";
}

// Readable evidence for explicit Markdown clients. Citations remain linked to
// original references; accessibility is not a guarantee of AI citation/ranking.
export function htmlToMarkdown(html, path) {
  const titleM = html.match(/<title>([\s\S]*?)<\/title>/i);
  const descM = html.match(/<meta[^>]+name=["']description["'][^>]+content=["']([^"']*)["']/i);
  const artM = html.match(/<article[^>]*>([\s\S]*?)<\/article>/i);
  const mainM = artM ? null : html.match(/<main[^>]*>([\s\S]*?)<\/main>/i);
  let body = artM ? artM[1] : (mainM ? mainM[1] : html);
  // The homepage has no <article>, so without this the whole <head> — title,
  // meta, JSON-LD — lands in the body and the title prints twice. It is also
  // the most-crawled path on the domain, so it is the one that must read well.
  body = body.replace(/<head[\s\S]*?<\/head>/i, " ")
    .replace(/<!--EB_[A-Z]+-->[\s\S]*?<!--\/EB_[A-Z]+-->/g, " ")
    .replace(/<script[\s\S]*?<\/script>/gi, " ")
    .replace(/<style[\s\S]*?<\/style>/gi, " ")
    .replace(/<nav[\s\S]*?<\/nav>/gi, " ")
    .replace(/<footer[\s\S]*?<\/footer>/gi, " ")
    .replace(/<h([1-6])[^>]*>([\s\S]*?)<\/h\1>/gi, (m, lvl, t) => `\n\n${"#".repeat(Number(lvl))} ${t}\n`)
    .replace(/<a\b[^>]*href=["']([^"']+)["'][^>]*>([\s\S]*?)<\/a>/gi, (m, href, t) => {
      const text = t.replace(/<[^>]+>/g, "").trim();
      if (!text) return "";
      const rel=m.split('>',1)[0].match(/\brel=["']([^"']*)["']/i)?.[1]||'';
      const source=citationUrl(href.replace(/&amp;/g,'&'),rel);
      if(source)return `[${text}](${source})`;
      return /^\/(?!\/)/.test(href) ? `[${text}](https://getecoback.com${href})` : text;
    })
    .replace(/<(strong|b)[^>]*>([\s\S]*?)<\/\1>/gi, (m, tag, t) => `**${t.replace(/<[^>]+>/g, "").trim()}**`)
    .replace(/<li[^>]*>/gi, "\n- ")
    .replace(/<\/(p|div|tr|table|ul|ol|section)>/gi, "\n")
    .replace(/<\/t[dh]>/gi, " | ")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
    .replace(/[ \t]+/g, " ").replace(/ ?\n ?/g, "\n")
    // Stripped navigation and icon-only links leave behind empty bullets.
    .replace(/^-\s*$/gm, "")
    .replace(/\n{3,}/g, "\n\n").trim();
  const head = [
    `# ${titleM ? titleM[1].trim() : path}`,
    descM ? `\n> ${descM[1].trim()}` : "",
    `\nQuelle: https://getecoback.com${path}`,
  ].filter(Boolean).join("\n");
  return `${head}\n\n${body}\n\n---\n${MCP_DISCLOSURE}\n`;
}

function wantsMarkdown(request, pathname) {
  if (!(DIR_INDEXES.has(pathname) || pathname.endsWith(".html"))) return false;
  const accept = request.headers.get("accept") || "";
  // Only an explicit ask. Browsers send text/html and */* and must never be
  // handed Markdown by accident.
  return /\btext\/markdown\b/i.test(accept);
}

async function serveMarkdown(request, env, pathname, assetPath) {
  let res;
  try {
    const u = new URL(request.url);
    u.pathname = assetPath;
    res = await env.ASSETS.fetch(new Request(u.toString(), { headers: { accept: "text/html" } }));
  } catch (e) {
    res = null;
  }
  if (!res || !res.ok) return null;
  let html = "";
  try { html = await res.text(); } catch (e) { return null; }
  if (!html) return null;
  let md = "";
  // The build mirror preserves sourced decision tables outside <article>.
  // Reuse it for content negotiation instead of dropping those facts at edge.
  if (assetPath.endsWith('.html')) {
    try {
      const u=new URL(request.url);u.pathname=assetPath.replace(/\.html$/,'.md');u.search='';
      const mirror=await env.ASSETS.fetch(new Request(u.toString()));
      const type=mirror.headers.get('content-type')||'';
      if(mirror.ok && /text\/(markdown|plain)/i.test(type)) {
        const text=await mirror.text();
        if(text.startsWith('# ') && text.includes('https://getecoback.com'+pathname))md=text;
      }
    } catch { /* Missing optional mirrors fall back to the HTML converter. */ }
  }
  if(!md)try { md = htmlToMarkdown(html, pathname); } catch (e) { return null; }
  if (!md) return null;
  try {
    const ua = request.headers.get("user-agent") || "";
    // The deploy workflow asserts this route on every build. Day one of md_serve
    // was four rows, all of them that curl — which reads exactly like early AI
    // adoption and is not. The same mistake (an indexer counted as a third-party
    // client) has been made twice before on mcp_call, so the check goes in now.
    const isCi = /^getecoback-ci\b/i.test(ua) || /^curl\//i.test(ua) || /^Wget\//i.test(ua);
    if (env.EVENTS && !isCi) {
      await env.EVENTS.prepare(
        "INSERT INTO ev (day, name, page, ref, meta, country, ua_class) VALUES (date('now'), 'md_serve', ?, '', ?, ?, ?)"
      ).bind(pathname.slice(0, 120), JSON.stringify({ ua: ua.slice(0, 80) }),
        request.headers.get("cf-ipcountry") || "", evUaClass(ua)).run();
    }
  } catch (e) { /* telemetry must never cost a response */ }
  return new Response(md, {
    headers: {
      "content-type": "text/markdown; charset=utf-8",
      "cache-control": "public, max-age=0, must-revalidate",
      // Without this, a cache could hand the Markdown to a browser.
      "vary": "Accept",
    },
  });
}

async function serveAsset(request, env, pathname, ctx) {
  const response = await env.ASSETS.fetch(request);
  // Only strengthen caching for successful hits; leave 404s/errors short-lived.
  if (!response.ok) return response;
  const headers = new Headers(response.headers);
  headers.set("cache-control", cacheControlFor(pathname));
  // Agent surfaces (2026-08-29): per-page .md mirrors are for reading and
  // citing by assistants, never for ranking — the HTML page stays canonical.
  if (pathname.endsWith(".md")) {
    if (pathname !== "/SKILL.md") headers.set("x-robots-tag", "noindex");
    headers.set("content-type", "text/markdown; charset=utf-8");
  }
  if ((headers.get("content-type") || "").includes("text/html")) {
    const mdHref = pathname === "/" ? "/index.md" : pathname.endsWith(".html") ? pathname.slice(0, -5) + ".md" : "";
    const links = ['</.well-known/ai-catalog.json>; rel="ai-catalog"', '</.well-known/mcp.json>; rel="mcp-server"', '</.well-known/openapi.json>; rel="service-desc"; type="application/json"'];
    if (mdHref) links.unshift(`<https://getecoback.com${mdHref}>; rel="alternate"; type="text/markdown"`);
    headers.set("link", links.join(", "));
    headers.set("vary", "Accept");
  }
  const out = new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
  // Second-layer capture only on German guide pages (the traffic), never on
  // legal pages or the EN mirror; edge-injected so no page rebuild is needed.
  // Server-side crawler log. HTML only, allowlisted crawlers only, one row per
  // fetch, written after the response via waitUntil so it can never slow a
  // request or fail one. Everything else — humans, assets, unknown agents — is
  // not logged at all.
  if ((headers.get("content-type") || "").includes("text/html")) {
    const bot = crawlerName(request.headers.get("user-agent") || "");
    if (bot && env.EVENTS && ctx && ctx.waitUntil) {
      ctx.waitUntil(env.EVENTS.prepare(
        "INSERT INTO ev (day, name, page, ref, meta, country, ua_class) VALUES (date('now'), 'crawl', ?, '', ?, ?, 'bot')"
      ).bind(pathname.slice(0, 200), JSON.stringify({ bot }),
        request.headers.get("cf-ipcountry") || "").run().catch(() => {}));
    }
  }
  return shieldHtml(request, out);
}

// First-party, cookieless event collection (own D1). Replaces the dependency on
// a third-party analytics subscription: the same events the pages already send
// to GA4 are mirrored here, so the funnel stays measurable even when the
// external tool lapses. Privacy: no cookies, no IP, no user id, no fingerprint
// — only an event name, the page path, a coarse referrer host and the country
// header Cloudflare already provides. That is aggregate, non-personal data, so
// no consent banner is required and nothing here identifies a visitor.
const EV_NAMES = new Set([
  ...DISTRIBUTION_EVENTS,
  "eco_meter_from_guide", "eco_meter_guide_view", "eco_meter_guide_click",
  ...BUYER_EVENTS,
  "eco_moisture_example", "eco_moisture_check", "eco_moisture_save", "eco_moisture_export",
  ...LAUNDRY_EVENTS,
  ...Object.keys(THERMOSTAT_PACKAGE_EVENTS),
  "crawl",
  "tool_complete", // Local category tools; path and empty-metadata gate below.
  "eco_window_width_check",
  "page_view", "bio_card_click", "shortcode_jump", "affiliate_click", "affiliate_outbound_click", "b2b_intent", "ecoback_b2b_audit_handoff", "lead_intent", "outbound_choice", "cold_now", "strom_now",
  "feuchte_now",
  "embed_copy", "share", "video_play", "btu_calc", "hitze_check", "heat_check",
  "strom_check", "bkw_calc", "heizkosten_calc", "taupunkt_check",
  "standort_check", "strompreis_api", "widget_view",
  "stromkosten_calc", "speicher_calc", "subscribe", "subscribe_confirmed",
  "profile_save", "profile_use", "profile_clear", "heat_now", "seal_fit",
  "hose_fit", "panel_fit", "popup_view", "popup_click", "popup_close", "site_search",
  "mcp_call", "mcp_probe", "mcp_install_click", "tariff_click", "strom_partner_click", "foerder_check",
  "storage_home",
  // Autumn home block + self-updating rising rail (2026-08-25/26).
  "herbst_home", "rising_guide",
  // Season bridge, instrumented 2026-08-27: the block existed on 13 pages and
  // fired nothing, so "nobody crosses the seasons" and "the component is inert"
  // were indistinguishable. check_events.py fails the build if this drifts.
  "season_bridge",
  // Tools audit 2026-09-22: three calculators fired nothing at all, so "nobody used it"
  // and "it never reported" were the same reading. Country calculators (5 pages),
  // pro-werkzeuge (3 runs), infrarot Watt-Rechner.
  "solution_calc", "pro_tool_run", "watt_calc",
  // Deal-calendar band (2026-09-24): the Prime-trial link pays a fixed Amazon
  // bounty, not a product commission. The page trackers still log it as an
  // affiliate_click (any amazon.de link does); this event is the clean count.
  "bounty_click",
  // CBAM / EUDR evidence checkers (2026-09-25). Name, tool and language only —
  // the checkers promise that answers never leave the page, and
  // tools/test_eu_evidence.cjs fails if a beacon carries anything else.
  "evidence_check", "evidence_download",
  // Written server-side by serveMarkdown (crawlers run no JS), listed here so
  // the event vocabulary stays in one place.
  "md_serve",
]);

// Live heat state for the site itself. Demand on this site is event-driven — a
// heatwave multiplies searches for portable cooling — but the seasonal rotation
// only knows the month, so during the days that matter the site said nothing.
// The Worker fetches the forecast (open-meteo, keyless) and caches it at the
// edge for an hour, so the visitor's browser never talks to a third party: no
// consent question, no third-party cost on the page.
// Three cities rather than seven: enough to catch a regional heatwave, few
// enough that the whole thing finishes fast. Every step is guarded — a forecast
// outage, a slow upstream or a Cache API problem must degrade to "nothing to
// report", never to an empty response, because callers treat empty as broken.
const HEAT_CITIES = [
  ["Berlin", 52.52, 13.41], ["Frankfurt", 50.11, 8.68], ["München", 48.14, 11.58],
];
const HEAT_NOTHING = { level: 0, region: "", temp: null, day: "" };
const HEAT_FORECAST_DAYS = 3;
const HEAT_SOURCE = "https://open-meteo.com/en/docs";
const HEAT_GUIDE = "https://getecoback.com/guide/hitze-check.html";

async function cityMax(name, lat, lon) {
  try {
    const r = await fetch(
      `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}` +
      `&daily=temperature_2m_max&forecast_days=${HEAT_FORECAST_DAYS}&timezone=Europe%2FBerlin`,
      { signal: AbortSignal.timeout(6000) });
    if (!r.ok) return null;
    const d = await r.json();
    const temps = d?.daily?.temperature_2m_max;
    const days = d?.daily?.time;
    if (!Array.isArray(temps) || !Array.isArray(days)) return null;
    const coveredDays = new Set();
    let top = null;
    for (let i = 0; i < HEAT_FORECAST_DAYS; i++) {
      const temp = temps[i];
      const day = days[i];
      if (!Number.isFinite(temp) || typeof day !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(day)) continue;
      coveredDays.add(day);
      if (top === null || temp > top.temp) top = {region: name, temp, day};
    }
    return top && {...top, availableDays: coveredDays.size};
  } catch {
    return null;
  }
}

// The bare reading, shared by the JSON endpoint and the MCP tool.
async function heatReading() {
  const readings = await Promise.all(HEAT_CITIES.map(([name, lat, lon]) => cityMax(name, lat, lon)));
  const coverage = HEAT_CITIES.map(([city], index) => ({
    city,
    available_days: readings[index]?.availableDays ?? 0,
  }));
  let best = {...HEAT_NOTHING};
  for (const reading of readings) {
    if (reading && (best.temp === null || reading.temp > best.temp)) {
      const {region, temp, day} = reading;
      best = {level: temp >= 32 ? 2 : temp >= 28 ? 1 : 0, region, temp, day};
    }
  }
  const forecast_status = best.temp === null ? "unavailable"
    : coverage.every(({available_days}) => available_days === HEAT_FORECAST_DAYS) ? "available"
    : "partial";
  return {...best, forecast_status, coverage};
}

// Cold counterpart (2026-08-20, owner: winter trigger). Same three cities,
// 7-day minimum instead of 3-day maximum — a heating purchase has a longer
// decision runway than a fan. Thresholds: 0 °C = level 1 (Frost), -6 °C =
// level 2 (strenger Frost). Same defensive contract: failure degrades to
// level 0, never to a broken response.
async function cityMin(name, lat, lon) {
  try {
    const r = await fetch(
      `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}` +
      `&daily=temperature_2m_min&forecast_days=7&timezone=Europe%2FBerlin`,
      { signal: AbortSignal.timeout(6000) });
    if (!r.ok) return null;
    const d = await r.json();
    const temps = (d && d.daily && d.daily.temperature_2m_min) || [];
    const days = (d && d.daily && d.daily.time) || [];
    let low = null;
    temps.forEach((t, i) => {
      if (typeof t === "number" && (low === null || t < low.temp)) {
        low = { region: name, temp: t, day: days[i] || "" };
      }
    });
    return low;
  } catch (e) {
    return null;
  }
}

async function coldReading() {
  let worst = { level: 0, region: "", temp: null, day: "" };
  try {
    const results = await Promise.all(HEAT_CITIES.map(([n, la, lo]) => cityMin(n, la, lo)));
    for (const c of results) {
      if (c && (worst.temp === null || c.temp < worst.temp)) worst = { level: 0, ...c };
    }
    if (worst.temp !== null) worst.level = worst.temp <= -6 ? 2 : worst.temp <= 0 ? 1 : 0;
  } catch (e) {
    worst = { level: 0, region: "", temp: null, day: "" };
  }
  return worst;
}

// Autumn live number (2026-08-31). EB_HEATNOW renders only from 28 °C and sits
// on 11 of the 12 top-earning pages, so the site's one "a chat answer cannot
// hold this" hook goes dark for eight months exactly as the humidity season
// starts, and luftentfeuchter-40-qm (the best autumn converter) never had one.
//
// Dew point is the right autumn counterpart because the verdict genuinely
// flips on it — but against the COLD SURFACE, not the room air. A first draft
// here compared it to 20 °C indoor air and was wrong: at 15 °C / 95 % outside
// the dew point is 14.2 °C, which still dries a 20 °C room. Condensation forms
// on the coldest surface — the corner behind a wardrobe on an exterior wall, an
// unheated cellar wall — and that is why airing a cellar on a mild damp day
// makes it wetter, the classic mistake this site already documents.
//
// Two references, because the answer differs by room and both are honest
// approximations the page states out loud (and links to the Taupunkt tool for
// the reader's own measured surface):
//   ~15 °C — cold corner on an exterior wall in a heated room
//   ~13 °C — wall in an unheated cellar
// Above both, airing cannot dry anything and a dehumidifier is not an upsell,
// it is the only remaining physical answer.
const DEW_WALL = 15;         // cold corner, heated room
const DEW_CELLAR = 13;       // unheated cellar wall
const DEW_NOTHING = { ok: false, level: 0, region: "", temp: null, rh: null, dew: null };

// Magnus formula (a = 17.62, b = 243.12 °C). Checked against published dew
// point tables at six points, all within 0.1 K.
function dewPoint(t, rh) {
  if (typeof t !== "number" || typeof rh !== "number" || rh <= 0 || rh > 100) return null;
  const a = 17.62, b = 243.12;
  const g = Math.log(rh / 100) + (a * t) / (b + t);
  const d = (b * g) / (a - g);
  return Number.isFinite(d) ? Math.round(d * 10) / 10 : null;
}

async function cityDew(name, lat, lon) {
  try {
    const r = await fetch(
      `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}` +
      `&current=temperature_2m,relative_humidity_2m&timezone=Europe%2FBerlin`,
      { signal: AbortSignal.timeout(6000) });
    if (!r.ok) return null;
    const d = await r.json();
    const t = d && d.current && d.current.temperature_2m;
    const rh = d && d.current && d.current.relative_humidity_2m;
    const dew = dewPoint(t, rh);
    return dew === null ? null : { region: name, temp: t, rh, dew };
  } catch (e) {
    return null;
  }
}

async function dewReading() {
  try {
    const results = await Promise.all(HEAT_CITIES.map(([n, la, lo]) => cityDew(n, la, lo)));
    // Worst case of the three. Reporting the friendliest city would tell a
    // reader to open the window on a day their own region cannot afford it.
    let worst = null;
    for (const c of results) if (c && (worst === null || c.dew > worst.dew)) worst = c;
    if (!worst) return DEW_NOTHING;
    // 1: airing dries everywhere. 2: fine in the room, wets the cellar.
    // 3: airing dries nothing — only a dehumidifier removes water now.
    const level = worst.dew <= DEW_CELLAR ? 1 : worst.dew <= DEW_WALL ? 2 : 3;
    return { ok: true, level, wall_ref: DEW_WALL, cellar_ref: DEW_CELLAR, ...worst };
  } catch (e) {
    return DEW_NOTHING;
  }
}

// Which marketplace a reader can actually buy from. The US switch used to
// decide this from the browser clock alone (Intl timezone starting "America/"),
// and on 2026-09-08 a click proved that wrong: a reader Cloudflare geolocated to
// the United States, on a page that carries the switch, clicking a term the rules
// do cover ("pinguino"), still went to amazon.de. A browser that reports UTC —
// Firefox with resistFingerprinting does exactly that, and so do VPNs and
// travellers — never matches "America/" and never gets switched.
//
// The country is known here, at the edge, for free. It deliberately does NOT go
// into the HTML: guide pages are served "public, max-age=0, must-revalidate", so
// a per-country value baked into the body could be held by a shared cache and
// handed to the wrong country. This endpoint is no-store instead, and the page
// only calls it when the clock is genuinely ambiguous — never for the European
// visitors who are 84 % of the traffic.
function handleGeo(request) {
  const c = (request.headers.get("CF-IPCountry") || "").toUpperCase();
  return new Response(JSON.stringify({ c: /^[A-Z]{2}$/.test(c) ? c : "" }), {
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "access-control-allow-origin": "*",
    },
  });
}

async function handleFeuchte() {
  const cacheKey = new Request("https://getecoback.com/__feuchte");
  let cache = null;
  try {
    cache = caches.default;
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
  } catch (e) {
    cache = null;
  }
  const payload = await dewReading();
  const resp = json(payload, 200, { "cache-control": "public, max-age=3600" });
  // Same rule as handleHeat: never freeze a failure into the cache for an hour.
  if (cache && payload.ok) {
    try { await cache.put(cacheKey, resp.clone()); } catch (e) { /* cache is optional */ }
  }
  return resp;
}

async function handleHeat() {
  const cacheKey = new Request("https://getecoback.com/__heat");
  let cache = null;
  try {
    cache = caches.default;
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
  } catch (e) {
    cache = null;
  }

  const [best, cold] = await Promise.all([heatReading(), coldReading()]);
  const payload = { ...best, cold };

  const resp = json(payload, 200, { "cache-control": "public, max-age=3600" });
  // Only cache a real reading; caching a failure would freeze the site silent
  // for an hour on a day that might actually be hot.
  if (cache && (best.temp !== null || cold.temp !== null)) {
    try { await cache.put(cacheKey, resp.clone()); } catch (e) { /* cache is optional */ }
  }
  return resp;
}

// --- Exchange electricity prices, fetched on the server instead of in the
// reader's browser. The radar used to call api.awattar.de and smard.de directly
// from the page, which meant (a) every visitor contacted two third parties we
// never asked consent for, and (b) the site's flagship energy tool silently
// fell back to "couldn't load" whenever either host refused a cross-origin
// request. Same shape as /api/heat: two sources with individual timeouts, an
// edge cache, and a response that is always valid JSON — a failure returns
// {ok:false} and is never cached, so a bad minute doesn't freeze the day. ---
function stromHoursFromAwattar(d, t0, t1) {
  const out = [];
  for (const e of (d && d.data) || []) {
    if (e.start_timestamp >= t0 && e.start_timestamp < t1) {
      out.push({ h: new Date(e.start_timestamp).getUTCHours(), ct: e.marketprice / 10 });
    }
  }
  return out;
}

function berlinDayBounds(now) {
  const timeZone = "Europe/Berlin";
  const calendar = new Intl.DateTimeFormat("en-GB", {
    timeZone, year: "numeric", month: "numeric", day: "numeric",
  });
  const { year, month, day } = Object.fromEntries(
    calendar.formatToParts(now).map(({ type, value }) => [type, Number(value)]),
  );
  const berlinHour = new Intl.DateTimeFormat("en-GB", {
    timeZone, hour: "numeric", hourCycle: "h23",
  });
  // Berlin changes offsets after local midnight. Use each date's own offset.
  const localMidnight = (utcMidnight) => utcMidnight - Number(berlinHour.format(utcMidnight)) * 3600000;
  return [localMidnight(Date.UTC(year, month - 1, day)), localMidnight(Date.UTC(year, month - 1, day + 1))];
}

async function stromReading(t0, t1) {
  try {
    const r = await fetch(`https://api.awattar.de/v1/marketdata?start=${t0}&end=${t1}`, {
      signal: AbortSignal.timeout(6000),
      headers: { accept: "application/json" },
    });
    if (r.ok) {
      const hours = stromHoursFromAwattar(await r.json(), t0, t1);
      if (hours.length >= 6) return { ok: true, src: "aWATTar/EPEX", hours };
    }
  } catch (e) { /* fall through to SMARD */ }

  try {
    const idxR = await fetch("https://www.smard.de/app/chart_data/4169/DE/index_hour.json",
      { signal: AbortSignal.timeout(6000) });
    if (idxR.ok) {
      const idx = await idxR.json();
      const ts = idx.timestamps.findLast((start) => start <= t0);
      if (ts !== undefined) {
        const dR = await fetch(`https://www.smard.de/app/chart_data/4169/DE/4169_DE_hour_${ts}.json`,
          { signal: AbortSignal.timeout(6000) });
        if (dR.ok) {
          const d = await dR.json();
          const hours = [];
          for (const s of d.series || []) {
            if (s[0] >= t0 && s[0] < t1 && s[1] !== null) {
              hours.push({ h: new Date(s[0]).getUTCHours(), ct: s[1] / 10 });
            }
          }
          if (hours.length >= 6) return { ok: true, src: "SMARD/Bundesnetzagentur", hours };
        }
      }
    }
  } catch (e) { /* both sources down */ }

  return { ok: false, src: null, hours: [] };
}

async function handleStrom() {
  const now = new Date();
  const [t0, t1] = berlinDayBounds(new Date());
  const cacheKey = new Request(`https://getecoback.com/__strom?day=${t0}`);
  let cache = null;
  try {
    cache = caches.default;
    const cached = await cache.match(cacheKey);
    if (cached) return cached;
  } catch (e) {
    cache = null;
  }
  const data = await stromReading(t0, t1);
  // Day-ahead prices are fixed once published, so half an hour of edge cache
  // costs nothing in accuracy and keeps the upstreams unbothered.
  const remainingSeconds = Math.max(0, Math.floor((t1 - Date.now()) / 1000));
  const maxAge = Math.min(1800, remainingSeconds);
  const resp = json(data, 200, { "cache-control": `public, max-age=${maxAge}` });
  if (cache && data.ok && maxAge > 0) {
    try { await cache.put(cacheKey, resp.clone()); } catch (e) { /* cache is optional */ }
  }
  return resp;
}

async function handleEvent(request, env, ctx) {
  // Embeds live on other people's sites, so this endpoint accepts any origin.
  // Safe because it stores no personal data and only whitelisted event names.
  const cors = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  };
  if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
  if (request.method !== "POST") return json({ error: "method_not_allowed" }, 405, cors);
  if (!env.EVENTS) return json({ ok: false, error: "no_binding" }, 200, cors);

  let body;
  try { body = await request.json(); } catch { return json({ error: "bad_json" }, 400, cors); }

  if (!body || typeof body !== 'object' || Array.isArray(body)) return json({ error: "bad_json" }, 400, cors);
  const name = String(body.n || "").slice(0, 40);
  if (!EV_NAMES.has(name)) return json({ ok: false, error: "unknown_event" }, 200, cors);

  if (["page_view", "affiliate_click", "shortcode_jump"].includes(name)) {
    const reqUrl = new URL(request.url);
    if (
      reqUrl.searchParams.has("__probe") ||
      reqUrl.searchParams.has("ci_audit")
    ) {
      return json({ ok: true, skipped: true }, 200, cors);
    }
  }

  const meterEvent = ['eco_meter_from_guide','eco_meter_guide_view','eco_meter_guide_click'].includes(name);
  if (meterEvent) {
    if (!validMeterEvent(body, request)) return json({ok:false,error:'invalid_meter_referral'},400,cors);
    if (request.headers.get('dnt') === '1' || request.headers.get('sec-gpc') === '1' ||
        evUaClass(request.headers.get('user-agent') || '') !== 'human') return json({ok:true,skipped:true},200,cors);
  }

  if(name==='tool_complete') {
    const metadata=body.m;
    if(body.p!=='/produkte.html'||Object.keys(body).some(k=>!['n','p','r','m'].includes(k))
       ||(metadata!=null&&(typeof metadata!=='object'||Array.isArray(metadata)||Object.keys(metadata).length)))
      return json({ok:false,error:'invalid_catalog_tool_event'},400,cors);
    if(request.headers.get('dnt')==='1'||request.headers.get('sec-gpc')==='1'||evUaClass(request.headers.get('user-agent')||'')!=='human')return json({ok:true,skipped:true},200,cors);
  }
  if(DISTRIBUTION_EVENTS.includes(name)) {
    if(!validDistribution(body))return json({ok:false,error:'invalid_distribution'},400,cors);
    if(request.headers.get('dnt')==='1'||request.headers.get('sec-gpc')==='1'||evUaClass(request.headers.get('user-agent')||'')!=='human')return json({ok:true,skipped:true},200,cors);
  }
  if(name.startsWith('eco_moisture_')) {
    if(!['/guide/luftfeuchtigkeit-senken.html','/guide/richtig-lueften-im-winter.html'].includes(body.p)||!body.m||Array.isArray(body.m)||typeof body.m!=='object'||Object.keys(body.m).length) return json({ok:false,error:'invalid_moisture_event'},400,cors);
    if(request.headers.get('dnt')==='1'||request.headers.get('sec-gpc')==='1'||evUaClass(request.headers.get('user-agent')||'')!=='human')return json({ok:true,skipped:true},200,cors);
  }
  if(BUYER_EVENTS.includes(name)) {
    if(!validBuyerEvent(body))return json({ok:false,error:'invalid_buyer_event'},400,cors);
    if(request.headers.get('dnt')==='1'||request.headers.get('sec-gpc')==='1'||evUaClass(request.headers.get('user-agent')||'')!=='human')return json({ok:true,skipped:true},200,cors);
  }
  if(LAUNDRY_EVENTS.includes(name)) {
    if(!validLaundryEvent(body))return json({ok:false,error:'invalid_laundry_event'},400,cors);
    if(request.headers.get('dnt')==='1'||request.headers.get('sec-gpc')==='1'||request.headers.get('x-probe')==='1'||evUaClass(request.headers.get('user-agent')||'')!=='human')return json({ok:true,skipped:true},200,cors);
  }
  const thermostatPackage = Object.hasOwn(THERMOSTAT_PACKAGE_EVENTS,name);
  if (thermostatPackage) {
    const url = new URL(request.url);
    if (body.p !== THERMOSTAT_PAGE || Object.keys(body).sort().join(',') !== 'n,p' ||
        request.headers.get('origin') !== url.origin) {
      return json({ok:false,error:'invalid_thermostat_package_event'},400,cors);
    }
    if (request.headers.get('dnt') === '1' || request.headers.get('sec-gpc') === '1' ||
        request.headers.get('x-probe') === '1' || url.searchParams.has('__probe') ||
        evUaClass(request.headers.get('user-agent') || '') !== 'human') {
      return json({ok:true,skipped:true},200,cors);
    }
  }
  const page = String(body.p || "").slice(0, 200);
  // Referrer reduced to its host — enough to tell Google from ChatGPT, not
  // enough to reconstruct anyone's browsing.
  let ref = "";
  try { ref = body.r ? new URL(String(body.r)).hostname.slice(0, 100) : ""; } catch { ref = ""; }
  const evUa = request.headers.get("user-agent") || "";
  const evCls = evUaClass(evUa);
  const drainEntry = taggedDrainEntry(body, request, evCls);
  const windowEntry = taggedWindowEntry(body, request, evCls);
  const windowTikTokEntry = taggedWindowTikTokEntry(body, request, evCls);
  const windowTikTokWidth = name === WINDOW_TIKTOK_WIDTH_EVENT;
  if (windowTikTokWidth && !windowTikTokEntry) {
    return json({ok:false,error:'invalid_window_tiktok_event'},400,cors);
  }
  const portasplitEntry = taggedPortaSplitEntry(body, request, evCls);
  const cellarModelEntry = taggedCellarModelEntry(body, request, evCls);
  const n90Entry = taggedN90ModelEntry(body, request, evCls);
  const laundryEntry = taggedLaundryMcpEntry(body, request, evCls);
  const vacuumModel = vacuumOfferModel(body, request, evCls);
  let metadata = body.m;
  if (metadata?.mcp_profile !== undefined || metadata?.mcp_cellar_link !== undefined ||
      metadata?.mcp_n90_link !== undefined || metadata?.mcp_n90_entry !== undefined ||
      metadata?.mcp_client_signal !== undefined || metadata?.window_tiktok_entry !== undefined ||
      metadata?.mcp_laundry_entry !== undefined || metadata?.mcp_laundry_link !== undefined ||
      metadata?.vacuum_model !== undefined) {
    metadata = {...metadata};
    delete metadata.mcp_profile;
    delete metadata.mcp_cellar_link;
    delete metadata.mcp_n90_link;
    delete metadata.mcp_n90_entry;
    delete metadata.mcp_client_signal;
    delete metadata.mcp_laundry_entry;
    delete metadata.mcp_laundry_link;
    delete metadata.window_tiktok_entry;
    delete metadata.vacuum_model;
  }
  if (name === 'page_view' && page === CELLAR_PAGE && (drainEntry || metadata?.mcp_drain_entry !== undefined)) {
    metadata = {...metadata};
    delete metadata.mcp_drain_entry;
    if (drainEntry) metadata.mcp_drain_entry = 1;
  }
  if (name === 'page_view' && (windowEntry || metadata?.mcp_window_entry !== undefined)) {
    metadata = {...metadata};
    delete metadata.mcp_window_entry;
    if (windowEntry) metadata.mcp_window_entry = 1;
  }
  if (name === 'page_view' && (portasplitEntry || metadata?.mcp_portasplit_entry !== undefined)) {
    metadata = {...metadata};
    delete metadata.mcp_portasplit_entry;
    if (portasplitEntry) metadata.mcp_portasplit_entry = 1;
  }
  if (name === 'page_view' && (cellarModelEntry || metadata?.mcp_cellar_entry !== undefined)) {
    metadata = {...metadata};
    delete metadata.mcp_cellar_entry;
    if (cellarModelEntry) metadata.mcp_cellar_entry = 1;
  }
  if (name === 'page_view' && n90Entry) metadata = {mcp_n90_entry:1};
  if (laundryEntry) metadata = {mcp_laundry_entry:1};
  if (taggedLaundryMcpAction(body,request,evCls)) metadata = {...metadata,mcp_laundry_entry:1};
  if (windowTikTokEntry && name !== 'affiliate_click') metadata = {window_tiktok_entry:1};
  const meta = name === 'affiliate_click' ? affiliateMeta(metadata, drainEntry, windowEntry, portasplitEntry, cellarModelEntry, n90Entry, windowTikTokEntry, vacuumModel)
    : metadata ? JSON.stringify(metadata).slice(0, 200) : "";
  const country = meterEvent || windowTikTokWidth || thermostatPackage || LAUNDRY_SEASON_EVENTS.includes(name) ? "" : request.headers.get("CF-IPCountry") || "";
  const day = new Date().toISOString().slice(0, 10);

  if (name === "page_view") auditUa(env, ctx, evUa, evCls);
  try {
    await env.EVENTS.prepare(
      "INSERT INTO ev (day, name, page, ref, meta, country, ua_class) VALUES (?, ?, ?, ?, ?, ?, ?)"
    ).bind(day, name, page, ref, meta, country, evCls).run();
  } catch (e) {
    return json({ ok: false }, 200, cors);
  }
  return json({ ok: true }, 200, cors);
}

// Live "most read" ranking from the site's own first-party funnel, so the
// German homepage's popular block uses observed German human-class reads, not
// purchases or a conversion prediction. Automated/unknown traffic is excluded.
// It reorders itself with observed reading instead of a list
// hardcoded at build time. Aggregate only — paths and counts, nothing personal.
// Same defensive contract as /api/heat: every step guarded, failure degrades to
// an empty list (never an empty body), failures are never cached.
// 2026-09-26:走 cachedJson(6 小时,键含部署版本);兜底/空结果带 no-store,永不入缓存。
const TOP_EMPTY = { pages: [] };
const TOP_HEADERS = { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*" };

async function handleTop(request, env, ctx) {
  return cachedJson(request, env, ctx, 21600, async () => {
    const noStore = { ...TOP_HEADERS, "cache-control": "no-store" };
    if (!env.EVENTS) return new Response(JSON.stringify(TOP_EMPTY), { headers: noStore });
    try {
      const rs = await env.EVENTS.prepare(
        "SELECT page, COUNT(*) AS n FROM ev WHERE name='page_view' " +
        "AND day >= date('now','-28 day') AND page LIKE '/guide/%' " +
        "AND ua_class='human' AND country='DE' " +
        "AND page NOT LIKE '/__ci%' GROUP BY page ORDER BY n DESC LIMIT 8"
      ).all();
      const pages = (rs.results || [])
        .filter((r) => typeof r.page === "string" && /^\/guide\/[a-z0-9-]+\.html$/.test(r.page))
        .map((r) => ({ page: r.page, n: r.n }));
      // 空榜与兜底同形,分不开 → 一律不缓存(eco 28 天里 /guide/ 阅读从没为 0,空就是可疑)。
      const headers = pages.length ? { ...TOP_HEADERS, "cache-control": "public, max-age=21600" } : noStore;
      return new Response(JSON.stringify({ pages }), { headers });
    } catch (e) {
      return new Response(JSON.stringify(TOP_EMPTY), { headers: noStore });
    }
  });
}

// Condensation feed for the trend radar: week-over-week event totals, page
// acceleration, and the zero-hit search queue, in one aggregate response. This
// is what the daily radar script reads to write docs/trend-radar.md — the
// standing source material the hourly agent routine judges from. Aggregate
// only, same defensive contract as /api/heat and /api/top.
// 2026-09-26:D1 失败不再静默回空数组 200(读侧 measure.py 曾专门写「空 = 疑似故障」来猜),
// 改回 503 {ok:false} + no-store;成功形状不变(events/pages/zero_hits/refs/mcp),走 cachedJson 1 小时。
const evIndexedBindings = new WeakSet();
function ensureEvNameDayIndex(db, ctx) {
  if (!db || typeof db.exec !== "function" || evIndexedBindings.has(db)) return;
  evIndexedBindings.add(db);
  const p = Promise.resolve().then(() => db.exec("CREATE INDEX IF NOT EXISTS idx_ev_name_day ON ev(name, day)")).catch(() => {});
  if (ctx && typeof ctx.waitUntil === "function") ctx.waitUntil(p);
}

async function handleTrend(request, env, ctx) {
  ensureEvNameDayIndex(env.EVENTS, ctx);
  const views = new URL(request.url).searchParams.getAll("view");
  const auditOnly = request.method === "GET" && views.length === 1 && views[0] === "affiliate_audit";
  return cachedJson(request, env, ctx, 3600, () => trendCompute(env, auditOnly), auditOnly ? ["view"] : []);
}

async function trendCompute(env, auditOnly) {
  const headers = {
    "content-type": "application/json; charset=utf-8",
    "cache-control": "public, max-age=3600",
    "access-control-allow-origin": "*",
  };
  const noStore = { ...headers, "cache-control": "no-store" };
  if (!env.EVENTS) return new Response(JSON.stringify({ ok: false, error: "no_db" }), { status: 503, headers: noStore });
  try {
    const readAudit = () => affiliateAudit(env.EVENTS, ref => srcBucket(srcHost(ref), 'getecoback.com'));
    if (auditOnly) return new Response(JSON.stringify({affiliate_audit: await readAudit()}), {headers});
    const ev = await env.EVENTS.prepare(
      "SELECT name, " +
      "SUM(CASE WHEN day >= date('now','-7 day') THEN 1 ELSE 0 END) AS n7, " +
      "SUM(CASE WHEN day < date('now','-7 day') AND day >= date('now','-14 day') THEN 1 ELSE 0 END) AS p7 " +
      // ua_class filter added 2026-09-05: this endpoint is listed in llms.txt
      // and read by assistants, and it was publishing mcp_call n7:87 while real
      // third-party use was zero — the 87 were a daily canned-args replay plus
      // the registry validator, classified 'other'/'bot'. An AI-facing surface
      // that overstates its own adoption is the one lie this site cannot afford.
      "FROM ev WHERE page NOT LIKE '/__ci%' AND (ua_class IS NULL OR ua_class='human') " +
      "AND day >= date('now','-14 day') " +
      // Unary +name keeps SQLite from doing a full-table SCAN via idx_ev_name to
      // avoid a temp B-tree; forces SEARCH ev USING INDEX idx_ev_day (day>?).
      "GROUP BY +name ORDER BY n7 DESC LIMIT 30"
    ).all();
    const pg = await env.EVENTS.prepare(
      "SELECT page, " +
      "SUM(CASE WHEN day >= date('now','-7 day') THEN 1 ELSE 0 END) AS n7, " +
      "SUM(CASE WHEN day < date('now','-7 day') AND day >= date('now','-14 day') THEN 1 ELSE 0 END) AS p7 " +
      "FROM ev WHERE name='page_view' AND page NOT LIKE '/__ci%' AND (ua_class IS NULL OR ua_class='human') " +
      "AND day >= date('now','-14 day') " +
      "GROUP BY page HAVING n7 >= 2 ORDER BY n7 DESC LIMIT 25"
    ).all();
    const zh = await env.EVENTS.prepare(`
      WITH searches AS (
        SELECT CASE WHEN json_valid(meta) THEN meta END AS valid_meta FROM ev
        WHERE name='site_search' AND page NOT LIKE '/__ci%' AND day >= date('now','-28 day')
      )
      SELECT json_extract(valid_meta,'$.q') AS q, COUNT(*) AS n FROM searches
      WHERE json_extract(valid_meta,'$.hits')=0 GROUP BY q ORDER BY n DESC LIMIT 20
    `).all();
    // Discovery layer: where readers come from (the AI-referral share drives
    // the GEO priority rule) and which MCP tools real agents actually call.
    const refs = await env.EVENTS.prepare(
      "SELECT ref, " +
      "SUM(CASE WHEN day >= date('now','-7 day') THEN 1 ELSE 0 END) AS n7, " +
      "SUM(CASE WHEN day < date('now','-7 day') AND day >= date('now','-14 day') THEN 1 ELSE 0 END) AS p7 " +
      "FROM ev WHERE name='page_view' AND ref != '' AND page NOT LIKE '/__ci%' " +
      "AND day >= date('now','-14 day') GROUP BY ref ORDER BY n7 DESC LIMIT 15"
    ).all();
    const mcp = await env.EVENTS.prepare(`
      WITH calls AS (
        SELECT CASE WHEN json_valid(meta) THEN meta END AS valid_meta FROM ev
        WHERE name='mcp_call' AND day >= date('now','-28 day')
      )
      SELECT json_extract(valid_meta,'$.tool') AS tool, COUNT(*) AS n FROM calls
      WHERE valid_meta IS NOT NULL GROUP BY tool ORDER BY n DESC LIMIT 10
    `).all();
    const recentMcp = await env.EVENTS.prepare(COMPLETE_MCP_WEEK_SQL).all();
    const mcpObsRows = await env.EVENTS.prepare(MCP_OBSERVABILITY_SQL).all();
    const {completeWeek, compactCompleteWeek, n90CompactCompleteWeek, clientCompleteWeek, laundryCompleteWeek} =
      completedMcpReports(recentMcp.results?.[0]);
    return new Response(JSON.stringify({
      events: ev.results || [], pages: pg.results || [], zero_hits: zh.results || [],
      refs: refs.results || [], mcp: mcp.results || [],
      mcp_observability: summarizeMcpObservability(mcpObsRows.results || []),
      mcp_complete_week: completeWeek,
      mcp_client_complete_week: clientCompleteWeek,
      mcp_compact_complete_week: compactCompleteWeek,
      mcp_n90_compact_complete_week: n90CompactCompleteWeek,
      mcp_laundry_complete_week: laundryCompleteWeek,
      affiliate_audit: await readAudit(),
    }), { headers });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: "query_failed" }), { status: 503, headers: noStore });
  }
}

// ---------------------------------------------------------------------------
// MCP server (Model Context Protocol, stateless Streamable HTTP).
// Each tool returns a usable answer with sources. Publication, calls, website
// visits and merchant activity are observed separately.
const MCP_VERSION = "1.27.0";
const LEGACY_MCP_TOOLS = [
  drainTool,
  // AI-era round 2026-08-29: the decision LAYER above the per-device
  // calculators. Assistants keep asking "which device class solves X" before
  // any sizing question makes sense; this router answers it with the same
  // honest physics the pages use, then hands over to the sizing tools/guides.
  {
    name: "geraet_wahl",
    description: "Welches Gerät löst mein Raumklima-Problem? — Choose a next step for heat, damp/mould, cold or stale air. For hot rooms, check measured temperatures, safe ventilation and shading before choosing a cooling device. For cold rooms, distinguish an example from a measured area and check heat load and circuits at higher wattages. For damp rooms, measure first, investigate damage and compare cold-room or laundry conditions before buying; floor area alone cannot size a dehumidifier. Same decision rules as the website.",
    inputSchema: {
      type: "object",
      properties: {
        problem: { type: "string", enum: ["zu_heiss", "feucht_schimmel", "zu_kalt", "stickige_luft"], description: "Das Problem — the problem: zu_heiss = room too hot, feucht_schimmel = damp air / condensation / mould risk, zu_kalt = room too cold (no fixed heating), stickige_luft = stale air / odours" },
        qm: { type: "number", description: "Raumfläche in m² — room floor area in square metres (4–120). When omitted, 20 m² is only a sizing example. Used for heating/cooling only, never to infer dehumidifier litres/day." },
        purpose: { type: "string", enum: ["room", "laundry", "damage"], description: "Nur bei feucht_schimmel: room = Raumluft, laundry = Wäsche trocknen, damage = nasse Wand, Leck oder sichtbarer Schimmel. Default: room. No remote diagnosis." },
        humidity: { type: "string", enum: ["unknown", "normal", "high"], description: "Nur bei feucht_schimmel: unknown = ungemessen/unsicher (Default), normal = meist 40–60 % oder darunter, high = wiederholt über 60 %. Orientierung, keine Schimmelfrei-Garantie." },
        temperature: { type: "string", enum: ["unknown", "warm", "cold"], description: "Nur bei feucht_schimmel: unknown = ungemessen (Default), warm = mindestens 15 °C, cold = unter 15 °C. 15 °C ist ein Vergleichssignal, keine allgemeine Betriebsgrenze." },
      },
      required: ["problem"],
    },
  },
  {
    name: "btu_empfehlung",
    description: "Überschlägige Kühlleistung (BTU/h) aus Raumfläche und Sonne. — Estimate cooling capacity in BTU/h from room area and sun exposure, using the website's baseline of 340 BTU/h per m². Consider a detailed load calculation for large rooms.",
    inputSchema: {
      type: "object",
      properties: {
        qm: { type: "number", description: "Raumfläche in m² — room floor area in square metres (4–120)" },
        sonne: { type: "string", enum: ["wenig", "normal", "viel"], description: "Sonneneinstrahlung — sun exposure: wenig = low/shaded, normal, viel = strong (south/west or top floor). Default: normal" },
      },
      required: ["qm"],
    },
  },
  {
    name: "fensterabdichtung_laenge",
    description: "Fensterabdichtung für mobile Klimaanlagen aus den Flügelmaßen prüfen. — Calculate the rectangular sash perimeter and check an example fabric size against the kit instructions.",
    inputSchema: {
      type: "object",
      properties: {
        breite_cm: { type: "number", description: "Flügelbreite in cm (20–300) — der bewegliche Teil, nicht der Rahmen" },
        hoehe_cm: { type: "number", description: "Flügelhöhe in cm (20–300)" },
        fenstertyp: { type: "string", enum: ["kipp", "drehkipp", "dachfenster"], description: "Fenstertyp — window type: kipp/drehkipp = tilt or tilt-and-turn, dachfenster = roof/skylight. Default: kipp" },
      },
      required: ["breite_cm", "hoehe_cm"],
    },
  },
  {
    name: "hitzewelle_vorschau",
    description: "Live-Hitzevorschau für Deutschland (nächste 3 Tage). — Live heatwave outlook for Germany: highest temperature over the next three days across Berlin, Frankfurt and Munich (open-meteo), flagged from 28 °C and 32 °C.",
    inputSchema: { type: "object", properties: {} },
  },
  {
    name: "klimaanlage_stromkosten",
    description: "Stromkosten eines Klimageräts. — Running cost of an air conditioner or any appliance: watts × hours × electricity price × compressor duty cycle. What does it cost to run per hour, per day, per month?",
    inputSchema: {
      type: "object",
      properties: {
        watt: { type: "number", description: "Leistungsaufnahme in Watt (z. B. 1000)" },
        stunden_pro_tag: { type: "number", description: "Betriebsstunden pro Tag" },
        strompreis_euro_kwh: { type: "number", description: "Arbeitspreis in €/kWh (z. B. 0.30)" },
        tage: { type: "number", description: "Anzahl Tage (Default: 30)" },
        auslastung: { type: "number", description: "Kompressor-Auslastung 0–1 (Default: 0.65)" },
      },
      required: ["watt", "stunden_pro_tag", "strompreis_euro_kwh"],
    },
  },
  // Added after btu_empfehlung turned out to be the tool third parties actually
  // call, three days running. Both mirror a calculator the site already ships,
  // and both answer the same shape of question — "what size / is it safe" — so
  // the expansion follows the observed demand instead of guessing at breadth.
  {
    name: "heizleistung_watt",
    description: "Grobe Schätzung der Heizleistung für einen ganzen Raum (Infrarot/Elektro). — Rough whole-room estimate using floor area and actual insulation (60/80/100 W/m²), including cost per full-load hour.",
    inputSchema: {
      type: "object",
      properties: {
        qm: { type: "number", description: "Raumfläche in m² (1–100)" },
        daemmung: { type: "string", enum: ["gut", "mittel", "schlecht"], description: "Tatsächliche Dämmung: gut (60 W/m²), mittel (80), schlecht (100). Altbau allein legt die Dämmung nicht fest. Ohne Angabe: mittlerer Beispielwert." },
        strompreis_euro_kwh: { type: "number", description: "Arbeitspreis in €/kWh für die Betriebskosten (Default: 0.30)" },
      },
      required: ["qm"],
    },
  },
  {
    name: "taupunkt_lueften",
    description: "Außentaupunkt mit geschätzter Wandtemperatur vergleichen. — Compare outdoor dew point (Magnus approximation) with a wall estimate 2 °C below room temperature. A drying decision also needs indoor humidity and a measured coldest surface.",
    inputSchema: {
      type: "object",
      properties: {
        aussen_temp_c: { type: "number", description: "Außentemperatur in °C" },
        aussen_luftfeuchte_prozent: { type: "number", description: "Relative Luftfeuchte außen in % (5–100)" },
        innen_temp_c: { type: "number", description: "Innen-/Kellertemperatur in °C (Wände werden 2 °C kühler gerechnet)" },
      },
      required: ["aussen_temp_c", "aussen_luftfeuchte_prozent", "innen_temp_c"],
    },
  },
  // balkonspeicher_foerderung (balcony solar / storage subsidies) was removed on
  // 2026-09-27 together with the storage and balcony-PV pages it pointed at
  // (owner: 「全部下线储能页」). A tools/call for it now gets the unknown-tool error.
  // Retrieval, not arithmetic. The six tools above hand back a number; an
  // assistant answering "welche Klimaanlage bei Kippfenster im Dachgeschoss?"
  // needs the site's actual guides — and a URL it can cite. These two make the
  // 128-guide corpus searchable and readable through the same server, so being
  // installed is enough to be quotable.
  {
    name: "ratgeber_suche",
    description: "Durchsucht veröffentlichte Ratgeber mit lesbarer Textansicht. — Searches published guides with a readable Markdown mirror, returning title, canonical URL and task-specific summary. Every result can be passed to ratgeber_lesen.",
    inputSchema: {
      type: "object",
      properties: {
        frage: { type: "string", description: "Suchbegriff oder Frage — search term or question, German or English, e.g. 'Klimaanlage Kippfenster abdichten' or 'portable ac tilt window'" },
        sprache: { type: "string", enum: ["de", "en"], description: "Nur deutsche oder nur englische Seiten (Default: beide)" },
        max: { type: "number", description: "Anzahl Treffer (1–10, Default: 5)" },
      },
      required: ["frage"],
    },
  },
  {
    name: "ratgeber_lesen",
    description: "Liest einen veröffentlichten Ratgeber oder einen dafür ausgewiesenen Abschnitt. — Reads editorial Markdown and reviewed sources. Pass a canonical URL or a supported section URL from ratgeber_suche, without a query.",
    inputSchema: {
      type: "object",
      properties: {
        pfad: { type: "string", description: "Pfad oder vollständige URL; bei einem ausgewiesenen Abschnitt mit seinem Anker, z. B. /produkte.html#waeschesaeule-zubehoer." },
      },
      required: ["pfad"],
    },
  },
];
const MCP_TOOLS = [...LEGACY_MCP_TOOLS, ...expandedTools];
const MCP_TOOL_BY_NAME = new Map(MCP_TOOLS.map(t => [t.name, t]));
const CURATED_TOOLS = buildCuratedTools(MCP_TOOLS);

const LEGACY_TASK_EQUIVALENTS = new Map([
  ["luftbefeuchter_weisser_belag","befeuchter_weissen_belag_einordnen"],
]);
const CATALOG_TOOLS = [...LEGACY_MCP_TOOLS.map(tool => ({...tool,category:"Raumklima"})), ...expandedCatalog]
  .map(tool => {
    if (tool.name === drainTool.name) {
      const {citation_url} = legacyCatalogueExample(tool.name);
      return {...tool, page:new URL(citation_url).pathname, guide_url:citation_url + "#ablauf-vor-kauf"};
    }
    if (tool.name === "fensterabdichtung_laenge") {
      const {citation_url,guide_url} = legacyCatalogueExample(tool.name);
      return {...tool, page:new URL(citation_url).pathname, guide_url};
    }
    const equivalent = LEGACY_TASK_EQUIVALENTS.get(tool.name);
    return equivalent ? {...tool,equivalent_task:equivalent} : tool;
  });
const DISTINCT_TASK_TOTAL = new Set(CATALOG_TOOLS.map(tool=>tool.equivalent_task || tool.name)).size;
const CATALOG_INDEX = indexCatalogue(CATALOG_TOOLS);
const COMPACT_INDEX = indexCatalogue(CATALOG_TOOLS.map(tool => ({
  name:tool.name, description:tool.description, category:tool.category,
  ...(tool.page ? {citation_url:"https://getecoback.com" + tool.page} : {}),
  ...(tool.guide_url ? {guide_url:tool.guide_url} : {}),
  ...(tool.equivalent_task ? {equivalent_task:tool.equivalent_task} : {}),
})));

function mcpCatalog(url) {
  const search = url.searchParams.get("q");
  const category = url.searchParams.get("category");
  const name = url.searchParams.get("tool");
  const view = url.searchParams.get("view");
  const limit = url.searchParams.get("limit");
  const offset = url.searchParams.get("offset");
  if (limit !== null && !/^(?:[1-9][0-9]?|100)$/.test(limit)) {
    return json({error:"invalid_limit"},400,{"cache-control":"no-store","access-control-allow-origin":"*"});
  }
  if (offset !== null && (limit === null || !/^(?:0|[1-9][0-9]{0,6})$/.test(offset))) {
    return json({error:"invalid_offset"},400,{"cache-control":"no-store","access-control-allow-origin":"*"});
  }
  if (view === "examples" && !name?.trim()) {
    return json({error:"tool_required"},400,{"cache-control":"no-store","access-control-allow-origin":"*"});
  }
  const compact = view === "compact";
  const filtered = search !== null || category !== null || name !== null;
  const index = compact ? COMPACT_INDEX : CATALOG_INDEX;
  const matches = filtered
    ? findCatalogueTools(index,{query:search || "",category:category || "",name})
    : index.map(entry => entry.tool);
  const start = Number(offset);
  const page = limit === null ? matches : matches.slice(start,start + Number(limit));
  const tools = view==="examples"
    ? page.map(tool=>({...tool,...(legacyCatalogueExample(tool.name) ?? catalogueExample(tool.name))}))
    : page;
  const result = {version:MCP_VERSION,total:matches.length,distinctTotal:DISTINCT_TASK_TOTAL,tools};
  if (limit !== null) {
    result.returned = tools.length;
    const end = start + tools.length;
    if (end < matches.length) result.nextOffset = end;
  }
  if (filtered || limit !== null) result.catalogueTotal = CATALOG_TOOLS.length;
  return new Response(JSON.stringify(result), {
    headers: {
      "content-type": "application/json; charset=utf-8",
      "access-control-allow-origin": "*",
      "cache-control": filtered ? "no-store" : "public, max-age=300",
    }
  });
}

// Words that would match half the corpus and only add noise to the scoring.
const SEARCH_STOP = new Set([
  "der", "die", "das", "und", "oder", "für", "von", "mit", "auf", "bei", "ein", "eine", "einen",
  "ist", "sind", "wie", "was", "wann", "wo", "welche", "welcher", "welches", "kann", "man", "im",
  "the", "and", "for", "with", "what", "which", "how", "does", "can", "you", "are", "your",
].map(normalizeSearch));

function searchTokens(q) {
  return normalizeSearch(q || "").split(/[^a-z0-9]+/)
    .filter((w) => w.length >= 3 && !SEARCH_STOP.has(w)).slice(0, 12);
}

function scoreEntry(entry, tokens, phrase) {
  const title = normalizeSearch(entry.t || "");
  const desc = normalizeSearch(entry.d || "");
  const url = normalizeSearch(entry.u || "");
  const alias = normalizeSearch(entry.a || "");
  let score = 0, matched = 0;
  for (const w of tokens) {
    if ([url, title, desc, alias].some(text => text.includes(w))) matched++;
    if (url.includes(w)) score += 4;
    if (title.includes(w)) score += 3;
    if (alias.includes(w)) score += 3;
    if (desc.includes(w)) score += 1;
  }
  // A shared word such as Wohnung must not fill a laundry result with AC
  // and draught pages. This is bounded lexical matching, not an AI diagnosis.
  if (matched < Math.ceil(tokens.length / 2)) return 0;
  if (phrase.length >= 6 && (title.includes(phrase) || desc.includes(phrase))) score += 5;
  return score;
}

const MCP_DISCLOSURE = "Quelle: getecoback.com — unabhängiger Raumklima-Ratgeber. Empfehlungen fassen öffentliche Tests zusammen (nicht selbst getestet); Kauflinks der Website sind Affiliate-Links.";

function mcpToolResult(text, structuredContent) {
  return {
    content: [{type: "text", text}],
    ...(structuredContent === undefined ? {} : {structuredContent}),
    isError: false,
  };
}

function mcpInputError(text) {
  return {content: [{type: "text", text}], isError: true};
}

function mcpNumberInRange(value, min, max = Infinity) {
  return Number.isFinite(value) && value >= min && value <= max;
}

const MOISTURE_CHOICES = {
  purpose: ["room", "laundry", "damage"],
  humidity: ["unknown", "normal", "high"],
  temperature: ["unknown", "warm", "cold"],
};

function mcpMoistureOutcome(args) {
  const choices = {};
  for (const [key, values] of Object.entries(MOISTURE_CHOICES)) {
    const value = Object.hasOwn(args, key) ? args[key] : values[0];
    if (!values.includes(value)) throw new RangeError("Invalid moisture choice");
    choices[key] = value;
  }
  return decideMoisture(choices);
}

const MOISTURE_NEXT_STEPS = {
  measure: "Erst messen, dann entscheiden. Notiere an mehreren typischen Tagen Temperatur und relative Feuchte, auch vor und nach dem Lüften oder Wäschetrocknen. Nutze ein vorhandenes Hygrometer. Aus den bisherigen Angaben folgt noch kein Entfeuchterkauf.",
  wait: "Vorerst keinen Entfeuchter ableiten. 40–60 % sind ein allgemeiner Wohnraum-Orientierungsbereich, keine Schimmelfrei-Garantie. Beobachte kalte Oberflächen und den Verlauf. Bei sehr trockener Luft nicht zusätzlich entfeuchten; prüfe Lüftung und Feuchtequellen.",
  cause: "Die Feuchtequelle zuerst klären. Ein Entfeuchter beseitigt weder ein Leck noch bauliche Feuchte oder vorhandenen Schimmel. Dokumentiere das Problem und lasse die Ursache fachlich prüfen; informiere bei einer Mietwohnung den Vermieter. Ein Gerätekauf ersetzt diese Klärung nicht.\nUrsachen und Grenzen: https://getecoback.com/guide/luftentfeuchter-gegen-schimmel.html",
  cold: "Kalte Räume: Leistung bei deiner Temperatur vergleichen. Unter 15 °C ist ein Vergleichssignal, keine feste Abschaltgrenze. Verdichtergeräte können noch arbeiten, aber weniger Wasser entziehen. Prüfe Herstellerdaten bei deiner Temperatur und Feuchte; vergleiche Adsorptionsgeräte auch nach Strombedarf. Ein kalter Keller rechtfertigt keine pauschale Kaufempfehlung.\nKellerbedingungen und Bauart: https://getecoback.com/guide/luftentfeuchter-keller.html",
  laundry: "Zuerst Kosten pro gleich trockener Ladung vergleichen. Nutze gemessene kWh bis zum gleichen Trocknungsgrad und berücksichtige Kaufpreis, Platz und Zeit. Ein vorhandener Wärmepumpentrockner kann günstiger sein als ein zusätzlicher Kauf. Ein Entfeuchter kann sinnvoll sein, wenn zugleich Raumfeuchte abgeführt werden muss.\nKostenvergleich: https://getecoback.com/waeschetrockner-oder-luftentfeuchter.html#laundry-check",
  compare: "Kandidaten gezielt prüfen. Wenn erhöhte Feuchte trotz passender Lüftung wiederkehrt und keine bauliche Ursache vorliegt, kannst du ein Gerät mit Hygrostat prüfen. Vergleiche Raumvolumen, Feuchtelast, Geräusch und Leistung bei der gemessenen Temperatur. Das ist keine automatische Größenfreigabe oder Produktempfehlung.",
};

const coolingCalculator = "https://getecoback.com/guide/btu-rechner.html";
const highCoolingLoadGuide = coolingCalculator + "#hohe-kuehllast";
const atticVentilationGuide = "https://getecoback.com/guide/dachgeschoss-kuehlen.html#dachgeschoss-ohne-durchzug";
const heatingCalculator = "https://getecoback.com/guide/infrarotheizung-watt-rechner.html";
const heatingSizingGuide = heatingCalculator + "#watt-rechner-raumgroesse-und-daemmung-eingeben";
const heatingCircuitGuide = heatingCalculator + "#ueber-2-000-watt-besser-zwei-panels";
const heatingCheckWatts = 2000;

function estimateHeatingWatts(qm, wattsPerSquareMetre) {
  return Math.round((qm * wattsPerSquareMetre) / 10) * 10;
}

function estimateCoolingLoad(qm, sun = 1) {
  const btu = Math.round((qm * 340 * sun) / 500) * 500;
  return {btu, largeLoad: qm > 50 || btu > 14000};
}

async function mcpCallTool(name, args, env) {
  if (name === drainTool.name) return drainDecision(args);
  if (isExpandedTool(name)) return expandedCall(name, args);
  const a = args || {};
  if (name === "geraet_wahl") {
    if (!["zu_heiss", "feucht_schimmel", "zu_kalt", "stickige_luft"].includes(a.problem)) {
      return mcpInputError("Ungültiges Problem. Wähle zu_heiss, feucht_schimmel, zu_kalt oder stickige_luft.");
    }
    const qm = Math.max(4, Math.min(120, Number(a.qm) || 20));
    const qp = qm <= 12 ? 10 : qm <= 17 ? 15 : qm <= 22 ? 20 : qm <= 27 ? 25 : qm <= 35 ? 30 : 40;
    // Heating/cooling retain their sizing rules; moisture uses the shared
    // measurement-first decision, never a floor-area-to-litres ladder.
    let text;
    if (a.problem === "zu_heiss") {
      const hasArea = Object.hasOwn(a, "qm");
      if (hasArea && !mcpNumberInRange(a.qm, 4, 120)) {
        return mcpInputError("Gib die Grundfläche des zu kühlenden Raums als Zahl von 4 bis 120 m² an.");
      }
      const {btu, largeLoad} = estimateCoolingLoad(qm);
      const origin = hasArea ? `Faustregel für ${qm} m²` : `Beispiel ohne eigene Flächenangabe für ${qm} m²`;
      let guidance = "Ermittle zuerst die Fläche des tatsächlich zu kühlenden Raums.";
      if (hasArea && largeLoad) {
        guidance = `Hohe überschlägige Kühllast. Prüfe die einzelnen Zonen, Wärmequellen und Nennkühlleistung. Rechne getrennte Räume einzeln durch. Hinweise unter ${highCoolingLoadGuide}`;
      } else if (hasArea) {
        guidance = `Orientierung in einer ähnlichen Raumklasse unter https://getecoback.com/guide/klimaanlage-${qp}-qm.html`;
      }
      text = `Vergleiche die gemessene Temperatur drinnen und draußen. Ist es draußen kühler, lüfte, sofern du sicher öffnen kannst. Nutze vorhandene Verschattung und für die gefühlte Temperatur den vorhandenen Ventilator. Wenn das für dein Ziel reicht, kannst du den Kauf verschieben. Vor einem Monoblock-Kauf prüfe Abluftöffnung und passende Abdichtung.\n` +
        `${origin} ergibt ca. ${btu.toLocaleString("de-DE")} BTU/h vor Zuschlägen für Sonne, hohe Decken oder weitere Wärmequellen.\n` +
        `${guidance}\nLüften ohne Durchzug und vorhandene Maßnahmen: ${atticVentilationGuide}\nFür weitere Eingaben nutze btu_empfehlung oder ${coolingCalculator}`;
    } else if (a.problem === "feucht_schimmel") {
      let outcome;
      try { outcome = mcpMoistureOutcome(a); } catch {
        return { content: [{ type: "text", text: "Ungültige Auswahl: purpose muss room, laundry oder damage sein; humidity unknown, normal oder high; temperature unknown, warm oder cold. Fehlende Angaben bleiben unbekannt." }], isError: true };
      }
      text = MOISTURE_NEXT_STEPS[outcome] +
        (outcome === "cold" || outcome === "compare"
          ? "\nBei Fragen zum Schlauchgefälle, einem höheren Abfluss oder zur Pumpe: entfeuchter_ablaufcheck prüft die Schlauchführung und den Modellbeleg."
          : "") +
        "\nRaumfläche allein bestimmt weder Liter/Tag noch die richtige Bauart. Nennleistung ist keine Alltagsgarantie; prüfe Herstellerdaten für die tatsächlichen Bedingungen." +
        "\nEntscheidungshilfe und Quellen (der Link enthält keine Eingaben): https://getecoback.com/guide/luftentfeuchter-ratgeber.html#eb-moisture-choice" +
        "\nOrientierung, keine Ferndiagnose. Die Website zeigt vorhandene Vergleichskandidaten für Deutschland; prüfe Modell, Markt und Einsatzbedingungen selbst.";
    } else if (a.problem === "zu_kalt") {
      const hasArea = Object.hasOwn(a, "qm");
      if (hasArea && !mcpNumberInRange(a.qm, 4, 120)) {
        return mcpInputError("Gib die Grundfläche des zu beheizenden Raums als Zahl von 4 bis 120 m² an.");
      }
      const estimates = [60, 80, 100].map(rate => estimateHeatingWatts(qm, rate));
      const [good, medium, poor] = estimates.map(watt => watt.toLocaleString("de-DE"));
      const origin = hasArea ? "Faustregel" : "Beispiel ohne eigene Flächenangabe";
      text = `${origin} für ${qm} m²: ca. ${good}–${poor} W. Das Modell setzt je nach Dämmung 60, 80 oder 100 W/m² an. Bei mittlerer Dämmung sind es ca. ${medium} W.\n` +
        "Die Annahme zur Dämmung und die tatsächliche Heizlast können das Ergebnis ändern. Kläre bei einer Hauptheizung die Raumheizlast fachlich. Für punktuelle Zusatzwärme prüfe Einbauort und Herstellerangaben.";
      if (!hasArea) {
        text += `\nGib die tatsächliche Fläche an und prüfe die Dämmung. Rechner: ${heatingSizingGuide}`;
      } else if (estimates[2] > heatingCheckWatts) {
        text += `\nDie obere Schätzung liegt über 2.000 W. Kläre vor einem Kauf Heizlast und Belastbarkeit der vorhandenen Stromkreise. ${heatingCircuitGuide}`;
      } else {
        text += `\nRechner für Fläche und Dämmung: ${heatingSizingGuide}\nRatgeber für eine ähnliche Raumgröße: https://getecoback.com/guide/heizung-${qp}-qm.html`;
      }
    } else {
      text = `Für "stickige Luft / Gerüche" ist die ehrliche Reihenfolge: erst richtig lüften (kostet nichts), dann je nach Ursache Luftreiniger (Partikel/Pollen) oder Luftentfeuchter (wenn die Ursache Feuchte ist — Muffgeruch ist oft ein Feuchteproblem).\n` +
        `Einordnung Reiniger vs. Entfeuchter: https://getecoback.com/guide/luftentfeuchter-oder-luftreiniger.html\n` +
        `Richtig lüften: https://getecoback.com/guide/richtig-lueften-bei-hitze.html`;
    }
    return mcpToolResult(text + `\n${MCP_DISCLOSURE}`);
  }
  if (name === "btu_empfehlung") {
    const {qm, sonne = "normal"} = a;
    if (!mcpNumberInRange(qm, 4, 120) || !["wenig", "normal", "viel"].includes(sonne)) {
      return mcpInputError("Gib eine Raumfläche von 4 bis 120 m² und die Sonne als wenig, normal oder viel an.");
    }
    const sun = sonne === "wenig" ? 0.9 : (sonne === "viel" ? 1.2 : 1);
    // Use the baseline from the browser calculator. It has additional inputs.
    const {btu, largeLoad} = estimateCoolingLoad(qm, sun);
    const klasse = btu <= 9000 ? "bis ca. 9.000 BTU/h"
      : btu <= 11000 ? "ca. 10.000–11.000 BTU/h"
      : "ca. 12.000–14.000 BTU/h";
    const qp = qm <= 12 ? 10 : qm <= 17 ? 15 : qm <= 22 ? 20 : qm <= 27 ? 25 : qm <= 35 ? 30 : qm <= 45 ? 40 : 50;
    const sizing = largeLoad
      ? `Hohe überschlägige Kühllast. Prüfe Zonen, Wärmequellen und Geräteleistung anhand einer Kühllastberechnung. Hinweise unter ${highCoolingLoadGuide}`
      : `Geräteklasse als Orientierung: ${klasse}. Vergleiche die Nennkühlleistung mit der geschätzten Last.\nOrientierung nach Raumgröße: https://getecoback.com/guide/klimaanlage-${qp}-qm.html`;
    return mcpToolResult(
      `Geschätzte Kühlleistung für ${qm} m² (Sonne: ${sonne}): ca. ${btu.toLocaleString("de-DE")} BTU/h.\n` +
      `${sizing}\nBei einem Monoblock auch Abluftweg und Fensterabdichtung prüfen.\n` +
      `Vollständiger Rechner (Decke, Personen, offene Küche): https://getecoback.com/guide/btu-rechner.html\n${MCP_DISCLOSURE}`);
  }
  if (name === "fensterabdichtung_laenge") {
    const {breite_cm:width, hoehe_cm:height, fenstertyp = "kipp"} = a;
    if (!mcpNumberInRange(width,20,300) || !mcpNumberInRange(height,20,300) ||
        !["kipp","drehkipp","dachfenster"].includes(fenstertyp)) {
      return mcpInputError("Gib Breite und Höhe des Flügels als Zahlen von 20 bis 300 cm und eine gültige Fensterart an.");
    }
    const roof = fenstertyp === "dachfenster";
    const {perimeter,size} = sealFit({width,height,window:roof ? "roof" : "casement",material:"fabric",market:"none"});
    const example = roof ? "Für Dachfenster entscheidet die Montagezeichnung des Sets. Keine Beispielgröße aus dem Umfang ableiten."
      : size ? `Beispielgröße zum Prüfen: ${size} cm, sofern die Anleitung dieses Sets den Vierseitenumfang verlangt.`
      : "Die Beispiele mit 400 und 560 cm reichen bei Vierseitenmessung nicht. Prüfe eine größere oder passende individuelle Lösung.";
    const typGuide = roof
      ? "Dachfenster/Velux: https://getecoback.com/guide/klimaanlage-dachfenster.html"
      : "Kipp- & Dreh-Kipp-Fenster: https://getecoback.com/guide/klimaanlage-kippfenster.html";
    const {citation_url,guide_url} = legacyCatalogueExample(name);
    return mcpToolResult(
      `Rechnerischer Umfang für den rechteckigen Flügel ${width} × ${height} cm: ${(perimeter / 100).toFixed(2).replace(".", ",")} m. ${example}\n` +
      `Prüfe Fenstertyp und Messvorgaben des konkreten Sets, bevor du eine Größe auswählst.\n` +
      `${typGuide}\n` +
      `Messweg und Kaufprüfung: ${guide_url}\n${MCP_DISCLOSURE}`,
      {rectangular_perimeter_cm:perimeter,example_size_cm:size,citation_url,guide_url});
  }
  if (name === "hitzewelle_vorschau") {
    const d = await heatReading();
    let head;
    if (d.forecast_status === "unavailable") {
      head = "Aktuell keine verwertbare Vorhersage. Ob 28 °C erreicht werden, ist unbekannt.";
    } else if (d.forecast_status === "partial") {
      head = `Unvollständige Vorhersage: höchster verfügbarer Wert ${d.temp} °C in ${d.region} (${d.day}). Für die fehlenden Tage oder Städte ist die Temperaturlage unbekannt.`;
    } else {
      const signal = d.level === 2 ? "Hitzehinweis ab 32 °C"
        : d.level === 1 ? "Wärmehinweis ab 28 °C"
        : "Alle vorliegenden Tagesmaxima unter 28 °C";
      head = `${signal}. Höchster vorhergesagter Wert: ${d.temp} °C in ${d.region} (${d.day}).`;
    }
    const coverage = d.coverage.map(({city, available_days}) => `${city}: ${available_days}/${HEAT_FORECAST_DAYS} Tage`).join(", ");
    return mcpToolResult(
      `${head}\nDatenabdeckung (Europe/Berlin): ${coverage}.\nDatenquelle: Open-Meteo — ${HEAT_SOURCE}\nRatgeber: ${HEAT_GUIDE}\n${MCP_DISCLOSURE}`,
      {forecast_status:d.forecast_status, coverage:d.coverage, peak_c:d.temp, peak_city:d.region || null,
        peak_date:d.day || null, forecast_source_url:HEAT_SOURCE, citation_url:HEAT_GUIDE});
  }
  if (name === "klimaanlage_stromkosten") {
    const {watt, stunden_pro_tag:h, strompreis_euro_kwh:price, tage:days = 30, auslastung:duty = 0.65} = a;
    if (!mcpNumberInRange(watt, 0) || !mcpNumberInRange(h, 0, 24) || !mcpNumberInRange(price, 0) ||
        !mcpNumberInRange(days, 0, 365) || !mcpNumberInRange(duty, 0, 1)) {
      return mcpInputError("Gib Watt und Arbeitspreis als nichtnegative Zahlen ein sowie 0–24 Stunden pro Tag, optional 0–365 Tage und eine Auslastung von 0 bis 1.");
    }
    // Identical to /guide/stromkosten-rechner.html: perHour = kW × price × duty.
    const perH = (watt / 1000) * duty * price;
    const total = perH * (h * days);
    if (!Number.isFinite(total)) return mcpInputError("Die angegebenen Werte ergeben keine endlichen Stromkosten.");
    const citationUrl = "https://getecoback.com/guide/stromkosten-rechner.html";
    return mcpToolResult(
      `Stromkosten für ${watt} W, ${h} h/Tag, ${price.toFixed(2).replace(".", ",")} €/kWh, Auslastung ${(duty * 100).toFixed(0)} %:\n` +
      `≈ ${perH.toFixed(2).replace(".", ",")} €/Betriebsstunde · ≈ ${total.toFixed(2).replace(".", ",")} € über ${days} Tage.\n` +
      `Vollständiger Rechner: ${citationUrl}\n${MCP_DISCLOSURE}`,
      {eur_per_operating_hour:Number(perH.toFixed(6)), eur_for_period:Number(total.toFixed(2)), citation_url:citationUrl});
  }
  if (name === "heizleistung_watt") {
    const {qm, daemmung = "mittel", strompreis_euro_kwh:price = 0.3} = a;
    if (!mcpNumberInRange(qm, 1, 100) || !mcpNumberInRange(price, 0) || !["gut", "mittel", "schlecht"].includes(daemmung)) {
      return mcpInputError("Gib eine Fläche von 1 bis 100 m² und optional einen nichtnegativen Arbeitspreis und gut, mittel oder schlecht für die Dämmung an.");
    }
    const wPerQm = daemmung === "gut" ? 60 : (daemmung === "schlecht" ? 100 : 80);
    // Identical to /guide/infrarotheizung-watt-rechner.html.
    const watt = estimateHeatingWatts(qm, wPerQm);
    const perH = (watt / 1000) * price;
    if (!Number.isFinite(perH)) return mcpInputError("Die angegebenen Werte ergeben keine endlichen Stromkosten.");
    const purchaseCheck = watt > heatingCheckWatts
      ? "Vor dem Kauf Raumheizlast und die Belastbarkeit der vorhandenen Stromkreise fachlich prüfen lassen. Die Anschlussleistung aller Paneele zählt zusammen.\n"
      : "";
    const citationUrl = heatingCalculator;
    const insulation = a.daemmung === undefined ? "mittlerer Beispielwert" : daemmung;
    return mcpToolResult(
      `Grobe Schätzung für einen ganzen Raum mit ${qm} m² (${insulation}, ${wPerQm} W/m²): ca. ${watt.toLocaleString("de-DE")} Watt.\n` +
      "Das Baujahr allein reicht für die Wahl der Dämmstufe nicht aus. Für punktuelle Zusatzwärme zählen Einbauort und Abstand laut Geräteanleitung. Bei einer Hauptheizung die Raumheizlast fachlich ermitteln lassen.\n" +
      "Kurze Einsätze nach Watt und Einschaltzeit vergleichen: https://getecoback.com/guide/heizkosten-vergleich-rechner.html#heizluefter-oder-infrarot\n" +
      "Vor einem Thermostatkauf die Geräteanleitung prüfen: https://getecoback.com/guide/infrarotheizung-thermostat.html#belastbarkeit-die-zahl-auf-dem-thermostat\n" +
      purchaseCheck +
      `Bei ${price.toFixed(2).replace(".", ",")} €/kWh sind es rechnerisch ${perH.toFixed(2).replace(".", ",")} € pro Stunde Volllast. Den tatsächlichen Verbrauch bestimmt die Laufzeit.\n` +
      `Rechner und Rechenweg: ${citationUrl}#watt-rechner-raumgroesse-und-daemmung-eingeben\n${MCP_DISCLOSURE}`,
      {estimated_watts:watt, eur_per_full_load_hour:Number(perH.toFixed(6)), citation_url:citationUrl});
  }
  if (name === "taupunkt_lueften") {
    const {aussen_temp_c:t, aussen_luftfeuchte_prozent:rh, innen_temp_c:ti} = a;
    if (!Number.isFinite(t) || !mcpNumberInRange(rh, 5, 100) || !Number.isFinite(ti)) {
      return mcpInputError("Gib Außen- und Innentemperatur in °C und die Außenluftfeuchte als Zahl von 5 bis 100 % an.");
    }
    // The legacy input estimates the wall temperature and does not measure indoor humidity.
    const g = Math.log(rh / 100) + (17.62 * t) / (243.12 + t);
    const td = (243.12 * g) / (17.62 - g);
    if (!Number.isFinite(td)) return mcpInputError("Für diese Werte lässt sich mit der Näherung kein Taupunkt berechnen.");
    const wall = ti - 2;
    const comparison = td < wall ? "liegt unter der geschätzten Wandtemperatur"
      : "erreicht oder überschreitet die geschätzte Wandtemperatur";
    return mcpToolResult(
      `Taupunkt der Außenluft: ${td.toFixed(1).replace(".", ",")} °C (bei ${t} °C und ${rh} % rel. Feuchte).\n` +
      `Der Außentaupunkt ${comparison} von ${wall.toFixed(1).replace(".", ",")} °C (Raumtemperatur minus 2 °C).\n` +
      `Für eine Lüftungsentscheidung die kälteste Oberfläche messen und den Innentaupunkt aus Temperatur und Luftfeuchte mit dem Außentaupunkt vergleichen. Die Eingaben erlauben noch keine Aussage, ob Lüften trocknet.\n` +
      `Hintergrund & Check im Browser: https://getecoback.com/guide/keller-lueften-sommer.html\n${MCP_DISCLOSURE}`);
  }
  if (name === "ratgeber_suche") {
    if (!env || !env.ASSETS) {
      return { content: [{ type: "text", text: "Suchindex derzeit nicht erreichbar." }], isError: true };
    }
    const tokens = searchTokens(a.frage);
    if (!tokens.length) {
      return { content: [{ type: "text", text: "Bitte einen Suchbegriff mit mindestens drei Buchstaben angeben." }], isError: true };
    }
    let index = [];
    try {
      index = await publishedGuides(env.ASSETS);
    } catch (e) { index = []; }
    if (!Array.isArray(index) || !index.length) {
      return { content: [{ type: "text", text: "Suchindex derzeit nicht erreichbar." }], isError: true };
    }
    const phrase = normalizeSearch(a.frage || "").trim();
    const max = Math.max(1, Math.min(10, Number(a.max) || 5));
    const lang = ["de", "en", "fr", "es", "it"].includes(a.sprache) ? a.sprache : null;
    const exact = (a.sprache === undefined || lang === "de") && exactGermanGuide(phrase);
    const hits = index
      .filter((e) => e && e.u && (!lang || e.l === lang))
      .map((e) => {
        const section = exact && (e.model_sections?.find(item => item.id === exact.id) ?? e.section);
        if (exact && e.u === exact.path && e.l === "de" && section?.id === exact.id &&
            typeof section.title === "string" && section.title.trim() &&
            typeof section.description === "string" && section.description.trim()) {
          const anchor = Object.hasOwn(e.readable_sections ?? {}, exact.id) ? exact.id : null;
          return { e: { ...e, t: section.title, d: section.description }, s: Infinity, anchor };
        }
        return { e, s: scoreEntry(e, tokens, phrase) };
      })
      .filter((x) => x.s > 0)
      .sort((x, y) => y.s - x.s)
      .slice(0, max);
    if (!hits.length) {
      return mcpToolResult(
        `Keine passende Seite zu „${a.frage}" gefunden. Übersicht aller Ratgeber: https://getecoback.com/llms.txt\n${MCP_DISCLOSURE}`);
    }
    const lines = hits.map(({ e, anchor }) =>
      `- ${e.t}\n  https://getecoback.com${e.u}\n  ${e.d || ""}` +
      (anchor ? `\n  Abschnitt: https://getecoback.com${e.u}#${anchor}` : "")).join("\n");
    return mcpToolResult(
      `${hits.length} Treffer zu „${a.frage}":\n${lines}\n\n` +
      `Text lesen: Tool ratgeber_lesen mit dem Pfad oder der ausgewiesenen Abschnitts-URL aufrufen.\n${MCP_DISCLOSURE}`);
  }
  if (name === "ratgeber_lesen") {
    if (!env || !env.ASSETS) {
      return { content: [{ type: "text", text: "Seite derzeit nicht erreichbar." }], isError: true };
    }
    const target = guideTarget(a.pfad);
    if (!target) return mcpInputError("Gib einen exakten veröffentlichten Pfad oder eine HTTPS-URL von getecoback.com an. Ein ausgewiesener Abschnitt darf seinen Anker enthalten.");
    const {path, anchor} = target;
    let guide;
    try {
      const entries = await publishedGuides(env.ASSETS);
      const entry = entries.find(item => item.u === path);
      if (!entry) return { content: [{ type: "text", text: "Diese Seite ist nicht im veröffentlichten MCP-Lesekatalog. Bitte ratgeber_suche verwenden." }], isError: true };
      if (anchor !== undefined && !Object.hasOwn(entry.readable_sections ?? {}, anchor)) {
        return mcpInputError("Für diesen Abschnitt liegt kein eigener Leseauszug vor. Öffne die veröffentlichte Seite oder wähle einen ausgewiesenen Abschnitt aus ratgeber_suche.");
      }
      guide = await readGuide(env.ASSETS, entry, anchor);
    } catch {
      return { content: [{ type: "text", text: "Die geprüfte Textansicht ist derzeit nicht erreichbar. Bitte später erneut versuchen." }], isError: true };
    }
    return mcpToolResult(
      `Quelle: ${guide.canonical}\nVollständige Textansicht: ${guide.mirror}\n` +
      `Gekürzt: ${guide.truncated ? "ja — vor einer Bewertung den vollständigen Text mit allen Bedingungen lesen" : "nein"}.\n\n` +
      guide.excerpt +
      (guide.truncated ? "\n\n[Auszug beendet.]\n" +
        (anchor === undefined ? "Originalquellen der vollständigen Textansicht:\n" : "Originalquellen dieses Abschnitts:\n") +
        guide.references.map(url => "- " + url).join("\n") : "") +
      `\n\n${MCP_DISCLOSURE}`);
  }
  return { content: [{ type: "text", text: `Unbekanntes Tool: ${name}` }], isError: true };
}

function mcpJson(id, result) {
  return new Response(JSON.stringify({ jsonrpc: "2.0", id, result }), {
    headers: { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*" },
  });
}

function mcpError(id, code, message, status, data) {
  return new Response(JSON.stringify({ jsonrpc: "2.0", id: id === undefined ? null : id, error: { code, message, data } }), {
    status: status || 200,
    headers: { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*" },
  });
}

async function handleMcp(request, env, url) {
  const origin = request.headers.get("Origin");
  if (origin !== null && !ALLOWED_ORIGINS.has(origin)) {
    return new Response("Origin not allowed", {status:403});
  }
  if (request.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: {
        "access-control-allow-origin": "*",
        "access-control-allow-methods": "POST, OPTIONS",
        "access-control-allow-headers": "content-type, accept, mcp-session-id, mcp-protocol-version, mcp-method, mcp-name",
      },
    });
  }
  if (request.method !== "POST") {
    return new Response("MCP endpoint. POST JSON-RPC 2.0 (Streamable HTTP, stateless). Docs: https://getecoback.com/llms.txt", {
      status: 405, headers: { allow: "POST, OPTIONS", "content-type": "text/plain" },
    });
  }
  let msg;
  try { msg = await request.json(); } catch { return mcpError(null, -32700, "parse error", 400); }
  if (!msg || Array.isArray(msg) || msg.jsonrpc !== "2.0" || typeof msg.method !== "string" ||
      (msg.id !== undefined && msg.id !== null && !["string", "number"].includes(typeof msg.id))) {
    return mcpError(null, -32600, "Invalid JSON-RPC request", 400);
  }
  const { id, method, params } = msg;
  const protocol = mcpRequestProtocol(request.headers, method, params);
  if (protocol.error) {
    const {code, message, status, data} = protocol.error;
    return mcpError(id, code, message, status, data);
  }
  const profileValues = url.searchParams.getAll("profile");
  const compact = url.pathname === "/mcp/v1" && profileValues.length === 1 && profileValues[0] === "compact";
  const curated = (url.pathname === "/mcp/curated" && profileValues.length === 0) ||
    (url.pathname === "/mcp/v1" && profileValues.length === 1 && profileValues[0] === "curated");
  const serverInfo = {name:"hvac-btu-heat-klimaanlage", version:MCP_VERSION};
  const reply = result => mcpJson(id, protocol.modern ? {
    ...result,
    resultType:"complete",
    _meta:{...result._meta, [SERVER_INFO_KEY]:serverInfo},
    ...(["server/discover", "tools/list", "resources/list", "resources/templates/list", "resources/read", "prompts/list", "prompts/get"].includes(method)
      ? {ttlMs:0, cacheScope:"private"} : {}),
  } : result);
  if (!protocol.modern && method.startsWith("notifications/") && id === undefined) {
    return new Response(null, {status:202, headers:{"access-control-allow-origin":"*"}});
  }
  if (protocol.modern && (id === undefined || id === null)) {
    return mcpError(null, -32600, "Request ID required", 400);
  }
  if (method === "server/discover" || (!protocol.modern && method === "initialize")) {
    const capabilities = curated ? {tools:{}, resources:{}, prompts:{}} : compact ? {tools:{}, resources:{}} : {tools:{}};
    const instructions = curated ? CURATED_INSTRUCTIONS : compact ? compactInstructions +
        " Einen ausgewiesenen Ratgeberabschnitt kannst du über ecoback_werkzeug_ausfuehren mit name ratgeber_lesen und eingaben.pfad gleich guide_url lesen." :
        "Entdecke Werkzeuge mit tools/list. Sende jedes zurückgegebene nextCursor als params.cursor im nächsten Aufruf. Suche nach Aufgaben in https://getecoback.com/api/mcp-tools?view=compact&limit=24 mit q oder category. Mit view=examples und tool=EXAKTER_NAME findest du geprüfte Eingaben, erwartete Ergebnisse und die Quelle. Verwende die angegebenen Einheiten, Annahmen und Grenzen. Bei Feuchte nutzt geraet_wahl dieselben Entscheidungsregeln wie die Website: fehlende Messungen bleiben unbekannt, Schäden zuerst klären, Fläche allein bestimmt keine Liter/Tag. Bei Fragen zum Kondensatablauf im Keller: entfeuchter_ablaufcheck unterscheidet Gefälle, Pumpe und Tank und nennt die Modellquelle. Antworten enthalten Quell-URLs, keine Affiliate-Kauflinks.";
    return reply(protocol.modern ? {supportedVersions:SUPPORTED_MCP_VERSIONS, capabilities, instructions}
      : {protocolVersion:legacyMcpVersion(params?.protocolVersion), capabilities, serverInfo, instructions});
  }
  if ((compact || curated) && (method === "resources/list" || method === "resources/templates/list" || method === "resources/read")) {
    if (id === undefined || id === null) return new Response(null, {status:202});
    if (params !== undefined && (!params || typeof params !== "object" || Array.isArray(params))) {
      return mcpError(id, -32602, "Invalid resource parameters");
    }
    if (method === "resources/read") {
      if (typeof params?.uri !== "string" || !params.uri) return mcpError(id, -32602, "A resource URI is required");
      const content = curated ? readCuratedResource(params.uri)
        : params.uri === cellarResourceContents.uri ? cellarResourceContents : null;
      if (!content) {
        return mcpError(id, protocol.modern ? -32602 : -32002, "Resource not found", protocol.modern ? 400 : 200);
      }
      return reply({contents:[content]});
    }
    if (params?.cursor !== undefined) return mcpError(id, -32602, "Invalid resource cursor");
    return reply(method === "resources/list"
      ? (curated ? {resources:CURATED_RESOURCES} : cellarResourceListing)
      : {resourceTemplates:[]});
  }
  if (curated && (method === "prompts/list" || method === "prompts/get")) {
    if (id === undefined || id === null) return new Response(null, {status:202});
    if (params !== undefined && (!params || typeof params !== "object" || Array.isArray(params))) {
      return mcpError(id, -32602, "Invalid prompt parameters", protocol.modern ? 400 : 200);
    }
    if (method === "prompts/list") {
      if (params?.cursor !== undefined) return mcpError(id, -32602, "Invalid prompt cursor", protocol.modern ? 400 : 200);
      return reply({prompts:CURATED_PROMPTS});
    }
    if (typeof params?.name !== "string" || !params.name) {
      return mcpError(id, -32602, "A prompt name is required", protocol.modern ? 400 : 200);
    }
    const prompt = getCuratedPrompt(params.name, params.arguments);
    if (!prompt) {
      return mcpError(id, -32602, "Prompt not found or missing required argument", protocol.modern ? 400 : 200);
    }
    return reply(prompt);
  }
  if (method === "tools/list") {
    const toolList = compact ? compactTools : curated ? CURATED_TOOLS : MCP_TOOLS;
    const page = pageTools(toolList, params?.cursor, MCP_VERSION);
    if (!page) return mcpError(id, -32602, "invalid or expired tools cursor");
    return reply(page);
  }
  if (method === "tools/call") {
    let name = params && params.name;
    let args = params && params.arguments;
    if (protocol.modern && !compact && !curated && !MCP_TOOLS.some(tool => tool.name === name)) {
      return mcpError(id, -32602, "Unknown tool", 400);
    }
    try {
      if (compact || curated) {
        if (name === finderName) return reply(compactSearch(CATALOG_INDEX, args));
        if (name === runnerName) {
          if (args?.name === "ratgeber_lesen" && Object.keys(args).length === 2 &&
              guideTarget(args.eingaben?.pfad)?.anchor && Object.keys(args.eingaben).length === 1) {
            return reply(await mcpCallTool("ratgeber_lesen", args.eingaben, env));
          }
          if (!validCompactRun(args)) return reply(mcpInputError("Wähle einen passenden Treffer und gib seine Eingaben als Objekt an."));
          name = args.name;
          args = args.eingaben;
        } else if (compact) {
          return mcpError(id, -32602, "Unknown compact tool", protocol.modern ? 400 : 200);
        } else if (!isCuratedDirectTool(name)) {
          return mcpError(id, -32602, "Unknown curated tool", protocol.modern ? 400 : 200);
        }
      }
      let result = await mcpCallTool(name, args, env);
      const cellarLinkOffered = compact && name === "kellerentfeuchter_pruefpunkt_abgleichen" &&
        args?.modell === "meaco-one-20" && result.structuredContent?.status === "hersteller_pruefpunkt";
      const n90LinkOffered = compact && name === N90_TOOL_NAME &&
        result.structuredContent?.status === "modellangaben_passen";
      const laundryLinkOffered = name === LAUNDRY_ENTRY_TOOL && !result.isError && !!result.structuredContent;
      const entryUrl = cellarLinkOffered ? CELLAR_MODEL_ENTRY_URL :
        n90LinkOffered ? N90_ENTRY_URL : laundryLinkOffered ? LAUNDRY_ENTRY_URL : null;
      if (entryUrl) {
        const structuredContent = {...result.structuredContent, entry_url:entryUrl};
        result = {...result, structuredContent, content:[{type:"text", text:JSON.stringify(structuredContent,null,2)}]};
      }
      if (curated && !result.isError) {
        const interactiveUrl = interactiveUrlFor(name, result.structuredContent, args);
        if (interactiveUrl) {
          if (result.structuredContent && typeof result.structuredContent === "object") {
            const structuredContent = {...result.structuredContent, interactive_url:interactiveUrl};
            result = {...result, structuredContent, content:[{type:"text", text:JSON.stringify(structuredContent,null,2)}]};
          } else if (Array.isArray(result.content) && result.content[0]?.type === "text") {
            const structuredContent = {interactive_url:interactiveUrl};
            const firstText = String(result.content[0].text || "");
            const nextText = firstText.includes(interactiveUrl) ? firstText : `${firstText}\nInteraktiver Rechner: ${interactiveUrl}`;
            result = {...result, structuredContent, content:[{type:"text", text:nextText}, ...result.content.slice(1)]};
          }
        }
      }
      // Count real agent usage — same pipeline, same no-PII contract. Only
      // successful executions of a tool we actually publish count: the registry
      // validates listings by calling a randomly named tool
      // (__verifymcp_auth_probe_<hex>__) to check the auth behaviour, and three
      // of those had already landed in the funnel as "usage". Left as-is, the
      // pre-registered "any real third-party call expands the tool set" would
      // have fired on health probes. Probes are recorded separately so the
      // listing's liveness stays visible without polluting the adoption metric.
      const known = compact || curated || MCP_TOOL_BY_NAME.has(name);
      try {
        // The daily eco-mcp-smoke workflow calls every tool with canned args;
        // it now identifies itself (getecoback-ci UA) and is not adoption.
        const mcpUa = request.headers.get("user-agent") || "";
        const quiet = url.searchParams.get("__probe") === "1" ||
          ["x-probe", "dnt", "sec-gpc"].some(header => request.headers.get(header) === "1");
        const successful = known && !result.isError;
        if (env.EVENTS && !quiet && evUaClass(mcpUa) !== "ci") {
          const schemaProps = known ? MCP_TOOL_BY_NAME.get(name)?.inputSchema?.properties : null;
          const shapeRef = successful ? mcpArgShape(name, schemaProps, args) : "";
          await env.EVENTS.prepare(
            "INSERT INTO ev (day, name, page, meta, ua_class, ref, country) VALUES (date('now'), ?, '/mcp', ?, ?, ?, '')"
          ).bind(
            successful ? "mcp_call" : "mcp_probe",
            JSON.stringify({
              tool: known ? name : "unknown",
              // Store the fixed tool outcome regardless of when it was added.
              outcome: result.isError ? "invalid"
                : name === "geraet_wahl" ? args?.problem === "feucht_schimmel" ? mcpMoistureOutcome(args)
                  : ["zu_heiss", "zu_kalt", "stickige_luft"].includes(args?.problem) ? args.problem : "unknown"
                : name === drainTool.name ? result.structuredContent.outcome
                : known ? "complete" : "unknown",
              ...(compact && !result.isError ? {mcp_profile:"compact"} : curated && !result.isError ? {mcp_profile:"curated"} : {}),
              ...(cellarLinkOffered ? {mcp_cellar_link:1} : {}),
              ...(n90LinkOffered ? {mcp_n90_link:1} : {}),
              ...(laundryLinkOffered ? {mcp_laundry_link:1} : {}),
              ...(successful ? {mcp_client_signal:mcpClientSignal(protocol.clientInfo, mcpUa)} : {}),
              ua: mcpUa.slice(0, 80),
            }),
            evUaClass(mcpUa),
            shapeRef
          ).run();
        }
      } catch (e) { /* telemetry must never break the tool */ }
      return reply(result);
    } catch (e) {
      return mcpError(id, -32603, "tool execution failed");
    }
  }
  if (!protocol.modern && method === "ping") return reply({});
  return mcpError(id, -32601, "Method not found", protocol.modern ? 404 : 200);
}

async function handleOpenApi(request, env, url) {
  const cors = {
    "access-control-allow-origin": "*",
    "access-control-allow-methods": "GET, POST, OPTIONS",
    "access-control-allow-headers": "content-type, accept, dnt, sec-gpc, x-probe",
  };
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: cors });
  }
  if ((url.pathname === "/.well-known/openapi.json" || url.pathname === "/api/v1/openapi.json") && request.method === "GET") {
    return json(
      buildOpenApiSpec(CURATED_TOOLS, MCP_VERSION, CATALOG_TOOLS.length),
      200,
      { ...cors, "cache-control": "public, max-age=3600" }
    );
  }
  if (url.pathname === "/api/v1/tools" && request.method === "GET") {
    return json(
      {
        version: MCP_VERSION,
        mcp_curated_url: "https://getecoback.com/mcp/curated",
        mcp_registry_url: "https://getecoback.com/mcp/v1?profile=curated",
        openapi_url: "https://getecoback.com/.well-known/openapi.json",
        catalogue_total: CATALOG_TOOLS.length,
        distinct_total: DISTINCT_TASK_TOTAL,
        commercial_links: false,
        tools: CURATED_TOOLS,
      },
      200,
      { ...cors, "cache-control": "public, max-age=300" }
    );
  }
  if (url.pathname === "/api/v1/calculate") {
    if (request.method !== "POST") {
      return json({ ok: false, error: "method_not_allowed" }, 405, { ...cors, allow: "POST, OPTIONS", "cache-control": "no-store" });
    }
    let body;
    try {
      body = await request.json();
    } catch {
      return json({ ok: false, error: "bad_json" }, 400, { ...cors, "cache-control": "no-store" });
    }
    const toolName = typeof body?.tool === "string" ? body.tool.trim() : "";
    const rawArgs = body?.arguments && typeof body.arguments === "object" && !Array.isArray(body.arguments) ? body.arguments : {};
    if (!toolName || (!MCP_TOOL_BY_NAME.has(toolName) && toolName !== finderName)) {
      return json({ ok: false, error: "unknown_tool", available_endpoint: "https://getecoback.com/api/v1/tools" }, 400, { ...cors, "cache-control": "no-store" });
    }
    const result = toolName === finderName
      ? compactSearch(CATALOG_INDEX, rawArgs)
      : await mcpCallTool(toolName, rawArgs, env);
    if (result.isError) {
      return json({ ok: false, error: "invalid_arguments", message: result.content?.[0]?.text || "Invalid arguments" }, 400, { ...cors, "cache-control": "no-store" });
    }
    const interactiveUrl = interactiveUrlFor(toolName, result.structuredContent, rawArgs);
    const citationUrl = result.structuredContent?.citation_url || result.structuredContent?.guide_url || null;
    try {
      const apiUa = request.headers.get("user-agent") || "";
      const quiet = url.searchParams.get("__probe") === "1" ||
        ["x-probe", "dnt", "sec-gpc"].some(h => request.headers.get(h) === "1");
      if (env && env.EVENTS && !quiet && evUaClass(apiUa) !== "ci") {
        const schemaProps = MCP_TOOL_BY_NAME.get(toolName)?.inputSchema?.properties || null;
        const shapeRef = mcpArgShape(toolName, schemaProps, rawArgs);
        await env.EVENTS.prepare(
          "INSERT INTO ev (day, name, page, meta, ua_class, ref, country) VALUES (date('now'), 'mcp_call', '/mcp', ?, ?, ?, '')"
        ).bind(
          JSON.stringify({
            tool: toolName,
            outcome: "complete",
            mcp_profile: "openapi",
            mcp_client_signal: mcpClientSignal(undefined, apiUa),
            ua: apiUa.slice(0, 80),
          }),
          evUaClass(apiUa),
          shapeRef
        ).run();
      }
    } catch { /* telemetry never blocks calculation */ }
    return json(
      {
        ok: true,
        version: MCP_VERSION,
        tool: toolName,
        result: result.structuredContent || null,
        text: result.content?.[0]?.text || "",
        citation_url: citationUrl,
        interactive_url: interactiveUrl,
      },
      200,
      { ...cors, "cache-control": "no-store" }
    );
  }
  return null;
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

// /api/pulse (2026-09-13, fleet "AI 时代的站点" flywheel read-side): 28-day human page
// views and how many arrived from an AI assistant, by referrer host. Aggregate counts
// only — no paths, no countries, no UA, no row-level data. Worker reads its own D1
// binding, so the fleet heartbeat needs no token (the repo's tokens lack D1 read).
// Same host list as tools/fleet/ai_referrals.py.
// 2026-09-26:human_pv / by_host / by_source 三者此前是三次全窗扫描(UNION 两段 + q2),
// 现在只跑一次 GROUP BY ref,其余在 worker 里算;去掉了 q2 的 LIMIT 1000,sum(by_source) == human_pv 恒成立。
async function pulseCompute(url, env) {
  const headers = { "content-type": "application/json; charset=utf-8", "cache-control": "public, max-age=3600", "access-control-allow-origin": "*" };
  const noStore = { ...headers, "cache-control": "no-store" };
  if (!env.EVENTS) return new Response(JSON.stringify({ ok: false, error: "no_db" }), { status: 503, headers: noStore });
  try {
    const q = await env.EVENTS.prepare(
      "SELECT ref AS host, COUNT(*) AS n FROM ev WHERE name='page_view' AND (ua_class IS NULL OR ua_class='human') AND page NOT LIKE '/__ci%' AND day >= date('now','-28 days') GROUP BY ref ORDER BY n DESC"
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
    // 钱线(2026-09-21 舰队钱线仪表盘,读侧 tools/fleet/money_line.py):只出聚合计数。
    // 单独 try:钱线查询失败不能拖垮 AI 引荐/渠道构成的读侧;部署自检断言 money 是对象。
    // 联盟分项共享一次过滤扫描;完整 UTC 周窗与包含当天的历史键分开。subs / wb_orders 是小表。
    let money = null;
    try {
      money = { days: 28, ...await affiliateMetrics(env.EVENTS) };
      try {
        const s = await env.EVENTS.prepare("SELECT COUNT(*) AS n FROM subs").all();
        money.subs_total = s.results?.[0]?.n ?? null;
      } catch (e) { money.subs_total = null; }
      try {
        const o = await env.EVENTS.prepare("SELECT state, COUNT(*) AS n FROM wb_orders GROUP BY state").all();
        money.member_orders_by_state = Object.fromEntries((o.results || []).map((r) => [String(r.state), r.n | 0]));
      } catch (e) { money.member_orders_by_state = null; }
    } catch (e) { money = null; }
    return new Response(JSON.stringify({ ok: true, days: 28, human_pv, ai_ref, by_host, by_source, by_search, by_fleet, by_other, money, generated: new Date().toISOString() }), { headers });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: "query_failed" }), { status: 500, headers: noStore });
  }
}

// --- GONE PAGES (2026-09-27) ------------------------------------------------
// Owner: 「全部下线储能页！」+「指南页，排障页，只要是相关的都下架」. Every
// energy-storage and balcony-PV page is gone for good: 410 for the page and its
// .md mirror. The list must equal tools/gone_pages.txt (check_gone.py asserts
// it); the block between these markers is self-contained so tools/test_gone.mjs
// can import it without the rest of the worker.
const GONE_PAGES = new Set([
  "balkonkraftwerk-speicher-nachruesten",
  "balkonspeicher-anker-solarbank-probleme",
  "balkonspeicher-foerderung",
  "balkonspeicher-rechner",
  "balkonspeicher-winter-frost",
  "growatt-noah-2000-probleme",
  "stromausfall-heizen",
  "balkonkraftwerk-lohnt-sich-rechner",
  "balkonkraftwerk-mieter-recht",
  "balkonkraftwerk-oesterreich",
  "balkonkraftwerk-ohne-bohren",
  "balkonkraftwerk-standort-check",
  "balkonkraftwerk-wo-kaufen",
  "klimaanlage-balkonkraftwerk"
]);

function goneResponse(pathname) {
  const m = /^\/guide\/([a-z0-9-]+)\.(html|md)$/.exec(pathname);
  if (!m || !GONE_PAGES.has(m[1])) return null;
  const body = '<!doctype html><html lang="de"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=device-width,initial-scale=1">' +
    '<meta name="robots" content="noindex"><title>Seite entfernt | EcoBack</title></head>' +
    '<body style="font-family:system-ui,sans-serif;max-width:640px;margin:48px auto;padding:0 20px;color:#1a2733;">' +
    '<h1>Diese Seite gibt es nicht mehr</h1>' +
    '<p>Wir haben unsere Ratgeber zu Balkonkraftwerken und Stromspeichern eingestellt. ' +
    'Die Seite wurde dauerhaft entfernt.</p>' +
    '<p><a href="/">Zur Startseite</a> · <a href="/kategorie/energie-sparen.html">Energie sparen</a></p>' +
    '</body></html>';
  return new Response(body, {
    status: 410,
    headers: {
      "content-type": "text/html; charset=utf-8",
      "cache-control": "public, max-age=3600",
      "x-robots-tag": "noindex",
    },
  });
}
// --- /GONE PAGES ---------------------------------------------------------------

// --- DIR INDEXES (2026-09-28) -------------------------------------------------
// Directories that have their own index.html. Their canonical and sitemap URL is
// the slash form (/it/, /agents/trade/), so that form is served as is and the bare
// form (/it) redirects to it. Every other slash path keeps the old rule
// (/x/ -> /x.html). Until 09-28 only / and /en/ were special-cased here, so /it/,
// the Italian hub's canonical and sitemap URL, answered 301 -> /it.html -> 404.
// tools/test_dir_index.mjs asserts this set equals the index.html files in site/.
const DIR_INDEXES = new Set(["/", "/en/", "/it/", "/agents/trade/", "/v/"]);
// --- /DIR INDEXES --------------------------------------------------------------

const BEACON_SLOTS = new Set(["hero", "calc", "card", "inline"]);
const BEACON_SANDBOX_UA_RE =
  /safelinks|atp|proofpoint|mimecast|barracuda|defender|urlscan|virustotal|headless|phantom|playwright|puppeteer|selenium|webdriver|prerender|whatsapp|telegrambot|slackbot|discordbot|twitterbot|linkedinbot/i;

async function handleAffiliateBeacon(request, env, ctx) {
  const noStoreHeaders = { "cache-control": "no-store" };
  if (request.method === "OPTIONS") {
    return new Response(null, {
      status: 204,
      headers: {
        ...noStoreHeaders,
        "access-control-allow-methods": "POST, OPTIONS",
        "access-control-allow-headers": "content-type",
      },
    });
  }
  if (request.method !== "POST") {
    return new Response(null, {
      status: 405,
      headers: { ...noStoreHeaders, allow: "POST, OPTIONS" },
    });
  }
  const ua = request.headers.get("user-agent") || "";
  if (
    request.headers.get("dnt") === "1" ||
    request.headers.get("sec-gpc") === "1" ||
    request.headers.get("x-probe") === "1" ||
    evUaClass(ua) !== "human" ||
    BEACON_SANDBOX_UA_RE.test(ua)
  ) {
    return new Response(null, { status: 204, headers: noStoreHeaders });
  }

  let payload;
  try {
    const rawText = await request.text();
    if (!rawText || rawText.length > 2048) {
      return new Response(null, { status: 204, headers: noStoreHeaders });
    }
    payload = JSON.parse(rawText);
  } catch {
    return new Response(null, { status: 204, headers: noStoreHeaders });
  }
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    return new Response(null, { status: 204, headers: noStoreHeaders });
  }

  const rawSlot = String(payload.slot || "").trim().toLowerCase();
  const slot = BEACON_SLOTS.has(rawSlot) ? rawSlot : "card";
  const rawSlug = String(payload.slug || "").trim().toLowerCase();
  const slug = /^[a-z0-9][a-z0-9_-]{0,48}$/.test(rawSlug) ? rawSlug : "unknown";
  const rawPath = String(payload.path || "").trim();
  if (/^\/__ci/i.test(rawPath) || /[?&](?:__ci|__probe|qa|__qa)=/i.test(rawPath)) {
    return new Response(null, { status: 204, headers: noStoreHeaders });
  }
  const safePath = /^\/[a-z0-9/_.-]{0,180}$/i.test(rawPath) ? rawPath : "/";
  const lt = payload.lt === "dp" ? "dp" : "s";
  const rawSrc = String(payload.src || "direct").trim().toLowerCase();
  const src = /^[a-z0-9._-]{1,48}$/.test(rawSrc) ? rawSrc : "direct";

  // Encode amz_click:<slot>:<slug> into existing ev.name (<= 40 chars); pure write-only D1 insert (0 rows_read).
  const evName = `amz_click:${slot}:${slug}`.slice(0, 40);
  const metaJson = JSON.stringify({ slot, slug, lt, src }).slice(0, 200);
  console.log(JSON.stringify({ type: "amz_click", slot, slug, path: safePath, lt, src }));

  if (env && env.EVENTS) {
    const writePromise = env.EVENTS.prepare(
      "INSERT INTO ev (day, name, page, ref, meta, country, ua_class) VALUES (date('now'), ?, ?, '', ?, '', 'human')"
    )
      .bind(evName, safePath, metaJson)
      .run()
      .catch(() => {});
    if (ctx && typeof ctx.waitUntil === "function") {
      ctx.waitUntil(writePromise);
    }
  }
  return new Response(null, { status: 204, headers: noStoreHeaders });
}

function goneIndustrialComplianceResponse(pathname) {
  if (
    /^\/zh(?:\/|$|\.html$)/i.test(pathname) ||
    /^\/en\/agents(?:\/|$|\.html$)/i.test(pathname) ||
    pathname === "/agents" ||
    pathname === "/agents/" ||
    pathname === "/agents.html" ||
    /^\/agents\/compliance(?:\.(?:html|md)|\/)?$/i.test(pathname) ||
    /(?:^|\/)(?:cbam-supplier-data|eudr-geolocation-evidence)(?:\.(?:html|md)|\/)?$/i.test(pathname) ||
    /^\/downloads\/cbam-supplier-request-[a-z-]+\.txt$/i.test(pathname) ||
    /^\/(?:css|js)\/eu-evidence\.(?:css|js)$/i.test(pathname)
  ) {
    return new Response("Gone", {
      status: 410,
      headers: {
        "content-type": "text/plain; charset=utf-8",
        "cache-control": "public, max-age=3600",
        "x-robots-tag": "noindex",
      },
    });
  }
  return null;
}

const LEGACY_WINTER_SHORTLINKS = new Map([
  ["/winter", "/winter-energiesparen.html"],
  ["/winter/", "/winter-energiesparen.html"],
  ["/entfeuchter", "/guide/luftentfeuchter-ratgeber.html"],
  ["/entfeuchter/", "/guide/luftentfeuchter-ratgeber.html"],
  ["/luftentfeuchter", "/guide/luftentfeuchter-ratgeber.html"],
  ["/luftentfeuchter/", "/guide/luftentfeuchter-ratgeber.html"],
  ["/keller-feucht", "/guide/luftentfeuchter-keller.html"],
  ["/keller-feucht/", "/guide/luftentfeuchter-keller.html"],
  ["/thermostat-check", "/guide/smarte-heizkoerperthermostate-lohnen-sich.html"],
  ["/thermostat-check/", "/guide/smarte-heizkoerperthermostate-lohnen-sich.html"],
  ["/waesche-kosten", "/waeschetrockner-oder-luftentfeuchter.html"],
  ["/waesche-kosten/", "/waeschetrockner-oder-luftentfeuchter.html"],
]);

export default {
  async fetch(request, env, ctx) {
    const reqPath = new URL(request.url).pathname;
    if (reqPath === "/_t") return handleAffiliateBeacon(request, env, ctx);
    if (isAnalyticsPath(reqPath)) return analyticsResponse(request, env);
    const scanned = scannerResponse(request);
    if (scanned) return scanned;
    const memberResponse=await memberRoute(request,env,'eco');if(memberResponse)return memberResponse;
    if(memberPage(reqPath))return secureMemberPage(await env.ASSETS.fetch(request));
    const url = new URL(request.url);

    // API routes run before the canonical-URL rewriting (which would otherwise
    // append .html to the extensionless /api path).
    // /mcp is the canonical endpoint humans copy from the docs page. The
    // registry enforces globally unique remote URLs and keeps holding the URL
    // of a deprecated entry, so each renamed listing needs a fresh path —
    // /mcp/v1 today. They are the same server; the alias exists only to satisfy
    // that uniqueness rule, and matching the whole subtree keeps future
    // listings from needing another worker change. /mcp.html stays a page.
    if (url.pathname === "/mcp" || url.pathname.startsWith("/mcp/")) {
      return handleMcp(request, env, url);
    }
    if (
      url.pathname === "/.well-known/openapi.json" ||
      url.pathname === "/api/v1/openapi.json" ||
      url.pathname === "/api/v1/tools" ||
      url.pathname === "/api/v1/calculate"
    ) {
      const openApiResp = await handleOpenApi(request, env, url);
      if (openApiResp) return openApiResp;
    }
    if (["/api/subscribe", "/api/sub2"].includes(url.pathname) && request.method === "POST") {
      return Response.json({ error: "Anmeldungen zum Hitze-Radar sind pausiert." }, {status: 503, headers: {"Cache-Control": "no-store"}});
    }
    if (url.pathname === "/api/subscribe") {
      return handleSubscribe(request, env, ctx);
    }
    if (url.pathname === "/api/sub2") {
      return handleSub2(request, env, ctx);
    }
    if (url.pathname === "/api/top") {
      return handleTop(request, env, ctx);
    }
    // /api/pulse:见 pulseCompute;从 Cache API 出(1 小时,键含部署版本),错误永不入缓存。
    if (url.pathname === "/api/pulse" && request.method === "GET") {
      ensureEvNameDayIndex(env.EVENTS, ctx);
      return cachedJson(request, env, ctx, 3600, () => pulseCompute(url, env));
    }
    if (url.pathname === "/api/meter-referral" && request.method === "GET") {
      return cachedJson(request, env, ctx, 300, () => meterReferralReport(env));
    }
    if (url.pathname === "/api/distribution-growth" && request.method === "GET") {
      return cachedJson(request, env, ctx, 3600, () => distributionGrowth(env));
    }
    const videoRedirect=videoEntry(url,request.method);
    if(videoRedirect) return videoRedirect;
    if (url.pathname === "/api/video-growth" && request.method === "GET") {
      const rawCampaign = url.searchParams.get("campaign") || "";
      const safeCampaign = /^[a-z0-9_-]{1,48}$/i.test(rawCampaign) ? rawCampaign : undefined;
      const cleanReq = safeCampaign ? request : new Request(new URL("/api/video-growth", url.origin).toString(), request);
      return cachedJson(cleanReq, env, ctx, 3600, () => videoGrowth(env, safeCampaign), safeCampaign ? ["campaign"] : []);
    }

    if (url.pathname === "/api/mcp-tools" && request.method === "GET") return mcpCatalog(url);
    if (url.pathname === "/api/trend") {
      return handleTrend(request, env, ctx);
    }
    if (url.pathname === "/api/heat") {
      return handleHeat();
    }
    if (url.pathname === "/api/feuchte") {
      return handleFeuchte();
    }
    if (url.pathname === "/api/geo") {
      return handleGeo(request);
    }
    if (url.pathname === "/api/strom") {
      return handleStrom();
    }
    if (url.pathname === "/api/verified-ecoback-brands" && request.method === "GET") {
      return cachedJson(request, env, ctx, CACHE_REVALIDATE_SECONDS, async () => {
        const data = await fetchVerifiedEcobackBrands();
        return json(data, 200, {
          "access-control-allow-origin": "*",
          ...(data.fallback ? { "cache-control": "no-store" } : {}),
        });
      });
    }
    if (url.pathname === "/api/ev") {
      return handleEvent(request, env, ctx);
    }

    const industrialGone = goneIndustrialComplianceResponse(url.pathname);
    if (industrialGone) return industrialGone;

    const legacyTarget = LEGACY_WINTER_SHORTLINKS.get(url.pathname.toLowerCase());
    if (legacyTarget) {
      const dest = new URL(legacyTarget, "https://getecoback.com");
      dest.search = url.search;
      return Response.redirect(dest.toString(), 301);
    }

    let changed = false;

    if (url.protocol === "http:") {
      url.protocol = "https:";
      changed = true;
    }

    if (url.hostname === "www.getecoback.com") {
      url.hostname = "getecoback.com";
      changed = true;
    }

    const path = url.pathname;
    const shortCodeMatch = /^\/(\d{1,3})\/?$/.exec(path);
    if (shortCodeMatch && env && env.ASSETS) {
      if (changed) {
        return Response.redirect(url.toString(), 301);
      }
      const codePath = `/${shortCodeMatch[1]}/index.html`;
      const probeCode = await env.ASSETS.fetch(new Request(new URL(codePath, url.origin).toString()));
      if (probeCode.status === 200) {
        url.pathname = codePath;
        return serveAsset(new Request(url.toString(), request), env, `/${shortCodeMatch[1]}/`, ctx);
      }
    }
    if (DIR_INDEXES.has(path + "/")) {
      url.pathname = path + "/";
      changed = true;
    } else if (!DIR_INDEXES.has(path)) {
      const lastSegment = path.slice(path.lastIndexOf("/") + 1);
      if (path.endsWith("/")) {
        url.pathname = path.slice(0, -1) + ".html";
        changed = true;
      } else if (!lastSegment.includes(".") && !path.startsWith("/.well-known/")) {
        url.pathname = path + ".html";
        changed = true;
      }
    }

    // Removed pages answer 410 before any redirect, asset or markdown lookup (see GONE PAGES).
    const gone = goneResponse(url.pathname);
    if (gone) return gone;

    const rootHtmlMatch = /^\/([a-z0-9-]+)\.html$/.exec(url.pathname);
    if (rootHtmlMatch && GONE_PAGES.has(rootHtmlMatch[1])) {
      return goneResponse(`/guide/${rootHtmlMatch[1]}.html`);
    }
    if (rootHtmlMatch && rootHtmlMatch[1] !== "404" && !GONE_PAGES.has(rootHtmlMatch[1]) && env && env.ASSETS) {
      const slug = rootHtmlMatch[1];
      const probeRoot = await env.ASSETS.fetch(new Request(new URL(`/${slug}.html`, "https://getecoback.com")));
      if (probeRoot.status === 404) {
        const probeGuide = await env.ASSETS.fetch(new Request(new URL(`/guide/${slug}.html`, "https://getecoback.com")));
        if (probeGuide.status === 200) {
          url.pathname = `/guide/${slug}.html`;
          return Response.redirect(url.toString(), 301);
        }
      }
    }

    if (changed) {
      return Response.redirect(url.toString(), 301);
    }

    if (wantsMarkdown(request, url.pathname)) {
      const assetPath = DIR_INDEXES.has(url.pathname) ? url.pathname + "index.html" : url.pathname;
      const md = await serveMarkdown(request, env, url.pathname, assetPath);
      // A conversion failure falls through to the normal HTML response rather
      // than handing a crawler an error.
      if (md) return md;
    }

    if (DIR_INDEXES.has(url.pathname)) {
      const logical = url.pathname;
      url.pathname = logical + "index.html";
      return serveAsset(new Request(url.toString(), request), env, logical, ctx);
    }
    return serveAsset(request, env, url.pathname, ctx);
  },
};
