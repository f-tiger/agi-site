#!/usr/bin/env node
/**
 * Idempotently provisions BaiPiaoJi's live Creem one-time product and binds
 * CREEM_API_KEY, CREEM_PRODUCT_ID, and CREEM_WEBHOOK_SECRET onto Cloudflare Pages
 * project `aiyangmao` (baipiaoji.com) without disturbing live BSC USDT variables.
 *
 * Security invariants:
 * - Never prints, echoes, or logs secret values.
 * - Refuses to write `creem_test_` keys into `aiyangmao` production (prevents
 *   switching live BSC USDT inventory into test mode).
 */
import assert from 'node:assert/strict';

const CF_PROJECT = 'aiyangmao';

export function buildCreemProductPayload({
  externalId = 'bpj-category-sponsor-14d',
  name = 'BaiPiaoJi Category Sponsorship (14 Days)',
  priceCents = 990,
  currency = 'USD',
  successUrl = 'https://baipiaoji.com/advertise.html?paid=1',
} = {}) {
  return {
    external_id: externalId,
    name,
    description:
      'Labeled 14-day category & tool-page sponsorship card on baipiaoji.com (bilingual ZH/EN). Buys labeled ad space only; never alters directory verification, rankings, or published free-tier figures.',
    price: priceCents,
    currency,
    billing_type: 'onetime',
    tax_mode: 'inclusive',
    tax_category: 'digital-goods-service',
    abandoned_cart_recovery_enabled: true,
    default_success_url: successUrl,
    metadata: {
      site: 'baipiaoji.com',
      kind: 'category_sponsor_14d',
    },
  };
}

export function validateLiveInputs({ creemApiKey, creemWebhookSecret = '', requireWebhookSecret = false, allowTestDryRun = false }) {
  const key = String(creemApiKey || '').trim();
  const wh = String(creemWebhookSecret || '').trim();
  if (!key) throw new Error('Missing CREEM_LIVE_API_KEY');
  if (!allowTestDryRun && (!key.startsWith('creem_') || key.startsWith('creem_test_'))) {
    throw new Error('Refusing non-live CREEM_LIVE_API_KEY for production binding (must be live creem_ key, not creem_test_)');
  }
  if (requireWebhookSecret && !allowTestDryRun && (!wh || wh.length < 16)) {
    throw new Error('Missing or invalid CREEM_LIVE_WEBHOOK_SECRET');
  }
  return { key, wh };
}

