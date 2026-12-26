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
      assert.match(String(init?.headers?.['User-Agent'] || ''), /baipiaoji-submit-preflight\/1\.0.*FleetAnalyticsProbe\/1\.0/);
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

// 2. Test sr-mcp-telemetry Isolate DDL lock, Cache API (TTL 1800s), handshake vs actual tool breakdown, DNT/GPC exclusions & web_funnel
{
  const { resetSrMcpTablesEnsuredForTests } = await import('../functions/api/sr-mcp-telemetry.js');
  resetSrMcpTablesEnsuredForTests();

  const rows = new Map();
  const webRows = new Map();
  let ddlCount = 0;
  let selectCount = 0;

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
              selectCount += 1;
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
          if (sql.includes('CREATE TABLE IF NOT EXISTS')) ddlCount += 1;
          return { success: true };
        },
      };
    },
  };

  const memStore = new Map();
  const prevCaches = globalThis.caches;
  globalThis.caches = {
    default: {
      async match(req) {
        const hit = memStore.get(req.url);
        return hit ? hit.clone() : undefined;
      },
      async put(req, res) {
        memStore.set(req.url, new Response(await res.text(), res));
      },
    },
  };

  try {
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

    // Record 4 events across handshake, actual tool, CI probe, and web_funnel:
    // Isolate DDL lock must run CREATE TABLE IF NOT EXISTS ONLY ONCE (2 tables = 2 DDL statements total)!
    await postMcpEvent({
      request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tool: 'initialize',
          outcome: 'ok',
          trafficClass: 'external_unverified',
          clientSignal: 'unknown',
        }),
      }),
      env,
    });
    await postMcpEvent({
      request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tool: 'tools/list',
          outcome: 'ok',
          trafficClass: 'external_unverified',
          clientSignal: 'unknown',
        }),
      }),
      env,
    });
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

    // Seed legacy pre-2026-12-12 mock-Creem E2E rows (must be excluded from business webFunnel totals)
    webRows.set('2026-12-11|audit_preview|none|organic_other|ok|external_unverified', 17);
    webRows.set('2026-12-11|checkout_start|starter|organic_other|ok|external_unverified', 34);
    webRows.set('2026-12-11|unlock_verify|starter|organic_other|ok|external_unverified', 17);

    // Newer commercial MCP tool must be accepted (not rejected with 400 enum_violation)
    const dppToolRes = await postMcpEvent({
      request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          tool: 'verify_eu_battery_gs1_dpp',
          outcome: 'ok',
          trafficClass: 'external_unverified',
          clientSignal: 'client_info:claude',
        }),
      }),
      env,
    });
    assert.equal(dppToolRes.status, 200);

    assert.equal(ddlCount, 2, 'ensureSrMcpTable must run DDL only once per isolate lifecycle');

    const repRes = await getMcpReport({
      request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry?days=30'),
      env,
    });
    assert.equal(repRes.status, 200);
    assert.equal(repRes.headers.get('x-bpj-sr-mcp-cache'), 'miss');
    const selectsAfterFirstGet = selectCount;
    assert.equal(selectsAfterFirstGet, 2);

    const rep = await repRes.json();
    assert.equal(rep.ok, true);
    assert.equal(rep.measurementStartedOn, MEASUREMENT_STARTED_ON);
    assert.equal(rep.totals.externalUnverifiedCalls, 4);
    assert.equal(rep.totals.handshakeAndListCalls, 2);
    assert.equal(rep.totals.actualAuditToolCalls, 2);
    assert.equal(rep.totals.ciProbeCallsExcludedFromBusiness, 1);
    assert.equal(rep.externalBreakdown.byTool.audit_site_readiness, 1);
    assert.equal(rep.externalBreakdown.byTool.verify_eu_battery_gs1_dpp, 1);
    assert.equal(rep.externalBreakdown.byClientSignal['client_info:cursor'], 1);
    assert.equal(rep.externalBreakdown.byClientSignal['client_info:claude'], 1);
    assert.equal(rep.externalBreakdown.byClientSignal.unknown, 2);
    assert.equal(rep.webFunnel.cleanSinceDayUtc, '2026-12-12');
    assert.equal(rep.webFunnel.externalScansOk, 0);
    assert.equal(rep.webFunnel.externalCheckoutStartsOk, 1);
    assert.equal(rep.webFunnel.externalUnlocksOk, 0);
    const expectedPreClean = rep.window.startDayUtc <= '2026-12-11' ? 68 : 0;
    assert.equal(rep.webFunnel.preCleanE2eRowsExcluded, expectedPreClean);
    assert.equal(rep.webFunnel.byUtmBucket.email_s30, 1);
    assert.ok(String(rep.disclosures.webFunnelHistoricalGap || '').includes('71cc05c'));

    // Second GET with extra noise query param must hit Edge Cache API with 0 extra D1 reads!
    const cachedRes = await getMcpReport({
      request: new Request('https://baipiaoji.com/api/sr-mcp-telemetry?days=30&_=cachebuster'),
      env,
    });
    assert.equal(cachedRes.status, 200);
    assert.equal(cachedRes.headers.get('x-bpj-sr-mcp-cache'), 'hit');
    assert.equal(selectCount, selectsAfterFirstGet, 'Cached GET must perform 0 D1 queries');

    // Also verify vendor-stats Cache API never caches 401 and serves cached post-auth response with private, no-store
    const { onRequestGet: getVendorStats } = await import('../functions/api/vendor-stats.js');
    const vsSecret = 'v'.repeat(40);
    let vsReads = 0;
    const vsDb = {
      prepare(sql) {
        const exec = async () => {
          vsReads += 1;
          if (sql.includes("name='vendor_inquiries'")) return { success: true, results: [{ n: 0 }] };
          if (sql.includes('eco_laundry_signup_daily')) return { success: true, results: [{ n: 0 }] };
          return { success: true, results: [{ d: '2026-12-08', path: '/biz/badge/verified', n: 2 }] };
        };
        return { bind: () => ({ all: exec }), all: exec };
      },
    };
    const vsUnauth = await getVendorStats({
      request: new Request('https://baipiaoji.com/api/vendor-stats', {
        headers: { Authorization: 'Bearer wrong' },
      }),
      env: { HITS: vsDb, ADS_WATCH_SECRET: vsSecret },
    });
    assert.equal(vsUnauth.status, 401);
    assert.equal(vsReads, 0);

    const vsMiss = await getVendorStats({
      request: new Request('https://baipiaoji.com/api/vendor-stats', {
        headers: { Authorization: `Bearer ${vsSecret}` },
      }),
      env: { HITS: vsDb, ADS_WATCH_SECRET: vsSecret },
    });
    assert.equal(vsMiss.status, 200);
    assert.equal(vsMiss.headers.get('x-bpj-vendor-stats-cache'), 'miss');
    assert.match(vsMiss.headers.get('cache-control'), /no-store/);
    const readsAfterMiss = vsReads;
    assert.ok(readsAfterMiss > 0);

    const vsHit = await getVendorStats({
      request: new Request('https://baipiaoji.com/api/vendor-stats?noise=1', {
        headers: { Authorization: `Bearer ${vsSecret}` },
      }),
      env: { HITS: vsDb, ADS_WATCH_SECRET: vsSecret },
    });
    assert.equal(vsHit.status, 200);
    assert.equal(vsHit.headers.get('x-bpj-vendor-stats-cache'), 'hit');
    assert.match(vsHit.headers.get('cache-control'), /no-store/);
    assert.equal(vsReads, readsAfterMiss, 'Second authenticated vendor-stats call must read 0 D1 rows');
  } finally {
    globalThis.caches = prevCaches;
  }
}

