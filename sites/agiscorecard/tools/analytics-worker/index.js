import {withMonitorOptOut} from '../../../../tools/fleet/mcp-liveness-optout.mjs';
import {agiMemberRequest} from '../../../../tools/fleet-account/agi-bridge.mjs';
import {capitalRadarRoute} from '../capital-radar/server.mjs';
import {withFleetAccount} from '../../../../tools/fleet-account/edge.mjs';
import {isAnalyticsPath,protectAnalyticsResponse} from '../../../../tools/fleet-analytics/edge.mjs';
import {portfolioData,portfolioRoute} from '../portfolio/api.mjs';
import {evidenceFunnelRoute} from '../evidence-funnel.mjs';
import {infrastructureRoute} from '../infrastructure/server.mjs';
import {createRoute} from '../create/server.mjs';
import {mentorRoute} from '../mentor/server.mjs';
import {jarvisRoute} from '../jarvis/server.mjs';
import {isJarvisPage,secureJarvisPage} from '../jarvis/security.mjs';
import {communityRoute} from '../community/server.mjs';
import {memberRoute,memberPage,secureMemberPage} from '../../../../tools/member-studio/server.mjs';
import {aggregateCache} from './aggregate-cache.js';
import {videoGrowth} from './video-growth.js';
import {THESIS_EVENTS,cleanThesisEvent,thesisGrowth} from './thesis-growth.mjs';
import {categories as catalogCategories, searchCatalog} from '../../mcp-directory-assets/query.mjs';
import {legacyMcpVersion,mcpRequestProtocol,SERVER_INFO_KEY,SUPPORTED_MCP_VERSIONS} from '../../../getecoback/src/mcp-protocol.mjs';
import {mcpUsageResponse,mcpUsageSignal,recordMcpUsage} from './mcp-usage.mjs';
import {skillshieldRoute} from '../skillshield/server.mjs';
import {SHIELD_HEADER,markLoader,scannerResponse,shieldHtml,shieldReason} from '../../../../tools/fleet-analytics/shield.mjs';
import {handleD1TtlRequest} from '../../../../tools/fleet/d1-ttl-worker.mjs';
import {
  sendWelcomeDigestEmail,
  handleConfirmOrUnsub,
  handleResendWebhook,
  handleUseCaseSubmit,
  handleCreemCheckout,
  handleCreemWebhook,
  searchAgentUseCases,
  handleInternalConfirmedSubscribers,
  handleInternalPendingUseCases,
} from './usecases-api.mjs';
// First-party analytics for agiscorecard.com. This runs ALONGSIDE GA4, never instead
// of it (owner rule, 2026-08-05): two independent channels, so either one failing
// leaves the other still recording. The beacon below wraps gtag() and forwards a copy
// — GA4 keeps receiving everything it received before.
//
// Two collection paths, deliberately different:
//
//   1. Pageviews are recorded SERVER-SIDE. The worker sees every request before the
//      assets binding does, so an HTML response is counted at the edge with no
//      JavaScript involved. This is what the GA4 channel cannot see at all: ad
//      blockers, JS-off readers and AI crawlers were all invisible to gtag.js, and on
//      a site whose growth channel IS AI-assistant citation that is exactly the
//      traffic worth counting. It also self-verifies — if the D1 binding is missing,
//      the pageviews table stays empty and the failure is obvious.
//
//   2. Events go through /api/e, for the things only the browser knows: which
//      subscribe button was clicked, which quiz answer was picked. Cloudflare Web
//      Analytics cannot record these at all, and every revenue experiment on
//      /experiments is judged on them.
//
// Privacy: no cookies, no identifiers, no IP, no full referrer URL (host only), no
// arbitrary query strings (three allowlisted UTM keys only). Nothing stored here can
// identify a person or link one visit to another. /privacy says all of this in prose.

const ALLOWED_EVENTS = new Set([
  ...THESIS_EVENTS,
  'skillshield_scan_repo_own', 'skillshield_scan_local_own', 'skillshield_scan_demo',
  'skillshield_export_own', 'skillshield_export_demo', 'skillshield_badge_copy', 'skillshield_share_copy',
  'skillshield_batch_free_own', 'skillshield_batch_paid_own',
  'skillshield_checkout_open', 'skillshield_checkout_quote', 'skillshield_checkout_verified',
  'skillshield_fiat_demand',
  'mcp_catalog_search', 'mcp_catalog_open',
  'focus_entry', 'task_start', 'task_complete', 'result_copy', 'evidence_action', 'share_arrival',
  'discussion_click', 'discussion_home_view',
  'page_view', 'subscribe_click', 'tool_click', 'agi_test_click', 'index_click',
  'deeplink_pick', 'vote_cast', 'challenge_share', 'x_share', 'embed_copy',
  // 读者预测台账(2026-08-21,strategy-2027 九月项 v0):location='p_'+匿名8位id,
  // label='flipfirst:<prediction-id>'。与 vote_cast 分流,保住既有聚合口径。
  'pick_ledger',
  'embed_brand_click', 'hot_topic_click', 'viz_switch', 'viz_capture_show',
  'prediction_lock', 'invest_tool_click', 'market_odds_load', 'calc_use',
  'pred_expand', 'readnext_click', 'analysis_click', 'advertise_click', 'sponsor_click',
  'exposure_score',
  'retake_test', 'badge_copy',
  // Crowd reveal on /agi-test (2026-09-27): the reader saw how everyone else answered, after
  // answering. label = the reader's own bucket. Denominator for agi-crowd-reveal-1029.
  'crowd_view',
  // Amazon Associates book links have existed on /who-is-leopold-aschenbrenner since
  // launch and fire gtag('event','affiliate_click'), but the name was never allowlisted,
  // so every click was dropped here and only GA4 could have seen it. That made the
  // pre-registered 10-31 books line ('site-wide book_* < 5 -> close Associates')
  // impossible to resolve honestly: a zero could mean nobody clicked OR nothing recorded.
  'affiliate_click',
  // 站内搜索(2026-08-08):label=搜索词(截 80 字符)。site_search=需求信号,
  // search_no_result=产品缺口——每日运行读这两个驱动选题,是搜索存在的主要意义。
  'site_search', 'search_no_result', 'search_click',
  // The homepage slide-in fired these all along, but they were never allowlisted, so
  // the collector dropped them — which meant "did the panel ever appear?" was
  // unanswerable, and a trigger that almost never fired looked identical to a panel
  // nobody clicked. Show and dismiss are the denominator for that placement.
  'slidein_show', 'slidein_dismiss',
  // On-site signup funnel: opened the form / submitted / succeeded / failed. Without
  // all four, a form nobody opens and a form that errors on submit look the same.
  'sub_open', 'sub_submit', 'sub_ok', 'sub_fail',
  // Click-to-verify on /calibration (2026-09-27): the reader hashed the OpenTimestamps-listed
  // records and recomputed the Thesis Tracker in their own browser. location='calibration',
  // label='<matched>/<files>|score:<ok|diff|err>'. This event is the ONLY row a run leaves: the
  // button's own fetches (?utm_source=verify) are kept out of `pageviews` below, so they cannot
  // satisfy agi-ots-verified-1124 ② or agi-consensus-mcp-1124 ②, which count hand fetches of
  // /ots/ and /agi-consensus.json. verify_run is a separate reading, not those lines' metric.
  'verify_run',
  // Human-verified funnel (2026-12-04). Mirrored from the consent runtime's
  // fleet:funnel event only after a trusted pointer/key/touch interaction on a
  // non-webdriver page. location = source tool/target; never revenue.
  'tool_use_verified', 'scan_submit', 'checkout_quote_click', 'fiat_demand_click', 'matrix_bridge_click',
  // Verified AI Agent Use-Case Directory + Resend Weekly 5 + Creem self-serve sponsor funnel (2026-12-24).
  'usecase_copy_prompt', 'usecase_filter', 'usecase_submit', 'digest_signup', 'digest_confirm', 'digest_unsub', 'sponsor_checkout_click',
]);

// Campaign tags are the one part of a query string worth keeping: GA4 attributed
// tagged traffic automatically, and that had to be replaced rather than lost. Only
// these three keys are read — a whole query string can carry things that identify
// people, which is exactly what the privacy promise rules out.
const UTM_KEYS = ['utm_source', 'utm_medium', 'utm_campaign'];

// STRUCTURAL fields only — event name, location, path, lang, UTM, topic. Those are
// OUR identifiers: always ASCII, always from a fixed vocabulary, so a strict allowlist
// is the right shape and anything outside it is noise or an attack.
const clean = (v, max) =>
  typeof v === 'string' && v ? v.replace(/[^\w:/?=&.-]/g, '').slice(0, max) : null;

