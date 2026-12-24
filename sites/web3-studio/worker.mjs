import {withMonitorOptOut} from '../../tools/fleet/mcp-liveness-optout.mjs';
import {HIBERNATED_HTML_CACHE_CONTROL, withEdgeHtmlCache} from '../../tools/fleet/edge-html-cache.mjs';
import {sharedAssets,staticSecurity} from './asset-routing.mjs';
import {withFleetAccount} from '../../tools/fleet-account/edge.mjs';
import {withAggregateCache} from '../../tools/fleet-reporting/cache.mjs';
import {isAnalyticsPath,analyticsResponse} from '../../tools/fleet-analytics/edge.mjs';
import {scannerResponse,shieldHtml} from '../../tools/fleet-analytics/shield.mjs';
import {researchSnapshot,researchMarkup} from './research.mjs';
import {snapshot,marketMarkup,briefsMarkup,rss} from './market.mjs';
import {measurement} from './measurement.mjs';
import {aggregateWindow,aggregateResponse,unavailableAggregate,aggregateErrorReason,selectRows,splitDaily,sqlTime} from './aggregate-read.mjs';
import {handleMcp} from './mcp.mjs';
import {scenarios} from './public/experience.mjs';
import {sites,hubHost} from './public/catalog.mjs';
import {profiles,selectProfiles,CHECKED_AT} from './public/profiles.mjs';
import {release} from './release.generated.mjs';
const hosts=new Map([[hubHost,'hub'],...sites.map(s=>[s.host,s.id])]);
const shared=new Set(sharedAssets);
const pages=new Set(['/','/index.html','/zh/','/zh/index.html','/zh/guide.html','/zh/privacy.html','/zh/market.html','/zh/robots.txt','/zh/sitemap.xml','/zh/llms.txt','/guide.html','/privacy.html','/robots.txt','/sitemap.xml','/llms.txt','/examples/input.json','/examples/report.json','/share.png','/zh/share.png','/llms-full.txt','/for-agents.html','/agents.html','/zh/agents.html','/.well-known/mcp.json']);
const security=staticSecurity;
const json=(v,status=200,headers={})=>new Response(JSON.stringify(v),{status,headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store',...headers}});
async function setup(db){await db.prepare('CREATE TABLE IF NOT EXISTS web3_studio_feedback (id TEXT PRIMARY KEY,site TEXT NOT NULL,frequency TEXT NOT NULL,usefulness TEXT NOT NULL,interest TEXT NOT NULL,own_completed INTEGER NOT NULL,qa INTEGER NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)').run();await db.prepare("DELETE FROM web3_studio_feedback WHERE created_at < datetime('now','-35 days')").run();}
export function feedbackShape(v){if(!v||typeof v!=='object'||Array.isArray(v))return false;const fields=['id','frequency','usefulness','interest','ownCompleted','qa'];return Object.keys(v).length===fields.length&&fields.every(k=>Object.hasOwn(v,k))&&typeof v.id==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(v.id)&&['zero','once','repeat'].includes(v.frequency)&&['sample','helped','blocked','alternative'].includes(v.usefulness)&&['no','free','discuss'].includes(v.interest)&&typeof v.ownCompleted==='boolean'&&typeof v.qa==='boolean';}
async function body(request){const reader=request.body?.getReader();if(!reader)throw Error('Missing body');let n=0,chunks=[];while(true){const r=await reader.read();if(r.done)break;n+=r.value.byteLength;if(n>1024){await reader.cancel();throw Error('Body limit');}chunks.push(r.value);}const bytes=new Uint8Array(n);let at=0;for(const c of chunks){bytes.set(c,at);at+=c.length;}return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));}
function profileResponse(rows){const ageDays=Math.floor((Date.now()-Date.parse(CHECKED_AT))/86400000);return {version:release.version,revision:release.revision,checkedAt:CHECKED_AT,ageDays,stale:ageDays<0||ageDays>30,scope:'Editorial release snapshot; not conformance certification or live monitoring.',profiles:rows};}
const openapi={openapi:'3.1.0',info:{title:'Protocol Ledger source profiles',version:'1.0.0',description:'Free dated editorial snapshot. No live-chain, pricing or conformance guarantee.'},servers:[{url:'https://protocol.agiscorecard.com'}],paths:{'/api/v1/profiles':{get:{operationId:'listProfiles',parameters:[{name:'purpose',in:'query',schema:{type:'string',enum:['all','payment','identity','token']}},{name:'status',in:'query',schema:{type:'string',enum:['all','draft','standard','specification']}}],responses:{'200':{description:'Dated records, source URLs and stale state',content:{'application/json':{schema:{$ref:'#/components/schemas/ProfileResponse'}}}},'400':{description:'Unknown query field or enum'}}}},'/api/v1/profiles/{id}':{get:{operationId:'getProfile',parameters:[{name:'id',in:'path',required:true,schema:{type:'string'}}],responses:{'200':{description:'One source-backed record',content:{'application/json':{schema:{$ref:'#/components/schemas/ProfileResponse'}}}},'404':{description:'Unknown ID'}}}}},components:{schemas:{ProfileResponse:{type:'object',required:['version','revision','checkedAt','ageDays','stale','scope','profiles'],properties:{version:{type:'string'},revision:{type:'string'},checkedAt:{type:'string',format:'date'},ageDays:{type:'integer'},stale:{type:'boolean'},scope:{type:'string'},profiles:{type:'array',items:{type:'object',required:['id','name','purpose','network','status','version','source','checkedAt','claim','fields','boundary','tags'],properties:Object.fromEntries(['id','name','purpose','network','status','version','source','checkedAt','claim','boundary'].map(k=>[k,{type:'string'}]).concat([['fields',{type:'array',items:{type:'string'}}],['tags',{type:'array',items:{type:'string'}}]]))}}}}}}};
export async function handle(request,env){
 const u=new URL(request.url),site=hosts.get(u.hostname);if(!site)return json({error:'Unknown host'},404);if(u.pathname==='/mcp')return handleMcp(request,env,site);
 if(u.pathname==='/api/event')return measurement(request,env,site);
 if(u.pathname==='/api/growth')return withAggregateCache(request,readRequest=>measurement(readRequest,env,site));
 if(site==='hub'&&u.pathname==='/zh/market.html'){
  if(!['GET','HEAD'].includes(request.method))return json({error:'Read-only endpoint'},405,{Allow:'GET, HEAD'});
  const [board,updates]=await Promise.all([researchSnapshot(),snapshot('briefs')]);
  const markup=researchMarkup({...board,revision:release.revision,canonical:u.origin+'/zh/market.html',updates:{status:updates.status,retrievedAt:updates.retrievedAt,items:(updates.items||[]).slice(0,3)}});
  const asset=await env.ASSETS.fetch(new Request(u.origin+'/zh/market.html'));if(!asset.ok)return asset;
  return new Response((await asset.text()).replace(/<!-- LIVE:market:start -->[\s\S]*?<!-- LIVE:market:end -->/,'<!-- LIVE:market:start -->'+markup+'<!-- LIVE:market:end -->'),{headers:{'Content-Type':'text/html; charset=utf-8'}});
 }
 if(site==='hub'&&['/market.html','/api/research'].includes(u.pathname)){
  if(!['GET','HEAD'].includes(request.method))return json({error:'Read-only endpoint'},405,{Allow:'GET, HEAD'});
  if(u.pathname==='/api/research'&&([...u.searchParams.keys()].some(k=>k!=='format')||u.searchParams.getAll('format').length>1||u.searchParams.has('format')&&u.searchParams.get('format')!=='html'))return json({error:'Invalid format'},400);
  const [board,updates]=await Promise.all([researchSnapshot(),snapshot('briefs')]);
  const data={...board,revision:release.revision,canonical:u.origin+'/market.html',updates:{status:updates.status,retrievedAt:updates.retrievedAt,items:(updates.items||[]).slice(0,3)}};
  const markup=researchMarkup(data);
  if(u.pathname==='/api/research')return u.searchParams.get('format')==='html'?new Response(markup,{headers:{'Content-Type':'text/html; charset=utf-8','X-Robots-Tag':'noindex'}}):json(data,200,{'Access-Control-Allow-Origin':'*','X-Robots-Tag':'noindex'});
  const asset=await env.ASSETS.fetch(new Request(u.origin+'/market.html'));if(!asset.ok)return asset;
  return new Response((await asset.text()).replace(/<!-- LIVE:market:start -->[\s\S]*?<!-- LIVE:market:end -->/,'<!-- LIVE:market:start -->'+markup+'<!-- LIVE:market:end -->'),{headers:{'Content-Type':'text/html; charset=utf-8'}});
 }
 if(site==='hub'&&['/market.html','/briefs.html','/api/market','/api/briefs','/updates.xml'].includes(u.pathname)){
  if(!['GET','HEAD'].includes(request.method))return json({error:'Read-only endpoint'},405,{Allow:'GET, HEAD'});
  if(u.pathname.startsWith('/api/')&&([...u.searchParams.keys()].some(k=>k!=='format')||u.searchParams.getAll('format').length>1||u.searchParams.has('format')&&u.searchParams.get('format')!=='html'))return json({error:'Invalid format'},400);
  const kind=u.pathname.includes('market')?'market':'briefs',data=await snapshot(kind),markup=kind==='market'?marketMarkup(data):briefsMarkup(data);
  if(u.pathname==='/updates.xml')return new Response(rss(data),{headers:{'Content-Type':'application/rss+xml; charset=utf-8','Cache-Control':'no-store'}});
  if(u.pathname.startsWith('/api/'))return u.searchParams.get('format')==='html'?new Response(markup,{headers:{'Content-Type':'text/html; charset=utf-8','X-Robots-Tag':'noindex'}}):json({...data,revision:release.revision,canonical:u.origin+'/'+(kind==='market'?'market.html':'briefs.html')},200,{'Access-Control-Allow-Origin':'*','X-Robots-Tag':'noindex'});
  const assetUrl=new URL(u.origin+'/'+(kind==='market'?'market.html':'briefs.html')),asset=await env.ASSETS.fetch(new Request(assetUrl));if(!asset.ok)return asset;
  const html=(await asset.text()).replace(new RegExp('<!-- LIVE:'+kind+':start -->[\\s\\S]*?<!-- LIVE:'+kind+':end -->'),'<!-- LIVE:'+kind+':start -->'+markup+'<!-- LIVE:'+kind+':end -->');
  return new Response(html,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}});
 }
