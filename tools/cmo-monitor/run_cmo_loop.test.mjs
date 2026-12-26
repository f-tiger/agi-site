import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {
  DEFAULT_SITEREADY_EU_D1_ID,
  WEB_FUNNEL_CLEAN_SINCE,
  auditAndHealFleetRails,
  collectEdgeRuntimeD1Fallback,
  collectSiteReadyGtmState,
  deriveSiteReadyGtm,
  diagnoseNextBestAction,
  isMcpVersionAtLeastOne,
  maybeDispatchSTierOutreach,
  parseComplaintRate14dPct,
  renderScoreboardMarkdown,
  runCmoLoop,
  summarizeCreemTransactions,
} from './run_cmo_loop.mjs';

test('isMcpVersionAtLeastOne accepts SemVer major >= 1 (including live 1.1.0) and rejects < 1.0.0 or invalid values', () => {
  for (const valid of ['1.0.0', '1.1.0', '1.2.3', '2.0.0', '1.1.0-rc.1']) {
    assert.equal(isMcpVersionAtLeastOne(valid), true, `Expected ${valid} to pass`);
  }
  for (const invalid of ['0.9.0', '0.0.1', '', '   ', '1.0', 'v1.1.0', null, undefined, 1]) {
    assert.equal(isMcpVersionAtLeastOne(invalid), false, `Expected ${String(invalid)} to fail`);
  }
});

test('summarizeCreemTransactions strictly excludes $0 test rows, partitions 3 SKU lines, and strips customer PII', () => {
  const summary = summarizeCreemTransactions([
    {
      id: 'tran_4XDApLIzW4IrNt81PbBdxn',
      status: 'paid',
      amount_paid: 0,
      product: 'prod_59Q9WyDkWlvvUyZstynSOy',
      customer: { email: 'test-founder@private.com' },
    },
    {
      id: 'tran_live_990',
      status: 'paid',
      amount_paid: 990,
      refunded_amount: 0,
      product: 'prod_3dXQfjWEMWa7gpydvXAO0y',
      customer: { email: 'buyer@startup.ai' },
    },
    {
      id: 'tran_live_2900_partial_refund',
      status: 'paid',
      amount_paid: 2900,
      refunded_amount: 900,
      product: { id: 'prod_4i7fUimuVh5lmovhEzztFy' },
    },
    {
      id: 'tran_live_dpp_499',
      status: 'paid',
      amount_paid: 49900,
      refunded_amount: 0,
      product: 'prod_2YzPHWg9HdnOcvJDL3b0Qk',
      customer: { email: 'compliance@ebike-oem.de' },
    },
    {
      id: 'tran_live_bpj_29',
      status: 'completed',
      amount_paid: 2900,
      refunded_amount: 0,
      product: 'prod_5wDp6TvjQW1lnPSMG8yypV',
      customer: { email: 'maker@indieapp.dev' },
    },
    {
      id: 'tran_live_tt_39',
      status: 'paid',
      amount_paid: 3900,
      refunded_amount: 0,
      product: 'prod_4ZO9peMeuljWapzBTvjLpa',
      customer: { email: 'ops@cnc-exporter.cn' },
    },
    {
      id: 'tran_live_pack_29',
      status: 'paid',
      amount_paid: 2900,
      refunded_amount: 0,
      product: 'prod_3B8Y0pHvBSRI0Thk0Kmcm8',
      customer: { email: 'buyer@importer.us' },
    },
  ]);

  assert.equal(summary.zeroDollarTestOrPromoOrders, 1);
  assert.equal(summary.verifiedPaidOrders, 6);
  assert.equal(summary.verifiedGrossUsd, 634.9);
  assert.equal(summary.refundedUsd, 9);
  assert.equal(summary.verifiedNetUsd, 625.9);
  assert.deepEqual(summary.byPartition.siteready_core, { paidOrders: 2, netUsd: 29.9 });
  assert.deepEqual(summary.byPartition.siteready_eu_battery_dpp, { paidOrders: 1, netUsd: 499 });
  assert.deepEqual(summary.byPartition.baipiaoji, { paidOrders: 1, netUsd: 29 });
  assert.deepEqual(summary.byPartition.buysomething, { paidOrders: 2, netUsd: 68 });
  assert.equal(JSON.stringify(summary).includes('private.com'), false);
  assert.equal(JSON.stringify(summary).includes('startup.ai'), false);
  assert.equal(JSON.stringify(summary).includes('ebike-oem.de'), false);
  assert.equal(JSON.stringify(summary).includes('indieapp.dev'), false);
  assert.equal(JSON.stringify(summary).includes('cnc-exporter.cn'), false);
  assert.equal(JSON.stringify(summary).includes('importer.us'), false);
});

