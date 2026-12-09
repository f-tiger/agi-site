// Live CI preload: appends FleetAnalyticsProbe/1.0 to Node fetch() requests targeting
// baipiaoji.com so Cloudflare Bot Fight Mode on shared GitHub runner IPs skips challenges
// while preserving existing bpj-ci-selftest / bpj-ci-selfcheck exclusion tokens.
const origFetch = globalThis.fetch;
if (typeof origFetch === 'function') {
  globalThis.fetch = function patchedBpjProbeFetch(input, init) {
    try {
      const rawUrl = typeof input === 'string' ? input : input instanceof URL ? input.href : input?.url || '';
      const host = rawUrl ? new URL(rawUrl).hostname.toLowerCase() : '';
      if (host === 'baipiaoji.com' || host.endsWith('.baipiaoji.com')) {
        const headers = new Headers(input instanceof Request ? input.headers : undefined);
        if (init?.headers) {
          for (const [k, v] of new Headers(init.headers).entries()) headers.set(k, v);
        }
        const cur = headers.get('user-agent') || '';
        if (!cur) {
          headers.set('user-agent', 'FleetAnalyticsProbe/1.0 bpj-ci-selfcheck');
        } else if (!/FleetAnalyticsProbe\/1\.0|GPTBot|ClaudeBot/i.test(cur)) {
          headers.set('user-agent', `${cur} FleetAnalyticsProbe/1.0`);
        }
        return origFetch.call(this, input, { ...init, headers });
      }
    } catch {
      // Fall through to unmodified fetch on non-URL inputs.
    }
    return origFetch.call(this, input, init);
  };
}
