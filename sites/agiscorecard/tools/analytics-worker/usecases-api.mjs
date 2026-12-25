// Pure-JS Cloudflare Workers module for AGI Scorecard:
//  1) Resend double-opt-in welcome email, 1-click HMAC /api/sub/confirm & /api/unsub (RFC 8058)
//  2) Svix HMAC-verified /api/resend/webhook (auto-suppress hard bounces & complaints)
//  3) Anti-spam /api/usecases/submit (honeypot + dwell + strict public HTTPS URL -> D1 pending_review)
//  4) Self-serve Creem /api/creem/checkout & HMAC /api/creem/webhook for $49/wk & $99 sponsor SKUs
//  5) Read-only MCP tool helper: searchAgentUseCases()
// Zero external dependencies; uses Web Crypto API (works identically in Workers & Node 22+).

const ORIGIN = 'https://agiscorecard.com';
const FROM_EMAIL = 'AGI Scorecard <digest@mail.agiscorecard.com>';

export const SPONSOR_SKUS = {
  sponsor_week_49: {
    productId: 'prod_5Q3LNpGQ8qXlIVIjUq6RYH',
    priceUsd: 49,
    label: 'Weekly Sponsor Slot (7 Days + 1 Weekly 5 Digest Mention)',
    successUrl: `${ORIGIN}/advertise?paid=1&sku=sponsor_week_49`,
  },
  sponsor_founding_99: {
    productId: 'prod_4Iqyxn9tWJ5f6rhOipAu2e',
    priceUsd: 99,
    label: 'Founding 30-Day Sponsor Bundle (30d Sitewide + 4 Digest Mentions)',
    successUrl: `${ORIGIN}/advertise?paid=1&sku=sponsor_founding_99`,
  },
};

const VALID_CATEGORIES = new Set([
  'software-devops',
  'ops-automation',
  'finance-billing',
  'research-synthesis',
  'marketing-growth',
  'ecommerce-sourcing',
  'personal-admin',
  'security-compliance',
]);

const STARTER_PROMPTS = [
  ['CI PR Root-Cause Fix (Claude Code)', 'Read the failing CI log and git diff origin/main...HEAD. State root cause in <=3 sentences, apply the minimal fix without weakening any assertion, and re-run the full test suite.'],
  ['Local Bank CSV Categorizer (DuckDB SQL)', 'Inspect headers + first 5 rows of ./statements/*.csv. Write categorize.sql using explicit merchant regex rules and DECIMAL(12,2) sums — never let an LLM sum currency in prose.'],
  ['SSRF + Redirect Fuzz Suite', 'Write unit tests rejecting localhost, 127.0.0.1, 10/8, 172.16/12, 192.168/16, 169.254.169.254, [::1], file://, and 302 redirects from public hosts to loopback.'],
  ['375px Mobile Overflow & Console Audit (Playwright MCP)', 'Open localhost at 1440x900 and 375x812. Report scrollWidth > innerWidth, console errors, failed 4xx/5xx requests, and primary CTA buttons shorter than 44px.'],
  ['2026 Post-IEEPA HTS Landed-Cost Check (SourceRadar MCP)', 'Call duty_stack_rules and duty_passport on https://source.agiscorecard.com/api/mcp to verify current HTS base + Section 301 + CBP MPF/HMF rates before wiring a supplier deposit.'],
];

const enc = new TextEncoder();

