import assert from 'node:assert/strict';
import dns from 'node:dns';
import net from 'node:net';
import registry from '../fleet-analytics/registry.json' with {type:'json'};
import {HUB,HOSTS,VERSION} from './config.mjs';
import {HEADER_VERSION} from './header.mjs';

// Avoid false UND_ERR_CONNECT_TIMEOUT on Linux runners/containers without IPv6 egress.
dns.setDefaultResultOrder('ipv4first');
net.setDefaultAutoSelectFamily(false);
const origLookup=dns.lookup.bind(dns);
dns.lookup=(host,opts,cb)=>typeof opts==='function'?origLookup(host,{family:4},opts):origLookup(host,{...(typeof opts==='number'?{family:4}:{...opts,family:4})},cb);

const ALIASES={
 sunwatch:['invest.agiscorecard.com'],
 siteready:['siteready.agiscorecard.com'],
 x402:['x402.agiscorecard.com'],
 gushen:['gushen.agiscorecard.com'],
 compass:['compass.agiscorecard.com']
};

const args=process.argv.slice(2);
const reportMode=args.includes('--report');
const allowLegacy=args.includes('--allow-legacy');
const jsonMode=args.includes('--json');
const key=args.find(a=>!a.startsWith('--'));
const hosts=ALIASES[key]||(key==='all'?[...HOSTS.keys(),'baipiaoji.com']:registry[key]?.hosts);
if(!hosts)throw Error('Unknown site');

const PROBE_HEADERS={
 'User-Agent':'FleetAnalyticsProbe/1.0 (FleetRegistrationProbe/1.0) (read-only account surface check; no sign-in)',
 'X-Agi-Probe':'1',
 'X-Probe':'1',
 'DNT':'1',
 'Sec-GPC':'1'
};

async function get(url,follow=false){
 let last;
 for(let i=0;i<3;i++){
  try{return await fetch(url,{headers:PROBE_HEADERS,redirect:follow?'follow':'manual',signal:AbortSignal.timeout(15000)});}
  catch(e){last=e;if(i<2)await new Promise(r=>setTimeout(r,1000));}
 }
 throw last;
}

async function check(host){
 if(host==='baipiaoji.com'){
  const r=await get(HUB+'/api/account-fleet'),j=await r.json();assert.equal(r.status,200);assert.equal(j.version,VERSION);assert.equal(j.available,true);
  for(const path of ['/account','/en/account']){const p=await get(HUB+path+'?__ci=1');assert.equal(p.status,200);const html=await p.text();assert(html.includes('/account-fleet.js'));assert(!html.includes('googletagmanager'));}
  const script=await get(HUB+'/account-fleet.js');assert.equal(script.status,200);assert.match(await script.text(),/confirmed:true/);return;
 }
 assert(HOSTS.has(host));const base='https://'+host;
 const status=await get(base+'/auth/status');assert.equal(status.status,200);assert.deepEqual(await status.json(),{ok:true,user:null});assert.match(status.headers.get('Cache-Control')||'',/no-store/);
 const nav=await get(base+'/auth/nav.js');assert.equal(nav.status,200);assert((await nav.text()).includes('/auth/status'));
 const page=await get(base+'/auth/account');assert.equal(page.status,200);assert.equal(page.headers.get('X-Fleet-Account-Version'),VERSION);assert.match(page.headers.get('Cache-Control')||'',/no-store/);assert.match(page.headers.get('X-Robots-Tag')||'',/noindex/);const html=await page.text();assert(html.includes('data-fleet-start'),'Public registration choice missing on '+host);assert(!html.includes('googletagmanager'));
 const home=await get(base+'/?__ci=1',true);assert.equal(home.status,200);const publicHTML=await home.text();assert(/href="\/auth\/account(?:\?|")/.test(publicHTML),'Public entry missing on '+host);assert(publicHTML.includes('src="/auth/nav.js"'),'Account state script missing on '+host);assert.equal(home.headers.get('X-Fleet-Header-Version'),HEADER_VERSION);assert.equal((publicHTML.match(/data-fleet-header=/g)||[]).length,1,'One integrated header required on '+host);assert(!publicHTML.includes('<nav class="fleet-account-entry"'),'Detached account bar on '+host);
}

