import {json,settings,resolveAdSku,validate,ensure,digest,creem,stripe,seconds} from '../../lib/ad-commerce.js';
import {getAccount,normalizeEmail,tokenFrom} from '../../lib/free-account.js';

const CANONICAL_ORIGIN = 'https://baipiaoji.com';
const RESEND_ENDPOINT = 'https://api.resend.com/emails';
const DEFAULT_MAIL_FROM = 'BaiPiaoJi <verify@baipiaoji.com>';

function timingSafeEqualHex(a, b) {
 const sa = String(a || '');
 const sb = String(b || '');
 if (sa.length !== sb.length || sa.length === 0) return false;
 let diff = 0;
 for (let i = 0; i < sa.length; i++) {
  diff |= sa.charCodeAt(i) ^ sb.charCodeAt(i);
 }
 return diff === 0;
}

export async function ensureRescueSchema(db) {
 await db.prepare(`CREATE TABLE IF NOT EXISTS bpj_ad_rescue (
  order_id TEXT PRIMARY KEY,
  account_id TEXT NOT NULL,
  email TEXT NOT NULL,
  checkout_url TEXT NOT NULL,
  tier TEXT NOT NULL,
  lang TEXT NOT NULL,
  created INTEGER NOT NULL,
  rescued_at INTEGER,
  unsub_token TEXT NOT NULL
 )`).run();
}

function resolveRescueMailFrom(env) {
 const from = String(env?.ACCOUNT_MAIL_FROM || DEFAULT_MAIL_FROM).trim();
 if (!from || /[\r\n]/.test(from)) return '';
 const addr = from.match(/<([^<>]+)>\s*$/)?.[1] || from;
 return /^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(addr.trim().toLowerCase()) ? from : '';
}

function buildRescueEmail({ origin, row }) {
 const isEn = row.lang === 'en';
 const prefix = isEn ? '/en' : '';
 const priceLabel = `$${(Number(row.price_cents || 0) / 100).toFixed(row.price_cents % 100 === 0 ? 0 : 2)}`;
 const badgeUrl = `${origin}${prefix}/submit#vendorBadgeTrack`;
 const unsubUrl = `${origin}${prefix}/unsubscribe?t=${encodeURIComponent(row.unsub_token)}`;
 const safeName = String(row.name || '').replace(/[\r\n]+/g, ' ').slice(0, 60);

 if (isEn) {
  return {
   subject: `Finish your BaiPiaoJi ${priceLabel} Fast-Track slot for ${safeName} (or use $0 SVG badge)`,
   text: [
    `Your Creem checkout draft for "${safeName}" (${priceLabel} one-time · ${row.days} days, 100% refund if eligibility fails) is still waiting:`,
    row.checkout_url,
    '',
    `Prefer $0 instead? Paste our self-hosted SVG badge on your homepage and verify live for 7-day priority review:`,
    badgeUrl,
    '',
    `This is a single 1-touch checkout reminder for your signed-in BaiPiaoJi founder draft. Unsubscribe anytime: ${unsubUrl}`,
   ].join('\n'),
  };
 }
 return {
  subject: `继续完成「${safeName}」白嫖计 ${priceLabel} 优先核实赞助位（或选 $0 SVG 徽章提速）`,
  text: [
   `您登录白嫖计账户创建的「${safeName}」Creem 一次性赞助草稿（${priceLabel} · ${row.days} 天，未通过安全校验 100% 原路退款）尚未完成支付，可由此继续：`,
   row.checkout_url,
   '',
   `如果暂不付费，也可以零成本挂上自托管 SVG 社区徽章并实时核验，进入 7 天优先人工核实队列：`,
   badgeUrl,
   '',
   `此邮件为单次放弃支付提醒（绝不重复发送）。随时一键退订：${unsubUrl}`,
  ].join('\n'),
 };
}