function toBase64Url(bytes) {
  let bin = '';
  for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

function fromBase64Url(str) {
  const padded = str.replace(/-/g, '+').replace(/_/g, '/') + '==='.slice((str.length + 3) % 4);
  const bin = atob(padded);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function toHex(bytes) {
  return Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
}

function timingSafeEqualStr(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string' || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

async function hmacSha256Bytes(keyBytes, messageStr) {
  const key = await crypto.subtle.importKey(
    'raw',
    keyBytes,
    { name: 'HMAC', hash: 'SHA-256' },
    false,
    ['sign']
  );
  const sig = await crypto.subtle.sign('HMAC', key, enc.encode(messageStr));
  return new Uint8Array(sig);
}

export function signingSecret(env) {
  return String(env?.UNSUB_SIGNING_SECRET || env?.D1_TTL_CRON_SECRET || env?.CREEM_WEBHOOK_SECRET || '');
}

export async function signEmailToken(email, purpose, secret) {
  if (!secret || !email || !purpose) return '';
  const payload = JSON.stringify({ e: String(email).toLowerCase(), p: String(purpose) });
  const body = toBase64Url(enc.encode(payload));
  const sig = toBase64Url(await hmacSha256Bytes(enc.encode(secret), `${purpose}:${body}`));
  return `${body}.${sig}`;
}

export async function verifyEmailToken(token, purpose, secret) {
  if (!secret || !token || typeof token !== 'string') return null;
  const parts = token.split('.');
  if (parts.length !== 2) return null;
  const [body, sig] = parts;
  const expected = toBase64Url(await hmacSha256Bytes(enc.encode(secret), `${purpose}:${body}`));
  if (!timingSafeEqualStr(sig, expected)) return null;
  try {
    const parsed = JSON.parse(new TextDecoder().decode(fromBase64Url(body)));
    if (parsed && parsed.p === purpose && typeof parsed.e === 'string' && parsed.e.includes('@')) {
      return parsed.e.toLowerCase();
    }
  } catch {}
  return null;
}

function escHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export async function sendWelcomeDigestEmail(env, email, lang = 'en') {
  const apiKey = env?.RESEND_API_KEY;
  if (!apiKey) return { sent: false, reason: 'resend_unconfigured' };
  const secret = signingSecret(env);
  const confirmToken = secret ? await signEmailToken(email, 'confirm', secret) : '';
  const unsubToken = secret ? await signEmailToken(email, 'unsub', secret) : '';
  const confirmUrl = confirmToken ? `${ORIGIN}/api/sub/confirm?t=${encodeURIComponent(confirmToken)}` : `${ORIGIN}/`;
  const unsubUrl = unsubToken ? `${ORIGIN}/api/unsub?t=${encodeURIComponent(unsubToken)}` : `${ORIGIN}/privacy`;
  const zh = String(lang || '').toLowerCase().startsWith('zh');
  const ja = String(lang || '').toLowerCase().startsWith('ja');

  const subject = zh
    ? '确认订阅：每周 5 条实证 AI Agent 用例（内含 5 条入门 Prompt）'
    : (ja ? '確認：毎週5選 検証済AIエージェント事例（入門プロンプト5本付き）' : 'Confirm your Weekly 5 AI Agent Use Cases (+ 5 starter prompts inside)');

  const promptsHtml = STARTER_PROMPTS.map(([t, p], i) =>
    `<li style="margin-bottom:12px"><strong>${i + 1}. ${escHtml(t)}</strong><br><code style="display:block;margin-top:4px;padding:8px;background:#f4f5f7;border-radius:6px;font-size:12.5px">${escHtml(p)}</code></li>`
  ).join('');

  const html = `<!doctype html><html><body style="font-family:system-ui,-apple-system,sans-serif;color:#111;line-height:1.6;max-width:600px;margin:0 auto;padding:20px">
    <h2 style="margin:0 0 8px">Welcome to AGI Scorecard — Weekly 5 Verified AI Agent Use Cases</h2>
    <p style="margin:0 0 14px">Click below to confirm your double opt-in subscription so you receive 5 source-verified agent workflows, copyable prompts, and failure modes every Monday:</p>
    <p style="margin:0 0 18px"><a href="${escHtml(confirmUrl)}" style="display:inline-block;padding:12px 20px;border-radius:8px;background:#4fc3a1;color:#091310;font-weight:700;text-decoration:none">Confirm Monday Weekly 5 Subscription →</a></p>
    <h3 style="margin:18px 0 8px">5 Starter Prompts You Can Run Today</h3>
    <ol style="padding-left:18px;margin:0 0 18px">${promptsHtml}</ol>
    <p style="font-size:12.5px;color:#555;border-top:1px solid #e5e7eb;padding-top:12px">Browse all 40+ verified trilingual use cases at <a href="${ORIGIN}/">${ORIGIN}/</a> · AGI-2027 Scorecard at <a href="${ORIGIN}/scorecard">${ORIGIN}/scorecard</a>.<br>
    Didn’t request this? Ignore this email or <a href="${escHtml(unsubUrl)}">unsubscribe in 1 click</a>.</p>
  </body></html>`;

  const text = `Confirm your Weekly 5 Verified AI Agent Use Cases subscription:\n${confirmUrl}\n\n5 Starter Prompts:\n` +
    STARTER_PROMPTS.map(([t, p], i) => `${i + 1}. ${t}\n   ${p}`).join('\n\n') +
    `\n\nUnsubscribe anytime: ${unsubUrl}\n`;

  try {
    const r = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        from: FROM_EMAIL,
        to: [email],
        subject,
        html,
        text,
        headers: {
          'List-Unsubscribe': `<${unsubUrl}>`,
          'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click',
        },
      }),
      signal: AbortSignal.timeout(8000),
    });
    if (!r.ok) {
      return { sent: false, reason: `resend_http_${r.status}` };
    }
    const data = await r.json().catch(() => ({}));
    return { sent: true, id: data.id || null };
  } catch {
    return { sent: false, reason: 'resend_fetch_error' };
  }
}

