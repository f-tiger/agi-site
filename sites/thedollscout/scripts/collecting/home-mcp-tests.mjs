import { TDS_HOME_TOOL_COUNT } from '../../collector-assets/tds-suite/service.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import { onRequest } from '../../functions/api/home-mcp.js';
import { onRequest as onCollectorRequest } from '../../functions/mcp.js';
import { MODERN_MCP_PROTOCOL, TDS_MCP_PROTOCOLS } from '../../lib/mcp-transport.mjs';
import { TDS_TOOLS, runTdsTool } from '../../collector-assets/tds-suite/index.mjs';
import { WORKFLOW_TOOLS } from '../../collector-assets/tds-suite/collector-workflows.mjs';
import { HOME_TOOLS } from '../../collector-assets/tds-suite/home-purchase.mjs';
import { matchesInputSchema } from '../../lib/mcp-input-schema.mjs';

const url = 'https://thedollscout.com/api/home-mcp';
const request = (method, options = {}, env = {}, waitUntil) =>
  onRequest({ request: new Request(url, { method, ...options }), env, waitUntil });

test('the browser suite retains valid, distinct tools whose examples produce structured outputs locally', () => {
  assert.equal(TDS_TOOLS.length, TDS_HOME_TOOL_COUNT);
  assert.equal(WORKFLOW_TOOLS.length, 200);
  assert.equal(HOME_TOOLS.length, 800);
  assert.equal(new Set(TDS_TOOLS.map(tool => tool.name)).size, TDS_HOME_TOOL_COUNT);
  assert.equal(new Set(TDS_TOOLS.map(tool => tool.slug)).size, TDS_HOME_TOOL_COUNT);
  for (const tool of TDS_TOOLS) {
    for (const language of ['de','en','zh']) {
      assert.equal(typeof tool.title[language], 'string', tool.name);
      assert.ok(tool.title[language].trim(), tool.name);
      assert.ok(tool.description[language].trim(), tool.name);
    }
    assert.equal(tool.inputSchema.type, 'object', tool.name);
    assert.equal(tool.inputSchema.additionalProperties, false, tool.name);
    assert.ok(matchesInputSchema(tool.example, tool.inputSchema), tool.name);
    for (const language of ['de','en','zh']) {
      const output = runTdsTool(tool.name, tool.examples?.[language] ?? tool.example, language);
      assert.ok(output && typeof output === 'object' && !Array.isArray(output), tool.name);
      assert.ok(Object.keys(output).length > 0, tool.name);
      const value = JSON.parse(JSON.stringify(output));
      assert.deepEqual(value, output, tool.name);
    }
  }
});

test('/api/home-mcp is retired with HTTP 410 Gone, noindex, nofollow, mcp_opt_out and JSON-RPC -32010', async () => {
  const written = [];
  const env = { HITS: { prepare: () => ({ bind: (...fields) => ({ run: async () => { written.push(fields); } }) }) } };

  const getRes = await request('GET', {}, env);
  assert.equal(getRes.status, 410);
  assert.equal(getRes.headers.get('x-robots-tag'), 'noindex, nofollow');
  assert.equal(getRes.headers.get('cache-control'), 'no-store');
  const getBody = await getRes.json();
  assert.equal(getBody.status, 'mcp_opt_out');
  assert.equal(getBody.replacement, 'https://thedollscout.com/mcp');

  const headRes = await request('HEAD', {}, env);
  assert.equal(headRes.status, 410);
  assert.equal(headRes.headers.get('x-robots-tag'), 'noindex, nofollow');

  assert.equal((await request('GET', { headers: { origin: 'https://unrelated.example' } })).status, 403);
  const preflight = await request('OPTIONS', { headers: { origin: 'https://chatgpt.com' } });
  assert.equal(preflight.status, 204);
  assert.equal(preflight.headers.get('access-control-allow-origin'), 'https://chatgpt.com');
  assert.equal(preflight.headers.get('x-robots-tag'), 'noindex, nofollow');

  for (const method of ['initialize', 'tools/list', 'tools/call', 'server/discover']) {
    const postRes = await request('POST', {
      headers: { 'content-type': 'application/json', origin: 'https://chatgpt.com' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 42, method, params: {} }),
    }, env);
    assert.equal(postRes.status, 410, method);
    assert.equal(postRes.headers.get('x-robots-tag'), 'noindex, nofollow');
    assert.equal(postRes.headers.get('cache-control'), 'no-store');
    const postBody = await postRes.json();
    assert.equal(postBody.jsonrpc, '2.0');
    assert.equal(postBody.id, 42);
    assert.equal(postBody.status, 'mcp_opt_out');
    assert.equal(postBody.error.code, -32010);
    assert.equal(postBody.error.data.status, 'mcp_opt_out');
  }

  const malformed = await request('POST', { body: '{' }, env);
  assert.equal(malformed.status, 410);
  const malformedBody = await malformed.json();
  assert.equal(malformedBody.id, null);
  assert.equal(malformedBody.status, 'mcp_opt_out');
  assert.equal(malformedBody.error.code, -32010);

  assert.equal((await request('POST', { body: 'x'.repeat(33000) }, env)).status, 413);
  assert.equal(written.length, 0, 'Retired home MCP must never write telemetry rows');
});

