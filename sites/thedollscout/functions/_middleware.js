import {monitorOptOut} from '../../../tools/fleet/mcp-liveness-optout.mjs';
import {homeLanguageRedirect} from './home-language.mjs';
import {pageLanguage} from '../collector-assets/site-locale.mjs';
import {accountRoute,addAccountEntry} from '../../../tools/fleet-account/edge.mjs';
import {isAnalyticsPath,protectAnalyticsResponse} from '../../../tools/fleet-analytics/edge.mjs';
import {scannerResponse,shieldHtml} from '../../../tools/fleet-analytics/shield.mjs';
import {isRetiredPath} from './retired-paths.mjs';
import {canonicalHostRedirect} from './canonical-host.mjs';
import {memberPage,secureMemberPage} from '../../../tools/member-studio/server.mjs';
import {ACTIVE_HTML_CACHE_CONTROL,isCacheablePublicHtmlRequest,isCacheablePublicHtmlResponse} from '../../../tools/fleet/edge-html-cache.mjs';
// Server-side crawler visibility (added 2026-08-19, pattern proven on
// baipiaoji 08-11 and agiscorecard 08-05): AI retrieval crawlers — GPTBot,
// ClaudeBot, PerplexityBot and friends — do not execute JavaScript, so the
// GA4 tag and any client beacon record none of their fetches. This edge log
// is the only place "did the AI engines actually crawl us" has an answer.
//
// Only known AI/search bots are recorded here (ev='bot'); ordinary browsers
// are covered by the /api/ev client beacon (ev=''), and recording them twice
// would double-count the funnel. Writes go through waitUntil and fail silent:
// analytics must never be able to break a page.
const AI_BOTS = [
  ['GPTBot', 'gptbot'], ['OAI-SearchBot', 'oai-searchbot'], ['ChatGPT-User', 'chatgpt-user'],
  ['ClaudeBot', 'claudebot'], ['Claude-User', 'claude-user'], ['Claude-SearchBot', 'claude-searchbot'],
  ['anthropic-ai', 'anthropic-ai'],
  ['PerplexityBot', 'perplexitybot'], ['Perplexity-User', 'perplexity-user'],
  ['Google-Extended', 'google-extended'], ['Googlebot', 'googlebot'],
  ['Bingbot', 'bingbot'],
  ['Amazonbot', 'amazonbot'], ['Applebot', 'applebot'], ['Bytespider', 'bytespider'],
  ['DuckAssistBot', 'duckassistbot'], ['MistralAI-User', 'mistralai'], ['cohere-ai', 'cohere-ai'],
  ['YandexBot', 'yandex'], ['CCBot', 'ccbot'], ['Meta-ExternalAgent', 'meta-external'],
];

// Content assets only: pages, the AI-readable indexes, machine-readable data.
// Static images/CSS/JS are skipped — one page fetch drags in dozens of
// subresources, and logging them inflates one visit into a crowd.
function isContentPath(p) {
  if (p.startsWith('/api/')) return false;
  if (p === '/' || p.endsWith('/')) return true;
  // Extensionless paths ARE the site's pages (/rarity, /de/glossary, /checker).
  // Until 2026-08-30 this function only matched '/' , trailing-slash and known
  // extensions, so 20 of 25 published pages could never produce an ev='bot' row
  // and the AI-crawl log looked as if engines only ever touched the entry
  // points. That was a measurement artefact, not crawler behaviour. Anything
  // with a dot in its last segment is a static asset and still skipped.
  var last = p.slice(p.lastIndexOf('/') + 1);
  if (last && last.indexOf('.') === -1) return true;
  return /\.(html|txt|json|md|xml)$/i.test(p);
}

function botOf(ua) {
  const s = (ua || '').toLowerCase();
  if (!s) return '';
  for (const [name, needle] of AI_BOTS) if (s.includes(needle)) return name;
  return '';
}