export async function handleConfirmOrUnsub(request, env, mode) {
  const url = new URL(request.url);
  const token = url.searchParams.get('t') || '';
  const secret = signingSecret(env);
  const email = await verifyEmailToken(token, mode, secret);
  if (!email) {
    return new Response(
      '<!doctype html><html><body style="font-family:system-ui;max-width:560px;margin:40px auto;padding:0 16px"><h1>Invalid or expired link</h1><p>This confirmation/unsubscribe link could not be verified. <a href="/">Return to AGI Scorecard</a>.</p></body></html>',
      { status: 400, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } }
    );
  }
  const now = Date.now();
  if (env?.EVENTS) {
    try {
      if (mode === 'confirm') {
        await env.EVENTS.prepare(
          "UPDATE subscribers SET status='confirmed', synced_ts=?, sync_note='double_opt_in_confirmed' WHERE email=? AND status NOT IN ('bounced','complained')"
        ).bind(now, email).run();
      } else {
        await env.EVENTS.prepare(
          "UPDATE subscribers SET status='unsubscribed', synced_ts=?, sync_note='one_click_unsub' WHERE email=?"
        ).bind(now, email).run();
      }
    } catch {}
  }
  const title = mode === 'confirm' ? 'Subscription confirmed' : 'Unsubscribed';
  const body = mode === 'confirm'
    ? 'You are confirmed for the Monday Weekly 5 Verified AI Agent Use Cases digest. You can unsubscribe with 1 click from any issue.'
    : 'Your address has been unsubscribed and suppressed from future digests.';
  return new Response(
    `<!doctype html><html><body style="font-family:system-ui;max-width:560px;margin:40px auto;padding:0 16px;background:#0a0b0e;color:#eef0f6"><h1>${title}</h1><p style="margin:12px 0;color:#98a0b3">${body}</p><p><a href="/" style="color:#4fc3a1">← Browse all 40 verified AI Agent use cases</a></p></body></html>`,
    { status: 200, headers: { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store' } }
  );
}

// Svix HMAC-SHA256 verification for Resend bounce & complaint webhooks
export async function handleResendWebhook(request, env) {
  if (request.method !== 'POST') return new Response('method', { status: 405 });
  const secretRaw = String(env?.RESEND_WEBHOOK_SECRET || '');
  if (!secretRaw) return new Response(JSON.stringify({ ok: false, error: 'webhook_secret_missing' }), { status: 401, headers: { 'content-type': 'application/json' } });

  const svixId = request.headers.get('svix-id') || '';
  const svixTs = request.headers.get('svix-timestamp') || '';
  const svixSig = request.headers.get('svix-signature') || '';
  if (!svixId || !svixTs || !svixSig) {
    return new Response(JSON.stringify({ ok: false, error: 'missing_svix_headers' }), { status: 401, headers: { 'content-type': 'application/json' } });
  }
  const tsNum = Number(svixTs);
  if (!Number.isFinite(tsNum) || Math.abs(Math.floor(Date.now() / 1000) - tsNum) > 300) {
    return new Response(JSON.stringify({ ok: false, error: 'stale_timestamp' }), { status: 401, headers: { 'content-type': 'application/json' } });
  }
  const rawBody = await request.text();
  const keyB64 = secretRaw.startsWith('whsec_') ? secretRaw.slice(6) : secretRaw;
  let keyBytes;
  try {
    const bin = atob(keyB64);
    keyBytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) keyBytes[i] = bin.charCodeAt(i);
  } catch {
    keyBytes = enc.encode(secretRaw);
  }
  const signedPayload = `${svixId}.${svixTs}.${rawBody}`;
  const expectedBytes = await hmacSha256Bytes(keyBytes, signedPayload);
  let binSig = '';
  for (let i = 0; i < expectedBytes.length; i++) binSig += String.fromCharCode(expectedBytes[i]);
  const expectedB64 = btoa(binSig);

  const candidates = svixSig.split(' ').map(s => s.split(',')[1]).filter(Boolean);
  const valid = candidates.some(c => timingSafeEqualStr(c, expectedB64));
  if (!valid) {
    return new Response(JSON.stringify({ ok: false, error: 'invalid_signature' }), { status: 401, headers: { 'content-type': 'application/json' } });
  }

  let evt;
  try { evt = JSON.parse(rawBody); } catch {
    return new Response(JSON.stringify({ ok: false, error: 'bad_json' }), { status: 400, headers: { 'content-type': 'application/json' } });
  }
  const type = String(evt?.type || '');
  const recipients = Array.isArray(evt?.data?.to) ? evt.data.to : (evt?.data?.email ? [evt.data.email] : []);
  let updated = 0;
  if (env?.EVENTS && (type === 'email.bounced' || type === 'email.complained')) {
    const nextStatus = type === 'email.bounced' ? 'bounced' : 'complained';
    const now = Date.now();
    for (const r of recipients) {
      const em = String(r || '').trim().toLowerCase();
      if (!em.includes('@')) continue;
      try {
        await env.EVENTS.prepare(
          'UPDATE subscribers SET status=?, synced_ts=?, sync_note=? WHERE email=?'
        ).bind(nextStatus, now, `resend_${type}`, em).run();
        updated++;
      } catch {}
    }
  }
  return new Response(JSON.stringify({ ok: true, type, updated }), { status: 200, headers: { 'content-type': 'application/json' } });
}

