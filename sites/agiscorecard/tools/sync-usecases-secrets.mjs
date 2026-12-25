// Safe, non-destructive Cloudflare Worker secret sync for agiscorecard.com
// (Resend Weekly 5 digest + Creem self-serve sponsor checkout & webhooks).
// Preserves all existing Worker secrets and never prints secret values.
import assert from 'node:assert/strict';

const OPTIONAL_SECRETS = [
  ['RESEND_API_KEY', 'RESEND_API_KEY'],
  ['CREEM_API_KEY', 'CREEM_API_KEY'],
  ['CREEM_WEBHOOK_SECRET', 'CREEM_WEBHOOK_SECRET'],
  ['RESEND_WEBHOOK_SECRET', 'RESEND_WEBHOOK_SECRET'],
];

async function cf(accountId, token, route, method = 'GET', body) {
  const r = await fetch(`https://api.cloudflare.com/client/v4/accounts/${encodeURIComponent(accountId)}${route}`, {
    method,
    headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
    ...(body ? { body: JSON.stringify(body) } : {}),
    signal: AbortSignal.timeout(30000),
  });
  let d;
  try { d = await r.json(); } catch { throw new Error(`Cloudflare ${method} invalid JSON (HTTP ${r.status})`); }
  if (!r.ok || !d.success) throw new Error(`Cloudflare ${method} failed (HTTP ${r.status})`);
  return d.result;
}

export async function syncUseCasesSecrets(env = process.env) {
  const accountId = String(env.CLOUDFLARE_ACCOUNT_ID || '').trim();
  const token = String(env.CLOUDFLARE_API_TOKEN || '').trim();
  if (!accountId || !token) throw new Error('Missing CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN');
  const route = '/workers/scripts/agiscorecard/secrets';
  const before = await cf(accountId, token, route);
  const beforeNames = before.map(x => x.name);
  const updated = [];
  for (const [workerKey, envKey] of OPTIONAL_SECRETS) {
    const val = String(env[envKey] || '').trim();
    if (!val) continue;
    await cf(accountId, token, route, 'PUT', { name: workerKey, text: val, type: 'secret_text' });
    updated.push(workerKey);
  }
  const after = await cf(accountId, token, route);
  const afterNames = new Set(after.map(x => x.name));
  for (const name of [...beforeNames, ...updated]) {
    assert.ok(afterNames.has(name), `Worker secret missing after sync: ${name}`);
  }
  console.log(JSON.stringify({ ok: true, worker: 'agiscorecard', synced_keys: updated, total_secrets: after.length }));
}

if (import.meta.url === `file://${process.argv[1]}`) {
  await syncUseCasesSecrets(process.env);
}
