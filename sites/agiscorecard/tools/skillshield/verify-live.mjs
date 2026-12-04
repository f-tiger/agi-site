#!/usr/bin/env node
/**
 * Post-deploy live verifier for SkillShield on https://agiscorecard.com.
 * Uses QA/DNT/Probe headers so zero synthetic verification traffic enters analytics or MCP business counts.
 */
import assert from 'node:assert/strict';
import { SKILLSHIELD_MCP_NAME, SKILLSHIELD_MCP_VERSION, SKILLSHIELD_MCP_TOOLS } from './server.mjs';

const ORIGIN = 'https://agiscorecard.com';
const HEADERS = {
  'User-Agent': 'FleetAnalyticsProbe/1.0 (agi-site-deploy-selfcheck)',
  DNT: '1',
  'Sec-GPC': '1',
  'X-Probe': '1',
  'X-Agi-Probe': '1',
};
const EXPECTED_TOOLS = SKILLSHIELD_MCP_TOOLS.map((t) => t.name).sort();

async function verifyOnce() {
  for (const route of ['/skillshield', '/zh/skillshield']) {
    const res = await fetch(`${ORIGIN}${route}?ci=1`, { headers: HEADERS, redirect: 'manual', signal: AbortSignal.timeout(20000) });
    assert.equal(res.status, 200, `${route} HTTP status`);
    const html = await res.text();
    assert.ok(html.includes('SkillShield'), `${route} missing SkillShield heading`);
    assert.ok(html.includes('/analytics-assets/consent.mjs'), `${route} missing fleet GA4 consent loader`);
  }

  for (const mirror of ['/skillshield.md', '/zh/skillshield.md']) {
    const res = await fetch(`${ORIGIN}${mirror}?ci=1`, { headers: HEADERS, redirect: 'manual', signal: AbortSignal.timeout(20000) });
    assert.equal(res.status, 200, `${mirror} HTTP status`);
    assert.match(res.headers.get('x-robots-tag') || '', /noindex/, `${mirror} must carry noindex`);
  }

  const vault = await fetch(`${ORIGIN}/delivery/skillshield-pack?ci=1`, { headers: HEADERS, redirect: 'manual', signal: AbortSignal.timeout(20000) });
  assert.equal(vault.status, 200, 'private delivery vault HTTP status');
  assert.match(vault.headers.get('x-robots-tag') || '', /noindex/, 'private delivery vault must carry X-Robots-Tag: noindex');
  assert.equal(vault.headers.get('cache-control'), 'no-store', 'private delivery vault must carry no-store');

  const statusRes = await fetch(`${ORIGIN}/api/skillshield/status?ci=1`, { headers: HEADERS, signal: AbortSignal.timeout(20000) });
  assert.equal(statusRes.status, 200, '/api/skillshield/status HTTP 200');
  const statusJson = await statusRes.json();
  assert.equal(statusJson.ok, true);
  assert.equal(statusJson.configured, true, 'SkillShield checkout wallet/secret must be configured');

  const mcpRes = await fetch(`${ORIGIN}/api/skillshield/mcp?ci=1`, {
    method: 'POST',
    headers: { ...HEADERS, 'Content-Type': 'application/json' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'initialize', params: { protocolVersion: '2025-06-18' } }),
    signal: AbortSignal.timeout(20000),
  });
  assert.equal(mcpRes.status, 200, '/api/skillshield/mcp initialize HTTP 200');
  const mcpInit = await mcpRes.json();
  assert.equal(mcpInit?.result?.serverInfo?.name, SKILLSHIELD_MCP_NAME);
  assert.equal(mcpInit?.result?.serverInfo?.version, SKILLSHIELD_MCP_VERSION);

  const listRes = await fetch(`${ORIGIN}/api/skillshield/mcp?ci=1`, {
    method: 'POST',
    headers: { ...HEADERS, 'Content-Type': 'application/json' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 2, method: 'tools/list', params: {} }),
    signal: AbortSignal.timeout(20000),
  });
  const listJson = await listRes.json();
  const liveTools = (listJson?.result?.tools || []).map((t) => t.name).sort();
  assert.deepEqual(liveTools, EXPECTED_TOOLS, 'Live SkillShield MCP tools/list must match server.mjs');

  const usageRes = await fetch(`${ORIGIN}/api/skillshield/mcp-usage?ci=1`, { headers: HEADERS, signal: AbortSignal.timeout(20000) });
  assert.equal(usageRes.status, 200, '/api/skillshield/mcp-usage HTTP 200');
  assert.match(usageRes.headers.get('x-robots-tag') || '', /noindex/);
  const usageJson = await usageRes.json();
  assert.equal(usageJson.ok, true);
  assert.equal(usageJson.authenticated_principals, null);
  console.log(JSON.stringify({ ok: true, selling: statusJson.selling, mcpVersion: mcpInit.result.serverInfo.version, tools: liveTools }));
}

for (let attempt = 1; attempt <= 5; attempt++) {
  try {
    await verifyOnce();
    break;
  } catch (err) {
    if (attempt === 5) throw err;
    console.log(`Waiting for SkillShield edge propagation (attempt ${attempt}/5): ${err.message}`);
    await new Promise((r) => setTimeout(r, 6000));
  }
}
