// Cache only successful aggregates. Never cache orders, credentials, partial failures or writes.
export const DEFAULT_TTL_SECONDS = 1800;

const pending = new Map();

export async function cachedAggregate(ctx, compute, cache = globalThis.caches?.default, options = {}) {
  const {request}=ctx;
  if (!cache || !request || request.headers.has('x-probe')) return compute();
  const {
    ttl = DEFAULT_TTL_SECONDS,
    cachePath = null,
    headerName = 'x-tds-aggregate-cache',
    privateResponse = false,
    shouldCache = null,
  } = options || {};
  const url=new URL(request.url);
  if (cachePath) url.pathname = cachePath;
  url.search='';
  const key=new Request(url.toString(),{method:'GET'});
  try {
    const hit=await cache.match(key);
    if(hit){
      const out=new Response(hit.body,hit);
      out.headers.set(headerName,'hit');
      if(privateResponse)out.headers.set('cache-control','private, no-store');
      return out;
    }
  } catch {}
  const respond = (raw) => {
    const out = raw.clone();
    if (privateResponse && out.ok && out.headers.get(headerName) === 'miss') {
      out.headers.set('cache-control', 'private, no-store');
    }
    return out;
  };
  if (pending.has(key.url)) return respond(await pending.get(key.url));
  const work = (async () => {
    const response=await compute();
    if (!response.ok) return response;
    if (shouldCache) {
      let cacheable = false;
      try { cacheable = Boolean(await shouldCache(response.clone())); } catch {}
      if (!cacheable) {
        const out = new Response(response.body, response);
        out.headers.set(headerName, 'bypass');
        return out;
      }
    }
    const out=new Response(response.body,response);
    const existingCC=response.headers.get('cache-control')||'';
    out.headers.set('cache-control',/^public,\s*max-age=\d+\b/i.test(existingCC)?existingCC:`public, max-age=${ttl}`);
    out.headers.set(headerName,'miss');
    const save=cache.put(key,out.clone()).catch(()=>{});
    if(typeof ctx.waitUntil==='function')ctx.waitUntil(save);else await save;
    return out;
  })();
  pending.set(key.url, work);
  try { return respond(await work); } finally { pending.delete(key.url); }
}