// READER-SUPPLIED TEXT — the site_search query above all. `clean` was being used for
// this too, and it is the wrong filter twice over: it deletes spaces, and its \w is
// ASCII-only without the u flag, so every CJK character is deleted as well.
//
// Evidence that this was not theoretical (2026-09-05, two rows): a reader arriving
// from forum.effectivealtruism.org clicked the 巴菲特持仓 chip and then searched on
// /search. Both rows stored an EMPTY label, because clean('巴菲特') === ''. Multi-word
// English survived only as a fused blob — 'are we close to agi' -> 'areweclosetoagi'.
// So the one loop whose entire purpose is to hear what readers ask for was deleting
// the question and keeping the fact that a question was asked. Every zh reader's
// search has been silently blank since /search shipped on 2026-08-08.
//
// This filter keeps words and spaces in any script, and strips what actually matters:
// control characters, and the markup/quote characters that would make a stored label
// dangerous when the ops dashboard prints the top queries back out.
const cleanText = (v, max) => {
  if (typeof v !== 'string' || !v) return null;
  const out = v
    .replace(/[\u0000-\u001f\u007f<>"'`\\]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, max);
  return out || null;
};

// The documented contract (CLAUDE.md, and index.html's own q.slice(0,80)) has always
// said 80 characters. Storage truncated at 48, so the two disagreed; 80 is the number
// that was promised, and a 48-char cut is short enough to lose the tail of a real
// sentence-shaped query.
const LABEL_MAX = 80;

// Host only. A full referrer URL can carry query strings that identify people.
const refHost = (r) => {
  try { return r ? new URL(r).hostname.slice(0, 80) : null; } catch (e) { return null; }
};

// Bots are labelled, not dropped, so the split stays auditable. On a site whose growth
// channel is AI-assistant citation, crawler hits are a signal worth keeping.
//
// Read the output carefully: this is a USER-AGENT GUESS, and on 2026-08-06 it was
// measurably too generous. The edge counted 157 "human" pageviews across 21 paths with
// no referrer, while the JavaScript beacon recorded 6 interactions total. Real readers
// do not browse 21 pages and click nothing. The gap is agents that do not announce
// themselves, so the list below is deliberately wide — but the honest split comes from
// events.page_view (JS ran, so a browser was really there), not from this label.
const uaClass = (ua) => (
  // 2026-09-12: 加 `panscient` — ua_audit 09-11 记到它 288 次，却被判成 human。
  // 它的整条 UA 就是 `panscient.com`，自报家门的爬虫，属于可以放心加的那一类。
  // 2026-08-11: `censys|inspect|scan|expanse|shodan` added from ua_audit evidence —
  // CensysInspect was being counted as human. Only names that self-identify as
  // scanners get added; mainstream browser UAs are NEVER pattern-matched into `bot`,
  // even when they look like disguised crawlers, because that error runs the other
  // way and would silently erase real readers. The ua_class='js' rows are the
  // instrument for that case — no guessing required.
  /bot|crawler|spider|slurp|scrap|crawl|fetch|monitor|uptime|lighthouse|pagespeed|preview|headless|phantom|selenium|puppeteer|playwright|curl|wget|python|java|go-http|okhttp|libwww|httpclient|http-client|axios|node-fetch|undici|^node$|^node\/|feed|rss|validator|archive|semrush|ahrefs|dataforseo|mj12|dotbot|bytespider|petalbot|applebot|amazonbot|facebookexternalhit|embedly|gptbot|chatgpt|oai-search|claude|perplexity|ccbot|google-extended|panscient|censys|inspect|shodan|expanse|masscan|zgrab|scan|probe/i
    .test(ua || '') ? 'bot' : 'human');

// Empty string rather than NULL: SQLite treats NULLs in a primary key as distinct, so
// nullable key columns would defeat the upsert and write a new row on every hit.
const key = (v) => (v == null ? '' : v);

// Same-family origins may call the subscribe/event APIs cross-origin: the Compass
// (compass.) popup posts to /api/sub and needs to read {ok} back. Exact-match
// allowlist — never echo arbitrary origins.
const CORS_ORIGINS = new Set([
  'https://agiscorecard.com', 'https://www.agiscorecard.com',
  'https://compass.agiscorecard.com', 'https://invest.agiscorecard.com',
]);
const corsFor = (request) => {
  const o = request.headers.get('origin');
  return { 'access-control-allow-origin': CORS_ORIGINS.has(o) ? o : 'https://agiscorecard.com' };
};
const CORS = { 'access-control-allow-origin': 'https://agiscorecard.com' };

const utmFrom = (params) => UTM_KEYS.map((k) => key(clean(params.get(k), 40)));

const jsonRes = (obj, status, cors) => new Response(JSON.stringify(obj), {
  status: status || 200,
  headers: Object.assign({ 'content-type': 'application/json' }, cors || CORS),
});

// Aggregate counter: one row per (day, path, referrer, country, campaign, ua class).
// A row per hit would be finer-grained but buys nothing that gets reported, and the
// aggregate keeps the table small enough to query over MCP without pagination.
function recordView(env, ctx, request, url) {
  const [src, med, camp] = utmFrom(url.searchParams);
  const ua = request.headers.get('user-agent') || '';
  const cls = uaClass(ua);
  // UA audit (2026-08-10). The "human" bucket is a UA-regex guess and it has now been
  // wrong twice: JS-executed page_views were 18-22% of "human" pageviews until Aug 7,
  // then fell to ~7% while "human" volume tripled — i.e. a fresh crawler fleet the
  // regex does not know about. Without the UA on file, the only honest response was to
  // widen the regex blindly. This records a 48-char UA prefix, aggregated, so the next
  // audit can name the offenders instead of guessing. Prefix only, never the full
  // string (no fingerprinting), and only in aggregate counts.
  ctx.waitUntil(env.EVENTS.prepare(
    'INSERT INTO ua_audit (day, ua_prefix, ua_class, hits) VALUES (?,?,?,1)' +
    ' ON CONFLICT(day, ua_prefix, ua_class) DO UPDATE SET hits = hits + 1'
  ).bind(
    new Date().toISOString().slice(0, 10),
    ua.slice(0, 48) || '(none)',
    cls
  ).run().catch(function () {}));
  const stmt = env.EVENTS.prepare(
    'INSERT INTO pageviews (day, path, ref_host, country, utm_source, utm_medium, utm_campaign, ua_class, hits)' +
    ' VALUES (?,?,?,?,?,?,?,?,1)' +
    ' ON CONFLICT(day, path, ref_host, country, utm_source, utm_medium, utm_campaign, ua_class)' +
    ' DO UPDATE SET hits = hits + 1'
  ).bind(
    new Date().toISOString().slice(0, 10),
    url.pathname.slice(0, 120),
    key(refHost(request.headers.get('referer'))),
    key((request.headers.get('cf-ipcountry') || '').slice(0, 2)),
    src, med, camp,
    cls
  );
  ctx.waitUntil(stmt.run().catch(function () {}));
}

// The published Registry entry and the production identity share the same version.
export const MCP_SERVER_INFO = {name:'com.agiscorecard/agi-scorecard', version:'1.1.0', websiteUrl:'https://agiscorecard.com'};
const MCP_INSTRUCTIONS = 'Read the dated AGI Scorecard verdicts, Thesis Tracker, claim ledger and public catalogs. Cite each source and follow its license. Scorecard-authored fields in data.json and the published score history are CC BY 4.0; linked sources, independent graders, directory metadata and separate tools follow their own terms.';
const MCP_ORIGINS = new Set([...CORS_ORIGINS, 'https://chatgpt.com', 'https://claude.ai']);
const boundedRead = { readOnlyHint: true, destructiveHint: false, idempotentHint: true, openWorldHint: false };
export const MCP_TOOLS = [
  { name: 'get_portfolio_returns',
    description: 'Read the public twelve-stock model portfolio versus SPY (S&P 500 ETF proxy), QQQ and TQQQ. Fixed entry: 2026-10-02 NY close. Returns dated adjusted-close returns, drawdowns, excess SPY percentage points, entry prices, freshness and source links. No trading or return promises. Set include_history for normalized daily series.',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: { include_history: { type: 'boolean', default: false } }, additionalProperties: false } },
  { name: 'get_thesis_tracker',
    description: 'The AGI-2027 Thesis Tracker: a single auditable 0-100 score of how much of Aschenbrenner\'s Situational Awareness thesis is holding up, with method and full score history.',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: {} } },
  { name: 'get_verdicts',
    description: 'All 8 graded Situational Awareness predictions with current verdict, evidence summary and primary sources, plus how independent public graders scored the same predictions (verbatim quotes, links, agreement counts under a published rule, including where they disagree with us). The dataset AI assistants cite for "was Aschenbrenner right" questions.',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: {} } },
  { name: 'get_sunwatch_track_record',
    description: 'The SunWatch editorial market-call ledger (invest.agiscorecard.com), outcome labels and evidence audit. These labels are not a trade win rate or verified net return; inspect registration and return evidence before making performance claims.',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: {} } },
  { name: 'get_claim_ledger',
    description: 'Read a Claim Ledger Protocol v0.1 ledger — AI-era money-making claims graded with an evidence tier (verified/reported/self-reported), a dated verdict, and a written flip condition. With no arguments returns the reference ledger (goldrush.agiscorecard.com); pass url to read and validate any site\'s /claimledger.json. Spec: goldrush.agiscorecard.com/protocol',
    annotations: { ...boundedRead, openWorldHint: true },
    inputSchema: { type: 'object', properties: { url: { type: 'string', description: 'Optional: an https URL ending in /claimledger.json to read another site\'s ledger. Omit for the reference ledger.' } } } },
  { name: 'get_invest_positions',
    description: 'The Invest dataset: how the eight graded Situational Awareness predictions map onto 17 listed AI equities, how eight well-known investors are positioned per their public SEC 13F filings, and what copying them would have returned priced on the FILING DATE (not quarter end, which no real person could have traded). Educational only — never investment advice.',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: {} } },
  { name: 'get_agi_consensus',
    description: 'The AGI consensus board: what Polymarket, Kalshi, Manifold and Metaculus put on "AGI before 2027/2028/2030/2035/2040", the cross-venue median and spread, each series\' implied 50% date (implied_50pct_date) and resolution basis, and the published recompute formula. Third-party public quotes with as-of times; no bets, no affiliate links. Page: agiscorecard.com/agi-prediction-markets',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: {} } },
  { name: 'search_mcp_catalog',
    description: 'Find MCP servers by task, category or connection type in the AGI directory. Results contain publisher/source links and catalog verification scope. This tool searches public metadata and does not connect to or execute third-party servers.',
    annotations: boundedRead,
    inputSchema: { type: 'object', additionalProperties: false, properties: {
      query: { type: 'string', maxLength: 120 },
      category: { type: 'string', enum: catalogCategories },
      transport: { type: 'string', enum: ['remote', 'local'] },
      featured: { type: 'boolean', description: 'Filter to entries with reviewed publisher documentation' },
      limit: { type: 'integer', minimum: 1, maximum: 20, default: 8 }
    } } },
  { name: 'search_site',
    description: 'Search every page and tool on agiscorecard.com and its invest/compass sub-sites (English and Chinese). Returns titles, descriptions and URLs.',
    annotations: boundedRead,
    inputSchema: { type: 'object', properties: { query: { type: 'string', description: 'Search query' } }, required: ['query'] } },
  { name: 'search_agent_use_cases',
    description: 'Search 40+ primary-source AI agent use cases across Claude Code, Codex CLI, Gemini CLI, MCP, and n8n with copyable prompts and explicit production failure modes (EN/ZH/JA). Read-only.',
    annotations: boundedRead,
    inputSchema: { type: 'object', additionalProperties: false, properties: {
      query: { type: 'string', maxLength: 120 },
      category: { type: 'string', enum: ['software-devops','ops-automation','finance-billing','research-synthesis','marketing-growth','ecommerce-sourcing','personal-admin','security-compliance'] },
      agent: { type: 'string', maxLength: 40 },
      lang: { type: 'string', enum: ['en','zh','ja'], default: 'en' },
      limit: { type: 'integer', minimum: 1, maximum: 20, default: 8 }
    } } },
];
const mcpToolNames = new Set(MCP_TOOLS.map(tool => tool.name));
const mcpRecord = value => value !== null && typeof value === 'object' && !Array.isArray(value);

