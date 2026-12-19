// Analytics Shield (owner instruction, 2026-12-04). Bundled into Workers and
// Pages Functions only; this file is NOT an /analytics-assets/ browser asset.
//
// Three jobs, all fail-open for real readers:
//  1. Classify a request as an explicit probe, automation or datacenter visit.
//  2. Mark the page's existing GA4 loader with data-ga4-exclude so consent.mjs
//     never creates the Google frame (no gtag.js, page_view or engagement).
//     The loader tag itself stays in the HTML: verify-live.mjs must still be
//     able to prove that every public page ships exactly one correct tag.
//  3. Answer obvious vulnerability-scanner paths before route handlers, asset
//     reads, D1 writes or HTML rewriting run.
//
// Boundaries (do not widen without evidence):
//  * Nothing here blocks or rate-limits a visitor; pages are still served.
//  * First-party D1 classifiers (tools/fleet/bot_ua.txt) are unchanged. The
//    fleet rule "mainstream browser UAs never enter the bot regex" still holds
//    for D1 ledgers; the heuristics below only decide GA4 eligibility.
//  * The datacenter list holds hosting/cloud ASNs only. Consumer relays such as
//    iCloud Private Relay or WARP (Cloudflare, Akamai, Fastly) are excluded on
//    purpose because real readers use them.

export const PROBE_AGENT = 'FleetAnalyticsProbe/1.0';
export const PROBE_HEADERS = Object.freeze({'X-Agi-Probe': '1', 'X-Probe': '1', 'DNT': '1'});

// Shared header set for every live verification script. Purpose text is fixed
// operator copy, never customer data.
export function probeHeaders(purpose = 'release verification', extra = {}) {
  return {'User-Agent': PROBE_AGENT + ' (' + String(purpose).replace(/[^\w .:/+-]/g, '').slice(0, 80) + '; +https://github.com/f-tiger/agi-site)', ...PROBE_HEADERS, ...extra};
}

const PROBE_UA = /FleetAnalyticsProbe|fleet-analytics-probe|FleetRegistrationProbe|agi-site-fleet-heartbeat|fleet-heartbeat\/|deploy-selfcheck|deploy-smoke|agi-site-deploy|getecoback-ci/i;
const PROBE_QUERY = ['__probe', '__qa', '__ci', 'qa', 'ci', 'ci_audit'];

export function isProbeRequest(request) {
  const h = request.headers;
  for (const name of ['x-agi-probe', 'x-probe']) {
    const v = (h.get(name) || '').trim().toLowerCase();
    if (v && v !== '0' && v !== 'false') return true;
  }
  if (PROBE_UA.test(h.get('user-agent') || '')) return true;
  let url;
  try { url = new URL(request.url); } catch { return false; }
  if (PROBE_QUERY.some(key => url.searchParams.has(key)) || url.searchParams.get('utm_source') === 'verify') return true;
  return /^\/__(?:ci|qa|probe)(?:[/.]|$)/.test(url.pathname);
}

// Verbatim copy of tools/fleet/bot_ua.txt (shield.test.mjs asserts equality).
export const FLEET_BOT_UA = /bot|crawler|spider|slurp|scrap|crawl|fetch|monitor|uptime|lighthouse|pagespeed|preview|headless|phantom|selenium|puppeteer|playwright|curl|wget|python|java|go-http|okhttp|libwww|httpclient|http-client|axios|node-fetch|undici|^node$|^node\/|feed|rss|validator|archive|semrush|ahrefs|dataforseo|mj12|dotbot|bytespider|petalbot|applebot|amazonbot|facebookexternalhit|embedly|gptbot|chatgpt|oai-search|claude|perplexity|ccbot|google-extended|panscient|censys|inspect|shodan|expanse|masscan|zgrab|scan|probe/i;
// Browser automation that does not always announce itself in the fleet list.
const AUTOMATION_UA = /HeadlessChrome|PhantomJS|Puppeteer|Playwright|Selenium|WebDriver|Cypress|SlimerJS|HtmlUnit|jsdom|Chrome-Lighthouse|Google-InspectionTool|PTST\//i;

// Desktop Linux Chrome at or below 120 (Dec 2023) in late 2026 is the headless
// fleet fingerprint observed in Cloudflare Web Analytics (Chrome 116 / Linux).
// Android and ChromeOS are excluded; they share "Linux" but update separately.
export function legacyLinuxChrome(ua) {
  const s = String(ua || '');
  if (!/\(X11; Linux (?:x86_64|i686|aarch64)\)/.test(s) || /Android|CrOS/.test(s)) return false;
  const m = /\bChrome\/(\d+)\./.exec(s);
  return !!m && Number(m[1]) <= 120;
}

// Phone models whose names contain a fleet bot token ("Cubot" has "bot"). The
// D1 classifier keeps its verbatim behaviour; GA4 eligibility does not inherit
// that false positive.
const DEVICE_FALSE_POSITIVE = /\bCubot\b/gi;

export function automatedAgent(ua) {
  const s = String(ua || '');
  return !s.trim() || AUTOMATION_UA.test(s) || FLEET_BOT_UA.test(s.replace(DEVICE_FALSE_POSITIVE, '')) || legacyLinuxChrome(s);
}

