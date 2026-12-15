import test from 'node:test';
import assert from 'node:assert/strict';
import worker from '../src/worker.js';
import { CURATED_TOOL_NAMES, CURATED_RESOURCES, CURATED_PROMPTS } from '../src/mcp-curated.mjs';
import { MODERN_MCP_VERSION } from '../src/mcp-protocol.mjs';

const CURATED_URL = 'https://getecoback.com/mcp/v1?profile=curated';
const FULL_URL = 'https://getecoback.com/mcp/v1';

function mockEnv() {
  const inserts = [];
  const env = {
    EVENTS: {
      prepare(sql) {
        return {
          bind(...args) {
            return {
              async run() {
                inserts.push({ sql, args });
                return { success: true };
              },
            };
          },
        };
      },
    },
    ASSETS: {
      async fetch(req) {
        const p = new URL(req.url).pathname;
        if (p === '/guide/btu-rechner.html') {
          return new Response('<!doctype html><html><body>BTU</body></html>', {
            status: 200,
            headers: { 'content-type': 'text/html; charset=utf-8' },
          });
        }
        if (p === '/SKILL.md') {
          return new Response('# EcoBack Skill', {
            status: 200,
            headers: { 'content-type': 'text/markdown; charset=utf-8' },
          });
        }
        return new Response('not found', { status: 404 });
      },
    },
  };
  return { env, inserts };
}

async function rpc(url, body, headers = {}, env = mockEnv().env) {
  const req = new Request(url, {
    method: 'POST',
    headers: { 'content-type': 'application/json', 'user-agent': 'Cursor/2.0', ...headers },
    body: JSON.stringify(body),
  });
  const res = await worker.fetch(req, env, { waitUntil() {}, passThroughOnException() {} });
  return { status: res.status, json: await res.json(), headers: res.headers };
}

async function modernRpc(url, id, method, params = {}, extraHeaders = {}, env = mockEnv().env) {
  const name = method === 'tools/call' ? params.name
    : method === 'resources/read' ? params.uri
    : method === 'prompts/get' ? params.name : undefined;
  const body = {
    jsonrpc: '2.0',
    id,
    method,
    params: {
      ...params,
      _meta: {
        'io.modelcontextprotocol/protocolVersion': MODERN_MCP_VERSION,
        'io.modelcontextprotocol/clientCapabilities': {},
        'io.modelcontextprotocol/clientInfo': { name: 'cursor-vscode', version: '1.0' },
      },
    },
  };
  const headers = {
    'MCP-Protocol-Version': MODERN_MCP_VERSION,
    'Mcp-Method': method,
    ...(name ? { 'Mcp-Name': name } : {}),
    ...extraHeaders,
  };
  return rpc(url, body, headers, env);
}

test('curated initialize advertises tools, resources, prompts and v1.25.0 without breaking full profile', async () => {
  const initCurated = await rpc(CURATED_URL, {
    jsonrpc: '2.0',
    id: 1,
    method: 'initialize',
    params: { protocolVersion: '2025-11-25', capabilities: {}, clientInfo: { name: 'claude-code', version: '1.0' } },
  });
  assert.equal(initCurated.status, 200);
  assert.deepEqual(initCurated.json.result.capabilities, { tools: {}, resources: {}, prompts: {} });
  assert.equal(initCurated.json.result.serverInfo.version, '1.25.0');
  assert.match(initCurated.json.result.instructions, /14 flagship/i);

  const initFull = await rpc(FULL_URL, {
    jsonrpc: '2.0',
    id: 2,
    method: 'initialize',
    params: { protocolVersion: '2025-11-25', capabilities: {}, clientInfo: { name: 'probe', version: '1.0' } },
  });
  assert.deepEqual(initFull.json.result.capabilities, { tools: {} });
});

test('curated tools/list returns exactly 14 tools with full MCP 2026 read-only annotations', async () => {
  const { status, json } = await rpc(CURATED_URL, { jsonrpc: '2.0', id: 3, method: 'tools/list', params: {} });
  assert.equal(status, 200);
  const tools = json.result.tools;
  assert.equal(tools.length, 14);
  assert.equal(json.result.nextCursor, undefined);
  const names = tools.map(t => t.name);
  for (const expected of [...CURATED_TOOL_NAMES, 'ecoback_werkzeug_finden', 'ecoback_werkzeug_ausfuehren']) {
    assert.ok(names.includes(expected), `missing curated tool ${expected}`);
  }
  for (const t of tools) {
    assert.equal(t.annotations?.readOnlyHint, true, `${t.name} readOnlyHint`);
    assert.equal(t.annotations?.destructiveHint, false, `${t.name} destructiveHint`);
    assert.equal(t.annotations?.idempotentHint, true, `${t.name} idempotentHint`);
    assert.equal(t.annotations?.openWorldHint, false, `${t.name} openWorldHint`);
    assert.ok(typeof t.annotations?.title === 'string' && t.annotations.title.length > 5, `${t.name} title`);
  }
});