export function isSafePublicHttpsUrl(raw) {
  let u;
  try { u = new URL(String(raw || '').trim()); } catch { return false; }
  if (u.protocol !== 'https:') return false;
  const host = u.hostname.toLowerCase().replace(/^\[|\]$/g, '');
  if (!host || !host.includes('.')) return false;
  if (host === 'localhost' || host.endsWith('.local') || host.endsWith('.internal')) return false;
  if (/^\d{1,3}(\.\d{1,3}){3}$/.test(host) || host.includes(':')) return false;
  return true;
}

export async function handleUseCaseSubmit(request, env, corsHeaders = {}) {
  const headers = { 'content-type': 'application/json', 'cache-control': 'no-store', ...corsHeaders };
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: { 'access-control-allow-methods': 'POST', 'access-control-allow-headers': 'content-type', ...corsHeaders } });
  }
  if (request.method !== 'POST') return new Response(JSON.stringify({ ok: false, error: 'method_not_allowed' }), { status: 405, headers });
  let body;
  try { body = await request.json(); } catch { return new Response(JSON.stringify({ ok: false, error: 'bad_json' }), { status: 400, headers }); }

  // Honeypot trap: silently accept bots without storing
  if (String(body.website || '').trim()) {
    return new Response(JSON.stringify({ ok: true, queued: false }), { status: 200, headers });
  }
  const dwell = Number(body.dwell_ms || 0);
  if (!Number.isFinite(dwell) || dwell < 1500) {
    return new Response(JSON.stringify({ ok: false, error: 'Please spend a moment reviewing the form before submitting.' }), { status: 400, headers });
  }
  const title = String(body.title || '').trim().slice(0, 140);
  const agent = String(body.agent || 'other').trim().toLowerCase().replace(/[^a-z0-9_-]/g, '').slice(0, 40) || 'other';
  const category = String(body.category || '').trim().toLowerCase();
  const sourceUrl = String(body.source_url || '').trim().slice(0, 400);
  const prompt = String(body.prompt || '').trim().slice(0, 900);
  const failureMode = String(body.failure_mode || '').trim().slice(0, 500);
  const lang = ['en', 'zh', 'ja'].includes(String(body.lang || '').toLowerCase()) ? String(body.lang).toLowerCase() : 'en';

  if (title.length < 10) return new Response(JSON.stringify({ ok: false, error: 'Title must be at least 10 characters.' }), { status: 400, headers });
  if (!VALID_CATEGORIES.has(category)) return new Response(JSON.stringify({ ok: false, error: 'Invalid category.' }), { status: 400, headers });
  if (!isSafePublicHttpsUrl(sourceUrl)) return new Response(JSON.stringify({ ok: false, error: 'Source URL must be a valid public https:// URL.' }), { status: 400, headers });
  if (prompt.length < 20) return new Response(JSON.stringify({ ok: false, error: 'Prompt/blueprint must be at least 20 characters.' }), { status: 400, headers });
  if (failureMode.length < 15) return new Response(JSON.stringify({ ok: false, error: 'Please include an honest failure mode (>=15 characters).' }), { status: 400, headers });

  if (env?.EVENTS) {
    try {
      await env.EVENTS.prepare(
        'CREATE TABLE IF NOT EXISTS usecase_submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, created_ts INTEGER NOT NULL, day TEXT NOT NULL, title TEXT NOT NULL, agent TEXT NOT NULL, category TEXT NOT NULL, source_url TEXT NOT NULL, prompt TEXT NOT NULL, failure_mode TEXT NOT NULL, lang TEXT NOT NULL, status TEXT NOT NULL DEFAULT \'pending_review\')'
      ).run();
      const day = new Date().toISOString().slice(0, 10);
      const cnt = await env.EVENTS.prepare('SELECT COUNT(*) AS n FROM usecase_submissions WHERE day=?').bind(day).first();
      if (cnt && Number(cnt.n) >= 50) {
        return new Response(JSON.stringify({ ok: false, error: 'Daily submission cap reached; please try again tomorrow.' }), { status: 429, headers });
      }
      await env.EVENTS.prepare(
        'INSERT INTO usecase_submissions (created_ts, day, title, agent, category, source_url, prompt, failure_mode, lang, status) VALUES (?,?,?,?,?,?,?,?,?,\'pending_review\')'
      ).bind(Date.now(), day, title, agent, category, sourceUrl, prompt, failureMode, lang).run();
    } catch {
      return new Response(JSON.stringify({ ok: false, error: 'Storage unavailable; please retry.' }), { status: 500, headers });
    }
  }
  return new Response(JSON.stringify({ ok: true, queued: true, status: 'pending_review' }), { status: 200, headers });
}

