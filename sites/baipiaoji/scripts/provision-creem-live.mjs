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
  externalId = 'bpj-category-sponsor-30d',
  name = 'BaiPiaoJi Category Sponsorship (30 Days)',
  priceCents = 4900,
  currency = 'USD',
  successUrl = 'https://baipiaoji.com/advertise.html?paid=1',
} = {}) {
  return {
    external_id: externalId,
    name,
    description:
      'Labeled 30-day category sponsorship card on baipiaoji.com (bilingual ZH/EN). Buys labeled ad space only; never alters directory verification, rankings, or published free-tier figures.',
    price: priceCents,
    currency,
    billing_type: 'onetime',
    tax_mode: 'exclusive',
    tax_category: 'digital-goods-service',
    default_success_url: successUrl,
    metadata: {
      site: 'baipiaoji.com',
      kind: 'category_sponsor_30d',
    },
  };
}

export function validateLiveInputs({ creemApiKey, creemWebhookSecret, allowTestDryRun = false }) {
  const key = String(creemApiKey || '').trim();
  const wh = String(creemWebhookSecret || '').trim();
  if (!key) throw new Error('Missing CREEM_LIVE_API_KEY');
  if (!allowTestDryRun && !key.startsWith('creem_live_')) {
    throw new Error('Refusing non-live CREEM_LIVE_API_KEY for production binding (must start with creem_live_)');
  }
  if (!allowTestDryRun && (!wh || wh.length < 16)) {
    throw new Error('Missing or invalid CREEM_LIVE_WEBHOOK_SECRET (create webhook -> https://baipiaoji.com/api/ad-webhook)');
  }
  return { key, wh };
}

export async function upsertCreemProduct({ apiKey, payload, fetchImpl = fetch }) {
  const isTest = String(apiKey).startsWith('creem_test_');
  const base = isTest ? 'https://test-api.creem.io' : 'https://api.creem.io';
  const res = await fetchImpl(`${base}/v1/products`, {
    method: 'POST',
    headers: {
      'x-api-key': apiKey,
      'content-type': 'application/json',
      'user-agent': 'BaiPiaoJiProvisioner/1.0',
    },
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || !data?.id) {
    throw new Error(`Creem product upsert failed (HTTP ${res.status}): ${data?.message || data?.error || 'unknown'}`);
  }
  return {
    id: String(data.id),
    mode: String(data.mode || (isTest ? 'test' : 'live')),
    price: data.price,
    currency: data.currency,
  };
}

export async function bindCloudflarePagesSecrets({
  accountId,
  cfApiToken,
  project = CF_PROJECT,
  creemApiKey,
  creemProductId,
  creemWebhookSecret,
  fetchImpl = fetch,
}) {
  validateLiveInputs({ creemApiKey, creemWebhookSecret, allowTestDryRun: false });
  if (!/^prod_[A-Za-z0-9]+$/.test(String(creemProductId || ''))) {
    throw new Error('Invalid creemProductId');
  }
  const res = await fetchImpl(
    `https://api.cloudflare.com/client/v4/accounts/${encodeURIComponent(accountId)}/pages/projects/${encodeURIComponent(project)}`,
    {
      method: 'PATCH',
      headers: {
        Authorization: `Bearer ${cfApiToken}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        deployment_configs: {
          production: {
            env_vars: {
              CREEM_API_KEY: { type: 'secret_text', value: creemApiKey },
              CREEM_PRODUCT_ID: { type: 'plain_text', value: creemProductId },
              CREEM_WEBHOOK_SECRET: { type: 'secret_text', value: creemWebhookSecret },
            },
          },
        },
      }),
    }
  );
  const body = await res.json().catch(() => ({}));
  if (!res.ok || !body?.success) {
    throw new Error(`Cloudflare Pages PATCH failed (HTTP ${res.status})`);
  }
  return { ok: true, project, productId: creemProductId };
}

async function runSelftest() {
  const payload = buildCreemProductPayload();
  assert.equal(payload.price, 4900);
  assert.equal(payload.billing_type, 'onetime');
  assert.throws(
    () => validateLiveInputs({ creemApiKey: 'creem_test_12345', creemWebhookSecret: 'whsec_1234567890123456' }),
    /Refusing non-live/
  );
  const valid = validateLiveInputs({
    creemApiKey: 'creem_live_' + 'fixture',
    creemWebhookSecret: 'whsec_dummy1234567890123456',
  });
  assert.ok(valid.key.startsWith('creem_live_'));

  let patchedBody = null;
  const mockFetch = async (url, init) => {
    if (String(url).includes('api.creem.io/v1/products')) {
      return new Response(JSON.stringify({ id: 'prod_liveBPJ49', mode: 'live', price: 4900, currency: 'USD' }), { status: 200 });
    }
    patchedBody = JSON.parse(init.body);
    return new Response(JSON.stringify({ success: true, result: { name: 'aiyangmao' } }), { status: 200 });
  };

  const prod = await upsertCreemProduct({
    apiKey: 'creem_live_' + 'fixture',
    payload,
    fetchImpl: mockFetch,
  });
  assert.equal(prod.id, 'prod_liveBPJ49');

  const bound = await bindCloudflarePagesSecrets({
    accountId: 'acc_test',
    cfApiToken: 'tok_test',
    creemApiKey: 'creem_live_' + 'fixture',
    creemProductId: prod.id,
    creemWebhookSecret: 'whsec_dummy1234567890123456',
    fetchImpl: mockFetch,
  });
  assert.equal(bound.ok, true);
  assert.equal(patchedBody.deployment_configs.production.env_vars.CREEM_PRODUCT_ID.value, 'prod_liveBPJ49');
  assert.equal(patchedBody.deployment_configs.production.env_vars.CREEM_API_KEY.type, 'secret_text');
  console.log('PASS provision-creem-live --selftest (live-key guard, Creem upsert, Cloudflare Pages secret merge)');
}

if (import.meta.url === `file://${process.argv[1]}`) {
  if (process.argv.includes('--selftest')) {
    await runSelftest();
    process.exit(0);
  }
  const creemApiKey = process.env.CREEM_LIVE_API_KEY || '';
  const creemWebhookSecret = process.env.CREEM_LIVE_WEBHOOK_SECRET || '';
  const accountId = process.env.CLOUDFLARE_ACCOUNT_ID || '7e9f369c0c394fc3d5f4f8cf45a3e292';
  const cfApiToken = process.env.CLOUDFLARE_API_TOKEN || '';

  validateLiveInputs({ creemApiKey, creemWebhookSecret });
  const product = await upsertCreemProduct({
    apiKey: creemApiKey,
    payload: buildCreemProductPayload(),
  });
  console.log(JSON.stringify({ step: 'creem_product_upserted', id: product.id, mode: product.mode, price: product.price, currency: product.currency }));

  if (cfApiToken) {
    const bound = await bindCloudflarePagesSecrets({
      accountId,
      cfApiToken,
      creemApiKey,
      creemProductId: product.id,
      creemWebhookSecret,
    });
    console.log(JSON.stringify({ step: 'cloudflare_pages_bound', ...bound }));
  } else {
    console.log(JSON.stringify({ step: 'cloudflare_token_not_in_env', productId: product.id }));
  }
}