// 3. Test cmo-outreach-dispatch auth guard, cross-campaign dedupe, 5/cycle throttle, 2.5s preflight & 30-email 0-conversion circuit breaker
{
  const { CAMPAIGN_ID, handleOutreachDispatch } = await import(
    '../functions/api/cmo-outreach-dispatch.js'
  );
  assert.equal(CAMPAIGN_ID, 'pilot_990_v2_fasttrack');
  const secret = 's'.repeat(40);

  // Pre-seed an old campaign (`pilot_990_s30`) entry for oldfounder@already60.ai to verify cross-campaign permanent dedupe!
  const oldHashBuf = await crypto.subtle.digest(
    'SHA-256',
    new TextEncoder().encode('oldfounder@already60.ai')
  );
  const oldHash = Array.from(new Uint8Array(oldHashBuf), (b) => b.toString(16).padStart(2, '0')).join('');

  const logStore = [
    {
      email_sha256: oldHash,
      host: 'already60.ai',
      campaign: 'pilot_990_s30',
      status: 'sent',
      sent_at: '2026-12-07T00:00:00Z',
    },
  ];
  const subsRows = [
    { id: 0, name: 'Already Contacted', url: 'https://already60.ai', email: 'oldfounder@already60.ai', note: 'Free tier', created: '2026-12-07' },
    { id: 1, name: 'Video2Text', url: 'https://video2text.co', email: 'founder@video2text.co', note: 'Free 30m', created: '2026-12-08' },
    { id: 2, name: 'Bulk Spam 1', url: 'https://spam1.ai', email: 'bot@spam1.ai', note: '', created: '2026-12-08' },
    { id: 3, name: 'Bulk Spam 2', url: 'https://spam2.ai', email: 'bot@spam1.ai', note: '', created: '2026-12-08' },
  ];
  for (let i = 10; i < 18; i++) {
    subsRows.push({
      id: i,
      name: `IndieTool${i}`,
      url: `https://indietool${i}.ai`,
      email: `hi@indietool${i}.ai`,
      note: 'Free tier',
      created: '2026-12-08',
    });
  }

  const mockDb = {
    prepare(sql) {
      const allFn = async () => {
        if (sql.includes('FROM pilot_outreach_log')) return { results: [...logStore] };
        if (sql.includes('FROM submissions')) return { results: subsRows };
        return { results: [{ n: 0 }] };
      };
      return {
        bind(...args) {
          return {
            all: allFn,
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
        all: allFn,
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

  const sentRecipients = [];
  const firstRun = await handleOutreachDispatch({
    request: new Request('https://baipiaoji.com/api/cmo-outreach-dispatch', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ maxBatch: 20 }), // Even if caller asks for 20, must clamp to <= 5!
    }),
    env: { HITS: mockDb, ADS_WATCH_SECRET: secret, RESEND_API_KEY: 're_mock123' },
    fetchImpl: async (url, init) => {
      const u = String(url);
      if (u.endsWith('/llms.txt')) {
        return new Response('404', { status: 404, headers: { 'content-type': 'text/html' } });
      }
      if (u !== 'https://api.resend.com/emails') {
        return new Response('<html><head><title>Tool</title></head><body><img src="/a.png"></body></html>', {
          status: 200,
          headers: { 'content-type': 'text/html' },
        });
      }
      const payload = JSON.parse(init.body);
      sentRecipients.push(payload.to[0]);
      assert.ok(payload.subject.includes('preflight finding(s)'));
      assert.ok(payload.text.includes('48-Hour Express Verification SLA'));
      return new Response(JSON.stringify({ id: 'msg_1' }), { status: 200 });
    },
  });
  const firstJson = await firstRun.json();
  assert.equal(firstJson.ok, true);
  assert.equal(firstJson.sent, 5, 'Must strictly throttle to <= 5 emails per 6h cycle');
  assert.equal(sentRecipients.includes('oldfounder@already60.ai'), false, 'Cross-campaign dedupe must block old pilot_990_s30 recipient');
  assert.equal(sentRecipients.includes('founder@video2text.co'), true);
  assert.equal(JSON.stringify(firstJson).includes('founder@'), false);

  // Simulate 30 sent in pilot_990_v2_fasttrack with 0 conversions -> hard circuit breaker MUST trip!
  for (let k = 0; k < 25; k++) {
    logStore.push({
      email_sha256: `v2_hash_${k}`,
      host: `v2host${k}.ai`,
      campaign: 'pilot_990_v2_fasttrack',
      status: 'sent',
      sent_at: '2026-12-07T12:00:00Z',
    });
  }
  const breakerRun = await handleOutreachDispatch({
    request: new Request('https://baipiaoji.com/api/cmo-outreach-dispatch', {
      method: 'POST',
      headers: { Authorization: `Bearer ${secret}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ maxBatch: 5 }),
    }),
    env: { HITS: mockDb, ADS_WATCH_SECRET: secret, RESEND_API_KEY: 're_mock123' },
    fetchImpl: async () => {
      throw new Error('Circuit breaker must prevent any outbound requests at 30 sent with 0 conversions');
    },
  });
  const breakerJson = await breakerRun.json();
  assert.equal(breakerJson.mode, 'circuit_breaker_tripped_v2_30_zero_conversion');
  assert.equal(breakerJson.circuitBreakerTripped, true);
  assert.equal(breakerJson.sent, 0);
}

console.log('PASS: preflight-preview, sr-mcp-telemetry (DDL lock + Cache API + breakdown), vendor-stats cache & cmo-outreach-dispatch v2 circuit breaker tests');