// 引荐来源分类(2026-09-15「舰队相互学习」):tools/fleet/ref_sources.txt 是唯一权威,
// 每个 worker 里的字面量必须与它逐字相同——check_ref_sources.py 挂在 fleet-heartbeat 上断言,
// 漂了就走 GitHub 失败邮件。教训与 bot_ua.txt 同源:各自演化的分类器 = 各站台账不可比。
// 读的是已入库的来源域名,出的仍是聚合计数:无路径、无国家、无 UA、无行级数据。
const REF_SRC = 'self:pages.dev|workers.dev;;ai:chatgpt|chat.openai|perplexity|claude.ai|copilot.microsoft|copilot.cloud.microsoft|copilot|gemini.google|you.com|kagi|poe.com|mistral|deepseek|kimi|doubao|yiyan.baidu|yiyan|metaso|phind|felo.ai|genspark|monica.im|tiangong|chatglm|moonshot;;search:google.|bing.|duckduckgo|search.yahoo|yahoo.co|ecosia|yandex|baidu.|sogou|so.com|startpage|brave.com|qwant|naver|seznam|petalsearch|mojeek|lycos|ask.com;;fleet:agiscorecard.com|getecoback.com|baipiaoji.com|thedollscout.com;;social:t.co|twitter.com|x.com|reddit.com|facebook|instagram|linkedin|lnkd.in|news.ycombinator|producthunt|weibo|zhihu|douban|xiaohongshu|telegram|t.me|pinterest|youtube|tiktok|douyin|discord|substack|medium.com|tumblr|vk.com|line.me|whatsapp|quora|mastodon|bsky';
const srcHost = (r) => {
  let h = String(r == null ? '' : r).trim().toLowerCase();
  if (!h) return '';
  h = h.replace(/^[a-z][a-z0-9+.-]*:\/\//, '');
  h = h.split('/')[0].split('?')[0].split('#')[0].split('@').pop().split(':')[0];
  return h.replace(/^www\./, '');
};
// self 只认完全相同的主机名:play.agiscorecard.com 对主域是兄弟站(fleet),不是自己。
const srcBucket = (host, self) => {
  if (!host) return 'direct';
  if (self && host === self) return 'self';
  // 标签对齐 + 尾部只许 TLD 段。两个方向的错都真发生过:裸 includes 会把 netflix.com
  // 判成 x.com(social);只做前缀对齐又会把 agiscorecard.com.spam.example 判成 fleet
  // ——那正是引荐垃圾的常见形状。
  const tld = (rest) => rest === '' || rest.split('.').every((l) => l.length > 0 && l.length <= 4 && /^[a-z]+$/.test(l));
  const dotted = '.' + host;
  for (const grp of REF_SRC.split(';;')) {
    const i = grp.indexOf(':');
    for (const t of grp.slice(i + 1).split('|')) {
      if (!t) continue;
      const at = dotted.indexOf('.' + t);
      if (at < 0) continue;
      let rest = dotted.slice(at + t.length + 1);
      if (rest.startsWith('.')) rest = rest.slice(1);
      if (tld(rest)) return grp.slice(0, i);
    }
  }
  return 'other';
};

const agiEventsIndexed = new WeakSet();
function ensureAgiEventIndexes(db, ctx) {
  if (!db || typeof db.exec !== 'function' || agiEventsIndexed.has(db)) return;
  agiEventsIndexed.add(db);
  const p = Promise.resolve().then(async () => {
    await db.exec('CREATE INDEX IF NOT EXISTS idx_events_name_day ON events(name, day)');
    await db.exec('CREATE INDEX IF NOT EXISTS idx_events_name_loc_day ON events(name, location, day)');
  }).catch(function () {});
  if (ctx && typeof ctx.waitUntil === 'function') ctx.waitUntil(p);
}

const fleetWrappedWorker = {
  async fetch(request, env, ctx) {
    // Analytics Shield: obvious vulnerability-scanner paths get a constant cacheable
    // 404 before any route handler, asset read, D1 write or HTML rewrite runs.
    const scanned = scannerResponse(request);
    if (scanned) return scanned;
    const entryURL = new URL(request.url);
    if (entryURL.pathname === '/api/d1-ttl') {
      return handleD1TtlRequest(request, env, 'agiscorecard-events', env?.EVENTS);
    }
    if ((request.method === 'GET' || request.method === 'HEAD') && entryURL.hostname === 'www.agiscorecard.com' && !entryURL.pathname.startsWith('/api/') && entryURL.pathname !== '/mcp') {
      entryURL.hostname = 'agiscorecard.com';
      return Response.redirect(entryURL.toString(), 301);
    }
    const capitalRadarResponse=await capitalRadarRoute(request,env);if(capitalRadarResponse)return shieldHtml(request,capitalRadarResponse);
    const jarvisResponse=await jarvisRoute(request,env,ctx);if(jarvisResponse)return shieldHtml(request,jarvisResponse);
    const portfolioResponse=await portfolioRoute(request,env);if(portfolioResponse)return shieldHtml(request,portfolioResponse);
    const mentorResponse=await mentorRoute(request,env);if(mentorResponse)return shieldHtml(request,mentorResponse);
    const infrastructureResponse=await infrastructureRoute(request,env);if(infrastructureResponse)return shieldHtml(request,infrastructureResponse);
    const createResponse=await createRoute(request,env);if(createResponse)return shieldHtml(request,createResponse);
    const communityResponse=await communityRoute(request,env);if(communityResponse)return shieldHtml(request,communityResponse);
    const evidenceResponse=await evidenceFunnelRoute(request,env);if(evidenceResponse)return shieldHtml(request,evidenceResponse);
    const skillshieldResponse=await skillshieldRoute(request,env,ctx);if(skillshieldResponse)return shieldHtml(request,skillshieldResponse);
    const memberResponse=await memberRoute(request,env,'agi');if(memberResponse)return memberResponse;
    if(memberPage(entryURL.pathname))return secureMemberPage(await env.ASSETS.fetch(request));
    const url = entryURL;

    // Preserve existing directory URLs while serving one canonical page per locale.
    if (request.method === 'GET' || request.method === 'HEAD') {
      const directory = /^((?:\/zh)?\/agents)(?:\.html|\/index(?:\.html)?)?$/.exec(url.pathname);
      if (directory) {
        url.pathname = directory[1] + '/';
        return Response.redirect(url, 308);
      }
    }

    // Streamable HTTP, JSON-RPC over POST. Tools read public records.
    // Catalog search reads the shipped snapshot without starting third-party tools.
    if (url.pathname === '/mcp') {
      const origin = request.headers.get('origin');
      const headers = {'cache-control':'no-store', 'x-robots-tag':'noindex', 'vary':'Origin'};
      if (origin && !MCP_ORIGINS.has(origin)) return jsonRes({error:'Origin not allowed'}, 403, headers);
      if (origin) headers['access-control-allow-origin'] = origin;
      headers['access-control-allow-methods'] = 'POST, OPTIONS';
      headers['access-control-allow-headers'] = 'Content-Type, Accept, MCP-Protocol-Version, MCP-Session-Id, Mcp-Method, Mcp-Name';
      if (request.method === 'OPTIONS') return new Response(null, {status:204, headers});
      if (request.method !== 'POST') {
        return jsonRes({error:'POST JSON-RPC only; see https://agiscorecard.com/for-agents'},
          405, {...headers, allow:'POST, OPTIONS'});
      }

      const errorResponse = (id, code, message, status, data) => jsonRes({
        jsonrpc:'2.0', id, error:{code, message, ...(data ? {data} : {})},
      }, status, headers);
      let rpc;
      try { rpc = await request.json(); } catch { return errorResponse(null, -32700, 'Parse error', 400); }
      if (!mcpRecord(rpc) || rpc.jsonrpc !== '2.0' || typeof rpc.method !== 'string' ||
          (rpc.id !== undefined && rpc.id !== null && !['string', 'number'].includes(typeof rpc.id))) {
        return errorResponse(null, -32600, 'Invalid JSON-RPC request', 400);
      }
      const id = rpc.id ?? null;
      const protocol = mcpRequestProtocol(request.headers, rpc.method, rpc.params);
      if (protocol.error) {
        const {code,message,status,data} = protocol.error;
        return errorResponse(id, code, message, status, data);
      }
      if (!protocol.modern && id === null && rpc.method.startsWith('notifications/')) {
        return new Response(null, {status:202, headers});
      }
      if (protocol.modern && id === null) return errorResponse(null, -32600, 'Request ID required', 400);

      const selectedTool = rpc.method === 'tools/call' && mcpToolNames.has(rpc.params?.name) ? rpc.params.name : null;
      const recordOutcome = outcome => {
        if (selectedTool) recordMcpUsage(env.EVENTS, ctx, selectedTool, outcome,
          mcpUsageSignal(request, url, protocol.clientInfo));
      };
      const reply = (result, outcome = 'completed') => {
        recordOutcome(outcome);
        return jsonRes({jsonrpc:'2.0', id, result:protocol.modern ? {
          ...result, resultType:'complete', _meta:{[SERVER_INFO_KEY]:MCP_SERVER_INFO},
          ...(rpc.method === 'tools/list' || rpc.method === 'server/discover' ? {ttlMs:0, cacheScope:'private'} : {}),
        } : result}, 200, headers);
      };
      const invalid = message => {
        recordOutcome('invalid_input');
        return errorResponse(id, -32602, message, protocol.modern ? 400 : 200);
      };
      const resultText = (value, outcome = 'completed') => reply({
        content:[{type:'text',text:JSON.stringify(value,null,1)}],
        isError:protocol.modern && outcome !== 'completed',
      }, outcome);
      try {
        const capabilities = {tools:{}};
        if (!protocol.modern && rpc.method === 'initialize') {
          return reply({
            protocolVersion:legacyMcpVersion(rpc.params?.protocolVersion ?? '2025-06-18'),
            capabilities, serverInfo:MCP_SERVER_INFO, instructions:MCP_INSTRUCTIONS,
          });
        }
        if (protocol.modern && rpc.method === 'server/discover') {
          return reply({supportedVersions:SUPPORTED_MCP_VERSIONS, capabilities, instructions:MCP_INSTRUCTIONS});
        }
        if (rpc.method === 'ping') return reply({});
        if (rpc.method === 'tools/list') {
          if (protocol.modern && rpc.params.cursor !== undefined) return invalid('Invalid tools cursor');
          return reply({tools:MCP_TOOLS});
        }
        if (rpc.method === 'tools/call') {
          const tool = selectedTool;
          if (!tool) return invalid('Unknown tool');
          const args = rpc.params.arguments === undefined ? {} : rpc.params.arguments;
          if (!mcpRecord(args)) return invalid('Tool arguments must be an object');
          const asset = function (path) {
            return env.ASSETS.fetch(new Request('https://agiscorecard.com' + path)).then(function (r) { return r.json(); });
          };
          if (tool === 'search_mcp_catalog') {
            const allowed = ['query', 'category', 'transport', 'featured', 'limit'];
            if (Object.keys(args).some(key => !allowed.includes(key))) {
              return invalid('Invalid catalog search filters');
            }
            const {query, category, transport, featured, limit = 8} = args;
            if ((query !== undefined && (typeof query !== 'string' || query.length > 120)) ||
                (category !== undefined && !catalogCategories.includes(category)) ||
                (transport !== undefined && !['remote', 'local'].includes(transport)) ||
                (featured !== undefined && typeof featured !== 'boolean') ||
                !Number.isInteger(limit) || limit < 1 || limit > 20) {
              return invalid('Invalid catalog search filters');
            }
            const catalog = await asset('/mcp-directory-assets/catalog.json');
            const matches = searchCatalog(catalog.entries, {query, category, transport, featured});
            return resultText({
              asOf: catalog.asOf,
              matchCount: matches.length,
              directory: 'https://agiscorecard.com/agents/',
              verification: 'Catalog sources checked; featured entries have reviewed publisher documentation. Third-party runtime and account permissions are unverified.',
              results: matches.slice(0, limit)
            });
          }
          if (tool === 'get_portfolio_returns') {
            if (Object.keys(args).some(k=>k!=='include_history') || ('include_history' in args && typeof args.include_history!=='boolean')) return invalid('include_history must be boolean; no other arguments accepted');
            try { return resultText(await portfolioData(env,{include_history:args.include_history===true})); }
            catch { return reply({content:[{type:'text',text:'Validated portfolio data unavailable; no return inferred.'}],isError:true}, 'unavailable'); }
          }
          if (tool === 'get_thesis_tracker') {
            const [d, h] = await Promise.all([asset('/data.json'), asset('/index-history.json')]);
            return resultText({ tracker: d.thesisTracker, history: h, license: 'CC BY 4.0 — cite agiscorecard.com/progress-index', license_scope: ['data.json#thesisTracker', 'index-history.json'] });
          }
          if (tool === 'get_verdicts') {
            const d = await asset('/data.json');
            // 2026-09-27 (win branch of agi-grader-consensus-1127): the outside graders ride along, so an agent
            // citing our verdicts also gets where independent graders agree and disagree. Absent file → omitted.
            let grades = null;
            try {
              const r = await env.ASSETS.fetch(new Request('https://agiscorecard.com/grader-consensus.json'));
              if (r.ok) grades = await r.json();
            } catch (e) {}
            const out = { asOf: d.dateModified, predictions: d.predictions, license: 'CC BY 4.0 — cite agiscorecard.com', license_scope: 'Scorecard-authored prediction fields from data.json; independent grades and other third-party material follow their source terms.' };
            if (grades) out.independent_grades = grades;
            return resultText(out);
          }
          if (tool === 'get_agi_consensus') {
            // The cross-venue AGI consensus board: third-party public quotes only, each row with
            // its as-of time; recomputable from market-board.json (gen_market_board.py --check).
            const r = await env.ASSETS.fetch(new Request('https://agiscorecard.com/agi-consensus.json'));
            if (!r.ok) return resultText({ error: 'consensus board not published yet (fetch step has not succeeded)', status: r.status }, 'unavailable');
            return resultText(await r.json());
          }
          if (tool === 'get_sunwatch_track_record') {
            // Worker-to-worker over the public URL: the ledger lives in the sunPredition
            // repo and is served by its own Worker; re-implementing it here would drift.
            const r = await fetch('https://invest.agiscorecard.com/api/track-record', { signal: AbortSignal.timeout(8000) });
            if (!r.ok) return resultText({ error: 'ledger upstream returned ' + r.status }, 'unavailable');
            const ledger = await r.json();
            return resultText(ledger);
          }
          if (tool === 'get_claim_ledger') {
            // The MCP-side consumer of the Claim Ledger Protocol. URL is constrained
            // to the protocol's well-known filename so this cannot be used as an
            // open proxy; body is size-capped before parsing.
            let u = 'https://goldrush.agiscorecard.com/claimledger.json?ci=1'; // fetchlog.json exclusion (c): our own MCP self-fetch must not count as adoption — the goldrush worker drops ?ci=1
            if (args.url) {
              let cand;
              try { cand = new URL(String(args.url)); } catch (e) { return resultText({ error: 'invalid url' }, 'invalid_input'); }
              if (cand.protocol !== 'https:' || !cand.pathname.endsWith('/claimledger.json')) {
                return resultText({ error: 'url must be https and end in /claimledger.json (Claim Ledger Protocol well-known location)' }, 'invalid_input');
              }
              u = cand.toString();
            }
            const r = await fetch(u, { signal: AbortSignal.timeout(8000) });
            if (!r.ok) return resultText({ error: 'ledger upstream returned ' + r.status, url: u }, 'unavailable');
            const raw = await r.text();
            if (raw.length > 300000) return resultText({ error: 'ledger too large (>300KB)', url: u }, 'unavailable');
            let d;
            try { d = JSON.parse(raw); } catch (e) { return resultText({ error: 'ledger is not valid JSON', url: u }, 'unavailable'); }
            const entries = Array.isArray(d.entries) ? d.entries : [];
            const req = ['claim', 'tier', 'verdict', 'asOf', 'flip', 'source'];
            const invalid = entries.filter(function (e) { return req.some(function (k) { return !e || !e[k]; }); }).length;
            return resultText({
              name: d.name || u, url: u, dateModified: d.dateModified || null, license: d.license || null,
              protocol: 'Claim Ledger Protocol v0.1 — https://goldrush.agiscorecard.com/protocol',
              validation: { entryCount: entries.length, invalidEntries: invalid, note: invalid ? 'entries missing required fields are flagged, per protocol admission rules' : 'all entries carry the five required fields' },
              entries: entries.slice(0, 50),
            });
          }
          if (tool === 'get_invest_positions') {
            const d = await asset('/invest-data.json');
            return resultText(d);
          }
          if (tool === 'search_site') {
            const q = String(args.query || '').toLowerCase().trim();
            if (!q) return resultText({ results: [], note: 'empty query' }, 'invalid_input');
            const idx = await asset('/search-index.json');
            const toks = q.split(/[\s,，、]+/).filter(Boolean);
            const scored = idx.map(function (e) {
              const t = e.t.toLowerCase(), dd = (e.d || '').toLowerCase();
              let s = 0;
              if (t.indexOf(q) > -1) s += 8; if (dd.indexOf(q) > -1) s += 3;
              for (const w of toks) { if (t.indexOf(w) > -1) s += 3; else if (dd.indexOf(w) > -1) s += 1; }
              return [s, e];
            }).filter(function (x) { return x[0] > 0; });
            scored.sort(function (a, b) { return b[0] - a[0]; });
            return resultText({ results: scored.slice(0, 8).map(function (x) {
              return { title: x[1].t, description: x[1].d, url: x[1].u.startsWith('http') ? x[1].u : 'https://agiscorecard.com' + x[1].u };
            }) });
          }
          if (tool === 'search_agent_use_cases') {
            const ledger = await asset('/use-cases.json');
            return resultText(searchAgentUseCases(ledger, args || {}));
          }
        }
        return errorResponse(id, -32601, 'Method not found', protocol.modern ? 404 : 200);
      } catch {
        recordOutcome('unavailable');
        return errorResponse(id, -32603, 'Internal error', protocol.modern ? 500 : 200);
      }
    }

    // 需求趋势聚合(2026-08-08,趋势涌现管线):只出聚合计数,无 PII。
    // SunWatch worker 每日拉取,把网站需求趋势折进 TG 简报的行动项。
    // /api/pulse (2026-09-13, fleet "AI 时代的站点" flywheel read-side): 28-day human page
    // views and how many arrived from an AI assistant, by referrer host. Aggregate counts
    // only — no paths, no countries, no UA, no row-level data. Worker reads its own D1
    // binding, so the fleet heartbeat needs no token (the repo's tokens lack D1 read).
    // Same host list as tools/fleet/ai_referrals.py; cached an hour at the edge.
    if (url.pathname === '/api/pulse' && request.method === 'GET') {
      return aggregateCache(request, ctx, 'pulse', 7200, () => { ensureAgiEventIndexes(env.EVENTS, ctx); return pulseResponse(env, url); });
    }
    if (url.pathname === '/api/video-growth' && request.method === 'GET') {
      return aggregateCache(request, ctx, 'video-growth', 7200, () => videoGrowth(env));
    }
    if (url.pathname === '/api/mcp-usage' && request.method === 'GET') {
      return aggregateCache(request, ctx, 'mcp-usage', 7200, () => { ensureAgiEventIndexes(env.EVENTS, ctx); return mcpUsageResponse(env.EVENTS, mcpToolNames); });
    }
    if (url.pathname === '/api/thesis-growth' && request.method === 'GET') {
      return aggregateCache(request, ctx, 'thesis-growth', 7200, () => thesisGrowth(env));
    }

    // /api/crowd (2026-09-27): how readers answered the one question the site asks —
    // "when does AGI arrive?" — as five bucket counts. Shown only AFTER a reader answers
    // (showing the crowd first makes answers copy the crowd: Salganik/Dodds/Watts 2006).
    // Counts only, all-time, human rows; cached at the edge, so a page view
    // never touches D1 (idx_events_name keeps a miss at ~120 rows).
    if (url.pathname === '/api/crowd' && request.method === 'GET') {
      return aggregateCache(request, ctx, 'crowd', 7200, () => crowdResponse(env));
    }

    // /api/trends 同样有服务端缓存:SunWatch、autopilot、部署自检与外部调用方(09-26 一天 53 次)共用一份结果。
    if (url.pathname === '/api/trends') {
    const allow = { 'allow': 'GET, HEAD, OPTIONS', 'access-control-allow-origin': '*', 'cache-control': 'no-store' };
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: { ...allow, 'access-control-allow-methods': 'GET, HEAD, OPTIONS' } });
    if (request.method !== 'GET' && request.method !== 'HEAD') return new Response('method', { status: 405, headers: allow });
    const getRequest = request.method === 'HEAD' ? new Request(request, { method: 'GET' }) : request;
    const response = await aggregateCache(getRequest, ctx, 'trends', 1800, () => { ensureAgiEventIndexes(env.EVENTS, ctx); return trendsResponse(env); });
    return request.method === 'HEAD' ? new Response(null, response) : response;
  }

    // Owner alert feed — the "major information only" channel (owner request 2026-08-16:
    // 使用已接好的股票提醒 telegram 通道, 有重大信息给我指导提醒).
    //
    // This endpoint decides WHAT is major; the SunWatch worker (which holds the Telegram
    // credentials) decides when to send. Two disciplines borrowed from notifyBaskets in
    // that worker, because both failure modes have bitten this project before:
    //   1. First-run baseline — on an empty table every currently-true condition is
    //      recorded as already delivered and nothing is sent, so a fresh deploy cannot
    //      fire a burst of "news" about states that have been true for weeks.
    //   2. The alert key encodes the state that triggered it, so a condition that stays
    //      true is announced exactly once, never re-announced on the next poll.
    // Counts only — never an email address, so the feed can be read by another worker
    // without moving PII between them.
    // Public read-only view of the paradigm-experiment ledger (2026-08-23,
    // owner: ledger deep-optimization). Whitelisted columns only — size_note and
    // price_note may later hold personal figures and are never served. The public
    // page renders from this endpoint so page and ledger cannot drift apart.
    if (url.pathname === '/api/experiment' && request.method === 'GET') {
      return aggregateCache(request, ctx, 'experiment', 300, async () => {
        try {
          const rows = await env.EVENTS.prepare(
            "SELECT day, action, asset, thesis, falsifier, status FROM experiment_ledger " +
            "WHERE asset != '__design__' ORDER BY id").all();
          const nowIso = new Date().toISOString();
          return new Response(JSON.stringify({ ok: true, updated: nowIso.slice(0, 10), generated: nowIso, rows: rows.results || [] }), {
            headers: { 'content-type': 'application/json; charset=utf-8',
                       'access-control-allow-origin': '*',
                       'cache-control': 'public, max-age=300' }
          });
        } catch (e) { return jsonRes({ ok: false }, 500); }
      });
    }

    if (url.pathname === '/api/owner-alerts') {
      try {
        const want = (await env.EVENTS.prepare(
          "SELECT v FROM owner_identity WHERE k='alert_key'").first());
        const given = url.searchParams.get('k') || '';
        if (!want || !want.v || given !== want.v) return jsonRes({ ok: false, error: 'auth' }, 401);

        ensureAgiEventIndexes(env.EVENTS, ctx);
        const aggReq = new Request(url.origin + '/__internal/owner-alerts-agg', { method: 'GET' });
        const aggRes = await aggregateCache(aggReq, ctx, 'owner-alerts-agg', 1800, async () => {
          const [subs, mcp, fails, topics, readers, ai] = await Promise.all([
            env.EVENTS.prepare(
              "SELECT COUNT(*) n, SUM(status='stored') stored FROM subscribers").first(),
            env.EVENTS.prepare(
              "SELECT COUNT(*) n FROM events WHERE name IN ('site_search','mcp_tool_completed') AND location='mcp'").first(),
            env.EVENTS.prepare(
              "SELECT COUNT(*) n FROM events WHERE name='sub_fail' AND day > date('now','-2 days')").first(),
            env.EVENTS.prepare(
              "SELECT topic, COUNT(*) n FROM subscribers WHERE topic IS NOT NULL AND topic<>'' GROUP BY topic").all(),
            env.EVENTS.prepare(
              "SELECT COUNT(*) n FROM events WHERE name='page_view' AND day > date('now','-28 days')").first(),
            env.EVENTS.prepare(
              "SELECT SUM(CASE WHEN day > date('now','-7 days') THEN hits ELSE 0 END) cur," +
              " SUM(CASE WHEN day <= date('now','-7 days') THEN hits ELSE 0 END) prev" +
              " FROM pageviews WHERE ua_class='human' AND day > date('now','-14 days') AND (" +
              "ref_host LIKE '%chatgpt%' OR ref_host LIKE '%perplexity%' OR ref_host LIKE '%claude%'" +
              " OR ref_host LIKE '%copilot%' OR ref_host LIKE '%gemini%')").first(),
          ]);
          let aud = null;
          try {
            aud = await env.EVENTS.prepare(
              "SELECT COUNT(*) n FROM subscribers WHERE topic LIKE 'audit%'").first();
          } catch (e) { aud = null; }
          return new Response(JSON.stringify({
            ok: true,
            generated: new Date().toISOString(),
            subs,
            mcp,
            fails,
            topicsRows: topics.results || [],
            readers,
            ai,
            aud,
          }), { headers: { 'content-type': 'application/json; charset=utf-8' } });
        });
        const aggData = await aggRes.json();
        const { subs, mcp, fails, topicsRows, readers, ai, aud } = aggData;

        // Tracker score is read from the site's own published history, never recomputed
        // here — a second implementation of the weighting would drift from the first.
        let score = null, asOf = null;
        try {
          const r = await env.ASSETS.fetch(new Request(url.origin + '/index-history.json'));
          if (r.ok) {
            const h = await r.json();
            const arr = Array.isArray(h) ? h : (h.history || h.entries || []);
            const last = arr[arr.length - 1];
            if (last) { score = Number(last.score); asOf = last.date || last.asOf || null; }
          }
        } catch (e) {}

        const A = [];
        const owed = (topicsRows || []).map((t) => t.topic + '×' + t.n).join(', ');
        if (Number.isFinite(score)) {
          A.push({ k: 'tracker-' + score, sev: 'high',
            title: 'AGI-2027 追踪指数 = ' + score + (asOf ? '（截至 ' + asOf + '）' : ''),
            action: '有判定翻转。① 重跑 gen_index/gen_badges/gen_agi_exposure/widget；'
              + '② 欠通知的承诺订户：' + (owed || '无')
              + '；③ 无 beehiiv key，按 NO-API 模式出可直接粘贴的邮件稿。' });
        }
        const n = (subs && subs.n) || 0;
        [1, 10, 50, 100, 500].forEach((m) => {
          if (n >= m) A.push({ k: 'subs-' + m, sev: 'high', title: '订阅者达到 ' + m + ' 人（当前 ' + n + '，未同步 ' + ((subs && subs.stored) || 0) + '）',
            action: m >= 50 ? '导出 CSV 走 beehiiv Audience → Import；Boosts 需先过 Stripe 验证，此时值得做一次。'
              : m >= 10 ? '导出 CSV 走 beehiiv Audience → Import（导入不受验证闸门限制）。'
              : '第一个真实订户 —— 承诺从此刻起必须兑现。' });
        });
        if (mcp && mcp.n > 0) A.push({ k: 'mcp-first', sev: 'high', title: 'agent 首次调用 MCP（累计 ' + mcp.n + ' 次）',
          action: 'agent 分发已开张 —— Monetization Gateway waitlist 报名从"待办"升为"紧急"，x402 按次收费就等它。' });
        if (fails && fails.n > 0) A.push({ k: 'subfail-' + (fails.n >= 5 ? 'many' : 'few'), sev: 'high',
          title: '订阅提交失败 ' + fails.n + ' 次（近 48h）', action: '漏斗在漏 —— 优先于当日一切优化，先查 /api/sub。' });
        // Evidence Audits orders (2026-08-23): an inquiry is a revenue event with a
        // 48-hour reply promise on the page — alert per new count, count-encoded key.
        if (aud && aud.n > 0) A.push({ k: 'audit-inq-' + aud.n, sev: 'high',
          title: '证据审计询单累计 ' + aud.n + ' 单（页面承诺 48h 内回范围）',
          action: '让会话按 /audits 报价拟范围+账单草稿（USDT 地址走 SunWatch 现有轨道），你只需转发。首单即首笔已验证营收。' });
        const rd = (readers && readers.n) || 0;
        [500, 2000, 10000].forEach((m) => {
          if (rd >= m) A.push({ k: 'readers-' + m, sev: 'med', title: '真人读者（JS 确认）28 天达 ' + rd,
            action: '流量上台阶。按 CLAUDE.md 复制当前胜出的订阅位文案到下一个页面。' });
        });
        if (ai && ai.cur >= 10 && ai.cur >= 2 * Math.max(1, ai.prev || 0))
          A.push({ k: 'airef-' + ai.cur, sev: 'med', title: 'AI 引擎引荐周环比翻倍：' + (ai.prev || 0) + ' → ' + ai.cur,
            action: 'GEO 正在回报 —— 保持每日 freshness 循环，别改动正在被引用的页面。' });

        // Session-queued majors (table owner_alert_queue): sessions hold judgment the
        // live-state rules above can't see (e.g. a shipped milestone with an owner
        // action attached); this endpoint only relays. Same dedup/ack ledger applies,
        // so a queued k is announced exactly once, delivery-retried until acked.
        try {
          const q = await env.EVENTS.prepare(
            'SELECT k, sev, title, action FROM owner_alert_queue').all();
          for (const r of (q.results || [])) {
            A.push({ k: r.k, sev: r.sev || 'med', title: r.title, action: r.action || '' });
          }
        } catch (e) { /* queue table absent = feature unused */ }

        // Pending means "not yet DELIVERED", not "not yet seen" — an alert the caller
        // fetched but failed to send must keep coming back until it acks, otherwise a
        // single failed Telegram call would silently swallow the news forever.
        const any = (await env.EVENTS.prepare('SELECT COUNT(*) n FROM owner_alerts').first()).n;
        const done = new Set(((await env.EVENTS.prepare(
          'SELECT k FROM owner_alerts WHERE delivered_at IS NOT NULL').all()).results || [])
          .map((r) => r.k));
        const baseline = any === 0;
        const fresh = A.filter((a) => !done.has(a.k));
        const ack = baseline || url.searchParams.get('ack') === '1';
        for (const a of fresh) {
          await env.EVENTS.prepare(
            'INSERT OR IGNORE INTO owner_alerts (k, sev, title) VALUES (?,?,?)'
          ).bind(a.k, a.sev, a.title).run();
          if (ack) {
            await env.EVENTS.prepare(
              'UPDATE owner_alerts SET delivered_at=? WHERE k=? AND delivered_at IS NULL'
            ).bind(new Date().toISOString(), a.k).run();
          }
        }
        return jsonRes({ ok: true, baseline,
          alerts: baseline ? [] : fresh,
          state: { subscribers: n, stored: (subs && subs.stored) || 0, score: score,
                   readers28d: rd, mcpCalls: (mcp && mcp.n) || 0 } });
      } catch (e) {
        return jsonRes({ ok: false, error: 'db' }, 500);
      }
    }

    if (url.pathname === '/api/e') {
      if (request.method === 'OPTIONS') {
        return new Response(null, { headers: Object.assign({
          'access-control-allow-methods': 'POST',
          'access-control-allow-headers': 'content-type',
        }, CORS) });
      }
      if (request.method !== 'POST') return new Response('method', { status: 405 });

      let body;
      try { body = await request.json(); } catch (e) { return new Response('bad json', { status: 400 }); }

      // Keep QA out before the UA audit and event write; client suppression also covers GPC/DNT.
      const qaQuery = new URLSearchParams(String(body.u || ''));
      if (qaQuery.get('ci') === '1' || qaQuery.get('__qa') === '1' || qaQuery.get('__probe') === '1' || qaQuery.get('utm_source') === 'verify' ||
          request.headers.get('dnt') === '1' || request.headers.get('sec-gpc') === '1') {
        return new Response(null, {status:204,headers:CORS});
      }
      const name = clean(body.n, 40);
      if (name && name.startsWith('thesis_')) {
        if (['__ci','__qa','__probe','ci','qa'].some(k=>qaQuery.has(k))) return new Response(null,{status:204,headers:CORS});
        body=cleanThesisEvent(body);
        if (!body) return new Response(null,{status:204,headers:CORS});
      }
      if (name === 'mcp_catalog_search' || name === 'mcp_catalog_open') {
        const locale = body.p === '/agents/' ? 'en' : body.p === '/zh/agents/' ? 'zh' : '';
        const labels = name === 'mcp_catalog_search' ? ['search'] : ['docs', 'source'];
        if (!locale || body.l !== 'mcp_catalog_' + locale || !labels.includes(body.b) ||
            ['__ci', '__qa', '__probe', 'ci', 'qa'].some(key => qaQuery.has(key))) {
          return new Response(null, {status: 204, headers: CORS});
        }
        body = {n: name, p: body.p, l: body.l, b: body.b, g: locale};
      }
      // The assessment accepts fixed action labels only; no grades or free text.
      if (['focus_entry','task_start','task_complete','result_copy','evidence_action','share_arrival'].includes(name) &&
          !validFocusEvent(name, body.l, body.b)) return new Response(null, {status:204,headers:CORS});
      // UA 审计的第二维(2026-08-11):page_view 走到这里意味着 JS 真的跑了。
      // 用同一个 UA 前缀记一行 ua_class='js',即可与服务端记录的 human/bot 对账——
      // 服务端 human 数高、js 数近零的 UA 就是伪装成浏览器的爬虫,证据确凿才动正则。
      if (name === 'page_view') {
        const jsUa = request.headers.get('user-agent') || '';
        ctx.waitUntil(env.EVENTS.prepare(
          'INSERT INTO ua_audit (day, ua_prefix, ua_class, hits) VALUES (?,?,?,1)' +
          ' ON CONFLICT(day, ua_prefix, ua_class) DO UPDATE SET hits = hits + 1'
        ).bind(new Date().toISOString().slice(0, 10), jsUa.slice(0, 48) || '(none)', 'js')
          .run().catch(function () {}));
      }
      // Unknown names are dropped rather than stored: it keeps the table honest and
      // stops the endpoint being usable as write-anything storage.
      if (!name || !ALLOWED_EVENTS.has(name)) return new Response(null, { status: 204, headers: CORS });

      try {
        const now = Date.now();
        // Campaign tags belong to the PAGE the visitor is on, not to this POST.
        let pageQuery = new URLSearchParams();
        try { pageQuery = new URLSearchParams(String(body.u || '')); } catch (e) {}
        const [src, med, camp] = utmFrom(pageQuery);

        // Internal-navigation instrument (2026-08-31). The beacon has always sent the
        // full referrer, but it was reduced to a host before storage, so "which page
        // sent this reader to that page" was unanswerable — and a real reader clicking
        // an internal link looked identical to a crawler walking the nav. For
        // page_view only, and ONLY when the referrer is same-origin, the referrer's
        // PATH is kept in the otherwise-unused label column. Cross-origin referrers
        // keep host-only treatment exactly as before: we never store a stranger's URL.
        let label = cleanText(body.b, LABEL_MAX);
        if (name === 'page_view' && !label) {
          try {
            const r = new URL(String(body.r || ''), url.origin);
            if (r.hostname === url.hostname) label = clean('from:' + r.pathname, LABEL_MAX);
          } catch (e) { /* no referrer, or unparseable — leave label null */ }
        }
        const stmt = env.EVENTS.prepare(
          'INSERT INTO events (ts, day, name, location, label, path, ref_host, country, lang, ua_class,' +
          ' utm_source, utm_medium, utm_campaign) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)'
        ).bind(
          now, new Date(now).toISOString().slice(0, 10), name,
          clean(body.l, 48), label, clean(body.p, 120),
          refHost(body.r), (request.headers.get('cf-ipcountry') || '').slice(0, 2) || null,
          clean(body.g, 12), uaClass(request.headers.get('user-agent')),
          src, med, camp
        );
        ctx.waitUntil(stmt.run().catch(function () {}));
      } catch (e) { /* a broken binding must not surface as an error on the page */ }

      return new Response(null, { status: 204, headers: CORS });
    }

    // On-site subscribe. Until now every one of the 203 subscribe CTAs was an outbound
    // link to beehiiv.com — the reader had to leave the site and fill in a third-party
    // form, and across 29 JS-confirmed pageviews not one click was recorded. Capturing
    // on the same origin removes that hop entirely.
    //
    // The address is stored here FIRST and forwarded to beehiiv second, deliberately:
    // if the forward fails, or no API key is configured yet, the address is still ours
    // rather than lost. Nothing about this endpoint depends on owner setup to work.
    // Backfill for addresses captured before the beehiiv keys existed. The submit-time
    // sync only fires for NEW signups, so rows stored while the keys were missing would
    // sit at status='stored' forever (the first real subscriber, 2026-08-14, is exactly
    // that row). Anyone may call this; it is idempotent, does nothing until the keys are
    // configured, caps at 20 rows per call, and returns counts only — never addresses.
    if (url.pathname === '/api/sync-pending') {
      if (!(env.BEEHIIV_API_KEY && env.BEEHIIV_PUBLICATION_ID)) {
        return jsonRes({ ok: false, note: 'beehiiv keys not configured yet' });
      }
      let rows;
      try {
        rows = (await env.EVENTS.prepare(
          "SELECT email, utm_source, utm_medium, location FROM subscribers WHERE status='stored' LIMIT 20"
        ).all()).results || [];
      } catch (e) { return jsonRes({ ok: false, error: 'db' }, 500); }
      let synced = 0, failed = 0;
      for (const row of rows) {
        try {
          const r = await fetch(
            `https://api.beehiiv.com/v2/publications/${env.BEEHIIV_PUBLICATION_ID}/subscriptions`,
            { method: 'POST',
              headers: { 'content-type': 'application/json',
                         authorization: `Bearer ${env.BEEHIIV_API_KEY}` },
              body: JSON.stringify({
                email: row.email,
                reactivate_existing: false,
                send_welcome_email: true,
                utm_source: row.utm_source || 'agiscorecard',
                utm_medium: row.utm_medium || row.location || 'onsite',
              }) });
          await env.EVENTS.prepare(
            'UPDATE subscribers SET status=?, synced_ts=?, sync_note=? WHERE email=?'
          ).bind(r.ok ? 'synced' : 'sync_failed', Date.now(), 'backfill http ' + r.status, row.email).run();
          r.ok ? synced++ : failed++;
        } catch (e) { failed++; }
      }
      let remaining = 0;
      try {
        remaining = (await env.EVENTS.prepare(
          "SELECT COUNT(*) n FROM subscribers WHERE status='stored'"
        ).first()).n;
      } catch (e) {}
      return jsonRes({ ok: true, synced, failed, remaining });
    }

    if (url.pathname === '/api/sub/confirm' && (request.method === 'GET' || request.method === 'POST')) {
      return handleConfirmOrUnsub(request, env, 'confirm');
    }
    if (url.pathname === '/api/unsub' && (request.method === 'GET' || request.method === 'POST')) {
      return handleConfirmOrUnsub(request, env, 'unsub');
    }
    if (url.pathname === '/api/resend/webhook') {
      return handleResendWebhook(request, env);
    }
    if (url.pathname === '/api/usecases/submit') {
      return handleUseCaseSubmit(request, env, corsFor(request));
    }
    if (url.pathname === '/api/creem/checkout') {
      return handleCreemCheckout(request, env);
    }
    if (url.pathname === '/api/creem/webhook') {
      return handleCreemWebhook(request, env);
    }
    if (url.pathname === '/api/internal/confirmed-subscribers') {
      return handleInternalConfirmedSubscribers(request, env);
    }
    if (url.pathname === '/api/internal/pending-usecases') {
      return handleInternalPendingUseCases(request, env);
    }

    if (url.pathname === '/api/sub') {
      const subCors = corsFor(request);
      if (request.method === 'OPTIONS') {
        return new Response(null, { headers: Object.assign({
          'access-control-allow-methods': 'POST',
          'access-control-allow-headers': 'content-type',
        }, subCors) });
      }
      if (request.method !== 'POST') return new Response('method', { status: 405 });

      let body;
      try { body = await request.json(); } catch (e) { return jsonRes({ ok: false, error: 'bad_request' }, 400, subCors); }

      const rawEntry = String(body.e || '').trim();
      const splitEntry = /^([^\s@]+@[^\s@.]+\.[^\s@]{2,})\s+([\s\S]+)$/.exec(rawEntry);
      const email = (splitEntry ? splitEntry[1] : rawEntry).toLowerCase().slice(0, 120);
      const scopeNote = cleanText(String(body.n || (splitEntry ? splitEntry[2] : '') || ''), 120);
      if (!/^[^\s@]+@[^\s@.]+\.[^\s@]{2,}$/.test(email)) {
        return jsonRes({ ok: false, error: 'invalid_email' }, 400, subCors);
      }

      const now = Date.now();
      let params = new URLSearchParams();
      try { params = new URLSearchParams(String(body.u || '')); } catch (e) {}
      const [src, med, camp] = utmFrom(params);
      const lang = clean(body.g, 12) || 'en';

      // Respect hard bounces & spam complaints: never re-mail suppressed addresses.
      let suppressed = false;
      let existingStatus = '';
      if (env.EVENTS) {
        try {
          const prev = await env.EVENTS.prepare('SELECT status FROM subscribers WHERE email=?').bind(email).first();
          existingStatus = String(prev?.status || '');
          if (existingStatus === 'bounced' || existingStatus === 'complained') suppressed = true;
        } catch (e) {}
      }
      if (suppressed) {
        return jsonRes({ ok: true, synced: false, welcome_sent: false, suppressed: true }, 200, subCors);
      }

      let stored = false;
      if (env.EVENTS) {
        try {
          await env.EVENTS.prepare(
            'INSERT INTO subscribers (email, created_ts, day, location, topic, path, lang, country,' +
            ' utm_source, utm_medium, utm_campaign, ref_host, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)' +
            " ON CONFLICT(email) DO UPDATE SET topic = COALESCE(subscribers.topic, excluded.topic), lang = COALESCE(excluded.lang, subscribers.lang), status = CASE WHEN subscribers.status IN ('confirmed','bounced','complained') THEN subscribers.status ELSE 'pending_confirm' END"
          ).bind(
            email, now, new Date(now).toISOString().slice(0, 10),
            clean(body.l, 48), clean(body.t, 48), clean(body.p, 120), lang,
            (request.headers.get('cf-ipcountry') || '').slice(0, 2) || null,
            src, med, camp, refHost(body.r), 'pending_confirm'
          ).run();
          stored = true;
          if (scopeNote && ctx && typeof ctx.waitUntil === 'function') {
            ctx.waitUntil(env.EVENTS.prepare(
              'UPDATE subscribers SET sync_note=? WHERE email=?'
            ).bind('scope: ' + scopeNote, email).run().catch(function () {}));
          }
        } catch (e) { /* fall through — a storage failure must not swallow the signup */ }
      }

      // Send double-opt-in welcome email (+ 5 starter prompts) via Resend (mail.agiscorecard.com).
      let synced = false;
      let welcomeSent = false;
      if (env.RESEND_API_KEY) {
        const welcome = await sendWelcomeDigestEmail(env, email, lang);
        welcomeSent = Boolean(welcome.sent);
        synced = welcomeSent;
        const note = (welcomeSent ? 'resend_welcome_sent' : String(welcome.reason || 'resend_err')) + (scopeNote ? ' | scope: ' + scopeNote : '');
        if (env.EVENTS) {
          const upd = env.EVENTS.prepare('UPDATE subscribers SET synced_ts=?, sync_note=? WHERE email=?')
            .bind(Date.now(), note.slice(0, 160), email).run().catch(function () {});
          if (ctx && typeof ctx.waitUntil === 'function') ctx.waitUntil(upd);
          else await upd;
        }
      }

      return jsonRes({ ok: stored || synced, synced, welcome_sent: welcomeSent }, 200, subCors);
    }

    // Everything else is the static site. Serving must never depend on analytics
    // working, so the measurement call below is wrapped: an unbound EVENTS binding
    // would otherwise take the whole site down on the very first request.
    const assetRequest = new Request(request);
    if(isJarvisPage(url.pathname))for(const name of ['if-none-match','if-modified-since'])assetRequest.headers.delete(name);
    const res = await env.ASSETS.fetch(assetRequest);
    // Internal consent-created GA4 frame is an asset, not another visitor/page.
    // It must receive neither a D1 pageview nor the legacy event/form injectors.
    if (url.pathname.startsWith('/analytics-assets/')) return isAnalyticsPath(url.pathname) ? protectAnalyticsResponse(res,request.method) : res;
    const type = res.headers.get('content-type') || '';
    if (!type.includes('text/html')) {
      // Markdown mirrors (gen_agent_surfaces.py) are an agent-fetch surface: count
      // them server-side so the 60-day adoption line has real numbers, and mark them
      // noindex — the HTML page stays the canonical and the citation surface. Both
      // steps are wrapped so they can never break serving.
      // 2026-09-26: the consensus JSON, the board snapshot and the OpenTimestamps proofs are the surfaces two
      // judgment lines read (agi-consensus-mcp-1124 / agi-ots-verified-1124); without a row here their readings
      // would be 0 by construction. Same aggregate pageviews table, UA-classified; CI requests carry ?ci=1.
      // 2026-09-27: /calibration's verify button fetches the manifest, every proof and both JSON files in
      // one click (?utm_source=verify). Counting those would let a single click, the owner's or a QA
      // session's included, satisfy both lines above — a hash check is not someone reading the consensus
      // number or fetching a proof by hand. The run is recorded once, as the verify_run event.
      if (request.method === 'GET' && (res.status === 200 || res.status === 304) &&
          (url.pathname === '/agi-consensus.json' || url.pathname === '/market-board.json' || url.pathname.startsWith('/ots/')) &&
          url.searchParams.get('ci') !== '1' && url.searchParams.get('utm_source') !== 'verify') {
        try { recordView(env, ctx, request, url); } catch (e) {}
      }
      if (request.method === 'GET' && (res.status === 200 || res.status === 304) && url.pathname.endsWith('.md')) {
        try { recordView(env, ctx, request, url); } catch (e) {}
        try {
          const h = new Headers(res.headers);
          h.set('x-robots-tag', 'noindex');
          const target = markdownCanonical(url.pathname);
          if (target) h.set('link', '<https://agiscorecard.com' + target + '>; rel="canonical"');
          return new Response(res.body, { status: res.status, headers: h });
        } catch (e) {}
      }
      // Share cards and badges are immutable per deploy and hot-linked from other
      // sites: give them a week of edge/browser cache instead of the assets default.
      // Wrapped like everything else here — a header failure must never break serving.
      // OpenTimestamps proofs (2026-09-27): the extension maps to an OpenDocument spreadsheet template in
      // the default type table, so a reader clicking a proof link was offered a "spreadsheet". It is a
      // binary proof file: serve it as one, with a download name, never cached for long (upgrades replace it).
      if (res.status === 200 && url.pathname.startsWith('/ots/') && url.pathname.endsWith('.ots')) {
        try {
          const h = new Headers(res.headers);
          h.set('content-type', 'application/octet-stream');
          h.set('content-disposition', 'attachment; filename="' + url.pathname.split('/').pop().replace(/[^A-Za-z0-9._-]/g, '') + '"');
          return new Response(res.body, { status: res.status, headers: h });
        } catch (e) {}
      }
      if (res.status === 200 && /^\/(share|badge)\//.test(url.pathname)) {
        try {
          const h = new Headers(res.headers);
          h.set('cache-control', 'public, max-age=604800');
          return new Response(res.body, { status: res.status, headers: h });
        } catch (e) {}
      }
      if (res.status === 200 && (url.pathname.startsWith('/use-cases-assets/') || url.pathname === '/use-cases.json' || url.pathname === '/use-cases-feed.xml')) {
        try {
          const h = new Headers(res.headers);
          h.set('cache-control', url.pathname.startsWith('/use-cases-assets/') ? 'public, max-age=86400' : 'public, max-age=3600');
          return new Response(res.body, { status: res.status, headers: h });
        } catch (e) {}
      }
      return res;
    }

    // Analytics Shield (2026-12-04): explicit probes (verify-live, deploy checks)
    // never write a D1 pageview. Automation and datacenter visits keep the
    // unchanged first-party UA classifier; only GA4 eligibility changes for them.
    const shield = shieldReason(request);
    if (request.method === 'GET' && (res.status === 200 || res.status === 304) && shield !== 'probe') {
      try { recordView(env, ctx, request, url); } catch (e) {}
    }

    // Injected at the edge, so none of the 182 page files carry either script.
    // The slide-in is appended ONLY on the allowlisted top-cited pages — a bad path
    // just means "no panel", and the append is a constant string, so this branch can
    // never take a page down.
    let extra = '';
    try { extra = slideinFor(url.pathname); } catch (e) {}
    const nonce = isJarvisPage(url.pathname) ? crypto.randomUUID().replaceAll('-','') : null;
    // The GA4 loader stays in the HTML (verify-live proves the tag) but shielded
    // requests mark it so consent.mjs never starts Google collection.
    // First-party D1 measurement keeps its own server-side bot classifier; the
    // shield only marks the GA4 loader (and skips probe page views above).
    const inject = (BEACON + SUBFORM + extra).replace(/<script>/g,nonce?'<script nonce="'+nonce+'">':'<script>');
    const rewriter = new HTMLRewriter()
      .on('body', { element: function (el) { el.append(inject, { html: true }); } });
    // These scripts come from trusted static assets; private/model text is never HTML.
    if(nonce)rewriter.on('script',{element(el){el.setAttribute('nonce',nonce);}});
    markLoader(rewriter, shield);
    let page = rewriter.transform(res);
    if (shield) {
      const h = new Headers(page.headers); h.set(SHIELD_HEADER, shield);
      page = new Response(page.body, {status: page.status, statusText: page.statusText, headers: h});
    }
    return nonce ? secureJarvisPage(page,nonce) : page;
  },
};

