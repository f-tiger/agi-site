// Payment state is private. Public listings expose only delivery fields.
export const CATS = ['chat','coding','image','design','video','audio','office','writing','search','study','agent','api','safety','local'];
export const json = (value, status=200) => new Response(JSON.stringify(value), {status, headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Robots-Tag':'noindex','Referrer-Policy':'no-referrer'}});
export const SCHEMA = [
`CREATE TABLE IF NOT EXISTS bpj_ad_checkout (
 id TEXT PRIMARY KEY, token_hash TEXT NOT NULL, name TEXT NOT NULL, url TEXT NOT NULL, pitch TEXT NOT NULL,
 cat TEXT NOT NULL, lang TEXT NOT NULL, price_cents INTEGER NOT NULL CHECK(price_cents>0), currency TEXT NOT NULL,
 days INTEGER NOT NULL CHECK(days>0), livemode INTEGER NOT NULL, state TEXT NOT NULL DEFAULT 'creating',
 session TEXT UNIQUE, intent TEXT UNIQUE, created INTEGER NOT NULL, paid_at INTEGER,
 slot INTEGER CHECK(slot BETWEEN 1 AND 3), starts_at INTEGER, ends_at INTEGER, total_cents INTEGER, tax_cents INTEGER
)`,
`CREATE INDEX IF NOT EXISTS bpj_ad_delivery ON bpj_ad_checkout(cat,state,slot,ends_at)`,
`CREATE TABLE IF NOT EXISTS bpj_ad_events (id TEXT PRIMARY KEY, type TEXT NOT NULL, created INTEGER NOT NULL)`,
`CREATE TABLE IF NOT EXISTS bpj_ad_reversals (intent TEXT PRIMARY KEY, reason TEXT NOT NULL, created INTEGER NOT NULL)`
];
export async function ensure(db) { await db.batch(SCHEMA.map(s=>db.prepare(s))); }
export const seconds = ()=>Math.floor(Date.now()/1000);
export async function digest(value) { return [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(value)))].map(x=>x.toString(16).padStart(2,'0')).join(''); }
export const BPJ_AD_SKUS = {
 default990:{tier:'default990',price_cents:990,days:14,default_product_id:'prod_59Q9WyDkWlvvUyZstynSOy',homepage:false},
 fasttrack29:{tier:'fasttrack29',price_cents:2900,days:14,default_product_id:'prod_5wDp6TvjQW1lnPSMG8yypV',homepage:false},
 homepage79:{tier:'homepage79',price_cents:7900,days:30,default_product_id:'prod_6JCAqhQP33y51EnElMNwJ9',homepage:true}
};
export function settings(env) {
 const price=Number(env.ADS_PRICE_CENTS||990), days=Number(env.ADS_DAYS||14), currency=String(env.ADS_CURRENCY||'USD').toLowerCase();
 const valid=Number.isSafeInteger(price)&&price>0&&price<=1000000&&Number.isSafeInteger(days)&&days>0&&days<=366&&['eur','usd','gbp'].includes(currency);
 let origin=String(env.ADS_PUBLIC_ORIGIN||'https://baipiaoji.com');
 let originOK=false;try{const u=new URL(origin);originOK=u.protocol==='https:'&&!u.username&&!u.password&&u.pathname==='/'&&!u.search&&!u.hash;origin=u.origin;}catch{}
 const creemKey=String(env.CREEM_API_KEY||'').trim();
 const creemProduct=String(env.CREEM_AD_PRODUCT_ID||env.CREEM_PRODUCT_ID||'').trim();
 const creemSecret=String(env.CREEM_WEBHOOK_SECRET||env.CREEM_WEBHOOK_SECRET_V2||'').trim();
 if(creemKey){
  const isTestKey=creemKey.startsWith('creem_test_')||env.ADS_CREEM_MODE==='test';
  const mode=env.ADS_CREEM_MODE||(isTestKey?'test':'live');
  const keyOK=['live','test'].includes(mode)&&(mode==='test'?isTestKey:!creemKey.startsWith('creem_test_'));
  const prodOK=/^prod_[A-Za-z0-9]+$/.test(creemProduct);
  return {provider:'creem',price,days,currency,mode,origin,valid,product_id:creemProduct,webhook_secret:creemSecret,ready:valid&&originOK&&!!env.HITS&&keyOK&&prodOK&&!!creemSecret};
 }
 const mode=env.ADS_STRIPE_MODE||'live';
 const key=String(env.STRIPE_SECRET_KEY||'');
 const keyOK=['live','test'].includes(mode)&&(mode==='test'?/^(sk|rk)_test_/:/^(sk|rk)_live_/).test(key);
 return {provider:'stripe',price,days,currency,mode,origin,valid,ready:valid&&originOK&&!!env.HITS&&keyOK&&!!env.STRIPE_WEBHOOK_SECRET};
}
export function resolveAdSku(env, tierInput='', productIdInput='') {
 const cfg=settings(env||{});
 const defaultProd=cfg.product_id||String(env?.CREEM_AD_PRODUCT_ID||env?.CREEM_PRODUCT_ID||BPJ_AD_SKUS.default990.default_product_id).trim();
 const fastProd=String(env?.CREEM_BPJ_FASTTRACK_PRODUCT_ID||BPJ_AD_SKUS.fasttrack29.default_product_id).trim();
 const homeProd=String(env?.CREEM_BPJ_HOMEPAGE_PRODUCT_ID||BPJ_AD_SKUS.homepage79.default_product_id).trim();
 const rawTier=String(tierInput||'').trim();
 const t=rawTier==='category990'?'default990':rawTier;
 const p=String(productIdInput||'').trim();
 let byProd='';
 if(p){
  if(p===fastProd)byProd='fasttrack29';
  else if(p===homeProd)byProd='homepage79';
  else if(p===defaultProd)byProd='default990';
  else return null;
 }
 if(t&&byProd&&t!==byProd)return null;
 const tier=t||byProd||'default990';
 if(tier==='fasttrack29')return {tier:'fasttrack29',price_cents:2900,days:14,product_id:fastProd,homepage:false};
 if(tier==='homepage79')return {tier:'homepage79',price_cents:7900,days:30,product_id:homeProd,homepage:true};
 if(tier==='default990')return {tier:'default990',price_cents:cfg.price,days:cfg.days,product_id:defaultProd,homepage:false};
 return null;
}
export function validate(b, opts={}) {
 const name=String(b.name||'').trim(), pitch=String(b.pitch||'').trim();
 const catOk=CATS.includes(b.cat)||(Boolean(opts?.allowHomepage)&&b.cat==='homepage');
 if(!name||name.length>60||!pitch||pitch.length>140||!catOk)return {error:'missing'};
 let u;try{u=new URL(String(b.url||''));}catch{return {error:'badurl'};}
 if(u.protocol!=='https:')return {error:'nothttps'};
 const host=u.hostname.toLowerCase();
 if(u.username||u.password||u.port||host.includes(':')||!host.includes('.')||/^[\d.]+$/.test(host)||/\.(localhost|local|localdomain|internal|test|invalid|example|arpa|onion)$/.test(host)||host==='localhost'||u.href.length>300)return {error:'badhost'};
 if(/https?:\/\/|www\.|[<>\x00-\x1f]/i.test(pitch)||/[<>\x00-\x1f]/.test(name))return {error:'nolinks'};
 const banned=['casino','gambling','betting','porn','escort','nsfw','crack','keygen','nulled','phishing','airdrop','forex signal','博彩','赌博','色情','成人','破解','私服','刷单','代开'];
 if(banned.some(w=>(name+' '+pitch+' '+host).toLowerCase().includes(w)))return {error:'refused'};
 return {name,pitch,url:u.href,cat:b.cat,lang:b.lang==='en'?'en':'zh'};
}
export async function creem(env,path,payload,mode='live') {
 const base=mode==='test'?'https://test-api.creem.io/v1/':'https://api.creem.io/v1/';
 const headers={'x-api-key':String(env.CREEM_API_KEY||'').trim(),'Accept':'application/json'};
 if(payload)headers['Content-Type']='application/json';
 const r=await fetch(base+path,{method:payload?'POST':'GET',headers,body:payload?JSON.stringify(payload):undefined,signal:AbortSignal.timeout(15000)});
 if(!r.ok)throw Error('payment_provider_unavailable');
 return r.json();
}
export async function creemSignature(secret,header,raw) {
 const clean=String(header||'').trim().replace(/^sha256=/i,'').toLowerCase();
 if(!secret||!/^[a-f0-9]{64}$/.test(clean))return false;
 const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const bytes=await crypto.subtle.sign('HMAC',key,new TextEncoder().encode(raw));
 const want=[...new Uint8Array(bytes)].map(x=>x.toString(16).padStart(2,'0')).join('');
 if(clean.length!==want.length)return false;
 let d=0;for(let i=0;i<want.length;i++)d|=clean.charCodeAt(i)^want.charCodeAt(i);
 return d===0;
}
export async function stripe(env,path,form,key) {
 const headers={Authorization:`Bearer ${env.STRIPE_SECRET_KEY}`,'Stripe-Version':'2025-06-30.basil'};
 if(form)headers['Content-Type']='application/x-www-form-urlencoded';
 if(key)headers['Idempotency-Key']=key;
 const r=await fetch('https://api.stripe.com/v1/'+path,{method:form?'POST':'GET',headers,body:form?new URLSearchParams(form):undefined,signal:AbortSignal.timeout(15000)});
 if(!r.ok)throw Error('payment_provider_unavailable');
 return r.json();
}
export async function signature(secret,header,raw) {
 const fields=String(header||'').split(',').map(x=>x.trim().split('='));
 const t=fields.find(x=>x[0]==='t')?.[1];
 if(!/^\d+$/.test(t||'')||Math.abs(seconds()-Number(t))>300)return false;
 const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);
 const bytes=await crypto.subtle.sign('HMAC',key,new TextEncoder().encode(t+'.'+raw));
 const want=[...new Uint8Array(bytes)].map(x=>x.toString(16).padStart(2,'0')).join('');
 return fields.filter(x=>x[0]==='v1').some(([,sig])=>{if(sig.length!==want.length)return false;let d=0;for(let i=0;i<want.length;i++)d|=sig.charCodeAt(i)^want.charCodeAt(i);return d===0;});
}
export function publicStatus(row,now=seconds()) {
 let state=row.state;
 if(state==='paid')state=now<row.starts_at?'queued':now>=row.ends_at?'expired':'live';
 return {ok:true,id:row.id,state,slot:row.slot,starts_at:row.starts_at?new Date(row.starts_at*1000).toISOString():null,ends_at:row.ends_at?new Date(row.ends_at*1000).toISOString():null,cat:row.cat};
}
export async function fulfillCreem(db,obj,eventID,eventType,now=seconds()) {
 const id=obj?.metadata?.bpj_order||obj?.request_id;
 const row=await db.prepare('SELECT * FROM bpj_ad_checkout WHERE id=?').bind(id||'').first();
 if(!row)throw Error('order_not_found');
 const order=obj?.order||{};
 const livemode=obj?.mode==='prod'||obj?.mode==='live'?1:0;
 const sessionID=String(obj?.id||'');
 const txID='creem:'+String(order.transaction||order.id||sessionID);
 const discount=Number(order.discount_amount??0);
 const subtotal=Number(order.sub_total??order.amount??row.price_cents);
 const tax=Number(order.tax_amount??0);
 const total=Number(order.amount_paid??order.amount_due??(subtotal+tax));
 const currency=String(order.currency||row.currency).toLowerCase();
 const exclusiveOK=subtotal===row.price_cents&&total===subtotal+tax;
 const inclusiveOK=subtotal+tax===row.price_cents&&total===row.price_cents;
 if(!/^ch_/.test(sessionID)||livemode!==row.livemode||(row.session&&row.session!==sessionID)||
    discount!==0||(!exclusiveOK&&!inclusiveOK)||currency!==row.currency||!Number.isSafeInteger(tax)||tax<0)
  return {ok:false,code:'payment_mismatch'};
 const active=['creating','pending'].includes(row.state);
 if(!active)return {ok:true,code:'already',...publicStatus(row,now)};
 const p=(sql,...args)=>db.prepare(sql).bind(...args);
 await db.batch([
  p(`UPDATE bpj_ad_checkout SET session=?,intent=?,total_cents=?,tax_cents=?,paid_at=?,
    state=COALESCE((SELECT reason FROM bpj_ad_reversals WHERE intent=?),'pending')
    WHERE id=? AND state IN ('creating','pending')`,sessionID,txID,total,tax,now,txID,id),
  ...scheduleStatements(db,row,now),
  p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)',eventID,eventType,now)
 ]);
 return publicStatus(await p('SELECT * FROM bpj_ad_checkout WHERE id=?',id).first(),now);
}
// All statements run in ONE D1 transaction. Lane selection is serialized with the
// update, so two concurrent payments cannot reserve the same lane/time interval.
export async function fulfill(db,s,eventID,eventType,now=seconds()) {
 const id=s.metadata?.bpj_order;
 const row=await db.prepare('SELECT * FROM bpj_ad_checkout WHERE id=?').bind(id||'').first();
 if(!row)throw Error('order_not_found');
 if(s.payment_status!=='paid')return {ok:true,code:'unpaid'};
 const tax=Number(s.total_details?.amount_tax||0);
 if(s.mode!=='payment'||s.client_reference_id!==id||!/^cs_/.test(s.id||'')||!/^pi_/.test(s.payment_intent||'')||
    Number(s.livemode)!==row.livemode||(row.session&&row.session!==s.id)||
    s.amount_subtotal!==row.price_cents||s.currency!==row.currency||
    !Number.isSafeInteger(tax)||tax<0||s.amount_total!==row.price_cents+tax||
    Number(s.total_details?.amount_discount||0)!==0||Number(s.total_details?.amount_shipping||0)!==0)
   return {ok:false,code:'payment_mismatch'};
 const active=['creating','pending'].includes(row.state);
 if(!active)return {ok:true,code:'already',...publicStatus(row,now)};
 const p=(sql,...args)=>db.prepare(sql).bind(...args);
 await db.batch([
  p(`UPDATE bpj_ad_checkout SET session=?,intent=?,total_cents=?,tax_cents=?,paid_at=?,
    state=COALESCE((SELECT reason FROM bpj_ad_reversals WHERE intent=?),'pending')
    WHERE id=? AND state IN ('creating','pending')`,s.id,s.payment_intent,s.amount_total,tax,now,s.payment_intent,id),
  ...scheduleStatements(db,row,now),
  p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)',eventID,eventType,now)
 ]);
 return publicStatus(await p('SELECT * FROM bpj_ad_checkout WHERE id=?',id).first(),now);
}

