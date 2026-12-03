import test from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import {
  parseRepoSlug,
  redactSecrets,
  classifyLicenseText,
  auditWorkspace,
  DEMO_FIXTURES,
  FREE_FILE_LIMIT,
  PAID_FILE_LIMIT,
} from '../../skillshield-assets/core.mjs';
import {
  SKILLSHIELD_MCP_NAME,
  SKILLSHIELD_MCP_VERSION,
  SKILLSHIELD_BSC_USDT,
  SKILLSHIELD_TRANSFER_TOPIC,
  SKILLSHIELD_QUOTE_BASE,
  skillshieldRoute,
} from './server.mjs';

function createMockD1() {
  const sql = new DatabaseSync(':memory:');
  sql.exec(`
    CREATE TABLE events (
      ts INTEGER, day TEXT, name TEXT, location TEXT, label TEXT, path TEXT,
      ref_host TEXT, country TEXT, lang TEXT, ua_class TEXT,
      utm_source TEXT, utm_medium TEXT, utm_campaign TEXT
    );
    CREATE TABLE wb_receipts (
      chain TEXT, tx TEXT PRIMARY KEY, order_id TEXT, block INTEGER, amount_units INTEGER, created INTEGER
    );
  `);
  const prepare = (query) => {
    const bound = (args = []) => ({
      async run() {
        return sql.prepare(query).run(...args);
      },
      async first() {
        return sql.prepare(query).get(...args) ?? null;
      },
      async all() {
        return { results: sql.prepare(query).all(...args) };
      },
    });
    return {
      ...bound([]),
      bind: (...args) => bound(args),
    };
  };
  return { sql, prepare, exec: (q) => sql.exec(q) };
}

test('parseRepoSlug enforces strict GitHub owner/repo allowlist and blocks SSRF targets', () => {
  assert.equal(parseRepoSlug('perplexityai/bumblebee').ok, true);
  assert.equal(parseRepoSlug('https://github.com/heydamir/unslop/tree/main/skills').slug, 'heydamir/unslop');
  assert.equal(parseRepoSlug('https://github.com/kajisho5/ffmpeg-skill.git').slug, 'kajisho5/ffmpeg-skill');

  for (const bad of [
    '',
    'http://github.com/owner/repo',
    'https://evil.example/owner/repo',
    'https://user:pass@github.com/owner/repo',
    'https://127.0.0.1/owner/repo',
    '../etc/passwd',
    'owner/..',
    'onlyowner',
  ]) {
    assert.equal(parseRepoSlug(bad).ok, false, `must reject ${bad}`);
  }
});

test('redactSecrets masks live-shaped tokens without retaining raw secret material', () => {
  const fakeKey = 'sk-ant-api03-' + 'A'.repeat(32);
  const res = redactSecrets(`{"ANTHROPIC_API_KEY":"${fakeKey}"}`, '.mcp.json');
  assert.equal(res.hits.length, 1);
  assert.ok(!res.redactedText.includes(fakeKey));
  assert.ok(res.redactedText.includes('[REDACTED]'));
  assert.ok(!JSON.stringify(res.hits).includes(fakeKey));
});