test('collector MCP (/mcp) preserves 2026 negotiation, cross-origin refusal and full tool execution', async () => {
  const address = 'https://thedollscout.com/mcp';
  const sample = { name: 'secret_pull_probability', arguments: { oddsN: 72, boxes: 12 } };
  const records = [];
  const env = { HITS: { prepare: () => ({ bind: (...fields) => ({ run: async () => records.push(fields) }) }) } };
  const origin = 'https://chatgpt.com';
  const metadata = {
    'io.modelcontextprotocol/protocolVersion': MODERN_MCP_PROTOCOL,
    'io.modelcontextprotocol/clientCapabilities': {},
    'io.modelcontextprotocol/clientInfo': { name: 'Cursor', version: 'private-version' },
  };
  const post = (method, params = {}, extra = {}, withMeta = true) => onCollectorRequest({
    env,
    request: new Request(address, {
      method: 'POST',
      headers: {
        origin, 'Mcp-Protocol-Version': MODERN_MCP_PROTOCOL, 'Mcp-Method': method,
        'user-agent': 'Codex/1.0 private-agent', ...(params.name ? { 'Mcp-Name': params.name } : {}), ...extra,
      },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method, params: withMeta ? { ...params, _meta: metadata } : params }),
    }),
  });

  const discovery = await (await post('server/discover')).json();
  assert.deepEqual(discovery.result.supportedVersions, TDS_MCP_PROTOCOLS);
  assert.equal(discovery.result.resultType, 'complete');
  assert.equal(discovery.result.cacheScope, 'private');
  assert.equal(discovery.result.ttlMs, 0);
  assert.ok((await (await post('tools/list')).json()).result.tools.length);
  for (const [response, code] of [
    [await post('tools/list', {}, {}, false), -32602],
    [await post('tools/call', sample, { 'Mcp-Name': 'wrong' }), -32020],
  ]) {
    assert.equal(response.status, 400);
    assert.equal((await response.json()).error.code, code);
  }
  const denied = await post('tools/call', sample, { 'x-analytics-consent': 'denied' });
  assert.equal(denied.status, 200);
  assert.equal((await denied.json()).result.resultType, 'complete');
  assert.equal(records.length, 0);
  const successful = await (await post('tools/call', sample)).json();
  assert.notEqual(successful.result.isError, true);
  assert.equal(records.length, 1);
  assert.equal(records[0][2], 'client_info:cursor');
  assert.equal(JSON.stringify(records).includes('private'), false);
  const options = await onCollectorRequest({ env, request: new Request(address, { method: 'OPTIONS', headers: { origin } }) });
  assert.equal(options.status, 204);
  assert.equal(options.headers.get('access-control-allow-origin'), origin);
  assert.match(options.headers.get('access-control-allow-headers'), /x-analytics-consent/i);
  const foreign = await onCollectorRequest({ env, request: new Request(address, { method: 'OPTIONS', headers: { origin: 'https://unrelated.example' } }) });
  assert.equal(foreign.status, 403);
  assert.equal(foreign.headers.get('access-control-allow-origin'), null);
});
