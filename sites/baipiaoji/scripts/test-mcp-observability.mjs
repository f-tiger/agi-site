import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { onRequestGet as mcpGet, onRequestPost as mcpPost } from '../functions/api/mcp.js';
import { onRequestGet as usageGet } from '../functions/api/mcp-usage.js';
import {
  buildUsagePayload,
  classifyCallerClass,
  classifyClientSignal,
  computeArgShape,
  isExcludedFromMcpObs,
  recordMcpObsRow,
} from '../functions/api/_mcp-observability.js';

function createSqliteD1() {
  const sqlDb = new DatabaseSync(':memory:');
  sqlDb.exec('CREATE TABLE hits (d TEXT, path TEXT, lang TEXT, country TEXT, ref TEXT, ev TEXT)');
  return {
    sqlDb,
    prepare(sql) {
      return {
        _params: [],
        bind(...params) {
          this._params = params;
          return this;
        },
        async all() {
          return { results: sqlDb.prepare(sql).all(...this._params) };
        },
        async run() {
          sqlDb.prepare(sql).run(...this._params);
          return { success: true };
        },
      };
    },
  };
}

function createMockAssets() {
  const sampleTools = [
    {
      slug: 'kimi',
      name: 'Kimi',
      tagline: 'Long-context chat',
      category: 'chat',
      tags: ['Free tier'],
      works_in_china: true,
      fully_free: false,
      limits: { quota: 'Free chat', wall: 'Rate limit', source: 'https://kimi.moonshot.cn', checked: '2026-12-20' },
    },
  ];
  return {
    async fetch(url) {
      const p = new URL(String(url)).pathname;
      if (p.includes('tools')) return new Response(JSON.stringify(sampleTools), { status: 200 });
      if (p.includes('limits')) return new Response(JSON.stringify(sampleTools), { status: 200 });
      return new Response(JSON.stringify([]), { status: 200 });
    },
  };
}

test('GET /api/mcp stays HTTP 405 stateless JSON-RPC', async () => {
  const res = await mcpGet({ request: new Request('https://baipiaoji.com/api/mcp', { method: 'GET' }) });
  assert.equal(res.status, 405);
});

test('DNT/GPC/QA/probe exclusions drop telemetry before storage', () => {
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp', { headers: { dnt: '1' } })), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp', { headers: { 'sec-gpc': '1' } })), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp', { headers: { 'x-probe': '1' } })), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp', { headers: { 'x-qa-skip-telemetry': '1' } })), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp?__qa=1')), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp?ci=1')), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp?__probe=1')), true);
  assert.equal(isExcludedFromMcpObs(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'Cursor/1.0' } })), false);
});

test('caller classification, signal attribution, and shape-only zero-value hashing', () => {
  assert.equal(classifyCallerClass(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'bpj-ci-selfcheck/1.0' } })), 'ci');
  assert.equal(classifyCallerClass(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'curl/8.5.0' } })), 'operator');
  assert.equal(classifyCallerClass(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'MCPWatch/1.0' } })), 'indexer');
  assert.equal(classifyCallerClass(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'Cursor/1.0' } })), 'other');

  assert.equal(
    classifyClientSignal(
      new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'custom-client' } }),
      { params: { clientInfo: { name: 'claude-desktop', version: '1.0' } } }
    ),
    'client_info:claude'
  );
  assert.equal(
    classifyClientSignal(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'Cursor/1.0' } }), {}),
    'user_agent:cursor'
  );
  assert.equal(
    classifyClientSignal(new Request('https://baipiaoji.com/api/mcp', { headers: { 'user-agent': 'CustomInternalTool/1.0' } }), {}),
    'unknown'
  );

  const toolsByName = new Map([
    ['search_ai_tools', { inputSchema: { properties: { query: {}, category: {}, lang: {} } } }],
  ]);
  const s1 = computeArgShape('search_ai_tools', { query: 'secret-customer-input-A', lang: 'en', ignored_extra: 'nope' }, toolsByName);
  const s2 = computeArgShape('search_ai_tools', { query: 'different-customer-input-B', lang: 'zh' }, toolsByName);
  const s3 = computeArgShape('search_ai_tools', { category: 'video' }, toolsByName);
  assert.ok(s1.startsWith('s:'));
  assert.equal(s1, s2, 'arg_shape must depend strictly on schema keys, never on customer argument values');
  assert.notEqual(s1, s3);
  assert.equal(computeArgShape('search_ai_tools', {}, toolsByName), 'z');
});

