import {digest,json} from '../../lib/ad-commerce.js';
import {readEcoLaundrySignup} from '../../lib/eco-laundry-signup.js';
import {createReachCache} from '../../lib/reach-cache.js';

export const VENDOR_STATS_CACHE_VERSION = 'v2';
export const VENDOR_STATS_TTL = 1800;

export const VENDOR_STATS_BIZ_PATHS = [
  '/biz/trigger/vendor-view',
  '/biz/trigger/vendor-wait',
  '/biz/trigger/vendor-sponsor',
  '/biz/trigger/ad-view',
  '/biz/trigger/ad-inquiry',
  '/biz/from-submit/view',
  '/biz/from-submit/click',
  '/biz/from-submit/account-claim',
  '/biz/status-lookup/view',
  '/biz/preflight/ok',
  '/biz/siteready/click',
  '/biz/badge/verified',
  '/biz/email_s30/click',
  '/biz/submit/sponsor',
  '/biz/submit/expedite',
];

const vendorStatsCache = createReachCache({
  cachePath: `/__bpj-cache/vendor-stats/${VENDOR_STATS_CACHE_VERSION}`,
  ttl: VENDOR_STATS_TTL,
  headerName: 'x-bpj-vendor-stats-cache',
  privateResponse: true,
});

export async function onRequestGet(ctx){
  const {request,env}=ctx;
  const secret=env.ADS_WATCH_SECRET;
  if(!env.HITS||!secret||secret.length<32)return json({ok:false},503);
  const bearer=request.headers.get('Authorization')||'';
  if(!bearer.startsWith('Bearer ')||bearer.length>520||await digest(secret)!==await digest(bearer.slice(7)))return json({ok:false},401);

  const viewMode=new URL(request.url).searchParams.get('view')==='eco_mcp_signups'?'eco_mcp_signups':'all';
  return vendorStatsCache(ctx,viewMode,async()=>{
    try {
      const generated=new Date();
      async function read(sql,params=[]){
        const statement=env.HITS.prepare(sql);
        const result=await (params.length?statement.bind(...params):statement).all();
        if(!result.success||!Array.isArray(result.results))throw Error('Incomplete aggregate');
        return result.results;
      }
      const since=new Date(generated.getTime()-7*86400000).toISOString().slice(0,10);
      const until=generated.toISOString().slice(0,10);
      async function ecoSignups(){
        return {start:since,end_exclusive:until,eco_mcp_signups:await readEcoLaundrySignup(env.HITS,since,until)};
      }
      if(viewMode==='eco_mcp_signups')return json({ok:true,generated:generated.toISOString(),...await ecoSignups()});
      const paths=VENDOR_STATS_BIZ_PATHS;
      const events=await read(`SELECT d,path,count(*) n FROM hits WHERE d BETWEEN ? AND ? AND ev!='' AND ev='biz' AND COALESCE(lang,'')!='ci' AND path IN (${paths.map(()=>'?').join(',')}) GROUP BY d,path ORDER BY d,path`,[since,until,...paths]);
      const tables=await read("SELECT count(*) n FROM sqlite_schema WHERE type='table' AND name='vendor_inquiries'");
      const provisioned=tables[0]?.n===1;
      if(!provisioned && tables[0]?.n!==0)throw Error('Unknown intake table state');
      const intake=provisioned?await read(`SELECT created d,CASE WHEN kind IN ('sponsor','feature','expedite') THEN kind ELSE 'other' END intent,count(*) n,sum(CASE WHEN status='new' THEN 1 ELSE 0 END) pending FROM vendor_inquiries WHERE created BETWEEN ? AND ? GROUP BY created,intent ORDER BY created,intent`,[since,until]):[];
      return json({ok:true,generated:generated.toISOString(),since,until,todayPartial:true,provisioned,events,intake,eco_mcp_registration:await ecoSignups()});
    }catch{return json({ok:false},503);}
  });
}