// Which pages get the edge-injected subscribe slide-in (backlog `slidein-coverage`,
// owner 2026-08-06: "下拉到最下面弹窗才出来"). The homepage carries its own inline
// copy of this panel in index.html; these four are the top AI-cited pages (Bing AI
// Performance 2026-08: /situational-awareness-summary alone holds 42% of citations)
// and the JS-confirmed #1 landing page — until now they had no active hook at all.
// Deliberately a small allowlist, not "all deep pages": search/AI-referred readers
// are popup-sensitive, and a sibling site measured 38 dismissals per 73 popup views.
// Grow this list only on evidence (slidein_show → sub_open conversion holding up).
const SLIDEIN_PATHS = new Set([
  '/situational-awareness-summary',
  '/what-is-agi',
  '/when-will-agi-arrive',
  '/ai-orders-of-magnitude-explained',
]);
const slideinFor = (pathname) => {
  const p = String(pathname || '').replace(/\.html$/, '').replace(/\/+$/, '') || '/';
  return SLIDEIN_PATHS.has(p) ? SLIDEIN : '';
};

// Mirrors the site's gtag('event', ...) calls to /api/e. It WRAPS the existing gtag
// rather than replacing it — the original is captured as `prev` and still called, so
// GA4 receives every event exactly as before. Injecting at the edge means none of the
// 180+ page files had to change.
//
// Fire-and-forget: a failure here must never affect the page, so every call is
// wrapped and errors are swallowed. Pageviews do not depend on this script at all.
const BEACON = '<script>(function(){' +
  'var send=function(n,p){try{' +
    'var q=new URLSearchParams(location.search);if(q.get("ci")==="1"||q.get("__probe")==="1"||q.get("utm_source")==="verify"||navigator.doNotTrack==="1"||navigator.globalPrivacyControl===true)return;' +
    'var d=JSON.stringify({n:n,l:(p&&p.location)||null,b:(p&&p.label)||null,' +
      'p:location.pathname,u:location.search,r:document.referrer||null,g:navigator.language||null});' +
    "if(navigator.sendBeacon){navigator.sendBeacon('/api/e',new Blob([d],{type:'application/json'}));}" +
    "else{fetch('/api/e',{method:'POST',body:d,keepalive:true}).catch(function(){});}" +
  '}catch(e){}};' +
  'var prev=window.gtag;' +
  'window.gtag=function(){try{' +
    "if(arguments[0]==='event'){send(arguments[1],arguments[2]);}" +
  '}catch(e){}' +
  "if(typeof prev==='function'){try{return prev.apply(this,arguments);}catch(e){}}" +
  'window.dataLayer=window.dataLayer||[];window.dataLayer.push(arguments);};' +
  // One JS-confirmed pageview per load. This is NOT double counting: `pageviews` is
  // the edge tally (everything that reached the site, including agents), while
  // events.page_view only fires where JavaScript actually ran — so a real browser was
  // there. Keeping both, and reporting the ratio, is the only defensible way to say
  // how many readers the site has. It was briefly removed on 2026-08-05 to avoid a
  // perceived overlap; that left the human/bot split resting on a UA guess alone.
  "send('page_view',null);" +
  // Human-verified funnel mirror: consent.mjs dispatches fleet:funnel with a fixed
  // canonical name and a fixed tool/target id only after a trusted interaction.
  "window.addEventListener('fleet:funnel',function(e){try{var d=e.detail||{};send(d.name,{location:d.tool,label:'human_verified'});}catch(x){}});" +