export async function inspectHost(host){
 if(host==='baipiaoji.com'){
  try{
   const [readinessRes,fleetRes,googleRes,emailRes,zhPage,enPage]=await Promise.all([
    get(HUB+'/api/account?readiness=1'),
    get(HUB+'/api/account-fleet'),
    get(HUB+'/api/account-google'),
    get(HUB+'/api/account-email'),
    get(HUB+'/account?__ci=1'),
    get(HUB+'/en/account?__ci=1')
   ]);
   const readiness=readinessRes.status===200?await readinessRes.json().catch(()=>({})):{};
   const fleet=fleetRes.status===200?await fleetRes.json().catch(()=>({})):{};
   const google=googleRes.status===200?await googleRes.json().catch(()=>({})):{};
   const email=emailRes.status===200?await emailRes.json().catch(()=>({})):{};
   const zhHtml=zhPage.status===200?await zhPage.text():'';
   const enHtml=enPage.status===200?await enPage.text():'';
   const issues=[];
   if(!readiness.ready)issues.push('HUB_D1_NOT_READY');
   if(fleet.version!==VERSION||!fleet.available)issues.push('HUB_FLEET_VERSION:'+(fleet.version||'unavailable'));
   if(!zhHtml.includes('/account-fleet.js')||!enHtml.includes('/account-fleet.js'))issues.push('HUB_FLEET_JS_MISSING');
   if(zhHtml.includes('googletagmanager')||enHtml.includes('googletagmanager'))issues.push('HUB_PRIVACY_GTAG_LEAK');
   return {
    host,
    site:'BPJ Hub',
    state:issues.length?'BROKEN':'PASS',
    accountVersion:fleet.version||null,
    providers:{password_recovery:!!readiness.ready,google_gis:!!google.available,transactional_email:!!email.available},
    issues
   };
  }catch(e){
   return {host,site:'BPJ Hub',state:'BROKEN',accountVersion:null,issues:['NETWORK:'+(e.cause?.code||e.message||String(e))]};
  }
 }
 const base='https://'+host,issues=[];
 try{
  const [statusRes,navRes,accRes,homeRes]=await Promise.all([
   get(base+'/auth/status'),
   get(base+'/auth/nav.js'),
   get(base+'/auth/account'),
   get(base+'/?__ci=1',true)
  ]);
  const statusJson=statusRes.status===200?await statusRes.json().catch(()=>null):null;
  const navText=navRes.status===200?await navRes.text():'';
  const accText=accRes.status===200?await accRes.text():'';
  const homeText=homeRes.status===200?await homeRes.text():'';
  const accVer=accRes.headers.get('X-Fleet-Account-Version');
  const hdrVer=homeRes.headers.get('X-Fleet-Header-Version');
  if(statusRes.status!==200||statusJson?.ok!==true||statusJson?.user!==null)issues.push('AUTH_STATUS:'+statusRes.status);
  if(!/no-store/i.test(statusRes.headers.get('Cache-Control')||''))issues.push('AUTH_STATUS_CACHE');
  if(navRes.status!==200||!navText.includes('/auth/status'))issues.push('AUTH_NAV_JS:'+navRes.status);
  if(accRes.status!==200)issues.push('AUTH_ACCOUNT:'+accRes.status);
  else{
   if(!/no-store/i.test(accRes.headers.get('Cache-Control')||''))issues.push('AUTH_ACCOUNT_CACHE');
   if(!/noindex/i.test(accRes.headers.get('X-Robots-Tag')||''))issues.push('AUTH_ACCOUNT_NOINDEX');
   if(accText.includes('googletagmanager'))issues.push('PRIVACY_GTAG_LEAK');
  }
  if(homeRes.status!==200)issues.push('HOME_HTTP:'+homeRes.status);
  else{
   if(!/href="\/auth\/account(?:\?|")/.test(homeText))issues.push('PUBLIC_ENTRY_MISSING');
   if(!homeText.includes('src="/auth/nav.js"'))issues.push('PUBLIC_NAV_JS_MISSING');
   if(homeText.includes('<nav class="fleet-account-entry"'))issues.push('DETACHED_ACCOUNT_BAR');
  }
  if(issues.length>0)return {host,site:HOSTS.get(host)||null,state:'BROKEN',accountVersion:accVer,headerVersion:hdrVer,issues};
  const headerCount=(homeText.match(/data-fleet-header=/g)||[]).length;
  const isCurrent=accVer===VERSION&&hdrVer===HEADER_VERSION&&accText.includes('data-fleet-start')&&headerCount===1;
  const versionNotes=[];
  if(accVer!==VERSION)versionNotes.push('ACCOUNT_VER:'+(accVer||'MISSING'));
  if(hdrVer!==HEADER_VERSION)versionNotes.push('HEADER_VER:'+(hdrVer||'MISSING'));
  if(!accText.includes('data-fleet-start'))versionNotes.push('LEGACY_START_BUTTON');
  if(headerCount!==1)versionNotes.push('HEADER_COUNT:'+headerCount);
  return {
   host,
   site:HOSTS.get(host)||null,
   state:isCurrent?'PASS':'LEGACY_COMPAT',
   accountVersion:accVer,
   headerVersion:hdrVer,
   issues:versionNotes
  };
 }catch(e){
  return {host,site:HOSTS.get(host)||null,state:'BROKEN',accountVersion:null,headerVersion:null,issues:['NETWORK:'+(e.cause?.code||e.message||String(e))]};
 }
}