test('GET /api/mcp-usage returns graceful exposed:true zero payload on freshly empty DB (no table yet)', async () => {
  const d1 = createSqliteD1();
  const res = await usageGet({
    request: new Request('https://baipiaoji.com/api/mcp-usage?days=28'),
    env: { HITS: d1 },
  });
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.ok, true);
  assert.equal(body.exposed, true);
  assert.equal(body.authenticated_principals, 0);
  assert.equal(body.mcp.variety, 'shape_only');
  assert.equal(body.mcp.calls, 0);
  assert.equal(body.mcp.demand_callers, 0);
  assert.ok(body.disclosures.signal_attribution && body.disclosures.historical_gap);
});

test('POST /api/mcp records bounded shape-only rows without raw customer values and GET /api/mcp-usage aggregates cleanly', async () => {
  const d1 = createSqliteD1();
  const assets = createMockAssets();
  const pending = [];
  const waitUntil = (p) => pending.push(p);
  const secretQuery = 'TOP_SECRET_CUSTOMER_PROMPT_999';

  // 1. Legitimate IDE call (recorded)
  const r1 = await mcpPost({
    request: new Request('https://baipiaoji.com/api/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'Cursor/1.0' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        method: 'tools/call',
        params: { name: 'search_ai_tools', arguments: { query: secretQuery, lang: 'en' } },
      }),
    }),
    env: { HITS: d1, ASSETS: assets },
    waitUntil,
  });
  assert.equal(r1.status, 200);

  // 2. DNT=1 call (must be excluded)
  await mcpPost({
    request: new Request('https://baipiaoji.com/api/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'Cursor/1.0', dnt: '1' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/call',
        params: { name: 'search_ai_tools', arguments: { query: 'excluded' } },
      }),
    }),
    env: { HITS: d1, ASSETS: assets },
    waitUntil,
  });

  // 3. Operator curl call (recorded in operator class, not other)
  await mcpPost({
    request: new Request('https://baipiaoji.com/api/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'curl/8.5.0' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 3, method: 'tools/list', params: {} }),
    }),
    env: { HITS: d1, ASSETS: assets },
    waitUntil,
  });

  await Promise.all(pending.splice(0));

  // Verify zero secret retention in bpj_mcp_obs_daily
  const rows = d1.sqlDb.prepare('SELECT * FROM bpj_mcp_obs_daily').all();
  assert.equal(rows.length, 2, 'only 2 non-excluded rows recorded');
  assert.ok(!JSON.stringify(rows).includes(secretQuery), 'raw customer input must never enter bpj_mcp_obs_daily');

  // Backdate rows into yesterday's closed UTC window and add multi-day demand caller fixture
  const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  d1.sqlDb.prepare('UPDATE bpj_mcp_obs_daily SET day = ?').run(yesterday);

  // Add a genuine demand caller across 5 distinct closed days with 12 calls and 4 shapes
  for (let dOff = 1; dOff <= 5; dOff++) {
    const dayStr = new Date(Date.now() - dOff * 86400000).toISOString().slice(0, 10);
    for (let k = 0; k < 2; k++) {
      await recordMcpObsRow(d1, {
        day: dayStr,
        tool: 'compare_free_tiers',
        outcome: 'ok',
        callerClass: 'other',
        clientSignal: 'client_info:claude',
        argShape: `s:shp00${(dOff + k) % 4}`,
      });
    }
  }

  const res = await usageGet({
    request: new Request('https://baipiaoji.com/api/mcp-usage?days=28'),
    env: { HITS: d1 },
  });
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.ok, true);
  assert.equal(body.exposed, true);
  assert.equal(body.mcp.calls, 12);
  assert.equal(body.mcp.operator, 1);
  assert.equal(body.mcp.other, 11);
  assert.equal(body.mcp.with_args, 11);
  assert.equal(body.mcp.demand_callers, 1);
  assert.equal(body.caller_signal_classes.authenticated_principal, 0);
  assert.equal(body.caller_signal_classes.self_declared_client, 10);
  assert.equal(body.caller_signal_classes.ua_heuristic, 1);
  assert.equal(body.caller_signal_classes.unknown, 1);

  // DB unavailable must return 503 + no-store
  const errRes = await usageGet({
    request: new Request('https://baipiaoji.com/api/mcp-usage?days=28'),
    env: {},
  });
  assert.equal(errRes.status, 503);
  assert.equal(errRes.headers.get('cache-control'), 'no-store');
});

