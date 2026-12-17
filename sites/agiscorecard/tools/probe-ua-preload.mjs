// Post-deploy CI preload: attaches FleetAnalyticsProbe/1.0 User-Agent on bare Node fetch()
// calls to agiscorecard.com so Cloudflare Bot Fight Mode on shared GitHub runner IPs
// does not challenge post-deploy verification scripts with 403.
const origFetch = globalThis.fetch;
if (typeof origFetch === 'function') {
  globalThis.fetch = function patchedProbeFetch(input, init) {
    try {
      const rawUrl = typeof input === 'string' ? input : input instanceof URL ? input.href : input?.url || '';
      const host = rawUrl ? new URL(rawUrl).hostname.toLowerCase() : '';
      if (host === 'agiscorecard.com' || host.endsWith('.agiscorecard.com')) {
        const headers = new Headers(input instanceof Request ? input.headers : undefined);
        if (init?.headers) {
          for (const [k, v] of new Headers(init.headers).entries()) headers.set(k, v);
        }
        const existingUa = headers.get('user-agent') || '';
        if (!existingUa) {
          headers.set('user-agent', 'FleetAnalyticsProbe/1.0 (agi-deploy-verify)');
        } else if (!existingUa.includes('FleetAnalyticsProbe/1.0')) {
          headers.set('user-agent', `${existingUa} FleetAnalyticsProbe/1.0`);
        }
        return origFetch.call(this, input, { ...init, headers });
      }
    } catch {
      // Fall through to unmodified fetch on any non-standard URL input.
    }
    return origFetch.call(this, input, init);
  };
}