test('runCmoLoop executes self-heal, IndexNow dedupe, verified_only standby, and scoreboard generation', async () => {
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cmo-loop-test-'));
  let doctorCalls = 0;
  let web3WatchHealed = false;
  let indexNowPushes = 0;

  const mockFetch = async (url, init = {}) => {
    const u = String(url);
    if (u.startsWith('https://api.creem.io/v1/transactions/search')) {
      return new Response(
        JSON.stringify({
          items: [{ id: 'tran_zero', status: 'paid', amount_paid: 0 }],
        }),
        { status: 200 }
      );
    }
    if (u.includes('/d1/database/')) {
      const { sql } = JSON.parse(init.body);
      if (sql.includes('sqlite_schema')) {
        return new Response(
          JSON.stringify({
            result: [
              {
                results: [
                  { name: 'submissions' },
                  { name: 'hits' },
                  { name: 'bpj_ad_checkout' },
                  { name: 'ads_orders' },
                  { name: 'sr_mcp_telemetry' },
                  { name: 'pilot_outreach_log' },
                ],
              },
            ],
          }),
          { status: 200 }
        );
      }
      if (sql.includes('COUNT(*) AS total') && sql.includes('FROM submissions')) {
        return new Response(
          JSON.stringify({ result: [{ results: [{ total: 656, last_24h: 13, last_7d: 89 }] }] }),
          { status: 200 }
        );
      }
      if (sql.includes('SELECT id, name, url, email')) {
        return new Response(
          JSON.stringify({
            result: [
              {
                results: [
                  {
                    id: 1,
                    name: 'Video2Text',
                    url: 'https://video2text.co',
                    email: 'hi@video2text.co',
                    note: 'Free 30 mins',
                    created: '2026-12-08',
                  },
                ],
              },
            ],
          }),
          { status: 200 }
        );
      }
      if (sql.includes('FROM hits')) {
        return new Response(
          JSON.stringify({
            result: [
              {
                results: [
                  { path: '/biz/from-submit/view', n: 40 },
                  { path: '/biz/preflight/ok', n: 32 },
                  { path: '/biz/siteready/click', n: 6 },
                  { path: '/biz/trigger/vendor-sponsor', n: 2 },
                ],
              },
            ],
          }),
          { status: 200 }
        );
      }
      if (sql.includes('FROM sr_mcp_telemetry')) {
        return new Response(
          JSON.stringify({
            result: [
              {
                results: [
                  { tool: 'initialize', traffic_class: 'external_unverified', client_signal: 'unknown', n: 5 },
                  { tool: 'tools/list', traffic_class: 'external_unverified', client_signal: 'unknown', n: 2 },
                  { tool: 'audit_site_readiness', traffic_class: 'external_unverified', client_signal: 'client_info:cursor', n: 2 },
                  { tool: 'initialize', traffic_class: 'ci_probe', client_signal: 'user_agent:node_runtime', n: 14 },
                ],
              },
            ],
          }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify({ result: [{ results: [] }] }), { status: 200 });
    }
    if (u.includes('/email/sending/limits')) {
      return new Response(
        JSON.stringify({ result: { recipient_mode: 'verified_only' } }),
        { status: 200 }
      );
    }
    if (u === 'https://baipiaoji.com/api/ads?doctor=1') {
      doctorCalls += 1;
      return new Response(
        JSON.stringify({
          ok: true,
          selling: true,
          mode: 'live',
          card_provider: 'creem',
          price_cents: 990,
          rails: { card: true, wallet: true },
          web3: { configured: true, enabled: true, watch_healthy: doctorCalls >= 2 },
        }),
        { status: 200 }
      );
    }
    if (u === 'https://baipiaoji.com/api/ad-web3-watch') {
      web3WatchHealed = true;
      return new Response(JSON.stringify({ ok: true, processed: 0 }), { status: 200 });
    }
    if (u === 'https://siteready-eu.com/pricing.md' || u === 'https://siteready.agiscorecard.com/pricing.md') {
      return new Response('# Pricing\n$9.90 Starter\n$29 Pro\n$99 Agency', { status: 200 });
    }
    if (u.startsWith('https://siteready-eu.com/api/mcp') || u.startsWith('https://siteready.agiscorecard.com/api/mcp')) {
      return new Response(
        JSON.stringify({ result: { serverInfo: { version: mcpServerVersion } } }),
        { status: 200 }
      );
    }
    if (u.startsWith('https://agentready.agiscorecard.com/')) {
      return new Response(null, {
        status: 301,
        headers: { Location: 'https://siteready.agiscorecard.com/?url=https%3A%2F%2Fagiscorecard.com' },
      });
    }
    if (u === 'https://getecoback.com/') {
      return new Response('<a href="https://www.amazon.de/dp/B001?tag=getecoback-21">DE</a>', {
        status: 200,
      });
    }
    if (u === 'https://thedollscout.com/') {
      return new Response('<a href="https://www.amazon.com/dp/B002?tag=ecoback0d-20">US</a>', {
        status: 200,
      });
    }
    if (u === 'https://source.agiscorecard.com/api/tradetwin/status') {
      return new Response(
        JSON.stringify({ ok: true, configured: true, rails: { web3_bsc_usdt: true, card_checkout: true } }),
        { status: 200 }
      );
    }
    if (u === 'https://source.agiscorecard.com/api/pack/status') {
      return new Response(
        JSON.stringify({ ok: true, configured: true, rails: { card_checkout: true } }),
        { status: 200 }
      );
    }
    if (u === 'https://api.indexnow.org/indexnow') {
      indexNowPushes += 1;
      return new Response('', { status: 202 });
    }
    throw new Error(`Unexpected URL in mockFetch: ${u}`);
  };

  let mcpServerVersion = '1.1.0';
  const env = {
    CREEM_API_KEY: 'creem_mock_key',
    CLOUDFLARE_API_TOKEN: 'cf_mock_token',
    CLOUDFLARE_ACCOUNT_ID: '7e9f369c0c394fc3d5f4f8cf45a3e292',
    ADS_WATCH_SECRET: 'x'.repeat(40),
  };

  const first = await runCmoLoop({ env, outDir: tmpDir, fetchImpl: mockFetch });
  assert.equal(web3WatchHealed, true);
  assert.equal(indexNowPushes, 1);
  assert.deepEqual(first.report.railHealth.alerts, []);
  assert.equal(first.report.railHealth.rails.buySomethingCardCheckout, true);
  assert.equal(first.report.d1.submitFunnel7d.postSubmitActionCtrPct, 20);
  assert.equal(first.report.d1.siteReadyMcp7d.externalUnverifiedCalls, 9);
  assert.equal(first.report.d1.siteReadyMcp7d.handshakeAndListCalls, 7);
  assert.equal(first.report.d1.siteReadyMcp7d.actualAuditToolCalls, 2);
  assert.equal(first.report.d1.siteReadyMcp7d.byClientSignal['client_info:cursor'], 2);
  assert.equal(first.report.outreach.mode, 'standby_cloudflare_verified_only_zero_cost');
  assert.match(first.scoreboardMd, /20\.00%/);
  assert.match(first.scoreboardMd, /MCP Handshake & Discovery/);
  assert.match(first.scoreboardMd, /MCP Actual Audit Tool Calls/);
  assert.match(first.scoreboardMd, /Creem Partition: Core Audit/);
  assert.match(first.scoreboardMd, /Creem Partition: EU Battery DPP/);
  assert.match(first.scoreboardMd, /Creem Partition: BaiPiaoJi/);
  assert.match(first.scoreboardMd, /Creem Partition: SourceRadar/);

  // Second run must NOT re-push unchanged IndexNow fingerprint
  const second = await runCmoLoop({ env, outDir: tmpDir, fetchImpl: mockFetch });
  assert.equal(indexNowPushes, 1);
  assert.equal(second.report.indexNow.reason, 'unchanged_fingerprint');
  assert.ok(diagnoseNextBestAction(second.report).includes('FUNNEL ARMED'));

  // Sub-1.0.0 MCP serverInfo.version must be flagged as degraded
  mcpServerVersion = '0.9.0';
  const degradedMcp = await runCmoLoop({ env, outDir: tmpDir, fetchImpl: mockFetch });
  assert.ok(degradedMcp.report.railHealth.alerts.includes('siteready_remote_mcp_unavailable'));

  // Verify top-of-scoreboard circuit breaker banner when 30 v2 emails reach 0 conversions
  const trippedReport = {
    ...second.report,
    outreach: {
      mode: 'circuit_breaker_tripped_v2_30_zero_conversion',
      circuitBreakerTripped: true,
      campaign: 'pilot_990_v2_fasttrack',
      campaignSent: 30,
      remainingSTier: 161,
    },
  };
  trippedReport.cmoDiagnosis = diagnoseNextBestAction(trippedReport);
  assert.match(trippedReport.cmoDiagnosis, /OUTREACH CIRCUIT BREAKER TRIPPED/);
  const md = renderScoreboardMarkdown(trippedReport);
  assert.ok(md.includes('CIRCUIT BREAKER TRIPPED — OUTREACH PAUSED FOR REVIEW'));
  assert.ok(md.includes('Verified Paid Revenue'));
});

test('collectEdgeRuntimeD1Fallback excludes pre-2026-12-12 E2E web funnel rows even against pre-deploy edge endpoints', async () => {
  const requestedUrls = [];
  const mockFetch = async (url) => {
    const u = String(url);
    requestedUrls.push(u);
    if (u.startsWith('https://baipiaoji.com/api/reach')) {
      return new Response(
        JSON.stringify({ ok: true, since: '2026-12-08', money: { submissions_total: 755 } }),
        { status: 200 }
      );
    }
    if (u === 'https://baipiaoji.com/api/sr-mcp-telemetry?days=7') {
      // Simulates pre-deploy endpoint lacking cleanSinceDayUtc with 17/34/17 pre-71cc05c E2E rows
      return new Response(
        JSON.stringify({
          ok: true,
          window: { days: 7, startDayUtc: '2026-12-08', endDayUtc: '2026-12-14' },
          totals: { externalUnverifiedCalls: 2047, handshakeAndListCalls: 1856, actualAuditToolCalls: 36 },
          externalBreakdown: { byTool: { audit_site_readiness: 15 }, byClientSignal: { unknown: 1935 } },
          webFunnel: {
            externalScansOk: 17,
            externalCheckoutStartsOk: 34,
            externalCheckoutErrors: 0,
            externalUnlocksOk: 17,
            byUtmBucket: { organic_other: 68 },
          },
        }),
        { status: 200 }
      );
    }
    if (u === 'https://baipiaoji.com/api/sr-mcp-telemetry?days=3') {
      // Clean post-2026-12-12 window (2026-12-12..2026-12-14)
      return new Response(
        JSON.stringify({
          ok: true,
          window: { days: 3, startDayUtc: '2026-12-12', endDayUtc: '2026-12-14' },
          webFunnel: {
            externalScansOk: 0,
            externalCheckoutStartsOk: 0,
            externalCheckoutErrors: 0,
            externalUnlocksOk: 0,
            byUtmBucket: {},
          },
        }),
        { status: 200 }
      );
    }
    throw new Error(`Unexpected URL: ${u}`);
  };

  const res = await collectEdgeRuntimeD1Fallback({
    fetchImpl: mockFetch,
    nowMs: Date.parse('2026-12-14T01:30:00Z'),
  });
  assert.ok(requestedUrls.includes('https://baipiaoji.com/api/sr-mcp-telemetry?days=3'));
  assert.equal(res.siteReadyWeb7d.cleanSinceDayUtc, WEB_FUNNEL_CLEAN_SINCE);
  assert.equal(res.siteReadyWeb7d.externalScansOk, 0);
  assert.equal(res.siteReadyWeb7d.externalCheckoutStartsOk, 0);
  assert.equal(res.siteReadyWeb7d.externalUnlocksOk, 0);
  assert.equal(res.siteReadyWeb7d.preCleanE2eRowsExcluded, 68);
  assert.equal(res.siteReadyMcp7d.actualAuditToolCalls, 36);
});


test('BPJ Creem card is the required rail; degraded Web3 USDT aux rail only warns (owner 2026-12-20)', async () => {
  const doctor = (wallet, card = true) => ({
    ok: true, selling: true, mode: 'live', card_provider: 'creem', price_cents: 990,
    rails: { card, wallet },
    web3: { configured: true, enabled: true, watch_healthy: wallet },
  });
  const mk = (body) => async (url) => {
    const u = String(url);
    if (u === 'https://baipiaoji.com/api/ads?doctor=1') return new Response(JSON.stringify(body), { status: 200 });
    if (u === 'https://baipiaoji.com/api/ad-web3-watch') return new Response('{"ok":false}', { status: 503 });
    return new Response('{}', { status: 404 });
  };
  const auxDown = await auditAndHealFleetRails({ adsWatchSecret: 'x'.repeat(40), fetchImpl: mk(doctor(false)) });
  assert.equal(auxDown.rails.bpjDualRail990, true);
  assert.equal(auxDown.auxRails.bpjWeb3WatchHealthy, false);
  assert.ok(!auxDown.alerts.some((a) => a.startsWith('bpj_')));
  assert.ok(auxDown.warnings.includes('bpj_web3_aux_rail_degraded'));
  assert.ok(auxDown.warnings.includes('bpj_web3_aux_auto_heal_http_503'));
  const cardDown = await auditAndHealFleetRails({ fetchImpl: mk(doctor(true, false)) });
  assert.equal(cardDown.rails.bpjDualRail990, false);
  assert.ok(cardDown.alerts.includes('bpj_creem_card_checkout_down'));
});

test('sitereadyGtm parses live DB_EU gtm_autonomy_state (1/147 -> 0.68%, 1/50 -> 2.0%) and degrades gracefully', async () => {
  assert.equal(DEFAULT_SITEREADY_EU_D1_ID, '75e45e05-44b5-4c56-9a3b-dd504b5c53f1');
  const pauseReason =
    'Circuit breaker auto-paused: 14d rolling spam complaint rate 0.68% (complaints_14d=1/147) >= 0.10% threshold.';
  assert.equal(parseComplaintRate14dPct(pauseReason), 0.68);
  assert.equal(parseComplaintRate14dPct('spam complaint (2/200) exceeded'), 1);
  assert.equal(parseComplaintRate14dPct('manual pause on 2026/12/23'), null);
  assert.equal(parseComplaintRate14dPct(null), null);

  const liveRow = {
    system_paused: 1,
    pause_reason: pauseReason,
    warmup_started_at: '2026-12-10T17:09:42.089Z',
    sent_rolling_50: 50,
    bounced_rolling_50: 1,
    complaints_total: 1,
    updated_at: '2026-12-23T20:00:58.941Z',
  };
  const derived = deriveSiteReadyGtm(liveRow);
  assert.deepEqual(derived, {
    configured: true,
    systemPaused: true,
    pauseReason,
    warmupStartedAt: '2026-12-10T17:09:42.089Z',
    sentRolling50: 50,
    bouncedRolling50: 1,
    hardBounceRatePct: 2,
    complaintsTotal: 1,
    complaintRate14dPct: 0.68,
    updatedAt: '2026-12-23T20:00:58.941Z',
  });

  // Zero sent_rolling_50 keeps hardBounceRatePct null (never fakes 0%) and strips accidental emails
  const zeroSent = deriveSiteReadyGtm({
    system_paused: 0,
    pause_reason: 'Check contact@private.de',
    sent_rolling_50: 0,
    bounced_rolling_50: 0,
    complaints_total: 0,
    updated_at: '2026-12-23T20:00:58.941Z',
  });
  assert.equal(zeroSent.hardBounceRatePct, null);
  assert.equal(zeroSent.systemPaused, false);
  assert.equal(zeroSent.pauseReason, 'Check [REDACTED]');

  // Missing token degrades without fetch
  const unconf = await collectSiteReadyGtmState({ cfApiToken: '' });
  assert.equal(unconf.configured, false);
  assert.equal(unconf.systemPaused, null);

  // Live fetch hits DB_EU ID with singleton_id = 1 query
  const seenUrls = [];
  let seenSql = '';
  const okRes = await collectSiteReadyGtmState({
    cfApiToken: 'cf_mock_token',
    fetchImpl: async (url, init) => {
      seenUrls.push(String(url));
      seenSql = JSON.parse(init.body).sql;
      return new Response(JSON.stringify({ result: [{ results: [liveRow] }] }), { status: 200 });
    },
  });
  assert.ok(seenUrls[0].includes(`/d1/database/${DEFAULT_SITEREADY_EU_D1_ID}/query`));
  assert.match(seenSql, /FROM gtm_autonomy_state WHERE singleton_id = 1/);
  assert.equal(okRes.hardBounceRatePct, 2);
  assert.equal(okRes.complaintRate14dPct, 0.68);
  assert.equal(okRes.systemPaused, true);

  // Missing table / D1 HTTP error never throws when fallback is also unavailable
  const errRes = await collectSiteReadyGtmState({
    cfApiToken: 'cf_mock_token',
    fetchImpl: async () => new Response('no such table: gtm_autonomy_state', { status: 500 }),
  });
  assert.equal(errRes.configured, true);
  assert.equal(errRes.systemPaused, null);
  assert.match(errRes.error, /gtm_autonomy_state_unavailable/);

  // Scoped D1 token (HTTP 403) recovers via zero-PII /api/public/gtm-health edge endpoint
  const fallbackRes = await collectSiteReadyGtmState({
    cfApiToken: 'cf_bpj_scoped_token',
    fetchImpl: async (url) => {
      const u = String(url);
      if (u.includes('/d1/database/')) {
        return new Response('{"success":false,"errors":[{"code":10000,"message":"Authentication error"}]}', {
          status: 403,
        });
      }
      if (u === 'https://siteready-eu.com/api/public/gtm-health' || u === 'https://siteready.agiscorecard.com/api/public/gtm-health') {
        return new Response(
          JSON.stringify({
            ok: true,
            system_paused: 0,
            pause_reason: null,
            warmup_started_at: '2026-12-10T17:09:42.089Z',
            sent_rolling_50: 48,
            bounced_rolling_50: 0,
            complaints_total: 0,
            queued_count: 142,
            sent_count: 152,
            total_leads: 310,
            warm_visited_count: 9,
            updated_at: '2026-12-26T05:25:00.000Z',
          }),
          { status: 200 }
        );
      }
      return new Response('{}', { status: 404 });
    },
  });
  assert.equal(fallbackRes.configured, true);
  assert.equal(fallbackRes.systemPaused, false);
  assert.equal(fallbackRes.hardBounceRatePct, 0);
  assert.equal(fallbackRes.source, 'edge_public_gtm_health');
  assert.equal(fallbackRes.queuedCount, 142);
  assert.equal(fallbackRes.warmVisitedCount, 9);

  // runCmoLoop attaches sitereadyGtm at top level
  const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'cmo-sr-gtm-'));
  const loopRes = await runCmoLoop({
    env: {
      CLOUDFLARE_API_TOKEN: 'cf_mock_token',
      CREEM_API_KEY: 'creem_mock_key',
    },
    outDir: tmpDir,
    fetchImpl: async (url, init = {}) => {
      const u = String(url);
      if (u.includes(`/d1/database/${DEFAULT_SITEREADY_EU_D1_ID}/query`)) {
        assert.match(JSON.parse(init.body).sql, /gtm_autonomy_state/);
        return new Response(JSON.stringify({ result: [{ results: [liveRow] }] }), { status: 200 });
      }
      if (u.includes('/d1/database/')) return new Response(JSON.stringify({ result: [{ results: [] }] }), { status: 200 });
      if (u.startsWith('https://api.creem.io/')) return new Response(JSON.stringify({ items: [] }), { status: 200 });
      if (u.includes('/email/sending/limits')) return new Response(JSON.stringify({ result: { recipient_mode: 'verified_only' } }), { status: 200 });
      if (u === 'https://api.indexnow.org/indexnow') return new Response('', { status: 202 });
      return new Response('{}', { status: 404 });
    },
  });
  assert.equal(loopRes.report.sitereadyGtm.systemPaused, true);
  assert.equal(loopRes.report.sitereadyGtm.hardBounceRatePct, 2);
  assert.equal(loopRes.report.sitereadyGtm.complaintRate14dPct, 0.68);
});