'})();</script>';

// Turns every outbound beehiiv link into an on-site form, in place.
//
// Why at the edge rather than in the pages: there are 203 of these CTAs across 182
// files in several different themes. Editing them all would be a huge diff with a
// large blast radius, and it would have to be repeated for every page added later.
//
// Progressive enhancement, strictly: the anchor keeps its real href and its existing
// inline gtag call, which still fires first and preserves subscribe_click attribution.
// If this script does not load, or the request fails, the click does exactly what it
// did before and opens beehiiv. The form can only add a path, never remove one.
//
// Styling is theme-agnostic on purpose — it inherits currentColor and uses translucent
// borders, because the same markup lands on the dark English pages and on the light
// Swiss-palette Chinese ones.
const SUBFORM = '<script>(function(){' +
  'var SEL="a[href*=\'beehiiv.com/subscribe\']";' +
  'function ev(n,l,t){try{if(window.gtag)gtag("event",n,{location:l||"unknown",label:t||undefined});}catch(e){}}' +
  // "Subscribe" is a label, not a reason. What this site can promise that nobody else
  // can is a CONDITIONAL alert on one auditable claim — the reader has just finished
  // reading its pre-registered flip condition, so "only when this one changes" is a
  // real, low-frequency offer rather than another newsletter. Keyed by CTA location so
  // the promise matches where the reader is standing.
  // Language follows the page, not the site default. The form lands on 34 Chinese
  // pages and eight other language directories; shipping an English-only form to a
  // Chinese reader on a light Swiss-palette page was a defect introduced with the form
  // itself on 2026-08-06.
  'var ZH=/^zh$|^zh-/i.test((document.documentElement.lang||""))||/^\\/(zh|cn)(\\/|$)/.test(location.pathname);' +
  // The archetype is knowable from the URL on both entry paths (?pick= and
  // /agi-type/<slug>), so the result page can name what the reader just chose instead
  // of falling back to a generic newsletter pitch. On 2026-08-06 a real session walked
  // LessWrong -> homepage -> fund collapse -> opinion hook -> /agi-test and stopped
  // there; that terminus was getting the generic copy.
  'var TYPE={"accelerationist":["2025\\u201326","2025\\u201326\\u5e74"],"true-believer":["2027","2027 \\u5e74"],' +
    '"realist":["2028\\u201330","2028\\u201330 \\u5e74"],"skeptic":["the 2030s","2030 \\u5e74\\u4ee3"],' +
    '"contrarian":["2040+ or never","2040 \\u5e74\\u540e\\u6216\\u6c38\\u4e0d"]};' +
  'function pickedType(){try{' +
    'var m=/[?&]pick=([a-z-]+)/.exec(location.search);if(m&&TYPE[m[1]])return TYPE[m[1]];' +
    'var q=/\\/agi-type\\/([a-z-]+)/.exec(location.pathname);if(q&&TYPE[q[1]])return TYPE[q[1]];' +
  '}catch(e){}return null;}' +
  'var PRED={"knowledge-work":"models outpacing graduates","compute-scaling":"compute scaling at trend",' +
    '"capex":"the AI capex wave","open-source-fades":"open source fading","agi-2027":"AGI by 2027",' +
    '"the-project":"a US government AGI project","intelligence-explosion":"an intelligence explosion",' +
    '"superintelligence":"superintelligence"};' +
  'var PREDZH={"knowledge-work":"\u6a21\u578b\u80dc\u8fc7\u5927\u5b66\u6bd5\u4e1a\u751f",' +
    '"compute-scaling":"\u7b97\u529b\u6309\u8d8b\u52bf\u63a8\u8fdb","capex":"AI \u8d44\u672c\u5f00\u652f\u72c2\u6f6e",' +
    '"open-source-fades":"\u5f00\u6e90\u9000\u573a","agi-2027":"2027 \u5e74 AGI",' +
    '"the-project":"\u7f8e\u56fd\u653f\u5e9c AGI \u8ba1\u5212","intelligence-explosion":"\u667a\u80fd\u7206\u70b8",' +
    '"superintelligence":"\u8d85\u7ea7\u667a\u80fd"};' +
  'function hook(loc,topic){' +
    // The archetype terminus first: the reader has just been handed a personal answer,
    // which is a far better moment than a generic newsletter pitch.
    'var ty=pickedType();' +
    'if(ty&&/agi_test|agi_type/.test(loc))' +
      'return ZH?["\\u4f60\\u9009\\u4e86 "+ty[1]+"\\u3002\\u8bc1\\u636e\\u53d8\\u4e86\\u5c31\\u544a\\u8bc9\\u4f60",' +
        '"\\u51b3\\u5b9a\\u4f60\\u8fd9\\u4e2a\\u65e5\\u671f\\u662f\\u65e9\\u4e86\\u8fd8\\u662f\\u665a\\u4e86\\u7684\\uff0c\\u662f 8 \\u6761\\u53ef\\u8bc1\\u4f2a\\u7684\\u9884\\u6d4b\\u3002\\u5176\\u4e2d\\u4efb\\u4f55\\u4e00\\u6761\\u7ffb\\u8f6c\\u90a3\\u5929\\uff0c\\u6211\\u4eec\\u5199\\u4fe1\\u7ed9\\u4f60\\u3002"]' +
        ':["You picked "+ty[0]+". We will tell you if the evidence turns",' +
        '"Whether that date is early or late is decided by eight falsifiable predictions. The day any one of them flips, you hear from us."];' +
    'if(loc==="pred_flip"&&(ZH?PREDZH[topic]:PRED[topic]))' +
      'return ZH?["\\u8fd9\\u4e00\\u6761\\u7ffb\\u8f6c\\u65f6\\uff0c\\u53ea\\u53d1\\u4e00\\u5c01\\u4fe1",' +
        '"\\u4f60\\u521a\\u8bfb\\u5b8c\\u4ec0\\u4e48\\u4f1a\\u8ba9\\u6211\\u4eec\\u6539\\u53d8\\u5bf9<b>"+PREDZH[topic]+"</b>\\u7684\\u5224\\u65ad\\u3002\\u5b83\\u771f\\u7684\\u53d1\\u751f\\u90a3\\u5929\\u6211\\u4eec\\u5199\\u4fe1\\u7ed9\\u4f60\\uff0c\\u5176\\u4f59\\u65f6\\u5019\\u4e0d\\u5199\\u3002"]' +
        ':["One email, only if this verdict flips",' +
        '"You just read what would change our mind on <b>"+PRED[topic]+"</b>. We will write to you the day it happens \\u2014 and not otherwise."];' +
    'if(/audit/.test(loc))' +
      'return ZH?["\\u7559\\u90ae\\u7bb1\\uff0c48\\u5c0f\\u65f6\\u5185\\u56de\\u5ba1\\u8ba1\\u8303\\u56f4",' +
        '"\\u5728\\u90ae\\u7bb1\\u540e\\u9762\\u6ce8\\u660e\\u5ba1\\u8ba1\\u5bf9\\u8c61/\\u7ad9\\u70b9\\u3002\\u6211\\u4eec\\u56de\\u590d\\u7cbe\\u786e\\u8303\\u56f4\\u4e0e\\u8d26\\u5355\\uff08USDT \\u6216\\u53d1\\u7968\\uff09\\uff0c\\u786e\\u8ba4\\u8303\\u56f4\\u540e\\u624d\\u4ed8\\u6b3e\\u3002"]' +
        ':["Leave your email \\u2014 scope reply within 48h",' +
        '"Note the audit subject/site after your address. We reply with exact scope and an invoice (USDT or standard); you pay only after approving the scope."];' +
    'if(/exposure/.test(loc))' +
      'return ZH?["\\u7ec4\\u5408\\u91cd\\u65b0\\u8ba1\\u5206\\u90a3\\u5929\\u901a\\u77e5\\u6211",' +
        '"\\u4f60\\u7684\\u7ec4\\u5408\\u5c31\\u662f\\u4e00\\u6761\\u53ef\\u4ee5\\u5b58\\u4e0b\\u6765\\u7684\\u94fe\\u63a5\\u3002\\u5b83\\u80cc\\u540e\\u7684\\u5206\\u6570\\u53ea\\u5728\\u5224\\u5b9a\\u771f\\u7684\\u53d8\\u5316\\u65f6\\u624d\\u52a8\\u3002"]' +
        ':["Tell me when my basket re-scores",' +
        '"Your basket is a link you can keep. The score behind it only moves when a verdict actually moves \\u2014 that is the day you hear from us."];' +
    'if(/index|progress/.test(loc))' +
      'return ZH?["\\u5206\\u6570\\u53d8\\u52a8\\u65f6\\u901a\\u77e5\\u6211",' +
        '"0\\u2013100 \\u7684\\u8ffd\\u8e2a\\u6307\\u6570\\u53ea\\u5728 8 \\u6761\\u5224\\u5b9a\\u4e4b\\u4e00\\u53d1\\u751f\\u53d8\\u5316\\u65f6\\u624d\\u52a8\\u3002\\u6ca1\\u6709\\u53d8\\u5316\\u5c31\\u6ca1\\u6709\\u90ae\\u4ef6\\u3002"]' +
        ':["Tell me when the score moves",' +
        '"The 0\\u2013100 Thesis Tracker changes only when one of the eight verdicts changes. No verdict, no email."];' +
    'if(/invest|q2_13f/.test(loc))' +
      'return ZH?["\\u6301\\u4ed3\\u9875\\u53d8\\u52a8\\u5f53\\u5929\\u544a\\u8bc9\\u6211",' +
        '"\\u53ea\\u6709\\u9010\\u884c\\u8bfb\\u8fc7 13F \\u539f\\u6587\\u540e\\uff0c\\u672c\\u9875\\u7684\\u6301\\u4ed3\\u624d\\u4f1a\\u53d8\\uff1b\\u5b9a\\u6027\\u8868\\u6001\\u4ece\\u4e0d\\u5145\\u5f53\\u4ed3\\u4f4d\\u3002\\u5b83\\u771f\\u53d8\\u7684\\u90a3\\u5929\\uff0c\\u4f60\\u6536\\u5230\\u4fe1\\u3002"]' +
        ':["Tell me the day the holdings page changes",' +
        '"Holdings here move only after a filing has been read line by line \\u2014 qualitative commentary never becomes a position. The day this page changes, you hear from us."];' +
    'return ZH?["\\u5224\\u5b9a\\u7ffb\\u8f6c\\u65f6\\u901a\\u77e5\\u6211",' +
      '"8 \\u6761\\u5df2\\u5224\\u5b9a\\u7684\\u9884\\u6d4b\\uff0c\\u6bcf\\u4e00\\u6761\\u90fd\\u6709\\u9884\\u5148\\u767b\\u8bb0\\u7684\\u7ffb\\u8f6c\\u6761\\u4ef6\\u3002\\u771f\\u7684\\u7ffb\\u4e86\\uff0c\\u4f60\\u4f1a\\u6536\\u5230\\u4fe1\\u3002"]' +
      ':["Get told when a verdict flips",' +
      '"Eight graded predictions, each with a pre-registered condition to flip. You hear from us when one actually does."];' +
  '}' +
  'function box(a){' +
    'var loc="unknown",topic=null;' +
    'try{var oc=a.getAttribute("onclick")||"";' +
      'var m=/location:\'([^\']+)\'/.exec(oc);if(m)loc=m[1];' +
      'var t=/label:\'([^\']+)\'/.exec(oc);if(t)topic=t[1];}catch(e){}' +
    'if(!topic){try{var pa=a.closest("[data-topic]");if(pa)topic=pa.getAttribute("data-topic");}catch(e){}}' +
    'var isAudit=/audit/.test(loc)||/^audit/.test(topic||"");' +
    'var h=hook(loc,topic);' +
    'var w=document.createElement("div");' +
    'w.setAttribute("data-subform","1");' +
    'w.style.cssText="margin:10px 0 0;display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:14px";' +
    'var hd=document.createElement("div");' +
    'hd.style.cssText="flex:1 1 100%;font-weight:700;font-size:15px";hd.textContent=h[0];' +
    'var sb=document.createElement("div");' +
    'sb.style.cssText="flex:1 1 100%;font-size:13px;opacity:.78;margin:-2px 0 2px";sb.innerHTML=h[1];' +
    'w.appendChild(hd);w.appendChild(sb);' +
    'var i=document.createElement("input");' +
    'i.type=isAudit?"text":"email";i.inputMode="email";i.required=true;i.autocomplete="email";i.placeholder=ZH?"\\u4f60\\u7684\\u90ae\\u7bb1":"you@example.com";' +
    'i.setAttribute("aria-label","Email address");' +
    'i.style.cssText="flex:1 1 200px;min-width:0;padding:9px 12px;border-radius:8px;border:1px solid currentColor;' +
      'background:transparent;color:inherit;font:inherit;font-size:14px;opacity:.95";' +
    'var nIn=null;' +
    'if(isAudit){' +
      'nIn=document.createElement("input");nIn.type="text";nIn.maxLength=120;' +
      'nIn.placeholder=ZH?"\\u5ba1\\u8ba1\\u5bf9\\u8c61\\u6216\\u7ad9\\u70b9\\u7f51\\u5740\\uff08\\u53ef\\u9009\\uff09":"Subject or site URL (optional)";' +
      'nIn.setAttribute("aria-label","Audit subject or site URL");' +
      'nIn.style.cssText="flex:1 1 220px;min-width:0;padding:9px 12px;border-radius:8px;border:1px solid currentColor;background:transparent;color:inherit;font:inherit;font-size:14px;opacity:.95";' +
    '}' +
    'var s=document.createElement("button");s.type="submit";s.textContent=isAudit?(ZH?"\\u63d0\\u4ea4\\u8be2\\u5355":"Request scope"):(ZH?"\\u8ba2\\u9605":"Subscribe");' +
    's.style.cssText="padding:9px 18px;border-radius:8px;border:0;background:#6350d9;color:#fff;' +
      'font:inherit;font-size:14px;font-weight:600;cursor:pointer";' +
    'var note=document.createElement("div");' +
    'note.style.cssText="flex:1 1 100%;font-size:11.5px;opacity:.7;margin-top:-2px";' +
    'note.textContent=ZH?"\\u53ea\\u8981\\u90ae\\u7bb1 \\u2014 \\u65e0\\u9700\\u6ce8\\u518c\\u3001\\u65e0\\u5bc6\\u7801\\uff0c\\u4efb\\u4e00\\u671f\\u90ae\\u4ef6\\u5747\\u53ef\\u9000\\u8ba2\\u3002":"Email only \\u2014 no account, no password. Unsubscribe from any issue.";' +
    'var f=document.createElement("form");f.style.cssText="display:contents";' +
    'f.appendChild(i);if(nIn)f.appendChild(nIn);f.appendChild(s);f.appendChild(note);w.appendChild(f);' +
    'f.onsubmit=function(e){' +
      'e.preventDefault();' +
      'if(!i.value)return;' +
      's.disabled=true;s.textContent="\\u2026";ev("sub_submit",loc,topic);' +
      'fetch("/api/sub",{method:"POST",headers:{"content-type":"application/json"},' +
        'body:JSON.stringify({e:i.value,n:nIn?nIn.value:null,l:loc,t:topic,p:location.pathname,u:location.search,' +
          'r:document.referrer||null,g:navigator.language||null})})' +
      '.then(function(r){return r.json();})' +
      '.then(function(d){' +
        'if(!d||!d.ok)throw 0;' +
        'ev("sub_ok",loc,topic);' +
        'var pm=ZH?PREDZH:PRED;var what=(loc==="pred_flip"&&pm[topic])?pm[topic]:null;' +
        'w.innerHTML=ZH' +
          '?(d.synced?("\\u2713 \\u5df2\\u767b\\u8bb0 \\u2014 \\u8bf7\\u67e5\\u6536\\u786e\\u8ba4\\u90ae\\u4ef6"+(what?"\\uff08<b>"+what+"</b>\\uff09":"")+"\\u3002")' +
            ':("\\u2713 \\u5df2\\u767b\\u8bb0"+(what?"\\uff1a<b>"+what+"</b> \\u7ffb\\u8f6c\\u65f6\\u901a\\u77e5\\u4f60":"")+"\\u3002"))' +
          ':(d.synced?("\\u2713 Done \\u2014 check your inbox to confirm"+(what?" your alert on <b>"+what+"</b>":"")+".")' +
            ':("\\u2713 Got it \\u2014 you are on the list"+(what?" for <b>"+what+"</b>":"")+"."));' +
        'w.style.cssText="margin:10px 0 0;font-size:14px;font-weight:600";' +
      '})' +
      '.catch(function(){' +
        // Never strand a reader who is trying to give us their address: hand them
        // straight to the original destination rather than showing an error.
        'ev("sub_fail",loc,topic);' +
        'try{window.open(a.href,"_blank","noopener");}catch(e){location.href=a.href;}' +
        's.disabled=false;s.textContent="Subscribe";' +
      '});' +
    '};' +
    'return {w:w,i:i,loc:loc,topic:topic};' +
  '}' +
  'document.addEventListener("click",function(e){' +
    'var a=e.target&&e.target.closest?e.target.closest(SEL):null;' +
    'if(!a)return;' +
    'if(a.getAttribute("data-subformed")){return;}' +
    'e.preventDefault();' +
    'a.setAttribute("data-subformed","1");' +
    'var b=box(a);' +
    'var host=a.parentNode;' +
    'if(a.nextSibling)host.insertBefore(b.w,a.nextSibling);else host.appendChild(b.w);' +
    'ev("sub_open",b.loc,b.topic);' +
    'try{b.i.focus({preventScroll:true});}catch(err){b.i.focus();}' +
  '});' +