export async function dispatchAbandonedAdDraftRescue({
 env,
 origin = 'https://baipiaoji.com',
 now = seconds(),
 dryRun = false,
 minAgeSeconds = 1800,
 maxAgeSeconds = 23 * 3600,
 fetchImpl = fetch,
}) {
 await ensure(env.HITS);
 await ensureRescueSchema(env.HITS);

 const minAge = Math.max(60, Math.min(22 * 3600, Number(minAgeSeconds) || 1800));
 const maxAge = Math.max(minAge + 60, Math.min(72 * 3600, Number(maxAgeSeconds) || 23 * 3600));
 const cutoffLatest = now - minAge;
 const cutoffEarliest = now - maxAge;

 const rowsRes = await env.HITS.prepare(
  `SELECT r.order_id, r.account_id, r.email, r.checkout_url, r.tier, r.lang, r.created, r.unsub_token,
          c.name, c.cat, c.price_cents, c.currency, c.days
   FROM bpj_ad_rescue r
   JOIN bpj_ad_checkout c ON c.id = r.order_id
   WHERE c.state = 'pending'
     AND r.rescued_at IS NULL
     AND r.created <= ?
     AND r.created >= ?
   ORDER BY r.created ASC
   LIMIT 10`
 ).bind(cutoffLatest, cutoffEarliest).all();
 const rows = rowsRes?.results || [];

 const eligibleRows = [];
 let skippedUnsub = 0;
 for (const row of rows) {
  const email = normalizeEmail(row.email);
  if (!/^[^\s@]+@[^\s@.]+(\.[^\s@.]+)+$/.test(email)) continue;
  let optedOut = false;
  try {
   const unsubRow = await env.HITS.prepare(
    "SELECT status FROM subs WHERE lower(email) = ? AND status IN ('unsub', 'unsubscribed', 'blocked') LIMIT 1"
   ).bind(email).first();
   if (unsubRow) optedOut = true;
  } catch {}
  if (optedOut) {
   await env.HITS.prepare('UPDATE bpj_ad_rescue SET rescued_at = -1 WHERE order_id = ? AND rescued_at IS NULL')
    .bind(row.order_id)
    .run();
   skippedUnsub++;
   continue;
  }
  eligibleRows.push({ ...row, email });
 }

 const resendKey = String(env?.RESEND_API_KEY || '').trim();
 const mailFrom = resolveRescueMailFrom(env);
 if (!resendKey || !mailFrom) {
  return {
   ok: true,
   mode: 'standby_missing_resend_key',
   eligible: eligibleRows.length,
   sent: 0,
   failed: 0,
   skipped_unsub: skippedUnsub,
  };
 }
 if (dryRun) {
  return {
   ok: true,
   mode: 'dry_run',
   eligible: eligibleRows.length,
   sent: 0,
   failed: 0,
   skipped_unsub: skippedUnsub,
  };
 }

 let sent = 0;
 let failed = 0;
 for (const row of eligibleRows) {
  const { subject, text } = buildRescueEmail({ origin, row });
  const unsubEndpoint = `${origin}/api/unsubscribe?t=${encodeURIComponent(row.unsub_token)}`;
  try {
   const res = await fetchImpl(RESEND_ENDPOINT, {
    method: 'POST',
    redirect: 'manual',
    signal: AbortSignal.timeout(10000),
    headers: {
     Authorization: `Bearer ${resendKey}`,
     'Content-Type': 'application/json',
     'Idempotency-Key': `bpj-ad-rescue-${row.order_id}`,
    },
    body: JSON.stringify({
     from: mailFrom,
     to: [row.email],
     reply_to: 'hello@baipiaoji.com',
     subject,
     text,
     headers: {
      'List-Unsubscribe': `<${unsubEndpoint}>`,
      'List-Unsubscribe-Post': 'List-Unsubscribe=One-Click',
     },
    }),
   });
   if (res.ok) {
    await env.HITS.prepare('UPDATE bpj_ad_rescue SET rescued_at = ? WHERE order_id = ? AND rescued_at IS NULL')
     .bind(now, row.order_id)
     .run();
    sent++;
   } else {
    failed++;
   }
  } catch {
   failed++;
  }
 }

 return {
  ok: true,
  mode: 'active_resend_rescue',
  eligible: eligibleRows.length,
  sent,
  failed,
  skipped_unsub: skippedUnsub,
 };
}