if(u.pathname==='/api/health')return request.method==='GET'||request.method==='HEAD'?json({...release,site,host:u.hostname}):json({error:'Method not allowed'},405,{Allow:'GET, HEAD'});
 if(site==='protocol'&&(u.pathname==='/api/v1/profiles'||u.pathname.startsWith('/api/v1/profiles/')||u.pathname==='/openapi.json')){
  const cors={'Access-Control-Allow-Origin':'*'};if(request.method==='OPTIONS')return new Response(null,{status:204,headers:{...cors,'Access-Control-Allow-Methods':'GET, HEAD, OPTIONS'}});if(!['GET','HEAD'].includes(request.method))return json({error:'Read-only API'},405,cors);if(u.pathname==='/openapi.json')return json(openapi,200,cors);
  const keys=[...u.searchParams.keys()];if(keys.some(k=>!['purpose','status'].includes(k))||new Set(keys).size!==keys.length)return json({error:'Unknown or repeated filter'},400,cors);
  const purpose=u.searchParams.get('purpose')||'all',status=u.searchParams.get('status')||'all';if(!['all','payment','identity','token'].includes(purpose)||!['all','draft','standard','specification'].includes(status))return json({error:'Invalid filter'},400,cors);
  if(u.pathname==='/api/v1/profiles')return json(profileResponse(selectProfiles({purpose,status})),200,cors);const id=u.pathname.slice('/api/v1/profiles/'.length),record=profiles.find(p=>p.id===id);return record?json(profileResponse([record]),200,cors):json({error:'Unknown profile'},404,cors);
 }
 if(u.pathname==='/api/feedback'){
  if(site==='hub')return json({error:'Choose a tool first'},400);if(request.method!=='POST')return json({error:'POST required'},405,{Allow:'POST'});if(request.headers.get('Origin')!==u.origin)return json({error:'Origin rejected'},403);if(!/^application\/json(?:;|$)/i.test(request.headers.get('Content-Type')||''))return json({error:'Use application/json'},415);if(!env.DB||!env.EVENT_LIMIT)return json({error:'Feedback unavailable'},503);
  const limited=await env.EVENT_LIMIT.limit({key:site+':'+(request.headers.get('CF-Connecting-IP')||'unknown')});if(!limited.success)return json({error:'Please try again later'},429);
  let value;try{value=await body(request);}catch{return json({error:'Invalid JSON or body over 1 KiB'},400);}if(!feedbackShape(value))return json({error:'Invalid feedback fields'},400);await setup(env.DB);await env.DB.prepare('INSERT OR IGNORE INTO web3_studio_feedback (id,site,frequency,usefulness,interest,own_completed,qa) VALUES (?,?,?,?,?,?,?)').bind(value.id,site,value.frequency,value.usefulness,value.interest,value.ownCompleted?1:0,value.qa?1:0).run();return json({saved:true});
 }
 if(u.pathname==='/api/stats')return withAggregateCache(request,async request=>{
  if(!['GET','HEAD'].includes(request.method))return aggregateResponse(request,{error:'GET required'},405);
  if(u.search)return aggregateResponse(request,{error:'Unknown filter'},400);
  const window=aggregateWindow(new Date(),35);
  if(!env.DB)return unavailableAggregate(request,window,'database_unavailable');
  try{
   const scope=site==='hub'?'':' AND site=?',scopeArgs=site==='hub'?[]:[site];
   const groups=await selectRows(env.DB,'SELECT site,frequency,usefulness,interest,own_completed,qa,COUNT(*) AS submissions FROM web3_studio_feedback WHERE created_at>=? AND created_at<?'+scope+' GROUP BY site,frequency,usefulness,interest,own_completed,qa',[sqlTime(window.groups.start),sqlTime(window.groups.end),...scopeArgs]);
   const rows=await selectRows(env.DB,'SELECT date(created_at) AS date,site,frequency,usefulness,interest,own_completed,qa,COUNT(*) AS submissions FROM web3_studio_feedback WHERE created_at>=? AND created_at<?'+scope+' GROUP BY date(created_at),site,frequency,usefulness,interest,own_completed,qa ORDER BY date,site,qa',[sqlTime(window.daily.start),sqlTime(window.today.end),...scopeArgs]);
   return aggregateResponse(request,{status:'ok',generatedAt:window.generatedAt,asOf:window.generatedAt,timezone:'UTC',window,scope:{site,allSites:site==='hub'},measurement:'Anonymous self-reported submissions, not verified people or customers. qa=1 is testing and must be excluded from business reports.',metrics:{submissions:{unit:'feedback_submissions',identity:'not_unique_people',qaField:'qa',businessQaValue:0},own_completed:{unit:'self_reported_completion',verifiedTaskResult:false},dailyRows:'Sparse UTC date/site/choice/QA groups; today is partial.'},groups,...splitDaily(rows,window)});
  }catch(error){return unavailableAggregate(request,window,aggregateErrorReason(error));}
 });
 if(!['GET','HEAD'].includes(request.method))return json({error:'Method not allowed'},405,{Allow:'GET, HEAD'});
 if(u.pathname==='/index.html')return new Response(null,{status:308,headers:{Location:u.origin+'/'+u.search}});
 if(site==='hub'&&u.pathname==='/zh/index.html')return new Response(null,{status:308,headers:{Location:u.origin+'/zh/'+u.search}});
 const toolPages=site!=='hub'?new Set(['/examples.html','/tool.json','/input.schema.json','/guide.md',...scenarios(site).flatMap(c=>['/examples/'+c.key+'.json','/examples/'+c.key+'-report.json'])]):new Set(['/publish.html','/tools.json','/stablecoin-payment-check.html','/gas-budget-check.html','/protocol-change-check.html']);
 let path;if(shared.has(u.pathname.slice(1)))path=u.pathname;else if(pages.has(u.pathname)||toolPages.has(u.pathname)){if(site==='hub'&&u.pathname.startsWith('/examples/'))return json({error:'Not found'},404);path=site==='hub'?(u.pathname.startsWith('/zh/')?(u.pathname==='/zh/'?'/zh/index.html':u.pathname):(u.pathname==='/'?'/index.html':u.pathname)):(u.pathname==='/'?'/'+site+'/index.html':'/'+site+u.pathname);}else return json({error:'Not found'},404);
 const assetUrl=new URL(request.url);assetUrl.pathname=path;assetUrl.search='';const response=await env.ASSETS.fetch(new Request(assetUrl,{method:request.method}));const headers=new Headers(response.headers);
 if(u.pathname==='/guide.md')headers.set('Content-Type','text/markdown; charset=utf-8');
 if(['/guide.md','/llms-full.txt'].includes(u.pathname))headers.set('Link','<'+u.origin+'/guide.html>; rel="canonical"');
 if(u.pathname.endsWith('.json')||u.pathname==='/guide.md'||u.pathname==='/llms-full.txt')headers.set('X-Robots-Tag','noindex');
 return new Response(response.body,{status:response.status,headers});
}
// Analytics Shield (2026-12-04): scanner paths get a constant cacheable 404; probe,
// automation and datacenter HTML keeps its GA4 loader tag but marked so it never starts.
const fleetWrappedWorker = {async fetch(request,env){const u=new URL(request.url);if(hosts.has(u.hostname)&&isAnalyticsPath(u.pathname))return analyticsResponse(request,env);const scanned=scannerResponse(request);if(scanned)return scanned;let response;try{response=await handle(request,env);}catch{response=json({error:'Service temporarily unavailable'},503);}const headers=new Headers(response.headers);for(const[k,v]of Object.entries(security))headers.set(k,v);if(!['/api/growth','/api/stats'].includes(u.pathname))headers.set('Cache-Control',(request.url.includes('/api/')||['/mcp','/market.html','/briefs.html','/updates.xml'].includes(new URL(request.url).pathname))?'no-store':'public, max-age=0, must-revalidate');return shieldHtml(request,new Response(request.method==='HEAD'?null:response.body,{status:response.status,headers}));}};


const edgeCachedWorker = {
  ...fleetWrappedWorker,
  async fetch(request, env, ctx) {
    return withEdgeHtmlCache(
      request,
      ctx,
      () => fleetWrappedWorker.fetch(request, env, ctx),
      {cacheControl: HIBERNATED_HTML_CACHE_CONTROL, cacheKeyPrefix: 'web3-studio-hib-v1'},
    );
  },
};

export default withMonitorOptOut(withFleetAccount(edgeCachedWorker));
