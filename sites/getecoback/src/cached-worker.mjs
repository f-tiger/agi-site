import {withMonitorOptOut} from '../../../tools/fleet/mcp-liveness-optout.mjs';
import {withFleetAccount} from '../../../tools/fleet-account/edge.mjs';
import worker from './worker.js';
import {laundryBookmarkRoute} from './laundry-bookmark.mjs';
import {laundrySignupIntentRoute} from './laundry-signup-intent.mjs';
import {createPulseCache} from './pulse-cache.mjs';
import {scannerResponse, shieldHtml} from '../../../tools/fleet-analytics/shield.mjs';
import {handleD1TtlRequest} from '../../../tools/fleet/d1-ttl-worker.mjs';
import {ACTIVE_HTML_CACHE_CONTROL, withEdgeHtmlCache} from '../../../tools/fleet/edge-html-cache.mjs';
const pulseCache = createPulseCache();
async function route(request, env, ctx) {
  if (new URL(request.url).pathname === '/api/d1-ttl') {
    return handleD1TtlRequest(request, env, 'ecoback-events', env?.EVENTS);
  }
  const intent = await laundrySignupIntentRoute(request,env);
  if (intent) return intent;
  const bookmark = await laundryBookmarkRoute(request);
  if (bookmark) return bookmark;
  return pulseCache(request, () => worker.fetch(request, env, ctx));
}
const fleetWrappedWorker = {
  ...worker,
  async fetch(request, env, ctx) {
    // Analytics Shield (2026-12-04): constant cacheable 404 for scanner paths, and
    // probe/automation/datacenter HTML keeps its GA4 loader tag but marked inert.
    const scanned = scannerResponse(request);
    if (scanned) return scanned;
    return shieldHtml(request, await route(request, env, ctx));
  }
};

const accountWrappedWorker = withFleetAccount(fleetWrappedWorker);
const edgeCachedWorker = {
  ...accountWrappedWorker,
  async fetch(request, env, ctx) {
    return withEdgeHtmlCache(
      request,
      ctx,
      () => accountWrappedWorker.fetch(request, env, ctx),
      {cacheControl: ACTIVE_HTML_CACHE_CONTROL, cacheKeyPrefix: 'eco-html-v1'},
    );
  },
};

export default withMonitorOptOut(edgeCachedWorker);
