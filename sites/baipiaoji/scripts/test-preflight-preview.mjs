import assert from 'node:assert/strict';
import { handlePreflightPreview, summarizeSiteReadyAudit } from '../functions/api/preflight-preview.js';
import {
  MEASUREMENT_STARTED_ON,
  onRequestGet as getMcpReport,
  onRequestPost as postMcpEvent,
} from '../functions/api/sr-mcp-telemetry.js';

// 1. Test preflight-preview SSRF & URL guard + upstream summary sanitization
{
  const badRes = await handlePreflightPreview(
    new Request('https://baipiaoji.com/api/preflight-preview?url=http://127.0.0.1:8080/admin'),
    async () => {
      throw new Error('fetch must not be called for loopback IPs');
    }
  );
  assert.equal(badRes.status, 400);

  const okRes = await handlePreflightPreview(
    new Request('https://baipiaoji.com/api/preflight-preview?url=https://video2text.co/app?secret=1'),
    async (url, init) => {
      assert.equal(url, 'https://siteready.agiscorecard.com/api/audit');
      const sent = JSON.parse(init.body);
      // Must strip path & query secrets, sending only clean origin
      assert.equal(sent.url, 'https://video2text.co');
      return new Response(
        JSON.stringify({
          preview: {
            llmsTxtPreview: { linkCount: 14 },
            wcagPreview: {
              passedChecks: 4,
              totalChecks: 6,
              issueCounts: { errors: 3, warnings: 1 },
              sampleIssues: [
                {
                  wcagCriterion: 'WCAG 2.2 AA 1.1.1 Non-text Content',
                  message: '3 <img> elements are missing alt attributes.',
                },
              ],
            },
          },
        }),
        { status: 200, headers: { 'Content-Type': 'application/json' } }
      );
    }
  );
  assert.equal(okRes.status, 200);
  const data = await okRes.json();
  assert.equal(data.ok, true);
  assert.equal(data.host, 'video2text.co');
  assert.equal(data.passedChecks, 4);
  assert.equal(data.totalChecks, 6);
  assert.equal(data.errorCount, 3);
  assert.equal(data.linkCount, 14);
  assert.match(data.topCriterion, /WCAG 2\.2 AA/);
  assert.equal(summarizeSiteReadyAudit({ bareHost: 'a.com', origin: 'https://a.com' }, {}), null);
}

// 2. Test sr-mcp-telemetry bounded enum validation, DNT/GPC exclusions, CI separation & 7-day window
{
  const rows = new Map();
  const mockDb = {
    prepare(sql) {
      return {
        bind(...args) {
          return {
            async run() {
              if (sql.includes('INSERT INTO sr_mcp_telemetry')) {
                const key = args.join('|');
                rows.set(key, (rows.get(key) || 0) + 1);
              }
              return { success: true };
            },
            async all() {
              const [startDay, endDay] = args;
              const results = [];
              for (const [key, calls] of rows.entries()) {
                const [day, tool, outcome, traffic_class, client_signal] = key.split('|');
                if (day >= startDay && day <= endDay) {
                  results.push({ day, tool, outcome, traffic_class, client_signal, calls });
                }
              }
              return { results };
            },
          };
        },
        async run() {
          return { success: true };
        },
      };
    },
  };
  const env = { HITS: mockDb };

  // Privacy DNT exclusion writes 0 rows
  const dntRes = await postMcpEvent({
    request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
      method: 'POST',
      headers: { DNT: '1', 'Content-Type': 'application/json' },
      body: JSON.stringify({
        tool: 'audit_site_readiness',
        outcome: 'ok',
        trafficClass: 'external_unverified',
        clientSignal: 'client_info:cursor',
      }),
    }),
    env,
  });
  assert.equal((await dntRes.json()).recorded, false);
  assert.equal(rows.size, 0);

  // Rejects unexpected PII / URL fields
  const piiRes = await postMcpEvent({
    request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        tool: 'audit_site_readiness',
        outcome: 'ok',
        trafficClass: 'external_unverified',
        clientSignal: 'client_info:cursor',
        url: 'https://customer-secret.com',
      }),
    }),
    env,
  });
  assert.equal(piiRes.status, 400);
  assert.equal(rows.size, 0);

  // Records valid bounded external & CI events separately
  await postMcpEvent({
    request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        tool: 'audit_site_readiness',
        outcome: 'ok',
        trafficClass: 'external_unverified',
        clientSignal: 'client_info:cursor',
      }),
    }),
    env,
  });
  await postMcpEvent({
    request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        tool: 'initialize',
        outcome: 'ok',
        trafficClass: 'ci_probe',
        clientSignal: 'unknown',
      }),
    }),
    env,
  });

  const repRes = await getMcpReport({
    request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry?days=7'),
    env,
  });
  assert.equal(repRes.status, 200);
  const rep = await repRes.json();
  assert.equal(rep.ok, true);
  assert.equal(rep.measurementStartedOn, MEASUREMENT_STARTED_ON);
  assert.equal(rep.totals.externalUnverifiedCalls, 1);
  assert.equal(rep.totals.ciProbeCallsExcludedFromBusiness, 1);
  assert.equal(rep.externalBreakdown.byTool.audit_site_readiness, 1);
  assert.equal(rep.externalBreakdown.byClientSignal['client_info:cursor'], 1);
}

console.log('PASS: preflight-preview & sr-mcp-telemetry unit tests');