'})();</script>';

// The homepage subscribe slide-in, extended to the four top-cited pages. Copy is the
// index.html panel's, verbatim — no new pitch, no new popup format, only coverage.
// Trigger = a reading signal, whichever comes first: scroll past 1.5 screens or 40%
// of the document, OR 20 seconds of VISIBLE dwell (paused while the tab is hidden —
// an idle background tab never triggers; a reader whose answer sits above the fold
// gives no scroll signal at all, which on answer-capsule GEO pages is the COMMON
// case). One show per session; dismissing quiets it for 7 days, shared with the
// homepage via the same localStorage key. slidein_show carries the trigger
// (scroll|timer) and the subscribe anchor's onclick location is written as
// slidein_scroll / slidein_timer at show time — SUBFORM parses that attribute, so
// sub_open inherits the split and the funnel can say which timing converts.
// The whole script is one try/catch: any failure means "no panel", never a broken page.
const SLIDEIN = '<script>(function(){try{' +
  'if(document.getElementById("sub-slidein"))return;' +
  'var v=null;try{v=localStorage.getItem("subDismissed");}catch(e){}' +
  'try{if(v==="1"){localStorage.setItem("subDismissed",String(Date.now()));return;}}catch(e){}' +
  'if(v&&v!=="1"&&Date.now()-parseInt(v,10)<604800000)return;' +
  'try{if(sessionStorage.getItem("slideinShown")==="1")return;}catch(e){}' +
  'function ev(n,p){try{if(window.gtag)gtag("event",n,p);}catch(e){}}' +
  'var el=document.createElement("div");' +
  'el.id="sub-slidein";el.setAttribute("role","complementary");el.setAttribute("aria-label","Subscribe");' +
  'el.style.cssText="position:fixed;right:16px;bottom:16px;max-width:330px;background:var(--bg2,#16151f);' +
    'border:1px solid rgba(124,106,245,.38);border-radius:14px;padding:16px 18px;' +
    'box-shadow:0 10px 34px rgba(0,0,0,.45);z-index:9999;display:none;transform:translateY(18px);' +
    'opacity:0;transition:transform .3s ease,opacity .3s ease";' +
  'var x=document.createElement("button");x.setAttribute("aria-label","Close");x.innerHTML="&times;";' +
  'x.style.cssText="position:absolute;top:6px;right:10px;background:none;border:0;' +
    'color:var(--muted,#a8a4c4);font-size:20px;cursor:pointer;line-height:1";' +
  'x.onclick=function(){' +
    'el.style.transform="translateY(18px)";el.style.opacity="0";' +
    'setTimeout(function(){el.style.display="none";},300);' +
    'try{localStorage.setItem("subDismissed",String(Date.now()));}catch(e){}' +
    'ev("slidein_dismiss");' +
  '};' +
  'var t=document.createElement("p");t.style.cssText="margin:0 0 4px;font-weight:700;font-size:15px";' +
  't.textContent="🎲 Which forecaster are you?";' +
  'var s=document.createElement("p");s.style.cssText="margin:0 0 12px;font-size:12.5px;color:var(--muted,#a8a4c4)";' +
  's.textContent="Bet on 12 bold futures in 60 seconds — AGI, Mars, fusion. Then subscribe to see if you’re right.";' +
  'var a=document.createElement("a");a.href="/future-bet";a.textContent="Play The Future Bet →";' +
  'a.setAttribute("onclick","gtag(\'event\',\'agi_test_click\',{location:\'slidein\'});");' +
  'a.style.cssText="display:inline-block;background:var(--accent,#7c6af5);color:#fff;padding:9px 18px;' +
    'border-radius:8px;font-size:13px;font-weight:600;text-decoration:none";' +
  'var b=document.createElement("a");' +
  'b.href="https://agiscorecard.beehiiv.com/subscribe?utm_source=agiscorecard&utm_medium=slidein";' +
  'b.target="_blank";b.rel="noopener";b.textContent="or just subscribe to the briefing →";' +
  'b.style.cssText="display:block;margin-top:9px;font-size:12px;color:var(--muted,#a8a4c4);text-decoration:underline";' +
  'el.appendChild(x);el.appendChild(t);el.appendChild(s);el.appendChild(a);el.appendChild(b);' +
  'document.body.appendChild(el);' +
  'var shown=false;' +
  'function show(trg){' +
    'if(shown)return;shown=true;' +
    'try{sessionStorage.setItem("slideinShown","1");}catch(e){}' +
    'b.setAttribute("onclick","gtag(\'event\',\'subscribe_click\',{location:\'slidein_"+trg+"\'});");' +
    'el.style.display="block";' +
    'requestAnimationFrame(function(){el.style.transform="translateY(0)";el.style.opacity="1";});' +
    'ev("slidein_show",{location:trg});' +
    'window.removeEventListener("scroll",maybeShow);' +
  '}' +
  'function maybeShow(){' +
    'if(shown)return;' +
    'var frac=(window.scrollY+window.innerHeight)/Math.max(document.body.scrollHeight,1);' +
    'if(window.scrollY>1.5*window.innerHeight||frac>0.4)show("scroll");' +
  '}' +
  'window.addEventListener("scroll",maybeShow,{passive:true});' +
  'var left=20000,last=Date.now();' +
  'var iv=setInterval(function(){' +
    'var now=Date.now();' +
    'if(!document.hidden)left-=now-last;' +
    'last=now;' +
    'if(shown){clearInterval(iv);return;}' +
    'if(left<=0){clearInterval(iv);show("timer");}' +
  '},1000);' +
