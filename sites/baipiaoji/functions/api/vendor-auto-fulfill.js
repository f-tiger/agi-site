import {
 CATS,
 json,
 resolveAdSku,
 validate,
 ensure,
 digest,
 publicStatus,
 fulfillCreem,
 scheduleStatements,
 seconds,
} from '../../lib/ad-commerce.js';
import { queueFleetGa4MpPurchase } from '../../../../tools/fleet-analytics/mp-purchase.mjs';

const MAX_BODY_BYTES = 65536;

function equalHex(a, b) {
 if (!a || !b || a.length !== b.length) return false;
 let diff = 0;
 for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
 return diff === 0;
}

async function authorize(request, env) {
 const bpjSecret = String(env?.BPJ_AUTO_FULFILL_SECRET || '').trim();
 const watchSecret = String(env?.ADS_WATCH_SECRET || '').trim();
 const secret = bpjSecret.length >= 16 ? bpjSecret : (!bpjSecret && watchSecret.length >= 32 ? watchSecret : '');
 if (!env?.HITS || !secret) return { ok: false, status: 503, code: 'not_configured' };

 const auth = String(request.headers.get('Authorization') || '');
 const token = auth.startsWith('Bearer ') ? auth.slice(7).trim() : '';
 if (!token || token.length > 512) return { ok: false, status: 401, code: 'unauthorized' };

 const [gotDigest, wantDigest] = await Promise.all([digest(token), digest(secret)]);
 if (!equalHex(gotDigest, wantDigest)) return { ok: false, status: 401, code: 'unauthorized' };
 return { ok: true, notifySecret: bpjSecret || secret };
}

function readField(obj, keys) {
 const meta = obj?.metadata && typeof obj.metadata === 'object' ? obj.metadata : {};
 for (const k of keys) {
  const v = meta[k];
  if (typeof v === 'string' && v.trim()) return v.trim();
 }
 const fields = Array.isArray(obj?.custom_fields) ? obj.custom_fields : [];
 const lowered = keys.map((k) => k.toLowerCase());
 for (const f of fields) {
  const fk = String(f?.key || f?.label || '').trim().toLowerCase();
  if (!lowered.includes(fk)) continue;
  const val = f?.text?.value ?? f?.dropdown?.value ?? f?.value ?? '';
  if (typeof val === 'string' && val.trim()) return val.trim();
 }
 return '';
}

function liveUrlOf(cat, lang) {
 const prefix = lang === 'zh' ? '' : '/en';
 if (cat === 'homepage') return `https://baipiaoji.com${prefix}/`;
 return `https://baipiaoji.com${prefix}/c/${encodeURIComponent(cat)}`;
}

function resolveEnvLivemode(env) {
 const creemKey = String(env?.CREEM_API_KEY || '').trim();
 if (env?.ADS_CREEM_MODE === 'test' || creemKey.startsWith('creem_test_')) return 0;
 return 1;
}

function defaultPitchFor(tier, lang) {
 if (tier === 'homepage79') {
  return lang === 'zh'
   ? '白嫖计首页精选赞助推荐 AI 工具（已通过自动化安全校验）'
   : 'Homepage Featured AI Tool (Automated Safety Verified)';
 }
 if (tier === 'fasttrack29') {
  return lang === 'zh'
   ? '极速免审自动上架 AI 工具推荐位（已通过自动化安全校验）'
   : 'Fast-Track Auto-Published AI Tool (Automated Safety Verified)';
 }
 return lang === 'zh' ? '已通过自动化安全校验的赞助推荐工具' : 'Verified Sponsored AI Tool';
}

