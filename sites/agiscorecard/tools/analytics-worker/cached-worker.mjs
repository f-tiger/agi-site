// Edge HTML cache wrapper for agiscorecard.com Worker.
// Keeps tools/analytics-worker/index.js (the MCP contract source tracked by
// tools/verify-mcp-semver.mjs) byte-for-byte untouched while caching clean,
// anonymous, unshielded GET 200 text/html responses in caches.default.
import worker from './index.js';
import {ACTIVE_HTML_CACHE_CONTROL, withEdgeHtmlCache} from '../../../../tools/fleet/edge-html-cache.mjs';

export default {
  ...worker,
  async fetch(request, env, ctx) {
    return withEdgeHtmlCache(
      request,
      ctx,
      () => worker.fetch(request, env, ctx),
      {cacheControl: ACTIVE_HTML_CACHE_CONTROL, cacheKeyPrefix: 'agi-html-v1'},
    );
  },
};
