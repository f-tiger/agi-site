import {cachedAggregate} from '../../lib/aggregate-cache.js';
import {findDateIndex, resultRows, usesDateRangeIndex} from './collector-growth.js';
import {databaseFailure} from './doc-events.js';
import {SHOPPING_PATHS, SHOPPING_BRAND_PATHS, SHOPPING_EXACT_ITEMS, SHOPPING_MERCHANTS, SHOPPING_TUPLES, decodeShoppingRef, readShoppingTupleAllowed, ROOT_MARKET_TRANSITION} from '../../collector-assets/shopping-contract.mjs';

// The buying-guide release is 2026-11-07 UTC; never backfill its partial day.
export const FIRST_FULL_UTC_DAY = '2026-11-08';
export const CACHE_SECONDS = 300;
export const SCHEMA_VERSION = 2;
export {SHOPPING_PATHS, SHOPPING_BRAND_PATHS};
export const MERCHANTS = SHOPPING_MERCHANTS;
const SERIES_HUB_PATHS = Object.freeze(['/series', '/de/series', '/zh/series']);
const seriesPathRe = /^\/(?:(?:de|zh)\/)?series\/(?:smiski|sonny-angel)-[a-z0-9-]+$/;
// ISO 3166-1 alpha-2, including territories. Cloudflare XX / T1 are unknown.
const COUNTRY_CODES = 'AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW'.split(' ');
const countries = new Set(COUNTRY_CODES), paths = new Set(SHOPPING_PATHS), brandPaths = new Set(SHOPPING_BRAND_PATHS), seriesHubs = new Set(SERIES_HUB_PATHS);
const historicalPathSql = SHOPPING_PATHS.map(path => `'${path}'`).join(',');
const brandPathSql = SHOPPING_BRAND_PATHS.map(path => `'${path}'`).join(',');
const seriesHubSql = SERIES_HUB_PATHS.map(path => `'${path}'`).join(',');
const brandSeriesPathPredicate = `((path IN (${brandPathSql}) OR path IN (${seriesHubSql}) OR path LIKE '/series/%' OR path LIKE '/de/series/%' OR path LIKE '/zh/series/%') AND path NOT LIKE '%__ci%')`;
// Decode only complete fixed tuples. Use flat IN (...) sets so SQLite AST depth
// stays O(1) well below Cloudflare D1 SQLITE_MAX_EXPR_DEPTH (100).
const affiliateRefs = SHOPPING_TUPLES.filter(tuple => tuple.event === 'affiliate_click').map(tuple => `'${tuple.ref}'`).join(',');
const officialRefs = SHOPPING_TUPLES.filter(tuple => tuple.event === 'shopping_official_click').map(tuple => `'${tuple.ref}'`).join(',');
const knownTuples = `(ev='affiliate_click' AND path NOT LIKE '/de/%' AND ref IN (${affiliateRefs})) OR (ev='shopping_official_click' AND ref IN (${officialRefs}))`;
export const SHOPPING_QUERY = `SELECT d,path,
 CASE WHEN upper(country) IN (${COUNTRY_CODES.map(code => `'${code}'`).join(',')}) THEN upper(country) ELSE 'unknown' END AS country_code,
 ev,CASE WHEN ev='' OR (ev='shopping_compare' AND ref='') THEN ''
 WHEN (${knownTuples}) THEN ref
 WHEN ev='affiliate_click' AND ref IN ('amazon.com','amazon.de') THEN ref
 WHEN ev='affiliate_click' AND (ref IS NULL OR substr(ref,1,3)<>'s1|') THEN 'unknown'
 ELSE 'invalid' END AS shopping_ref,
 COUNT(*) AS n FROM hits WHERE d>=? AND d<? AND ev IN ('','affiliate_click','shopping_official_click','shopping_compare')
 AND path IN (${historicalPathSql})
 GROUP BY d,path,country_code,ev,shopping_ref LIMIT 10001`;