function isBotOrQaCheckout(request, url) {
  const ua = String(request.headers.get('user-agent') || '').trim();
  if (!ua || /bot|crawl|spider|headless|curl|wget|python|node|probe|playwright/i.test(ua)) return true;
  if (request.headers.get('dnt') === '1' || request.headers.get('sec-gpc') === '1') return true;
  if (url.searchParams.has('ci_audit') || url.searchParams.has('__qa') || url.searchParams.has('__ci') || url.searchParams.has('ci')) return true;
  return false;
}

export async function handleCreemCheckout(request, env) {
  const url = new URL(request.url);
  if (request.method !== 'GET') return new Response('method', { status: 405 });
  const skuKey = String(url.searchParams.get('sku') || '').trim();
  const sku = SPONSOR_SKUS[skuKey];
  if (!sku) {
    return new Response(JSON.stringify({ ok: false, error: 'unknown_sku', allowed: Object.keys(SPONSOR_SKUS) }), {
      status: 400,
      headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
    });
  }
  if (isBotOrQaCheckout(request, url)) {
    return new Response(JSON.stringify({ ok: false, error: 'human_browser_required' }), {
      status: 403,
      headers: { 'content-type': 'application/json', 'cache-control': 'no-store' },
    });
  }
  const apiKey = env?.CREEM_API_KEY;
  if (!apiKey) {
    return new Response(null, { status: 302, headers: { Location: `${ORIGIN}/advertise#checkout-unavailable`, 'cache-control': 'no-store' } });
  }
  const apiBase = env?.CREEM_TEST_MODE === 'true' ? 'https://test-api.creem.io' : 'https://api.creem.io';
  try {
    const r = await fetch(`${apiBase}/v1/checkouts`, {
      method: 'POST',
      headers: { 'content-type': 'application/json', 'x-api-key': apiKey },
      body: JSON.stringify({
        product_id: sku.productId,
        success_url: sku.successUrl,
        metadata: { site: 'agiscorecard.com', sku: skuKey },
      }),
      signal: AbortSignal.timeout(8000),
    });
    if (!r.ok) {
      return new Response(JSON.stringify({ ok: false, error: `creem_http_${r.status}` }), { status: 502, headers: { 'content-type': 'application/json' } });
    }
    const data = await r.json();
    const checkoutUrl = String(data?.checkout_url || '');
    if (!checkoutUrl.startsWith('https://')) {
      return new Response(JSON.stringify({ ok: false, error: 'invalid_checkout_url' }), { status: 502, headers: { 'content-type': 'application/json' } });
    }
    if (env?.EVENTS) {
      try {
        const now = Date.now();
        await env.EVENTS.prepare(
          'INSERT INTO events (ts, day, name, location, label, path, ua_class) VALUES (?,?,?,?,?,?,?)'
        ).bind(now, new Date(now).toISOString().slice(0, 10), 'sponsor_checkout_click', 'advertise', skuKey, '/api/creem/checkout', 'human').run();
      } catch {}
    }
    return new Response(null, { status: 302, headers: { Location: checkoutUrl, 'cache-control': 'no-store' } });
  } catch {
    return new Response(JSON.stringify({ ok: false, error: 'creem_fetch_error' }), { status: 502, headers: { 'content-type': 'application/json' } });
  }
}