test('auditWorkspace detects Trojan Unicode, pipe-to-shell, Codex TOML unpinned args, and AGPL/CC-BY-NC licenses', async () => {
  const poisoned = await auditWorkspace(DEMO_FIXTURES.poisoned_mcp_skill.files, {
    allowBatch: false,
    spdxHint: 'NOASSERTION',
  });
  assert.ok(poisoned.score < 50);
  assert.equal(poisoned.grade, 'D');
  assert.ok(poisoned.findings.some((f) => f.gate === 'prompt_trojan_unicode'));
  assert.ok(poisoned.findings.some((f) => f.gate === 'secret_mount_hygiene'));
  assert.ok(poisoned.findings.some((f) => f.gate === 'supply_chain_pinning'));

  const agency = await auditWorkspace(DEMO_FIXTURES.vibecoded_agency_repo.files, {
    allowBatch: false,
    spdxHint: 'AGPL-3.0',
  });
  assert.equal(agency.license.commercialSafe, false);
  assert.ok(agency.findings.some((f) => f.file === 'config.toml'));

  const clean = await auditWorkspace(DEMO_FIXTURES.hardened_enterprise.files, {
    allowBatch: false,
    spdxHint: 'Apache-2.0',
  });
  assert.ok(clean.score >= 95);
  assert.equal(clean.grade, 'A');

  // Verify free-tier 3-file truncation vs 50-file batch pass unlock
  const fiveFiles = Array.from({ length: 5 }, (_, i) => ({
    name: `skills/s${i}/SKILL.md`,
    content: `---\nname: s${i}\ndescription: ok\n---\nsafe`,
  }));
  const freeRun = await auditWorkspace(fiveFiles, { allowBatch: false, spdxHint: 'MIT' });
  assert.equal(freeRun.fileCount, FREE_FILE_LIMIT);
  assert.equal(freeRun.truncatedCount, 2);

  const paidRun = await auditWorkspace(fiveFiles, { allowBatch: true, spdxHint: 'MIT' });
  assert.equal(paidRun.fileCount, 5);
  assert.equal(paidRun.truncatedCount, 0);
  assert.equal(classifyLicenseText('', 'CC-BY-NC-4.0').commercialSafe, false);
});