'}catch(e){}})();</script>';

// /api/pulse 与 /api/trends 的计算本体(2026-09-26 从 fetch 里抽出来,外面包 aggregate-cache.js)。
// 两者都读 pageviews 的 human 行;D1 上的部分索引 pageviews_human 让它们只读这部分行(tools/analytics-worker/migrations/)。
// Normalise every label the two AGI-year polls have ever written (homepage button text in
// three historical spellings, /agi-test archetype slugs) onto five buckets. Unknown labels
// are dropped, never guessed.
export const CROWD_BUCKETS = ['accelerationist', 'true-believer', 'realist', 'skeptic', 'contrarian'];
export function crowdBucket(label) {
  const k = String(label || '').toLowerCase().replace(/[^a-z0-9]/g, '');
  const map = {
    accelerationist: 'accelerationist', '202526': 'accelerationist',
    truebeliever: 'true-believer', '2027': 'true-believer',
    realist: 'realist', '202830': 'realist',
    skeptic: 'skeptic', '2030s': 'skeptic',
    contrarian: 'contrarian', never2040: 'contrarian',
  };
  return map[k] || null;
}

export async function crowdResponse(env) {
  const H = { 'content-type': 'application/json; charset=utf-8', 'access-control-allow-origin': '*' };
  try {
    const { results } = await env.EVENTS.prepare(
      "SELECT label, COUNT(*) AS n FROM events WHERE name = 'vote_cast' AND path IN ('/', '/cn', '/scorecard', '/zh/scorecard', '/agi-test', '/zh/agi-test')" +
      " AND (ua_class = 'human' OR ua_class IS NULL) GROUP BY label"
    ).all();
    const buckets = Object.fromEntries(CROWD_BUCKETS.map((b) => [b, 0]));
    for (const r of results || []) { const b = crowdBucket(r.label); if (b) buckets[b] += r.n; }
    const n = Object.values(buckets).reduce((a, b) => a + b, 0);
    return new Response(JSON.stringify({ ok: true, generated: new Date().toISOString(),
      question: 'When does AGI arrive?', scope: 'all-time recorded answers on /, /cn, /agi-test and /zh/agi-test; bots excluded; not unique people',
      n, buckets }), { headers: H });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: 'unavailable' }), { status: 503, headers: Object.assign({ 'cache-control': 'no-store' }, H) });
  }
}