export async function handleCreemWebhook(request, env) {
  if (request.method !== 'POST') return new Response('method', { status: 405 });
  const secret = String(env?.CREEM_WEBHOOK_SECRET || '');
  const sig = String(request.headers.get('creem-signature') || '').trim();
  if (!secret || !sig) {
    return new Response(JSON.stringify({ ok: false, error: 'unauthorized' }), { status: 401, headers: { 'content-type': 'application/json' } });
  }
  const rawBody = await request.text();
  const expected = toHex(await hmacSha256Bytes(enc.encode(secret), rawBody));
  if (!timingSafeEqualStr(sig.toLowerCase(), expected.toLowerCase())) {
    return new Response(JSON.stringify({ ok: false, error: 'invalid_signature' }), { status: 401, headers: { 'content-type': 'application/json' } });
  }
  let evt;
  try { evt = JSON.parse(rawBody); } catch {
    return new Response(JSON.stringify({ ok: false, error: 'bad_json' }), { status: 400, headers: { 'content-type': 'application/json' } });
  }
  const eventType = String(evt?.eventType || evt?.type || 'unknown');
  const orderId = String(evt?.object?.order?.id || evt?.object?.id || evt?.id || 'unknown').slice(0, 80);
  const productId = String(evt?.object?.product?.id || evt?.object?.product_id || '').slice(0, 80);
  const amountCents = Number(evt?.object?.order?.amount || evt?.object?.amount || 0) || 0;
  if (env?.EVENTS) {
    try {
      await env.EVENTS.prepare(
        'CREATE TABLE IF NOT EXISTS sponsor_orders (order_id TEXT PRIMARY KEY, created_ts INTEGER NOT NULL, event_type TEXT NOT NULL, product_id TEXT, amount_cents INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT \'received\')'
      ).run();
      await env.EVENTS.prepare(
        'INSERT INTO sponsor_orders (order_id, created_ts, event_type, product_id, amount_cents, status) VALUES (?,?,?,?,?,?) ON CONFLICT(order_id) DO UPDATE SET event_type=excluded.event_type, status=excluded.status'
      ).bind(orderId, Date.now(), eventType, productId, amountCents, eventType.includes('completed') || eventType.includes('paid') ? 'paid' : 'received').run();
    } catch {}
  }
  return new Response(JSON.stringify({ ok: true, eventType, orderId }), { status: 200, headers: { 'content-type': 'application/json' } });
}