// Shared by Stripe and verified chain payments; always used inside the payment batch.
export function scheduleStatements(db,row,now) {
 const id=row.id,p=(sql,...args)=>db.prepare(sql).bind(...args);
 return [
  p(`UPDATE bpj_ad_checkout SET slot=(
    WITH lanes(n) AS (VALUES(1),(2),(3)) SELECT n FROM lanes
    ORDER BY MAX(?,COALESCE((SELECT MAX(ends_at) FROM bpj_ad_checkout q WHERE q.cat=? AND q.livemode=? AND q.slot=n AND q.state='paid'),0)),n LIMIT 1
    ) WHERE id=? AND state='pending' AND paid_at IS NOT NULL AND starts_at IS NULL`,now,row.cat,row.livemode,id),
  p(`UPDATE bpj_ad_checkout SET starts_at=MAX(?,COALESCE((SELECT MAX(q.ends_at) FROM bpj_ad_checkout q
    WHERE q.id<>? AND q.cat=? AND q.livemode=? AND q.slot=(SELECT slot FROM bpj_ad_checkout WHERE id=?) AND q.state='paid'),0))
    WHERE id=? AND state='pending' AND paid_at IS NOT NULL AND starts_at IS NULL`,now,id,row.cat,row.livemode,id,id),
  p(`UPDATE bpj_ad_checkout SET ends_at=starts_at+days*86400,state='paid' WHERE id=? AND state='pending' AND paid_at IS NOT NULL AND starts_at IS NOT NULL`,id)
 ];
}