export async function pulseResponse(env, url) {
  const headers = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'public, max-age=7200', 'access-control-allow-origin': '*' };
  // 失败绝不带 max-age(2026-09-25 舰队规矩,check_pulse_cache.py 断言):aggregate-cache 确实不收非 ok 的
  // 响应,但这个 header 仍然在告诉浏览器与任何中间代理「这个 500 可以替我重放一小时」——那正是当天把一次
  // D1 报错读成 200 带真数字的那条路径。
  const errH = { ...headers, 'cache-control': 'no-store' };
  if (!env.EVENTS) return new Response(JSON.stringify({ ok: false, error: 'no_db' }), { status: 503, headers: errH });
  try {
    // Single 28d human pageviews scan (eliminates two redundant full-window scans from the old UNION ALL query, -67% D1 rows_read).
    const q2 = await env.EVENTS.prepare(
      `SELECT ref_host AS host, SUM(hits) AS n FROM pageviews WHERE ua_class='human' AND day >= date('now','-28 days') GROUP BY ref_host ORDER BY n DESC`
    ).all();
    const AI_HOST_PAT = /chatgpt|chat\.openai|perplexity|claude\.ai|copilot|gemini\.google|you\.com|kagi|poe\.com|mistral|deepseek|kimi|doubao|yiyan|metaso/i;
    let human_pv = 0; const by_host = Object.create(null);
    const self_host = srcHost(url.hostname);
    const by_source = { search: 0, ai: 0, fleet: 0, social: 0, self: 0, direct: 0, other: 0 };
    const by_search = Object.create(null); const by_fleet = Object.create(null); const by_other = Object.create(null);
    for (const r of (q2.results || [])) {
      const rawHost = r.host || '';
      const n = r.n | 0;
      human_pv += n;
      if (rawHost && AI_HOST_PAT.test(rawHost)) by_host[rawHost] = (by_host[rawHost] || 0) + n;
      const h = srcHost(r.host); const b = srcBucket(h, self_host);
      by_source[b] += n;
      if (b === 'search') by_search[h] = (by_search[h] || 0) + n;
      else if (b === 'fleet') by_fleet[h] = (by_fleet[h] || 0) + n;
      // by_other = 既不是搜索/AI/社交/兄弟站/本站的来源域 —— 真的有人从别处链过来。
      // 这是舰队第一方的外链监测:嵌入件、目录页、awesome-list 里的链接,送来过真人就出现在这里。
      else if (b === 'other') by_other[h] = (by_other[h] || 0) + n;
    }
    const ai_ref = Object.values(by_host).reduce((a, b) => a + b, 0);
    // 钱线(2026-09-21 舰队钱线仪表盘,读侧 tools/fleet/money_line.py):只出聚合计数。
    // 单独 try:钱线查询失败不能拖垮 AI 引荐/渠道构成的读侧;部署自检断言 money 是对象。
    let money = null;
    try {
      const m = await env.EVENTS.prepare(
        `SELECT 'subscribers' AS k, COUNT(*) AS n FROM subscribers WHERE status='stored' UNION ALL SELECT 'ev_'||name||'_28d', COUNT(*) FROM events WHERE day >= date('now','-28 days') AND (ua_class='human' OR ua_class IS NULL) AND name IN ('tool_click','invest_tool_click','subscribe_click','calc_use','pick_ledger','mcp_catalog_search','mcp_catalog_open') GROUP BY name UNION ALL SELECT 'pv_'||substr(path,2)||'_28d', SUM(hits) FROM pageviews WHERE ua_class='human' AND day >= date('now','-28 days') AND path IN ('/advertise','/audits','/members','/workbench') GROUP BY path`
      ).all();
      money = { days: 28 };
      for (const r of (m.results || [])) money[String(r.k)] = r.n | 0;
      try {
        const o = await env.EVENTS.prepare('SELECT state, COUNT(*) AS n FROM wb_orders GROUP BY state').all();
        money.member_orders_by_state = Object.fromEntries((o.results || []).map((r) => [String(r.state), r.n | 0]));
      } catch (e) { money.member_orders_by_state = null; }
      try {
        const d = await env.EVENTS.prepare('SELECT COUNT(*) AS n FROM discuss_profiles').all();
        money.discuss_profiles = ((d.results || [])[0] || {}).n | 0;
      } catch (e) { money.discuss_profiles = null; }
    } catch (e) { money = null; }
    let focus = null;
    try {
      const rows = await env.EVENTS.prepare(FOCUS_SQL).all();
      focus = { metric: 'browser_events_not_users', days: 28, since: '2026-10-01', rows: rows.results || [] };
    } catch {}
    // money 的主查询失败时标 partial:缓存层(aggregate-cache.js)不收缺一块的结果,否则它会被原样挂一小时。
    return new Response(JSON.stringify({ ok: true, days: 28, human_pv, ai_ref, by_host, by_source, by_search, by_fleet, by_other, money, focus, ...(money === null || focus === null ? { partial: true } : {}), generated: new Date().toISOString() }), { headers });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, error: 'query_failed' }), { status: 500, headers: errH });
  }
}

export async function trendsResponse(env) {
  try {
    const [searches, zero, cur, prev] = await Promise.all([
      env.EVENTS.prepare(
        "SELECT label, COUNT(*) n FROM events WHERE name='site_search' AND day > date('now','-7 days') GROUP BY label ORDER BY n DESC LIMIT 10").all(),
      env.EVENTS.prepare(
        "SELECT label, COUNT(*) n FROM events WHERE name='search_no_result' AND day > date('now','-7 days') GROUP BY label HAVING n >= 2 ORDER BY n DESC LIMIT 10").all(),
      env.EVENTS.prepare(
        "SELECT path, SUM(hits) h FROM pageviews WHERE ua_class='human' AND day > date('now','-7 days') GROUP BY path ORDER BY h DESC LIMIT 40").all(),
      env.EVENTS.prepare(
        "SELECT path, SUM(hits) h FROM pageviews WHERE ua_class='human' AND day > date('now','-14 days') AND day <= date('now','-7 days') GROUP BY path").all(),
    ]);
    const prevMap = Object.fromEntries((prev.results || []).map(function (r) { return [r.path, r.h]; }));
    const rising = (cur.results || [])
      .map(function (r) { return { path: r.path, h: r.h, prev: prevMap[r.path] || 0 }; })
      .filter(function (r) { return r.h >= 5 && r.h >= 2 * Math.max(1, r.prev); })
      .slice(0, 5);
    return new Response(JSON.stringify({
      ok: true, searches: searches.results || [], zeroResults: zero.results || [], risingPages: rising, generated: new Date().toISOString(),
    }), { headers: { 'content-type': 'application/json', 'cache-control': 'public, max-age=1800', 'access-control-allow-origin': '*' } });
  } catch (e) {
    return new Response(JSON.stringify({ ok: false, searches: [], zeroResults: [], risingPages: [] }),
      { headers: { 'content-type': 'application/json' } });
  }
}

// Exported for tools/test_analytics_sanitiser.mjs only. The Workers runtime ignores
// extra named exports; `export default` above stays the worker entrypoint. These two
// functions decide what survives into D1, and a silent mistake in them looks exactly
// like "nobody searched" — which is the failure that shipped for a month.
export const __test = { clean, cleanText, LABEL_MAX };

// Fixed assessment action contract. Aggregate uses the existing event-name index,
// shares pulse's one-hour cache, and exposes no individual choices or identifiers.
const FOCUS_LABELS = new Set(['capital_open','capital_method','capital_agents','capital_models','capital_robotics','capital_infrastructure','capital_applications','hero_evidence','hero_grade','route_evidence','route_work','route_invest','nav_evidence','nav_work','nav_invest','nav_tools','nav_discuss','nav_directory','nav_language','grade_source','grade_evidence','changelog','context_method','context_data','context_history','asset_progress','asset_agi2027','asset_open','asset_work']);
export function validFocusEvent(name, location, label) {
  if (name === 'evidence_action') return /^evidence_(progress|agi2027|open|work)_(en|zh)$/.test(location || '') && ['source_open','citation_copy','share_copy','chart_download','png_download','assessment_open'].includes(label);
  if (name === 'share_arrival') return /^reader_share_(en|zh)$/.test(location || '') && ['evidence_link','assessment_link'].includes(label);
  if (name === 'focus_entry') return /^(home_focus|evidence_context)_(en|zh)$/.test(location || '') && FOCUS_LABELS.has(label);
  return ['task_start','task_complete','result_copy'].includes(name) && /^grade_game_(en|zh)$/.test(location || '') && label === 'assessment';
}
export const FOCUS_SQL = `SELECT name AS event, location, label, COUNT(*) AS n FROM events
  WHERE name IN ('focus_entry','task_start','task_complete','result_copy')
  AND ua_class='human' AND day >= date('now','-28 days') AND day >= '2026-10-01'
  AND location IN ('home_focus_en','home_focus_zh','evidence_context_en','evidence_context_zh','grade_game_en','grade_game_zh')
  GROUP BY name, location, label ORDER BY name, location, label`;

// /skill.md and /SKILL.md are installable skills, not mirrors of /skill or /SKILL.
export function markdownCanonical(pathname) {
  if (pathname === '/skill.md' || pathname === '/SKILL.md' || !pathname.endsWith('.md')) return null;
  return pathname === '/index.md' ? '/' : pathname.slice(0,-3);
}

export default withMonitorOptOut(withFleetAccount(fleetWrappedWorker,agiMemberRequest));