export function searchAgentUseCases(ledger, args = {}) {
  const cases = Array.isArray(ledger?.cases) ? ledger.cases : [];
  const lang = ['en', 'zh', 'ja'].includes(String(args.lang || '').toLowerCase()) ? String(args.lang).toLowerCase() : 'en';
  const cat = String(args.category || '').trim().toLowerCase();
  const agent = String(args.agent || '').trim().toLowerCase();
  const q = String(args.query || '').trim().toLowerCase();
  const limit = Math.max(1, Math.min(20, Number.isInteger(args.limit) ? args.limit : 8));

  const matches = cases.filter(c => {
    if (cat && c.category !== cat) return false;
    if (agent && !(c.agents || []).includes(agent)) return false;
    if (q) {
      const loc = c[lang] || c.en || {};
      const hay = `${loc.title || ''} ${loc.summary || ''} ${loc.prompt || ''} ${loc.failure_mode || ''} ${c.category} ${(c.agents || []).join(' ')}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  return {
    updated: ledger?.updated || null,
    lang,
    totalMatches: matches.length,
    directoryUrl: lang === 'zh' ? `${ORIGIN}/cn` : (lang === 'ja' ? `${ORIGIN}/ja/` : `${ORIGIN}/`),
    methodology: ledger?.methodology || '',
    results: matches.slice(0, limit).map(c => {
      const loc = c[lang] || c.en;
      const prefix = lang === 'zh' ? '/zh' : (lang === 'ja' ? '/ja' : '');
      return {
        id: c.id,
        category: c.category,
        agents: c.agents,
        evidence_grade: c.evidence_grade,
        title: loc.title,
        summary: loc.summary,
        prompt: loc.prompt,
        failure_mode: loc.failure_mode,
        source_name: c.source_name,
        source_url: c.source_url,
        url: `${ORIGIN}${prefix}/use-cases/${c.category}#${c.id}`,
      };
    }),
  };
}

function isAuthorizedInternal(request, env) {
  const secret = String(env?.D1_TTL_CRON_SECRET || '').trim();
  if (!secret) return false;
  const auth = String(request.headers.get('authorization') || '').trim();
  if (!auth.startsWith('Bearer ')) return false;
  return timingSafeEqualStr(auth.slice(7).trim(), secret);
}

const PRIVATE_JSON_HEADERS = {
  'content-type': 'application/json',
  'cache-control': 'no-store',
  'x-robots-tag': 'noindex, nofollow',
};

export async function handleInternalConfirmedSubscribers(request, env) {
  if (request.method !== 'GET') return new Response('method', { status: 405 });
  if (!isAuthorizedInternal(request, env)) {
    return new Response(JSON.stringify({ ok: false, error: 'unauthorized' }), { status: 401, headers: PRIVATE_JSON_HEADERS });
  }
  if (!env?.EVENTS) {
    return new Response(JSON.stringify({ ok: false, error: 'no_db' }), { status: 503, headers: PRIVATE_JSON_HEADERS });
  }
  try {
    const { results } = await env.EVENTS.prepare(
      "SELECT email, lang, created_ts FROM subscribers WHERE status='confirmed' ORDER BY created_ts ASC LIMIT 50"
    ).all();
    const rows = results || [];
    return new Response(JSON.stringify({ ok: true, count: rows.length, subscribers: rows }), { status: 200, headers: PRIVATE_JSON_HEADERS });
  } catch {
    return new Response(JSON.stringify({ ok: false, error: 'db_error' }), { status: 500, headers: PRIVATE_JSON_HEADERS });
  }
}

export async function handleInternalPendingUseCases(request, env) {
  if (request.method !== 'GET') return new Response('method', { status: 405 });
  if (!isAuthorizedInternal(request, env)) {
    return new Response(JSON.stringify({ ok: false, error: 'unauthorized' }), { status: 401, headers: PRIVATE_JSON_HEADERS });
  }
  if (!env?.EVENTS) {
    return new Response(JSON.stringify({ ok: false, error: 'no_db' }), { status: 503, headers: PRIVATE_JSON_HEADERS });
  }
  try {
    await env.EVENTS.prepare(
      "CREATE TABLE IF NOT EXISTS usecase_submissions (id INTEGER PRIMARY KEY AUTOINCREMENT, created_ts INTEGER NOT NULL, day TEXT NOT NULL, title TEXT NOT NULL, agent TEXT NOT NULL, category TEXT NOT NULL, source_url TEXT NOT NULL, prompt TEXT NOT NULL, failure_mode TEXT NOT NULL, lang TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending_review')"
    ).run();
    const { results } = await env.EVENTS.prepare(
      "SELECT id, day, title, agent, category, source_url, prompt, failure_mode, lang FROM usecase_submissions WHERE status='pending_review' ORDER BY created_ts DESC LIMIT 20"
    ).all();
    const rows = results || [];
    return new Response(JSON.stringify({ ok: true, count: rows.length, submissions: rows }), { status: 200, headers: PRIVATE_JSON_HEADERS });
  } catch {
    return new Response(JSON.stringify({ ok: false, error: 'db_error' }), { status: 500, headers: PRIVATE_JSON_HEADERS });
  }
}
