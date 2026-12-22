import {US_VERIFIED_ASINS} from './us-verified-asins.mjs';

// Fixed public catalogue labels only. No customer data, dimensions or free text.
export const SHOPPING_IDS = Object.freeze(['blaliden', 'baggebo', 'lustigt', 'samla', 'my-bestie', 'niubee-risers']);
// Exact marketplace choices are separate from the six saved-shortlist IDs.
// Keep old IDs/tuples readable when the active storefront changes.
export const SHOPPING_EXACT_ITEMS = Object.freeze(Object.fromEntries(
  US_VERIFIED_ASINS.map(entry => [entry.id, Object.freeze({market: 'US', merchant: 'amazon.com', asin: entry.asin})])
));
export const SHOPPING_EXACT_IDS = Object.freeze(Object.keys(SHOPPING_EXACT_ITEMS));
export const SHOPPING_PLACEMENTS = Object.freeze(['card', 'compare', 'guide']);
// Historical 18-page reporting scope. New guides must not retroactively widen
// the shopping-growth aggregate whose first complete day is 2026-11-08.
export const SHOPPING_PATHS = Object.freeze(['/', '/de/', '/zh/'].flatMap(prefix =>
  ['', 'shop', 'shop/display-cases', 'shop/storage-transport', 'shop/plush-display', 'shop/collector-gifts'].map(path => prefix + path)));
// Separately admitted measurement paths for the category-guide release.
// These are canonical routes, never a wildcard or a user-provided category.
export const SHOPPING_CATEGORY_PATHS = Object.freeze(['/', '/de/', '/zh/'].flatMap(prefix =>
  ['storage', 'workspace', 'lighting', 'smart-home', 'electronics', 'kitchen', 'home-care', 'daily-care', 'creative'].map(id => prefix + 'shop/categories/' + id)));
// Canonical collector brand guides admitted for first-party shopping click measurement.
export const SHOPPING_BRAND_PATHS = Object.freeze(['/', '/de/', '/zh/'].flatMap(prefix =>
  ['labubu', 'skullpanda', 'jellycat', 'sonny-angel', 'smiski', 'hirono', 'dimoo', 'molly'].map(id => prefix + 'brands/' + id)));
// Collector series checklists, hubs, and high-intent authenticity/odds/tracker entry pages.
export const SHOPPING_COLLECTOR_PREFIXES = Object.freeze(['/series/', '/de/series/', '/zh/series/']);
export const SHOPPING_COLLECTOR_PATHS = Object.freeze([
  ...['/', '/de/', '/zh/'].map(prefix => prefix + 'series'),
  ...['', '/de'].flatMap(prefix =>
    ['/where-to-buy', '/collection-tracker', '/rarity', '/psychology', '/fake-check', '/display-calculator', '/collector-guide', '/how-blind-boxes-work'].map(path => prefix + path)),
  '/smiski-secret-odds-guide',
  '/sonny-angel-secret-robby-odds',
]);
export const SHOPPING_HOME_PATHS = Object.freeze([]);
export const ROOT_MARKET_TRANSITION = Object.freeze({path: '/', changed_on: '2026-12-07', previous_market: 'DE', current_market: 'US', historical_rows: 'unchanged'});
export const SHOPPING_MERCHANTS = Object.freeze(['amazon.com', 'amazon.de', 'ikea.com', 'sonnyangelstore.com']);
const paths = new Set([...SHOPPING_PATHS, ...SHOPPING_CATEGORY_PATHS, ...SHOPPING_BRAND_PATHS, ...SHOPPING_COLLECTOR_PATHS, ...SHOPPING_HOME_PATHS]);
const seriesPathRe = /^\/(?:(?:de|zh)\/)?series\/(?:smiski|sonny-angel)-[a-z0-9-]+$/;
const collectorHtmlRe = /^\/(?:(?:de|zh)\/)?(?:brands\/(?:labubu|skullpanda|jellycat|sonny-angel|smiski|hirono|dimoo|molly)|series\/(?:smiski|sonny-angel)-[a-z0-9-]+|series|where-to-buy|collection-tracker|rarity|psychology|fake-check|display-calculator|collector-guide|how-blind-boxes-work|smiski-secret-odds-guide|sonny-angel-secret-robby-odds)\.html$/;
const ikeaPaths = Object.freeze({
  blaliden: {US: '/us/en/p/blaliden-glass-door-cabinet-black-00520519/', DE: '/de/de/p/blaliden-vitrine-schwarz-00520519/'},
  baggebo: {US: '/us/en/p/baggebo-glass-door-cabinet-metal-white-80502998/', DE: '/de/de/p/baggebo-vitrine-metall-weiss-80502998/'},
  lustigt: {US: '/us/en/p/lustigt-wall-shelf-30381852/', DE: '/de/de/p/lustigt-wandregal-30381852/'},
  samla: {US: '/us/en/p/samla-box-clear-70102972/', DE: '/de/de/p/samla-box-transparent-70102972/'}
});