// Standalone additive query covering the 24 brand guides (incl. /brands/smiski)
// and /series* collector checklists without altering the historical 18-path baseline.
export const BRAND_SERIES_QUERY = `SELECT path,ev,COUNT(*) AS n FROM hits WHERE d>=? AND d<? AND ev IN ('','affiliate_click','shopping_official_click','shopping_compare') AND ${brandSeriesPathPredicate} GROUP BY path,ev LIMIT 10001`;

// Single bounded read executed by /api/shopping-growth: historical 18 paths keep
// full day/country/ref granularity while additive brand/series rows collapse to (path,ev).
export const COMBINED_SHOPPING_QUERY = `SELECT
 CASE WHEN path IN (${historicalPathSql}) THEN d ELSE '' END AS row_d,
 path,
 CASE WHEN path NOT IN (${historicalPathSql}) THEN ''
  WHEN upper(country) IN (${COUNTRY_CODES.map(code => `'${code}'`).join(',')}) THEN upper(country) ELSE 'unknown' END AS country_code,
 ev,
 CASE WHEN path NOT IN (${historicalPathSql}) THEN ''
  WHEN ev='' OR (ev='shopping_compare' AND ref='') THEN ''
  WHEN (${knownTuples}) THEN ref
  WHEN ev='affiliate_click' AND ref IN ('amazon.com','amazon.de') THEN ref
  WHEN ev='affiliate_click' AND (ref IS NULL OR substr(ref,1,3)<>'s1|') THEN 'unknown'
  ELSE 'invalid' END AS shopping_ref,
 COUNT(*) AS n FROM hits WHERE d>=? AND d<? AND ev IN ('','affiliate_click','shopping_official_click','shopping_compare')
 AND (path IN (${historicalPathSql}) OR ${brandSeriesPathPredicate})
 GROUP BY row_d,path,country_code,ev,shopping_ref LIMIT 10001`;

export async function shoppingQueryWithPlan(read, bounds, baseSql = SHOPPING_QUERY) {
  let sql = baseSql;
  if (usesDateRangeIndex(resultRows(await read('EXPLAIN QUERY PLAN ' + sql, bounds)))) return sql;
  // Metadata-only fallback when SQLite prefers an event/path index.
  const index = await findDateIndex(read);
  if (!index) return null;
  // findDateIndex has already validated the name and rejected partial indexes.
  sql = sql.replace('FROM hits WHERE', 'FROM hits INDEXED BY "' + index.replaceAll('"', '""') + '" WHERE');
  if (!usesDateRangeIndex(resultRows(await read('EXPLAIN QUERY PLAN ' + sql, bounds))))
    throw Object.assign(Error('Date index plan rejected'), {shoppingIndexCode: 'date_index_plan_rejected'});
  return sql;
}

export function shoppingWindow(now = new Date()) {
  const end = now.toISOString().slice(0, 10);
  const start = new Date(end + 'T00:00:00Z'); start.setUTCDate(start.getUTCDate() - 28);
  const expected = start.toISOString().slice(0, 10), measured = expected > FIRST_FULL_UTC_DAY ? expected : FIRST_FULL_UTC_DAY;
  const days = Math.max(0, Math.round((Date.parse(end) - Date.parse(measured)) / 86400000));
  return {first_full_utc_day: FIRST_FULL_UTC_DAY, expected28dWindow: {start: expected, end_exclusive: end},
    measuredWindow: days ? {start: measured, end_exclusive: end} : null, coveredDays: days, full28Days: days === 28,
    coverage: days ? 'measured_complete_utc_days' : 'pending_first_complete_day'};
}