// Hosting/cloud networks behind the observed GA4 datacenter cities (Council
// Bluffs, Boardman, Glenview, Singapore cloud regions). Real readers on a cloud
// VPN may be excluded from GA4 as a cost of a cleaner property; D1 is unchanged.
export const DATACENTER_ASNS = new Set([
  15169, 396982, 19527, 36040,          // Google / Google Cloud
  16509, 14618, 8987,                   // Amazon AWS (Boardman / Singapore / Ashburn)
  8075, 8068,                           // Microsoft / Azure
  14061, 24940, 16276, 63949, 20473,    // DigitalOcean, Hetzner, OVH, Linode, Vultr
  31898, 51167, 12876, 9009, 212238,    // Oracle, Contabo, Scaleway, M247, Datacamp
  60068, 36352, 135377, 55990,          // CDN77/Datacamp, ColoCrossing, UCloud, Huawei Cloud SG
  45102, 37963, 132203, 45090, 136907,  // Alibaba, Tencent, Huawei Cloud
  396986, 138699, 55967, 38365          // ByteDance, Baidu
]);

export function datacenterRequest(request) {
  const asn = Number(request.cf?.asn);
  return Number.isInteger(asn) && DATACENTER_ASNS.has(asn);
}

// '' means an ordinary visit: GA4 behaves exactly as before.
export function shieldReason(request) {
  if (isProbeRequest(request)) return 'probe';
  if (automatedAgent(request.headers.get('user-agent'))) return 'automation';
  if (datacenterRequest(request)) return 'datacenter';
  return '';
}

export const SHIELD_HEADER = 'X-Fleet-Analytics-Shield';
export const LOADER_SELECTOR = 'script[data-ga4-id]';
const LOADER = /(<script\b(?=[^>]*\bdata-ga4-id=)(?![^>]*\bdata-ga4-exclude=)[^>]*?)(\s*\/?>)/gi;

// For workers that already run an HTMLRewriter on the page (AGI): add the
// loader mark to that same pass instead of a second rewrite.
export function markLoader(rewriter, reason) {
  return reason ? rewriter.on(LOADER_SELECTOR, {element(el) { el.setAttribute('data-ga4-exclude', reason); }}) : rewriter;
}

// Marks (does not remove) the GA4 loader for shielded requests. Streaming
// HTMLRewriter in Workers; a string fallback keeps Node tests representative.
export async function shieldHtml(request, response, reason = shieldReason(request)) {
  const type = response.headers.get('content-type') || '';
  if (!reason || !type.includes('text/html')) return response;
  const headers = new Headers(response.headers);
  headers.set(SHIELD_HEADER, reason);
  const init = {status: response.status, statusText: response.statusText, headers};
  if (request.method === 'HEAD' || !response.body) return new Response(response.body, init);
  if (typeof HTMLRewriter !== 'undefined') return markLoader(new HTMLRewriter(), reason).transform(new Response(response.body, init));
  const html = (await response.text()).replace(LOADER, (_, open, close) => open + ' data-ga4-exclude="' + reason + '"' + close);
  return new Response(html, init);
}

// Obvious vulnerability-scanner targets. None of these exist on fleet sites;
// shield.test.mjs runs the expression against every shipped public path.
const SCAN_PREFIX = /^\/(?:wp-admin|wp-includes|wp-content|wp-json|wp-login|wp-config|wordpress|xmlrpc|phpmyadmin|pma|myadmin|cgi-bin|fcgi-bin|vendor\/phpunit|@fs|actuator|boaform|owa|ecp|autodiscover|hnap1|solr|_ignition|telescope|server-status|sftp-config\.json|druid|nacos|geoserver|manager\/html|remote\/login|dns-query)(?:[/.]|$)/i;
const SCAN_SUFFIX = /\.(?:php\d?|phtml|phar|asp|aspx|ashx|asmx|jsp|jspx|do|action|cgi|env|sql|sqlite|bak|backup|old|orig|swp|save|ini|pem|key|p12|pfx|htpasswd|git|svn|DS_Store)$/i;
// Any dot-segment except /.well-known/ (credential/config files: /.env, /.git/config, /.aws/credentials).
const SCAN_DOT = /(?:^|\/)\.(?!well-known(?:\/|$))[^/]+/;

export function isScannerPath(pathname) {
  const p = String(pathname || '');
  let decoded = p;
  try { decoded = decodeURIComponent(p); } catch { return true; }
  return [p, decoded].some(v => SCAN_PREFIX.test(v) || SCAN_SUFFIX.test(v) || SCAN_DOT.test(v));
}

// Constant, cacheable answer: no ASSETS, D1, KV, HTML rewrite or account lookup.
export function scannerResponse(request) {
  let url;
  try { url = new URL(request.url); } catch { return null; }
  if (!isScannerPath(url.pathname)) return null;
  return new Response(request.method === 'HEAD' ? null : 'Not found\n', {status: 404, headers: {
    'Content-Type': 'text/plain; charset=utf-8', 'Cache-Control': 'public, max-age=86400',
    'X-Robots-Tag': 'noindex, nofollow', 'X-Content-Type-Options': 'nosniff', [SHIELD_HEADER]: 'scanner'
  }});
}
