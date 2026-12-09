import {DatabaseSync} from 'node:sqlite';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {settings,creemSignature,ensure} from '../lib/ad-commerce.js';
import {onRequestPost as draftEndpoint} from '../functions/api/ad-draft.js';
import {onRequestPost as webhookEndpoint} from '../functions/api/ad-webhook.js';
import {onRequestGet as adsEndpoint} from '../functions/api/ads.js';

function db(){
 const sql=new DatabaseSync(':memory:');
 return {
  sql,
  prepare(query){
   return {
    args:[],
    bind(...a){this.args=a;return this;},
    async first(){return sql.prepare(query).get(...this.args)||null;},
    async all(){return {results:sql.prepare(query).all(...this.args)};},
    async run(){return {meta:{changes:sql.prepare(query).run(...this.args).changes}};},
    query
   };
  },
  async batch(items){
   sql.exec('BEGIN');
   try{
    const out=[];
    for(const s of items)out.push({meta:{changes:sql.prepare(s.query).run(...s.args).changes}});
    sql.exec('COMMIT');
    return out;
   }catch(e){
    sql.exec('ROLLBACK');
    throw e;
   }
  }
 };
}

const SECRET='whsec_creem_unit_test_secret_123456';
const sign=raw=>crypto.createHmac('sha256',SECRET).update(raw).digest('hex');
const oldFetch=globalThis.fetch;
let creemCalls=[];
globalThis.fetch=async(url,opt={})=>{
 creemCalls.push({url:String(url),method:opt.method||'GET',body:opt.body?JSON.parse(opt.body):null});
 const cid=`ch_creem_live_00${creemCalls.length}`;
 return Response.json({
  id:cid,
  mode:'prod',
  object:'checkout',
  status:'pending',
  checkout_url:`https://checkout.creem.io/${cid}`
 });
};