export function aggregateShopping(rows, window) {
  if (!window?.measuredWindow || !window.coveredDays) throw Error('No complete measured day');
  const daily = [], counts = {pageviews: 0, affiliate_clicks: 0, official_clicks: 0, compare_actions: 0}, seen = new Set();
  const metrics = {'': 'pageviews', affiliate_click: 'affiliate_clicks', shopping_official_click: 'official_clicks', shopping_compare: 'compare_actions'};
  for (const raw of rows) {
    let row = raw;
    if (Object.hasOwn(raw, 'shopping_ref')) {
      const metadata = decodeShoppingRef(raw.ev, raw.path, raw.shopping_ref);
      if (!metadata) throw Error('Invalid shopping aggregate');
      row = {...raw, ...metadata};
    }
    const validDate = typeof row.d === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(row.d) &&
      Number.isFinite(Date.parse(row.d)) && new Date(row.d).toISOString().slice(0, 10) === row.d;
    if (!validDate || row.d < FIRST_FULL_UTC_DAY || row.d < window.measuredWindow.start || row.d >= window.measuredWindow.end_exclusive ||
        !paths.has(row.path) || !countries.has(row.country_code) && row.country_code !== 'unknown' ||
        !Object.hasOwn(metrics, row.ev) || !Number.isSafeInteger(row.n) || row.n <= 0) throw Error('Invalid shopping aggregate');
    const actionWithoutItem = ['', 'shopping_compare'].includes(row.ev);
    const legacy = row.ev === 'affiliate_click' && row.item === 'unknown' && row.placement === 'unknown' && ['amazon.com', 'amazon.de', 'unknown'].includes(row.merchant);
    if (actionWithoutItem ? row.merchant !== '' || row.item !== '' || row.placement !== '' :
        !legacy && !readShoppingTupleAllowed({path: row.path, event: row.ev, merchant: row.merchant, item: row.item, placement: row.placement})) throw Error('Invalid shopping aggregate');
    const key = JSON.stringify([row.d, row.path, row.country_code, row.ev, row.merchant, row.item, row.placement]);
    if (seen.has(key)) throw Error('Duplicate shopping aggregate');
    seen.add(key);
    const metric = metrics[row.ev];
    counts[metric] += row.n;
    if (!Number.isSafeInteger(counts[metric])) throw Error('Shopping aggregate count overflow');
    daily.push({date: row.d, path: row.path, country: row.country_code, event: row.ev || 'pageview',
      merchant: actionWithoutItem ? null : row.merchant, item: actionWithoutItem ? null : row.item,
      placement: actionWithoutItem ? null : row.placement, n: row.n});
  }
  daily.sort((a, b) => a.date.localeCompare(b.date) || a.path.localeCompare(b.path) || a.country.localeCompare(b.country) ||
    a.event.localeCompare(b.event) || String(a.merchant).localeCompare(String(b.merchant)) ||
    String(a.item).localeCompare(String(b.item)) || String(a.placement).localeCompare(String(b.placement)));
  return {daily, counts};
}

export function aggregateBrandSeries(rows, window) {
  if (!window?.measuredWindow || !window.coveredDays) throw Error('No complete measured day');
  const zero = () => ({pageviews: 0, affiliate_clicks: 0, official_clicks: 0, compare_actions: 0});
  const totals = zero(), brands = zero(), series = zero(), byPathMap = new Map();
  const metrics = {'': 'pageviews', affiliate_click: 'affiliate_clicks', shopping_official_click: 'official_clicks', shopping_compare: 'compare_actions'};
  for (const row of rows) {
    if (!row || typeof row !== 'object' || typeof row.path !== 'string' || row.path.includes('__ci')) continue;
    const isBrand = brandPaths.has(row.path);
    const isSeries = !isBrand && (seriesHubs.has(row.path) || seriesPathRe.test(row.path));
    if (!isBrand && !isSeries) continue;
    if (!Object.hasOwn(metrics, row.ev) || !Number.isSafeInteger(row.n) || row.n <= 0) throw Error('Invalid brand_series aggregate');
    const metric = metrics[row.ev];
    totals[metric] += row.n;
    const bucket = isBrand ? brands : series;
    bucket[metric] += row.n;
    if (!byPathMap.has(row.path)) byPathMap.set(row.path, zero());
    const entry = byPathMap.get(row.path);
    entry[metric] += row.n;
    if (!Number.isSafeInteger(totals[metric]) || !Number.isSafeInteger(bucket[metric]) || !Number.isSafeInteger(entry[metric]))
      throw Error('Brand series aggregate count overflow');
  }
  const by_path = Object.fromEntries([...byPathMap.entries()].sort((a, b) => a[0].localeCompare(b[0])));
  return {...totals, brands, series, by_path};
}