export async function upsertCreemProduct({ apiKey, payload, fetchImpl = fetch }) {
  const isTest = String(apiKey).startsWith('creem_test_');
  const base = isTest ? 'https://test-api.creem.io' : 'https://api.creem.io';
  const headers = {
    'x-api-key': apiKey,
    accept: 'application/json',
    'user-agent': 'BaiPiaoJiProvisioner/1.0',
  };
  const searchRes = await fetchImpl(`${base}/v1/products/search?page_number=1&page_size=50`, {
    method: 'GET',
    headers,
  }).catch(() => null);
  if (searchRes && searchRes.ok) {
    const list = await searchRes.json().catch(() => ({}));
    const items = Array.isArray(list?.items) ? list.items : [];
    const existing = items.find(
      (item) =>
        item &&
        item.status !== 'archived' &&
        item.name === payload.name &&
        Number(item.price) === Number(payload.price) &&
        String(item.currency || '').toUpperCase() === String(payload.currency || '').toUpperCase()
    );
    if (existing?.id) {
      return {
        id: String(existing.id),
        mode: String(existing.mode || (isTest ? 'test' : 'prod')),
        price: existing.price,
        currency: existing.currency,
        reused: true,
      };
    }
  }
  const res = await fetchImpl(`${base}/v1/products`, {
    method: 'POST',
    headers: {
      ...headers,
      'content-type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data?.id) {
    throw new Error(`Creem product upsert failed (HTTP ${res.status}): ${data?.message || data?.error || 'unknown'}`);
  }
  return {
    id: String(data.id),
    mode: String(data.mode || (isTest ? 'test' : 'prod')),
    price: data.price,
    currency: data.currency,
    reused: false,
  };
}

export async function createCreemWebhook({
  apiKey,
  webhookUrl = 'https://baipiaoji.com/api/ad-webhook',
  name = 'baipiaoji ad webhook',
  events = ['checkout.completed', 'refund.created', 'dispute.created'],
  fetchImpl = fetch,
}) {
  const isTest = String(apiKey).startsWith('creem_test_');
  const base = isTest ? 'https://test-api.creem.io' : 'https://api.creem.io';
  const res = await fetchImpl(`${base}/v1/webhooks`, {
    method: 'POST',
    headers: {
      'x-api-key': apiKey,
      'content-type': 'application/json',
      'user-agent': 'BaiPiaoJiProvisioner/1.0',
    },
    body: JSON.stringify({ name, url: webhookUrl, events }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data?.id || !data?.secret) {
    throw new Error(`Creem webhook creation failed (HTTP ${res.status}): ${data?.message || data?.error || 'unknown'}`);
  }
  return {
    id: String(data.id),
    secret: String(data.secret),
    url: String(data.url || webhookUrl),
  };
}

export async function bindCloudflarePagesSecrets({
  accountId,
  cfApiToken,
  project = CF_PROJECT,
  creemApiKey,
  creemProductId,
  creemWebhookSecret,
  currency = 'USD',
  fetchImpl = fetch,
  verifyAttempts = 4,
  verifyRetryDelayMs = 500,
}) {
  validateLiveInputs({ creemApiKey, creemWebhookSecret, requireWebhookSecret: true, allowTestDryRun: false });
  if (!/^prod_[A-Za-z0-9]+$/.test(String(creemProductId || ''))) {
    throw new Error('Invalid creemProductId');
  }
  const url = `https://api.cloudflare.com/client/v4/accounts/${encodeURIComponent(accountId)}/pages/projects/${encodeURIComponent(project)}`;
  const authHeaders = {
    Authorization: `Bearer ${cfApiToken}`,
    'Content-Type': 'application/json',
  };
  const beforeRes = await fetchImpl(url, { method: 'GET', headers: authHeaders });
  const beforeBody = await beforeRes.json().catch(() => ({}));
  if (!beforeRes.ok || !beforeBody?.success) {
    throw new Error(`Cloudflare Pages GET failed (HTTP ${beforeRes.status})`);
  }
  const beforeProd = beforeBody.result?.deployment_configs?.production || {};
  if (!beforeProd.d1_databases?.HITS) {
    throw new Error('Refusing Pages update: missing HITS D1 binding on target project');
  }
  const updates = {
    CREEM_API_KEY: { type: 'secret_text', value: creemApiKey },
    CREEM_PRODUCT_ID: { type: 'plain_text', value: creemProductId },
    CREEM_WEBHOOK_SECRET: { type: 'secret_text', value: creemWebhookSecret },
    ADS_CURRENCY: { type: 'plain_text', value: String(currency).toUpperCase() },
  };
  const res = await fetchImpl(url, {
    method: 'PATCH',
    headers: authHeaders,
    body: JSON.stringify({
      deployment_configs: {
        production: {
          env_vars: updates,
        },
      },
    }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok || !body?.success) {
    throw new Error(`Cloudflare Pages PATCH failed (HTTP ${res.status})`);
  }
  const expectedKeys = [...new Set([...Object.keys(beforeProd.env_vars || {}), ...Object.keys(updates)])];
  const maxAttempts = Math.max(1, Number(verifyAttempts) || 1);
  let lastVerifyError = null;
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    const afterRes = await fetchImpl(url, { method: 'GET', headers: authHeaders });
    const afterBody = await afterRes.json().catch(() => ({}));
    if (!afterRes.ok || !afterBody?.success) {
      lastVerifyError = new Error(`Cloudflare Pages post-verify GET failed (HTTP ${afterRes.status})`);
    } else {
      const afterProd = afterBody.result?.deployment_configs?.production || {};
      const afterVars = afterProd.env_vars || {};
      const missingKey = expectedKeys.find((name) => !(name in afterVars));
      if (missingKey) {
        lastVerifyError = new Error(`Cloudflare Pages configuration key was not preserved: ${missingKey}`);
      } else if (JSON.stringify(beforeProd.d1_databases) !== JSON.stringify(afterProd.d1_databases)) {
        lastVerifyError = new Error('Cloudflare Pages D1 bindings changed unexpectedly');
      } else {
        return { ok: true, project, productId: creemProductId, currency: String(currency).toUpperCase() };
      }
    }
    if (attempt < maxAttempts && verifyRetryDelayMs > 0) {
      await new Promise((resolve) => setTimeout(resolve, verifyRetryDelayMs * attempt));
    }
  }
  throw lastVerifyError || new Error('Cloudflare Pages post-verify failed');
}

async function runSelftest() {
  const payload = buildCreemProductPayload();
  assert.equal(payload.price, 990);
  assert.equal(payload.billing_type, 'onetime');
  assert.throws(
    () => validateLiveInputs({ creemApiKey: 'creem_test_12345' }),
    /Refusing non-live/
  );
  const mockKey = 'creem_' + '5xProdFixtureKey123456';
  const valid = validateLiveInputs({ creemApiKey: mockKey });
  assert.ok(valid.key.startsWith('creem_') && !valid.key.startsWith('creem_test_'));

  let patchedBody = null;
  let postPatchGets = 0;
  const mockProjectState = {
    name: 'aiyangmao',
    deployment_configs: {
      production: {
        d1_databases: { HITS: { id: '1ee08cb8-a174-4ec3-8dbc-89ef5d28aa05' } },
        env_vars: {
          ACCOUNT_MAIL_FROM: { type: 'plain_text', value: 'BaiPiaoJi <verify@baipiaoji.com>' },
          ADS_WALLET: { type: 'secret_text' },
          ADS_WATCH_SECRET: { type: 'secret_text' },
        },
      },
    },
  };
  const mockFetch = async (url, init = {}) => {
    if (String(url).includes('/v1/products/search')) {
      return new Response(JSON.stringify({ items: [] }), { status: 200 });
    }
    if (String(url).includes('/v1/products')) {
      return new Response(JSON.stringify({ id: 'prod_liveBPJ990', mode: 'prod', price: 990, currency: 'USD' }), { status: 200 });
    }
    if (String(url).includes('/v1/webhooks')) {
      return new Response(JSON.stringify({ id: 'wh_liveBPJ', secret: 'whsec_autoGeneratedSecret12345', url: 'https://baipiaoji.com/api/ad-webhook' }), { status: 200 });
    }
    if (init.method === 'PATCH') {
      patchedBody = JSON.parse(init.body);
      Object.assign(
        mockProjectState.deployment_configs.production.env_vars,
        patchedBody.deployment_configs.production.env_vars
      );
      return new Response(JSON.stringify({ success: true, result: mockProjectState }), { status: 200 });
    }
    // Simulate one transient Cloudflare Pages read-after-write replica lag missing env_vars
    if (patchedBody) {
      postPatchGets += 1;
      if (postPatchGets === 1) {
        return new Response(
          JSON.stringify({
            success: true,
            result: {
              name: 'aiyangmao',
              deployment_configs: { production: { d1_databases: mockProjectState.deployment_configs.production.d1_databases, env_vars: {} } },
            },
          }),
          { status: 200 }
        );
      }
    }
    return new Response(JSON.stringify({ success: true, result: mockProjectState }), { status: 200 });
  };

  const prod = await upsertCreemProduct({ apiKey: mockKey, payload, fetchImpl: mockFetch });
  assert.equal(prod.id, 'prod_liveBPJ990');

  const wh = await createCreemWebhook({ apiKey: mockKey, fetchImpl: mockFetch });
  assert.equal(wh.id, 'wh_liveBPJ');

  const bound = await bindCloudflarePagesSecrets({
    accountId: 'acc_test',
    cfApiToken: 'tok_test',
    creemApiKey: mockKey,
    creemProductId: prod.id,
    creemWebhookSecret: wh.secret,
    fetchImpl: mockFetch,
    verifyRetryDelayMs: 0,
  });
  assert.equal(bound.ok, true);
  assert.equal(postPatchGets, 2, 'must retry transient stale post-verify GET and succeed on attempt 2');
  assert.equal(patchedBody.deployment_configs.production.env_vars.CREEM_PRODUCT_ID.value, 'prod_liveBPJ990');
  assert.equal(patchedBody.deployment_configs.production.env_vars.CREEM_API_KEY.type, 'secret_text');
  assert.equal(patchedBody.deployment_configs.production.env_vars.ADS_CURRENCY.value, 'USD');

  // Verify permanent key loss still fails closed after bounded retries
  let failGets = 0;
  await assert.rejects(
    () =>
      bindCloudflarePagesSecrets({
        accountId: 'acc_test',
        cfApiToken: 'tok_test',
        creemApiKey: mockKey,
        creemProductId: prod.id,
        creemWebhookSecret: wh.secret,
        verifyAttempts: 2,
        verifyRetryDelayMs: 0,
        fetchImpl: async (_url, init = {}) => {
          if (init.method === 'PATCH') {
            return new Response(JSON.stringify({ success: true, result: mockProjectState }), { status: 200 });
          }
          failGets += 1;
          const copy = structuredClone(mockProjectState);
          return new Response(
            JSON.stringify({
              success: true,
              result:
                failGets === 1
                  ? copy
                  : {
                      name: 'aiyangmao',
                      deployment_configs: {
                        production: {
                          d1_databases: copy.deployment_configs.production.d1_databases,
                          env_vars: {},
                        },
                      },
                    },
            }),
            { status: 200 }
          );
        },
      }),
    /configuration key was not preserved: ACCOUNT_MAIL_FROM/
  );
  assert.equal(failGets, 3, 'must issue 1 pre-GET + 2 post-verify GET attempts before failing closed');
  console.log('PASS provision-creem-live --selftest (live creem_ prefix + idempotent product + webhook + safe Pages secret merge + read-lag retry)');
}

if (import.meta.url === `file://${process.argv[1]}`) {
  if (process.argv.includes('--selftest')) {
    await runSelftest();
    process.exit(0);
  }
  const bindOnly = process.argv.includes('--bind-only');
  const creemApiKey = (process.env.CREEM_LIVE_API_KEY || '').trim();
  let creemWebhookSecret = (process.env.CREEM_LIVE_WEBHOOK_SECRET || '').trim();
  let productId = (process.env.CREEM_PRODUCT_ID || '').trim();
  let accountId = (process.env.CLOUDFLARE_ACCOUNT_ID || '').trim();
  const cfApiToken = (process.env.CLOUDFLARE_API_TOKEN || '').trim();

  if (bindOnly) {
    if (!creemApiKey || !creemWebhookSecret || !productId) {
      console.log(JSON.stringify({ step: 'bind_skipped', hasKey: Boolean(creemApiKey), hasWebhook: Boolean(creemWebhookSecret), hasProduct: Boolean(productId) }));
      process.exit(0);
    }
    if (!cfApiToken) throw new Error('Missing CLOUDFLARE_API_TOKEN for --bind-only');
    if (!accountId) accountId = '7e9f369c0c394fc3d5f4f8cf45a3e292';
    const bound = await bindCloudflarePagesSecrets({
      accountId,
      cfApiToken,
      creemApiKey,
      creemProductId: productId,
      creemWebhookSecret,
    });
    console.log(JSON.stringify({ step: 'cloudflare_pages_bound', ...bound }));
    process.exit(0);
  }

  validateLiveInputs({ creemApiKey });
  const product = await upsertCreemProduct({
    apiKey: creemApiKey,
    payload: buildCreemProductPayload(),
  });
  productId = product.id;
  console.log(JSON.stringify({ step: 'creem_product_upserted', id: product.id, mode: product.mode, price: product.price, currency: product.currency, reused: product.reused }));

  if (!creemWebhookSecret) {
    const wh = await createCreemWebhook({ apiKey: creemApiKey });
    creemWebhookSecret = wh.secret;
    console.log(JSON.stringify({ step: 'creem_webhook_created', id: wh.id, url: wh.url }));
  }

  if (cfApiToken) {
    if (!accountId) accountId = '7e9f369c0c394fc3d5f4f8cf45a3e292';
    const bound = await bindCloudflarePagesSecrets({
      accountId,
      cfApiToken,
      creemApiKey,
      creemProductId: productId,
      creemWebhookSecret,
    });
    console.log(JSON.stringify({ step: 'cloudflare_pages_bound', ...bound }));
  } else {
    console.log(JSON.stringify({ step: 'ready_for_github_bind', productId, webhookSecretReady: Boolean(creemWebhookSecret) }));
  }
}