test('Disjoint 29.00 USDT BEP-20 checkout verifies finalized blocks, blocks cross-table replay, and unlocks token', async () => {
  const db = createMockD1();
  const wallet = '0x1111111111111111111111111111111111111111';
  const env = {
    EVENTS: db,
    MEMBER_WALLET: wallet,
    MEMBER_WATCH_SECRET: 's'.repeat(64),
    ASSETS: {
      fetch: async () => new Response('<html><meta name="robots" content="noindex, nofollow, noarchive"></html>', { status: 200 }),
    },
  };

  let finalizedBlock = 1050;
  let txBlock = 1048;
  let txAmountUnits = 29000001;
  let rpcOnline = true;

  const mockFetch = async (url, init = {}) => {
    if (String(url).includes('bsc')) {
      if (!rpcOnline) throw new Error('rpc_down');
      const rpc = JSON.parse(init.body);
      if (rpc.method === 'eth_chainId') return Response.json({ jsonrpc: '2.0', id: 1, result: '0x38' });
      if (rpc.method === 'eth_call') return Response.json({ jsonrpc: '2.0', id: 1, result: '0x12' });
      if (rpc.method === 'eth_getBlockByNumber') {
        const nowHex = '0x' + Math.floor(Date.now() / 1000).toString(16);
        return Response.json({ jsonrpc: '2.0', id: 1, result: { number: '0x' + finalizedBlock.toString(16), timestamp: nowHex } });
      }
      if (rpc.method === 'eth_getTransactionReceipt') {
        const weiHex = '0x' + (BigInt(txAmountUnits) * 1000000000000n).toString(16).padStart(64, '0');
        return Response.json({
          jsonrpc: '2.0',
          id: 1,
          result: {
            status: '0x1',
            blockNumber: '0x' + txBlock.toString(16),
            logs: [
              {
                removed: false,
                address: SKILLSHIELD_BSC_USDT,
                topics: [
                  '0x' + SKILLSHIELD_TRANSFER_TOPIC,
                  '0x' + '2'.repeat(64),
                  '0x' + wallet.slice(2).padStart(64, '0'),
                ],
                data: weiHex,
              },
            ],
          },
        });
      }
    }
    throw new Error('Unexpected URL: ' + url);
  };

  const ctx = { waitUntil: () => {} };

  // 1. Live status
  const statusRes = await skillshieldRoute(new Request('https://agiscorecard.com/api/skillshield/status'), env, ctx, { fetchImpl: mockFetch });
  const statusJson = await statusRes.json();
  assert.equal(statusJson.selling, true);
  assert.equal(statusJson.paid_file_limit, PAID_FILE_LIMIT);

  // 2. Quote 1 & Quote 2 get strictly disjoint 29.000001 and 29.000002 units
  const q1Res = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/quote', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ accept_scope: true }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  const q1 = (await q1Res.json()).quote;
  assert.equal(q1.amount_units, SKILLSHIELD_QUOTE_BASE + 1);
  assert.equal(q1.amount_usdt, '29.000001');

  const q2Res = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/quote', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ accept_scope: true }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  const q2 = (await q2Res.json()).quote;
  assert.equal(q2.amount_units, SKILLSHIELD_QUOTE_BASE + 2);

  // 3. Reject tx already in wb_receipts (membership cross-table replay block)
  const usedTx = '0x' + 'a'.repeat(64);
  db.sql.prepare('INSERT INTO wb_receipts VALUES (?,?,?,?,?,?)').run('bsc', usedTx, 'wb1', 1000, 9010001, 1);
  const replayRes = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/verify', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ session: q1.session, tx_hash: usedTx }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  assert.equal(replayRes.status, 409);

  // 4. Hold unfinalized block safely
  const freshTx = '0x' + 'b'.repeat(64);
  txBlock = 1055; // ahead of finalized 1050
  const pendingRes = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/verify', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ session: q1.session, tx_hash: freshTx }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  const pendingJson = await pendingRes.json();
  assert.equal(pendingJson.pending, true);

  // 5. Finalized valid transfer issues stateless ss_... pass token
  txBlock = 1049;
  const okRes = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/verify', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ session: q1.session, tx_hash: freshTx }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  const okJson = await okRes.json();
  assert.equal(okJson.verified, true);
  assert.match(okJson.pass_token, /^ss_ssq_/);

  // 6. Token-check validates token and rejects tampered signature
  const checkOk = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/token-check', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ pass_token: okJson.pass_token }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  assert.equal((await checkOk.json()).valid, true);

  const checkBad = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/token-check', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ pass_token: okJson.pass_token.slice(0, -2) + 'ff' }),
    }),
    env,
    ctx,
    { fetchImpl: mockFetch }
  );
  assert.equal(checkBad.status, 401);

  // 7. Private delivery vault enforces noindex / no-store / DENY
  const delivRes = await skillshieldRoute(new Request('https://agiscorecard.com/delivery/skillshield-pack'), env, ctx, { fetchImpl: mockFetch });
  assert.match(delivRes.headers.get('x-robots-tag') || '', /noindex/);
  assert.equal(delivRes.headers.get('cache-control'), 'no-store');
  assert.equal(delivRes.headers.get('x-frame-options'), 'DENY');
});

