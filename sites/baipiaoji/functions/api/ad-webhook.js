import {json,settings,ensure,signature,creemSignature,fulfill,fulfillCreem,seconds} from '../../lib/ad-commerce.js';
import {onRequestPost as legacy} from '../../lib/legacy-ad-webhook.js';
import {queueFleetGa4MpPurchase} from '../../../../tools/fleet-analytics/mp-purchase.mjs';
export async function onRequestPost(ctx) {
 const {request,env}=ctx;
 const creemSig=request.headers.get('creem-signature');
 if(creemSig!==null){
  const cfg=settings(env);
  if(!env.HITS||!cfg.webhook_secret)return json({ok:false,code:'not_configured'},503);
  const raw=await request.text();
  if(!await creemSignature(cfg.webhook_secret,creemSig,raw).catch(()=>false))return json({ok:false,code:'badsig'},401);
  let ev;try{ev=JSON.parse(raw);}catch{return json({ok:false,code:'badjson'},400);}
  const evType=String(ev.eventType||ev.type||''), obj=ev.object||ev.data?.object;
  const evId=String(ev.id||(evType+':'+(obj?.id||'')));
  if(!evType||!obj||!evId)return json({ok:false,code:'bad_event'},400);
  const now=seconds();
  try{
   await ensure(env.HITS);
   const p=(sql,...args)=>env.HITS.prepare(sql).bind(...args);
   if(await p('SELECT id FROM bpj_ad_events WHERE id=?',evId).first())return json({ok:true,code:'already'});
   if(['refund.created','dispute.created'].includes(evType)){
    const tx=obj?.transaction?.id||obj?.transaction||obj?.order?.transaction||obj?.order?.id||obj?.checkout?.id;
    if(!tx)return json({ok:true,code:'ignored'});
    const intent='creem:'+String(tx);
    const reason=evType==='refund.created'?'refunded':'disputed';
    await env.HITS.batch([
     p('INSERT OR REPLACE INTO bpj_ad_reversals(intent,reason,created) VALUES(?,?,?)',intent,reason,now),
     p('UPDATE bpj_ad_checkout SET state=? WHERE intent=?',reason,intent),
     p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)',evId,evType,now)
    ]);
    return json({ok:true,code:reason});
   }
   if(evType==='checkout.completed'){
    const result=await fulfillCreem(env.HITS,obj,evId,evType,now);
    if(result.ok&&result.code!=='already'){
     const order=obj?.order||{};
     const amountCents=Number(order.amount_paid??order.amount_due??order.amount??order.sub_total??cfg.price_cents??0);
     const currency=String(order.currency||cfg.currency||'USD').toUpperCase();
     const livemode=obj?.mode==='prod'||obj?.mode==='live';
     queueFleetGa4MpPurchase(ctx,{
      measurementId:env.GA4_MEASUREMENT_ID||'G-H79D948F4Z',
      apiSecret:env.GA4_MP_API_SECRET,
      transactionId:String(order.id||obj?.id||result.id||''),
      value:Number((amountCents/100).toFixed(2)),
      currency,
      itemId:'bpj_ad_'+String(result.cat||'sponsor'),
      itemName:'BaiPiaoJi Sponsored Placement ('+String(result.cat||'sponsor')+')',
      appSurface:'baipiaoji.com',
      provider:'creem',
      fulfillmentSource:'ad_webhook',
      livemode,
     });
    }
    return json(result,result.ok?200:409);
   }
   return json({ok:true,code:'ignored'});
  }catch{return json({ok:false,code:'retry'},503);}
 }
 if(!env.HITS||!env.STRIPE_WEBHOOK_SECRET)return json({ok:false,code:'not_configured'},503);
 const raw=await request.text();
 if(!await signature(env.STRIPE_WEBHOOK_SECRET,request.headers.get('Stripe-Signature'),raw).catch(()=>false))return json({ok:false,code:'badsig'},400);
 let ev;try{ev=JSON.parse(raw);}catch{return json({ok:false,code:'badjson'},400);}
 if(!/^evt_/.test(ev.id||'')||!ev.data?.object)return json({ok:false,code:'bad_event'},400);
 const s=ev.data.object, now=seconds();
 try {
  await ensure(env.HITS);
  const p=(sql,...args)=>env.HITS.prepare(sql).bind(...args);
  if(await p('SELECT id FROM bpj_ad_events WHERE id=?',ev.id).first())return json({ok:true,code:'already'});
  if(['charge.refunded','charge.dispute.created'].includes(ev.type)){
   const intent=typeof s.payment_intent==='string'?s.payment_intent:s.payment_intent?.id;
   if(!/^pi_/.test(intent||''))return json({ok:true,code:'ignored'});
   if(ev.type==='charge.refunded'&&!(s.amount_refunded>0))return json({ok:true,code:'ignored'});
   const reason=ev.type==='charge.refunded'?'refunded':'disputed';
   // Retain a tombstone even when this arrives BEFORE the paid event.
   await env.HITS.batch([
    p('INSERT OR REPLACE INTO bpj_ad_reversals(intent,reason,created) VALUES(?,?,?)',intent,reason,now),
    p('UPDATE bpj_ad_checkout SET state=? WHERE intent=?',reason,intent),
    p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)',ev.id,ev.type,now)
   ]);
   return json({ok:true,code:reason});
  }
  if(!s.metadata?.bpj_order){
   // Preserve pre-upgrade Payment Link orders. New orders use server Checkout only.
   return legacy({...ctx,request:new Request(request.url,{method:'POST',headers:request.headers,body:raw})});
  }
  if(['checkout.session.completed','checkout.session.async_payment_succeeded'].includes(ev.type)){
   const result=await fulfill(env.HITS,s,ev.id,ev.type,now);
   return json(result,result.ok?200:409);
  }
  if(['checkout.session.expired','checkout.session.async_payment_failed'].includes(ev.type)){
   const state=ev.type.endsWith('expired')?'expired':'failed';
   await env.HITS.batch([
    p("UPDATE bpj_ad_checkout SET state=? WHERE id=? AND session=? AND state IN ('creating','pending')",state,s.metadata.bpj_order,s.id),
    p('INSERT OR IGNORE INTO bpj_ad_events(id,type,created) VALUES(?,?,?)',ev.id,ev.type,now)
   ]);
   return json({ok:true,code:state});
  }
  return json({ok:true,code:'ignored'});
 }catch{return json({ok:false,code:'retry'},503);}
}
