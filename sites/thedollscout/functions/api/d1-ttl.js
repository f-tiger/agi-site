import { handleD1TtlRequest } from '../../../../tools/fleet/d1-ttl-worker.mjs';

export async function onRequest(ctx) {
  return handleD1TtlRequest(ctx.request, ctx.env, 'dollscout-events', ctx.env?.HITS);
}