async function handleRequest(ctx) {
  if (!['GET', 'HEAD', 'POST', 'OPTIONS'].includes(ctx.request.method)) {
    return new Response('Method Not Allowed', {
      status: 405,
      headers: {'allow': 'GET, HEAD, POST, OPTIONS', 'cache-control': 'public, max-age=300', 'x-robots-tag': 'noindex, nofollow'},
    });
  }
  let reqUrl;
  try {
    reqUrl = new URL(ctx.request.url);
  } catch {
    return new Response('Bad Request', {status: 400, headers: {'x-robots-tag': 'noindex, nofollow'}});
  }
  const rawPath = reqUrl.pathname;
  if (rawPath.length > 256 || /[\x00-\x1f\x7f\\]|%00|%5c|(?:^|\/)\.\.(?:\/|$)/i.test(rawPath)) {
    return new Response('Bad Request', {
      status: 400,
      headers: {'content-type': 'text/plain; charset=utf-8', 'cache-control': 'public, max-age=300', 'x-robots-tag': 'noindex, nofollow'},
    });
  }
  const canonicalRedirect=canonicalHostRedirect(ctx.request);if(canonicalRedirect)return canonicalRedirect;
  const languageRedirect=homeLanguageRedirect(ctx.request);if(languageRedirect)return languageRedirect;
  const account=await accountRoute(ctx.request,ctx.env);if(account)return account;
  if(isAnalyticsPath(rawPath))return protectAnalyticsResponse(await ctx.next(),ctx.request.method);
  if(memberPage(rawPath))return secureMemberPage(await ctx.next());
  if (
    isRetiredPath(rawPath) ||
    rawPath.toLowerCase() === '/ai-audio-to-text.html' ||
    rawPath.toLowerCase() === '/ai-portrait-background-remover.html' ||
    rawPath.toLowerCase() === '/ai-text-summarizer.html'
  ) {
    return new Response('Gone. This page has been permanently removed.', {
      status:410,
      headers:{'content-type':'text/plain; charset=utf-8','cache-control':'public, max-age=300','x-robots-tag':'noindex, nofollow'},
    });
  }
  const res = addAccountEntry(ctx.request,await ctx.next());
  try {
    const url = new URL(ctx.request.url);
    if (ctx.request.method !== 'GET' || !isContentPath(url.pathname)) return res;
    // Our own weekly crawl-check impersonates these exact UAs from a runner.
    // It marks itself with this header; letting it through would hand the
    // "are the AI engines coming" table dozens of fake rows a week — the
    // same self-test-as-growth trap both sibling sites fell into once.
    if (ctx.request.headers.get('x-probe')) return res;
    // Success only: UA-spoofing vulnerability scanners 404 on credential
    // paths all day (measured on bpj 08-15: 64% of "Google-Extended" was
    // fake) — letting 404s in waters the leading indicator.
    if (!res.ok) return res;
    const bot = botOf(ctx.request.headers.get('user-agent'));
    if (!bot || !ctx.env.HITS) return res;
    const d = new Date().toISOString().slice(0, 10);
    const country = (ctx.request.headers.get('cf-ipcountry') || '').slice(0, 2);
    ctx.waitUntil(
      ctx.env.HITS.prepare('INSERT INTO hits (d, path, lang, country, ref, ev) VALUES (?,?,?,?,?,?)')
        .bind(d, url.pathname.slice(0, 120), pageLanguage(url.pathname), country, bot, 'bot')
        .run().catch(() => {})
    );
  } catch (e) { /* never let logging surface as a page error */ }
  return res;
}

// The final Pages build sets static-pages-v1 only on bypassed public assets.
// Mark the actual middleware path for bounded post-deploy verification.
export async function onRequest(ctx) {
  const response=monitorOptOut(ctx.request)||scannerResponse(ctx.request)||await shieldHtml(ctx.request,await handleRequest(ctx));
  const result=new Response(response.body,response);
  if(isCacheablePublicHtmlRequest(ctx.request)&&isCacheablePublicHtmlResponse(result)){
    result.headers.set('Cache-Control',ACTIVE_HTML_CACHE_CONTROL);
  }
  result.headers.set('X-Fleet-Delivery','pages-function');
  return result;
}