function queueNotify(ctx, env, notifySecret, payload) {
 const rawUrl = env?.BPJ_NOTIFY_URL;
 const url = rawUrl === undefined ? 'https://siteready.agiscorecard.com/api/internal/bpj-creem-verify' : String(rawUrl || '').trim();
 if (!url || !notifySecret || !ctx || typeof ctx.waitUntil !== 'function') return;
 const p = fetch(url, {
  method: 'POST',
  headers: {
   Authorization: `Bearer ${notifySecret}`,
   'Content-Type': 'application/json',
   'User-Agent': 'BaiPiaoJi-AutoFulfill/1.0',
  },
  body: JSON.stringify({ action: 'notify', ...payload }),
  signal: AbortSignal.timeout(4000),
 }).catch(() => null);
 ctx.waitUntil(p);
}

export async function onRequestPost(ctx) {
 const { request, env } = ctx;
 const auth = await authorize(request, env);
 if (!auth.ok) return json({ ok: false, code: auth.code }, auth.status);

 const declaredLen = Number(request.headers.get('Content-Length') || 0);
 if (Number.isFinite(declaredLen) && declaredLen > MAX_BODY_BYTES) {
  return json({ ok: false, code: 'too_large' }, 413);
 }
 const raw = await request.text();
 if (raw.length > MAX_BODY_BYTES) return json({ ok: false, code: 'too_large' }, 413);

 let body;
 try {
  body = JSON.parse(raw);
 } catch {
  return json({ ok: false, code: 'badjson' }, 400);
 }
 if (!body || typeof body !== 'object') return json({ ok: false, code: 'badjson' }, 400);

 const action = String(body.action || '').trim();
 const eventId = String(body.event_id || '').trim().slice(0, 160);
 const eventType = String(body.event_type || '').trim().slice(0, 80);
 const obj = body.object && typeof body.object === 'object' ? body.object : null;
 if (!['fulfill', 'revoke'].includes(action) || !eventId || !obj) {
  return json({ ok: false, code: 'bad_event' }, 400);
 }

 const now = seconds();
 try {
  await ensure(env.HITS);
  const p = (sql, ...args) => env.HITS.prepare(sql).bind(...args);

  if (await p('SELECT id FROM bpj_ad_events WHERE id=?', eventId).first()) {
   return json({ ok: true, action, code: 'already', event_id: eventId });
  }

  if (action === 'revoke') {
   const txRawCandidates = [
    obj?.transaction?.id,
    typeof obj?.transaction === 'string' ? obj.transaction : '',
    obj?.order?.transaction,
    obj?.order?.id,
    obj?.checkout?.id,
    typeof obj?.id === 'string' && obj.id.startsWith('ch_') ? obj.id : '',
   ];
   const txCandidates = [...new Set(txRawCandidates.map((x) => String(x || '').trim()).filter(Boolean))];
   const checkoutId = String(obj?.checkout?.id || (typeof obj?.id === 'string' && obj.id.startsWith('ch_') ? obj.id : '')).trim();
   const bpjOrderId = String(obj?.metadata?.bpj_order || obj?.request_id || '').trim();
   if (!txCandidates.length && !checkoutId && !bpjOrderId) {
    return json({ ok: true, action: 'revoke', code: 'ignored' });
   }

   const reason = eventType === 'dispute.created' ? 'disputed' : 'refunded';
   const stmts = [];
   const intents = txCandidates.map((t) => 'creem:' + t);
   for (const intent of intents) {
    stmts.push(p('INSERT OR REPLACE INTO bpj_ad_reversals(intent,reason,created) VALUES(?,?,?)', intent, reason, now));
   }
   if (intents.length) {
    stmts.push(p(`UPDATE bpj_ad_checkout SET state=? WHERE intent IN (${intents.map(() => '?').join(',')})`, reason, ...intents));
   }
   if (checkoutId) {
    stmts.push(p('UPDATE bpj_ad_checkout SET state=? WHERE session=?', reason, checkoutId));
   }
   if (bpjOrderId) {
    stmts.push(p('UPDATE bpj_ad_checkout SET state=? WHERE id=?', reason, bpjOrderId));
   }
   stmts.push(p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)', eventId, eventType || 'refund.created', now));
   await env.HITS.batch(stmts);

   const toolName = readField(obj, ['toolName', 'tool_name', 'name']) || 'Placement';
   const toolUrl = readField(obj, ['toolUrl', 'tool_url', 'url']);
   queueNotify(ctx, env, auth.notifySecret, {
    status: 'revoked',
    tier: body.tier === 'homepage79' ? 'homepage79' : 'fasttrack29',
    tool_name: toolName,
    tool_url: toolUrl || undefined,
    order_id: String(obj?.order?.id || checkoutId || bpjOrderId || ''),
   });

   return json({ ok: true, action: 'revoke', code: reason, event_id: eventId });
  }

  // action === 'fulfill'
  const productId = String(
   body.product_id ||
    (typeof obj?.product === 'string' ? obj.product : obj?.product?.id) ||
    obj?.order?.product ||
    ''
  ).trim();
  const sku = resolveAdSku(env, body.tier || obj?.metadata?.tier, productId);
  if (!sku) return json({ ok: false, code: 'bad_tier' }, 400);

  const envLivemode = resolveEnvLivemode(env);
  const modeStr = String(obj?.mode || '').trim().toLowerCase();
  const sessionID = String(obj?.id || '').trim();
  const existingOrderId = String(obj?.metadata?.bpj_order || obj?.request_id || '').trim();

  if (existingOrderId) {
   const row = await p('SELECT * FROM bpj_ad_checkout WHERE id=?', existingOrderId).first();
   if (row) {
    if (row.price_cents !== sku.price_cents) {
     return json({ ok: false, action: 'fulfill', code: 'payment_mismatch' }, 409);
    }
    const normalizedMode = modeStr || (sessionID.startsWith('ch_test_') ? 'test' : (envLivemode ? 'live' : 'test'));
    const result = await fulfillCreem(env.HITS, { ...obj, mode: normalizedMode }, eventId, eventType || 'checkout.completed', now);
    if (!result.ok) return json({ ...result, action: 'fulfill' }, 409);
    if (result.code !== 'already') {
     queueNotify(ctx, env, auth.notifySecret, {
      status: 'live',
      tier: sku.tier === 'homepage79' ? 'homepage79' : 'fasttrack29',
      tool_name: row.name,
      tool_url: row.url,
      live_url: liveUrlOf(row.cat, 'en'),
      zh_live_url: liveUrlOf(row.cat, 'zh'),
      customer_email: String(obj?.customer?.email || '').trim() || undefined,
      order_id: String(obj?.order?.id || sessionID),
      amount_usd: Number((row.price_cents / 100).toFixed(2)),
      placement_ends_iso: result.ends_at || undefined,
     });
     queueFleetGa4MpPurchase(ctx, {
      measurementId: env.GA4_MEASUREMENT_ID || 'G-H79D948F4Z',
      apiSecret: env.GA4_MP_API_SECRET,
      transactionId: String(obj?.order?.id || sessionID),
      value: Number((row.price_cents / 100).toFixed(2)),
      currency: String(obj?.order?.currency || 'USD').toUpperCase(),
      itemId: 'bpj_' + sku.tier,
      itemName: sku.tier === 'homepage79' ? 'BaiPiaoJi Homepage Featured Sponsorship ($79)' : 'BaiPiaoJi Fast-Track Verified Listing ($29)',
      appSurface: 'baipiaoji.com',
      provider: 'creem',
      fulfillmentSource: 'vendor_auto_fulfill',
      livemode: envLivemode === 1 && normalizedMode !== 'test',
     });
    }
    return json({
     ...result,
     action: 'fulfill',
     tier: sku.tier,
     product_id: sku.product_id,
     days: row.days,
     live_url: liveUrlOf(row.cat, 'en'),
     zh_live_url: liveUrlOf(row.cat, 'zh'),
    });
   }
  }

  // Standalone Creem checkout (payment link / direct checkout without prior /api/ad-draft row)
  if (!/^ch_[A-Za-z0-9_-]+$/.test(sessionID)) {
   return json({ ok: false, action: 'fulfill', code: 'payment_mismatch' }, 409);
  }
  const objLivemode = modeStr
   ? (['prod', 'live'].includes(modeStr) ? 1 : 0)
   : (sessionID.startsWith('ch_test_') ? 0 : envLivemode);
  if (objLivemode !== envLivemode) {
   return json({ ok: false, action: 'fulfill', code: 'payment_mismatch' }, 409);
  }

  const checkoutStatus = String(obj?.status || '').trim().toLowerCase();
  if (checkoutStatus && !['completed', 'paid', 'succeeded'].includes(checkoutStatus)) {
   return json({ ok: false, action: 'fulfill', code: 'unpaid' }, 409);
  }
  const order = obj?.order && typeof obj.order === 'object' ? obj.order : {};
  const orderStatus = String(order?.status || '').trim().toLowerCase();
  if (orderStatus && !['paid', 'completed', 'succeeded'].includes(orderStatus)) {
   return json({ ok: false, action: 'fulfill', code: 'unpaid' }, 409);
  }

  const txRaw = order?.transaction?.id || order?.transaction || order?.id || sessionID;
  const txID = 'creem:' + String(txRaw);
  const currency = String(order?.currency || 'USD').trim().toLowerCase();
  const discount = Number(order?.discount_amount ?? 0);
  const tax = Number(order?.tax_amount ?? 0);
  const total = Number(order?.amount_paid ?? order?.amount_due ?? order?.amount ?? order?.sub_total ?? 0);
  const subtotal = Number(order?.sub_total ?? order?.amount ?? (total - tax));
  const exclusiveOK = subtotal === sku.price_cents && total === subtotal + tax;
  const inclusiveOK = subtotal + tax === sku.price_cents && total === sku.price_cents;

  if (
   !Number.isSafeInteger(tax) ||
   tax < 0 ||
   !Number.isSafeInteger(total) ||
   total <= 0 ||
   discount !== 0 ||
   currency !== 'usd' ||
   (!exclusiveOK && !inclusiveOK)
  ) {
   return json({ ok: false, action: 'fulfill', code: 'payment_mismatch' }, 409);
  }

  const existingByTx = await p('SELECT * FROM bpj_ad_checkout WHERE session=? OR intent=?', sessionID, txID).first();
  if (existingByTx && !['creating', 'pending'].includes(existingByTx.state)) {
   await p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)', eventId, eventType || 'checkout.completed', now).run();
   return json({
    ok: true,
    action: 'fulfill',
    code: 'already',
    tier: sku.tier,
    product_id: sku.product_id,
    days: existingByTx.days,
    live_url: liveUrlOf(existingByTx.cat, 'en'),
    zh_live_url: liveUrlOf(existingByTx.cat, 'zh'),
    ...publicStatus(existingByTx, now),
   });
  }

  const rawUrl = readField(obj, ['toolUrl', 'tool_url', 'url']);
  let parsedUrl = null;
  try {
   if (rawUrl) parsedUrl = new URL(rawUrl);
  } catch {}
  const rawName = readField(obj, ['toolName', 'tool_name', 'name']) || (parsedUrl ? parsedUrl.hostname : '');
  const rawPitch = readField(obj, ['pitch', 'toolPitch', 'tool_pitch', 'tagline']);
  const explicitLang = readField(obj, ['lang', 'locale']).toLowerCase();
  const lang = explicitLang === 'zh' ? 'zh' : explicitLang === 'en' ? 'en' : (/[\u4e00-\u9fff]/.test(rawName + rawPitch) ? 'zh' : 'en');
  const rawCat = readField(obj, ['cat', 'category']).toLowerCase();
  const placementCat = sku.homepage ? 'homepage' : (CATS.includes(rawCat) ? rawCat : 'agent');

  const input = validate(
   {
    name: rawName.slice(0, 60),
    url: rawUrl.slice(0, 300),
    pitch: (rawPitch || defaultPitchFor(sku.tier, lang)).slice(0, 140),
    cat: placementCat,
    lang,
   },
   { allowHomepage: sku.homepage }
  );

  if (input.error) {
   await p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)', eventId, 'rejected_safety:' + input.error, now).run();
   queueNotify(ctx, env, auth.notifySecret, {
    status: 'rejected_pending_refund',
    tier: sku.tier === 'homepage79' ? 'homepage79' : 'fasttrack29',
    tool_name: rawName.slice(0, 60) || 'Unnamed Tool',
    tool_url: rawUrl.slice(0, 300) || 'missing',
    order_id: String(order?.id || sessionID),
    amount_usd: Number((sku.price_cents / 100).toFixed(2)),
    reject_reason: input.error,
   });
   return json({ ok: false, action: 'fulfill', code: 'rejected_safety', reason: input.error }, 422);
  }

  const autoId = existingByTx?.id || (await digest('creem-auto:' + sessionID)).slice(0, 32);
  const tokenHash = await digest('internal-auto:' + sessionID + ':' + txID);
  const rowStub = { id: autoId, cat: input.cat, livemode: envLivemode, days: sku.days };

  await env.HITS.batch([
   p(
    `INSERT OR IGNORE INTO bpj_ad_checkout
     (id,token_hash,name,url,pitch,cat,lang,price_cents,currency,days,livemode,state,session,intent,created,paid_at,total_cents,tax_cents)
     VALUES(?,?,?,?,?,?,?,?,?,?,?,COALESCE((SELECT reason FROM bpj_ad_reversals WHERE intent=?),'pending'),?,?,?,?,?,?)`,
    autoId,
    tokenHash,
    input.name,
    input.url,
    input.pitch,
    input.cat,
    input.lang,
    sku.price_cents,
    'usd',
    sku.days,
    envLivemode,
    txID,
    sessionID,
    txID,
    now,
    now,
    total,
    tax
   ),
   ...scheduleStatements(env.HITS, rowStub, now),
   p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)', eventId, eventType || 'checkout.completed', now),
  ]);

  const saved = await p('SELECT * FROM bpj_ad_checkout WHERE id=?', autoId).first();
  const status = publicStatus(saved, now);

  queueNotify(ctx, env, auth.notifySecret, {
   status: 'live',
   tier: sku.tier === 'homepage79' ? 'homepage79' : 'fasttrack29',
   tool_name: input.name,
   tool_url: input.url,
   live_url: liveUrlOf(input.cat, 'en'),
   zh_live_url: liveUrlOf(input.cat, 'zh'),
   customer_email: String(obj?.customer?.email || '').trim() || undefined,
   order_id: String(order?.id || sessionID),
   amount_usd: Number((sku.price_cents / 100).toFixed(2)),
   placement_ends_iso: status.ends_at || undefined,
  });
  queueFleetGa4MpPurchase(ctx, {
   measurementId: env.GA4_MEASUREMENT_ID || 'G-H79D948F4Z',
   apiSecret: env.GA4_MP_API_SECRET,
   transactionId: String(order?.id || sessionID),
   value: Number((sku.price_cents / 100).toFixed(2)),
   currency: String(order?.currency || 'USD').toUpperCase(),
   itemId: 'bpj_' + sku.tier,
   itemName: sku.tier === 'homepage79' ? 'BaiPiaoJi Homepage Featured Sponsorship ($79)' : 'BaiPiaoJi Fast-Track Verified Listing ($29)',
   appSurface: 'baipiaoji.com',
   provider: 'creem',
   fulfillmentSource: 'vendor_auto_fulfill',
   livemode: envLivemode === 1 && objLivemode === 1,
  });

  return json({
   ...status,
   action: 'fulfill',
   tier: sku.tier,
   product_id: sku.product_id,
   days: sku.days,
   live_url: liveUrlOf(input.cat, 'en'),
   zh_live_url: liveUrlOf(input.cat, 'zh'),
  });
 } catch {
  return json({ ok: false, action, code: 'retry' }, 503);
 }
}