test('maybeDispatchSTierOutreach permanently retires cold Resend outreach even when RESEND_API_KEY is set and emailS30Conversions > 0', async () => {
  let resendCalls = 0;
  const res = await maybeDispatchSTierOutreach({
    cfApiToken: 'cf_mock_token',
    resendApiKey: 're_live_mock',
    fetchImpl: async (url, init = {}) => {
      const u = String(url);
      if (u === 'https://api.resend.com/emails') {
        resendCalls += 1;
        return new Response(JSON.stringify({ id: 'email_1' }), { status: 200 });
      }
      if (u.includes('/d1/database/')) {
        const sql = JSON.parse(init.body || '{}').sql || '';
        if (sql.includes('pilot_outreach_log')) {
          return new Response(
            JSON.stringify({
              result: [{ results: Array.from({ length: 10 }, (_, i) => ({ email_sha256: `h${i}`, campaign: 'pilot_990_v2_fasttrack', status: 'sent', sent_at: '2026-12-10T00:00:00Z' })) }],
            }),
            { status: 200 }
          );
        }
        if (sql.includes('email_s30')) {
          return new Response(JSON.stringify({ result: [{ results: [{ n: 2 }] }] }), { status: 200 });
        }
        return new Response(JSON.stringify({ result: [{ results: [] }] }), { status: 200 });
      }
      throw new Error(`Unexpected URL: ${u}`);
    },
  });
  assert.equal(res.mode, 'retired_in_flow_post_submit_only');
  assert.equal(res.sent, 0);
  assert.equal(res.circuitBreakerTripped, false);
  assert.equal(resendCalls, 0);
});