const json = (value, status = 200) => Response.json(value, {status, headers: {'cache-control': 'no-store', 'x-robots-tag': 'noindex'}});
export async function onRequestGet(ctx) {
  if (!ctx.env.HITS) return json({ok: false, error: 'no_db', counts: null}, 503);
  // The shared cache strips query parameters; a private key path prevents a
  // cached v1 body from being served as v2 after this schema upgrade.
  const cacheURL = new URL(ctx.request.url); cacheURL.pathname += '/schema-' + SCHEMA_VERSION;
  return cachedAggregate({...ctx, request: new Request(cacheURL, ctx.request)}, async () => {
    const window = shoppingWindow(), bounds = [window.measuredWindow?.start || FIRST_FULL_UTC_DAY, window.expected28dWindow.end_exclusive];
    try {
      const read = (sql, params = []) => ctx.env.HITS.prepare(sql).bind(...params).all();
      const query = await shoppingQueryWithPlan(read, bounds, COMBINED_SHOPPING_QUERY);
      if (!query) return json({ok: false, error: 'missing_date_index', reason: 'schema', counts: null}, 503);
      const base = {ok: true, schema_version: SCHEMA_VERSION, ...window, generated: new Date().toISOString(), cache_seconds: CACHE_SECONDS,
        unit: 'anonymous_events_not_users', root_market_transition: ROOT_MARKET_TRANSITION, scope: {paths: SHOPPING_PATHS, merchants: MERCHANTS},
        brand_series_scope: {brand_paths: SHOPPING_BRAND_PATHS, series_hubs: SERIES_HUB_PATHS, series_pattern: '/(de/|zh/)?series/(smiski|sonny-angel)-[a-z0-9-]+'},
        notes: 'Pageviews, affiliate clicks, official product/source exits and completed local comparisons are separate stored anonymous actions, not unique people, sessions, purchases, conversion or revenue. Official exits include the Japan/global My Bestie specification source and do not establish local fulfillment or purchase intent. Comparison events contain no selected item list. Country is an approximate request-country hint, not language, residence or shipping destination. Legacy clicks have unknown item/placement; no referrer or product URL is returned. QA, crawlers and declared privacy opt-outs are excluded at collection. The root path changed from US/English to German shopping context on 2026-11-15; earlier stored rows retain their original language and fixed labels, so this path is not a homogeneous language cohort across the change. The new /en/ homepage is outside this historical 18-path aggregate. Additive brand_series_counts covers the 24 canonical brand guides and /series* collector checklists (zero PII, excluded from counts/daily/scope.paths). The partial release day and today are excluded. Complete-day coverage describes eligible dates, not proof of uninterrupted collection. Zero means no stored eligible actions in a successfully queried window; silent write failures and outages cannot be reconstructed.'};
      if (!window.coveredDays) return json({...base, counts: null, daily: [], brand_series_counts: null, query_rows_read: 0});
      const result = await read(query, bounds), rows = resultRows(result);
      if (rows.length > 10000) return json({ok: false, error: 'aggregate_capacity', counts: null}, 503);
      const historicalRows = [], brandSeriesRows = [];
      for (const raw of rows) {
        if (raw && typeof raw === 'object' && paths.has(raw.path)) {
          historicalRows.push(Object.hasOwn(raw, 'row_d') ? {...raw, d: raw.row_d} : raw);
        } else {
          brandSeriesRows.push(raw);
        }
      }
      return json({
        ...base,
        ...aggregateShopping(historicalRows, window),
        brand_series_counts: aggregateBrandSeries(brandSeriesRows, window),
        query_rows_read: result.meta?.rows_read ?? null,
      });
    } catch (error) {
      return json({ok: false, error: error.shoppingIndexCode === 'date_index_plan_rejected' ? 'date_index_plan_rejected' : 'query_failed',
        reason: databaseFailure(error), counts: null}, 503);
    }
  }, undefined, {ttl: CACHE_SECONDS});
}
