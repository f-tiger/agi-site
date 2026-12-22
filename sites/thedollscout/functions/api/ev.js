import {MARKET_EVENTS,marketMeasurement} from '../../collector-assets/market-contract.mjs';
import {REGIONAL_ACTIONS,REGIONAL_TOOL_PATHS,regionalMeasurement,regionalPageview,PAID_REVIEW_ACTIONS,paidReviewMeasurement} from '../../collector-assets/tds-suite/regional-measurement.mjs';
import {WINTER_HUMIDITY_EVENT,validWinterHumidityEvent} from '../../collector-assets/winter-humidity-referral.mjs';
// Client beacon endpoint (added 2026-08-19): the real-reader line. A row here
// means JavaScript actually ran, which no crawler in the server-side log does.
// Privacy: no cookies, people identifiers or IP. Referrers are reduced to their
// host; shopping actions may use only fixed merchant/item/placement labels.
// Always answers 204 — a broken binding must cost a data point, never a page.
// The lang column used to be the constant 'en' — every /de/ /zh/ /th/ row was
// logged as English, and the "该语言 28 天真人 pv ≥ 德语区" upgrade line read a
// constant. Derived from the path, exactly like the URL layout itself.
import {COLLECTOR_EVENTS, collectorEventAllowed, measurableRequest, qaURL} from '../../lib/collector-measurement.js';
import {shoppingMeasurement} from '../../collector-assets/shopping-contract.mjs';
import {pageLanguage} from '../../collector-assets/site-locale.mjs';
export function langOf(path) {
  // Preserve the older Thai path label; the new default only changes new root rows.
  return /^\/th(?:\/|$)/.test(path || '') ? 'th' : pageLanguage(path);
}

export async function onRequestPost(ctx) {
  try {
    if (ctx.request.method && ctx.request.method !== 'POST') return new Response(null, {status:204});
    if (!measurableRequest(ctx.request)) return new Response(null, {status:204});
    const origin = ctx.request.headers.get('origin');
    if (origin && origin !== 'https://thedollscout.com' || ctx.request.headers.get('sec-fetch-site') === 'cross-site') return new Response(null, {status:204});
    const declaredLen = ctx.request.headers.get('content-length');
    if (declaredLen !== null && (!/^\d+$/.test(declaredLen) || Number(declaredLen) > 2048 || Number(declaredLen) < 2)) return new Response(null, {status:204});
    const ctype = (ctx.request.headers.get('content-type') || '').toLowerCase();
    if (ctype && !ctype.includes('json') && !ctype.includes('text/plain')) return new Response(null, {status:204});
    let body = null;
    try {
      const raw = (await ctx.request.text()).trim();
      if (raw.length < 2 || raw.length > 2048 || raw[0] !== '{') return new Response(null, {status:204});
      body = JSON.parse(raw);
    } catch (e) { return new Response(null, {status:204}); }
    if (!body || typeof body !== 'object' || Array.isArray(body) || typeof body.p !== 'string' || Object.keys(body).some(k => !['p','e','r','item','placement'].includes(k))) return new Response(null, {status:204});
    const path = body.p.split('?')[0].slice(0, 120);
    if (!path.startsWith('/') || path.startsWith('//') || /[\s\x00-\x1f\x7f\\]|\.\./.test(path) || !ctx.env.HITS) return new Response(null, { status: 204 });
    if (qaURL('https://thedollscout.com'+String(body.p))) return new Response(null, {status:204});
    let ref = '';
    try { const h = body.r ? new URL(body.r).hostname.slice(0, 60) : ''; ref = h.includes('.') ? h : ''; } catch (e) {}
    if(MARKET_EVENTS.includes(body.e)){const metric=marketMeasurement(body);if(!metric)return new Response(null,{status:204});ref=metric.ref;}
    if(REGIONAL_ACTIONS.includes(body.e)&&!regionalMeasurement(body))return new Response(null,{status:204});
    const paidReview = PAID_REVIEW_ACTIONS.includes(body.e);
    if (paidReview && !paidReviewMeasurement(body)) return new Response(null, {status:204});
    if(!body.e && REGIONAL_TOOL_PATHS.includes(path) && !regionalPageview(body)) return new Response(null,{status:204});
    if(body.e===WINTER_HUMIDITY_EVENT && !validWinterHumidityEvent(body))return new Response(null,{status:204});
    const shopping = ['shopping_official_click', 'shopping_compare'].includes(body.e) || Object.hasOwn(body, 'item') || Object.hasOwn(body, 'placement');
    if (shopping) {
      const metadata = shoppingMeasurement(body);
      if (!metadata) return new Response(null, {status:204});
      ref = metadata.ref;
    }
    // Unknown event names are dropped, not stored — an open-name endpoint is
    // write-anything storage, and the table stays honest by refusing it.
    const ALLOWED = new Set([...MARKET_EVENTS,...COLLECTOR_EVENTS,'collector_wish_generate','collector_wish_export','collector_wish_response_reported','collector_wish_fulfilled_reported','', 'affiliate_click', 'shopping_official_click', 'shopping_compare', 'price_check', 'odds_calc', 'cost_calc', 'checker_use', 'finder_use', 'lookup_use', 'collection_save', 'collection_export', 'collection_import', 'display_calc','display_plan_export','display_plan_example', 'collector_video_request', 'collector_video_tool','collector_budget_calc','collector_progress_calc','collector_series_calc','collector_series_save','collector_series_export','collector_mcp_copy','collector_swap_print_request','collector_swap_link_copy']);
    if (body.e && !ALLOWED.has(body.e) && !REGIONAL_ACTIONS.includes(body.e) && !paidReview && body.e !== WINTER_HUMIDITY_EVENT) return new Response(null, { status: 204 });
    if (COLLECTOR_EVENTS.has(body.e) && (body.p !== path || !collectorEventAllowed(body.e, path))) return new Response(null, {status:204});
    // These are player requests and tool-link clicks, never watch time or completed plays.
    if (body.e?.startsWith('collector_video_') && !['/','/de/','/zh/'].includes(path)) return new Response(null, {status:204});
    if(body.e==='collector_budget_calc'&&!/^\/(?:de\/|zh\/)?collecting\/budget$/.test(path))return new Response(null,{status:204});
    if(body.e==='collector_progress_calc'&&!/^\/(?:de\/|zh\/)?collecting\/duplicates$/.test(path))return new Response(null,{status:204});
    if(['collector_series_calc','collector_series_save'].includes(body.e)&&!/^\/(?:de\/|zh\/)?series\/(?:smiski|sonny-angel)-[a-z0-9-]+$/.test(path))return new Response(null,{status:204});
    if(body.e?.startsWith('collector_wish_')&&(body.p!==path||!/^\/(?:de\/|zh\/)?collecting\/wish-card$/.test(path)))return new Response(null,{status:204});
    if(body.e?.startsWith('collector_swap_')&&(body.p!==path||!/^\/(?:de\/|zh\/)?collecting\/trading-meetup-checklist$/.test(path)))return new Response(null,{status:204});
    const ev = body.e || '';
    const lang = langOf(path);
    const d = new Date().toISOString().slice(0, 10);
    const country = paidReview ? '' : (ctx.request.headers.get('cf-ipcountry') || '').slice(0, 2);
    ctx.waitUntil(
      ctx.env.HITS.prepare('INSERT INTO hits (d, path, lang, country, ref, ev) VALUES (?,?,?,?,?,?)')
        .bind(d, path, lang, country, ref, ev)
        .run().catch(() => {})
    );
  } catch (e) { /* fail silent by design */ }
  return new Response(null, { status: 204 });
}
