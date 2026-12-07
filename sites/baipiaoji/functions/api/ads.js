import {ensureWeb3,web3Health} from '../../lib/ad-web3.js';
import {json,settings,ensure,seconds} from '../../lib/ad-commerce.js';

const ensuredDbs = new WeakSet();
async function ensureOnce(db) {
 if (!ensuredDbs.has(db)) {
  await ensure(db);
  ensuredDbs.add(db);
 }
}

export async function onRequestGet(ctx) {
 const {request,env}=ctx;
 const u=new URL(request.url),cfg=settings(env);
 if(u.searchParams.get('doctor')==='1'){
  let database=false;
  try{if(env.HITS){await ensureWeb3(env.HITS);database=true;}}catch{}
  const wallet=await web3Health(env);
  const blockers=[];
  const usingCreem=cfg.provider==='creem';
  if(usingCreem){
   if(!cfg.product_id)blockers.push('缺 CREEM_AD_PRODUCT_ID（或 CREEM_PRODUCT_ID）：服务端无法创建 Creem 结账会话');
   if(!cfg.webhook_secret)blockers.push('缺 CREEM_WEBHOOK_SECRET：无法验签 Creem 到账通知');
   if(!cfg.ready)blockers.push('检查 CREEM_API_KEY 模式（test/live）与产品 ID 格式是否匹配');
  }else{
   if(!env.STRIPE_SECRET_KEY)blockers.push('缺 CREEM_API_KEY（或 STRIPE_SECRET_KEY）：服务端无法创建法币卡结账订单');
   if(!env.STRIPE_WEBHOOK_SECRET)blockers.push('缺 CREEM_WEBHOOK_SECRET（或 STRIPE_WEBHOOK_SECRET）：无法验签到账通知');
   if(env.STRIPE_SECRET_KEY&&!cfg.ready)blockers.push('检查 Stripe key 与 ADS_STRIPE_MODE 是否匹配');
  }
  if(!cfg.valid)blockers.push('价格、币种或投放天数配置无效');
  if(!database)blockers.push('订单数据库不可用');
  if(!wallet.ready)blockers.push('Web3 待配置或后台链上核验尚未正常运行');
  return json({ok:true,selling:(cfg.ready||wallet.ready)&&database,mode:cfg.ready?cfg.mode:(wallet.ready?(wallet.network.live?'live':'test'):cfg.mode),
   card_provider:cfg.provider,
   rails:{card:cfg.ready&&database,wallet:wallet.ready&&database},
   configured:{creem_api:!!env.CREEM_API_KEY,creem_product:!!cfg.product_id,creem_webhook:!!cfg.webhook_secret,
    stripe_api:!!env.STRIPE_SECRET_KEY,stripe_webhook:!!env.STRIPE_WEBHOOK_SECRET,database,
    payment_link:!!env.ADS_PAYMENT_LINK,wallet:!!env.ADS_WALLET,claim_secret:!!env.ADS_WATCH_SECRET},
   web3:{configured:wallet.configured,enabled:wallet.enabled,watch_healthy:wallet.healthy,chain:wallet.chain,token:wallet.network?.token||'',price_cents:wallet.cents,quote_extra_max:'0.009999'},
   price_cents:cfg.price||0,currency:cfg.currency.toUpperCase(),days:cfg.days,slots:3,blockers,
   hint:'配置齐全不代表已完成真实付款验收。新订单支持 Creem（国际卡 / Apple Pay / MoR 账单）与 Web3 USDT 双轨收银；Web3 按链上已确认的精确金额验款。旧订单继续保留。'});
 }
 if(!env.HITS)return json({ok:false,ads:[]},503);
 const rawCat=String(u.searchParams.get('cat')||'');
 const cat=/^[a-z0-9_-]{1,32}$/i.test(rawCat)?rawCat:'';
 if(rawCat && !cat)return json({ok:true,ads:[]});
 const cache=request.method==='GET'&&!request.headers.has('x-probe')?globalThis.caches?.default:null;
 const cacheKey=cache?new Request(`${u.origin}/__bpj-cache/ads/v1/${cat||'all'}`,{method:'GET'}):null;
 if(cacheKey){
  try{const hit=await cache.match(cacheKey);if(hit){const out=new Response(hit.body,hit);out.headers.set('x-bpj-ads-cache','hit');return out;}}catch{}
 }
 const now=seconds();
 try{
  await ensureOnce(env.HITS);
  const sql="SELECT id,name,url,pitch,cat,slot FROM bpj_ad_checkout WHERE state='paid' AND livemode=1 AND starts_at<=? AND ends_at>?";
  const result=await (cat?env.HITS.prepare(sql+' AND cat=? ORDER BY slot,id').bind(now,now,cat):env.HITS.prepare(sql+' ORDER BY cat,slot,id').bind(now,now)).all();
  // Grandfather existing contracts; never silently hide a paid legacy placement.
  const today=new Date(now*1000).toISOString().slice(0,10);
  const old=await (cat?env.HITS.prepare("SELECT id,name,url,pitch,cat FROM ads WHERE status='live' AND expires>=? AND cat=? ORDER BY paid_at,id").bind(today,cat):env.HITS.prepare("SELECT id,name,url,pitch,cat FROM ads WHERE status='live' AND expires>=? ORDER BY paid_at,id").bind(today)).all().catch(e=>{if(/no such table/i.test(String(e)))return {results:[]};throw e;});
  const res=json({ok:true,ads:[...(result.results||[]),...(old.results||[])]});
  if(cacheKey){
   const out=new Response(res.body,res);
   out.headers.set('cache-control','public, max-age=300');
   out.headers.set('x-bpj-ads-cache','miss');
   const save=cache.put(cacheKey,out.clone()).catch(()=>{});
   if(typeof ctx.waitUntil==='function')ctx.waitUntil(save);else await save;
   return out;
  }
  return res;
 }catch{return json({ok:false,ads:[],code:'temporarily_unavailable'},503);}
}