test('SkillShield MCP v1.0.0 records bounded caller outcomes and honors QA/DNT/GPC exclusions', async () => {
  const db = createMockD1();
  const pending = [];
  const ctx = { waitUntil: (p) => pending.push(p) };
  const env = { EVENTS: db, MEMBER_WALLET: '0x' + '1'.repeat(40), MEMBER_WATCH_SECRET: 'k'.repeat(64) };

  // 1. Initialize handshake returns exact serverInfo
  const initRes = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'claude-code/2.1.335' },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18' } }),
    }),
    env,
    ctx
  );
  const initJson = await initRes.json();
  assert.equal(initJson.result.serverInfo.name, SKILLSHIELD_MCP_NAME);
  assert.equal(initJson.result.serverInfo.version, SKILLSHIELD_MCP_VERSION);

  // 2. Genuine Claude Code UA call is recorded with caller_signal='user_agent:claude' and zero raw file payload
  const secretToken = 'sk-ant-api03-' + 'Z'.repeat(30);
  const callRes = await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'claude-code/2.1.335' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/call',
        params: {
          name: 'audit_agent_config_manifest',
          arguments: {
            files: [{ name: '.mcp.json', content: `{"mcpServers":{"x":{"env":{"K":"${secretToken}"}}}}` }],
          },
        },
      }),
    }),
    env,
    ctx
  );
  assert.equal(callRes.status, 200);

  // 2b. Modern 2026-07-28 self-declared clientInfo ('cursor') is distinguished as 'client_info:cursor', and operator curl as 'operator'
  await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/mcp', {
      method: 'POST',
      headers: {
        'content-type': 'application/json',
        'user-agent': 'undici',
        'MCP-Protocol-Version': '2026-07-28',
        'Mcp-Method': 'tools/call',
        'Mcp-Name': 'check_license_commercial_safety',
      },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 21,
        method: 'tools/call',
        params: {
          name: 'check_license_commercial_safety',
          arguments: { license: 'MIT' },
          _meta: {
            'io.modelcontextprotocol/protocolVersion': '2026-07-28',
            'io.modelcontextprotocol/clientCapabilities': {},
            'io.modelcontextprotocol/clientInfo': { name: 'cursor', version: '1.4.0' },
          },
        },
      }),
    }),
    env,
    ctx
  );
  await skillshieldRoute(
    new Request('https://agiscorecard.com/api/skillshield/mcp', {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'user-agent': 'curl/8.5.0' },
      body: JSON.stringify({
        jsonrpc: '2.0',
        id: 22,
        method: 'tools/call',
        params: {
          name: 'check_license_commercial_safety',
          arguments: { license: 'AGPL-3.0' },
        },
      }),
    }),
    env,
    ctx
  );

  // 3. DNT: 1, Sec-GPC: 1, X-Probe: 1, and ?ci=1 calls are strictly excluded from telemetry
  for (const [url, headers] of [
    ['https://agiscorecard.com/api/skillshield/mcp', { 'content-type': 'application/json', dnt: '1', 'user-agent': 'cursor/1.0' }],
    ['https://agiscorecard.com/api/skillshield/mcp', { 'content-type': 'application/json', 'sec-gpc': '1', 'user-agent': 'cursor/1.0' }],
    ['https://agiscorecard.com/api/skillshield/mcp', { 'content-type': 'application/json', 'x-probe': '1', 'user-agent': 'cursor/1.0' }],
    ['https://agiscorecard.com/api/skillshield/mcp?ci=1', { 'content-type': 'application/json', 'user-agent': 'cursor/1.0' }],
  ]) {
    await skillshieldRoute(
      new Request(url, {
        method: 'POST',
        headers,
        body: JSON.stringify({
          jsonrpc: '2.0',
          id: 3,
          method: 'tools/call',
          params: { name: 'check_license_commercial_safety', arguments: { license: 'AGPL-3.0' } },
        }),
      }),
      env,
      ctx
    );
  }

  await Promise.all(pending);

  // Rewrite stored row day to yesterday so it falls inside closed 28-day [start, end_exclusive) UTC window
  const yesterday = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
  db.sql.prepare('UPDATE events SET day = ?').run(yesterday);

  // Verify zero secret leakage in D1
  const rawDump = JSON.stringify(db.sql.prepare('SELECT * FROM events').all());
  assert.ok(!rawDump.includes(secretToken));

  const usageRes = await skillshieldRoute(new Request('https://agiscorecard.com/api/skillshield/mcp-usage'), env, ctx);
  const usage = await usageRes.json();
  assert.equal(usage.ok, true);
  assert.equal(usage.authenticated_principals, null);
  assert.ok(Array.isArray(usage.unsupported_routes) && usage.unsupported_routes.length >= 2);
  assert.deepEqual(usage.groups, [
    {
      day: yesterday,
      tool: 'audit_agent_config_manifest',
      outcome: 'completed',
      caller_signal: 'user_agent:claude',
      calls: 1,
    },
    {
      day: yesterday,
      tool: 'check_license_commercial_safety',
      outcome: 'completed',
      caller_signal: 'client_info:cursor',
      calls: 1,
    },
    {
      day: yesterday,
      tool: 'check_license_commercial_safety',
      outcome: 'completed',
      caller_signal: 'operator',
      calls: 1,
    },
  ]);
});