test('POST /api/mcp never stores raw UA/PII/secrets in ANY D1 table and drops ALL writes on all 7 exclusions', async () => {
  const baseD1 = createSqliteD1();
  const recorded = [];
  const spyD1 = {
    sqlDb: baseD1.sqlDb,
    prepare(sql) {
      const stmt = baseD1.prepare(sql);
      return {
        _params: [],
        bind(...params) {
          this._params = params;
          stmt.bind(...params);
          return this;
        },
        async all() {
          recorded.push({ op: 'all', sql, params: [...this._params] });
          return stmt.all();
        },
        async run() {
          recorded.push({ op: 'run', sql, params: [...this._params] });
          return stmt.run();
        },
      };
    },
  };
  const assets = createMockAssets();
  const pending = [];
  const waitUntil = (p) => pending.push(p);
  const hostileUA = 'CustomApp/2.0 (alice@corp.com; creem_live_secret123; Bearer xyz)';

  const normalCalls = [
    { jsonrpc: '2.0', id: 10, method: 'tools/call', params: { name: 'search_ai_tools', arguments: { query: 'kimi', lang: 'en' } } },
    { jsonrpc: '2.0', id: 11, method: 'resources/read', params: { uri: 'baipiaoji://limits' } },
    { jsonrpc: '2.0', id: 12, method: 'prompts/get', params: { name: 'audit-my-ai-stack', arguments: { tools: 'kimi' } } },
    { jsonrpc: '2.0', id: 13, method: 'tools/call', params: { name: 'check_commercial_use', arguments: { tool: 'kimi', lang: 'en' } } },
  ];

  for (const payload of normalCalls) {
    const res = await mcpPost({
      request: new Request('https://baipiaoji.com/api/mcp', {
        method: 'POST',
        headers: { 'content-type': 'application/json', 'user-agent': hostileUA },
        body: JSON.stringify(payload),
      }),
      env: { HITS: spyD1, ASSETS: assets },
      waitUntil,
    });
    assert.equal(res.status, 200);
  }
  await Promise.all(pending.splice(0));

  const boundText = JSON.stringify(recorded.map((r) => r.params));
  for (const forbidden of ['alice@corp.com', 'creem_live_secret123', 'Bearer xyz', 'CustomApp/2.0']) {
    assert.equal(boundText.includes(forbidden), false, `D1 bind() must never retain ${forbidden}`);
  }
  const hitRows = baseD1.sqlDb.prepare('SELECT path, ref FROM hits').all();
  assert.ok(hitRows.length >= 3, 'non-excluded resource/prompt/non-value tool hits recorded');
  for (const row of hitRows) {
    assert.equal(row.ref, 'unknown', `hostile unknown UA must collapse to allowlisted "unknown", got ${row.ref}`);
  }

  // Known IDE family UA still collapses strictly to allowlisted family bucket (zero email leak)
  await mcpPost({
    request: new Request('https://baipiaoji.com/api/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'Cursor/1.0 (alice@corp.com)' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 14, method: 'prompts/get', params: { name: 'audit-my-ai-stack', arguments: { tools: 'kimi' } } }),
    }),
    env: { HITS: spyD1, ASSETS: assets },
    waitUntil,
  });
  await Promise.all(pending.splice(0));
  const latestHit = baseD1.sqlDb.prepare('SELECT ref FROM hits').all().at(-1);
  assert.equal(latestHit.ref, 'user_agent:cursor');

  // Verify ALL 7 privacy/probe exclusions produce ZERO D1 writes across hits, bpj_mcp_obs_daily & bpj_mcp_value_daily
  recorded.length = 0;
  const exclusionCases = [
    { url: 'https://baipiaoji.com/api/mcp', headers: { dnt: '1' } },
    { url: 'https://baipiaoji.com/api/mcp', headers: { 'sec-gpc': '1' } },
    { url: 'https://baipiaoji.com/api/mcp', headers: { 'x-probe': '1' } },
    { url: 'https://baipiaoji.com/api/mcp', headers: { 'x-qa-skip-telemetry': '1' } },
    { url: 'https://baipiaoji.com/api/mcp?__probe=1', headers: {} },
    { url: 'https://baipiaoji.com/api/mcp?qa=1', headers: {} },
    { url: 'https://baipiaoji.com/api/mcp?ci=1', headers: {} },
  ];
  const probePayloads = [
    { jsonrpc: '2.0', id: 20, method: 'tools/call', params: { name: 'search_ai_tools', arguments: { query: 'kimi' } } },
    { jsonrpc: '2.0', id: 21, method: 'prompts/get', params: { name: 'audit-my-ai-stack', arguments: { tools: 'kimi' } } },
    { jsonrpc: '2.0', id: 22, method: 'tools/call', params: { name: 'check_commercial_use', arguments: { tool: 'kimi' } } },
    [{ jsonrpc: '2.0', id: 23, method: 'prompts/get', params: { name: 'audit-my-ai-stack', arguments: { tools: 'kimi' } } }],
  ];
  for (const ex of exclusionCases) {
    for (const payload of probePayloads) {
      const res = await mcpPost({
        request: new Request(ex.url, {
          method: 'POST',
          headers: { 'content-type': 'application/json', 'user-agent': 'Cursor/1.0', ...ex.headers },
          body: JSON.stringify(payload),
        }),
        env: { HITS: spyD1, ASSETS: assets },
        waitUntil,
      });
      assert.equal(res.status, 200);
    }
  }
  await Promise.all(pending.splice(0));
  const writeCalls = recorded.filter((r) => r.op === 'run' || /\b(?:INSERT|UPDATE|CREATE)\b/i.test(r.sql));
  assert.equal(writeCalls.length, 0, `expected 0 D1 writes under all 7 exclusions, got ${JSON.stringify(writeCalls)}`);
});