async function inspectAgiBridges(){
 const checks=[
  {path:'/discuss/account?__ci=1',expect:200},
  {path:'/zh/discuss/account?__ci=1',expect:200},
  {path:'/capital-radar',expect:303},
  {path:'/api/capital-radar',expect:401},
  {path:'/jarvis?__ci=1',expect:200}
 ];
 const out=[];
 for(const item of checks){
  const r=await get('https://agiscorecard.com'+item.path);
  const body=await r.text();
  const ok=r.status===item.expect&&!body.includes('googletagmanager')&&/no-store/i.test(r.headers.get('Cache-Control')||'');
  out.push({path:item.path,status:r.status,ok});
 }
 return out;
}

if(!reportMode){
 for(const host of hosts){
  let error;
  for(let attempt=0;attempt<6;attempt++){
   try{await check(host);error=null;break;}
   catch(e){error=e;if(attempt<5)await new Promise(r=>setTimeout(r,5000));}
  }
  if(error)throw error;
  console.log('PASS '+host+': public entry and private account surface checked with GET only; no OAuth flow, registration, authorization or business event performed.');
 }
}else{
 const results=[];let idx=0;
 await Promise.all(Array.from({length:4},async()=>{
  while(idx<hosts.length){
   const i=idx++,host=hosts[i];
   results[i]=await inspectHost(host);
  }
 }));
 const agiBridges=hosts.includes('agiscorecard.com')?await inspectAgiBridges():[];
 const counts={
  pass:results.filter(r=>r.state==='PASS').length,
  legacy:results.filter(r=>r.state==='LEGACY_COMPAT').length,
  broken:results.filter(r=>r.state==='BROKEN').length,
  agiBridgesOk:agiBridges.every(b=>b.ok)
 };
 if(jsonMode){
  console.log(JSON.stringify({version:VERSION,headerVersion:HEADER_VERSION,counts,agiBridges,results},null,2));
 }else{
  for(const r of results){
   const extra=r.providers?` providers=${JSON.stringify(r.providers)}`:r.issues.length?` [${r.issues.join(', ')}]`:'';
   console.log(`${r.state.padEnd(13)} ${r.host.padEnd(32)} (${r.site||'unknown'})${extra}`);
  }
  if(agiBridges.length){
   console.log(`AGI_BRIDGES   ${counts.agiBridgesOk?'PASS':'BROKEN'} (${agiBridges.map(b=>`${b.path}:${b.status}`).join(', ')})`);
  }
  console.log(`SUMMARY       PASS=${counts.pass} LEGACY_COMPAT=${counts.legacy} BROKEN=${counts.broken} TOTAL=${results.length}`);
 }
 if(counts.broken>0||!counts.agiBridgesOk||(!allowLegacy&&counts.legacy>0))process.exitCode=1;
}
