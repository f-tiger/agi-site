import { mcpHeaders } from '../../lib/mcp-transport.mjs';

const LIMIT = 32 * 1024;
const REPLACEMENT = 'https://thedollscout.com/mcp';
const MESSAGE = 'TDS Home Tools MCP (/api/home-mcp) has been retired. Connect to https://thedollscout.com/mcp for Doll Scout collecting tools.';

const plainObject = value => value && typeof value === 'object' && !Array.isArray(value);
const validId = id => typeof id === 'string' || Number.isSafeInteger(id);

async function parseRequestId(request) {
  if (Number(request.headers.get('content-length')) > LIMIT) return { tooLarge: true, id: null };
  const reader = request.body?.getReader();
  if (!reader) return { tooLarge: false, id: null };
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let length = 0;
  let text = '';
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      length += value.byteLength;
      if (length > LIMIT) {
        await reader.cancel().catch(() => {});
        return { tooLarge: true, id: null };
      }
      text += decoder.decode(value, { stream: true });
    }
    const parsed = JSON.parse(text + decoder.decode());
    const id = plainObject(parsed) && Object.hasOwn(parsed, 'id') && validId(parsed.id) ? parsed.id : null;
    return { tooLarge: false, id };
  } catch {
    return { tooLarge: false, id: null };
  } finally {
    reader.releaseLock();
  }
}

export async function onRequest(context) {
  const { request } = context;
  const { allowed, headers: corsHeaders } = mcpHeaders(request);
  const headers = {
    ...corsHeaders,
    'cache-control': 'no-store',
    'x-content-type-options': 'nosniff',
    'x-robots-tag': 'noindex, nofollow',
  };
  if (!allowed) return new Response('Origin not allowed', { status: 403, headers });
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers });
  if (request.method === 'HEAD') {
    return new Response(null, {
      status: 410,
      statusText: 'Gone',
      headers: { ...headers, 'content-type': 'application/json; charset=utf-8' },
    });
  }
  if (request.method === 'POST') {
    const { tooLarge, id } = await parseRequestId(request);
    if (tooLarge) return new Response('Request too large', { status: 413, headers });
    return new Response(JSON.stringify({
      jsonrpc: '2.0',
      id,
      status: 'mcp_opt_out',
      error: {
        code: -32010,
        message: MESSAGE,
        data: { status: 'mcp_opt_out', endpoint: '/api/home-mcp', replacement: REPLACEMENT },
      },
    }), {
      status: 410,
      statusText: 'Gone',
      headers: { ...headers, 'content-type': 'application/json; charset=utf-8' },
    });
  }
  return new Response(JSON.stringify({
    status: 'mcp_opt_out',
    endpoint: '/api/home-mcp',
    replacement: REPLACEMENT,
    message: MESSAGE,
  }), {
    status: 410,
    statusText: 'Gone',
    headers: { ...headers, 'content-type': 'application/json; charset=utf-8' },
  });
}
