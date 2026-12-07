// Verify retired /api/home-mcp opt-out contract and active /mcp collecting server with the pinned MCP SDK.
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
import { SERVER as COLLECTOR_SERVER, TOOLS as COLLECTOR_TOOLS, PROTOCOL_VERSION } from '../../collector-assets/mcp-contract.mjs';
import { verifyMcpGrowth, verifyModernMcp } from '../collecting/verify-mcp-modern.mjs';

const root = new URL('../../', import.meta.url);
const require = createRequire(new URL('mcp/package.json', root));
const { Client } = require('@modelcontextprotocol/sdk/client/index.js');
const { StreamableHTTPClientTransport } = require('@modelcontextprotocol/sdk/client/streamableHttp.js');
const mode = process.argv.slice(2);
assert.ok(mode.length === 1 && ['--local', '--live'].includes(mode[0]), 'Use --local or --live.');
const live = mode[0] === '--live';
const origin = 'https://thedollscout.com';
const headers = { 'User-Agent': 'tds-home-ci-selfcheck-sdk/1.0', 'X-Probe': 'tds-home-mcp-release' };
const deadline = { timeout: 15_000 };
const endpointPath = '/api/home-mcp';

async function serveLocal() {
  const { onRequest: home } = await import('../../functions/api/home-mcp.js');
  const { onRequest: collecting } = await import('../../functions/mcp.js');
  const routes = new Map([[endpointPath, home], ['/mcp', collecting]]);
  assert.ok([...routes.values()].every(handler => typeof handler === 'function'), 'Call the real Pages handlers.');
  const env = { ASSETS: { fetch: async value => {
    const url = new URL(value);
    assert.equal(url.origin, origin);
    const file = new URL('.' + url.pathname, root);
    assert.ok(file.href.startsWith(root.href), 'Read assets within TDS only.');
    try {
      return new Response(await readFile(file), { headers: { 'content-type': 'application/json' } });
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
      return new Response('Missing asset', { status: 404 });
    }
  } } };
  const server = createServer(async (incoming, outgoing) => {
    try {
      const url = new URL(incoming.url, origin);
      const handler = routes.get(url.pathname);
      if (!handler) return outgoing.writeHead(404).end();
      const parts = [];
      let size = 0;
      for await (const part of incoming) {
        size += part.length;
        if (size > 65_536) return outgoing.writeHead(413).end();
        parts.push(part);
      }
      const request = new Request(url, {
        method: incoming.method,
        headers: incoming.headers,
        ...(!['GET', 'HEAD'].includes(incoming.method) ? { body: Buffer.concat(parts) } : {}),
      });
      const response = await handler({ request, env, waitUntil: () => {} });
      outgoing.writeHead(response.status, Object.fromEntries(response.headers));
      outgoing.end(Buffer.from(await response.arrayBuffer()));
    } catch (error) {
      outgoing.writeHead(500).end(String(error.message));
    }
  });
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  return server;
}

const server = live ? undefined : await serveLocal();
const base = live ? origin : 'http://127.0.0.1:' + server.address().port;

async function verifyRetiredHome() {
  const getRes = await fetch(new URL(endpointPath + '?ci=1', base), { headers, signal: AbortSignal.timeout(15_000) });
  assert.equal(getRes.status, 410);
  assert.equal(getRes.headers.get('x-robots-tag'), 'noindex, nofollow');
  const getBody = await getRes.json();
  assert.equal(getBody.status, 'mcp_opt_out');

  const postRes = await fetch(new URL(endpointPath + '?ci=1', base), {
    method: 'POST',
    headers: { ...headers, 'content-type': 'application/json' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 7, method: 'tools/list', params: {} }),
    signal: AbortSignal.timeout(15_000),
  });
  assert.equal(postRes.status, 410);
  assert.equal(postRes.headers.get('x-robots-tag'), 'noindex, nofollow');
  const postBody = await postRes.json();
  assert.equal(postBody.status, 'mcp_opt_out');
  assert.equal(postBody.error.code, -32010);
  return { status: 'mcp_opt_out', httpStatus: 410 };
}

async function verifyCollecting() {
  const transport = new StreamableHTTPClientTransport(new URL('/mcp?ci=1', base), {
    requestInit: { headers, redirect: 'error' },
    reconnectionOptions: { maxRetries: 0, initialReconnectionDelay: 1000, maxReconnectionDelay: 1000, reconnectionDelayGrowFactor: 1 },
  });
  const client = new Client({ name: 'tds-home-ci-selfcheck-sdk', version: '1.0.0' }, { capabilities: {} });
  try {
    await client.connect(transport, deadline);
    assert.equal(transport.protocolVersion, PROTOCOL_VERSION);
    assert.deepEqual(client.getServerVersion(), COLLECTOR_SERVER);
    const { tools } = await client.listTools({}, deadline);
    assert.deepEqual(tools.map(tool => tool.name).sort(), COLLECTOR_TOOLS.map(tool => tool.name).sort());
    const payloadBytes = Buffer.byteLength(JSON.stringify({ tools }), 'utf8');
    const approxTokens = Math.ceil(payloadBytes / 4);
    assert.ok(approxTokens <= 1800, `Expected slimmed tools/list <= 1800 tokens, got ~${approxTokens} (${payloadBytes} bytes)`);
    const result = await client.callTool({
      name: 'calculate_style_probability',
      arguments: { target: 'regular', regularStyles: 6, secretOddsN: 72, boxes: 12 },
    }, undefined, deadline);
    assert.notEqual(result.isError, true);
    assert.ok(Math.abs(result.structuredContent.probabilityPerBox - 71 / 432) < 1e-12);
    return { version: COLLECTOR_SERVER.version, tools: tools.length, payloadBytes, approxTokens };
  } finally {
    await client.close();
  }
}

try {
  const [home, collecting] = await Promise.all([verifyRetiredHome(), verifyCollecting()]);
  await Promise.all([
    verifyModernMcp(base, '/mcp', COLLECTOR_SERVER, {
      name: 'calculate_style_probability', arguments: { target: 'regular', regularStyles: 6, secretOddsN: 72, boxes: 12 },
    }),
    ...(live ? [verifyMcpGrowth(base)] : []),
  ]);
  console.log(JSON.stringify({ verification: 'tds_official_sdk_http_passed', target: live ? 'production' : 'local', home, collecting }));
} finally {
  if (server) await new Promise((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
}
