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
      if (url === 'https://video2text.co/llms.txt') {
        return new Response('<!doctype html><html><body>404 Not Found</body></html>', {
          status: 404,
          headers: { 'Content-Type': 'text/html' },
        });
      }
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
                  selector: 'img.hero-banner',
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
  assert.equal(data.hasNativeLlmsTxt, false);
  assert.equal(data.topSelector, 'img.hero-banner');
  assert.match(data.topCriterion, /WCAG 2\.2 AA/);
  assert.equal(summarizeSiteReadyAudit({ bareHost: 'a.com', origin: 'https://a.com' }, {}), null);
}

// 2. Test sr-mcp-telemetry bounded enum validation, DNT/GPC exclusions, CI separation, web_funnel & 7-day window
{
  const rows = new Map();
  const webRows = new Map();
  const mockDb = {
    prepare(sql) {
      return {
        bind(...args) {
          return {
            async run() {
              if (sql.includes('INSERT INTO sr_mcp_telemetry')) {
                const key = args.join('|');
                rows.set(key, (rows.get(key) || 0) + 1);
              } else if (sql.includes('INSERT INTO sr_web_telemetry')) {
                const key = args.join('|');
                webRows.set(key, (webRows.get(key) || 0) + 1);
              }
              return { success: true };
            },
            async all() {
              const [startDay, endDay] = args;
              if (sql.includes('FROM sr_web_telemetry')) {
                const results = [];
                for (const [key, calls] of webRows.entries()) {
                  const [day, stage, tier, utm_bucket, outcome, traffic_class] = key.split('|');
                  if (day >= startDay && day <= endDay) {
                    results.push({ day, stage, tier, utm_bucket, outcome, traffic_class, calls });
                  }
                }
                return { results };
              }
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
        clientSignal: 'user_agent:node_runtime',
      }),
    }),
    env,
  });
  await postMcpEvent({
    request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        surface: 'web_funnel',
        stage: 'checkout_start',
        tier: 'starter',
        utmBucket: 'email_s30',
        outcome: 'ok',
        trafficClass: 'external_unverified',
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
  assert.equal(rep.webFunnel.externalCheckoutStartsOk, 1);
  assert.equal(rep.webFunnel.byUtmBucket.email_s30, 1);
}

// 3. Test cmo-outreach-dispatch auth guard, S-Tier 1-to-1 filter, SHA-256 idempotency & zero-PII output
{
  const { handleOutreachDispatch } = await import('../functions/api/cmo-outreach-dispatch.js');
  const secret = 's'.repeat(40);
  const logStore = [];
  const subsRows = [
    { id: 1, name: 'Video2Text', url: 'https://video2text.co', email: 'founder@video2text.co', note: 'Free 30m', created: '2026-12-08' },
    { id: 2, name: 'Bulk Spam 1', url: 'https://spam1.ai', email: 'bot@spam1.ai', note: '', created: '2026-12-08' },
    { id: 3, name: 'Bulk Spam 2', url: 'https://spam2.ai', email: 'bot@spam1.ai', note: '', created: '2026-12-08' },
  ];
  const mockDb = {
    prepare(sql) {
      return {
        bind(...args) {
          return {
            async all() {
              if (sql.includes('FROM pilot_outreach_log')) return { results: [...logStore] };
              return { results: [] };
            },
            async run() {
              if (sql.includes('INSERT OR IGNORE INTO pilot_outreach_log')) {
                logStore.push({
                  email_sha256: args[0],
                  host: args[1],
                  campaign: args[2],
                  status: args[3],
                  sent_at: new Date().toISOString(),
                });
              }
              return { success: true };
            },
          };
        },
        async all() {
          if (sql.includes('FROM submissions')) return { results: subsRows };
          return { results: [] };
        },
        async run() {
          return { success: true };
        },
      };
    },
  };

  const unauth = await handleOutreachDispatch({
    request: new Request('https://baipiaoji.com/api/cmo-outreach-dispatch', { method: 'POST' }),
    env: { HITS: mockDb, ADS_WATCH_SECRET: secret, RESEND_API_KEY: 're_mock123' },
  });
  assert.equal(unauth.status, 401);

  let resendCalls = 0;
  const firstRun = await handleOutreachDispatch({
    request: new Request('https://baipiaoji.com/api/cmo-outreach-dispatch', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ maxBatch: 10 }),
    }),
    env: { HITS: mockDb, ADS_WATCH_SECRET: secret, RESEND_API_KEY: 're_mock123' },
    fetchImpl: async (url, init) => {
      assert.equal(url, 'https://api.resend.com/emails');
      const payload = JSON.parse(init.body);
      assert.deepEqual(payload.to, ['founder@video2text.co']);
      resendCalls += 1;
      return new Response(JSON.stringify({ id: 'msg_1' }), { status: 200 });
    },
  });
  const firstJson = await firstRun.json();
  assert.equal(firstJson.ok, true);
  assert.equal(firstJson.sent, 1);
  assert.equal(resendCalls, 1);
  assert.equal(JSON.stringify(firstJson).includes('founder@'), false);
  assert.deepEqual(firstJson.domainsDispatched, ['video2text.co']);

  // Second run must send 0 due to SHA-256 idempotency
  const secondRun = await handleOutreachDispatch({
    request: new Request('https://baipiaoji.com/api/cmo-outreach-dispatch', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ maxBatch: 10 }),
    }),
    env: { HITS: mockDb, ADS_WATCH_SECRET: secret, RESEND_API_KEY: 're_mock123' },
    fetchImpl: async () => {
      throw new Error('must not resend already logged founder');
    },
  });
  const secondJson = await secondRun.json();
  assert.equal(secondJson.sent, 0);
  assert.equal(secondJson.alreadySentTotal, 1);
}

console.log('PASS: preflight-preview, sr-mcp-telemetry & cmo-outreach-dispatch unit tests');
