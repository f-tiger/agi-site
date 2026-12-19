import test from 'node:test';
import assert from 'node:assert/strict';
import {
  buildFleetGa4MpPurchasePayload,
  sendFleetGa4MpPurchase,
  queueFleetGa4MpPurchase,
  isTestTransactionId,
} from './mp-purchase.mjs';

test('isTestTransactionId catches sandbox and CI identifiers', () => {
  assert.equal(isTestTransactionId('ch_test_12345'), true);
  assert.equal(isTestTransactionId('cs_test_abc'), true);
  assert.equal(isTestTransactionId('__ci_order'), true);
  assert.equal(isTestTransactionId(''), true);
  assert.equal(isTestTransactionId('ch_live_987654'), false);
  assert.equal(isTestTransactionId('ord_01ABCXYZ'), false);
});

test('buildFleetGa4MpPurchasePayload constructs deterministic zero-PII GA4 purchase payload', async () => {
  const p1 = await buildFleetGa4MpPurchasePayload({
    appSurface: 'baipiaoji.com',
    transactionId: 'ch_live_abc123',
    value: 29,
    currency: 'usd',
    itemId: 'bpj_fasttrack29',
    itemName: 'BaiPiaoJi Fast-Track Verified Listing',
    provider: 'creem',
    fulfillmentSource: 'vendor_auto_fulfill',
    nowMs: Date.parse('2026-12-19T12:00:00Z'),
  });
  const p2 = await buildFleetGa4MpPurchasePayload({
    appSurface: 'baipiaoji.com',
    transactionId: 'ch_live_abc123',
    value: 29,
    currency: 'usd',
    itemId: 'bpj_fasttrack29',
    itemName: 'BaiPiaoJi Fast-Track Verified Listing',
    provider: 'creem',
    fulfillmentSource: 'vendor_auto_fulfill',
    nowMs: Date.parse('2026-12-19T12:15:00Z'),
  });
  assert.equal(p1.client_id, p2.client_id);
  assert.match(p1.client_id, /^\d+\.\d+$/);
  assert.equal(p1.non_personalized_ads, true);
  assert.equal(p1.events.length, 1);
  assert.equal(p1.events[0].name, 'purchase');
  assert.equal(p1.events[0].params.transaction_id, 'ch_live_abc123');
  assert.equal(p1.events[0].params.value, 29);
  assert.equal(p1.events[0].params.currency, 'USD');
  assert.equal(p1.events[0].params.engagement_time_msec, 100);
  assert.equal(p1.events[0].params.items[0].item_id, 'bpj_fasttrack29');
  assert.equal(p1.events[0].params.items[0].price, 29);
});

test('sendFleetGa4MpPurchase skips test mode, missing secret, and non-positive values without network calls', async () => {
  let calls = 0;
  const fetchFn = async () => {
    calls++;
    return new Response(null, { status: 204 });
  };
  const r1 = await sendFleetGa4MpPurchase({
    measurementId: 'G-H79D948F4Z',
    apiSecret: '',
    transactionId: 'ch_live_1',
    value: 29,
    fetchFn,
  });
  assert.equal(r1.sent, false);
  assert.equal(r1.reason, 'missing_ga4_mp_api_secret');

  const r2 = await sendFleetGa4MpPurchase({
    measurementId: 'G-H79D948F4Z',
    apiSecret: 'secret_stub',
    transactionId: 'ch_test_1',
    value: 29,
    fetchFn,
  });
  assert.equal(r2.sent, false);
  assert.equal(r2.reason, 'test_or_sandbox_skipped');

  const r3 = await sendFleetGa4MpPurchase({
    measurementId: 'G-H79D948F4Z',
    apiSecret: 'secret_stub',
    transactionId: 'ch_live_1',
    value: 29,
    livemode: false,
    fetchFn,
  });
  assert.equal(r3.sent, false);
  assert.equal(r3.reason, 'test_or_sandbox_skipped');

  const r4 = await sendFleetGa4MpPurchase({
    measurementId: 'G-H79D948F4Z',
    apiSecret: 'secret_stub',
    transactionId: 'ch_live_1',
    value: 0,
    fetchFn,
  });
  assert.equal(r4.sent, false);
  assert.equal(r4.reason, 'non_positive_value_skipped');
  assert.equal(calls, 0);
});

test('sendFleetGa4MpPurchase dispatches POST to /mp/collect and /debug/mp/collect and handles errors safely', async () => {
  const seen = [];
  const fetchFn = async (url, init) => {
    seen.push({ url, body: JSON.parse(init.body) });
    if (url.includes('/debug/mp/collect')) {
      return new Response(JSON.stringify({ validationMessages: [] }), { status: 200 });
    }
    return new Response(null, { status: 204 });
  };

  const live = await sendFleetGa4MpPurchase({
    measurementId: 'G-0Z9Z1D3R98',
    apiSecret: 'secret_demo_val',
    transactionId: 'ch_live_999',
    value: 39,
    currency: 'USD',
    itemId: 'tradetwin_50sku_pass',
    itemName: 'TradeTwin 50-SKU Batch Pass',
    appSurface: 'source.agiscorecard.com',
    provider: 'creem',
    fulfillmentSource: 'tradetwin_webhook',
    fetchFn,
  });
  assert.equal(live.sent, true);
  assert.equal(live.status, 204);
  assert.match(seen[0].url, /https:\/\/www\.google-analytics\.com\/mp\/collect\?measurement_id=G-0Z9Z1D3R98&api_secret=secret_demo_val/);
  assert.equal(seen[0].body.events[0].params.value, 39);

  const dbg = await sendFleetGa4MpPurchase({
    measurementId: 'G-0Z9Z1D3R98',
    apiSecret: 'secret_demo_val',
    transactionId: 'ch_live_999',
    value: 39,
    debug: true,
    fetchFn,
  });
  assert.equal(dbg.sent, true);
  assert.deepEqual(dbg.validationMessages, []);
  assert.match(seen[1].url, /\/debug\/mp\/collect\?/);

  let waitCount = 0;
  const ctx = { waitUntil(p) { waitCount++; return p; } };
  const qRes = await queueFleetGa4MpPurchase(ctx, {
    measurementId: 'G-H79D948F4Z',
    apiSecret: 'secret_demo_val',
    transactionId: 'ch_live_err',
    value: 9.9,
    fetchFn: async () => { throw new Error('network down'); },
  });
  assert.equal(waitCount, 1);
  assert.equal(qRes.sent, false);
  assert.equal(qRes.reason, 'mp_network_error');
});