test('curated resources/list & resources/read serve 4 non-commercial offline evidence sheets', async () => {
  const listed = await rpc(CURATED_URL, { jsonrpc: '2.0', id: 4, method: 'resources/list', params: {} });
  assert.equal(listed.json.result.resources.length, 4);
  for (const res of CURATED_RESOURCES) {
    const read = await modernRpc(CURATED_URL, 5, 'resources/read', { uri: res.uri });
    assert.equal(read.status, 200);
    const body = read.json.result.contents[0];
    assert.equal(body.uri, res.uri);
    assert.ok(body.text.length > 100);
    assert.doesNotMatch(body.text, /amazon\.|amzn\.|tag=getecoback-21/i, `${res.uri} must contain zero affiliate links`);
  }
  const missing = await modernRpc(CURATED_URL, 6, 'resources/read', { uri: 'ecoback://nonexistent' });
  assert.equal(missing.status, 400);
  assert.equal(missing.json.error.code, -32602);
});

test('curated prompts/list & prompts/get serve 6 bilingual workflow prompts under modern and legacy protocol', async () => {
  const listed = await modernRpc(CURATED_URL, 7, 'prompts/list', {});
  assert.equal(listed.status, 200);
  assert.equal(listed.json.result.prompts.length, 6);
  for (const p of CURATED_PROMPTS) {
    const args = p.name === 'ersatzteil-typenschild-check' ? { geraet_typenschild: 'Miele Compact C2' } : {};
    const got = await modernRpc(CURATED_URL, 8, 'prompts/get', { name: p.name, arguments: args });
    assert.equal(got.status, 200, `prompt ${p.name}`);
    assert.equal(got.json.result.messages.length, 1);
    assert.doesNotMatch(got.json.result.messages[0].content.text, /amazon\.|tag=getecoback-21/i);
  }
  const missingArg = await modernRpc(CURATED_URL, 9, 'prompts/get', { name: 'ersatzteil-typenschild-check', arguments: {} });
  assert.equal(missingArg.status, 400);
  assert.equal(missingArg.json.error.code, -32602);
});

test('curated tools/call executes direct tools & runner fallback with non-commercial interactive_url and telemetry isolation', async () => {
  const { env, inserts } = mockEnv();

  // Direct curated expanded tool call
  const direct = await modernRpc(
    CURATED_URL,
    10,
    'tools/call',
    { name: 'fenster_oberflaeche_taucheck', arguments: { room_c: 20, room_rh_pct: 60, surface_c: 10 } },
    {},
    env
  );
  assert.equal(direct.status, 200);
  assert.equal(direct.json.result.isError, false);
  const iUrl = direct.json.result.structuredContent.interactive_url;
  assert.ok(iUrl && iUrl.startsWith('https://getecoback.com/'), 'interactive_url must point to getecoback.com');
  assert.doesNotMatch(JSON.stringify(direct.json.result), /amazon\.|amzn\.|tag=getecoback-21/i);
  assert.equal(inserts.length, 1);
  const meta = JSON.parse(inserts[0].args[1]);
  assert.equal(meta.mcp_profile, 'curated');
  assert.equal(meta.tool, 'fenster_oberflaeche_taucheck');

  // Direct curated legacy tool call
  const legacyDirect = await rpc(
    CURATED_URL,
    { jsonrpc: '2.0', id: 11, method: 'tools/call', params: { name: 'heizleistung_watt', arguments: { qm: 15, daemmung: 'mittel' } } },
    { dnt: '1' },
    env
  );
  assert.equal(legacyDirect.status, 200);
  assert.match(legacyDirect.json.result.structuredContent.interactive_url, /infrarotheizung-watt-rechner\.html/);
  assert.equal(inserts.length, 1, 'DNT: 1 must suppress telemetry writes');

  // Runner delegation to any of the 2,030+ tools via ecoback_werkzeug_ausfuehren
  const viaRunner = await rpc(
    CURATED_URL,
    {
      jsonrpc: '2.0',
      id: 12,
      method: 'tools/call',
      params: { name: 'ecoback_werkzeug_ausfuehren', arguments: { name: 'duschdurchfluss_messen', eingaben: { litres: 2.25, seconds: 15 } } },
    },
    { 'x-probe': '1' },
    env
  );
  assert.equal(viaRunner.status, 200);
  assert.equal(viaRunner.json.result.isError, false);
  assert.equal(inserts.length, 1, 'X-Probe: 1 must suppress telemetry writes');

  // Reject unlisted non-curated tool called directly without runner
  const directUnknown = await modernRpc(
    CURATED_URL,
    13,
    'tools/call',
    { name: 'duschdurchfluss_messen', arguments: { litres: 2.25, seconds: 15 } },
    {},
    env
  );
  assert.equal(directUnknown.status, 400);
  assert.equal(directUnknown.json.error.code, -32602);
});

test('serveAsset attaches RFC 8288 Link headers on HTML guides and serves /SKILL.md cleanly', async () => {
  const { env } = mockEnv();
  const htmlRes = await worker.fetch(new Request('https://getecoback.com/guide/btu-rechner.html'), env, { waitUntil() {} });
  assert.equal(htmlRes.status, 200);
  const link = htmlRes.headers.get('link') || '';
  assert.match(link, /<https:\/\/getecoback\.com\/guide\/btu-rechner\.md>; rel="alternate"; type="text\/markdown"/);
  assert.match(link, /<\/\.well-known\/ai-catalog\.json>; rel="ai-catalog"/);
  assert.equal(htmlRes.headers.get('vary'), 'Accept');

  const skillRes = await worker.fetch(new Request('https://getecoback.com/SKILL.md'), env, { waitUntil() {} });
  assert.equal(skillRes.status, 200);
  assert.equal(skillRes.headers.get('content-type'), 'text/markdown; charset=utf-8');
  assert.equal(skillRes.headers.get('x-robots-tag'), null);
});
