import {DatabaseSync} from 'node:sqlite';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {settings,creemSignature,ensure} from '../lib/ad-commerce.js';
import {onRequestPost as draftEndpoint} from '../functions/api/ad-draft.js';
import {onRequestPost as webhookEndpoint} from '../functions/api/ad-webhook.js';
import {onRequestPost as autoFulfillEndpoint} from '../functions/api/vendor-auto-fulfill.js';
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

 // Verify /api/ads?doctor=1 still advertises 990 cents for CMO monitor compatibility
 const doctorPriceCheck=await (await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?doctor=1',{headers:{'x-probe':'1'}}),env})).json();
 assert.equal(doctorPriceCheck.price_cents,990);

 // 3-SKU checkout drafting ($29 fasttrack29 & $79 homepage79 + tier validation + order_changed guard)
 const badTier=await draftEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-draft',{
   method:'POST',
   headers:{Origin:'https://baipiaoji.com','Content-Type':'application/json'},
   body:JSON.stringify({name:'Bad',url:'https://badtier.example.org',pitch:'Should fail',cat:'agent',lang:'en',accept_queue:true,order_token:'c'.repeat(64),tier:'enterprise999'})
  }),
  env
 });
 assert.equal(badTier.status,400);
 assert.equal((await badTier.json()).code,'bad_tier');

 const draftFast29=await (await draftEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-draft',{
   method:'POST',
   headers:{Origin:'https://baipiaoji.com','Content-Type':'application/json'},
   body:JSON.stringify({name:'FastAgent Pro',url:'https://fastagent.example.org',pitch:'Autonomous coding sandbox with verified free tier.',cat:'agent',lang:'en',accept_queue:true,order_token:'d'.repeat(64),tier:'fasttrack29'})
  }),
  env
 })).json();
 assert.equal(draftFast29.ok,true);
 assert.equal(draftFast29.tier,'fasttrack29');
 assert.equal(draftFast29.price_cents,2900);
 assert.equal(draftFast29.days,14);
 assert.equal(creemCalls.at(-1).body.product_id,'prod_5wDp6TvjQW1lnPSMG8yypV');
 const fast29Session=`ch_creem_live_00${creemCalls.length}`;

 // Retrying same order_token with a different tier must reject as order_changed
 const changedTier=await draftEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-draft',{
   method:'POST',
   headers:{Origin:'https://baipiaoji.com','Content-Type':'application/json'},
   body:JSON.stringify({name:'FastAgent Pro',url:'https://fastagent.example.org',pitch:'Autonomous coding sandbox with verified free tier.',cat:'agent',lang:'en',accept_queue:true,order_token:'d'.repeat(64),tier:'homepage79'})
  }),
  env
 });
 assert.equal(changedTier.status,409);
 assert.equal((await changedTier.json()).code,'order_changed');

 const draftHome79=await (await draftEndpoint({
  request:new Request('https://baipiaoji.com/api/ad-draft',{
   method:'POST',
   headers:{Origin:'https://baipiaoji.com','Content-Type':'application/json'},
   body:JSON.stringify({name:'HomeSponsor AI',url:'https://homesponsor.example.org',pitch:'Homepage featured AI tool placement test.',cat:'coding',lang:'zh',accept_queue:true,order_token:'e'.repeat(64),tier:'homepage79'})
  }),
  env
 })).json();
 assert.equal(draftHome79.ok,true);
 assert.equal(draftHome79.tier,'homepage79');
 assert.equal(draftHome79.price_cents,7900);
 assert.equal(draftHome79.days,30);
 assert.equal(creemCalls.at(-1).body.product_id,'prod_6JCAqhQP33y51EnElMNwJ9');
 assert.equal(creemCalls.at(-1).body.metadata.cat,'homepage');

 // /api/vendor-auto-fulfill fail-closed auth & config checks
 const unconf=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{method:'POST',body:JSON.stringify({action:'fulfill',event_id:'e0',object:{}})}),
  env:{...env,BPJ_NOTIFY_URL:''}
 });
 assert.equal(unconf.status,503);

 const bridgeSecret='unit_test_bpj_secret_1234567890'; // 31-char match with siteready-ai tests
 const bridgeEnv={...env,BPJ_AUTO_FULFILL_SECRET:bridgeSecret,ADS_WATCH_SECRET:'w'.repeat(40),BPJ_NOTIFY_URL:''};

 const noAuth=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{method:'POST',body:JSON.stringify({action:'fulfill',event_id:'e0',object:{}})}),
  env:bridgeEnv
 });
 assert.equal(noAuth.status,401);

 // When BPJ_AUTO_FULFILL_SECRET is configured, ADS_WATCH_SECRET must NOT bypass it
 const wrongSecret=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+'w'.repeat(40),'Content-Type':'application/json'},
   body:JSON.stringify({action:'fulfill',event_id:'e0',object:{}})
  }),
  env:bridgeEnv
 });
 assert.equal(wrongSecret.status,401);

 // Bridge fulfillment of draft fasttrack29 order (even with omitted mode in siteready forwarder payload)
 const fastFulfill=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify({
    action:'fulfill',
    event_id:'evt_bridge_fast29_001',
    event_type:'checkout.completed',
    product_id:'prod_5wDp6TvjQW1lnPSMG8yypV',
    tier:'fasttrack29',
    object:{
     id:fast29Session,
     status:'completed',
     request_id:draftFast29.id,
     metadata:{bpj_order:draftFast29.id},
     order:{id:'ord_fast29_001',transaction:'tran_fast29_001',amount_paid:2900,currency:'USD',status:'paid'},
     customer:{email:'private-founder@fastagent.example.org'}
    }
   })
  }),
  env:bridgeEnv
 });
 const fastFulfillBody=await fastFulfill.json();
 assert.equal(fastFulfill.status,200);
 assert.equal(fastFulfillBody.ok,true);
 assert.equal(fastFulfillBody.state,'live');
 assert.equal(fastFulfillBody.tier,'fasttrack29');
 assert.equal(fastFulfillBody.cat,'agent');
 assert.equal(JSON.stringify(fastFulfillBody).includes('private-founder'),false);

 const liveAgentAds=await (await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?cat=agent',{headers:{'x-probe':'1'}}),env})).json();
 assert.equal(liveAgentAds.ads.some(a=>a.name==='FastAgent Pro'&&a.url==='https://fastagent.example.org/'),true);

 // Standalone $79 homepage79 Creem checkout (mirroring siteready-ai bpj-auto-fulfill-bridge.test.ts) + async notify hook
 const pendingPromises=[];
 const notifyCalls=[];
 const prevFetch=globalThis.fetch;
 globalThis.fetch=async(url,opt={})=>{
  notifyCalls.push({url:String(url),auth:opt.headers?.Authorization||'',body:JSON.parse(opt.body)});
  return Response.json({ok:true});
 };
 const standaloneEnv={...bridgeEnv,BPJ_NOTIFY_URL:'https://notify.example.invalid/bpj'};
 const standalonePayload={
  action:'fulfill',
  event_id:'evt_bpj_home79_standalone',
  event_type:'checkout.completed',
  product_id:'prod_6JCAqhQP33y51EnElMNwJ9',
  tier:'homepage79',
  object:{
   id:'ch_home79_standalone_001',
   status:'completed',
   product:{id:'prod_6JCAqhQP33y51EnElMNwJ9'},
   order:{id:'ord_home79_standalone',transaction:'tran_home79_standalone',amount_paid:7900,currency:'USD',status:'paid'},
   customer:{email:'maker@aivideo.app'},
   custom_fields:[
    {key:'toolName',text:{value:'AIVideo Studio'}},
    {key:'toolUrl',text:{value:'https://aivideo.app'}}
   ]
  }
 };
 const homeFulfill=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify(standalonePayload)
  }),
  env:standaloneEnv,
  waitUntil(p){pendingPromises.push(p);}
 });
 await Promise.all(pendingPromises);
 globalThis.fetch=prevFetch;
 const homeFulfillBody=await homeFulfill.json();
 assert.equal(homeFulfill.status,200);
 assert.equal(homeFulfillBody.ok,true);
 assert.equal(homeFulfillBody.state,'live');
 assert.equal(homeFulfillBody.tier,'homepage79');
 assert.equal(homeFulfillBody.cat,'homepage');
 assert.equal(homeFulfillBody.days,30);
 assert.equal(homeFulfillBody.live_url,'https://baipiaoji.com/en/');
 assert.equal(JSON.stringify(homeFulfillBody).includes('maker@aivideo.app'),false);
 assert.equal(notifyCalls.length,1);
 assert.equal(notifyCalls[0].body.action,'notify');
 assert.equal(notifyCalls[0].body.status,'live');
 assert.equal(notifyCalls[0].body.customer_email,'maker@aivideo.app');

 const homeAds=await (await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?cat=homepage',{headers:{'x-probe':'1'}}),env})).json();
 assert.equal(homeAds.ads.some(a=>a.name==='AIVideo Studio'&&a.url==='https://aivideo.app/'),true);
 assert.equal(JSON.stringify(homeAds).includes('maker@aivideo.app'),false);

 // Replay idempotency on event_id must return already without duplicate slots
 const replayRes=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify(standalonePayload)
  }),
  env:bridgeEnv
 });
 assert.equal(replayRes.status,200);
 assert.equal((await replayRes.json()).code,'already');

 // SSRF / unsafe URL and underpayment / sandbox-mode rejection checks
 const ssrfRes=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify({
    action:'fulfill',
    event_id:'evt_bpj_ssrf_001',
    event_type:'checkout.completed',
    product_id:'prod_5wDp6TvjQW1lnPSMG8yypV',
    tier:'fasttrack29',
    object:{
     id:'ch_ssrf_001',
     order:{id:'ord_ssrf',amount_paid:2900,currency:'USD',status:'paid'},
     custom_fields:[{key:'toolName',text:{value:'Local Admin'}},{key:'toolUrl',text:{value:'http://127.0.0.1:8080/internal'}}]
    }
   })
  }),
  env:bridgeEnv
 });
 assert.equal(ssrfRes.status,422);
 assert.equal((await ssrfRes.json()).code,'rejected_safety');

 // Verify SSRF rejection internal notify maps to SiteReady NotifySchema status ('rejected_pending_refund')
 {
  const ssrfNotifyCalls=[];
  const prevNotifyFetch=globalThis.fetch;
  globalThis.fetch=async(url,opts={})=>{
   if(String(url).startsWith('https://siteready.example/')){
    ssrfNotifyCalls.push({url:String(url),headers:opts.headers,body:JSON.parse(opts.body||'{}')});
    return new Response(JSON.stringify({ok:true}),{status:200,headers:{'Content-Type':'application/json'}});
   }
   return prevNotifyFetch(url,opts);
  };
  try{
   const notifyPending=[];
   const ssrfNotifyRes=await autoFulfillEndpoint({
    request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
     method:'POST',
     headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
     body:JSON.stringify({
      action:'fulfill',
      event_id:'evt_bpj_ssrf_notify_002',
      event_type:'checkout.completed',
      product_id:'prod_5wDp6TvjQW1lnPSMG8yypV',
      tier:'fasttrack29',
      object:{
       id:'ch_ssrf_002',
       order:{id:'ord_ssrf_notify',amount_paid:2900,currency:'USD',status:'paid'},
       custom_fields:[{key:'toolName',text:{value:'Local Admin'}},{key:'toolUrl',text:{value:'http://127.0.0.1:8080/internal'}}]
      }
     })
    }),
    env:{...bridgeEnv,BPJ_NOTIFY_URL:'https://siteready.example/api/internal/bpj-creem-verify'},
    waitUntil:p=>notifyPending.push(p)
   });
   assert.equal(ssrfNotifyRes.status,422);
   await Promise.all(notifyPending);
   assert.equal(ssrfNotifyCalls.length,1);
   assert.equal(ssrfNotifyCalls[0].body.status,'rejected_pending_refund');
   assert.ok(['live','rejected_pending_refund','revoked'].includes(ssrfNotifyCalls[0].body.status));
   assert.equal(ssrfNotifyCalls[0].body.order_id,'ord_ssrf_notify');
   assert.ok(ssrfNotifyCalls[0].body.reject_reason);
  }finally{
   globalThis.fetch=prevNotifyFetch;
  }
 }

 const underpayRes=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify({
    action:'fulfill',
    event_id:'evt_bpj_underpay_001',
    event_type:'checkout.completed',
    product_id:'prod_6JCAqhQP33y51EnElMNwJ9',
    tier:'homepage79',
    object:{
     id:'ch_underpay_001',
     order:{id:'ord_under',amount_paid:990,currency:'USD',status:'paid'},
     custom_fields:[{key:'toolName',text:{value:'Cheap Spoof'}},{key:'toolUrl',text:{value:'https://cheap.example.org'}}]
    }
   })
  }),
  env:bridgeEnv
 });
 assert.equal(underpayRes.status,409);
 assert.equal((await underpayRes.json()).code,'payment_mismatch');

 const sandboxRes=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify({
    action:'fulfill',
    event_id:'evt_bpj_sandbox_001',
    event_type:'checkout.completed',
    product_id:'prod_5wDp6TvjQW1lnPSMG8yypV',
    tier:'fasttrack29',
    object:{
     id:'ch_sandbox_001',
     mode:'test',
     order:{id:'ord_sandbox',amount_paid:2900,currency:'USD',status:'paid'},
     custom_fields:[{key:'toolName',text:{value:'Sandbox Tool'}},{key:'toolUrl',text:{value:'https://sandbox.example.org'}}]
    }
   })
  }),
  env:bridgeEnv
 });
 assert.equal(sandboxRes.status,409);
 assert.equal((await sandboxRes.json()).code,'payment_mismatch');

 // Revocation via forwarded refund.created / dispute.created (even without top-level product_id) immediately hides placement
 const revokeRes=await autoFulfillEndpoint({
  request:new Request('https://baipiaoji.com/api/vendor-auto-fulfill',{
   method:'POST',
   headers:{Authorization:'Bearer '+bridgeSecret,'Content-Type':'application/json'},
   body:JSON.stringify({
    action:'revoke',
    event_id:'evt_bpj_revoke_001',
    event_type:'refund.created',
    object:{order:{id:'ord_home79_standalone',transaction:'tran_home79_standalone'}}
   })
  }),
  env:bridgeEnv
 });
 assert.equal(revokeRes.status,200);
 assert.equal((await revokeRes.json()).code,'refunded');
 const homeAfterRevoke=await (await adsEndpoint({request:new Request('https://baipiaoji.com/api/ads?cat=homepage',{headers:{'x-probe':'1'}}),env})).json();
 assert.equal(homeAfterRevoke.ads.some(a=>a.name==='AIVideo Studio'),false);

 console.log('PASS test-ad-creem (settings, $9.90/$29/$79 checkout & auto-fulfill bridge, HMAC-SHA256 webhook, VAT inclusive/exclusive, SSRF/underpay/sandbox rejection, idempotency, refund revocation)');
}finally{
 globalThis.fetch=oldFetch;
}