export async function onRequestPost({request,env}) {
 const reqOrigin = new URL(request.url).origin;
 const origin = request.headers.get('Origin');
 if(origin && origin !== reqOrigin) return json({ok:false,code:'origin'},403);
 if(Number(request.headers.get('Content-Length')||0)>4096)return json({ok:false,code:'too_large'},413);
 const raw=await request.text();if(raw.length>4096)return json({ok:false,code:'too_large'},413);
 let b=null;try{b=JSON.parse(raw);}catch{}

 if(b && typeof b==='object' && b.action==='rescue_abandoned'){
  const secret = String(env?.ADS_WATCH_SECRET || '').trim();
  if(!env?.HITS || secret.length < 32) return json({ok:false,code:'not_configured'},503);
  const auth = String(request.headers.get('Authorization') || '');
  const bearer = auth.startsWith('Bearer ') ? auth.slice(7).trim() : '';
  if(!bearer || !timingSafeEqualHex(await digest(secret), await digest(bearer))){
   return json({ok:false,code:'unauthorized'},401);
  }
  try{
   const result = await dispatchAbandonedAdDraftRescue({
    env,
    origin: CANONICAL_ORIGIN,
    now: seconds(),
    dryRun: b.dry_run === true,
    minAgeSeconds: b.min_age_seconds,
    maxAgeSeconds: b.max_age_seconds,
    fetchImpl: env?.__AD_RESCUE_FETCH || fetch,
   });
   return json(result, 200);
  }catch{
   return json({ok:false,code:'temporarily_unavailable'},503);
  }
 }

 const config=settings(env);
 if(!config.ready)return json({ok:false,code:'not_configured'},503);
 if(!b||typeof b!=='object')return json({ok:false,code:'badjson'},400);
 if(b.website)return json({ok:false,code:'refused'},400);
 const sku=resolveAdSku(env,b.tier,b.product_id);
 if(!sku)return json({ok:false,code:'bad_tier'},400);
 const input=validate(sku.homepage?{...b,cat:'homepage'}:b,{allowHomepage:sku.homepage});
 if(input.error)return json({ok:false,code:input.error},400);
 if(b.accept_queue!==true)return json({ok:false,code:'queue_consent'},400);
 // A client-generated capability makes retries recover the SAME Checkout Session.
 // Only its hash is stored. It is never put in a query string or a payment URL.
 const token=String(b.order_token||'');
 if(!/^[a-f0-9]{64}$/.test(token))return json({ok:false,code:'bad_token'},400);
 const hash=await digest(token), id=hash.slice(0,32),now=seconds();
 try {
  await ensure(env.HITS);
  await env.HITS.prepare(`INSERT OR IGNORE INTO bpj_ad_checkout
   (id,token_hash,name,url,pitch,cat,lang,price_cents,currency,days,livemode,created)
   SELECT ?,?,?,?,?,?,?,?,?,?,?,? WHERE (SELECT COUNT(*) FROM bpj_ad_checkout WHERE url=? AND created>?)<5`).bind(id,hash,input.name,input.url,input.pitch,input.cat,input.lang,sku.price_cents,config.currency,sku.days,config.mode==='live'?1:0,now,input.url,now-3600).run();
  const row=await env.HITS.prepare('SELECT * FROM bpj_ad_checkout WHERE id=?').bind(id).first();
  if(!row)return json({ok:false,code:'rate_limited'},429);
  if(!['creating','pending'].includes(row.state))return json({ok:false,code:'order_exists',id},409);
  if(row.name!==input.name||row.url!==input.url||row.pitch!==input.pitch||row.cat!==input.cat||row.price_cents!==sku.price_cents||row.days!==sku.days)return json({ok:false,code:'order_changed',id},409);
  if(now-row.created>23*3600||(!row.session&&now-row.created>1800))return json({ok:false,code:'order_expired',id},409);
  const base=config.origin+(row.lang==='en'?'/en':'');
  if(config.provider==='creem'){
   let s;
   if(row.session)s=await creem(env,'checkouts?checkout_id='+encodeURIComponent(row.session),null,config.mode);
   else s=await creem(env,'checkouts',{
    product_id:sku.product_id,
    request_id:id,
    success_url:base+'/advertise.html?payment=returned',
    metadata:{bpj_order:id,cat:row.cat,days:String(row.days),tier:sku.tier,toolName:row.name,toolUrl:row.url,pitch:row.pitch,lang:row.lang}
   },config.mode);
   const liveSession=s?.mode==='prod'||s?.mode==='live'?1:0;
   const checkoutUrl=String(s?.checkout_url||'');
   if(!/^ch_/.test(s?.id||'')||!/^https:\/\/([a-z0-9-]+\.)?creem\.io\//.test(checkoutUrl)||liveSession!==row.livemode)
    return json({ok:false,code:'checkout_unavailable',id},502);
   await env.HITS.prepare("UPDATE bpj_ad_checkout SET session=?,state='pending' WHERE id=? AND state='creating'").bind(s.id,id).run();
   // Capture opt-in rescue row strictly for authenticated verified founders (zero extra queries on anonymous drafts).
   if(tokenFrom(request) && b.rescue_opt_in !== false){
    try{
     const user = await getAccount(request, env).catch(() => null);
     const verifiedEmail = user && user.id && user.email && Number(user.email_verified) === 1 && !user.qa
      ? normalizeEmail(user.email)
      : '';
     if(verifiedEmail){
      await ensureRescueSchema(env.HITS);
      const unsubToken = crypto.randomUUID().replace(/-/g, '').slice(0, 24);
      await env.HITS.prepare(
       `INSERT OR IGNORE INTO bpj_ad_rescue
        (order_id, account_id, email, checkout_url, tier, lang, created, rescued_at, unsub_token)
        VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?)`
      ).bind(id, user.id, verifiedEmail, checkoutUrl, sku.tier, row.lang, now, unsubToken).run();
     }
    }catch{}
   }
   return json({ok:true,id,provider:'creem',tier:sku.tier,price_cents:row.price_cents,days:row.days,pay_url:checkoutUrl});
  }
  let s;
  if(row.session)s=await stripe(env,'checkout/sessions/'+encodeURIComponent(row.session));
  else s=await stripe(env,'checkout/sessions',{
   mode:'payment',client_reference_id:id,'metadata[bpj_order]':id,'payment_intent_data[metadata][bpj_order]':id,
   'line_items[0][quantity]':'1','line_items[0][price_data][currency]':row.currency,
   'line_items[0][price_data][unit_amount]':String(row.price_cents),
   'line_items[0][price_data][tax_behavior]':'exclusive',
   'line_items[0][price_data][product_data][name]':`BPJ ${row.cat} sponsored slot / ${row.days} days`,
   'automatic_tax[enabled]':env.ADS_AUTOMATIC_TAX==='true'?'true':'false',
   'adaptive_pricing[enabled]':'false',
   'custom_text[submit][message]':'Three sponsored slots per category. Paid orders queue automatically when full. Term starts at scheduled display time. No traffic or sales guarantee. One-time payment; no automatic renewal.',
   success_url:base+'/advertise.html?payment=returned',cancel_url:base+'/advertise.html?payment=cancelled',
   expires_at:String(row.created+3600)
  },'bpj-ad-'+id);
  if(!s.url||!s.url.startsWith('https://checkout.stripe.com/')||Number(s.livemode)!==row.livemode)return json({ok:false,code:'checkout_unavailable',id},502);
  await env.HITS.prepare("UPDATE bpj_ad_checkout SET session=?,state='pending' WHERE id=? AND state='creating'").bind(s.id,id).run();
  return json({ok:true,id,provider:'stripe',pay_url:s.url});
 }catch{return json({ok:false,code:'temporarily_unavailable',id},503);}
}