test('buildUsagePayload resists prototype-key corruption (toString, __proto__, constructor, valueOf)', () => {
  const payload = buildUsagePayload([
    { day: '2026-12-21', tool: 'toString', outcome: 'valueOf', caller_class: 'toString', client_signal: 'constructor', arg_shape: 'z', calls: 1 },
    { day: '2026-12-21', tool: '__proto__', outcome: 'ok', caller_class: '__proto__', client_signal: 'toString', arg_shape: 'z', calls: 1 },
    { day: '2026-12-21', tool: 'constructor', outcome: 'hasOwnProperty', caller_class: 'constructor', client_signal: '__proto__', arg_shape: 'z', calls: 1 },
  ], { days: 28, now: new Date('2026-12-22T00:00:00.000Z') });

  assert.equal(payload.by_caller_class.toString, undefined);
  assert.equal(payload.by_caller_class.other, 3);
  assert.equal(payload.by_tool.toString, 1);
  assert.equal(payload.by_tool['__proto__'], 1);
  assert.equal(typeof payload.by_outcome.valueOf, 'number');
  assert.equal(payload.by_outcome.valueOf, 1);
  assert.equal(typeof payload.by_client_signal.constructor, 'number');
  assert.equal(payload.by_client_signal.constructor, 1);
  const serialized = JSON.stringify(payload);
  assert.equal(serialized.includes('function '), false);
  assert.equal(serialized.includes('[object Object]'), false);
  const reparsed = JSON.parse(serialized);
  assert.equal(reparsed.by_caller_class.other, 3);
  assert.equal(reparsed.mcp.calls, 3);
});