export function shoppingMarket(path) {
  if (typeof path !== 'string') return null;
  const normalized = collectorHtmlRe.test(path) ? path.slice(0, -5) : path;
  if (!paths.has(normalized) && !seriesPathRe.test(normalized)) return null;
  return normalized.startsWith('/de/') ? 'DE' : 'US';
}
export function isShoppingPath(path) {return shoppingMarket(path) !== null;}
export function shoppingItemAllowed(item, market) {
  if (typeof item !== 'string') return false;
  const exact = Object.hasOwn(SHOPPING_EXACT_ITEMS, item) ? SHOPPING_EXACT_ITEMS[item] : null;
  return ['US', 'DE'].includes(market) && (SHOPPING_IDS.includes(item) || !!exact) && (!exact || market === exact.market);
}
export function shoppingTupleAllowed({path, event, merchant, item, placement}) {
  const market = shoppingMarket(path);
  if (!shoppingItemAllowed(item, market) || !SHOPPING_PLACEMENTS.includes(placement)) return false;
  if (event === 'affiliate_click') return Object.hasOwn(SHOPPING_EXACT_ITEMS, item) &&
    market === SHOPPING_EXACT_ITEMS[item].market && merchant === SHOPPING_EXACT_ITEMS[item].merchant;
  return event === 'shopping_official_click' && (item === 'my-bestie' ? merchant === 'sonnyangelstore.com' :
    Object.hasOwn(ikeaPaths, item) && merchant === 'ikea.com');
}
// Read-only compatibility check for stored fixed tuples across root market transitions.
export function readShoppingTupleAllowed(tuple) {
  if (!tuple || typeof tuple !== 'object') return false;
  return shoppingTupleAllowed(tuple);
}
export function encodeShoppingRef({merchant, item, placement}) {return `s1|${merchant}|${item}|${placement}`;}
export const SHOPPING_TUPLES = Object.freeze([...new Set([...SHOPPING_IDS, ...SHOPPING_EXACT_IDS])].flatMap(item => SHOPPING_PLACEMENTS.map(placement => {
  const exact = Object.hasOwn(SHOPPING_EXACT_ITEMS, item) ? SHOPPING_EXACT_ITEMS[item] : null;
  const event = exact ? 'affiliate_click' : 'shopping_official_click';
  const merchant = exact ? exact.merchant : item === 'my-bestie' ? 'sonnyangelstore.com' : 'ikea.com';
  return Object.freeze({event, merchant, item, placement, ref: encodeShoppingRef({merchant, item, placement})});
})));

// Only fixed tuples are decoded. Legacy affiliate records have unknown item/placement.
export function decodeShoppingRef(event, path, ref) {
  if (['', 'shopping_compare'].includes(event)) return ref === '' ? {merchant: '', item: '', placement: ''} : null;
  if (event === 'affiliate_click' && ['amazon.com', 'amazon.de', 'unknown'].includes(ref))
    return {merchant: ref, item: 'unknown', placement: 'unknown'};
  const tuple = SHOPPING_TUPLES.find(candidate => candidate.ref === ref && candidate.event === event);
  return tuple && readShoppingTupleAllowed({path, ...tuple}) ? {merchant: tuple.merchant, item: tuple.item, placement: tuple.placement} : null;
}

function merchantURL(value) {
  try {
    const url = new URL(value);
    if (url.protocol !== 'https:' || url.username || url.password || url.port) return null;
    return {url, host: url.hostname.replace(/^www\./, '')};
  } catch {return null;}
}

// Browser links are checked against the fixed product/local-market contract.
export function shoppingLinkPayload({p, href, item, placement, affiliate = false, official = false}) {
  const market = shoppingMarket(p), target = merchantURL(href);
  if (!market || !target || affiliate === official) return null;
  const {url, host} = target, hasMetadata = item !== undefined || placement !== undefined;
  if (affiliate) {
    const expectedHost = market === 'DE' ? 'amazon.de' : 'amazon.com', tag = market === 'DE' ? 'getecoback-21' : 'ecoback0d-20';
    if (host !== expectedHost || url.searchParams.getAll('tag').length !== 1 || url.searchParams.get('tag') !== tag) return null;
    if (!hasMetadata) return {p, e: 'affiliate_click', r: 'https://' + host};
    if (!shoppingTupleAllowed({path: p, event: 'affiliate_click', merchant: host, item, placement}) ||
        url.pathname.replace(/\/$/, '') !== '/dp/' + SHOPPING_EXACT_ITEMS[item].asin) return null;
    return {p, e: 'affiliate_click', r: 'https://' + host, item, placement};
  }
  if (!shoppingTupleAllowed({path: p, event: 'shopping_official_click', merchant: host, item, placement}) || url.search || url.hash) return null;
  const correctPath = item === 'my-bestie' ? '/en/products/mybestiecase2' : ikeaPaths[item][market];
  if (url.pathname !== correctPath) return null;
  return {p, e: 'shopping_official_click', r: 'https://' + host + (host === 'ikea.com' ? market === 'DE' ? '/de/de/' : '/us/en/' : ''), item, placement};
}

// Server admission for the optional bounded labels. Never accept an arbitrary
// metadata string, product URL, unknown field or partial item/placement pair.
export function shoppingMeasurement(body) {
  const market = shoppingMarket(body?.p);
  if (!market || Object.keys(body).some(key => !['p', 'e', 'r', 'item', 'placement'].includes(key))) return null;
  if (body.e === 'shopping_compare') return body.r === '' && !Object.hasOwn(body, 'item') && !Object.hasOwn(body, 'placement') ? {ref: ''} : null;
  const target = merchantURL(body.r);
  if (!target || !shoppingTupleAllowed({path: body.p, event: body.e, merchant: target.host, item: body.item, placement: body.placement})) return null;
  const {url, host} = target;
  const expectedPath = host === 'ikea.com' ? market === 'DE' ? '/de/de/' : '/us/en/' : '/';
  if (url.pathname !== expectedPath || url.search || url.hash) return null;
  return {ref: encodeShoppingRef({merchant: host, item: body.item, placement: body.placement})};
}