try{
 const HITS=db();
 await ensure(HITS);
 const env={
  HITS,
  CREEM_API_KEY:'creem_live_unit_key',
  CREEM_AD_PRODUCT_ID:'prod_59Q9WyDkWlvvUyZstynSOy',
  CREEM_WEBHOOK_SECRET:SECRET,
  ADS_PRICE_CENTS:'990',
  ADS_CURRENCY:'USD',
  ADS_DAYS:'14',
  ADS_PUBLIC_ORIGIN:'https://baipiaoji.com'
 };

 const cfg=settings(env);
 assert.equal(cfg.provider,'creem');
 assert.equal(cfg.mode,'live');
 assert.equal(cfg.ready,true);
 assert.equal(cfg.price,990);
 assert.equal(cfg.days,14);

 const docRes=await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?doctor=1'),env});
 const doc=await docRes.json();
 assert.equal(doc.card_provider,'creem');
 assert.equal(doc.rails.card,true);
 assert.equal(doc.price_cents,990);
 assert.equal(doc.days,14);

 const token='a'.repeat(64);
 const draftReq=new Request('https://baipiaoji.com/api/ad-draft',{
  method:'POST',
  headers:{Origin:'https://baipiaoji.com','Content-Type':'application/json'},
  body:JSON.stringify({
   name:'Acme AI Studio',
   url:'https://acme-ai.example.com',
   pitch:'Fast local workflow inspection for engineering teams.',
   cat:'coding',
   lang:'en',
   accept_queue:true,
   order_token:token
  })
 });
 const draftRes=await draftEndpoint({request:draftReq,env});
 const draft=await draftRes.json();
 assert.equal(draftRes.status,200);
 assert.equal(draft.ok,true);
 assert.equal(draft.provider,'creem');
 assert.equal(draft.pay_url,'https://checkout.creem.io/ch_creem_live_001');
 assert.equal(creemCalls[0].url,'https://api.creem.io/v1/checkouts');
 assert.equal(creemCalls[0].body.product_id,'prod_59Q9WyDkWlvvUyZstynSOy');
 assert.equal(creemCalls[0].body.metadata.bpj_order,draft.id);

 // Forged signature must be rejected with 401
 const paidPayload=JSON.stringify({
  id:'ev_creem_001',
  eventType:'checkout.completed',
  object:{
   id:'ch_creem_live_001',
   mode:'prod',
   request_id:draft.id,
   metadata:{bpj_order:draft.id},
   order:{
    id:'ord_001',
    transaction:'tran_001',
    sub_total:990,
    tax_amount:79,
    amount_paid:1069,
    currency:'USD',
    status:'paid'
   }
  }
 });
 assert.equal(await creemSignature(SECRET,'sha256='+sign(paidPayload),paidPayload),true);
 assert.equal(await creemSignature(SECRET,'0'.repeat(64),paidPayload),false);

 const badWh=await webhookEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-webhook',{method:'POST',headers:{'creem-signature':'0'.repeat(64)},body:paidPayload}),
  env
 });
 assert.equal(badWh.status,401);

 // Valid webhook fulfills slot 1 and marks order live
 const okWh=await webhookEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-webhook',{method:'POST',headers:{'creem-signature':sign(paidPayload)},body:paidPayload}),
  env
 });
 const okBody=await okWh.json();
 assert.equal(okWh.status,200);
 assert.equal(okBody.ok,true);
 assert.equal(okBody.state,'live');
 assert.equal(okBody.slot,1);

 // Live ad now serves in /api/ads?cat=coding
 const liveAds=await (await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?cat=coding',{headers:{'x-probe':'1'}}),env})).json();
 assert.equal(liveAds.ads.length,1);
 assert.equal(liveAds.ads[0].name,'Acme AI Studio');

 // Refund webhook revokes placement immediately
 const refundPayload=JSON.stringify({
  id:'ev_creem_refund_001',
  eventType:'refund.created',
  object:{transaction:'tran_001'}
 });
 const refWh=await webhookEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-webhook',{method:'POST',headers:{'creem-signature':sign(refundPayload)},body:refundPayload}),
  env
 });
 assert.equal(refWh.status,200);
 assert.equal((await refWh.json()).code,'refunded');
 const afterRefund=await (await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?cat=coding',{headers:{'x-probe':'1'}}),env})).json();
 assert.equal(afterRefund.ads.length,0);

 // Tax-inclusive EU VAT order (sub_total 832 + tax 158 = 990 paid) must fulfill cleanly, while $0 discount spoof is rejected
 const draft2=await (await draftEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-draft',{
   method:'POST',
   headers:{Origin:'https://baipiaoji.com','Content-Type':'application/json'},
   body:JSON.stringify({
    name:'Berlin BFSG Tools',
    url:'https://bfsg-tools.example.de',
    pitch:'EU VAT inclusive $9.90 fast-track sponsorship verification.',
    cat:'coding',
    lang:'en',
    accept_queue:true,
    order_token:'b'.repeat(64)
   })
  }),
  env
 })).json();
 assert.equal(draft2.ok,true);

 const spoofZeroPayload=JSON.stringify({
  id:'ev_creem_zero_spoof',
  eventType:'checkout.completed',
  object:{
   id:'ch_creem_live_002',
   mode:'prod',
   request_id:draft2.id,
   metadata:{bpj_order:draft2.id},
   order:{id:'ord_zero',transaction:'tran_zero',sub_total:990,discount_amount:990,tax_amount:0,amount_paid:0,currency:'USD',status:'paid'}
  }
 });
 const spoofWh=await webhookEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-webhook',{method:'POST',headers:{'creem-signature':sign(spoofZeroPayload)},body:spoofZeroPayload}),
  env
 });
 assert.equal(spoofWh.status,409);
 assert.equal((await spoofWh.json()).code,'payment_mismatch');

 const inclusivePayload=JSON.stringify({
  id:'ev_creem_inclusive_002',
  eventType:'checkout.completed',
  object:{
   id:'ch_creem_live_002',
   mode:'prod',
   request_id:draft2.id,
   metadata:{bpj_order:draft2.id},
   order:{id:'ord_002',transaction:'tran_002',sub_total:832,tax_amount:158,amount_paid:990,currency:'USD',status:'paid'}
  }
 });
 const incWh=await webhookEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-webhook',{method:'POST',headers:{'creem-signature':sign(inclusivePayload)},body:inclusivePayload}),
  env
 });
 const incBody=await incWh.json();
 assert.equal(incWh.status,200);
 assert.equal(incBody.ok,true);
 assert.equal(incBody.state,'live');
 console.log('PASS test-ad-creem (settings, checkout, HMAC-SHA256 webhook, tax-exclusive + tax-inclusive VAT fulfillment, $0 spoof rejection, refund revocation)');
}finally{
 globalThis.fetch=oldFetch;
}
